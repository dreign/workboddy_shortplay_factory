"""资产图：用 Qwen-Image-2.1 为素材库里的角色 / 场景 / 道具出锚图。

为什么单独一层（与 firstframe 并列而不是合并）：

- 首帧是"某一镜长什么样"，输入是镜头（body/景别/机位）+ 参考图；
  资产图是"这个人/这个景/这个道具长什么样"，输入只有素材自己的 name + summary。
  两者的提示词策略相反：首帧要跟分镜走，资产图要剥离剧情、只留造型与材质。
- 资产图是**参考图的来源**，首帧和视频都吃它。素材库 29 项全为占位时，
  参考槽无图可写、首帧画不出稳定身份、H3 参考生视频也只能瞎猜。
- 落盘位置也不同：首帧留在 output 供人看；资产图必须进 input，
  因为后续 LoadImage 只读 input 目录。

同一条 8 步 turbo 配方（UNET→Cache→TextEncode→CFGGuider→SamplerCustomAdvanced
→VAEDecode→SaveImage），只是没有 LoadImage：资产图是零参考的纯文生图。

尺寸按类型分开，理由是下游用途不同：

- character 832×1216：七分身站姿，脸占画面高度约 1/4，缩到 1024 边长喂编码器后
  仍能保住五官，同时看得到服装款式与配色；
- scene 768×1344：与成片同为 9:16，直接当第三参考时不会被模型二次裁剪带偏构图；
- prop 1024×1024：方形静物，主体居中，避免竖幅里道具被上下留白挤小。
"""
from __future__ import annotations

import hashlib
import os
import random
import re
import shutil

from . import config, db, lookdev
from .firstframe import NEGATIVE, SIGMAS_8

# 与视频/首帧同一套权重，切类型只改分辨率，不额外占磁盘。
# 人物按 9:16：定型稿的版式是"上 2/3 面部特写 + 下 1/3 三视图"，竖幅才放得下。
SIZES = {"character": (768, 1344), "scene": (768, 1344), "prop": (1024, 1024)}

KIND_NAME = {"character": "人物", "scene": "环境", "prop": "道具"}

# 人物参考图版式：
# - sheet：角色定型参考稿（面部特写 + 无头三视图），身份/服装/体态一张看全；
# - portrait：单人半身像，参考图直接喂视频模型时更稳（不会把四视图读成四个人）。
LAYOUTS = ("sheet", "portrait")

# 用户给定的定型稿模板（2026-12-01）。不要随意改写：
# 这句式是专门压"四视图一致性"的，删一句就会开始各视图各画各的。
CHAR_SHEET = (
    "9:16，电影级写实，纯灰平铺灰色背景，无透视畸变，人体比例标准，单张画布布局："
    "上边2/3画面超大面部正面特写，下边区域横向等距排布无头三视图（正面全身、侧面全身，背面全身），"
    "视图间距均等，全身姿态自然直立，全身光影、肤色、五官神态、发型服饰配饰在四个视图完全统一，"
    "1:1复刻五官脸型、发色发型、身高体态、服装配色布料褶皱、腕间腕表配饰，"
    "高精度角色定型参考稿，线条干净规整，明暗柔和统一，无多余杂物，"
    "面部五官不走形，人体结构严谨"
)

# 单人半身版：不铺版式，只把脸和上半身交代清楚
CHAR_PORTRAIT = (
    "人物定妆照：全程只出现这一位人物，正面站立面向镜头。"
    "取景：中近景半身像，人物身体占画面高度约四分之三，画面下缘截在膝盖以上；"
    "头顶留少量空间，面部完整不裁切。"
    "面部：占画面高度五分之一以上，五官清晰可辨，正视镜头"
)

# 不同素材要排除的东西不一样：场景里不能有人，道具图里不能有手。
# 人物两张版式的负面词也不同——sheet 本来就是"一张画布里多视角"，
# 不能再排"多人/全身像"，否则模型会把三视图压成一个全身像。
NEG_EXTRA = {
    "sheet": ("多余人物, 重复头部, 视图重叠, 视图大小不一, 透视畸变, 比例失调, "
              "背景杂乱, 时尚大片摆拍, 侧脸遮面, 半张脸"),
    "portrait": ("多人, 两个人, 合影, 双人, 侧脸遮面, 半张脸, 背景杂乱, 时尚大片摆拍, "
                 "全身像, 远景, 人物过小, 大面积留白, 裁掉头部"),
    "scene": "人物, 人影, 行人, 人脸, 手部, 人群, 特写",
    "prop": "人物, 手, 握着, 多个同类物体, 包装盒, 商品广告字",
}


# ---------------- 路径 ----------------

def _ep(project):
    return project.get("episode") or project["id"]


def folder(project):
    """ComfyUI 的 SaveImage 落点（output 下，按项目/集分目录）。"""
    return os.path.join(config.COMFY_OUTPUT, "短剧", "资产", str(_ep(project)))


def save_prefix(project, asset):
    return f"短剧/资产/{_ep(project)}/{asset.get('code') or asset['id']}"


def input_folder():
    return os.path.join(config.COMFY_INPUT, "sd_studio")


def input_rel(code, stamp, ext=".png"):
    return f"sd_studio/{code}_{stamp}{ext}"


# ---------------- 提示词 ----------------

def _clean(text):
    return re.sub(r"\s+", " ", str(text or "")).strip().strip("。;；,，")


def size_of(asset, width=None, height=None):
    w, h = SIZES.get(asset.get("kind") or "character", SIZES["character"])
    return int(width or w), int(height or h)


def subject(asset):
    """素材的"是什么"：优先 summary（写给模型看的描述），兜底名字与标签。"""
    name = _clean(asset.get("name"))
    desc = _clean(asset.get("summary"))
    tags = _clean(asset.get("tags"))
    if desc:
        body = f"{name}。{desc}" if name else desc
    else:
        body = name or "未命名素材"
    if tags:
        body += f"（关键词：{tags}）"
    return body


# 风格前缀是写给"有人物的镜头"的（"写实人像、情绪特写优先"），
# 直接套到空镜和道具上会把画面往人物特写带，所以按类型剪掉这些分句。
HUMAN_WORDS = ("人像", "人物", "表情", "情绪", "演技", "脸部", "脸部特写")
# 定型稿要"平铺、无景深"，与短剧风格里的浅景深/特写句式直接冲突，一并剪掉。
SHEET_WORDS = ("景深", "特写", "虚化", "构图")


def style_of(project, kind):
    raw = _clean(project.get("style_prefix"))
    if not raw:
        return ""
    drop = HUMAN_WORDS if kind != "character" else SHEET_WORDS
    parts = [p.strip() for p in re.split(r"[；;，,]", raw) if p.strip()]
    keep = [p for p in parts if not any(w in p for w in drop)]
    # 场景档再剪掉"土屋/宴会厅"这类并列选项：单张场景图只能落一个地方，
    # 留着并列项实测会把县城宴会厅画进农家院门里（2026-12-01 S03）。
    if kind == "scene":
        keep = [p for p in keep if "/" not in p]
    out = "，".join(keep).strip("， ")
    return out or "电影级写实质感，真实自然光，色调统一"


def ratio_label(w, h):
    r = h / w if w else 1
    if r >= 1.6:
        return "竖幅 9:16"
    if r >= 1.15:
        return "竖幅 2:3"
    if r <= 0.63:
        return "横幅 16:9"
    if r <= 0.87:
        return "横幅 4:3"
    return "方形 1:1"


def layout_of(asset, layout=None):
    """只有人物分版式；场景/道具忽略 layout，始终单画面。"""
    if (asset.get("kind") or "character") != "character":
        return "single"
    return layout if layout in LAYOUTS else "sheet"


def prompt_text(project, asset, width=None, height=None, layout=None):
    """资产图提示词：风格前缀 + 类型化版式 + 素材描述 + 光线与背景 + 干净收尾。

    刻意不写剧情：资产图要被复用几十次，带上"雨夜/对峙"这类镜头语义，
    每镜的资产图就不一样了，反而毁了身份一致性。
    """
    kind = asset.get("kind") or "character"
    lay = layout_of(asset, layout)
    w, h = size_of(asset, width, height)
    parts = []
    style = style_of(project, kind)
    if style:
        parts.append(style)
    # 造型/打光：sheet 版式自身写死了"四视图光影统一"，不再叠加打光描述；
    # 其余版式消费同一份项目级预设（未配置时为空，不影响既有提示词）。
    framing = "" if lay == "sheet" else lookdev.prefix_zh(project.get("id"))
    if framing:
        parts.append(framing)

    if lay == "sheet":
        # 模板自带"9:16 / 纯灰平铺 / 单张画布布局"，不再叠"资产参考图…"那行，
        # 否则两套版式描述会互相拉扯（实测会退化成一张普通全身照）。
        parts.append(CHAR_SHEET)
        parts.append(f"人物描述：{subject(asset)}")
        parts.append("不要字幕、水印、logo、文字标注、边框")
        return "。".join(p for p in parts if p) + "。"

    parts.append(f"资产参考图，{ratio_label(w, h)}，{w}×{h}，单张画面，高清写实质感")

    if kind == "character":
        # 单人半身版：与 sheet 二选一，用于"参考图喂给视频模型更稳"的场合
        parts.append(CHAR_PORTRAIT)
        parts.append(f"人物设定：{subject(asset)}")
        parts.append("服装：按设定描述出一套完整搭配，款式、颜色与材质明确")
        parts.append("姿态与表情：自然放松，双臂自然下垂，中性表情，不摆造型不看别处")
        parts.append("背景与光：纯净浅灰摄影棚背景，均匀柔光加轻微侧光，无背景杂物、无投影")
    elif kind == "scene":
        parts.append("场景参考图：空镜，画面中不出现任何人物或人影")
        parts.append(f"场景设定：{subject(asset)}")
        parts.append("视角：平视中景，交代空间结构、主要陈设与进出方向；"
                     "陈设按设定描述摆放，不要自行添加家具")
        parts.append("光线：按设定描述的时间与光源（日/夜、室内外、主光方向），"
                     "保留真实环境的明暗层次与材质质感")
        parts.append("画面：干净通透，无人物、无字幕、无遮挡前景")
    else:
        parts.append("道具参考图：单一主体居中，静物特写")
        parts.append(f"道具设定：{subject(asset)}")
        parts.append("材质与做旧：突出表面纹理、磨损、锈迹或纸张纤维等细节，符合设定年代")
        parts.append("背景与光：中性深灰台面，侧顶柔光，轻微投影，主体边缘清晰，主体全焦不虚化")
        parts.append("画面：只出现这一件道具，无人物、无手、无其它物品")

    parts.append("不要字幕、水印、logo、边框、分屏、拼贴")
    return "。".join(p for p in parts if p) + "。"


def negative(asset, layout=None):
    kind = asset.get("kind") or "character"
    key = layout_of(asset, layout) if kind == "character" else kind
    extra = NEG_EXTRA.get(key, "")
    # 定型稿是"一张画布里多视角"，不能排"拼贴/分屏"，但整张海报式的杂字仍要排掉
    base = NEGATIVE
    return (base + ", " + extra).strip(", ")


# ---------------- 工作流 ----------------

def _hash_seed(code):
    """按代号派生一个固定偏移：同一素材反复重生不会换脸/换款式。

    项目 seed 为 -1（随机）时也照此走，避免"每次点生成都是另一个人"。
    """
    h = hashlib.sha256(str(code or "").encode("utf-8")).hexdigest()
    return int(h[:8], 16) % 100000


def seed_of(project, asset, seed=None):
    """显式 seed 原样使用（"就要这一版"），否则按项目 seed + 代号派生。

    派生而不是直接复用项目 seed，是因为同一项目里 11 个角色若共用同一个种子，
    构图会很相似（尤其同类型素材），换成"代号散列偏移"既稳定又互相错开。
    """
    if seed is not None:
        try:
            v = int(seed)
        except (TypeError, ValueError):
            v = -1
        if v >= 0:
            return v
    try:
        base = int(project.get("seed"))
    except (TypeError, ValueError):
        base = -1
    if base < 0:
        base = random.randint(0, 2 ** 31 - 1)
    return abs(base + _hash_seed(asset.get("code"))) % (2 ** 31 - 1)


def compile(project, asset, width=None, height=None, seed=None, prefix=None, layout=None):
    """返回可提交的 ComfyUI api（含 _sd_studio 说明）。零参考图，纯文生图。"""
    w, h = size_of(asset, width, height)
    lay = layout_of(asset, layout)
    sd = seed_of(project, asset, seed)
    code = asset.get("code") or asset["id"]
    p = {
        "1": {"class_type": "UNETLoader", "inputs": {
            "unet_name": config.FIRSTFRAME_UNET, "weight_dtype": "default"}},
        "2": {"class_type": "QwenImage21Cache", "inputs": {
            "model": ["1", 0], "device": "auto", "dtype": "default"}},
        "3": {"class_type": "CLIPLoader", "inputs": {
            "clip_name": config.FIRSTFRAME_CLIP, "type": "qwen_image",
            "device": "default"}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": config.FIRSTFRAME_VAE}},
        "5": {"class_type": "EmptyLatentImage", "inputs": {
            "width": w, "height": h, "batch_size": 1}},
        "6": {"class_type": "TextEncodeQwenImage21", "inputs": {
            "clip": ["3", 0], "prompt": prompt_text(project, asset, w, h, lay),
            "negative_prompt": negative(asset, lay), "resolution": config.FIRSTFRAME_REF_RES,
            "vae": ["4", 0]}},
        "7": {"class_type": "CFGGuider", "inputs": {
            "model": ["2", 0], "positive": ["6", 0], "negative": ["6", 1],
            "cfg": config.FIRSTFRAME_CFG}},
        "8": {"class_type": "KSamplerSelect", "inputs": {
            "sampler_name": config.FIRSTFRAME_SAMPLER}},
        "9": {"class_type": "ManualSigmas", "inputs": {
            "sigmas": config.FIRSTFRAME_SIGMAS or SIGMAS_8}},
        "10": {"class_type": "RandomNoise", "inputs": {"noise_seed": sd}},
        "11": {"class_type": "SamplerCustomAdvanced", "inputs": {
            "noise": ["10", 0], "guider": ["7", 0], "sampler": ["8", 0],
            "sigmas": ["9", 0], "latent_image": ["5", 0]}},
        "12": {"class_type": "VAEDecode", "inputs": {"samples": ["11", 0], "vae": ["4", 0]}},
        "13": {"class_type": "SaveImage", "inputs": {
            "images": ["12", 0],
            "filename_prefix": prefix or save_prefix(project, asset)}},
    }
    sig = config.FIRSTFRAME_SIGMAS or SIGMAS_8
    return {
        "prompt": p,
        "_sd_studio": {
            "template": "qwen_asset",
            "model": "Qwen-Image-2.1 Turbo",
            "asset": code,
            "kind": asset.get("kind"),
            "layout": lay,
            "resolution": f"{w}x{h}",
            "steps": max(1, len([x for x in sig.split(",") if x.strip()]) - 1),
            "sampler": config.FIRSTFRAME_SAMPLER,
            "refs": 0,
        },
    }


def spec(api):
    meta = (api or {}).get("_sd_studio") or {}
    w = h = None
    for n in ((api or {}).get("prompt") or {}).values():
        if n.get("class_type") == "EmptyLatentImage":
            w = (n.get("inputs") or {}).get("width")
            h = (n.get("inputs") or {}).get("height")
    return {
        "model": meta.get("model") or "Qwen-Image-2.1",
        "resolution": meta.get("resolution") or (f"{w}x{h}" if w else None),
        "width": w, "height": h,
        "steps": meta.get("steps"),
        "sampler": meta.get("sampler"),
        "refs": 0,
        "kind": meta.get("kind"),
        "layout": meta.get("layout"),
    }


# ---------------- 收图 ----------------

def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def collect(project, asset):
    """把最新一张生成图搬进 input/sd_studio/，返回 (相对路径, 元信息)。

    必须搬：SaveImage 只会写 output，而后续所有参考图都靠 LoadImage 读 input。
    沿用素材上传的命名约定 `<code>_<时间戳>.png`，这样"人工上传的图"和
    "模型生成的图"在下游是同一种东西，过期文件也不会互相覆盖。
    """
    src_dir = folder(project)
    code = asset.get("code") or asset["id"]
    if not os.path.isdir(src_dir):
        return None, {}
    cands = [os.path.join(src_dir, f) for f in os.listdir(src_dir)
             if f.startswith(code) and f.lower().endswith((".png", ".webp", ".jpg"))]
    # 只认这次生成的那批：<code>_00001_.png；<code>.png 是以前留的稳定副本
    fresh = [c for c in cands if re.match(re.escape(code) + r"_\d+_", os.path.basename(c))]
    pool = fresh or cands
    if not pool:
        return None, {}
    newest = max(pool, key=os.path.getmtime)
    ext = os.path.splitext(newest)[1].lower() or ".png"
    stamp = db.now().replace("-", "").replace(":", "").replace("T", "_")[:15]
    dst_dir = input_folder()
    os.makedirs(dst_dir, exist_ok=True)
    name = f"{code}_{stamp}{ext}"
    dst = os.path.join(dst_dir, name)
    shutil.copy2(newest, dst)
    rel = "sd_studio/" + name
    return rel, {"bytes": os.path.getsize(dst), "sha256": _sha256(dst),
                 "source": os.path.relpath(newest, config.COMFY_OUTPUT).replace("\\", "/")}


def save(asset_id, rel, meta=None):
    """登记到 assets.filename，并把引用过旧文件的镜头参考槽改成新文件。

    这里只做"同名替换"：旧文件被哪些镜头引着，就把它们指到新文件。
    "从无到有"要回填空槽，交给 `binder.refill_asset()`——它知道哪一镜的哪个槽
    绑了这张素材，也尊重人工锁定；本函数不猜槽位。
    """
    meta = meta or {}
    asset = db.one("SELECT * FROM assets WHERE id=?", (asset_id,))
    if not asset:
        return None
    old = (asset.get("filename") or "").replace("\\", "/")
    if old and old != rel:
        for field in ("ref_a", "ref_b", "ref_scene"):
            db.execute(
                f"UPDATE shots SET {field}=?, updated_at=? WHERE project_id=? AND {field}=?",
                (rel, db.now(), asset["project_id"], old),
            )
    db.execute(
        "UPDATE assets SET filename=?, sha256=?, image_at=?, updated_at=? WHERE id=?",
        (rel, meta.get("sha256") or asset.get("sha256") or "", db.now(), db.now(), asset_id),
    )
    return db.one("SELECT * FROM assets WHERE id=?", (asset_id,))
