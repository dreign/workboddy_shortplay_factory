"""镜头连贯：上一镜尾帧接下一镜首帧（移植自豆包短剧工厂的 handoff 机制）。

为什么只接首帧、不塞视频参考槽：
- 本机 H3 的 ref2va 走的是定妆图 + 提示词，没有独立首帧输入；
  尾帧只能进 Qwen-Image-2.1 的首帧阶段，先把构图/光线/站位钉住，
  再让视频模型"动起来"，否则每镜独立构图必然跳轴。
- 跨场次（scene 变化）不接：上一镜在村口、下一镜切到县城宴厅时，
  硬接尾帧会把错误场景带进新镜。

用法：
- 项目开关存 projects.continuity（JSON 文本）：{"enabled":true,"cross_scene":false}
- worker 排首帧任务时调 tail_ref() 取尾帧图（相对 COMFY_INPUT 的路径）；
- media.overview() 调 plans() 给界面显示"衔接自 E01_S03"。
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess

from . import config, db, media

DEFAULTS = {"enabled": False, "cross_scene": False, "fallback_firstframe": True}
VIDEO_EXT = (".mp4", ".webm", ".mov", ".mkv")


def load(project_id):
    row = db.one("SELECT continuity FROM projects WHERE id=?", (project_id,))
    raw = (row or {}).get("continuity")
    cfg = dict(DEFAULTS)
    if raw in (None, ""):
        return cfg
    if isinstance(raw, dict):
        cfg.update(raw)
        return cfg
    s = str(raw).strip()
    if s in ("1", "true", "True", "on"):
        cfg["enabled"] = True
        return cfg
    if s in ("0", "false", "False", "off"):
        return cfg
    try:
        d = json.loads(s)
        if isinstance(d, dict):
            cfg.update(d)
    except Exception:
        pass
    return cfg


def save(project_id, cfg):
    clean = dict(DEFAULTS)
    for k in DEFAULTS:
        if k in (cfg or {}):
            clean[k] = bool(cfg[k])
    db.execute("UPDATE projects SET continuity=?,updated_at=? WHERE id=?",
               (json.dumps(clean, ensure_ascii=False), db.now(), project_id))
    db.audit("continuity_update", project_id, detail=clean)
    return clean


def enabled(project_id):
    return bool(load(project_id).get("enabled"))


def _scene_of(shot):
    return str((shot or {}).get("scene") or "").strip()


def _source_rel(code, tasks):
    """从成功任务的 outputs_json 里找这一镜的稳定成片。"""
    for t in tasks or []:
        if t.get("shot_code") != code:
            continue
        for m in media.media_of(t):
            name = (m.get("name") or "").lower()
            if name.endswith(VIDEO_EXT):
                return m.get("rel"), "video"
    return None, None


def plan(project, shot, cfg=None, prev=None, tasks=None):
    """只算"接不接、接谁"，不落文件；界面每次刷新都可调。"""
    cfg = cfg or load(project["id"])
    out = {"enabled": bool(cfg.get("enabled")), "from": None, "source": None,
           "ready": False, "reason": ""}
    if not cfg.get("enabled"):
        out["reason"] = "未开启镜头连贯"
        return out
    if prev is None:
        sql = "SELECT * FROM shots WHERE project_id=? AND code<?"
        args = [project["id"], shot["code"]]
        if shot.get("episode_no"):
            sql += " AND episode_no=?"
            args.append(shot["episode_no"])
        sql += " ORDER BY code DESC LIMIT 12"
        rows = db.rows(sql, tuple(args))
        if rows:
            prev = rows[0] if cfg.get("cross_scene") else next(
                (r for r in rows if not _scene_of(r) or _scene_of(r) == _scene_of(shot)), None)
            if prev is None:
                out["from"] = rows[0]["code"]
                out["reason"] = "跨场次不接帧"
                return out
    if not prev:
        out["reason"] = "这一集前面没有镜头"
        return out
    out["from"] = prev["code"]
    if not cfg.get("cross_scene") and _scene_of(prev) and \
            _scene_of(prev) != _scene_of(shot):
        out["reason"] = "跨场次不接帧"
        return out
    rel, source = _source_rel(prev["code"], tasks)
    if not rel and cfg.get("fallback_firstframe", True) and prev.get("first_frame"):
        rel, source = prev["first_frame"], "firstframe"
    if not rel or not media.resolve(rel):
        out["reason"] = "上一镜还没有成片/首帧"
        return out
    out.update(ready=True, source=source, rel=rel,
               reason="尾帧接上一镜" if source == "video" else "上一镜未出片，先用其首帧衔接")
    return out


def plans(project, shots, cfg=None):
    """批量版本：一次查任务、一次遍历，避免每镜都打数据库。"""
    cfg = cfg or load(project["id"])
    tasks = db.rows(
        "SELECT * FROM tasks WHERE project_id=? AND status='success' "
        "AND kind IN ('preview','render') ORDER BY created_at DESC", (project["id"],))
    history = {}
    out = {}
    for s in sorted(shots or [], key=lambda x: x.get("code") or ""):
        ep = s.get("episode_no") or 0
        past = history.setdefault(ep, [])
        prev = past[-1] if past else None
        out[s["code"]] = plan(project, s, cfg, prev=prev, tasks=tasks)
        past.append(s)
    return out


def tail_ref(project, shot, cfg=None):
    """抽上一镜尾帧，落到 COMFY_INPUT，返回 LoadImage 可用的相对路径。

    抽帧只在首次或源片更新后执行；失败时返回 None，首帧照常生成（不阻塞出片）。
    """
    p = plan(project, shot, cfg)
    if not p.get("ready"):
        return None
    src = media.resolve(p["rel"])
    if not src:
        return None
    rel_out = "短剧/衔接/%s/%s_tail.png" % (project["id"], p["from"])
    out = os.path.join(config.COMFY_INPUT, rel_out.replace("/", os.sep))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    try:
        st = os.stat(src)
        if os.path.isfile(out) and os.path.getsize(out) > 0 and \
                os.path.getmtime(out) >= st.st_mtime:
            return rel_out
        ff = shutil.which("ffmpeg")
        if not ff:
            return None
        if p.get("source") == "video":
            dur = float(media.probe(src).get("duration") or 0)
            ss = max(0.0, dur - 0.15)
            cmd = [ff, "-y", "-loglevel", "error", "-ss", "%.3f" % ss,
                   "-i", src, "-frames:v", "1", "-update", "1", out]
        else:
            cmd = [ff, "-y", "-loglevel", "error", "-i", src,
                   "-frames:v", "1", "-update", "1", out]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=40)
        if r.returncode != 0 or not os.path.isfile(out) or os.path.getsize(out) == 0:
            return None
    except Exception:
        return None
    return rel_out
