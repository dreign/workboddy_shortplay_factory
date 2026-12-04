"""首帧图：用 Qwen-Image-2.1 逐镜生成"这一镜的第一帧"。

为什么单独做一层而不是复用视频工作流：

- H3 参考生视频吃的是 2 张定妆图 + 提示词，**没有首帧输入**，观众看到的第 1 帧
  其实是模型自由发挥的构图，人物站位、光线、道具都可能跟前后镜不连。
- Qwen-Image-2.1 支持多参考图（最多 16 张自动增长槽），把同一组定妆图喂进去，
  再按镜头描述写"首帧定格"，就能先得到一张可控的静帧：审片时看构图、看身份，
  后续图生视频或人工补拍也有依据。

本模块只负责"算出工作流 + 收图落库"，排队执行仍在 worker 里，
这样重启恢复、失败重投、串行队列这些既有能力不用重写一遍。

实测配方（2026-12-01，本机 ComfyUI 0.46.3）：
UNETLoader(Qwen/qwen_image_2.1_turbo_int8_convrot) → QwenImage21Cache
→ TextEncodeQwenImage21(qwen3vl_8b, type=qwen_image) → CFGGuider(cfg=1.0)
→ SamplerCustomAdvanced(euler + 8 步 ManualSigmas) → VAEDecode(qwen_image_2.1_vae_bf16)
→ SaveImage。两张定妆图经 images.image_1 / image_2 自动增长槽进入编码器。
"""
from __future__ import annotations

import os
import random
import re
import shutil
import time

from . import atomicio, config, db, era_lock, lookdev

# 8 步蒸馏配方：turbo 模型官方给的就是这一串（含末尾 0）
SIGMAS_8 = "1.0, 0.978453, 0.95418, 0.926626, 0.89508, 0.845148, 0.704534, 0.414568, 0"

NEGATIVE = (
    "模糊, 低清晰度, 过曝, 死黑, 噪点, 畸形肢体, 多余的手指, 面部崩坏, 五官扭曲, "
    "水印, 字幕, 文字, logo, 边框, 分屏, 拼贴, 二次元, 插画"
)

MAX_REF = 8   # 节点模板只铺 8 个 LoadImage；再多也超过"两三个人 + 场景"的实际需要


# ---------------- 路径 ----------------

def folder(project):
    ep = project.get("episode") or project["id"]
    return os.path.join(config.COMFY_OUTPUT, "短剧", "首帧", str(ep))


def rel_path(project, code):
    ep = project.get("episode") or project["id"]
    return f"短剧/首帧/{ep}/{code}.png"


def _exists(rel):
    if not rel:
        return False
    rel = rel.replace("\\", "/").lstrip("/")
    for root in (config.COMFY_INPUT, config.COMFY_OUTPUT):
        p = os.path.join(root, rel)
        if os.path.isfile(p):
            return True
    return False


# ---------------- 提示词 ----------------

def _clean(text):
    return re.sub(r"\s+", " ", str(text or "")).strip().strip("。;；,，")


def refs_of(shot, use_scene=None):
    """参考图去重后的清单。

    单人镜的 A/B 槽会被 autofill 写成同一张定妆图，原样塞两个槽会让模型
    在画面里画两个人；所以按文件名去重，同一个角色只出现一次。
    """
    if use_scene is None:
        use_scene = config.FIRSTFRAME_USE_SCENE
    order = ["ref_a", "ref_b"] + (["ref_scene"] if use_scene else [])
    out = []
    for key in order:
        fn = (shot.get(key) or "").replace("\\", "/")
        if fn and fn not in out and _exists(fn):
            out.append(fn)
    return out[:MAX_REF]


PERSON_HINTS = (
    "叉腰", "站", "坐", "走", "跑", "看", "说", "问", "喊", "叫", "抬", "转身",
    "低头", "抬头", "攥", "握", "推", "抱", "扶", "跪", "哭", "笑", "瞪", "指",
    "拍", "递", "抢", "追", "冲", "盯", "皱眉", "咬牙", "叹", "愣", "点头",
)


def has_person(project, shot):
    """这一镜里有没有人。

    分镜正文往往只有一句话（"张桂兰叉腰，居高临下，尖声"），没有参考图时
    如果一律按空镜写提示词，模型要么不给人、要么自己编一个路人对不上号。
    这里先按项目人物名 + 常见动作词判断，再决定锁人还是锁景。
    """
    body = shot.get("body") or ""
    if any(h in body for h in PERSON_HINTS):
        return True
    pid = project.get("id")
    if not pid:
        return False
    names = [r.get("name") or "" for r in
             db.rows("SELECT name FROM assets WHERE project_id=? AND kind='character'", (pid,))]
    return any(n and n in body for n in names)


def lock_line(refs, shot, person=None):
    """把参考图讲清楚：第几张是谁、必须保持一致。"""
    if not refs:
        if person:
            return "人物造型按镜头描述塑造：只保留描述中提到的人物与人数，不要出现无关路人"
        # 没有人物线索的镜头通常是空镜/过渡镜。不加这句，模型会自己编一个主角坐进去
        # （实测「空荡的村委办公室」被画成一个大爷端坐），与分镜对不上。
        return "画面以空间与陈设为主，不出现无法确定身份的人物特写"
    names = []
    for i, _ in enumerate(refs, start=1):
        names.append(f"<image{i}>")
    if len(refs) == 1:
        return (f"人物形象严格沿用{names[0]}（同一张脸、同一发型与体型，不要换人），"
                "画面里只保留这一位主要人物")
    if len(refs) >= 2:
        line = (f"人物形象严格沿用{names[0]}与{names[1]}：两人面部、发型、体型、"
                "服装款式与配色都保持与参考图一致，不要互换、不要多出第三个人")
        if len(refs) >= 3:
            line += f"；场景形态与陈设沿用{names[2]}"
        return line


def prompt_text(project, shot, refs=None, tail_no=None):
    """首帧提示词：风格前缀 + 竖屏单帧 + 镜头内容 + 景别机位 + 参考图锁定。

    tail_no 是上一镜尾帧在所有参考图里的序号（1 起），由 compile() 算好。
    """
    refs = refs if refs is not None else refs_of(shot)
    parts = []
    lock_prefix = era_lock.prefix_zh(project.get("id"), shot.get("episode_no"))
    if lock_prefix:
        parts.append(lock_prefix)
    style = _clean(project.get("style_prefix"))
    if style:
        parts.append(style)
    # 造型/打光预设：未配置时返回空串，既有提示词一字不变
    framing = _clean(lookdev.prefix_zh(project.get("id")))
    if framing:
        parts.append(framing)
    parts.append("竖屏 9:16 单帧画面，电影级写实质感，浅景深，光线与色温统一")
    body = _clean(shot.get("body"))
    if body:
        parts.append(f"画面内容（定格在这一镜的第一帧）：{body}")
    bits = []
    if _clean(shot.get("shot_size")):
        bits.append(f"景别 {_clean(shot.get('shot_size'))}")
    if _clean(shot.get("camera")):
        bits.append(f"机位 {_clean(shot.get('camera'))}")
    if _clean(shot.get("scene")):
        bits.append(f"地点 {_clean(shot.get('scene'))}")
    if bits:
        parts.append("、".join(bits))
    person = has_person(project, shot)
    parts.append(lock_line(refs, shot, person))
    if tail_no:
        # 尾帧只管"接得上"，身份仍由前面的定妆图锁；所以单独一句话，
        # 不让 lock_line 把它当第 N 个角色（否则会把上一镜的人画成两个人）。
        parts.append(f"构图、光线与人物朝向严格沿用上一镜尾帧 <image{tail_no}>："
                     "同一场景同一站位，动作顺势接上，不要跳轴、不要换服装")
    if refs or person:
        parts.append("构图干净，人物在中景、位置靠画面中部，主体清晰，不要字幕与贴纸")
    else:
        parts.append("构图干净，主体清晰，不要字幕与贴纸")
    # 群演卡：不占参考图槽，只编译成一句文字约束。没建卡 / 没命中时
    # 不追加任何字符，既有提示词一字不变。
    try:
        from . import groupcast
        hit = [w for w in groupcast.names(project.get("id"))
               if w and w in (_clean(shot.get("body")) + (shot.get("dialogue") or ""))]
        for ln in groupcast.lines(project.get("id"), hit):
            parts.append(ln)
    except Exception:
        pass
    return "。".join(p for p in parts if p) + "。"


# ---------------- 工作流 ----------------

def _seed_of(project, seed):
    if seed is None:
        seed = project.get("seed")
    try:
        seed = int(seed)
    except (TypeError, ValueError):
        seed = -1
    if seed < 0:
        seed = random.randint(0, 2 ** 31 - 1)
    return seed


def compile(project, shot, width=None, height=None, seed=None, prefix=None,
            refs=None, use_scene=None, tail_ref=None):
    """返回可提交的 ComfyUI api（含 _sd_studio 说明）。

    tail_ref 是 continuity.tail_ref() 给的上一镜尾帧相对路径；放在参考图最后，
    提示词里用 <imageN> 单独说明"接构图/光线"，不参与身份锁定。
    """
    refs = list(refs if refs is not None else refs_of(shot, use_scene))
    tail_no = None
    if tail_ref and tail_ref not in refs:
        if len(refs) >= MAX_REF:
            refs = refs[:MAX_REF - 1] + [tail_ref]
        else:
            refs.append(tail_ref)
    if tail_ref and tail_ref in refs:
        tail_no = refs.index(tail_ref) + 1
    w = int(width or config.FIRSTFRAME_W)
    h = int(height or config.FIRSTFRAME_H)
    sd = _seed_of(project, seed)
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
            "clip": ["3", 0], "prompt": prompt_text(project, shot, refs[:-1] if tail_no else refs, tail_no),
            "negative_prompt": NEGATIVE, "resolution": config.FIRSTFRAME_REF_RES,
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
            "filename_prefix": prefix or f"短剧/首帧/{project.get('episode') or project['id']}/{shot['code']}"}},
    }
    for i, ref in enumerate(refs, start=1):
        nid = str(20 + i)
        p[nid] = {"class_type": "LoadImage", "inputs": {"image": ref}}
        # 自动增长输入在 API 里就是点号键：images.image_1 → [节点, 槽]
        p["6"]["inputs"][f"images.image_{i}"] = [nid, 0]

    sig = config.FIRSTFRAME_SIGMAS or SIGMAS_8
    return {
        "prompt": p,
        "_sd_studio": {
            "template": "qwen_firstframe",
            "model": "Qwen-Image-2.1 Turbo",
            "shot": shot["code"],
            "resolution": f"{w}x{h}",
            "steps": max(1, len([x for x in sig.split(",") if x.strip()]) - 1),
            "sampler": config.FIRSTFRAME_SAMPLER,
            "refs": len(refs),
            "continuity": bool(tail_no),
        },
    }


def spec(api):
    """给界面看的一行说明（界面实际读的是 media.spec，这里留给调试与测试用）。"""
    meta = (api or {}).get("_sd_studio") or {}
    return {
        "model": meta.get("model") or "Qwen-Image-2.1",
        "resolution": meta.get("resolution"),
        "steps": meta.get("steps"),
        "sampler": meta.get("sampler"),
        "refs": meta.get("refs"),
    }


# ---------------- 收图 ----------------

def collect(project, code):
    """把这一镜最新的一张首帧另存成 <code>.png，返回可访问的相对路径。

    SaveImage 每次都会加 _00001_ 序号，永远不会撞名；界面上要一个稳定地址，
    所以按 mtime 取最新那张复制成 <code>.png，带序号的原图保留作回溯。
    """
    folder_ = folder(project)
    if not os.path.isdir(folder_):
        return None
    cands = [
        os.path.join(folder_, f) for f in os.listdir(folder_)
        if f.startswith(code) and f.lower().endswith((".png", ".webp", ".jpg"))
    ]
    if not cands:
        return None
    newest = max(cands, key=os.path.getmtime)
    dst = os.path.join(folder_, code + ".png")
    if os.path.abspath(newest) != os.path.abspath(dst):
        shutil.copy2(newest, dst)
    rel = rel_path(project, code)
    return rel if os.path.isfile(dst) else None


def archive(project, codes):
    """重生成前把旧首帧挪进 _stale，保留历史版本。"""
    if isinstance(codes, str):
        codes = [codes]
    folder_ = folder(project)
    if not os.path.isdir(folder_):
        return []
    stamp = db.now().replace("-", "").replace(":", "").replace("T", "_")[:15]
    moved = []
    for code in codes:
        src = os.path.join(folder_, code + ".png")
        if not os.path.isfile(src):
            continue
        dest_dir = os.path.join(folder_, "_stale")
        os.makedirs(dest_dir, exist_ok=True)
        dst = os.path.join(dest_dir, f"{code}.{stamp}.png")
        shutil.move(src, dst)
        moved.append(dst)
    return moved


def candidate_folder(project):
    """候选图目录：与正式图同集，但独立一层，生成不覆盖正式首帧。"""
    return os.path.join(folder(project), "_candidates")


def collect_candidate(project, code, task_id):
    """把这一镜最新出图复制成候选，登记到 frame_candidates，不碰 shots.first_frame。

    返回候选行；SaveImage 的带序号原图仍在正式目录作回溯，候选是它的稳定副本。
    """
    folder_ = folder(project)
    if not os.path.isdir(folder_):
        return None
    cands = [
        os.path.join(folder_, f) for f in os.listdir(folder_)
        if f.startswith(code) and f.lower().endswith((".png", ".webp", ".jpg"))
        and not f.endswith(".png.png")
    ]
    if not cands:
        return None
    newest = max(cands, key=os.path.getmtime)
    cd = candidate_folder(project)
    os.makedirs(cd, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    dst = os.path.join(cd, "%s_%s.png" % (code, stamp))
    shutil.copy2(newest, dst)
    ep = project.get("episode") or project["id"]
    rel = "短剧/首帧/%s/_candidates/%s" % (ep, os.path.basename(dst))
    cid = db.new_id("fc")
    db.execute(
        "INSERT INTO frame_candidates(id,project_id,shot_code,path,task_id,state,created_at) "
        "VALUES(?,?,?,?,?,'pending',?)",
        (cid, project["id"], code, rel, task_id, db.now()),
    )
    return db.one("SELECT * FROM frame_candidates WHERE id=?", (cid,))


def candidates(project_id, code=None, limit=60):
    """候选列表（新→旧），带文件存在性，界面显示缩略图。"""
    sql = "SELECT * FROM frame_candidates WHERE project_id=?"
    args = [project_id]
    if code:
        sql += " AND shot_code=?"
        args.append(code)
    sql += " ORDER BY created_at DESC LIMIT ?"
    args.append(limit)
    rows = db.rows(sql, tuple(args))
    for r in rows:
        r["exists"] = bool(db_resolve(r["path"]))
        r["url"] = ("/api/file?p=" + r["path"].replace("\\", "/")) if r["exists"] else None
    return rows


def db_resolve(rel):
    from . import media
    return media.resolve(rel)


def adopt(project_id, cid):
    """采用候选：先归档旧首帧，再把候选复制成正式的 <code>.png。"""
    row = db.one("SELECT * FROM frame_candidates WHERE id=? AND project_id=?", (cid, project_id))
    if not row:
        raise ValueError("候选不存在")
    if not db_resolve(row["path"]):
        raise ValueError("候选图文件已丢失")
    code, rel = row["shot_code"], row["path"]
    project = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
    if not project:
        raise ValueError("项目不存在")
    archive(project, [code])                       # 旧图进 _stale
    src = db_resolve(rel)
    dst = os.path.join(folder(project), code + ".png")
    atomicio.copy_file(src, dst)   # 临时文件 + os.replace：中断不会留下半张首帧
    ep = project.get("episode") or project["id"]
    formal = "短剧/首帧/%s/%s.png" % (ep, code)
    save(project_id, code, formal)                 # 写 shots.first_frame
    db.execute("UPDATE frame_candidates SET state='adopted' WHERE id=?", (cid,))
    # 其余同镜候选标 discarded，避免界面上几十张都可点采用
    db.execute("UPDATE frame_candidates SET state='discarded' "
               "WHERE project_id=? AND shot_code=? AND id<>? AND state='pending'",
               (project_id, code, cid))
    db.audit("firstframe_adopt", project_id, cid, {"shot": code, "from": rel, "formal": formal})
    return {"code": code, "path": formal, "url": "/api/file?p=" + formal.replace("\\", "/")}


def discard(project_id, cid):
    row = db.one("SELECT id FROM frame_candidates WHERE id=? AND project_id=?", (cid, project_id))
    if not row:
        raise ValueError("候选不存在")
    db.execute("UPDATE frame_candidates SET state='discarded' WHERE id=?", (cid,))
    return {"ok": True}


def save(project_id, code, rel):
    db.execute(
        "UPDATE shots SET first_frame=?, first_frame_at=?, updated_at=? "
        "WHERE project_id=? AND code=?",
        (rel, db.now(), db.now(), project_id, code),
    )
