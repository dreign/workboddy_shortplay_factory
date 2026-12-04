"""H3 提示词体检（借鉴豆包短剧工厂 h3_lint.py，按本系统提示词口径改写）。

豆包那套 12 条检查基于英文主体 + <d> 台词格式；本系统的画面行本来就是中文，
直接搬"中文只能出现在 <d> 内"会把所有镜头都判错。这里只保留与模型行为强相关、
且对本系统成立的规则：

1. <d> 标签成对、每镜最多一条一行；
2. <d> 内只有要念的字（不带说话人前缀、时间窗、元指令、尖括号）；
3. 单条 <d> 字数不超过当前锁定语速的预算；
4. <d> 内容与 shots.dialogue 逐字对应（不漏、不多）；
5. 画面无字约束行在；
6. overall_soundscape / non_diegetic_music 两行齐全且无配乐；
7. CUT 1 的时长与 shots.seconds 一致；
8. 角色参考锁定行在；
9. 台词时长不超过镜长（按 shotduration 的统一口径）；
10. 一条 <d> 不超过一行（H3 会把行首说明画进画面）。

体检是只读的：不写库、不排队、不碰 ComfyUI，点"生产"前看一眼能省一炉废片。
"""
from __future__ import annotations

import re

from . import compiler, cropcontract, db, native_audio, shotduration

_TAG = re.compile(r"<d>(.*?)</d>", re.S)
_CUT = re.compile(r"^CUT 1[（(]0-([\d.]+)s[）)]", re.M)
_META = re.compile(r"语速|画外音|台词\s*[:：]|the same speaker|off-screen|音轨|口型", re.I)
_TIME = re.compile(r"\d+(?:\.\d+)?\s*(?:秒|s\b|sec\b|seconds\b)")
_SPEAKER = re.compile(r"[^。！？…；\n]{1,10}\s*[：:]")
_PUNCT = re.compile(r"[\s，。！？、,.!?;；:'\"“”‘’（）()…—\-~·《》<>\[\]【】]")


def _norm(text):
    return _PUNCT.sub("", str(text or ""))


def _dialogue_text(raw):
    """把 '张三：你好。李四：再见' 归一成 '你好再见'，与 <d> 拼起来的结果可比。"""
    s = str(raw or "")
    parts = [p for p in re.split(r"(?<=[。！？…；\n])", s) if p.strip()]
    out = []
    for p in parts:
        m = _SPEAKER.match(p.strip())
        out.append(p.strip()[m.end():] if m else p.strip())
    return _norm("".join(out))


def audit_shot(project, shot, prompt=None, cps=None):
    """体检单镜，返回 {code, status, issues:[{level,code,text}]}。"""
    text = prompt if prompt is not None else compiler.build_prompt_text(project, shot)
    issues = []

    def add(level, code, msg):
        issues.append({"level": level, "code": code, "text": msg})

    opens, closes = text.count("<d>"), text.count("</d>")
    if opens != closes:
        add("error", "tag_pair", "<d> 标签不配对（开 %d / 闭 %d）" % (opens, closes))
    cues = _TAG.findall(text)
    if not cues:
        if (shot.get("dialogue") or "").strip():
            add("error", "no_cue", "分镜有台词，但提示词里没有 <d> 台词行")
    for i, cue in enumerate(cues, 1):
        if not cue.strip():
            add("error", "empty_cue", "第 %d 条 <d> 是空的" % i)
            continue
        if _SPEAKER.search(cue) or _TIME.search(cue) or _META.search(cue) or "<" in cue or ">" in cue:
            add("error", "dirty_cue",
                "第 %d 条 <d> 混进了说话人/时间窗/元指令：%s" % (i, cue[:40]))
        if re.search(r"^\s*台词\s*[:：]", cue):
            add("error", "prefix_cue", "第 %d 条 <d> 里带了'台词：'前缀" % i)

    limit = compiler.cue_chars(cps if cps is not None
                               else native_audio.pace_of(project.get("id")).get("cps"))
    for i, cue in enumerate(cues, 1):
        n = len(_norm(cue))
        if n > limit:
            add("warn", "cue_long", "第 %d 条 <d> 有 %d 字，超过当前语速预算 %d 字" % (i, n, limit))

    want = _dialogue_text(shot.get("dialogue"))
    got = _norm("".join(cues))
    if want and got and want != got:
        add("error", "dialogue_diff",
            "台词与 <d> 不一致（分镜 %d 字 / 提示词 %d 字），会被念错" % (len(want), len(got)))

    if compiler.CLEAN_FRAME_LINE not in text:
        add("warn", "clean_frame", "缺画面无字约束行，H3 可能把说明画成乱码字幕")
    if not re.search(r"^overall_soundscape:\s*\S+", text, re.M):
        add("error", "soundscape", "缺 overall_soundscape 行")
    m = re.search(r"^non_diegetic_music:\s*(.*)$", text, re.M)
    if not m:
        add("error", "music", "缺 non_diegetic_music 行")
    elif (m.group(1) or "").strip() and "无配乐" not in m.group(1):
        add("warn", "bgm", "non_diegetic_music 写了配乐：%s" % m.group(1).strip()[:40])

    m = _CUT.search(text)
    sec = float(shot.get("seconds") or 0)
    if not m:
        add("error", "cut", "缺 CUT 1 时长行")
    elif abs(float(m.group(1)) - sec) > 0.05:
        add("warn", "cut_seconds", "CUT 1 写 %.2fs，但分镜时长是 %.2fs" % (float(m.group(1)), sec))
    if (shot.get("ref_a") or shot.get("ref_b")) and "<Picture 1>" not in text:
        add("warn", "ref_lock", "有角色参考图但提示词没写 <Picture 1> 锁定")

    est = shotduration.estimate(shot, project.get("id"))
    if est["speech_sec"] > sec + 0.05:
        add("warn", "overflow", "台词约 %.1fs，装不进 %.1fs 的镜头" % (est["speech_sec"], sec))
    for line in text.splitlines():
        if line.count("<d>") > 1:
            add("warn", "multi_cue_line", "一行里放了多条 <d>，行首说明可能被画进画面")
            break

    status = "error" if any(i["level"] == "error" for i in issues) else (
        "warn" if issues else "ok")
    # 裁切契约是「建议」而非缺陷：单独放 crop_hints，不进 issues，
    # 保证既有 status 判定与 26 个回归测试一字不变。
    hints = cropcontract.lint_lines(shot)
    return {"code": shot.get("code"), "status": status, "issues": issues,
            "crop_hints": hints, "crop_contract": cropcontract.contract(shot)}


def audit_project(project_id, episode_no=None):
    """整项目（或单集）体检：只读，给界面一眼看全。"""
    p = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
    if not p:
        return {"error": "项目不存在"}
    sql = "SELECT * FROM shots WHERE project_id=?"
    args = [project_id]
    if episode_no:
        sql += " AND episode_no=?"
        args.append(int(episode_no))
    shots = db.rows(sql + " ORDER BY code", tuple(args))
    cps = native_audio.pace_of(project_id).get("cps")
    rows = []
    for s in shots:
        r = audit_shot(p, s, cps=cps)
        r["episode_no"] = s.get("episode_no")
        rows.append(r)
    counts = {"ok": 0, "warn": 0, "error": 0}
    for r in rows:
        counts[r["status"]] += 1
    bad = [r for r in rows if r["status"] != "ok"]
    return {
        "project_id": project_id, "episode_no": int(episode_no) if episode_no else None,
        "cps": cps, "total": len(rows), "counts": counts,
        "status": "error" if counts["error"] else ("warn" if counts["warn"] else "ok"),
        "rows": rows, "bad": bad[:12],
    }
