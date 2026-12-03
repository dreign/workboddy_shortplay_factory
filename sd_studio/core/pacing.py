"""整集节奏体检：把"这一集拍出来会不会拖 / 会不会赶"变成能看的数字。

和 scriptcheck 的分工：scriptcheck 查的是**文案**（错别字、时间线、伏笔、人物档案），
这里查的是**成片节奏**——单镜多长、一集几个镜、台词密度、开场有没有钩子。

数据源是 shots 表（seconds / dialogue），所以剧本改了、分镜拆了，立刻就能重算。

配方为什么按这个片子调：H3 本机（RTX 5080L 16GB）一段 4–15s，甜点 5–10s
（2026-12-01 实测 5.17s/124 帧；长镜流式搬运更慢、重投更贵），每集 110–130s 上下。
"快 / 标准 / 慢"三档的数值按这个能力上限定：快剪 3.5–7s、标准 5–10s、
长镜 9–14s 且单镜不超过 H3 的 15s 硬上限。新项目没配过时按已有镜长的中位数自动认档。
"""
from __future__ import annotations

import re
import statistics

from . import db

# avg：单镜时长区间；shots：每集镜数区间；max_shot：单镜上限；cps：台词字/秒下限；
# ep：每集时长区间（没有 episodes.target_seconds 时才用）
PRESETS = {
    "快": {
        "label": "快剪", "avg": (3.5, 7.0), "shots": (12, 24), "max_shot": 9.0,
        "cps": 4.0, "ep": (70, 95),
        "desc": "开场即冲突，正反打切碎，每 10–15s 一个反转，结尾 3s 卡点。",
    },
    "标准": {
        "label": "标准", "avg": (5.0, 10.0), "shots": (8, 18), "max_shot": 12.0,
        "cps": 3.5, "ep": (90, 130),
        "desc": "H3 主力档：单镜 5–10s 甜点区间，情绪镜可放到 12s。",
    },
    "慢": {
        "label": "长镜", "avg": (9.0, 14.0), "shots": (5, 10), "max_shot": 15.0,
        "cps": 3.0, "ep": (110, 150),
        "desc": "单镜到 H3 的 15s 上限，靠表演与调度推进；再长要拆镜。",
    },
}
DEFAULT = "标准"
KEY = "pacing:%s"


class PacingError(Exception):
    pass


def _setting_get(key, default=None):
    row = db.one("SELECT value FROM settings WHERE key=?", (key,))
    return row["value"] if row else default


def _setting_set(key, value):
    db.execute("INSERT INTO settings(key,value) VALUES(?,?) "
               "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))


# ---------------- 文本 ----------------

SPEAKER = re.compile(r"^\s*[^：:\n]{1,10}[：:]\s*")
DROP = re.compile(r"[\s，。！？、,.!?;；:'\"“”‘’（）()…—\-~·《》<>\[\]【】]")


def chars_of(line):
    """台词有效字数：去掉"角色："前缀、标点与空白。括号里的动作提示也算字。"""
    text = SPEAKER.sub("", line or "")
    return len(DROP.sub("", text))


# ---------------- 统计 ----------------

def _shots(project_id, episode_no=None):
    sql = "SELECT * FROM shots WHERE project_id=?"
    args = [project_id]
    if episode_no is not None:
        sql += " AND COALESCE(episode_no,0)=?"
        args.append(int(episode_no))
    sql += " ORDER BY code"
    return db.rows(sql, tuple(args))


def _episodes(project_id):
    return db.rows("SELECT * FROM episodes WHERE project_id=? ORDER BY no", (project_id,))


def detect_preset(shots):
    """按已有镜长的中位数认档：新项目没配过配方时，别一上来就用错档位体检。"""
    secs = [float(s.get("seconds") or 0) for s in shots if (s.get("seconds") or 0) > 0]
    if not secs:
        return DEFAULT
    med = statistics.median(secs)
    for name, p in PRESETS.items():
        lo, hi = p["avg"]
        if lo <= med <= hi:
            return name
    return min(PRESETS, key=lambda n: abs(sum(PRESETS[n]["avg"]) / 2 - med))


def saved_preset(project_id):
    """人工选过的配方；没选过返回 None（此时按这一集自己的镜长认档）。"""
    saved = _setting_get(KEY % project_id)
    return saved if saved in PRESETS else None


def preset_of(project_id):
    return saved_preset(project_id) or detect_preset(_shots(project_id))


def set_preset(project_id, name):
    if name not in PRESETS:
        raise PacingError("未知配方：" + str(name))
    _setting_set(KEY % project_id, name)
    return name


def _stats_of(shots, target=None):
    secs = [float(s.get("seconds") or 0) for s in shots]
    total = round(sum(secs), 2)
    lines = [chars_of(s.get("dialogue") or "") for s in shots]
    chars = sum(lines)
    # 台词密度只在"有台词的镜"里算，再取中位数：
    # 用"总字数 ÷ 总时长"会把空镜（没有台词的长镜）算成语速慢，冤枉人。
    per_shot_cps = [round(c / s, 2) for c, s in zip(lines, secs) if c > 0 and s > 0]
    longest = sorted(
        ({"code": s["code"], "sec": round(float(s.get("seconds") or 0), 1),
          "dialogue": chars_of(s.get("dialogue") or "")} for s in shots),
        key=lambda x: x["sec"], reverse=True)[:3]
    st = {
        "shots": len(shots),
        "seconds": total,
        "avg_shot": round(total / len(shots), 2) if shots else 0,
        "min_shot": round(min(secs), 2) if secs else 0,
        "max_shot": longest[0] if longest else None,
        "longest": longest,
        "line_chars": chars,
        "cps": round(statistics.median(per_shot_cps), 2) if per_shot_cps else 0,
        "cps_shot_count": len(per_shot_cps),
        "silent_shots": sum(1 for s in shots if not (s.get("dialogue") or "").strip()),
        "first_code": shots[0]["code"] if shots else "",
        "first_sec": round(secs[0], 2) if secs else 0,
        "first_has_line": bool(shots and (shots[0].get("dialogue") or "").strip()),
        "target": round(float(target), 1) if target else None,
    }
    st["silent_ratio"] = round(st["silent_shots"] / len(shots), 2) if shots else 0
    if st["target"]:
        st["delta"] = round(total - st["target"], 1)
        st["delta_ratio"] = round((total - st["target"]) / st["target"], 3)
    return st


def _judge(st, preset, shots):
    p = PRESETS[preset]
    reasons = []

    def add(level, text):
        reasons.append({"level": level, "text": text})

    # 镜头太少（试片、样例）就不下判断，只给一句提示，免得满屏红字
    if st["shots"] < 4:
        add("info", "只有 %d 个镜头（%.1fs），样本太少，节奏判定仅供参考"
            % (st["shots"], st["seconds"]))
        return "thin", reasons
    if st["shots"] == 0:
        return "empty", reasons

    lo, hi = p["avg"]
    if st["avg_shot"] > hi:
        add("warn", "平均镜长 %.1fs，超过「%s」档上限 %.0fs，观感会拖" % (st["avg_shot"], p["label"], hi))
    elif st["avg_shot"] < lo:
        add("warn", "平均镜长 %.1fs，低于「%s」档下限 %.0fs，切得太碎、人物立不住" % (st["avg_shot"], p["label"], lo))

    slo, shi = p["shots"]
    if st["shots"] and not (slo <= st["shots"] <= shi):
        add("warn", "本集 %d 镜，「%s」档建议 %d–%d 镜" % (st["shots"], p["label"], slo, shi))

    over = [x for x in (st["longest"] or []) if x["sec"] > p["max_shot"]]
    if over:
        add("warn", "%d 个镜头超过 %.0fs：%s" % (
            len(over), p["max_shot"],
            "、".join("%s(%.1fs)" % (o["code"], o["sec"]) for o in over[:4])))

    if st["seconds"] and st["cps"] < p["cps"]:
        add("warn", "台词密度 %.1f 字/秒，低于「%s」档 %.1f，容易空" % (st["cps"], p["label"], p["cps"]))

    if st["target"]:
        tol = max(6.0, st["target"] * 0.15)
        if abs(st["seconds"] - st["target"]) > tol:
            add("warn", "本集合计 %.1fs，标称 %.1fs（差 %+.1fs，超过 ±%.0fs）"
                % (st["seconds"], st["target"], st["seconds"] - st["target"], tol))
    else:
        elo, ehi = p["ep"]
        if st["seconds"] and not (elo <= st["seconds"] <= ehi):
            add("warn", "本集合计 %.1fs，「%s」档建议 %.0f–%.0fs" % (st["seconds"], p["label"], elo, ehi))

    if st["shots"] >= 3 and not st["first_has_line"]:
        add("warn", "开场首镜（%s）没有台词，前 3 秒钩子偏弱" % st["first_code"])

    if st["shots"] >= 4 and st["silent_ratio"] >= 0.34:
        add("info", "%d 镜没有台词（%.0f%%），注意别让整集发闷"
            % (st["silent_shots"], st["silent_ratio"] * 100))

    if shots:
        tiny = [s["code"] for s in shots if 0 < float(s.get("seconds") or 0) < 1.5]
        if tiny:
            add("info", "%d 个镜头短于 1.5s（%s），剪辑点会碎" % (len(tiny), "、".join(tiny[:4])))

    status = "ok"
    if reasons:
        if st["avg_shot"] > hi:
            status = "slow"
        elif st["avg_shot"] < lo:
            status = "fast"
        else:
            status = "warn"
    return status, reasons


def report(project_id, episode_no=None, preset=None):
    """一集的节奏体检。episode_no 省略时取第一集（有镜头的）。"""
    project = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
    if not project:
        raise PacingError("项目不存在")

    eps = _episodes(project_id)
    has = {int(e["no"]) for e in eps}
    all_shots = _shots(project_id)
    shot_eps = sorted({int(s.get("episode_no") or 0) for s in all_shots if s.get("episode_no")})
    if episode_no is None:
        episode_no = (shot_eps[0] if shot_eps
                      else (int(eps[0]["no"]) if eps else 1))
    episode_no = int(episode_no)

    shots = [s for s in all_shots if int(s.get("episode_no") or 0) == episode_no]
    ep = next((e for e in eps if int(e["no"]) == episode_no), None)
    target = (ep or {}).get("target_seconds") if ep else None
    # 没人工选过配方时，按"这一集自己的镜长"认档：
    # 同一部剧里 E01 可能全是 15s，E02 之后是 30s，用全项目中位数会冤枉其中一头。
    preset = preset or saved_preset(project_id) or detect_preset(shots)
    if preset not in PRESETS:
        preset = DEFAULT

    st = _stats_of(shots, target)
    status, reasons = _judge(st, preset, shots)

    # 各集的轻量状态：界面上的集按钮要一眼看出哪集有提醒（不再单发请求）
    ep_rows = []
    by_ep = {}
    for s in all_shots:
        by_ep.setdefault(int(s.get("episode_no") or 0), []).append(s)
    nos = sorted(by_ep) or [int(e["no"]) for e in eps]
    for no in nos:
        group = by_ep.get(no) or []
        e_meta = next((e for e in eps if int(e["no"]) == no), None)
        g_target = (e_meta or {}).get("target_seconds") if e_meta else None
        g_st = _stats_of(group, g_target)
        g_preset = saved_preset(project_id) or detect_preset(group)
        g_status, g_reasons = _judge(g_st, g_preset, group)
        ep_rows.append({
            "no": no,
            "title": (e_meta or {}).get("title") or "",
            "shots": g_st["shots"], "seconds": g_st["seconds"],
            "preset": g_preset, "status": g_status,
            "warns": len([x for x in g_reasons if x["level"] == "warn"]),
        })
    return {
        "ok": True,
        "project_id": project_id,
        "preset": preset,
        "preset_label": PRESETS[preset]["label"],
        "preset_desc": PRESETS[preset]["desc"],
        "presets": [{"name": n, "label": p["label"], "desc": p["desc"],
                     "avg": list(p["avg"]), "shots": list(p["shots"]),
                     "max_shot": p["max_shot"], "cps": p["cps"], "ep": list(p["ep"])}
                    for n, p in PRESETS.items()],
        "episode_no": episode_no,
        "episode_title": (ep or {}).get("title") or "",
        "episodes": ep_rows,
        "stats": st,
        "status": status,
        "reasons": reasons,
        "thresholds": {
            "avg": list(PRESETS[preset]["avg"]),
            "shots": list(PRESETS[preset]["shots"]),
            "max_shot": PRESETS[preset]["max_shot"],
            "cps": PRESETS[preset]["cps"],
            "ep": list(PRESETS[preset]["ep"]),
        },
    }


def summary(project_id):
    """顶栏用的一行：整项目每集状态分布 + 最需要处理的一集。"""
    eps = _episodes(project_id) or [{"no": n} for n in
                                    sorted({int(s.get("episode_no") or 0)
                                            for s in _shots(project_id) if s.get("episode_no")})]
    rows = []
    for e in eps:
        try:
            r = report(project_id, int(e["no"]))
        except PacingError:
            continue
        rows.append({"no": r["episode_no"], "preset": r["preset"], "status": r["status"],
                     "shots": r["stats"]["shots"], "seconds": r["stats"]["seconds"],
                     "warns": len([x for x in r["reasons"] if x["level"] == "warn"]),
                     "first": r["reasons"][0]["text"] if r["reasons"] else ""})
    worst = max(rows, key=lambda r: r["warns"], default=None)
    bad = sum(1 for r in rows if r["status"] in ("slow", "fast", "warn"))
    return {"preset": saved_preset(project_id) or "auto", "episodes": rows,
            "bad": bad, "worst": worst if (worst and worst["warns"]) else None,
            "status": "ok" if bad == 0 else "warn"}
