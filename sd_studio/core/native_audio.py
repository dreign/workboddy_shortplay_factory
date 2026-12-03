"""H3 原生音轨提示词（干净模式）。

早期版本把说话人、时间窗、收尾说明等中文元指令塞进 prompt。H3 把整段
prompt 一起编码：<d> 外的非画面描述会被画到画面（乱码字幕），<d> 内的
非台词文字会被念出来（台词念错），还让音色与语速发飘。

现在只做一件事——把台词拆成干净的 `台词：<d>纯台词</d>` 行。
配置层（speakers / pace）保留：数据不动、界面照常可配，将来接 TTS
替换音轨（豆包方案）时直接复用；但不再注入 H3 prompt。
语速靠 dialogue_cues 的短句分段 + duration 控制，音色用 H3 原生。
"""
from __future__ import annotations

import json
import re

from . import db

KEY = "native_audio:%s"

# 语速档位：整镜估时、台词拆句、口播配置共用同一个 cps。
# 短剧对白偏快，默认「日常偏快」5 字/秒——一句话 20 字 ≈ 4s，正好落在 5–10s 镜里。
PACE_PRESETS = [
    {"id": "slow", "label": "慢", "cps": 3.8, "desc": "情绪戏、老人、临终交代"},
    {"id": "daily", "label": "日常偏快", "cps": 5.0, "desc": "默认档：短剧对白的常规语速"},
    {"id": "fast", "label": "快", "cps": 6.0, "desc": "争吵、逼问、连珠炮"},
    {"id": "rapid", "label": "极快", "cps": 7.0, "desc": "信息密度极高，慎用"},
]
PACE_MIN = 3.0
PACE_MAX = 8.0

DEFAULT_PACE = {
    "cps": 5.0,           # 整镜估时用：镜头装不装得下台词就按它算
    "line_cps": 6.0,      # 单句口播节拍（TTS 预留）
    "max_line_sec": 5.0,  # 单句上限
    "gap_sec": 0.18,      # 句间留白
    "locked": True,       # 选定后锁定：改 cps 必须先解锁，避免同项目两种口径
}
DEFAULT_SPEAKERS = {
    "_default": {"id": "S0", "desc": "一名中文说话人", "delivery": "自然日常语速，干脆利落"},
}

# 说话人前缀识别（与 compiler._SPEAKER 同口径：行首/句末标点后的「名字：」）
_SPEAKER = re.compile(r"^\s*([^。！？…；\n：:]{1,10})[：:]\s*(.*)$", re.S)


def load(project_id):
    """读项目口播配置；未配过返回 None。"""
    row = db.one("SELECT value FROM settings WHERE key=?", (KEY % project_id,))
    if not row:
        return None
    try:
        d = json.loads(row["value"])
        return d if isinstance(d, dict) else None
    except Exception:
        return None


def save(project_id, data, unlock=False):
    if not isinstance(data, dict):
        raise ValueError("配置必须是 JSON 对象")
    pace = data.get("pace") or {}
    speakers = data.get("speakers") or {}
    if not isinstance(pace, dict) or not isinstance(speakers, dict):
        raise ValueError("pace / speakers 必须是对象")
    if "cps" in pace:
        try:
            cps = float(pace["cps"])
        except (TypeError, ValueError):
            raise ValueError("cps 必须是数字")
        if not (PACE_MIN <= cps <= PACE_MAX):
            raise ValueError("cps 需在 %.1f–%.1f 之间（%.1f 字/秒 ≈ 一句 20 字 4 秒）"
                             % (PACE_MIN, PACE_MAX, 5.0))
        # 已锁定：改语速必须显式解锁，否则同项目的估时/拆句会各用一套口径
        old = load(project_id) or {}
        old_pace = old.get("pace") or {}
        # 只有「明确选过 cps」才算锁定；只配了 line_cps 的旧配置不拦
        if ("cps" in old_pace and old_pace.get("locked", True) and not unlock
                and abs(float(old_pace.get("cps") or DEFAULT_PACE["cps"]) - cps) > 1e-6):
            raise ValueError("语速已锁定为 %.1f 字/秒，改档位请先解锁"
                             % float(old_pace.get("cps") or DEFAULT_PACE["cps"]))
        pace = dict(pace, cps=cps)
        pace.setdefault("locked", True)
    db.execute("INSERT INTO settings(key,value) VALUES(?,?) "
               "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
               (KEY % project_id, json.dumps(data, ensure_ascii=False)))
    return data


def clear(project_id):
    db.execute("DELETE FROM settings WHERE key=?", (KEY % project_id,))


def pace_of(project_id):
    d = load(project_id)
    pace = dict(DEFAULT_PACE, **((d or {}).get("pace") or {}))
    pace["locked"] = bool(pace.get("locked", True))
    return pace


def set_cps(project_id, cps, locked=True, unlock=False):
    """切语速档位；已锁定时需要 unlock=True（界面会先确认再解锁）。"""
    d = load(project_id) or {}
    pace = dict(DEFAULT_PACE, **(d.get("pace") or {}))
    pace["cps"] = cps
    pace["locked"] = bool(locked)
    d["pace"] = pace
    d.setdefault("speakers", {})
    return save(project_id, d, unlock=unlock)


def speakers_of(project_id):
    d = load(project_id)
    return dict(DEFAULT_SPEAKERS, **((d or {}).get("speakers") or {}))


def speech_lines(project_id, dialogue, seconds=5.0, cues=None):
    """产出干净的 H3 原生音轨台词行。

    H3 把整段 prompt 一起编码：<d> 外的非画面描述（时间窗数字、说话人括注、
    元指令长句）会被画到画面变成乱码字幕；<d> 内的非台词文字会被念出来。
    所以这里只输出纯台词，角色名/时间窗/收尾说明一律不进 prompt。

    语速：靠上游 dialogue_cues 的短句分段 + duration 控制（物理提速）。
    音色：用 H3 原生，不再用中文描述去"指挥"音色。
    配置层（speakers/pace）保留给未来的 TTS 替换音轨方案。
    """
    if not (dialogue or "").strip():
        return []
    out = []
    for cue in (cues or [dialogue]):
        m = _SPEAKER.match(cue.strip())
        body = (m.group(2) if m else cue.strip()).strip()
        if body:
            out.append("台词：<d>%s</d>" % body)
    return out
