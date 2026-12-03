"""重新分镜：用分镜 skill（V3 shot_plan.py）的规则，把 episodes.script_text
重新拆成 5–10s 的分镜，整项目替换旧分镜。

为什么不直接跑 shot_plan.py 的输出：它是"一句一镜"（1.5~3s/镜），给 H3
太碎——每镜都要首帧、开销翻倍。这里复用它的场切分（BEAT_MARK）、景别/
运镜/钩子/情绪判定函数，再加一层**聚合成 5–10s**（H3 本机甜点区间，与
shotduration 同一口径：台词与画面同时发生取较大值，0.5s 粒度）。

行类型与旧导入器一致：
  角色名（动作提示）：台词  → body=动作提示、dialogue=角色名：台词
  【音效/音乐说明】        → soundscape 备注
  其余整行                → body 动作描述

对白行不跨镜：整句台词要么整个在一个镜里，要么超长台词按句子切到
相邻两镜（每段都给足 ≥5s）。镜不跨场。

替换是破坏性的：删旧分镜行 + 该项目全部任务记录 + 首帧候选，
新镜 ref 槽清空等自动绑定重建。apply 前必须无 queued/running 任务。
"""
from __future__ import annotations

import importlib.util
import math
import os
import re

from . import db, native_audio, pacing
from .compiler import cue_chars as compiler_cue_chars
from .shotduration import BODY_CPS, DEFAULT_MAX, DEFAULT_MIN

MIN_SEC = DEFAULT_MIN   # 5.0
MAX_SEC = DEFAULT_MAX   # 10.0
TARGET_SEC = 8.0        # 舒适目标：凑到 8s 左右再封口
SKILL_SCRIPT = os.environ.get("SD_STUDIO_SHOT_PLAN") or os.path.join(
    os.path.expanduser("~"), ".workbuddy", "skills",
    "ai-short-drama-storyboard-prompt", "scripts", "shot_plan.py")

# 角色名（动作提示）：台词 / 角色名：台词
DLG_RE = re.compile(r"^(?P<who>[^\s（(【\[，。！？][^（(：:]{0,30}?)\s*(?:[（(](?P<act>[^）)]{0,80})[）)])?\s*[：:]\s*(?P<say>[\s\S]+)$")
SFX_RE = re.compile(r"^[【\[][^】\]]+[】\]]$")
BRACKET_RE = re.compile(r"([【\[][^】\]]+[】\]])")
SENT_RE = re.compile(r"(?<=[。！？!?；;])")
CLAUSE_RE = re.compile(r"(?<=[，,、])")

# 消息类：屏幕上的微信/短信。画面里不许出现可读文字，所以按「画外消息」念出来，
# 内容不能丢（观众得知道消息说了什么）。
_MSG_RE = re.compile(r"^(微信(文字|消息|群聊|语音)?|短[信息]|手机短信|语音消息|留言)")

# 画面/道具上的字（照片说明、门牌、档案）：不是人说的话，归画面描述
_LABEL_RE = re.compile(
    r"^(第[一二三四五六七八九十百\d]+[张页条封期幕]|字幕|画面|屏幕|投影|大屏|横幅|木牌|门牌|"
    r"报纸|档案|文件|封面|标题卡|闪回|镜头|时间[:：]|地点[:：]|场景[:：]|注[:：])")

# 纯标注（镜头开场/转场/钩子字幕）：既不进画面也不进音轨
_NOTE_MARK_RE = re.compile(r"^(镜头开场|镜头结束|开场|转场|片头|片尾|黑场|空镜)([｜|].*)?$")
_SOUND_RE = re.compile(r"音效|音乐|背景音|配乐|BGM|声响|炸响|嘈杂|人声|外放音|闷响|静|响")
# 「文字投屏到画面侧边」这类要求在"画面无字"约束下自相矛盾，描述里剔掉
_TEXT_HINT_RE = re.compile(r"[，。；、]?[^，。；、]*(文字)?(投屏|打字|浮现文字|屏幕显示文字)[^，。；、]*")


def _note_kind(txt):
    """【…】备注归类：None=丢弃，'sfx'=声音，'action'=画面描述。"""
    t = (txt or "").strip()
    if not t or "字幕" in t or _NOTE_MARK_RE.match(t):
        return None
    if _SOUND_RE.search(t):
        return "sfx"
    return "action"


_PHOTO_MARK_RE = re.compile(r"(^|[。；\n])(第[一二三四五六七八九十百\d]+[张页条封期幕][：:])\s*")


def _strip_text_hints(s):
    s = _PHOTO_MARK_RE.sub(r"\1", s or "")  # 「第一张：」是照片序号，不是画面文字
    s = _TEXT_HINT_RE.sub("", s)
    return re.sub(r"[，。；、]{2,}", "，", s).strip("，。；、 ")

# 没有角色表时的兜底：2–4 字名字后面紧跟这些动词，就当动作提示切开
_NAME_VERB_RE = re.compile(
    r"^([^，,。！？、\s]{2,4}?)"
    r"(?=[往把被向对朝在从跟和与一猛缓沉抬转低冷轻急慢盯站坐走跑拿伸皱笑哭哼看说问答喊叫推拉拽抓甩攥揉叹愣僵顿"
    r"闷扫靠倚扶握捏拍打踢冲退停侧俯仰蹲跪躺举挥指摸掏塞递接撕摔怒咬抿眯睁闭咽喘颤抖怔慌忙悄直弯腰挺摇点摆])")

# 镜头里没有任何动作、只有台词时的画面兜底（纯描述，不含可读文字）
_CONT_LINE = "同一场景构图的延续，人物保持上一镜的位置与姿态，只做口型与细微表情变化"
# 微信/短信：画面无字，靠画外消息念；画面表现为看手机
_MSG_LINE = "手指在手机屏幕上滑动，聊天界面弹出一条新消息，气泡文字虚化不可辨认，屏幕冷光映在人物脸上"


def _load_skill(path=SKILL_SCRIPT):
    """加载分镜 skill 的规则函数；找不到返回 None（走内置降级）。"""
    try:
        spec = importlib.util.spec_from_file_location("sd_shot_plan_skill", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:
        return None


def skill_info():
    ok = os.path.isfile(SKILL_SCRIPT)
    return {"path": SKILL_SCRIPT, "found": bool(ok)}


# ---------------- 剧本行 → 分镜条目 ----------------

def cast_names(project_id):
    """项目角色名（assets.kind='character'），用于把说话人和动作提示切开。"""
    if not project_id:
        return set()
    try:
        rows = db.rows("SELECT name FROM assets WHERE project_id=? AND kind='character' "
                       "AND name IS NOT NULL AND name<>''", (project_id,))
    except Exception:
        return set()
    return {r["name"].strip() for r in rows if r["name"].strip()}


def _split_who(who, act, names):
    """把被 DLG_RE 一起吞进 who 的动作提示拆出来。

    '魏晓燕往桌子上一拍，愤愤不平：…' → ('魏晓燕', '往桌子上一拍，愤愤不平')
    返回 None 表示这行是画面字幕/道具字，不是台词。
    """
    if _MSG_RE.match(who):
        # 微信/短信：当画外消息念，说话人固定成「微信」，不带动作
        return "微信", ""
    if _LABEL_RE.match(who):
        return None
    hit = ""
    for n in names:
        if (who == n or who.startswith(n)) and len(n) > len(hit):
            hit = n
    if not hit and len(who) > 4:
        # 没有角色表：按「名字 + 动作动词」的位置切
        m = _NAME_VERB_RE.match(who)
        if m:
            hit = m.group(1)
    if hit:
        rest = who[len(hit):].lstrip(" ，,、")
        if rest:
            act = (rest + ("，" + act if act else "")).strip("，, ")
        return hit, act
    return who, act


def parse_lines(text, names=None):
    """剧本按行解析成条目：dialogue / action / sfx。

    整行【…】是音效/画面备注；夹在动作行里的【…】段（如"【镜头开场】9:16，
    近景…"）拆出来单独成 sfx 条目，别让它污染画面描述与 H3 提示词。
    names 是项目角色名集合，用于把「名字+动作+冒号」里的动作切回 body。
    """
    names = names or set()
    items = []
    for raw in (text or "").splitlines():
        ln = raw.strip()
        if not ln:
            continue
        if SFX_RE.match(ln):
            inner = ln.strip("【[]】]").strip()
            kind = _note_kind(inner)
            if kind == "sfx":
                items.append({"kind": "sfx", "text": inner})
            elif kind == "action":
                text = _strip_text_hints(inner)
                if text:
                    items.append({"kind": "action", "text": text})
            continue
        m = DLG_RE.match(ln)
        if m:
            refined = _split_who(m.group("who").strip(), (m.group("act") or "").strip(), names)
            if refined is None:  # 画面字幕/道具字：整行归画面描述
                text = _strip_text_hints(ln)
                if text:
                    items.append({"kind": "action", "text": text})
                continue
            who, act = refined
            kind = "msg" if who == "微信" else "dialogue"
            items.append({"kind": kind, "who": who, "act": act,
                          "say": m.group("say").strip()})
            continue
        for seg in BRACKET_RE.split(ln):
            seg = seg.strip()
            if not seg:
                continue
            if SFX_RE.match(seg):
                inner = seg.strip("【[]】]").strip()
                kind = _note_kind(inner)
                if kind == "sfx":
                    items.append({"kind": "sfx", "text": inner})
                elif kind == "action":
                    text = _strip_text_hints(inner)
                    if text:
                        items.append({"kind": "action", "text": text})
            else:
                items.append({"kind": "action", "text": seg})
    return items


def _is_say(item):
    return item["kind"] in ("dialogue", "msg")


def _speech_sec(item, cps):
    if not _is_say(item):
        return 0.0
    return pacing.chars_of(item["who"] + "：" + item["say"]) / cps


def _visual_sec(item):
    if _is_say(item):
        return len(pacing.DROP.sub("", item.get("act") or "")) / BODY_CPS
    return len(pacing.DROP.sub("", item.get("text") or "")) / BODY_CPS


def dur_of(item, cps):
    """单条目自然时长（不夹区间）：台词与画面同时发生取较大值。"""
    if item["kind"] == "sfx":
        return 0.5
    return max(_speech_sec(item, cps), _visual_sec(item), 0.8)


def split_long_dialogue(item, cps):
    """超长台词（自然时长 > MAX）按句子切成 ≤8s 的多段，说话人不变。"""
    raw = _speech_sec(item, cps)
    if not _is_say(item) or raw <= MAX_SEC:
        return [item]
    budget = 7.5 / cps  # 每段目标 ≈7.5s 台词
    chunks, cur, n = [], [], 0
    for sent in [s.strip() for s in SENT_RE.split(item["say"]) if s.strip()]:
        # 单句本身就超预算（长句连读 10s+）时按逗号再切，否则镜头装不下这句
        units = ([c.strip() for c in CLAUSE_RE.split(sent) if c.strip()]
                 if pacing.chars_of(sent) > budget else [sent])
        for u in units:
            k = pacing.chars_of(u)
            if cur and n + k > budget:
                chunks.append("".join(cur))
                cur, n = [], 0
            cur.append(u)
            n += k
    if cur:
        chunks.append("".join(cur))
    return [{"kind": item["kind"], "who": item["who"],
             "act": item["act"] if i == 0 else "", "say": c}
            for i, c in enumerate(chunks)]


def split_long_action(item, cps):
    """超长动作描述（画面 > 8s）按句切段：一镜只有 5–10s，塞不下 143 字。"""
    if item["kind"] != "action" or _visual_sec(item) <= MAX_SEC:
        return [item]
    budget = 9.0 * BODY_CPS
    chunks, cur, n = [], [], 0
    for sent in [s.strip() for s in SENT_RE.split(item.get("text") or "") if s.strip()]:
        k = len(pacing.DROP.sub("", sent))
        if cur and n + k > budget:
            chunks.append("".join(cur))
            cur, n = [], 0
        cur.append(sent)
        n += k
    if cur:
        chunks.append("".join(cur))
    return [{"kind": "action", "text": c} for c in chunks if c.strip()] or [item]


def speech_total(group, cps):
    """一镜里所有台词的实际口播时长：同镜多轮对白是依次说的，要相加。"""
    return sum(_speech_sec(it, cps) for it in group if _is_say(it))


def group_items(items, cps):
    """贪心聚合：不超 10s，尽量凑到 8s 上下，避免一过 5s 就封口导致镜头碎、镜数虚高。"""
    flat = []
    for it in items:
        flat.extend(split_long_dialogue(it, cps))
        flat.extend([] if _is_say(it) else split_long_action(it, cps))
    groups, cur, sec = [], [], 0.0
    for i, it in enumerate(flat):
        d = dur_of(it, cps)
        nxt = dur_of(flat[i + 1], cps) if i + 1 < len(flat) else 0.0
        if cur and sec + d > MAX_SEC:      # 这条塞不下，先封口
            groups.append(cur)
            cur, sec = [], 0.0
        cur.append(it)
        sec += d
        # 已过 5s：下一条会爆，或已接近 8s 舒适区 → 封口
        if sec >= MIN_SEC and (sec + nxt > MAX_SEC or sec >= TARGET_SEC):
            groups.append(cur)
            cur, sec = [], 0.0
    if cur:
        if groups and sec < MIN_SEC * 0.6:
            prev_sec = sum(dur_of(x, cps) for x in groups[-1])
            if prev_sec + sec <= MAX_SEC:  # 尾巴太小且塞得下 → 并入前一镜
                groups[-1].extend(cur)
            else:
                groups.append(cur)
        else:
            groups.append(cur)
    return groups


# ---------------- 分镜 skill 规则（含内置降级） ----------------

_BEAT_MARK = re.compile(r"^(第[\d一二三四五六七八九十]+[场幕集]|[【\[]?场\s*\d+|[■●◆])")
_LENS = {"ECU": "85mm", "BCU": "85mm", "CU": "85mm", "MCU": "85mm", "ELS": "24mm"}


def split_scenes(text):
    """场切分：优先用 skill 的 BEAT_MARK 规则，降级为整集一场。"""
    skill = _load_skill()
    mark = getattr(skill, "BEAT_MARK", _BEAT_MARK)
    scenes, cur = [], {"title": "场1", "lines": []}
    for ln in (text or "").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        if mark.match(ln):
            if cur["lines"]:
                scenes.append(cur)
            cur = {"title": ln[:24], "lines": []}
        else:
            cur["lines"].append(ln)
    if cur["lines"]:
        scenes.append(cur)
    return scenes or [{"title": "场1", "lines": []}]


def look_of(text):
    """景别/运镜/焦段/钩子：调 skill 的同款判定函数。"""
    skill = _load_skill()
    if skill:
        emo = skill.emotion_of(text)
        hook = skill.detect_hook(text)
        size = skill.pick_shot_size(text, bool(hook), emo)
        move = skill.pick_move(text, size)
    else:  # 降级：中近景 + 固定机位
        emo, hook, size, move = 0, "", "MS", "固定机位"
    lens = _LENS.get(size, "50mm")
    return {"shot_size": size, "camera": move, "lens": lens,
            "hook": hook, "emotion": emo}


# ---------------- 组装与替换 ----------------

def _round5(v):
    return round(v * 2) / 2


def _ceil5(v):
    """向上取到 0.5s：宁可多给半秒，也不能让镜头短于台词。"""
    return math.ceil(v * 2) / 2


def _names_of(ep, project_id):
    """角色名集合：项目角色表 + 本集反复出现的短前缀（≤4 字，排除字幕类标签）。"""
    names = set(cast_names(project_id))
    freq = {}
    for ln in (ep.get("script_text") or "").splitlines():
        m = DLG_RE.match(ln.strip())
        if not m:
            continue
        w = m.group("who").strip()
        if len(w) <= 4 and not _LABEL_RE.match(w):
            freq[w] = freq.get(w, 0) + 1
    names |= {w for w, c in freq.items() if c >= 2}
    return names


def plan_episode(ep, project_id=None):
    """一集剧本 → 新分镜列表（不写库）。语速跟随项目口播配置。"""
    try:
        cps = max(1.0, float(native_audio.pace_of(project_id).get("cps") or 5.0))
    except Exception:
        cps = 5.0
    names = _names_of(ep, project_id)
    shots = []
    for si, sc in enumerate(split_scenes(ep.get("script_text") or ""), 1):
        items = parse_lines("\n".join(sc["lines"]), names)
        if not items:
            continue
        for gi, g in enumerate(group_items(items, cps), 1):
            body_parts, dlg_parts, sfx_parts = [], [], []
            has_msg = False
            for it in g:
                if _is_say(it):
                    if it["act"]:
                        body_parts.append(it["act"])
                    if it["kind"] == "msg":
                        has_msg = True
                    dlg_parts.append(it["who"] + "：" + it["say"])
                elif it["kind"] == "sfx":
                    sfx_parts.append(it["text"])
                else:
                    body_parts.append(it["text"])
            # 只有台词没有动作时给画面兜底，避免 CUT 行空着（H3 会自由发挥）
            body = "；".join(body_parts)
            if not body:  # 空 CUT 行会让 H3 自由发挥，必须给画面
                body = _MSG_LINE if has_msg else _CONT_LINE
            dialogue = "\n".join(dlg_parts)
            # 台词必须装得下：同镜多轮对白是依次念的，口播时长要相加；
            # 一镜最多 10s，装不下就在 split_long_dialogue 里先按句切开了。
            speech = speech_total(g, cps)
            sec = min(MAX_SEC, max(MIN_SEC, _ceil5(max(sum(dur_of(it, cps) for it in g), speech))))
            look = look_of(body + dialogue)
            sound = "；".join(sfx_parts) or "环境音，无背景音乐"
            if look["hook"]:
                sound += "；钩子：" + look["hook"]
            shots.append({
                "code": "E%02d_S%02d" % (int(ep.get("no") or 0), gi),
                "seconds": sec, "body": body, "dialogue": dialogue,
                "soundscape": sound, "scene": sc["title"],
                "shot_size": look["shot_size"], "camera": look["camera"],
                "lens": look["lens"], "hook": look["hook"],
                "dialogue_sec": round(speech, 1),
                "fits": sec + 0.01 >= speech,
            })
    return shots


def preview(project_id):
    """整项目预演：每集旧镜数 vs 新镜数与样例，不写库。"""
    proj = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
    if not proj:
        raise ValueError("项目不存在")
    eps = db.rows("SELECT * FROM episodes WHERE project_id=? ORDER BY no", (project_id,))
    busy = db.one("SELECT COUNT(*) c FROM tasks WHERE project_id=? "
                  "AND status IN ('queued','running')", (project_id,))["c"]
    out = []
    for ep in eps:
        old = db.one("SELECT COUNT(*) c FROM shots WHERE project_id=? AND COALESCE(episode_no,0)=?",
                     (project_id, ep["no"]))["c"]
        shots = plan_episode(ep, project_id) if (ep.get("script_text") or "").strip() else []
        secs = [s["seconds"] for s in shots]
        out.append({
            "no": ep["no"], "title": ep["title"], "old_shots": old,
            "new_shots": len(shots), "has_script": bool((ep.get("script_text") or "").strip()),
            "avg": round(sum(secs) / len(secs), 1) if secs else 0,
            "over": sum(1 for s in shots if not s["fits"]),
            "samples": [{
                "code": s["code"], "seconds": s["seconds"], "body": s["body"][:60],
                "dialogue": (s["dialogue"] or "")[:60], "shot_size": s["shot_size"],
                "camera": s["camera"], "dialogue_sec": s["dialogue_sec"],
            } for s in shots[:3]],
        })
    pace = native_audio.pace_of(project_id)
    return {"ok": True, "skill": skill_info(), "busy": busy, "episodes": out,
            "total_old": sum(e["old_shots"] for e in out),
            "total_new": sum(e["new_shots"] for e in out),
            "total_over": sum(e["over"] for e in out),
            "range": [MIN_SEC, MAX_SEC],
            "pace": {"cps": pace.get("cps"), "locked": bool(pace.get("locked")),
                     "cue_chars": compiler_cue_chars(pace.get("cps"))}}


def apply(project_id):
    """替换执行：清旧（shots/tasks/frame_candidates）→ 写新分镜。"""
    prev = preview(project_id)
    if prev["busy"]:
        raise ValueError("队列还有 %d 个任务在跑或排队，先等它完成或停止，再重分镜" % prev["busy"])
    if not prev["total_new"]:
        raise ValueError("没有可用的剧集剧本（episodes.script_text 为空），无法重分镜")
    proj = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
    ts = db.now()
    db.execute("DELETE FROM shots WHERE project_id=?", (project_id,))
    db.execute("DELETE FROM tasks WHERE project_id=?", (project_id,))
    db.execute("DELETE FROM frame_candidates WHERE project_id=?", (project_id,))
    eps = db.rows("SELECT * FROM episodes WHERE project_id=? ORDER BY no", (project_id,))
    n = 0
    for ep in eps:
        for s in plan_episode({"no": ep["no"], "script_text": ep["script_text"]}, project_id):
            db.upsert_shot(project_id, {
                "code": s["code"], "seconds": s["seconds"], "body": s["body"],
                "dialogue": s["dialogue"], "soundscape": s["soundscape"],
                "scene": s["scene"], "shot_size": s["shot_size"],
                "camera": s["camera"], "episode_id": ep["id"],
                "episode_no": ep["no"], "content_hash": "",
            })
            n += 1
    db.execute("UPDATE projects SET updated_at=? WHERE id=?", (ts, project_id))
    db.audit("storyboard_replan", project_id,
             detail={"episodes": len(eps), "shots": n, "skill": skill_info()["found"]})
    return {"ok": True, "episodes": len(eps), "shots": n,
            "old": prev["total_old"], "skill": skill_info()}
