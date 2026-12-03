"""按 MiniMax H3 本机实际能力重算分镜时长（目标 5–10 秒）。

问题：导入剧本时按「本集标称时长 ÷ 镜头数」均分，120s / 4 镜 = 30s 一个镜头。
但一条镜实际只有 17–35 字台词、13–66 字动作描述，H3 本机（4–15s，实测 5.17s/124帧）
根本不应该拿 30s 去生成——喂进去也是让模型自己灌水，且长镜在 16GB 卡上流式搬运更慢、
失败重投更贵。这里按内容量重算，并把结果夹到 H3 的甜点区间。

口径：台词和画面是**同时发生**的，取二者的较大值而不是相加。
  - 台词：去说话人前缀与标点的字数 / cps（沿用 native_audio 的整镜语速，默认 5 字/秒）；
  - 画面：动作描述有效字数 / BODY_CPS（约 12 字/秒，中文短剧镜头的视觉信息负荷）。
最后按 0.5s 粒度取整，夹到 [min_sec, max_sec]，默认 [5, 10]。
"""
from __future__ import annotations

from . import db, native_audio, pacing

# 视觉信息负荷：一秒能交代清楚的中文动作描述字数。
# 取 12 是拿已导入的《铁道遗忠》长镜反标的：143 字 → 约 10s，
# 22 字 → 约 2s（此时由台词决定），与 5–10s 甜点区间吻合。
BODY_CPS = 12.0
DEFAULT_MIN = 5.0
DEFAULT_MAX = 10.0


def _number(v, default):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return default
    return f if f == f and abs(f) != float("inf") else default


def estimate(shot, project_id=None, min_sec=DEFAULT_MIN, max_sec=DEFAULT_MAX):
    """单镜时长估算；返回明细，便于界面展示"为什么是这个数"。"""
    lo = max(1.0, min(_number(min_sec, DEFAULT_MIN), _number(max_sec, DEFAULT_MAX)))
    hi = max(lo, min(15.0, _number(max_sec, DEFAULT_MAX)))
    cps = max(1.0, _number(native_audio.pace_of(project_id).get("cps") if project_id else None, 5.0))
    dialogue = shot.get("dialogue") or ""
    body = shot.get("body") or ""
    speech_chars = pacing.chars_of(dialogue)
    body_chars = len(pacing.DROP.sub("", body))
    speech_sec = speech_chars / cps
    visual_sec = body_chars / BODY_CPS
    raw = max(speech_sec, visual_sec)
    seconds = min(hi, max(lo, raw))
    seconds = round(seconds * 2) / 2          # 0.5s 粒度，与 H3 帧数友好
    return {
        "seconds": seconds,
        "speech_chars": speech_chars,
        "speech_sec": round(speech_sec, 1),
        "visual_chars": body_chars,
        "visual_sec": round(visual_sec, 1),
        "raw": round(raw, 1),
        "cps": cps,
        "by": "dialogue" if speech_sec >= visual_sec else "body",
    }


def retime(project_id, episode_no=None, shot_codes=None, dry_run=False,
           min_sec=DEFAULT_MIN, max_sec=DEFAULT_MAX):
    """批量重算项目（或某集/指定镜）的时长。

    dry_run=True 只返回前后对照，不写库；写库时只改 seconds / updated_at，
    刻意保留 content_hash 旧值——下一轮编译比对指纹时发现变化，才会重新出片。
    """
    sql = "SELECT id,code,seconds,body,dialogue,episode_no FROM shots WHERE project_id=?"
    args = [project_id]
    if episode_no is not None:
        sql += " AND COALESCE(episode_no,0)=?"
        args.append(int(episode_no))
    if shot_codes:
        codes = [c for c in shot_codes if c]
        if not codes:
            return {"changed": 0, "total": 0, "changes": []}
        sql += " AND code IN (%s)" % ",".join("?" * len(codes))
        args.extend(codes)
    sql += " ORDER BY code"
    rows = db.rows(sql, tuple(args))
    changes = []
    for s in rows:
        old = _number(s.get("seconds"), 0)
        e = estimate(s, project_id, min_sec, max_sec)
        new = e["seconds"]
        if abs(old - new) < 0.1:
            continue
        changes.append({
            "code": s["code"], "old": old, "new": new,
            "speech_sec": e["speech_sec"], "visual_sec": e["visual_sec"],
            "by": e["by"],
        })
        if not dry_run:
            db.execute("UPDATE shots SET seconds=?, updated_at=? WHERE id=?",
                       (new, db.now(), s["id"]))
    return {"changed": len(changes), "total": len(rows), "changes": changes,
            "dry_run": bool(dry_run), "min": min_sec, "max": max_sec}


def summary(project_id):
    """当前时长分布，给界面弹层一个"要不要重算"的依据。"""
    rows = db.rows("SELECT seconds FROM shots WHERE project_id=?", (project_id,))
    secs = [_number(r.get("seconds"), 0) for r in rows]
    return {
        "shots": len(secs),
        "over10": sum(1 for s in secs if s > 10),
        "over15": sum(1 for s in secs if s > 15),
        "in_range": sum(1 for s in secs if 5 <= s <= 10),
        "avg": round(sum(secs) / len(secs), 1) if secs else 0,
        "max": round(max(secs), 1) if secs else 0,
    }
