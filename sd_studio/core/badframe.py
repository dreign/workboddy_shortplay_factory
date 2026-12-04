"""首帧废图检测（只读告警，不进 QA 五项闸门）.

从豆包短剧工厂 tools/detect_bad_frames.py 移植并**重做依赖层**：
- 豆包依赖 numpy / PIL / cv2 做几何旁证；本机三样都没装。
- 这里改成「ffmpeg 转灰度 rawvideo 到 stdout + 纯 Python 算特征」，
  零第三方依赖，且几何判据默认关闭（慢），只在 API 里显式 geometry=1 时跑。
- 文本硬判据（能解释根因）始终跑，是主判据；几何只做 suspect 旁证。

为什么不是纯图像识别
--------------------
没有检测模型时，纯像素统计分不开「三格拼版」和「正常特写」——特写的
上下三段本来就相似。所以：
  1) 文本规则（主判据）：图比文本旧 = stale；近景单人档却挂两张人像 = ghost；
     画面描述是占位模板/过短 = frame_todo；有人体动作却没人物参考 = no_person_ref；
  2) 几何特征（辅判据，只推 suspect）：贯穿低方差横带、h/3 与 2h/3 行跳变、
     拉普拉斯方差（近乎空白）、三段相似度。

输出：纯 dict，不写库、不排队、不碰 ComfyUI、不改任何 shot 字段。
分级：fail = 结构性必返工（重出也救不回来）；suspect = 需人眼复核；ok = 未发现问题。
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess

from . import config, db, firstframe

# ---- 文本词表（沿用豆包判据，按本系统字段微调）----
SPACE_WORDS = ("画面左", "画面右", "画面中", "正中", "前景", "后景", "背景", "左侧", "右侧",
               "中央", "上方", "下方", "靠近", "身后", "身前", "门口", "窗边", "桌")
BODY_WORDS = ("手", "指", "脸", "眼", "肩", "背", "袖", "脚", "发", "下巴", "额头", "脸侧",
              "纸", "玉", "剑", "刀", "门", "窗", "桌", "杯", "碗", "灯", "衣", "帽", "书", "信")
LIT_HEAD = re.compile(r"^[「『\"]|^[一二三四五六七八九十]+声|^(忽然|突然|猛地|缓缓|终于|片刻)")
# 批量占位模板：英文风格前缀 + 一句没写画面的中文
TEMPLATE_RE = re.compile(
    r"^9:16\s*vertical[^.]*?cinematic\s+realism[^.]*?practical\s+light\.\s*(.*)$", re.S | re.I)
# 明确有人体动作 → 没人物参考就只能画概念图/空镜
PERSON_ACT = re.compile(r"(手|指|肩|背|脸|眼|下巴|袖|脚|膝|跪|站|坐|转身|抬头|低头|递|接|握|推|拉)")
# 单人档景别：挂两张人物参考极易多重曝光/并排画两个人
# 本系统 shots.shot_size 实际存英文缩写（ECU/MCU/MS），中英两套都要认
TIGHT_SIZE = ("大特写", "特写", "近景", "extreme close", "close-up", "close shot",
              "ECU", "CU", "BCU", "MCU")
SIZE_CODE = {"ECU": "大特写", "CU": "特写", "BCU": "近景", "MCU": "中近景",
             "MS": "中景", "FS": "全景", "WS": "远景", "LS": "大全景"}

HARD = {"stale", "ghost", "frame_todo"}


# ---------------- 文本硬判据 ----------------

def frame_thin(body):
    """画面描述是否过空/仍是占位模板。返回 (flag, why, 中文字数)。"""
    f = (body or "").strip()
    m = TEMPLATE_RE.match(f)
    if m:
        cn = re.sub(r"\s", "", m.group(1))
        if len(cn) < 70:
            return "frame_todo", "画面描述仍是英文占位模板（中文 %d 字，没写景别/主体/位置）" % len(cn), len(cn)
        if len(cn) < 110:
            return "frame_weak", "画面描述中文 %d 字，信息偏少" % len(cn), len(cn)
        return "", "", len(cn)
    n = len(re.sub(r"\s", "", f))
    if n < 12:
        return "frame_todo", "画面描述仅 %d 字，模型只能画概念设定图" % n, n
    has_space = any(w in f for w in SPACE_WORDS)
    has_body = any(w in f for w in BODY_WORDS)
    if n < 20 and not has_space and not has_body:
        return "frame_weak", "画面描述 %d 字且无空间位置/无具体主体" % n, n
    if LIT_HEAD.match(f) and not has_space:
        return "frame_weak", "以文学句开头且无空间锚", n
    return "", "", n


def _ts(s):
    """把 db.now() 的 ISO 字符串转成时间戳；解析不了返回 None。"""
    if not s:
        return None
    from datetime import datetime
    txt = str(s).strip().replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(txt, fmt).timestamp()
        except Exception:
            continue
    return None


def person_refs_of(shot):
    return sum(1 for k in ("ref_a", "ref_b") if (shot.get(k) or "").strip())


# ---------------- 几何旁证（零第三方依赖）----------------

def ffmpeg_gray(fp, w=96, h=168):
    """ffmpeg 解码并缩放到 w×h 灰度，rawvideo 到 stdout；失败返回 None。

    走 subprocess 参数数组（不拼 shell），中文路径可直接传；-loglevel quiet
    避免 stderr 噪音。输出固定 w*h 字节，纯 Python 后续可算全部特征。
    """
    exe = shutil.which("ffmpeg")
    if not exe:
        return None
    try:
        r = subprocess.run(
            [exe, "-v", "error", "-i", fp, "-frames:v", "1",
             "-vf", "scale=%d:%d:flags=area,format=gray" % (w, h),
             "-f", "rawvideo", "-pix_fmt", "gray", "-"],
            capture_output=True, timeout=20,
        )
        if r.returncode == 0 and len(r.stdout) >= w * h:
            return w, h, r.stdout[:w * h]
    except Exception:
        pass
    return None


def geom_features(gray):
    """纯 Python 算 4 个旁证：低方差横带、h/3 与 2h/3 行跳变、三段相似度、拉普拉斯方差。"""
    w, h, buf = gray

    def row(y):
        return buf[y * w:(y + 1) * w]

    means = [sum(row(y)) / w for y in range(h)]
    stds = []
    for y in range(h):
        r, m = row(y), means[y]
        stds.append((sum((v - m) ** 2 for v in r) / w) ** 0.5)
    # 窄的、横贯整幅的低方差带（纯色缝）
    bands, i = 0, 0
    while i < h:
        if stds[i] < 10.0:
            j = i
            while j < h and stds[j] < 10.0:
                j += 1
            if 2 <= (j - i) <= max(6, int(h * 0.08)):
                bands += 1
            i = j
        else:
            i += 1
    # 行间跳变在 h/3、2h/3 附近相对全图中位数的倍数
    diffs = [abs(means[y + 1] - means[y]) for y in range(h - 1)]
    ordered = sorted(diffs)
    med = ordered[len(ordered) // 2] + 1e-6
    seams = []
    for frac in (1 / 3, 2 / 3):
        y0 = int(h * frac)
        lo, hi = max(0, int(y0 - h * 0.05)), min(len(diffs), int(y0 + h * 0.05))
        seams.append(round(max(diffs[lo:hi] or [0]) / med, 2))
    # 三段 40×40 缩略后的最小两两相关（越接近 1 越像三格拼版）
    def seg_vec(a, b):
        out = []
        for y in range(40):
            sy0 = a + (b - a) * y // 40
            sx0 = 0
            for x in range(40):
                sx = min(w - 1, x * w // 40)
                out.append(buf[min(h - 1, sy0) * w + sx])
        return out
    vs, cors = [], []
    for k in range(3):
        vs.append(seg_vec(k * h // 3, (k + 1) * h // 3))
    for a in range(3):
        for b in range(a + 1, 3):
            va, vb = vs[a], vs[b]
            ma, mb = sum(va) / len(va), sum(vb) / len(vb)
            num = sum((x - ma) * (y - mb) for x, y in zip(va, vb))
            da = sum((x - ma) ** 2 for x in va) ** 0.5
            db_ = sum((y - mb) ** 2 for y in vb) ** 0.5
            cors.append(num / ((da * db_) or 1e-6))
    # 拉普拉斯方差
    lap = []
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            lap.append(-4 * buf[y * w + x] + buf[(y - 1) * w + x] + buf[(y + 1) * w + x]
                       + buf[y * w + x - 1] + buf[y * w + x + 1])
    lm = sum(lap) / len(lap)
    lapvar = sum((v - lm) ** 2 for v in lap) / len(lap)
    return {"w": w, "h": h, "bands": bands, "seam13": seams[0], "seam23": seams[1],
            "seg_corr": round(min(cors), 3), "lapvar": int(lapvar)}


def inspect(fp, geometry=False):
    """返回特征 dict；geometry=False 时只返回 {'geometry': False}。"""
    if not geometry:
        return {"geometry": False}
    g = ffmpeg_gray(fp)
    if not g:
        return {"geometry": False, "geom_error": "ffmpeg 解码失败（或 ffmpeg 不可用）"}
    f = geom_features(g)
    f["geometry"] = True
    return f


# ---------------- 分级 ----------------

def classify(shot, feat):
    """→ (level, flags, why)。只读，不写库。"""
    flags, why = [], []
    body = (shot.get("body") or "")
    dlg = (shot.get("dialogue") or "")
    size = (shot.get("shot_size") or "")
    pr = person_refs_of(shot)

    # 0) 图比文本旧：body / 参考改过但首帧没重出，改了等于没改
    mt = _ts(shot.get("first_frame_at"))
    ut = _ts(shot.get("updated_at"))
    if mt and ut and ut - mt > 2:
        flags.append("stale")
        why.append("首帧生成于 %s，但镜头在 %s 又被改过，需重出" % (
            str(shot.get("first_frame_at"))[:19], str(shot.get("updated_at"))[:19]))

    # 1) 叠影：单人档（特写/近景）却挂了 ≥2 张人物参考
    size_disp = SIZE_CODE.get(str(size).strip().upper(), size)
    if pr >= 2 and (any(w in str(size).upper() for w in TIGHT_SIZE)
                    or any(w in size_disp for w in ("特写", "近景"))):
        flags.append("ghost")
        why.append("景别「%s」是单人档，却挂了 %d 张人物参考，模型容易多重曝光或并排画两人"
                   % (size_disp, pr))

    # 2) 画面描述仍是占位模板 / 过空
    thin_flag, thin_why, _ = frame_thin(body)
    if thin_flag:
        flags.append(thin_flag)
        why.append(thin_why)

    # 3) 有人体动作却没有人物参考
    if pr == 0 and PERSON_ACT.search(body + " " + dlg):
        flags.append("no_person_ref")
        why.append("画面有人物动作，但槽 A/B 都没有人物参考图")

    # 4) 几何旁证，只推 suspect
    if feat.get("geometry"):
        if feat.get("lapvar", 999) < 25:
            flags.append("flat")
            why.append("拉普拉斯方差 %d，画面近乎空白" % feat["lapvar"])
        if feat.get("bands", 0) >= 2:
            flags.append("bands2")
            why.append("检出 %d 条横贯低方差带（可能是三格拼版缝）" % feat["bands"])
        if feat.get("seg_corr", 0) > 0.92 and (feat.get("seam13", 0) > 3 or feat.get("seam23", 0) > 3):
            flags.append("triptych")
            why.append("上下三段相似度 %.2f 且 h/3、2h/3 有行跳变，疑似三格拼版" % feat["seg_corr"])

    if HARD & set(flags):
        level = "fail"
    elif flags:
        level = "suspect"
    else:
        level = "ok"
    return level, flags, why


# ---------------- 全项目扫描（只读）----------------

def audit(project_id, episode_no=None, geometry=False):
    """扫描项目首帧，返回清单。不写库、不排队、不阻断。"""
    proj = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
    if not proj:
        raise ValueError("项目不存在")
    sql = "SELECT * FROM shots WHERE project_id=?"
    args = [project_id]
    if episode_no:
        sql += " AND episode_no=?"
        args.append(episode_no)
    sql += " ORDER BY code"
    shots = db.rows(sql, tuple(args))
    folder_ = firstframe.folder(proj)
    rows, missing = [], []
    for s in shots:
        code = s["code"]
        fp = os.path.join(folder_, code + ".png")
        if not os.path.isfile(fp):
            # 首帧也可能只在 ComfyUI input 侧；用统一解析器兜底
            rel = firstframe.rel_path(proj, code)
            for root in (config.COMFY_INPUT, config.COMFY_OUTPUT):
                p = os.path.join(root, rel.replace("\\", "/").lstrip("/"))
                if os.path.isfile(p):
                    fp = p
                    break
        has_file = os.path.isfile(fp)
        if not has_file:
            missing.append(code)
        # 关键：文本硬判据与「有没有图」无关，缺图也必须跑，否则还没出图的
        # 项目等于整份报告空白。几何旁证才依赖文件。
        feat = inspect(fp, geometry=geometry) if has_file else {"geometry": False}
        level, flags, why = classify(s, feat)
        if not has_file:
            flags.append("frame_missing")
            why.append("还没有首帧图（或文件不在 ComfyUI input/output）")
            if level == "ok":
                level = "suspect"
        rows.append({"code": code, "episode_no": s.get("episode_no"),
                     "level": level, "flags": flags, "why": why, "feat": feat,
                     "has_frame": has_file,
                     "shot_size": s.get("shot_size"), "person_refs": person_refs_of(s),
                     "frame_len": len(re.sub(r"\s", "", s.get("body") or "")),
                     "file": os.path.basename(fp) if has_file else None})
    counts = {"fail": 0, "suspect": 0, "ok": 0}
    for r in rows:
        counts[r["level"]] = counts.get(r["level"], 0) + 1
    flag_counts = {}
    for r in rows:
        for f in r["flags"]:
            flag_counts[f] = flag_counts.get(f, 0) + 1
    found = sum(1 for r in rows if r["has_frame"])
    return {"ok": True, "project_id": project_id, "episode_no": episode_no,
            "shots": len(shots), "frames_found": found, "frames_missing": len(missing),
            "missing": sorted(missing), "geometry": bool(geometry),
            "geometry_available": any(r["feat"].get("geometry") for r in rows),
            "counts": counts, "flag_counts": flag_counts, "rows": rows}


def summary(project_id, episode_no=None):
    r = audit(project_id, episode_no)
    return {"ok": True, "shots": r["shots"], "frames": r["frames_found"],
            "missing": r["frames_missing"], "fail": r["counts"]["fail"],
            "suspect": r["counts"]["suspect"], "geometry": r["geometry_available"]}
