"""造型 / 打光预设库（移植自 Toonflow-app 的 imageMultiAngle / imageLighting / imageInpaint）。

Toonflow 把"换机位、换打光、局部重绘"做成纯字符串模板，措辞是大量调参换来的：
以参考图为坐标系原点、只移动相机不转主体、背面视角不要求脸可见、不镜像解剖左右、
打光只描述光照而不画出灯具……这些约束直接决定角色一致性方案的成败。

本模块把这些模板翻译为项目级配置，存 settings 表（key = lookdev:<project_id>）：
    {"angle": "left_front", "light": "portrait", "light_override": {...}}
三处提示词出口消费：
  - 首帧图  firstframe.prompt_text()  -> prefix_zh()
  - 素材图  assetimage.prompt_text()  -> prefix_zh()（sheet 版式除外）
  - H3 视频 compiler.build_prompt_text() -> prefix_en()
未配置时全部返回空串，既有提示词一字不变。
"""
from __future__ import annotations

import json
import math

from . import db

KEY = "lookdev:%s"

# 机位预设：azimuth 是绕主体的水平角（负值=参考图左侧），elevation 是仰角。
# 与 Toonflow multiAnglePresets 一一对应，distance 为归一化相机距离（参考=4.8）。
MULTI_ANGLES = {
    "front":       {"label": "正面", "azimuth": 0,    "elevation": 0,   "distance": 4.8},
    "back":        {"label": "背面", "azimuth": -180, "elevation": 0,   "distance": 4.8},
    "left_front":  {"label": "左前", "azimuth": -45,  "elevation": 0,   "distance": 4.8},
    "right_front": {"label": "右前", "azimuth": 45,   "elevation": 0,   "distance": 4.8},
    "left":        {"label": "左侧", "azimuth": -90,  "elevation": 0,   "distance": 4.8},
    "right":       {"label": "右侧", "azimuth": 90,   "elevation": 0,   "distance": 4.8},
    "left_back":   {"label": "左后", "azimuth": -135, "elevation": 0,   "distance": 4.8},
    "right_back":  {"label": "右后", "azimuth": 135,  "elevation": 0,   "distance": 4.8},
    "high":        {"label": "俯拍", "azimuth": 0,    "elevation": 60,  "distance": 4.8},
    "low":         {"label": "仰拍", "azimuth": 0,    "elevation": -60, "distance": 4.8},
}

# 打光预设：prompt 为 Toonflow 原版英文措辞，其余参数用于生成精确的光源方位描述。
LIGHTING_PRESETS = {
    "film":     {"label": "柔曝胶片", "prompt": "airy high-key exposure with gently faded highlights, broad soft illumination and a subtle analogue-film finish",
                 "azimuth": 0, "elevation": 25, "brightness": 85, "light_color": "#fff3dd", "rim_light": False},
    "blue":     {"label": "冰蓝背光", "prompt": "a cool blue backlight separating the silhouette from the scene, restrained frontal fill and a luminous atmospheric edge",
                 "azimuth": 0, "elevation": 20, "brightness": 25, "light_color": "#ffffff", "rim_light": True,
                 "rim_azimuth": -180, "rim_elevation": 20, "rim_brightness": 70, "rim_color": "#72a7ff"},
    "portrait": {"label": "经典肖像", "prompt": "a sculpted portrait key light from the upper side, a small triangular highlight on the shadowed cheek and rich painterly tonal depth",
                 "azimuth": -45, "elevation": 35, "brightness": 50, "light_color": "#ffffff", "rim_light": False},
    "neon":     {"label": "霓虹夜色", "prompt": "contrasting cyan and pink light spilling across existing surfaces, vivid nocturnal color separation and a futuristic urban mood",
                 "azimuth": 90, "elevation": 10, "brightness": 55, "light_color": "#52e5ec", "rim_light": True,
                 "rim_azimuth": -135, "rim_elevation": 15, "rim_brightness": 65, "rim_color": "#ff67ca"},
    "sunset":   {"label": "暮色暖调", "prompt": "low amber sunset illumination, elongated soft shadows and warm nostalgic color with a dreamy dusk atmosphere",
                 "azimuth": -120, "elevation": 10, "brightness": 65, "light_color": "#ffad69", "rim_light": True,
                 "rim_azimuth": 150, "rim_elevation": 10, "rim_brightness": 50, "rim_color": "#ffc078"},
    "noir":     {"label": "暗影悬疑", "prompt": "restrained low-key illumination, dense shadow areas and selective highlights for a tense monochromatic cinematic mood",
                 "azimuth": -90, "elevation": 30, "brightness": 15, "light_color": "#ffffff", "rim_light": False},
    "golden":   {"label": "金色柔光", "prompt": "gentle late-afternoon golden light, smooth luminous skin highlights and delicate warm reflections with natural shadow detail",
                 "azimuth": -45, "elevation": 15, "brightness": 65, "light_color": "#ffd28a", "rim_light": False},
    "steel":    {"label": "冷灰银幕", "prompt": "muted steel-blue and slate-grey cinematic lighting, controlled saturation, crisp tonal separation and subtle cool shadows",
                 "azimuth": 45, "elevation": 25, "brightness": 40, "light_color": "#b7c9db", "rim_light": False},
}

# 无原生 mask 供应商时的局部重绘协议：原图 + 红涂引导图 + 固定中文指令。
INPAINT_INSTRUCTION = (
    "对第一张原图片进行局部重绘。第二张是同一原图的标注图，红色涂抹标出需要修改的区域；"
    "红色只用于指示选区，不要把标注画进结果。只修改标注区域，保留原图的构图、尺寸比例和区域外内容，返回完整图片。"
)


def _num(v, default, lo, hi):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(f):
        return default
    return max(lo, min(hi, f))


def normalize_azimuth(v):
    """把任意角度收敛到 (-180, 180]，与 Toonflow 的 zod transform 等价。"""
    a = _num(v, 0.0, -1e9, 1e9)
    return ((a + 180) % 360 + 360) % 360 - 180


def camera_position(azimuth, elevation, distance=4.8):
    """归一化相机坐标：+X 参考图右、+Y 上、+Z 指向原相机。"""
    az = math.radians(normalize_azimuth(azimuth))
    el = math.radians(_num(elevation, 0, -80, 80))
    d = _num(distance, 4.8, 2, 10)
    return tuple(0.0 if abs(v) < 5e-4 else v for v in (
        round(d * math.cos(el) * math.sin(az), 3),
        round(d * math.sin(el), 3),
        round(d * math.cos(el) * math.cos(az), 3),
    ))


def get_angle(angle):
    """接受预设 id 或自定义 dict；缺省正面。"""
    if isinstance(angle, dict):
        base = dict(MULTI_ANGLES.get("front"))
        base.update({k: v for k, v in angle.items() if k in ("azimuth", "elevation", "distance")})
        return base
    return dict(MULTI_ANGLES.get(angle) or MULTI_ANGLES["front"])


def multi_angle_prompt(angle, ref="<image1>"):
    """换机位不换主体的英文提示词（Toonflow buildMultiAnglePrompt 的 Python 版）。"""
    a = get_angle(angle)
    az, el, dist = a["azimuth"], a["elevation"], a["distance"]
    x, y, z = camera_position(az, el, dist)
    camera_side = "LEFT" if az < 0 else "RIGHT"
    aim_side = "RIGHT" if az < 0 else "LEFT"
    rear = abs(az) > 90
    if az == 0:
        horizontal = "Keep the camera on the original horizontal viewing axis."
    elif az == -180:
        horizontal = ("REVERSE VIEW: move the camera 180 degrees around the subject to the exact "
                      "opposite side of the original camera. Show the surfaces facing away from the reference camera.")
    elif rear:
        horizontal = (f"REAR VIEW relative to the reference camera: orbit {abs(az)} degrees toward "
                      f"reference-image {camera_side}, continuing PAST the side view into the rear hemisphere. "
                      f"The camera is {180 - abs(az)} degrees short of the exact opposite viewpoint, on its "
                      f"{camera_side} side, looking back toward the subject center. Reveal surfaces hidden "
                      "from the reference camera instead of repeating its front or side view.")
    else:
        horizontal = (f"Move the CAMERA {abs(az)} degrees around the subject toward the {camera_side} edge "
                      f"of the reference image. The camera is physically on the reference-image {camera_side} "
                      f"side, with its lens aimed {aim_side} toward the subject center. These are camera "
                      "positions, not instructions to turn the subject.")
    if el == 0:
        vertical = "Keep the original vertical camera angle."
    else:
        direction = "above the original viewing plane, with the lens aimed DOWN" if el > 0 \
            else "below the original viewing plane, with the lens aimed UP"
        vertical = f"Place the camera {abs(el)} degrees {direction} toward the subject center."
    lens = "wide-angle lens without fisheye distortion" if a.get("lens") == "wide" else "standard lens"
    if rear:
        visibility = ("Reconstruct previously unseen surfaces consistently with the reference. Identity "
                      "consistency does not require the original face to remain visible: allow natural "
                      "occlusion. A near-180-degree view shows the back of the head, hair, shoulders and "
                      "clothing; do not turn the head toward the new camera or copy front facial features "
                      "and front clothing details onto the back.")
    else:
        visibility = "Render the requested viewpoint with corresponding changes to visible surfaces, occlusion and background perspective."
    return "\n".join([
        f"Photograph the scene in reference image {ref} from a NEW CAMERA POSITION. {horizontal} {vertical} "
        "Move only the camera; keep the subject and scene in their original world orientation.",
        f"Use the reference image as the coordinate basis: +X points to its right edge, +Y points up, +Z "
        f"points toward the original camera. The subject center is (0, 0, 0), the original camera is "
        f"(0, 0, 4.8), and the new camera is ({x}, {y}, {z}), looking at (0, 0, 0).",
        f"Camera distance: {dist:.1f} normalized units, where the reference distance is 4.8; use "
        f"{dist / 4.8:.2f} times the reference camera-to-subject distance. Use a 50mm equivalent {lens}.",
        "Preserve the same subjects, identities, number, clothing, hairstyles, colors, materials and visual "
        f"style. {visibility} Update the background perspective for the new camera position. Do not mirror "
        "the image, swap anatomical left and right, or use a flat perspective warp instead of a new viewpoint. "
        "Output one finished image without added cameras, guides or text labels.",
    ])


def get_light(preset):
    """接受预设 id 或自定义 dict；缺省用胶片柔曝。"""
    if isinstance(preset, dict):
        base = dict(LIGHTING_PRESETS["film"])
        base.update({k: v for k, v in preset.items()
                     if k in LIGHTING_PRESETS["film"] and k not in ("label", "prompt")})
        if preset.get("prompt"):
            base["prompt"] = preset["prompt"]
        return base
    return dict(LIGHTING_PRESETS.get(preset) or LIGHTING_PRESETS["film"])


def lighting_direction(azimuth, elevation, source="key"):
    """把方位角翻成人类可读的英文光源描述（Toonflow getLightingDirection 的 Python 版）。"""
    az = normalize_azimuth(azimuth)
    el = _num(elevation, 0, -90, 90)
    x, y, z = camera_position(az, el, 1.0)
    side = "LEFT" if az < 0 else "RIGHT"
    rear = abs(az) > 90
    if az == 0:
        horizontal = "on the reference-camera side of the subject"
    elif az == -180:
        horizontal = "behind the subject, opposite the reference camera"
    elif abs(az) == 90:
        horizontal = f"directly to reference-image {side} of the subject"
    else:
        horizontal = (f"{'behind the subject' if rear else 'on the reference-camera side'}, "
                      f"toward reference-image {side}")
    if el == 0:
        vertical = "at subject-center height"
    else:
        vertical = f"{abs(el)} degrees {'above' if el > 0 else 'below'} the horizontal plane through the subject center"
    placement = (f"directly {'above' if el > 0 else 'below'} the subject center"
                 if abs(el) == 90 else f"{horizontal}, {vertical}")
    effect = ("This is backlighting: illuminate surfaces facing this rear source and visible silhouette "
              "edges, not frontal fill from the camera side." if rear and abs(el) < 90
              else "Illuminate surfaces facing this source; shadows fall away from the source according "
                   "to the scene geometry.")
    return (f"Place the unseen {source} light source {placement}, at azimuth {az:g} degrees and elevation "
            f"{el:g} degrees. Its normalized source position is ({x}, {y}, {z}), where +X is reference-image "
            "RIGHT, +Y is UP and +Z points toward the original camera. Light travels FROM this position "
            f"TOWARD the subject center, not in the named source-side direction. {effect}")


def lighting_prompt(preset, ref="<image1>"):
    """重打光的英文提示词（Toonflow buildLightingPrompt 的 Python 版）。"""
    L = get_light(preset)
    consistency = (
        f"Relight the reference image {ref} while keeping its original scene, composition, viewpoint and "
        "background geometry intact; retain every person's identity, facial features, hairstyle, clothing, "
        "pose and ongoing action; keep the original subject count, placement and relationships; treat all "
        "lighting descriptions as illumination effects only, never depict lamps, spotlights, softboxes, "
        "reflectors, candles, torches or any lighting equipment; limit edits to illumination direction, "
        "intensity, color, shadow, contrast and atmosphere"
    )
    brightness = int(_num(L.get("brightness"), 50, 0, 100) // 20)
    brightness_desc = [
        "very subdued exposure with deep shadows and only faint highlights",
        "restrained brightness with soft highlights and readable dark tones",
        "balanced exposure with natural midtones and preserved highlight detail",
        "bright illumination with open shadows and luminous midtones",
        "intense high-key exposure with radiant highlights and a light overall tone",
    ][min(4, brightness)]
    parts = [
        consistency,
        (L.get("prompt") or "").strip(),
        lighting_direction(L.get("azimuth", 0), L.get("elevation", 0)),
        brightness_desc,
    ]
    if L.get("rim_light"):
        parts.append(
            "use an independent source for rim and edge highlights where its specified position permits; "
            f"{lighting_direction(L.get('rim_azimuth', -180), L.get('rim_elevation', 20), 'rim')}; "
            f"rim intensity {int(_num(L.get('rim_brightness'), 50, 0, 100))}%"
            + (f", tinted toward {L['rim_color']}" if L.get("rim_color") else "")
        )
    if L.get("light_color"):
        parts.append(f"tint the key illumination toward {L['light_color']}, keeping the subject's original "
                     "surface colors recognizable")
    parts.append("[relight key azimuth:%ddeg elevation:%ddeg intensity:%d%% rim:%s]"
                 % (round(_num(L.get("azimuth"), 0, -180, 180)),
                    round(_num(L.get("elevation"), 0, -90, 90)),
                    round(_num(L.get("brightness"), 50, 0, 100)),
                    "on" if L.get("rim_light") else "off"))
    return ", ".join(p for p in parts if p)


def inpaint_prompt(prompt):
    """局部重绘：固定协议前缀 + 用户要求，避免把红色标注画进结果。"""
    text = (prompt or "").strip()
    return text if text.startswith(INPAINT_INSTRUCTION) else (
        INPAINT_INSTRUCTION + ("\n\n重绘要求：\n" + text if text else ""))


# ---------------- 项目配置 ----------------

def load(project_id):
    row = db.one("SELECT value FROM settings WHERE key=?", (KEY % project_id,))
    if not row:
        return None
    try:
        d = json.loads(row["value"])
        return d if isinstance(d, dict) else None
    except Exception:
        return None


def save(project_id, data):
    if not isinstance(data, dict):
        raise ValueError("造型配置必须是一个 JSON 对象")
    angle = data.get("angle")
    light = data.get("light")
    if angle and angle not in MULTI_ANGLES and not isinstance(angle, dict):
        raise ValueError("未知的机位预设：%s" % angle)
    if light and light not in LIGHTING_PRESETS and not isinstance(light, dict):
        raise ValueError("未知的打光预设：%s" % light)
    cfg = {"angle": angle or "", "light": light or ""}
    if isinstance(data.get("angle"), dict):
        cfg["angle"] = data["angle"]
    if isinstance(data.get("light"), dict):
        cfg["light"] = data["light"]
    db.execute("INSERT INTO settings(key,value) VALUES(?,?) "
               "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
               (KEY % project_id, json.dumps(cfg, ensure_ascii=False)))
    return cfg


def clear(project_id):
    db.execute("DELETE FROM settings WHERE key=?", (KEY % project_id,))


def prefix_zh(project_id):
    """中文首帧/素材提示词前缀：只写结论，英文长模板留给视频出口。"""
    cfg = load(project_id)
    if not cfg:
        return ""
    parts = []
    a = cfg.get("angle")
    if a:
        info = get_angle(a)
        az, el = info["azimuth"], info["elevation"]
        if az == 0 and el == 0:
            move = "沿用参考机位，不改动相机"
        else:
            bits = []
            if az:
                bits.append(f"绕主体水平移动 {abs(az)}°（{'参考图左侧' if az < 0 else '参考图右侧'}）")
            if el:
                bits.append(f"相机{'上移到俯拍' if el > 0 else '下移到仰拍'} {abs(el)}°")
            move = "只移动相机：" + "、".join(bits) + "；主体朝向与场景世界坐标不变，不要镜像左右、不要转动主体"
        parts.append("【造型机位】%s。" % move)
    l = cfg.get("light")
    if l:
        info = get_light(l)
        label = info.get("label") or "自定义打光"
        parts.append("【打光方案】%s：只改变光照方向、强度、色温与阴影，保持人物身份、服装、构图与区域外像素不变，画面里不要出现灯具。"
                     % label)
    return "".join(parts)


def prefix_en(project_id):
    """英文 H3 视频提示词前缀：Toonflow 完整约束，压在锁脸行之后。"""
    cfg = load(project_id)
    if not cfg:
        return ""
    parts = []
    if cfg.get("angle"):
        parts.append(multi_angle_prompt(cfg["angle"], "<Picture 1>"))
    if cfg.get("light"):
        parts.append(lighting_prompt(cfg["light"], "<Picture 1>"))
    return "\n".join(parts)


def summary(project_id):
    cfg = load(project_id) or {}
    a, l = cfg.get("angle"), cfg.get("light")
    return {
        "enabled": bool(a or l),
        "angle": a if isinstance(a, str) else ("custom" if a else ""),
        "angle_label": (MULTI_ANGLES.get(a) or {}).get("label", "自定义") if a else "",
        "light": l if isinstance(l, str) else ("custom" if l else ""),
        "light_label": (LIGHTING_PRESETS.get(l) or {}).get("label", "自定义") if l else "",
    }


def presets():
    """给前端弹层的一份预设清单。"""
    return {
        "angles": [{"id": k, "label": v["label"], "azimuth": v["azimuth"], "elevation": v["elevation"]}
                   for k, v in MULTI_ANGLES.items()],
        "lights": [{"id": k, "label": v["label"], "prompt": v["prompt"]}
                   for k, v in LIGHTING_PRESETS.items()],
    }
