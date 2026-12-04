"""规范校对引擎：按《H3 规范 V1.3.1》六件套校对素材库与分镜（只读）。

规则来源：`豆包短剧工厂/docs/规范/00–05`，逐条映射到本系统的
`shots` / `assets` / `episodes` / 群演卡字段。每条规则带编号与规范出处，
便于回查原文档。

只读约定：不写库、不排队、不阻断出片；结论分 block / warn / info 三档。
- block：确定性错误（数据丢失、解析必然失败、台词装不下）
- warn ：高概率出片事故（锚定漂移、景别矛盾、字段错位）
- info ：口径差异或建议（引擎不同导致的规则不适用）

对照命令：`python -m core.specaudit <project_id> [--md <out.md>]`
"""
from __future__ import annotations

import os
import re
import time

from . import binder, compiler, db, era_lock, groupcast, media

# ---------------- 规则表（编号 -> 名称 / 规范出处 / 级别）----------------

RULES = {
    # 素材库
    "M-01": ("资产文件缺失", "01 §6 S-45", "block"),
    "M-02": ("场景名含路径分隔符", "01 §2.1 S-11", "warn"),
    "M-03": ("场景资产未被任何镜头引用", "01 §2.2 S-10", "warn"),
    "M-04": ("人物资产未被任何镜头绑定", "03 G2-5", "warn"),
    "M-05": ("道具资产未在正文出现", "01 §5.1 S-30", "info"),
    "M-06": ("人物缺少常用称呼别名", "01 §4.3", "warn"),
    "M-07": ("正文出现群体但无群演卡", "02 §4.5 / 03 G2-13", "warn"),
    # 分镜
    "J-01": ("画面描述为空", "03 G0-2", "block"),
    "J-02": ("画面/音效存在重复段", "03 G0-1", "block"),
    "J-03": ("场景头缺失或地点不可解析", "01 §2.1 S-10/S-11", "block"),
    "J-04": ("一镜出现两个地点", "01 §7 S-01", "warn"),
    "J-05": ("画面描述缺景别与空间锚", "02 §1 / 03 G1-2", "warn"),
    "J-06": ("景别字段与正文矛盾", "02 §1 G1-4", "warn"),
    "J-07": ("台词装不进镜长", "01 §3 / 02 §5.1", "block"),
    "J-08": ("台词说话人未建档", "02 §5.1 / 03 G3-1", "block"),
    "J-09": ("台词格式异常", "02 §5.1", "warn"),
    "J-10": ("人物裸奔（无参考图）", "03 G2-5", "block"),
    "J-11": ("场景槽与场景头不同地点", "02 §4.1 / 03 G2-3", "block"),
    "J-12": ("本镜不在场却写了引用", "01 §6 S-43", "warn"),
    "J-13": ("音效字段混入画面描述", "05 §2.6", "warn"),
    "J-14": ("音效字段为空", "05 §2.6", "warn"),
    "J-15": ("运镜缺失或写法不合规", "05 §2.4 / 03 G4-6/7", "warn"),
    "J-16": ("环绕写成结果词", "05 §2.1 反直觉规矩 2", "warn"),
    "J-17": ("年代错置（禁用词命中）", "01 §8 时代锚 / 05 §6", "block"),
    # 编译层（项目级）
    "C-01": ("运镜未进入视频提示词", "02 §2 / 05 §2.4", "block"),
    "C-02": ("场景头未进入视频提示词", "02 §3 三级优先", "warn"),
    "C-03": ("首帧提示词为中文（引擎差异）", "02 §0 G1-1", "info"),
}

# 景别词 -> 归一档
SIZE_WORDS = {
    "大特写": "close", "特写": "close", "近景": "close", "中近景": "mid",
    "中景": "mid", "全景": "wide", "远景": "wide", "远景/大全景": "wide",
    "extreme close": "close", "close-up": "close", "close shot": "close",
    "medium": "mid", "wide": "wide", "full shot": "wide",
}
SIZE_CODE = {"ECU": "close", "BCU": "close", "CU": "close", "MCU": "mid",
             "MS": "mid", "FS": "wide", "WS": "wide", "LS": "wide"}

# 群体词（正文出现即应有一张群演卡）
CROWD_WORDS = ("人群", "众人", "宾客", "客人", "村民", "老乡", "工人", "记者",
               "游客", "围观", "群众", "大伙", "街坊", "摊贩", "守兵", "士兵")

# 常用称呼（正文高频出现、但资产 alias 常缺）
ADDRESS_WORDS = ("二叔", "二婶", "大伯", "大叔", "大爷", "大娘", "爷爷", "奶奶",
                 "爸", "妈", "婆婆", "公公", "老支书", "支书", "老师", "先生",
                 "同志", "主任", "村长")

# 引号里是引述（听见"二叔"），判称呼规则前先剔除，否则会把转述当成对某人的称呼
QUOTED_RE = re.compile(r"“[^”]*”|\"[^\"]*\"|「[^」]*」|『[^』]*』")

# 音效字段里不该出现的画面词
VISUAL_WORDS = ("特写", "镜头", "画面", "推近", "拉远", "摇镜", "俯拍", "仰拍",
                "全景", "近景", "中景", "转场", "闪回", "眼神", "表情")
# 运镜里的结果词（官方要求拆成 truck + pan）
ORBIT_WORDS = ("环绕", "orbit", "arc shot")

PUNCT = "，。！？、…—“”‘’；：,.!?;:\"'（）()《》【】[] \n\t"

CPS = 5.0          # 本机锁定的日常偏快语速（字/秒）
FILL_MIN = 18      # 画面描述最小有效字数（低于此值多为纯情绪词）
SEC_MIN, SEC_MAX = 2.5, 15.0


# ---------------- 工具 ----------------

def _chars(text):
    return len(re.sub(r"[" + re.escape(PUNCT) + r"]", "", str(text or "")))


def _segments(text):
    """按中英文分号切段，去空、去纯'镜头'占位。"""
    out = []
    for p in re.split(r"[；;]", str(text or "")):
        p = p.strip().strip("，,、 ")
        if p and p not in ("镜头", "画面", "同上", "同前"):
            out.append(p)
    return out


def dedupe_text(text):
    """去掉重复段与占位段，保留首次出现顺序。"""
    seen, keep = set(), []
    for p in _segments(text):
        if p in seen:
            continue
        seen.add(p)
        keep.append(p)
    return "；".join(keep)


def _names(assets, kind):
    out = []
    for a in assets:
        if a.get("kind") == kind and a.get("name"):
            out.append(a)
    return out


def _hit_names(text, assets, kind):
    """正文里命中的资产名（含 alias）。"""
    t = str(text or "")
    hits = []
    for a in _names(assets, kind):
        cand = [a["name"]] + [x.strip() for x in str(a.get("alias") or "").split("|") if x.strip()]
        if any(c and c in t for c in cand):
            hits.append(a)
    return hits


def speech_of(dialogue):
    """(说话人, 纯台词列表)；兼容多行与空格分隔的 '角色：台词'。"""
    rows = []
    for line in re.split(r"[\n]", str(dialogue or "")):
        line = line.strip()
        if not line:
            continue
        m = re.match(r"^([^：:\s]{1,10})\s*[：:]\s*(.+)$", line)
        if m:
            rows.append((m.group(1).strip(), m.group(2).strip()))
        else:
            rows.append(("", line))
    return rows


# ---------------- 素材库检查 ----------------

def audit_assets(project_id, shots, assets):
    issues = []

    def add(rid, level, scope, msg, hits):
        issues.append({"id": rid, "level": level, "scope": scope, "msg": msg,
                       "hits": hits})

    # M-01 文件缺失（群演卡是文字卡，本来就没有定妆图）
    miss = []
    for a in assets:
        if (a.get("kind") or "") == "crowd":
            continue
        fn = (a.get("filename") or "").replace("\\", "/")
        if not fn or not media.resolve(fn):
            miss.append({"name": a.get("name"), "kind": a.get("kind"), "filename": fn})
    add("M-01", RULES["M-01"][2], "assets", "资产登记了文件名但解析不到实体图", miss)

    # M-02 场景名含路径分隔符
    bad = [{"name": a["name"], "why": "含 / 或 \\，既是路径分隔符又会切断场景头分词"}
           for a in _names(assets, "scene") if re.search(r"[/\\]", a["name"] or "")]
    add("M-02", RULES["M-02"][2], "assets", "场景名含路径分隔符，场景头分词后会匹配不到自己", bad)

    headers = " ".join(str(s.get("scene") or "") for s in shots)
    bodys = " ".join(str(s.get("body") or "") + str(s.get("dialogue") or "") for s in shots)

    # M-03 场景未引用
    orphan = []
    for a in _names(assets, "scene"):
        name = a["name"]
        used = name in headers or name in bodys or any(
            str(s.get("ref_scene") or "").endswith(name + ".png") for s in shots)
        if not used:
            orphan.append({"name": name})
    add("M-03", RULES["M-03"][2], "assets", "场景图存在但没有任何镜头用得到（场景头没回填或场景多余）", orphan)

    # M-04 人物未绑定（槽位 + 绑定表都算；只存在于绑定表时单列"未写回槽位"）
    slot_used, linked = set(), set()
    for s in shots:
        for k in ("ref_a", "ref_b"):
            fn = str(s.get(k) or "")
            if fn:
                slot_used.add(os.path.basename(fn))
    for ln in db.rows("SELECT l.asset_id, a.filename FROM shot_assets l "
                      "JOIN assets a ON a.id=l.asset_id WHERE l.project_id=?",
                      (project_id,)):
        if ln.get("filename"):
            linked.add(os.path.basename(str(ln["filename"])))
    idle = []
    for a in _names(assets, "character"):
        fn = os.path.basename(str(a.get("filename") or ""))
        if fn and fn not in slot_used and fn not in linked:
            idle.append({"name": a["name"], "filename": fn, "why": "槽位与绑定表都没有"})
    add("M-04", RULES["M-04"][2], "assets", "人物定妆图已建但从未绑定到任何镜头参考槽", idle)

    # M-05 道具未被提及（允许半截名，如「木牌」对应「旧居木牌」）
    idle_prop = []
    for a in _names(assets, "prop"):
        nm = a["name"]
        if nm in bodys or (len(nm) > 2 and nm[-2:] in bodys):
            continue
        idle_prop.append({"name": nm})
    add("M-05", RULES["M-05"][2], "assets", "道具资产建了但正文/台词里没出现（可能多余，或正文没点名）",
        idle_prop)

    # M-06 称呼别名缺口：称呼必须紧贴角色名出现（「二叔魏二根」），
    # 否则只是别人在叫这个人，不代表该角色缺这个别名。
    gap = []
    for a in _names(assets, "character"):
        al = str(a.get("alias") or "")
        cand = [a["name"]] + [x for x in al.split("|") if x]
        name = a["name"]
        for w in ADDRESS_WORDS:
            if w in cand or w in name or w not in bodys:
                continue
            pat = re.compile(r"(?:%s[^，。！？；：\s]{0,3}%s)|(?:%s[^，。！？；：\s]{0,3}%s)"
                             % (re.escape(w), re.escape(name), re.escape(name), re.escape(w)))
            for s in shots:
                t = str(s.get("body") or "") + " " + str(s.get("dialogue") or "")
                # 引号里是转述别人的话（听见"二叔""老家"），不是对这个角色的称呼
                t = QUOTED_RE.sub("", t)
                if pat.search(t) and not any(g["name"] == name and g["missing"] == w
                                             for g in gap):
                    gap.append({"name": name, "missing": w, "code": s.get("code")})
                    break
    add("M-06", RULES["M-06"][2], "assets", "称呼紧贴角色名出现，但 alias 没登记，指代与检索都会漏", gap[:40])

    # M-07 群演缺卡
    try:
        g = groupcast.audit(project_id)
        gaps = g.get("gaps") or []
    except Exception as e:                                  # pragma: no cover
        gaps = [{"error": str(e)[:80]}]
    add("M-07", RULES["M-07"][2], "assets", "正文写到群体，但没有对应群演卡（会自由发挥服饰与人数）", gaps)
    return issues


# ---------------- 分镜检查 ----------------

def audit_shots(project_id, shots, assets, episodes):
    issues = []
    chars = _names(assets, "character")
    scenes = _names(assets, "scene")
    try:
        gc_names = groupcast.names(project_id)
    except Exception:
        gc_names = set()

    def add(rid, scope, msg, hits, level=None):
        issues.append({"id": rid, "level": level or RULES[rid][2], "scope": scope,
                       "msg": msg, "hits": hits})

    empty, dup, bad_loc, two_loc = [], [], [], []
    short, size_bad, over, spk_bad, fmt_bad = [], [], [], [], []
    bare, loc_mismatch, ghost_ref = [], [], []
    sfx_visual, sfx_empty, cam_bad, orbit = [], [], [], []
    era_bad = []

    for s in shots:
        code = s.get("code")
        body = str(s.get("body") or "")
        dlg = str(s.get("dialogue") or "")
        sfx = str(s.get("soundscape") or "")
        sec = float(s.get("seconds") or 0)
        text = body + " " + dlg

        # J-17 年代错置：只在项目配了时代锁定（ban_zh/ban_audit）时生效。
        # 微信/手机出现在 1980 年代不是"写法不美"，是成片直接废——观众一眼出戏。
        if era_lock.load(project_id, s.get("episode_no")):
            hitw, fields = [], []
            for fname, fval in (("body", body), ("dialogue", dlg), ("soundscape", sfx)):
                got = era_lock.audit_hits(project_id, fval, s.get("episode_no"))
                if got:
                    fields.append(fname)
                    hitw.extend(w for w in got if w not in hitw)
            if hitw:
                era_bad.append({"code": code, "words": hitw, "fields": fields})

        # J-01 空描述
        if not body.strip():
            empty.append({"code": code})

        # J-02 重复段
        for field, val in (("body", body), ("soundscape", sfx)):
            segs = _segments(val)
            if len(segs) != len(set(segs)):
                dup.append({"code": code, "field": field,
                            "segs": len(segs), "uniq": len(set(segs))})

        # J-03 场景头可解析
        if binder.scene_of(s, scenes) is None:
            bad_loc.append({"code": code, "scene": s.get("scene") or ""})

        # J-04 一镜两地：必须是「从 A 到/进/出 B」或明确的进出地点动作，
        # 「从枕头底下摸出」这类工具/方位短语不算换地点。
        if re.search(r"从[^，。；]{1,8}(?:走到|来到|进入|走出|走进|赶到|回到|冲向|钻进)[^，。；]{0,8}", body) \
                or re.search(r"走进|走出|跨进|跨出|推门进|夺门", body):
            if len(_hit_names(body, scenes, "scene")) >= 1 or re.search(r"门口|门外|院子|屋里|巷|大门", body):
                two_loc.append({"code": code, "body": body[:40]})

        # J-05 缺景别与空间锚
        has_size = any(w in body for w in SIZE_WORDS)
        if body.strip() and _chars(body) < FILL_MIN and not has_size:
            short.append({"code": code, "chars": _chars(body), "body": body[:30]})

        # J-06 景别矛盾：按最长匹配取词。「中近景」含子串「近景」，若按字典序先命中
        # 短词会把 MCU 误判成 close 档；规则本该看正文里最具体的那个景别词。
        code_size = SIZE_CODE.get(str(s.get("shot_size") or "").upper(), "")
        for w in sorted(SIZE_WORDS, key=len, reverse=True):
            if w in body:
                if code_size and SIZE_WORDS[w] != code_size:
                    size_bad.append({"code": code, "shot_size": s.get("shot_size"),
                                     "word": w, "chars": _chars(body)})
                break

        # J-07 台词容量
        lines = speech_of(dlg)
        n_chars = sum(_chars(t) for _, t in lines)
        need = n_chars / CPS
        if n_chars and sec and need > sec * 1.1:
            over.append({"code": code, "chars": n_chars, "sec": sec,
                         "need": round(need, 1), "gap": round(need - sec, 1)})

        # J-08 说话人建档
        known = {a["name"] for a in chars}
        for a in chars:
            known.update(x for x in str(a.get("alias") or "").split("|") if x)
        known.update(gc_names)
        for who, _t in lines:
            if who and who not in known and not any(
                    x["code"] == code and x["who"] == who for x in spk_bad):
                spk_bad.append({"code": code, "who": who})
        # J-09 格式
        if dlg.strip() and any(not w for w, _ in lines):
            fmt_bad.append({"code": code, "dlg": dlg[:30]})
        elif re.search(r"[（(]\s*\d+(\.\d+)?\s*[sS秒]", dlg):
            fmt_bad.append({"code": code, "dlg": "台词里带时间窗数字"})

        # J-10 裸奔
        has_ref = bool(str(s.get("ref_a") or "") or str(s.get("ref_b") or ""))
        persons = _hit_names(text, chars, "character")
        if persons and not has_ref:
            bare.append({"code": code, "who": [p["name"] for p in persons][:3]})

        # J-11 场景槽与场景头
        rs = str(s.get("ref_scene") or "")
        if rs:
            pick = binder.scene_of(s, scenes)
            if pick and os.path.basename(rs) != str(pick.get("filename") or "").split("/")[-1]:
                loc_mismatch.append({"code": code, "ref_scene": rs,
                                     "scene_head": s.get("scene"),
                                     "expect": pick.get("name")})

        # J-12 不在场却挂引用（正文只用「她/他」指代时无法判定在场，跳过）
        if not re.search(r"她|他|两人|三人|兄妹|众人", body) and not _hit_names(text, chars, "character"):
            pass
        else:
            for k in ("ref_a", "ref_b"):
                fn = os.path.basename(str(s.get(k) or ""))
                for a in chars:
                    if os.path.basename(str(a.get("filename") or "")) != fn:
                        continue
                    al = [a["name"]] + [x for x in str(a.get("alias") or "").split("|") if x]
                    named = any(x in text for x in al)
                    pn = bool(re.search(r"她|他|两人|三人|兄妹", body))
                    if not named and not pn and not any(
                            g["code"] == code and g["who"] == a["name"] for g in ghost_ref):
                        ghost_ref.append({"code": code, "who": a["name"]})

        # J-13/14 音效字段
        if sfx.strip():
            if any(w in sfx for w in VISUAL_WORDS):
                sfx_visual.append({"code": code, "sfx": sfx[:40]})
        else:
            sfx_empty.append({"code": code})

        # J-15/16 运镜
        cam = str(s.get("camera") or "").strip()
        if not cam:
            cam_bad.append({"code": code, "why": "空"})
        elif any(w in cam for w in ORBIT_WORDS):
            orbit.append({"code": code, "camera": cam})
        elif not re.search(r"推|拉|摇|移|跟|升降|固定|手持|环绕|zoom|push|pan|tilt|track", cam, re.I):
            cam_bad.append({"code": code, "why": "无法映射", "camera": cam})

    add("J-01", "shots", "画面描述为空，首帧与视频提示词都没有内容", empty)
    add("J-02", "shots", "同一段内容被重复拼接（重分镜写回时产生），占字数也让模型重复动作", dup)
    add("J-03", "shots", "场景头不含可解析的地点，场景锚定与场景句都会落空", bad_loc)
    add("J-04", "shots", "一镜里跨了两个地点，H3 会自己二选一", two_loc)
    add("J-05", "shots", "描述过短且无景别，只有情绪/动作词，画面空间没有锚点", short)
    add("J-06", "shots", "shot_size 与正文写的景别档位不一致，动作段会与画面矛盾", size_bad)
    add("J-07", "shots", "按 5 字/秒算台词装不进镜长，出片后配音对不上口型", over)
    add("J-08", "shots", "台词说话人不在角色表/群演卡里，音色会落到默认", spk_bad)
    add("J-09", "shots", "台词行没有『角色：内容』结构或夹带时间窗", fmt_bad)
    add("J-10", "shots", "正文点了角色，但参考槽为空，人物只能靠文字猜", bare)
    add("J-11", "shots", "ref_scene 与场景头解析出的地点不是同一处（锚错景）", loc_mismatch)
    add("J-12", "shots", "本镜正文没这个人，参考槽却挂了他的定妆图", ghost_ref)
    add("J-13", "shots", "音效字段写了画面内容（特写/镜头/表情），官方口径只允许物理声", sfx_visual)
    add("J-14", "shots", "音效字段为空，出片没有环境声", sfx_empty)
    add("J-15", "shots", "运镜缺失或无法映射到官方词表", cam_bad)
    # J-16 环绕：camera 字段是导演侧的中文枚举（UI 下拉在用），不该为迁就引擎改成英文。
    # 结构层开启时 MOTION_ZH 已把「缓慢环绕」译成官方 truck left + pan right，
    # 规范要求（进 prompt 的运镜句）已满足，这里降为 info 提示，不再算待修项。
    orbit_mapped = bool(orbit) and all(compiler.MOTION_ZH.get(h["camera"]) for h in orbit)
    if getattr(compiler.config, "PROMPT_STRUCT", False) and orbit_mapped:
        add("J-16", "shots", "环绕字段保留中文枚举，结构层已按官方口径译成 "
                              "truck left + pan right 进提示词（无需改 camera）",
            orbit, level="info")
    else:
        add("J-16", "shots", "环绕写成『环绕』，官方要求拆成 truck left + pan right", orbit)
    add("J-17", "shots", "正文/台词/音效出现该时代不存在的物件或说法（项目已配时代锁定），"
                          "成片一眼穿帮；改写成同时代表达，台词尽量只换载体不换意思", era_bad)
    return issues


# ---------------- 编译层检查（项目级，按实现实读）----------------

def audit_compiler(project, shots, assets):
    issues = []
    sample = None
    for s in shots:
        if str(s.get("camera") or "").strip():
            sample = s
            break
    if not sample:
        return issues
    prompt = compiler.build_prompt_text(project, sample, with_scene=False)
    cam = str(sample.get("camera") or "").strip()
    scene = str(sample.get("scene") or "").strip()
    struct_on = bool(getattr(compiler.config, "PROMPT_STRUCT", False))
    _line, motion = compiler.structure_line(sample)

    # C-01 运镜是否真的进了视频提示词
    in_prompt = bool(motion and motion in prompt) or (cam in prompt)
    if not in_prompt:
        issues.append({"id": "C-01", "level": "block", "scope": "compiler",
                       "msg": "运镜（camera）没有进入 H3 视频提示词：单镜无运镜时 H3 有概率"
                              "自己切镜；开启 SD_STUDIO_PROMPT_STRUCT=1 后由结构层补齐",
                       "hits": [{"code": sample.get("code"), "camera": cam}]})

    # C-02 地点/内外/时段是否进入视频提示词
    if scene and scene not in prompt:
        issues.append({"id": "C-02", "level": "warn", "scope": "compiler",
                       "msg": "shots.scene（地点·内外·时段）没有进入视频提示词，"
                              "场景只能靠正文与场景参考图表达",
                       "hits": [{"code": sample.get("code"), "scene": scene}]})

    # C-03 中文口径（本系统设计选择，与豆包全英文链路的差异）
    if re.search(r"[\u4e00-\u9fff]", prompt):
        issues.append({"id": "C-03", "level": "info", "scope": "compiler",
                       "msg": "视频提示词是中文口径（本系统用 Qwen 图像 + H3 本地工作流，"
                              "中文是设计选择；规范 G1-1 的『全英文』针对豆包链路）",
                       "hits": [{"code": sample.get("code"),
                                 "struct_layer": "on" if struct_on else "off"}]})
    return issues


# ---------------- 汇总 ----------------

def audit(project_id):
    project = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
    if not project:
        raise ValueError("项目不存在")
    shots = db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (project_id,))
    assets = db.rows("SELECT * FROM assets WHERE project_id=?", (project_id,))
    episodes = db.rows("SELECT * FROM episodes WHERE project_id=? ORDER BY no", (project_id,))

    issues = (audit_assets(project_id, shots, assets)
              + audit_shots(project_id, shots, assets, episodes)
              + audit_compiler(project, shots, assets))

    counts = {"block": 0, "warn": 0, "info": 0}
    for it in issues:
        n = len(it["hits"])
        it["count"] = n
        if n:
            counts[it["level"]] += n
    issues = [i for i in issues if i["count"]]
    issues.sort(key=lambda x: ({"block": 0, "warn": 1, "info": 2}[x["level"]], -x["count"]))
    return {"ok": True, "project_id": project_id, "project": project.get("name"),
            "shots": len(shots), "assets": len(assets), "episodes": len(episodes),
            "counts": counts, "rules": [{"id": i["id"], "name": RULES[i["id"]][0],
                                         "level": i["level"], "spec": RULES[i["id"]][1],
                                         "count": i["count"], "hits": i["hits"][:30]}
                                        for i in issues],
            "at": time.strftime("%Y-%m-%d %H:%M:%S")}


def summary(project_id):
    r = audit(project_id)
    return {"ok": True, "shots": r["shots"], "assets": r["assets"],
            "counts": r["counts"], "blocks": [x["id"] for x in r["rules"] if x["level"] == "block"],
            "warns": [x["id"] for x in r["rules"] if x["level"] == "warn"]}


def to_markdown(project_id):
    r = audit(project_id)
    c = r["counts"]
    out = ["# 规范校对报告 · %s" % (r["project"] or r["project_id"]), "",
           "> 校对引擎：`core/specaudit.py`（只读）；依据：《H3 规范 V1.3.1》`00–05` 六件套",
           "> 项目：`%s` ｜ 镜头 %d ｜ 资产 %d ｜ 集数 %d ｜ 生成于 %s"
           % (r["project_id"], r["shots"], r["assets"], r["episodes"], r["at"]), "",
           "## 1. 结论", "",
           "| 档位 | 命中 |", "|---|---|",
           "| block（确定性错误） | %d |" % c["block"],
           "| warn（高概率事故） | %d |" % c["warn"],
           "| info（口径差异/建议） | %d |" % c["info"], "",
           "## 2. 规则命中表", "",
           "| 编号 | 检查项 | 级别 | 命中 | 规范出处 |", "|---|---|---|---|---|"]
    for x in r["rules"]:
        out.append("| %s | %s | %s | %d | %s |"
                   % (x["id"], x["name"], x["level"], x["count"], x["spec"]))
    out += ["", "## 3. 明细", ""]
    for x in r["rules"]:
        out.append("### %s %s（%d）" % (x["id"], x["name"], x["count"]))
        out.append("")
        for h in x["hits"][:12]:
            out.append("- `%s` %s" % (h.get("code") or h.get("name") or "-",
                                      " ｜ ".join("%s=%s" % (k, v) for k, v in h.items()
                                                  if k not in ("code", "name"))))
        if x["count"] > len(x["hits"][:12]):
            out.append("- …… 其余 %d 条见接口 `/api/projects/%s/specaudit`"
                       % (x["count"] - len(x["hits"][:12]), r["project_id"]))
        out.append("")
    return "\n".join(out)


if __name__ == "__main__":                                  # pragma: no cover
    import sys
    if len(sys.argv) < 2:
        print("用法: python -m core.specaudit <project_id> [--md out.md]")
        raise SystemExit(2)
    pid = sys.argv[1]
    if "--md" in sys.argv and sys.argv.index("--md") + 1 < len(sys.argv):
        path = sys.argv[sys.argv.index("--md") + 1]
        with open(path, "w", encoding="utf-8") as f:
            f.write(to_markdown(pid))
        print("written:", path)
    s = summary(pid)
    print("镜头 %d / 资产 %d" % (s["shots"], s["assets"]))
    print("block=%d warn=%d info=%d" % (s["counts"]["block"], s["counts"]["warn"],
                                        s["counts"]["info"]))
    print("block 规则:", s["blocks"])
