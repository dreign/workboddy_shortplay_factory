"""媒体服务与参数解析：给界面提供可预览的图片/视频、缩略图和逐镜详细数据。

ComfyUI 的 input / output 目录不在 Web 根下，浏览器拿不到，所以这里做三件事：
1. 路径白名单解析（只允许 COMFY_INPUT / COMFY_OUTPUT 内的文件）；
2. HTTP Range 支持（视频要能拖动进度条）；
3. 从任务 params_json 里把"用了什么模型、什么采样、几步、多大、多久"抽出来。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess

from . import assetimage, comfy, config, db, era_lock, guide, review, scriptcheck

MIME = {
    ".mp4": "video/mp4",
    ".webm": "video/webm",
    ".mov": "video/quicktime",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
}

BROWSER = shutil.which("ffmpeg") is not None
FFPROBE = shutil.which("ffprobe")

_probe_cache = {}


def resolve(rel):
    """把相对路径解析成绝对路径；不在 input/output 之内的一律拒绝。"""
    if not rel:
        return None
    rel = rel.replace("\\", "/").lstrip("/")
    cands = []
    if os.path.isabs(rel):
        cands.append(rel)
    else:
        cands.append(os.path.join(config.COMFY_OUTPUT, rel))
        cands.append(os.path.join(config.COMFY_INPUT, rel))
        cands.append(os.path.join(config.DATA, rel))
    roots = [
        os.path.realpath(config.COMFY_OUTPUT),
        os.path.realpath(config.COMFY_INPUT),
        os.path.realpath(config.DATA),
    ]
    for p in cands:
        rp = os.path.realpath(p)
        if any(rp == r or rp.startswith(r + os.sep) for r in roots) and os.path.isfile(rp):
            return rp
    return None


def mime_of(path):
    return MIME.get(os.path.splitext(path)[1].lower(), "application/octet-stream")


def serve(handler, path, range_header=None):
    """带 Range 的文件响应，供 <video> 拖动进度使用。"""
    size = os.path.getsize(path)
    ctype = mime_of(path)
    start, end = 0, size - 1
    partial = False
    if range_header and range_header.startswith("bytes="):
        m = re.match(r"bytes=(\d*)-(\d*)", range_header.strip())
        if m:
            if m.group(1):
                start = int(m.group(1))
                if m.group(2):
                    end = min(int(m.group(2)), size - 1)
            elif m.group(2):
                start = max(0, size - int(m.group(2)))
            if start > end or start >= size:
                handler.send_response(416)
                handler.send_header("Content-Range", f"bytes */{size}")
                handler.end_headers()
                return
            partial = True

    length = end - start + 1
    handler.send_response(206 if partial else 200)
    handler.send_header("Content-Type", ctype)
    handler.send_header("Content-Length", str(length))
    handler.send_header("Accept-Ranges", "bytes")
    handler.send_header("Cache-Control", "public, max-age=600")
    if partial:
        handler.send_header("Content-Range", f"bytes {start}-{end}/{size}")
    handler.end_headers()
    with open(path, "rb") as f:
        f.seek(start)
        left = length
        while left > 0:
            chunk = f.read(min(256 * 1024, left))
            if not chunk:
                break
            handler.wfile.write(chunk)
            left -= len(chunk)


def thumb(video_path):
    """用 ffmpeg 抽一帧当封面，按 文件+mtime 缓存。"""
    if not BROWSER or not os.path.isfile(video_path):
        return None
    st = os.stat(video_path)
    key = hashlib.sha1(f"{video_path}:{st.st_size}:{st.st_mtime}".encode()).hexdigest()[:20]
    out_dir = os.path.join(config.DATA, "thumbs")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, key + ".jpg")
    if os.path.isfile(out) and os.path.getsize(out) > 0:
        return out
    for ss in ("0.3", "0"):
        cmd = [
            "ffmpeg", "-y", "-loglevel", "error", "-ss", ss, "-i", video_path,
            "-frames:v", "1", "-vf", "scale=480:-2", "-q:v", "4", out,
        ]
        try:
            subprocess.run(cmd, check=True, timeout=30,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            continue
        if os.path.isfile(out) and os.path.getsize(out) > 0:
            return out
    return None


def probe(path):
    """读视频规格，按 路径+mtime 缓存，避免每次刷新都起进程。"""
    if not path or not FFPROBE or not os.path.isfile(path):
        return {}
    st = os.stat(path)
    key = (path, st.st_size, st.st_mtime)
    if key in _probe_cache:
        return _probe_cache[key]
    info = {"bytes": st.st_size, "mtime": int(st.st_mtime)}
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries",
             "stream=codec_type,width,height,r_frame_rate,nb_frames,codec_name,channels,sample_rate"
             ":format=duration", "-of", "json", path],
            check=True, timeout=20, capture_output=True, text=True,
        ).stdout
        d = json.loads(out)
        for s in d.get("streams", []):
            if s.get("codec_type") == "video" and "width" not in info:
                info.update(width=s.get("width"), height=s.get("height"),
                            frames=int(s.get("nb_frames") or 0), vcodec=s.get("codec_name"))
                fps = s.get("r_frame_rate") or "0/1"
                try:
                    n, dd = fps.split("/")
                    info["fps"] = round(int(n) / max(1, int(dd)), 3)
                except Exception:
                    pass
            elif s.get("codec_type") == "audio" and "acodec" not in info:
                info.update(acodec=s.get("codec_name"), channels=s.get("channels"),
                            sample_rate=s.get("sample_rate"))
        info["duration"] = round(float(d.get("format", {}).get("duration") or 0), 3)
    except Exception as e:
        info["probe_error"] = str(e)[:200]
    _probe_cache[key] = info
    return info


# ---------- 从工作流里抽参数 ----------

def _nodes(api):
    return (api or {}).get("prompt", api or {})


def _input(p, node_id, key=None, default=None):
    n = p.get(str(node_id)) or {}
    v = (n.get("inputs") or {}).get(key) if key else None
    return default if v is None else v


def spec(api):
    """把 ComposeUI 提交的 api 工作流还原成人类可读的"用了什么"。"""
    p = _nodes(api)
    out = {"prompt": "", "models": [], "sampler": None, "steps": None,
           "width": None, "height": None, "seed": None, "fps": None,
           "frames": None, "nodes": len(p), "refs": 0}

    for n in p.values():
        ct = n.get("class_type") or ""
        inp = n.get("inputs") or {}
        if ct in ("PrimitiveStringMultiline", "easy promptLine") and not out["prompt"]:
            out["prompt"] = inp.get("value") or inp.get("prompt") or ""
        elif ct == "CLIPTextEncode" and not out["prompt"]:
            out["prompt"] = inp.get("text") or ""
        elif ct == "TextEncodeQwenImage21" and not out["prompt"]:
            # 首帧工作流把提示词放在这个节点上
            out["prompt"] = inp.get("prompt") or ""

    for n in p.values():
        ct = n.get("class_type") or ""
        inp = n.get("inputs") or {}
        if ct == "UNETLoader":
            out["models"].append({"role": "UNET", "name": inp.get("unet_name"),
                                  "dtype": inp.get("weight_dtype")})
        elif ct == "LoraLoaderModelOnly":
            out["models"].append({"role": "LoRA", "name": inp.get("lora_name"),
                                  "strength": inp.get("strength_model")})
        elif ct == "CLIPLoader":
            out["models"].append({"role": "文本编码器", "name": inp.get("clip_name")})
        elif ct == "VAELoader":
            out["models"].append({"role": "VAE", "name": inp.get("vae_name")})
        elif ct == "KSamplerSelect":
            out["sampler"] = inp.get("sampler_name")
        elif ct == "ManualSigmas":
            raw = inp.get("sigmas") or ""
            if isinstance(raw, str) and raw.strip():
                out["steps"] = max(1, len([x for x in raw.split(",") if x.strip()]) - 1)
        elif ct == "BasicScheduler" and out["steps"] is None:
            out["steps"] = inp.get("steps")
        elif ct == "LoadImage":
            out["refs"] = (out.get("refs") or 0) + 1
        elif ct == "RandomNoise":
            out["seed"] = inp.get("noise_seed")
        elif ct == "EmptyLatentImage":
            # 图片工作流（首帧）没有 PrimitiveInt，宽高在空 latent 节点上
            out["width"] = inp.get("width")
            out["height"] = inp.get("height")
        elif ct == "CreateVideo":
            out["fps"] = inp.get("fps")

    for n in p.values():
        if n.get("class_type") == "MiniMaxH3ReferenceToVideo":
            inp = n.get("inputs") or {}
            for k in ("width", "height"):
                v = inp.get(k)
                if isinstance(v, list) and len(v) == 2:
                    out[k] = _input(p, v[0], "value")
                elif isinstance(v, int):
                    out[k] = v
            ln = inp.get("length")
            if isinstance(ln, list):
                out["frames"] = _input(p, ln[0], "value")
            if out["width"] is None:
                for x in p.values():
                    if x.get("class_type") == "PrimitiveInt" and out["width"] is None:
                        pass
    if not out["width"]:
        ints = [n["inputs"].get("value") for n in p.values()
                if n.get("class_type") == "PrimitiveInt"]
        big = [v for v in ints if isinstance(v, int) and v > 100]
        if len(big) >= 2:
            out["width"], out["height"] = big[0], big[1]
    return out


def media_of(task, base_dir_name=""):
    """从任务的 outputs_json 里取出成片列表，补上可访问的 url。"""
    if not task:
        return []
    try:
        outputs = json.loads(task.get("outputs_json") or "{}")
    except Exception:
        return []
    items = []
    for node_out in outputs.values():
        for key in ("videos", "gifs", "images"):
            for it in node_out.get(key) or []:
                if not isinstance(it, dict) or not it.get("filename"):
                    continue
                sub = (it.get("subfolder") or "").replace("\\", "/").strip("/")
                fn = it["filename"]
                # 优先用 worker.stabilize() 留下的 <code>.mp4：响度对齐、
                # AI 角标都烧在这份上，带序号的原片只作回溯。
                m = re.match(r"([A-Za-z0-9]+_S\d+)", fn)
                if m:
                    stable_rel = "/".join(x for x in (sub, m.group(1) + ".mp4") if x)
                    if resolve(stable_rel):
                        fn = m.group(1) + ".mp4"
                rel = "/".join(x for x in (sub, fn) if x)
                full = resolve(rel)
                if not full:
                    continue
                entry = {
                    "name": fn,
                    "rel": rel,
                    "url": "/api/file?p=" + rel,
                    "thumb": "/api/thumb?p=" + rel if full.lower().endswith((".mp4", ".webm", ".mov")) else "/api/file?p=" + rel,
                }
                entry.update(probe(full))
                items.append(entry)
    items.sort(key=lambda x: x.get("mtime") or 0, reverse=True)
    return items


def _elapsed(task):
    if not task:
        return None
    a, b = task.get("created_at"), task.get("updated_at")
    if not a or not b:
        return None
    try:
        from datetime import datetime
        d = datetime.fromisoformat(b) - datetime.fromisoformat(a)
        return round(d.total_seconds(), 1)
    except Exception:
        return None


def _latest(tasks, kind, code):
    hit = [t for t in tasks if t["kind"] == kind and t.get("shot_code") == code]
    hit.sort(key=lambda t: t.get("created_at") or "", reverse=True)
    for t in hit:
        if t["status"] == "success" and t.get("outputs_json"):
            return t
    return hit[0] if hit else None



# ---------------- 九段式流程 / 资产血缘 / 质检 ----------------

# 社区共识的九段式主线（调研报告第五章），程序内用同一套编号与名称。
STAGES = [
    ("ingest", "素材 ingest"),
    ("script", "分集与剧本"),
    ("assets", "资产设定"),
    ("storyboard", "分镜与时间轴"),
    ("bind", "首帧与参考绑定"),
    ("generate", "逐镜视频生成"),
    ("audio", "配音与音效"),
    ("compose", "拼接与包装"),
    ("qa", "质检与出包"),
]

ROLE_REF = {"char_a": "ref_a", "char_b": "ref_b", "scene": "ref_scene", "prop": "ref_scene"}
ROLE_NAME = {"char_a": "角色A", "char_b": "角色B", "scene": "场景", "prop": "道具"}
KIND_NAME = {"character": "人物", "scene": "环境", "prop": "道具"}


def _qa_items():
    from .qa import ITEMS
    return ITEMS


def qa_map(shot_codes):
    """每个镜头每项质检的最近一次结果（qa_items 是追加表，这里取最新）。"""
    if not shot_codes:
        return {}
    ph = ",".join("?" * len(shot_codes))
    rows = db.rows(
        "SELECT * FROM qa_items WHERE shot_code IN (%s) ORDER BY checked_at, id" % ph,
        tuple(shot_codes),
    )
    latest = {}
    for r in rows:
        latest[(r["shot_code"], r["item"])] = r
    out = {}
    for (code, item), r in latest.items():
        out.setdefault(code, {})[item] = {
            "passed": bool(r["passed"]),
            "note": r.get("note") or "",
            "checked_at": r.get("checked_at"),
            "source": r.get("source") or "manual",
        }
    return out


def asset_lineage(assets, shots, links=None):
    """资产被哪些镜头引用（血缘）：绑定表优先，参考图文件名兜底。"""
    bind = {}
    for ln in links or []:
        bind.setdefault((ln["shot_id"], ln["asset_id"]), []).append(ln.get("slot") or "")
    for a in assets:
        role = a.get("role") or ""
        field = ROLE_REF.get(role, "ref_scene")
        fn = (a.get("filename") or "").replace("\\", "/")
        used = []
        slots = set()
        for s in shots:
            hit = bind.get((s["id"], a["id"]))
            if hit:
                used.append(s["code"])
                slots.update(x for x in hit if x)
                continue
            ref = (s.get(field) or "").replace("\\", "/")
            if fn and ref and ref == fn:
                used.append(s["code"])
                slots.add(field)
        a["used_by"] = used
        a["used_count"] = len(used)
        a["bound"] = a["id"] in {k[1] for k in bind}
        a["slots"] = sorted(slots)
        a["kind"] = a.get("kind") or ("character" if role in ("char_a", "char_b")
                                      else ("prop" if role == "prop" else "scene"))
        a["kind_name"] = KIND_NAME.get(a["kind"], a["kind"])
        # 场景/道具槽当前是否真的参与编译（config.USE_SCENE_REF），避免"登记了却没用上"看不出来
        a["active"] = True if field in ("ref_a", "ref_b") else bool(config.USE_SCENE_REF)
        a["role_name"] = ROLE_NAME.get(role, role)
        a["slot"] = {"ref_a": "槽 A", "ref_b": "槽 B", "ref_scene": "场景槽"}.get(field, field)
        a["kind_slot"] = "角色锚" if role in ("char_a", "char_b") else (
            "场景锚" if role == "scene" else "道具锚")
    return assets


def pipeline(project, shots, assets, tasks, qmap):
    """把九段流程换算成"这一集现在走到哪一步"，供界面展示。"""
    total = len(shots)
    as_total = len(assets)
    as_ok = sum(1 for a in assets if a.get("exists"))
    as_ph = sum(1 for a in assets if not (a.get("filename") or "").strip())
    refs_ok = sum(1 for s in shots if s.get("ref_a_exists") and s.get("ref_b_exists"))
    ff_ok = sum(1 for s in shots if s.get("first_frame_exists"))
    rendered = sum(1 for s in shots if (s.get("render") or {}).get("status") == "success")
    approved = sum(1 for s in shots if s.get("preview_status") == "approved")
    qa_pass = sum(1 for s in shots if s.get("qa_status") == "pass")
    qa_fail = sum(1 for s in shots if s.get("qa_status") == "fail")
    qa_checked = sum(1 for s in shots if s.get("qa_status") in ("pass", "fail"))
    row = db.one("SELECT COUNT(*) AS c FROM audit WHERE project_id=? AND action='export'", (project["id"],))
    exported = int((row or {}).get("c") or 0)
    has_dialogue = sum(1 for s in shots if (s.get("dialogue") or "").strip())
    qc = scriptcheck.summarize(project["id"]) or {}

    def stage(key, status, metric, note):
        return {"key": key, "name": dict(STAGES)[key], "status": status, "metric": metric, "note": note}

    return [
        stage("ingest",
              "done" if qc.get("chars") and not qc.get("error")
              else ("partial" if qc.get("chars") else "todo"),
              f"{qc.get('episodes', 0)} 集 · {qc.get('chars', 0):,} 字 · 体检 {qc.get('score', 0)} 分"
              if qc.get("chars") else "没有剧本正文",
              "剧本已入库并按 41 条规则逐条给集号/行号；语感、动机、史实仍需人读"),
        stage("script", "partial" if total else "todo", f"{total} 镜已结构化",
              "四幕/分集/钩子未建模，镜头表人工维护"),
        stage("assets", "done" if total and as_ok == as_total else ("partial" if as_total and (as_ok or as_ph) else "todo"),
              f"{as_total} 项已登记 · {as_ok} 有图 · {as_ph} 占位",
              "人物/环境/道具在项目内统一管理；缺图的可一键用 Qwen-Image-2.1 按描述出初稿"
              "（人物定妆 / 场景空镜 / 道具静物），不满意的再人工替换"),
        stage("storyboard", "done" if total else "todo", f"{total} 镜 · {round(sum(float(s.get('seconds') or 0) for s in shots), 1)}s",
              "镜号/景别/台词/音效在镜头表里，运镜靠提示词文本"),
        stage("bind", "partial" if refs_ok else "todo",
              f"{refs_ok}/{total} 镜双参考就位 · {ff_ok}/{total} 镜首帧",
              "两角色参考槽启用，场景槽关闭（USE_SCENE_REF=0）；首帧由 Qwen-Image-2.1 按同一组参考图逐镜生成"),
        stage("generate", "done" if total and rendered == total else ("partial" if rendered else "todo"),
              f"{rendered}/{total} 镜出片",
              "生产档单镜直出，单卡串行"),
        stage("audio", "partial" if rendered else "todo", f"{has_dialogue}/{total} 镜有台词",
              "音轨随 H3 原生生成；TTS / SFX / -18 LUFS 对齐未接入"),
        stage("compose", "manual", "手工 ffmpeg",
              "整集拼接、转场、字幕、片头尾未进程序"),
        stage("qa", "done" if total and qa_pass == total else ("partial" if qa_checked else "todo"),
              f"{qa_pass} 通过 / {qa_fail} 不通过 / {total - qa_checked} 未检",
              "五项人工勾选，无自动测量；交付包已导出 %d 次" % exported),
    ]


def qa_frames(project_id):
    """已落盘的抽帧（只列文件，不在 overview 里跑 ffmpeg）。"""
    out = {}
    qdir = os.path.join(config.DATA, "qa_frames")
    if not os.path.isdir(qdir):
        return out
    shots = db.rows("SELECT code FROM shots WHERE project_id=?", (project_id,))
    codes = {s["code"] for s in shots}
    for fn in sorted(os.listdir(qdir)):
        code = re.sub(r"_\d+\.(jpg|png|webp)$", "", fn, flags=re.I)
        if code in codes and fn.lower().endswith((".jpg", ".png", ".webp")):
            out.setdefault(code, []).append("/api/qa/frame?name=" + fn)
    return out


def queue_snapshot():
    """R2：把 ComfyUI 跑/等队列翻译给界面，区分本程序与人工提交的任务。"""
    empty = {"ok": False, "running": [], "pending": [], "ahead": 0,
             "mine": 0, "total": 0, "error": ""}
    try:
        raw = comfy.queue()
    except Exception as e:
        return {**empty, "error": str(e)[:160]}

    def row(item, state):
        pid = item[1] if len(item) > 1 and isinstance(item[1], str) else ""
        extra = item[3] if len(item) > 3 and isinstance(item[3], dict) else {}
        cid = extra.get("client_id") or ""
        prompt = item[2] if len(item) > 2 and isinstance(item[2], dict) else {}
        classes = sorted({n.get("class_type") for n in prompt.values()
                          if isinstance(n, dict) and n.get("class_type")})
        return {
            "prompt_id": pid, "client_id": cid,
            "source": "studio" if cid.startswith("sd_studio_") else "external",
            "state": state, "nodes": len(prompt), "classes": classes[:6],
        }

    running = [row(x, "running") for x in raw.get("queue_running") or []]
    pending = [row(x, "pending") for x in raw.get("queue_pending") or []]
    allq = running + pending
    mine_idx = next((i for i, x in enumerate(allq) if x["source"] == "studio"), None)
    return {
        "ok": True, "running": running, "pending": pending,
        "mine": sum(1 for x in allq if x["source"] == "studio"),
        "total": len(allq),
        # 有我方任务：它前面有几个；没有我方任务：整个队列都在挡路
        "ahead": mine_idx if mine_idx is not None else len(allq),
        "error": "",
    }


def overview(project_id):
    project = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
    if not project:
        return None
    shots = db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (project_id,))
    assets = db.rows("SELECT * FROM assets WHERE project_id=? ORDER BY kind, role", (project_id,))
    tasks = db.rows("SELECT * FROM tasks WHERE project_id=? ORDER BY created_at DESC", (project_id,))
    links = db.rows("SELECT * FROM shot_assets WHERE project_id=?", (project_id,))

    for a in assets:
        fn = a.get("filename") or ""
        full = resolve(fn)
        a["url"] = ("/api/file?p=" + fn.replace("\\", "/")) if full else None
        a["exists"] = bool(full)
        if full:
            a.update({k: v for k, v in probe(full).items() if k in ("width", "height", "bytes")})
        # 资产图任务（Qwen-Image-2.1）；tasks.shot_code 对资产任务存的是素材代号
        at = _latest(tasks, "asset", a.get("code") or a["id"])
        a["image"] = None
        if at:
            try:
                params = json.loads(at.get("params_json") or "{}")
            except Exception:
                params = {}
            a["image"] = {
                "task_id": at["id"], "status": at["status"],
                "created_at": at.get("created_at"), "updated_at": at.get("updated_at"),
                "elapsed": _elapsed(at), "error": at.get("error"),
                "spec": assetimage.spec(params.get("api") or {}),
            }
        a["image_at"] = a.get("image_at")

    # 文件名 → 素材：参考槽里只存路径，界面要显示"这是谁"
    by_file = {(a.get("filename") or "").replace("\\", "/"): a
               for a in assets if a.get("filename")}

    for s in shots:
        for kind in ("preview", "render", "firstframe"):
            t = _latest(tasks, kind, s["code"])
            s[kind] = None
            if not t:
                continue
            try:
                params = json.loads(t.get("params_json") or "{}")
            except Exception:
                params = {}
            s[kind] = {
                "task_id": t["id"], "status": t["status"],
                "prompt_id": t.get("prompt_id"),
                "created_at": t.get("created_at"), "updated_at": t.get("updated_at"),
                "elapsed": _elapsed(t), "error": t.get("error"),
                "spec": spec(params.get("api") or {}),
                "media": media_of(t),
            }
        for ref in ("ref_a", "ref_b", "ref_scene"):
            fn = s.get(ref) or ""
            s[ref + "_url"] = ("/api/file?p=" + fn.replace("\\", "/")) if resolve(fn) else None
            s[ref + "_exists"] = bool(resolve(fn))
            owner = by_file.get(fn.replace("\\", "/")) if fn else None
            s[ref + "_asset"] = ({"id": owner["id"], "name": owner["name"],
                                  "code": owner.get("code"), "kind": owner.get("kind")}
                                 if owner else None)
        # 人工锁定 / 自动绑定的槽：界面据此标"手动"，重绑时也会跳过
        s["ref_locked"] = int(s.get("ref_locked") or 0)
        s["ref_manual"] = [k for k, bit in (("ref_a", 1), ("ref_b", 2), ("ref_scene", 4))
                           if s["ref_locked"] & bit]
        ff = (s.get("first_frame") or "").replace("\\", "/")
        s["first_frame_url"] = ("/api/file?p=" + ff) if resolve(ff) else None
        s["first_frame_exists"] = bool(resolve(ff))

    # 镜头连贯：只算"接谁、有没有源片"，抽帧留给真正排首帧任务时做
    from . import continuity as _continuity
    ccfg = _continuity.load(project_id)
    cmap = _continuity.plans(project, shots, ccfg) if ccfg.get("enabled") else {}
    for s in shots:
        s["continuity"] = cmap.get(s["code"]) or {
            "enabled": False, "from": None, "ready": False, "reason": "未开启镜头连贯"}

    # 配音：每镜的音轨、合轨成片、台词行（卡片「配音」页与 Web 视图都用）
    from . import dub as _dub
    for s in shots:
        s["dub"] = _dub.get_dub(project_id, s["code"])
        s["dub_muxed_url"] = _dub.muxed_url(project, s)

    qmap = qa_map([s["code"] for s in shots])
    for s in shots:
        s["qa"] = qmap.get(s["code"], {})
        s["qa_status"] = s.get("qa_status") or "pending"
    assets = asset_lineage(assets, shots, links)

    # 树状资源：剧集清单（带镜数/时长）+ 每镜挂的素材，供 Web 视图按集分组
    from . import tree  # 局部导入：tree 依赖 media，避免循环
    episodes = tree.episodes(project_id)
    ep_of = {e["no"]: e for e in episodes}
    amap = {}
    for a in assets:
        for code in a["used_by"]:
            amap.setdefault(code, []).append({
                "id": a["id"], "name": a["name"], "kind": a["kind"],
                "kind_name": a["kind_name"],
            })
    for s in shots:
        s["episode"] = ep_of.get(s.get("episode_no") or 0)
        s["assets"] = amap.get(s["code"], [])

    done = [s for s in shots if (s.get("render") or {}).get("status") == "success"]
    ff_done = sum(1 for s in shots if s.get("first_frame_exists"))
    total_s = sum(float(x.get("seconds") or 0) for x in shots)
    cost = sum((s.get("render") or {}).get("elapsed") or 0 for s in shots)
    # 时代越界：剧本正文命中禁用词就打徽章，省得花 GPU 出片后才发现年代错置
    # 时代越界按「这一镜所属剧集」解析：剧集覆盖优先，否则项目默认
    for s in shots:
        text = " ".join(str(s.get(k) or "") for k in ("body", "dialogue", "scene"))
        s["era_hits"] = era_lock.hits(project_id, text, s.get("episode_no"))
        s["era_source"] = era_lock.resolved(project_id, s.get("episode_no"))[1]

    qa_summary = {
        "pass": sum(1 for s in shots if s.get("qa_status") == "pass"),
        "fail": sum(1 for s in shots if s.get("qa_status") == "fail"),
        "pending": sum(1 for s in shots if s.get("qa_status") not in ("pass", "fail")),
        "labels": [{"key": k, "label": v} for k, v in _qa_items()],
    }
    return {
        "project": project,
        "shots": shots,
        "assets": assets,
        "episodes": episodes,
        "library": {
            k: [a for a in assets if a["kind"] == k] for k in ("character", "scene", "prop")
        },
        "qa": qa_summary,
        "review": review.summary(project_id),
        "continuity": ccfg,
        "era_lock": era_lock.summary(project_id),
        "era_episodes": era_lock.episodes(project_id),
        "voices": _dub.voice.summary(project_id),
        "dub_job": _dub.job_status(project_id),
        "qa_frames": qa_frames(project_id),
        "queue": queue_snapshot(),
        "pipeline": pipeline(project, shots, assets, tasks, qmap),
        "guide": guide.build(project_id, shots, assets, episodes),
        "tasks": tasks[:40],
        "stats": {
            "shots": len(shots),
            "rendered": len(done),
            "firstframes": ff_done,
            "asset_images": sum(1 for a in assets if a.get("exists")),
            "assets": len(assets),
            "seconds": round(total_s, 1),
            "render_seconds": round(cost, 1),
        },
    }
