"""角色音色库：一人一条参考音 + 一组固定合成参数。

为什么要有这一层：

Breeze-TTS-2 是**零样本音色克隆**——音色由参考音频决定，模型本身不记人。
同一句台词，换一条参考音就是另一把嗓子；同一条参考音，换一个 seed 也会飘。
所以"跨镜同一把嗓子"这件事，工程上等价于：

    同一角色 → 永远同一条参考音 → 永远同一组温度/seed → 同一句台词

本模块把这四件事固化下来：参考音落盘（wav）、参考文本入库（克隆要用）、
合成参数入库、角色名与素材表对齐。下游 `dub` 只按角色名取配置，
不再各写各的参数。

参考音从哪来：
- `design`：用 BreezeTTS2VoiceDesign 按"年龄+性别+音色描述"现造一条，
  这是最快的冷启动方式（不需要演员录音）；
- `upload`：人工上传一条 10–30 秒干净人声（最稳，推荐正式项目用）；
- 两者都走 `set_ref()`，落盘即成为该角色的母版。
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess

from . import atomicio, config, db

# 没有角色前缀的台词（旁白、画外音）落到这一条上
DEFAULT_NAME = "旁白"
DEFAULT_INSTRUCTION = "客观旁白，中年男声，音色沉稳中性，语速中等，吐字清晰"

# 克隆参数的默认值。temperature 偏高会"演"得更活但更容易飘，
# 短剧对白优先稳定，所以取 0.9；seed 固定 = -1 表示按角色名派生（见 seed_for）。
DEFAULT_PARAMS = {
    "cfg": 2.0,
    "temperature": 0.9,
    "top_k": 50,
    "top_p": 1.0,
    "repetition_penalty": 1.1,
    "speed": 1.0,
}

_BAD = re.compile(r"[\\/:*?\"<>|\s]+")
_AGE = re.compile(r"(\d{1,2})\s*岁")
_FEMALE = ("女", "女性", "姑娘", "婆婆", "母亲", "妈", "嫂", "姐", "妹", "姨", "奶奶")


def safe_name(name):
    """角色名 → 文件名安全串（中文保留，只清掉路径符号与空白）。"""
    s = _BAD.sub("_", str(name or "").strip())
    return s[:40] or "voice"


def folder(project_id):
    d = os.path.join(config.DATA, "voices", str(project_id))
    os.makedirs(d, exist_ok=True)
    return d


def ref_rel(project_id, name):
    """参考音在 DATA 下的相对路径（界面走 /api/file?p=… 直接播）。"""
    return "voices/%s/%s.wav" % (project_id, safe_name(name))


def ref_abs(project_id, name):
    return os.path.join(folder(project_id), safe_name(name) + ".wav")


def preview_rel(project_id, name):
    return "voice_preview/%s/%s.wav" % (project_id, safe_name(name))


def preview_abs(project_id, name):
    d = os.path.join(config.DATA, "voice_preview", str(project_id))
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, safe_name(name) + ".wav")


def duration_of(path):
    ff = shutil.which("ffprobe")
    if not ff or not path or not os.path.isfile(path):
        return 0.0
    try:
        p = subprocess.run(
            [ff, "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", path],
            capture_output=True, text=True, timeout=20,
        )
        return round(float((p.stdout or "0").strip() or 0), 2)
    except Exception:
        return 0.0


def suggest_instruction(name, summary=""):
    """按素材摘要拼一条声音设计指令（年龄 + 性别 + 音色 + 语速）。

    Breeze 的声音设计节点吃的是"人话描述"，摘要里本来就有"52岁女性，势利刻薄"，
    直接改写成音色语言比让用户从零写快得多；用户仍可在界面里改。
    """
    text = str(summary or "")
    m = _AGE.search(text)
    age = int(m.group(1)) if m else 0
    female = any(k in text for k in _FEMALE) and "男" not in text[:6]
    if age:
        band = ("少年" if age < 18 else "青年" if age < 30 else "中青年" if age < 45
                else "中年" if age < 58 else "老年")
    else:
        band = "中年"
    gender = "女" if female else "男"
    timbre = {
        "少年": "音色清亮偏薄",
        "青年": "音色干净有弹性" if female else "音色结实偏亮",
        "中青年": "音色饱满" if female else "音色低沉有力",
        "中年": "音色温厚略带沙哑",
        "老年": "音色干涩偏沙，气息略弱",
    }[band]
    pace = "语速偏慢" if age >= 58 else ("语速偏快" if age and age < 30 else "语速中等")
    mood = "情绪克制，不做夸张演绎"
    return "%d岁%s性，%s，%s，%s，普通话标准%s" % (
        age or 40, gender, timbre, pace, mood,
        ("，%s" % name) if name and name != DEFAULT_NAME else "",
    )


def _row_out(r):
    d = dict(r)
    path = ref_abs(d["project_id"], d["name"])
    d["url"] = "/api/file?p=" + ref_rel(d["project_id"], d["name"]).replace("\\", "/") \
        if os.path.isfile(path) else None
    d["ready"] = bool(os.path.isfile(path)) and bool((d.get("ref_text") or "").strip())
    d["duration"] = duration_of(path) if os.path.isfile(path) else 0.0
    d["params"] = params_of(d)
    return d


def list_of(project_id):
    rows = db.rows("SELECT * FROM voices WHERE project_id=? ORDER BY name", (project_id,))
    return [_row_out(r) for r in rows]


def get(project_id, name):
    r = db.one("SELECT * FROM voices WHERE project_id=? AND name=?", (project_id, name))
    return _row_out(r) if r else None


def resolve(project_id, who):
    """说话人 → 音色行。先精确匹配角色名，再按素材 alias 兜底，最后用旁白。"""
    who = (who or "").strip()
    if who:
        hit = get(project_id, who)
        if hit and hit["ready"]:
            return hit
        # alias："魏清禾|清禾" —— 剧本里常写简称
        for a in db.rows("SELECT name,alias FROM assets WHERE project_id=? AND kind='character'",
                         (project_id,)):
            names = [x.strip() for x in str(a.get("alias") or "").split("|") if x.strip()]
            if who in names or who == a["name"]:
                hit = get(project_id, a["name"])
                if hit and hit["ready"]:
                    return hit
    fallback = get(project_id, DEFAULT_NAME)
    return fallback if fallback and fallback["ready"] else None


def upsert(project_id, name, **fields):
    name = str(name or "").strip()
    if not name:
        raise ValueError("角色名不能为空")
    cur = db.one("SELECT * FROM voices WHERE project_id=? AND name=?", (project_id, name))
    ts = db.now()
    allow = ("ref_path", "ref_text", "design", "instruction", "cfg", "temperature",
             "top_k", "top_p", "repetition_penalty", "seed", "speed", "source",
             "status", "note")
    vals = {k: v for k, v in fields.items() if k in allow}
    if cur:
        if vals:
            sets = ", ".join("%s=?" % k for k in vals)
            db.execute("UPDATE voices SET %s, updated_at=? WHERE id=?" % sets,
                       tuple(vals.values()) + (ts, cur["id"]))
        return get(project_id, name)
    row = {
        "id": db.new_id("vc"), "project_id": project_id, "name": name,
        "ref_path": ref_rel(project_id, name), "ref_text": "", "design": "",
        "instruction": "", "cfg": DEFAULT_PARAMS["cfg"],
        "temperature": DEFAULT_PARAMS["temperature"], "top_k": DEFAULT_PARAMS["top_k"],
        "top_p": DEFAULT_PARAMS["top_p"],
        "repetition_penalty": DEFAULT_PARAMS["repetition_penalty"],
        "seed": -1, "speed": DEFAULT_PARAMS["speed"], "source": "design",
        "status": "empty", "note": "", "created_at": ts, "updated_at": ts,
    }
    row.update(vals)
    cols = ", ".join(row.keys())
    qs = ", ".join("?" * len(row))
    db.execute("INSERT INTO voices(%s) VALUES(%s)" % (cols, qs), tuple(row.values()))
    return get(project_id, name)


def set_ref(project_id, name, src, ref_text="", **meta):
    """把一条音频设为该角色的参考音（母版）。

    统一转成 48k 单声道 wav：Breeze 内部按 48k 单声道处理，先转好可以省掉
    每次合成前的重采样，也让"参考音换了没有"可以用文件哈希直接判断。
    """
    if not src or not os.path.isfile(src):
        raise ValueError("参考音文件不存在")
    os.makedirs(folder(project_id), exist_ok=True)
    dst = ref_abs(project_id, name)
    tmp = dst + ".tmp.wav"
    ff = shutil.which("ffmpeg")
    if ff:
        p = subprocess.run(
            [ff, "-y", "-loglevel", "error", "-i", src, "-ac", "1", "-ar", "48000",
             "-c:a", "pcm_s16le", tmp],
            capture_output=True, text=True, timeout=120,
        )
        if p.returncode != 0 or not os.path.isfile(tmp):
            raise ValueError("参考音转码失败: " + (p.stderr or "")[-200:])
    else:
        shutil.copy2(src, tmp)
    os.replace(tmp, dst)
    fields = dict(meta)
    fields.update({"ref_path": ref_rel(project_id, name),
                   "ref_text": (ref_text or "").strip(),
                   "status": "ready"})
    return upsert(project_id, name, **fields)


def remove(project_id, name):
    p = ref_abs(project_id, name)
    if os.path.isfile(p):
        os.remove(p)
    db.execute("DELETE FROM voices WHERE project_id=? AND name=?", (project_id, name))


def params_of(row):
    out = dict(DEFAULT_PARAMS)
    for k in out:
        v = (row or {}).get(k)
        if v is not None:
            out[k] = v
    return out


def seed_for(row):
    """固定 seed：显式配了就用，否则按角色名派生（同名永远同一串，换机也一样）。"""
    seed = (row or {}).get("seed")
    try:
        seed = int(seed)
    except (TypeError, ValueError):
        seed = -1
    if seed >= 0:
        return seed
    h = 0
    for ch in str((row or {}).get("name") or ""):
        h = (h * 131 + ord(ch)) & 0x7FFFFFFF
    return h % 1000000


def sync_characters(project_id):
    """按素材表补建音色行：角色有了，声音位先占着（状态 empty）。"""
    made = []
    for a in db.rows(
        "SELECT name,summary,kind FROM assets WHERE project_id=? AND kind='character' "
        "ORDER BY sort, name", (project_id,)
    ):
        name = (a.get("name") or "").strip()
        if not name:
            continue
        if db.one("SELECT id FROM voices WHERE project_id=? AND name=?", (project_id, name)):
            continue
        upsert(project_id, name,
               instruction=suggest_instruction(name, a.get("summary") or ""),
               design=a.get("summary") or "", source="asset", status="empty")
        made.append(name)
    if not db.one("SELECT id FROM voices WHERE project_id=? AND name=?",
                  (project_id, DEFAULT_NAME)):
        upsert(project_id, DEFAULT_NAME, instruction=DEFAULT_INSTRUCTION,
               design="", source="default", status="empty")
        made.append(DEFAULT_NAME)
    return made


def sample_line(project_id, name, limit=30):
    """从剧本里挑一句这个角色的台词做试听/设计样本。

    用真实台词比用"你好，这是测试"更能听出音色合不合适——
    短剧的台词本来就带情绪，试听时直接就能判断"像不像这个人"。
    """
    best = ""
    for r in db.rows("SELECT dialogue FROM shots WHERE project_id=? AND dialogue LIKE ? "
                     "ORDER BY code LIMIT 30", (project_id, "%" + name + "%")):
        for ln in str(r.get("dialogue") or "").splitlines():
            m = re.match(r"^\s*([^：:]{1,12})[：:]\s*(.+)$", ln.strip())
            if not m or m.group(1).strip() != name:
                continue
            text = m.group(2).strip()
            n = len(text)
            if n and (not best or abs(n - 18) < abs(len(best) - 18)) and n <= limit:
                best = text
    return best or "这些年，我一直想讨一个说法。"


def summary(project_id):
    rows = list_of(project_id)
    return {
        "total": len(rows),
        "ready": sum(1 for r in rows if r["ready"]),
        "missing": [r["name"] for r in rows if not r["ready"]],
        "default_ready": bool((get(project_id, DEFAULT_NAME) or {}).get("ready")),
    }
