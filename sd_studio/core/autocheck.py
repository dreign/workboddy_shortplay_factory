"""自动质检 v0：用 ffprobe / ffmpeg 测量规格与响度，抽帧供人工确认。

覆盖范围（对应需求 FR-9 / 开发文档 R3）：
- spec     ：分辨率 / 帧率 / 帧数 / 时长 / 音轨，与编译参数比对；
- loudness ：ebur128 积分响度、真峰值，以及镜头间跳变；
- identity / av_sync / clean_frame 仍需人工：自动抽 3 帧放到 data/qa_frames/。

测量结果写入 qa_items 表（source='auto'），前端与人工勾选共用同一张矩阵。
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess

from . import config, db, media

FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")

PASS_LUFS = (-19.0, -17.0)   # FR-6.2：对齐目标 -18 LUFS，容差 ±1 dB
PASS_TP = -1.0                # 真峰值上限 dBTP
MAX_SPREAD = 12.0             # 镜头间响度跳变上限 dB

_cache = {}


def _run(cmd, timeout=120):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout or "", p.stderr or ""
    except Exception as e:
        return -1, "", str(e)


def _lufs(path):
    """ffmpeg ebur128 的积分响度 / 真峰值；按 路径+mtime 缓存。"""
    if not FFMPEG or not os.path.isfile(path):
        return {}
    st = os.stat(path)
    key = (os.path.realpath(path), st.st_size, st.st_mtime)
    if key in _cache:
        return _cache[key]
    code, _out, err = _run(
        [FFMPEG, "-hide_banner", "-nostats", "-i", path,
         "-filter_complex", "ebur128=peak=true", "-f", "null", "-"],
        timeout=180,
    )
    res = {}
    # 摘要形如 "I:  -14.5 LUFS" / "Peak:  -1.2 dBFS"，只取最后一次 SUMMARY
    tail = err[err.rfind("Summary:"):] if "Summary:" in err else err
    m = re.search(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", tail)
    if m:
        res["integrated"] = round(float(m.group(1)), 2)
    m = re.search(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", tail)
    if m:
        res["true_peak"] = round(float(m.group(1)), 2)
    m = re.search(r"LRA:\s*(-?\d+(?:\.\d+)?)\s*LU", tail)
    if m:
        res["range"] = round(float(m.group(1)), 2)
    if code != 0 and not res:
        res["error"] = err.strip().splitlines()[-1][:200] if err.strip() else f"ffmpeg exit {code}"
    _cache[key] = res
    return res


def frames(path, shot_code):
    """抽 3 帧（15% / 50% / 85%）给身份与口型人工确认。"""
    if not FFMPEG or not os.path.isfile(path):
        return []
    out_dir = os.path.join(config.DATA, "qa_frames")
    os.makedirs(out_dir, exist_ok=True)
    info = media.probe(path)
    dur = float(info.get("duration") or 0)
    if dur <= 0:
        return []
    result = []
    for i, ratio in enumerate((0.15, 0.5, 0.85), 1):
        name = f"{shot_code}_{i}.jpg"
        out = os.path.join(out_dir, name)
        st = os.stat(path)
        if os.path.isfile(out) and os.path.getmtime(out) >= st.st_mtime:
            result.append(f"/api/qa/frame?name={name}")
            continue
        code, _o, _e = _run(
            [FFMPEG, "-y", "-loglevel", "error", "-ss", f"{dur * ratio:.3f}",
             "-i", path, "-frames:v", "1", "-vf", "scale=360:-2", "-q:v", "4", out],
            timeout=40,
        )
        if code == 0 and os.path.isfile(out):
            result.append(f"/api/qa/frame?name={name}")
    return result


def _expected(task):
    try:
        params = json.loads(task.get("params_json") or "{}")
    except Exception:
        return {}
    return media.spec(params.get("api") or {})


def measure(project_id, shot, task, media_item):
    """测一镜，返回 (spec_item, loudness_item, frame_urls)。"""
    path = media.resolve(media_item.get("rel", "")) if media_item else None
    frames_urls = frames(path, shot["code"]) if path else []
    exp = _expected(task or {})
    act = media.probe(path) if path else {}

    # --- 规格 ---
    reasons = []
    if not path:
        reasons.append("无成片")
    else:
        for key in ("width", "height"):
            want, got = exp.get(key), act.get(key)
            if want and got and int(want) != int(got):
                reasons.append(f"{key} {got}≠{want}")
        fps_want, fps_got = exp.get("fps") or 24, act.get("fps")
        if fps_got and abs(float(fps_got) - float(fps_want)) > 0.2:
            reasons.append(f"fps {fps_got}≠{fps_want}")
        frames_want, frames_got = exp.get("frames"), act.get("frames")
        if frames_want and frames_got and abs(int(frames_got) - int(frames_want)) > 2:
            reasons.append(f"{frames_got}帧≠{frames_want}帧")
        dur_want, dur_got = float(shot.get("seconds") or 0), float(act.get("duration") or 0)
        if dur_want and dur_got and abs(dur_got - dur_want) > 0.6:
            reasons.append(f"时长 {dur_got}s≠{dur_want}s")
        if not act.get("acodec"):
            reasons.append("缺音轨")
    spec_note = (
        f"实测 {act.get('width') or '?'}×{act.get('height') or '?'} · "
        f"{act.get('fps') or '?'}fps · {act.get('duration') or '?'}s · "
        f"{act.get('acodec') or '无音轨'}"
        + (f" · 不符：{'、'.join(reasons)}" if reasons else " · 全部符合")
    )
    spec_item = {
        "key": "spec", "passed": not reasons, "note": spec_note,
        "source": "auto", "measured": act,
    }

    # --- 响度（绝对阈值；镜头间跳变在 run() 里统一判） ---
    lu = _lufs(path) if path else {}
    if lu.get("error"):
        loud_pass, loud_note = False, "响度测量失败：" + lu["error"]
    elif "integrated" not in lu:
        loud_pass, loud_note = False, "未取得积分响度"
    else:
        v = lu["integrated"]
        loud_pass = PASS_LUFS[0] <= v <= PASS_LUFS[1] and lu.get("true_peak", -99) <= PASS_TP
        loud_note = f"I={v} LUFS · TP={lu.get('true_peak', '?')} dBTP · LRA={lu.get('range', '?')} LU"
        if not loud_pass:
            loud_note += f" · 超出 {PASS_LUFS[0]}~{PASS_LUFS[1]} LUFS / TP≤{PASS_TP}"
    loud_item = {
        "key": "loudness", "passed": loud_pass, "note": loud_note,
        "source": "auto", "measured": lu,
    }
    return spec_item, loud_item, frames_urls


def run(project_id, shot_code=None):
    """对本项目已出片的镜头跑自动测量，结果落到 qa_items。"""
    project = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
    if not project:
        raise ValueError("项目不存在")
    shots = db.rows(
        "SELECT * FROM shots WHERE project_id=? ORDER BY code", (project_id,)
    )
    if shot_code:
        shots = [s for s in shots if s["code"] == shot_code]
        if not shots:
            raise ValueError("镜头不存在")
    tasks = db.rows(
        "SELECT * FROM tasks WHERE project_id=? ORDER BY created_at DESC", (project_id,)
    )
    results = []
    for s in shots:
        task = next(
            (t for t in tasks if t.get("shot_code") == s["code"]
             and t["kind"] in ("render", "batch") and t["status"] == "success"
             and t.get("outputs_json")),
            None,
        )
        media_items = media.media_of(task) if task else []
        if not media_items:
            results.append({"shot": s["code"], "skipped": "无成功出片任务"})
            continue
        spec_item, loud_item, urls = measure(project_id, s, task, media_items[0])
        results.append({
            "shot": s["code"], "spec": spec_item, "loudness": loud_item,
            "frames": urls, "media": media_items[0].get("rel"),
        })

    # 镜头间响度跳变：用本轮拿到的积分响度算 max-min
    vals = [
        (r["loudness"]["measured"] or {}).get("integrated")
        for r in results if not r.get("skipped")
    ]
    vals = [float(v) for v in vals if v is not None]
    spread = round(max(vals) - min(vals), 2) if len(vals) >= 2 else None
    for r in results:
        if r.get("skipped"):
            continue
        if spread is not None and spread > MAX_SPREAD:
            r["loudness"]["passed"] = False
            r["loudness"]["note"] += f" · 镜头间跳变 {spread}dB > {MAX_SPREAD}dB"

    # 落库：只写自动项；其他三项的人工结果原样保留
    written = 0
    for r in results:
        if r.get("skipped"):
            continue
        items = [r["spec"], r["loudness"]]
        for it in items:
            db.execute(
                """INSERT INTO qa_items(task_id,shot_code,item,passed,note,checked_at,source)
                   VALUES(?,?,?,?,?,?,?)""",
                ("", r["shot"], it["key"], 1 if it["passed"] else 0,
                 it["note"], db.now(), "auto"),
            )
            written += 1
        from . import qa
        qa.recompute(project_id, r["shot"])
    db.audit("qa_auto", project_id, detail={"shots": len(results), "written": written})
    return {
        "ok": True, "measured": len(results) - sum(1 for r in results if r.get("skipped")),
        "written": written, "spread": spread,
        "results": [{k: v for k, v in r.items() if k in
                     ("shot", "skipped", "frames", "media", "spec", "loudness")} for r in results],
    }
