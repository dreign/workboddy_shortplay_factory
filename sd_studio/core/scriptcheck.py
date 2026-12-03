"""剧本 ingest：把剧本读进来，并做可指认的八类体检。

为什么是规则而不是「让模型通读一遍」：
- 规则结论带集号与行号，作者能直接跳过去改；模型结论无法复核，也进不了回归测试。
- 语义判断（动机是否成立、价值观是否跑偏、史实是否准确）留给人工；每一类都显式标注
  「自动能查什么 / 还要人看什么」，不把「没报警」伪装成「没问题」。

八类与用户口径一一对应：
    语法拼写逻辑 / 时间线 / 伏笔 / 爽点 / 前文衔接 / 风格 / 人物设定 / 环境设定
"""
from __future__ import annotations

import os
import re
from datetime import datetime

from . import config, db

# ---------------- 类别与规则清单 ----------------

CATS = [
    ("grammar", "语法 / 拼写 / 逻辑",
     "括号配对、空台词、错别字词表、重复台词、台词归属",
     "人物动机是否成立、因果是否自洽，需要通读判断"),
    ("timeline", "时间线",
     "集号连续、日/夜/内外标注、标称时长与台词量、跨集昼夜跳变",
     "闪回与插叙的先后关系，需要对照大纲判断"),
    ("foreshadow", "伏笔",
     "道具母题的埋设与回收、回收前是否有铺垫、未使用道具",
     "伏笔是否被观众记住（显著性），属于观感判断"),
    ("payoff", "爽点",
     "每集是否有钩子、爽点词密度、连续无爽点、大揭露位置",
     "爽点是否真的解气，依赖表演与剪辑节奏"),
    ("continuity", "前文衔接",
     "集尾钩子是否被下集回应、相邻集是否重复、主角是否长期缺席、开场是否与前文勾连",
     "人物关系变化是否自然，需要连着看"),
    ("style", "风格",
     "竖屏画幅、开场景别、台词条数与长度、画面标注密度、书面语、旁白比例",
     "语感是否像红果短剧，需要人读台词"),
    ("character", "人物设定",
     "台词角色是否登记、登记角色是否出场、全名/简称混用、设定姓名未建档",
     "性格与台词是否贴脸，需要对照人设"),
    ("scene", "环境设定",
     "集头场景是否在环境库、名称归一、内/外与日/夜冲突、镜头表场景一致性",
     "空间调度是否拍得出来，需要看景"),
]

RULES = {
    "G1": ("grammar", "括号/引号配对"),
    "G2": ("grammar", "空台词"),
    "G3": ("grammar", "重复标点"),
    "G4": ("grammar", "错别字词表"),
    "G5": ("grammar", "半角标点"),
    "G6": ("grammar", "台词归属歧义"),
    "G7": ("grammar", "重复台词"),
    "T1": ("timeline", "集号连续"),
    "T2": ("timeline", "日/夜/内外标注"),
    "T3": ("timeline", "标称时长与台词量"),
    "T4": ("timeline", "跨集昼夜跳变"),
    "T5": ("timeline", "时间跳跃词"),
    "F1": ("foreshadow", "母题未回收"),
    "F2": ("foreshadow", "回收缺铺垫"),
    "F3": ("foreshadow", "道具未使用"),
    "P1": ("payoff", "集尾钩子"),
    "P2": ("payoff", "单集爽点"),
    "P3": ("payoff", "连续无爽点"),
    "P4": ("payoff", "大揭露位置"),
    "C1": ("continuity", "钩子回应"),
    "C2": ("continuity", "相邻集重复"),
    "C3": ("continuity", "主角缺席"),
    "S1": ("style", "竖屏画幅"),
    "S2": ("style", "开场景别"),
    "S3": ("style", "台词条数"),
    "S4": ("style", "画面标注密度"),
    "S5": ("style", "书面语"),
    "S6": ("style", "半角引号"),
    "S7": ("style", "单条台词长度"),
    "S8": ("style", "旁白比例"),
    "H1": ("character", "台词角色登记"),
    "H2": ("character", "登记角色出场"),
    "H3": ("character", "姓名写法一致"),
    "H4": ("character", "设定姓名建档"),
    "H5": ("character", "年龄一致"),
    "E1": ("scene", "场景在环境库"),
    "E2": ("scene", "场景名称归一"),
    "E3": ("scene", "内外景一致"),
    "E4": ("scene", "日夜景一致"),
    "E5": ("scene", "镜头表场景一致"),
    "E6": ("scene", "环境被使用"),
}

SEV_WEIGHT = {"error": 10, "warn": 3, "info": 1}
SEV_NAME = {"error": "严重", "warn": "警告", "info": "提示"}

TYPO = {
    "既使": "即使", "按装": "安装", "松驰": "松弛", "修茸": "修葺",
    "寒喧": "寒暄", "凑和": "凑合", "分岐": "分歧", "做为": "作为",
    "膺品": "赝品", "迫不急待": "迫不及待", "一如继往": "一如既往",
    "按耐": "按捺", "气慨": "气概", "震憾": "震撼", "穿流不息": "川流不息",
}

PAYOFF = ("打脸", "反转", "揭穿", "揭露", "曝光", "亮出", "甩出", "军功章", "证明",
          "身份", "傻眼", "死寂", "哗然", "震惊", "炸锅", "倒吸", "僵住", "脸色",
          "跪下", "跪着", "认罪", "道歉", "求", "崩溃", "反击", "闭嘴", "无地自容")

HOOK = ("钩子", "悬念", "定格", "黑场", "伏笔", "彩蛋", "？！", "？", "?")
# 判定「上集钩子有没有被接住」时只认显式标记：问号太常见，会把普通对白也算成悬念。
HOOK_STRICT = ("钩子", "悬念", "定格", "黑场", "伏笔", "彩蛋", "预告", "下一集")

REVEAL = ("打开", "撬开", "撬", "取出", "拿出", "掏出", "亮出", "摊开", "展开",
          "翻开", "挂好", "挂上", "签下", "签", "看清", "念", "读", "核实",
          "证实", "确认", "鉴定", "捐赠", "展出", "现世", "曝光", "递")

TRANSIT = ("次日", "第二天", "当晚", "夜里", "深夜", "清晨", "一早", "午后", "傍晚",
           "三天后", "几天后", "与此同时", "另一边", "回到", "转眼", "半个月",
           "一个月", "半年", "一年", "三年后", "多年", "当天")

WRITTEN = ("然而", "此外", "综上", "予以", "旋即", "不由得", "甚是", "颇为", "极为")

MOTIF_KEYS = {
    "油布铁盒": ["铁盒", "铁盒子", "油布包", "油布"],
    "铁道游击队合影": ["照片", "合影", "老照片"],
    "队员证明书": ["证明书", "证明", "证件"],
    "军功章": ["军功章", "勋章", "奖章"],
    "铜钥匙": ["钥匙"],
    "离婚协议书": ["离婚协议", "协议书"],
    "旧居木牌": ["木牌", "牌匾"],
}

INDOOR = ("室内", "土房", "客厅", "卧室", "办公室", "展厅", "小屋", "宴会厅",
          "出租屋", "屋里", "房内", "西屋")
OUTDOOR = ("院子", "院内", "院墙", "门口", "院门", "村口", "大路", "麦垛", "槐树",
           "田野", "农田", "门外", "村道")
NIGHT = ("月光", "夜色", "夜景", "夜里", "深夜")
DAY = ("日景", "白天", "午后", "阳光", "正午")

# 「干部」「村民」这类词既是人名后缀也是普通名词（护送干部），
# 用 2 字后缀去匹配会把路人当成角色，因此这些后缀只认全名。
GENERIC_TAIL = {"干部", "村民", "支书", "主任", "医生", "护士", "老板", "经理",
                "司机", "老师", "同志", "老人", "女人", "男人", "孩子", "姑娘",
                "小伙", "警察", "律师", "记者", "领导", "书记", "队长", "班长",
                "阿姨", "大叔", "大爷", "大娘", "奶奶", "爷爷", "婆婆", "公公"}

NOT_ROLE = {"微信文字", "字幕", "画外音", "旁白", "手机", "电视", "广播", "弹幕",
            "系统", "提示", "短信", "村民", "宾客", "众人", "工作人员", "战友",
            "记者", "邻居", "主持人", "民警", "律师", "医生", "护士", "画外"}

CROWD = {"村民", "宾客", "众人", "工作人员", "战友", "记者", "邻居", "民警",
         "律师", "主持人", "医生"}

DIALOGUE_RE = re.compile(r"^([\u4e00-\u9fa5A-Za-z0-9·]{2,4})(（[^）]*）)?[：:]")
CJK = r"\u4e00-\u9fa5"


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _norm(s):
    return re.sub(r"[^\u4e00-\u9fa5A-Za-z0-9]", "", s or "")


def _bigrams(s):
    s = _norm(s)
    return {s[i:i + 2] for i in range(max(0, len(s) - 1))}


def _similar(a, b):
    """两段文本的字符 2-gram 相似度，用来查重复与勾连。"""
    x, y = _bigrams(a), _bigrams(b)
    if not x or not y:
        return 0.0
    return len(x & y) / min(len(x), len(y))


# ---------------- 载入与解析 ----------------

def _load(project_id):
    project = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
    if not project:
        return None
    episodes = db.rows(
        "SELECT * FROM episodes WHERE project_id=? ORDER BY no", (project_id,))
    assets = db.rows("SELECT * FROM assets WHERE project_id=?", (project_id,))
    shots = db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (project_id,))
    return {"project": project, "episodes": episodes, "assets": assets, "shots": shots}


def _alias_map(assets):
    """人物名 → 素材；同时收 2 字简称（清禾 / 桂兰），用于识别台词归属。"""
    by_name, alias = {}, {}
    for a in assets:
        if a.get("kind") != "character":
            continue
        name = (a.get("name") or "").strip()
        if not name:
            continue
        by_name[name] = a
        alias.setdefault(name, a)
        if len(name) >= 3:
            alias.setdefault(name[-2:], a)
    return by_name, alias


def _ep_meta(ep):
    raw = (ep.get("synopsis") or "").strip()
    parts = [p for p in re.split(r"[｜|]", raw) if p]
    day = io = scene = ""
    rest = []
    for p in parts:
        if p in ("日", "夜", "晨", "黄昏", "凌晨", "傍晚"):
            day = day or p
        elif p in ("内", "外", "内外"):
            io = io or p
        else:
            rest.append(p)
    scene = rest[0] if rest else ""
    return day, io, scene


def _parse(text, alias):
    """把一集拆成行：block（【】画面/音效）、dialogue（角色台词）、action（叙述）。"""
    rows = []
    names = sorted(alias, key=len, reverse=True)
    for n, raw in enumerate((text or "").split("\n"), 1):
        t = raw.strip()
        if not t:
            continue
        row = {"n": n, "text": t, "kind": "action", "role": "", "cue": "", "said": "",
               "asset": None, "inline": False}
        if t[0] in "【［[":
            row["kind"] = "block"
            rows.append(row)
            continue
        hit = None
        for name in names:
            if not t.startswith(name):
                continue
            rest = t[len(name):]
            if rest[:1] in ("（", "("):
                close = max(rest.find("）"), rest.find(")"))
                if close > 0 and rest[close + 1:close + 2] in ("：", ":"):
                    hit = (name, rest[1:close], rest[close + 2:].strip())
                break
            if rest[:1] in ("：", ":"):
                hit = (name, "", rest[1:].strip())
            else:
                row["inline"] = True
            break
        if hit:
            row.update(kind="dialogue", role=hit[0], cue=hit[1], said=hit[2])
            row["asset"] = alias.get(hit[0])
            rows.append(row)
            continue
        if t[0] not in "【" and "：" in t:
            m = DIALOGUE_RE.match(t)
            if m and m.group(1) not in NOT_ROLE:
                row.update(kind="dialogue", role=m.group(1), cue=(m.group(2) or "")[1:-1],
                           said=t[m.end():].strip())
                rows.append(row)
                continue
        rows.append(row)
    return rows


def _match_scene(text, scenes):
    """把一个自由写法的场景名归一到环境库；返回 (asset, score)。"""
    b = _bigrams(text)
    best, best_score = None, 0.0
    for a in scenes:
        ab = _bigrams(a.get("name") or "")
        if not ab or not b:
            continue
        inter = len(b & ab)
        score = inter / len(b)
        if (inter >= 2 or (inter >= 1 and len(b) <= 6)) and score > best_score:
            best, best_score = a, score
    if best and best_score >= 0.15:
        return best, best_score
    return None, best_score


def _doc_file(project):
    base = os.path.join(config.DATA, "projects", project.get("name") or "")
    if not os.path.isdir(base):
        return ""
    for name in sorted(os.listdir(base)):
        if name.startswith("剧本") and name.endswith(".md"):
            return os.path.join(base, name)
    return ""


# ---------------- 文档（界面展示用） ----------------

def document(project_id, episode_no=None):
    """给界面读的剧本正文：一集一段，带行号与角色标记。"""
    ctx = _load(project_id)
    if not ctx:
        return None
    eps = ctx["episodes"]
    if not eps:
        return {"project": ctx["project"], "episodes": [], "episode": None,
                "text": "", "lines": [], "source": {"file": "", "exists": False}}
    want = int(episode_no or eps[0]["no"])
    ep = next((e for e in eps if int(e["no"]) == want), eps[0])
    _, alias = _alias_map(ctx["assets"])
    rows = _parse(ep.get("script_text") or "", alias)
    day, io, scene = _ep_meta(ep)
    path = _doc_file(ctx["project"])
    return {
        "project": {"id": ctx["project"]["id"], "name": ctx["project"]["name"]},
        "episode": {
            "id": ep["id"], "no": ep["no"], "title": ep.get("title") or "",
            "synopsis": ep.get("synopsis") or "", "day": day, "io": io, "scene": scene,
            "seconds": ep.get("target_seconds"), "chars": len(ep.get("script_text") or ""),
            "lines": len(rows),
            "dialogues": sum(1 for r in rows if r["kind"] == "dialogue"),
            "blocks": sum(1 for r in rows if r["kind"] == "block"),
        },
        "episodes": [{
            "no": e["no"], "title": e.get("title") or "",
            "synopsis": e.get("synopsis") or "",
            "chars": len(e.get("script_text") or ""),
            "has_text": bool((e.get("script_text") or "").strip()),
        } for e in eps],
        "text": ep.get("script_text") or "",
        "lines": rows,
        "source": {
            "file": path.replace("\\", "/") if path else "",
            "exists": bool(path),
            "bytes": os.path.getsize(path) if path and os.path.isfile(path) else 0,
        },
    }


# ---------------- 体检 ----------------

class _Bag:
    def __init__(self):
        self.items = []

    def add(self, cat, sev, ep, line, title, detail, ev="", fix="", rule=""):
        assert rule in RULES, rule
        self.items.append({
            "id": f"{rule}-{ep}-{line}", "cat": cat, "sev": sev, "ep": int(ep or 0),
            "line": int(line or 0), "title": title, "detail": detail,
            "ev": (ev or "").strip()[:160], "fix": fix, "rule": rule,
        })


def run(project_id, episode_no=None):
    """执行八类体检。episode_no 只影响「逐集体检」的范围，跨集规则仍读取全集。"""
    ctx = _load(project_id)
    if not ctx:
        return None
    eps, assets, shots = ctx["episodes"], ctx["assets"], ctx["shots"]
    by_name, alias = _alias_map(assets)
    chars = [a for a in assets if a.get("kind") == "character"]
    scenes = [a for a in assets if a.get("kind") == "scene"]
    props = [a for a in assets if a.get("kind") == "prop"]
    bag = _Bag()

    paras = []
    for ep in eps:
        day, io, scene = _ep_meta(ep)
        rows = _parse(ep.get("script_text") or "", alias)
        ep["_day"], ep["_io"], ep["_scene"] = day, io, scene
        ep["_rows"] = rows
        ep["_text"] = ep.get("script_text") or ""
        paras.append(ep)
    paras.sort(key=lambda e: int(e["no"]))

    # ---------- 语法 / 拼写 / 逻辑 ----------
    dup_said = {}
    inline_hits = []
    for ep in paras:
        no = int(ep["no"])
        halfwidth = 0
        for r in ep["_rows"]:
            t, n = r["text"], r["n"]
            if t.count("（") != t.count("）") or t.count("【") != t.count("】"):
                bag.add("grammar", "warn", no, n, "括号未配对",
                        "这一行的全角括号数量不对称，排版或台词边界会断在这里。",
                        t, "补齐或删掉多余的括号。", "G1")
            if r["kind"] == "dialogue" and not r["said"] and not r["cue"]:
                bag.add("grammar", "error", no, n, "空台词",
                        f"{r['role']} 有一个冒号，但后面没有内容，出片时会得到一段无声口型。",
                        t, "补台词，或把这行改成动作描述。", "G2")
            for pat, label in ((r"。。+", "句号"), (r"，，+", "逗号"), (r"、、+", "顿号"),
                               (r"；；+", "分号")):
                if re.search(pat, t):
                    bag.add("grammar", "info", no, n, f"重复{label}",
                            "连续标点通常是输入时的手误；若是有意拖长语气，建议改用省略号。",
                            t, "改为一个标点或「……」。", "G3")
            for wrong, right in TYPO.items():
                if wrong in t:
                    bag.add("grammar", "warn", no, n, f"疑似错别字：{wrong} → {right}",
                            "命中错别字词表（只收无歧义的常见误写）。",
                            t, f"改为「{right}」。", "G4")
            if r["kind"] == "action" and r.get("inline") and "：" in t:
                inline_hits.append((no, n, t))
            if r["kind"] == "dialogue" and len(r["said"]) >= 10:
                dup_said.setdefault(_norm(r["said"]), []).append((no, n, r["role"]))
            halfwidth += len(re.findall(rf"[{CJK}][,;?!][{CJK}]", t))
        if halfwidth >= 3:
            bag.add("grammar", "info", no, 0, f"半角标点 {halfwidth} 处",
                    "中文句子中混入半角逗号/分号/问号，字幕排版会显得不齐。",
                    "抽样：首处出现即计", "统一改为全角标点。", "G5")
    for said, hits in dup_said.items():
        if len(said) >= 12 and len(hits) >= 3:
            eps_hit = sorted({h[0] for h in hits})
            if len(eps_hit) >= 2:
                bag.add("grammar", "warn", hits[1][0], hits[1][1], "台词重复",
                        "同一句台词在多集出现 3 次以上，观众会觉得水；除非是刻意回环。",
                        hits[1][2] + "：" + said[:40], "改写其中一两处，保留最有分量的一次。", "G7")
    if inline_hits:
        bag.add("grammar", "info", inline_hits[0][0], inline_hits[0][1],
                f"{len(inline_hits)} 条台词挂在动作描述后",
                "行首是角色名，但冒号前夹着一段动作（如「张桂兰听见…，嗤笑一声：」）；"
                "人读没问题，配音与口型无法自动对上说话人。",
                " | ".join(h[2][:24] for h in inline_hits[:3]),
                "改成「角色（动作）：台词」，动作另起一行。", "G6")

    # ---------- 时间线 ----------
    nos = [int(e["no"]) for e in paras]
    for i in range(1, len(nos)):
        if nos[i] != nos[i - 1] + 1:
            bag.add("timeline", "error", nos[i], 0, "集号不连续",
                    f"第 {nos[i - 1]} 集之后直接是第 {nos[i]} 集，导入或拆分时漏了集。",
                    f"{nos[i - 1]} → {nos[i]}", "补齐缺失集，或修正 episode.no。", "T1")
    for ep in paras:
        no, day, io = int(ep["no"]), ep["_day"], ep["_io"]
        if not day or not io:
            bag.add("timeline", "warn", no, 0, "集头缺日/夜或内/外",
                    "缺少时间或空间标注，分镜与出图无法判断光线和机位。",
                    ep.get("synopsis") or "", "集头补成「日｜内｜场景」。", "T2")
        target = float(ep.get("target_seconds") or 0)
        if target and not (110 <= target <= 130):
            bag.add("timeline", "warn", no, 0, "标称时长越界",
                    f"标称 {target:.0f}s，超出 110–130s 的投产区间，平台会截断或压缩。",
                    f"target_seconds={target}", "压台词或补动作，把时长拉回区间。", "T3")
        said_chars = sum(len(r["said"]) for r in ep["_rows"] if r["kind"] == "dialogue")
        est = said_chars / 4.2 + len(ep["_rows"]) * 1.1
        if target and est > target + 25:
            bag.add("timeline", "warn", no, 0, "台词量超出标称时长",
                    f"按 4.2 字/秒估算约 {est:.0f}s，标称 {target:.0f}s，出片会被迫赶词。",
                    f"台词 {said_chars} 字 / {len(ep['_rows'])} 行", "删冗余台词或放宽时长。", "T3")
    for i in range(1, len(paras)):
        a, b = paras[i - 1], paras[i]
        if a["_scene"] and a["_scene"] == b["_scene"] and a["_day"] != b["_day"]:
            head = " ".join(r["text"] for r in b["_rows"][:3])
            if not any(w in head for w in TRANSIT):
                bag.add("timeline", "info", int(b["no"]), b["_rows"][0]["n"] if b["_rows"] else 0,
                        "同场景昼夜跳变无过渡",
                        f"第 {a['no']} 集是{a['_day']}，第 {b['no']} 集切到{b['_day']}，开场没有交代时间过去多久。",
                        head[:60], "在首行补「次日」「三天后」等时间锚点。", "T4")
        head = " ".join(r["text"] for r in b["_rows"][:3])
        for w in TRANSIT:
            if w in head and b["_day"] == a["_day"] and b["_scene"] == a["_scene"]:
                bag.add("timeline", "info", int(b["no"]), b["_rows"][0]["n"] if b["_rows"] else 0,
                        f"正文出现「{w}」但集头未更新",
                        "时间已经推进，集头仍沿用上一集的时间标注，排期会乱。",
                        head[:60], "同步修改集头的日/夜或场景。", "T5")
                break

    # ---------- 伏笔 ----------
    motif_hits = {}
    for p in props:
        keys = MOTIF_KEYS.get(p.get("name") or "", [p.get("name") or ""])
        keys = [k for k in keys if k]
        occ, reveal = [], []
        for ep in paras:
            here = [r for r in ep["_rows"] if any(k in r["text"] for k in keys)]
            if not here:
                continue
            occ.extend((int(ep["no"]), r["n"], r["text"]) for r in here)
            # 回收允许跨行：这一集里有母题，也有打开/亮出类动作，就算完成回收
            act = next((r for r in ep["_rows"] if any(v in r["text"] for v in REVEAL)), None)
            if act:
                reveal.append((int(ep["no"]), act["n"], act["text"]))
        if not occ:
            bag.add("foreshadow", "info", 0, 0, f"道具「{p.get('name')}」未在剧本出现",
                    "素材库登记了这件道具，但正文没有用到；要么补戏，要么从库里下架。",
                    p.get("code") or "", "在剧本中安排出现，或标记为备用素材。", "F3")
            continue
        motif_hits[p.get("name")] = {"occ": occ, "reveal": reveal}
        if not reveal:
            bag.add("foreshadow", "warn", occ[0][0], occ[0][1],
                    f"「{p.get('name')}」埋了没收",
                    f"全剧出现 {len(occ)} 次，但没有一次被打开/亮出/证实；观众会记着这个悬念却没有回报。",
                    occ[0][2], "在后段安排一次明确的揭示动作。", "F1")
        elif reveal[0][0] == occ[0][0] and len({o[0] for o in occ}) == 1 and reveal[0][0] > 1:
            bag.add("foreshadow", "info", reveal[0][0], reveal[0][1],
                    f"「{p.get('name')}」首次出现即回收",
                    "埋设与揭示发生在同一集，缺少发酵期；除非前面用别的说法垫过。",
                    reveal[0][2], "提前一至两集给一个不起眼的特写。", "F2")

    # ---------- 爽点 ----------
    no_pay = []
    for ep in paras:
        no = int(ep["no"])
        text = "\n".join(r["text"] for r in ep["_rows"])
        tail = " ".join(r["text"] for r in ep["_rows"][-3:])
        if not any(h in tail for h in HOOK):
            bag.add("payoff", "warn", no, ep["_rows"][-1]["n"] if ep["_rows"] else 0,
                    "集尾没有钩子",
                    "最后三行没有钩子字幕/定格/悬念提问，完播率会掉在结尾。",
                    tail[:80], "补一句钩子字幕，或把最狠的信息留到最后一秒。", "P1")
        hits = [w for w in PAYOFF if w in text]
        if not hits:
            no_pay.append(no)
    if no_pay:
        bag.add("payoff", "info", no_pay[0], 0, f"{len(no_pay)} 集没命中爽点词",
                "自动判定只认「打脸/揭露/反转/跪/认罪」这类词，命不中不代表没有爽点；"
                "但这些集确实没有明显的冲突动词，建议人工过一眼。",
                "、".join(f"第{n}集" for n in no_pay[:12]),
                "至少安排一次小反转或口头反击。", "P2")
    streak = []
    for no in no_pay:
        if streak and no == streak[-1] + 1:
            streak.append(no)
        else:
            streak = [no]
        if len(streak) == 3:
            bag.add("payoff", "warn", no, 0, "连续三集没有爽点",
                    f"第 {streak[0]}–{no} 集都是铺垫，红果用户通常在第 3 集流失。",
                    "", "在中间插入一次小规模打脸。", "P3")
    big = [(int(e["no"]), r["n"]) for e in paras for r in e["_rows"]
           if any(w in r["text"] for w in ("军功章", "证明书", "真实身份", "英雄身份"))]
    if big and len(paras) >= 8:
        first = big[0][0]
        if first > len(paras) * 0.6:
            bag.add("payoff", "info", first, big[0][1], "大揭露来得偏晚",
                    f"身份级揭露在第 {first}/{len(paras)} 集，前 60% 只有家庭冲突，留存压力大。",
                    "", "把一次小证明（照片/钥匙）提前到前四分之一。", "P4")

    # ---------- 前文衔接 ----------
    for i in range(1, len(paras)):
        a, b = paras[i - 1], paras[i]
        prev_tail = " ".join(r["text"] for r in a["_rows"][-3:])
        next_head = " ".join(r["text"] for r in b["_rows"][:3])
        sim = _similar(prev_tail, next_head)
        if sim >= 0.55:
            bag.add("continuity", "warn", int(b["no"]), b["_rows"][0]["n"] if b["_rows"] else 0,
                    "相邻集内容重复",
                    f"第 {a['no']} 集结尾与第 {b['no']} 集开场高度相似（{sim:.0%}），像同一段被剪了两次。",
                    next_head[:70], "删掉重复的一段，让下集从新信息开始。", "C2")
        # 钩子回应：只认显式钩子行（钩子字幕/定格/黑场/预告），
        # 普通对白结尾的问号不算——否则「他妈又问了一句」也会被当成悬念。
        hook_rows = [r for r in a["_rows"][-3:] if any(h in r["text"] for h in HOOK_STRICT)]
        base = " ".join(r["text"] for r in (hook_rows or a["_rows"][-1:]))
        # 只比对「真正匹配到的那个词」，不做全名/前缀混用，
        # 否则「李家生意受挫」会被当成场景「李家客厅」的钩子。
        keys = set()
        for name in by_name:
            if name in base:
                keys.add(name)
            elif len(name) >= 3 and name[-2:] in base:
                keys.add(name[-2:])
        for m in motif_hits:
            if m in base:
                keys.add(m)
        for a_sc in scenes:
            raw = a_sc.get("name") or ""
            toks = [raw] + re.split(r"[·／/、]", raw)
            if len(raw) >= 3:
                toks.append(raw[:2])
            for tk in toks:
                if len(tk) >= 2 and tk in base:
                    keys.add(tk)
                    break
        # 集头写的是这一集发生在哪（村委办公室 / 李家客厅），必须一起比，
        # 否则「村委调解现场」这种预告字幕会因为正文用了「村干部」而误报。
        next_all = " ".join([b.get("synopsis") or "", b.get("title") or ""]
                            + [r["text"] for r in b["_rows"]])
        if keys and not any(k in next_all for k in keys):
            bag.add("continuity", "warn", int(b["no"]), 0, "上集钩子没有被接住",
                    f"第 {a['no']} 集钩子抛出「{'、'.join(sorted(keys))}」，第 {b['no']} 集整集没有回应。",
                    base[:90], "把回应提前到开场，或用一句台词先接住。", "C1")
    for a in chars:
        name = a.get("name") or ""
        appeared = [int(e["no"]) for e in paras if name in e["_text"]
                    or any(name[-2:] in r["text"] for r in e["_rows"])]
        if not appeared:
            if chars:
                bag.add("character", "info", 0, 0, f"角色「{name}」全剧未出场",
                        "人物表登记了，但正文没有这个名字；可能是别名，也可能是备用角色。",
                        a.get("code") or "", "补出场，或标记为备用。", "H2")
            continue
        if len(appeared) >= 8:
            gap, last = 1, appeared[0]
            for no in appeared[1:]:
                if no - last > gap:
                    gap, gap_from = no - last, last
                last = no
            if gap >= 6:
                bag.add("continuity", "info", gap_from + 1, 0, f"「{name}」连缺 {gap - 1} 集",
                        f"从第 {gap_from} 集到下一次出场隔了 {gap - 1} 集；次要角色属正常，主要角色会让观众忘了这条线。",
                        f"出场集：{appeared[:8]}…", "中间补一次露面或一句提及。", "C3")

    # ---------- 风格 ----------
    first_ep = paras[0] if paras else None
    if first_ep:
        head = first_ep["_rows"][0]["text"] if first_ep["_rows"] else ""
        if not re.search(r"9\s*[:：]\s*16|竖屏", " ".join(r["text"] for r in first_ep["_rows"][:3])):
            bag.add("style", "info", int(first_ep["no"]), 0, "全集未标竖屏画幅",
                    "只有项目级 style_prefix 兜底；分镜导出给外部生成时容易丢画幅。",
                    head[:50], "首行补「9:16 竖屏」。", "S1")
    no_size, few_lines, few_blocks = [], [], []
    for ep in paras:
        no = int(ep["no"])
        rows = ep["_rows"]
        heads = [r for r in rows if r["n"] <= 4]
        head_text = " ".join(r["text"] for r in heads)
        if not re.search(r"特写|近景|中景|全景|远景|黄金3秒|开场", head_text):
            no_size.append(no)
        nd = sum(1 for r in rows if r["kind"] == "dialogue")
        if nd < 4:
            few_lines.append(no)
        nb = sum(1 for r in rows if r["kind"] == "block")
        if nb < 3:
            few_blocks.append((no, nb))
        writ = [w for w in WRITTEN if w in ep["_text"]]
        if writ:
            words = sorted(set(writ))[:4]
            bag.add("style", "info", no, 0, "台词偏书面语",
                    f"出现 {'、'.join(words)}；短剧台词要更口语。",
                    "、".join(words), "改成日常说法或拆成两句。", "S5")
        for r in rows:
            if r["kind"] == "dialogue" and len(r["said"]) > 80:
                bag.add("style", "warn", no, r["n"], "单条台词过长",
                        f"{len(r['said'])} 字，一口气念完约 {len(r['said']) / 4.2:.0f}s，口型与呼吸都撑不住。",
                        r["said"][:60] + "…", "拆成两到三条，中间加反应镜头。", "S7")
        voice = sum(1 for r in rows if "画外音" in r["text"] or "旁白" in r["text"])
        if voice > 3:
            bag.add("style", "info", no, 0, "旁白偏多",
                    f"本集 {voice} 处画外音/旁白，超过 3 处会像有声书。",
                    "", "改为角色对话或画面动作。", "S8")
    if no_size:
        bag.add("style", "warn", no_size[0], 0, f"{len(no_size)} 集开场没有景别标注",
                "前四行读不到特写/近景/全景，出图只能按默认构图，开头容易平；给 AI 的分镜也缺机位依据。",
                "、".join(f"第{n}集" for n in no_size[:12]),
                "每集首行补一个景别词，不必重写正文。", "S2")
    if few_lines:
        bag.add("style", "info", few_lines[0], 0, f"{len(few_lines)} 集台词少于 4 条",
                "两分钟主要靠画面撑，数字人容易变成静态展示；除非是纯动作集。",
                "、".join(f"第{n}集" for n in few_lines[:12]),
                "补一到两条短对白，或把内心独白转成台词。", "S3")
    if few_blocks:
        bag.add("style", "warn", few_blocks[0][0], 0, f"{len(few_blocks)} 集画面/音效标注不足 3 处",
                "缺少【】镜头与音效指令，剪辑和生成只能靠猜；这是本剧最集中的风格缺口。",
                "最少的是第%d集（%d 处）" % min(few_blocks, key=lambda x: x[1]),
                "每集至少 4 处：开场、转折、情绪点、钩子。", "S4")

    # ---------- 人物设定 ----------
    unknown = {}
    for ep in paras:
        for r in ep["_rows"]:
            if r["kind"] != "dialogue":
                continue
            role = r["role"]
            if role in by_name or role in NOT_ROLE:
                continue
            if re.match(r"^第[一二三四五六七八九十百]", role):
                continue
            unknown.setdefault(role, []).append((int(ep["no"]), r["n"]))
    for role, hits in unknown.items():
        bag.add("character", "warn", hits[0][0], hits[0][1], f"台词角色「{role}」未建档",
                f"人物表里没有「{role}」，共 {len(hits)} 条台词；出图时没有定妆参考。",
                f"集：{sorted({h[0] for h in hits})[:6]}",
                "在素材库登记这个人物，或把台词改到已有角色名下。", "H1")
    for a in chars:
        name = a.get("name") or ""
        short = name[-2:]
        first = a.get("first_episode")
        if not first or len(name) < 2:
            continue
        by_short = len(name) >= 3 and short not in GENERIC_TAIL
        appeared = [int(e["no"]) for e in paras
                    if name in e["_text"] or (by_short and short in e["_text"])]
        if appeared and int(first) != min(appeared):
            bag.add("character", "warn", min(appeared), 0,
                    f"「{name}」首次出场记录不符",
                    f"素材库记第 {first} 集，正文最早出现在第 {min(appeared)} 集；树状资源与分集统计会对不上。",
                    f"first_episode={first}，实际 {min(appeared)}",
                    "改素材库的首次出场，或检查这一段是不是误提。", "H3")
    # 设定里出现、但人物表没建的姓名（多为已故关键人物）
    named = set()
    for text in [a.get("summary") or "" for a in assets] + [a.get("name") or "" for a in assets] + \
                [e["_text"] for e in paras]:
        for m in re.finditer(rf"([{CJK}]{{2,3}})同志", text):
            named.add(m.group(1))
    for n in sorted(named):
        if n not in by_name:
            bag.add("character", "info", 0, 0, f"设定人物「{n}」未建档",
                    "出现在设定/木牌/台词里的姓名，人物表没有对应条目；做资料卡与片尾字幕会缺一环。",
                    n, "在人物表补一条（可标记为已故/不出镜）。", "H4")
    for a in chars:
        ages = re.findall(r"(\d{2})\s*岁", a.get("summary") or "")
        if not ages:
            continue
        age = ages[0]
        for ep in paras:
            for m in re.finditer(rf"{re.escape(a.get('name') or '')}[^。；\n]{{0,8}}?(\d{{2}})\s*岁", ep["_text"]):
                if m.group(1) != age:
                    bag.add("character", "warn", int(ep["no"]), 0, f"{a['name']}年龄冲突",
                            f"人物表 {age} 岁，正文写 {m.group(1)} 岁。",
                            m.group(0), "统一年龄，或明确是回忆时间点。", "H5")

    # ---------- 环境设定 ----------
    used_scene = set()
    alias_pairs = {}
    for ep in paras:
        no, scene, io, day = int(ep["no"]), ep["_scene"], ep["_io"], ep["_day"]
        if not scene:
            continue
        hit, score = _match_scene(scene, scenes)
        if not hit:
            bag.add("scene", "warn", no, 0, f"场景「{scene}」不在环境库",
                    "集头场景找不到对应素材，出图没有场景锚，人物会漂在空背景里。",
                    f"相似度最高 {score:.0%}", "在素材库登记这个环境，或改成已有场景名。", "E1")
            continue
        used_scene.add(hit["id"])
        if _norm(scene) != _norm(hit.get("name") or ""):
            alias_pairs.setdefault(f"{scene} → {hit.get('name')}", []).append(no)
        desc = (hit.get("summary") or "") + (hit.get("name") or "")
        indoor = [w for w in INDOOR if w in desc]
        outdoor = [w for w in OUTDOOR if w in desc]
        out_hint = ("窗外", "门口", "门外", "村口", "大路", "麦垛", "槐树")
        if io == "内" and outdoor and not indoor and not any(w in scene for w in out_hint):
            bag.add("scene", "warn", no, 0, "内外景标注冲突",
                    f"「{hit.get('name')}」是室外空间，集头却标了「内」。",
                    f"{ep.get('synopsis')}", "改为「外」，或把戏挪到屋里。", "E3")
        if io == "外" and indoor and not outdoor and not any(w in scene for w in out_hint):
            bag.add("scene", "warn", no, 0, "内外景标注冲突",
                    f"「{hit.get('name')}」是室内空间，集头却标了「外」。",
                    ep.get("synopsis") or "", "改为「内」。", "E3")
        if day == "日" and any(w in desc for w in NIGHT) and not any(w in desc for w in DAY):
            bag.add("scene", "warn", no, 0, "日夜景标注冲突",
                    f"「{hit.get('name')}」设定为夜景，集头却标「日」。",
                    ep.get("synopsis") or "", "改为「夜」，或调整场景光线设定。", "E4")
        if day == "夜" and any(w in desc for w in DAY) and not any(w in desc for w in NIGHT):
            bag.add("scene", "info", no, 0, "日夜景可能冲突",
                    f"「{hit.get('name')}」描述是日景，集头标「夜」。",
                    ep.get("synopsis") or "", "确认是否要改成夜戏。", "E4")
    if alias_pairs:
        bag.add("scene", "info", 0, 0, f"剧本有 {len(alias_pairs)} 种场景写法与素材库不同名",
                "同一处地方在剧本里用自由写法、在素材库里用标准名；程序已按相似度归一，但人工核对时容易看漏。",
                "；".join(list(alias_pairs)[:5]),
                "剧本改用标准名，或在导入脚本的 SCENES 映射里补关键词。", "E2")
    for a in scenes:
        if a["id"] not in used_scene:
            bag.add("scene", "info", 0, 0, f"环境「{a.get('name')}」未被任何集使用",
                    "素材库有这个场景，剧本里没有对应集头；可能是备用景。",
                    a.get("code") or "", "补戏，或标记为备用。", "E6")
    # 镜头表与集头场景不一致
    ep_by_no = {int(e["no"]): e for e in paras}
    for s in shots:
        no = int(s.get("episode_no") or 0)
        ep = ep_by_no.get(no)
        if not ep:
            continue
        want = ep.get("synopsis") or ""
        got = s.get("scene") or ""
        if got and want and _norm(got) != _norm(want):
            bag.add("scene", "warn", no, 0, "镜头表场景与集头不一致",
                    f"{s.get('code')} 写的是「{got}」，集头是「{want}」。",
                    s.get("code") or "", "以集头为准，批量修正镜头表 scene。", "E5")
            break

    # ---------- 汇总 ----------
    issues = bag.items
    if episode_no:
        try:
            only = int(episode_no)
            issues = [i for i in issues if i["ep"] in (0, only)]
        except (TypeError, ValueError):
            pass
    issues.sort(key=lambda i: ({"error": 0, "warn": 1, "info": 2}[i["sev"]], i["ep"], i["line"]))

    cat_stat = []
    for key, name, auto, manual in CATS:
        mine = [i for i in issues if i["cat"] == key]
        err = sum(1 for i in mine if i["sev"] == "error")
        wrn = sum(1 for i in mine if i["sev"] == "warn")
        inf = sum(1 for i in mine if i["sev"] == "info")
        score = max(0, 100 - err * SEV_WEIGHT["error"] - wrn * SEV_WEIGHT["warn"]
                    - inf * SEV_WEIGHT["info"])
        status = "fail" if err else ("warn" if wrn else ("pass" if not inf else "pass"))
        cat_stat.append({
            "key": key, "name": name, "auto": auto, "manual": manual,
            "error": err, "warn": wrn, "info": inf, "total": len(mine),
            "status": status, "score": score,
            "rules": sum(1 for r, (c, _l) in RULES.items() if c == key),
        })

    err = sum(1 for i in issues if i["sev"] == "error")
    wrn = sum(1 for i in issues if i["sev"] == "warn")
    inf = sum(1 for i in issues if i["sev"] == "info")
    per_ep = []
    for ep in paras:
        no = int(ep["no"])
        mine = [i for i in issues if i["ep"] == no]
        per_ep.append({
            "no": no, "title": ep.get("title") or "", "scene": ep["_scene"],
            "day": ep["_day"], "io": ep["_io"], "seconds": ep.get("target_seconds"),
            "chars": len(ep["_text"]), "lines": len(ep["_rows"]),
            "error": sum(1 for i in mine if i["sev"] == "error"),
            "warn": sum(1 for i in mine if i["sev"] == "warn"),
            "info": sum(1 for i in mine if i["sev"] == "info"),
        })
    total_score = max(0, 100 - err * 6 - wrn * 2 - inf * 0.4)
    return {
        "project": {"id": ctx["project"]["id"], "name": ctx["project"]["name"]},
        "generated_at": _now(),
        "scope": int(episode_no) if episode_no else 0,
        "summary": {
            "status": "fail" if err else ("warn" if wrn else "pass"),
            "error": err, "warn": wrn, "info": inf, "total": len(issues),
            "score": int(round(total_score)),
            "episodes": len(paras), "chars": sum(len(e["_text"]) for e in paras),
            "lines": sum(len(e["_rows"]) for e in paras),
            "dialogues": sum(1 for e in paras for r in e["_rows"] if r["kind"] == "dialogue"),
            "clean_episodes": sum(1 for e in per_ep if not e["error"] and not e["warn"]),
            "rules": len(RULES),
        },
        "cats": cat_stat,
        "issues": issues,
        "episodes": per_ep,
        "source": {
            "file": (_doc_file(ctx["project"]) or "").replace("\\", "/"),
            "chars_in_db": sum(len(e.get("script_text") or "") for e in eps),
        },
    }


def summarize(project_id):
    """给 overview / 向导用的轻量结论：只留计数，不返回问题明细。"""
    rep = run(project_id)
    if not rep:
        return None
    s = rep["summary"]
    return {
        "status": s["status"], "error": s["error"], "warn": s["warn"], "info": s["info"],
        "total": s["total"], "score": s["score"], "episodes": s["episodes"],
        "chars": s["chars"], "clean_episodes": s["clean_episodes"],
        "by_cat": {c["key"]: c["total"] for c in rep["cats"]},
        "generated_at": rep["generated_at"],
    }
