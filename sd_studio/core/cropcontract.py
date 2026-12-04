"""裁切契约：解决「近景出全身证件照」（移植豆包 apply_crop_contract.py 规则）.

豆包实测（E07_S05 四变体 + S02/S10/S06）：
  - 只写「中景/近景」→ 出全身证件照（定妆图是全身，模型照抄）；
  - 加「画框切在腰带」→ 变近景，但「切」是概念，靠运气；
  - 加「前景一道木栏横在画面下缘」→ 最稳，还自带景深；
  - 双人档无论怎么裁都出全身：竖幅装两人 → 只能改「前后错开、一实一虚」。

本模块只提炼**规则与映射**（纯函数，不写盘、不改数据、不排队）：
  - contract(shot)      → 该镜建议追加的一句裁切契约；不需要时返回 ""
  - anchors(shot)       → 按句拆出的构图锚点（给后续提示词/审片用）
  - audit(project_id)   → 只读清单：哪些镜缺契约、建议句是什么
  - lint_lines(shot)    → 给 promptlint 用的检查项（只读告警）

刻意不搬豆包的一次性脚本（--go 会直接改首帧表并重出图）——本系统的
「只读告警、不拦截」口径下，契约只作为建议展示，是否采用由人决定。
"""
from __future__ import annotations

import re

from . import db

# 场景 → 前景遮挡物：用「实物」而不是「切」这个概念，模型才稳定
BAR = [
    ("县衙大牢", "牢门木栅"), ("证物房", "堆叠的木箱边沿"),
    ("县衙门口", "石阶前的石栏"), ("客栈", "方桌的桌沿"),
    ("客房", "门框"), ("二堂", "案沿"),
    ("老宅", "廊柱与栏杆"), ("街", "路边的石墩"), ("院", "院墙的砖沿"),
    ("厅", "案几边沿"), ("房", "门框"), ("门", "门框"),
]
# 跪/伏/趴类动作不要腰部遮挡：遮挡物会挡住头或压在空处
NO_BAR = re.compile(r"跪|伏|趴|贴地|膝行|磕头|叩首|蹲")
# 双人档（豆包 plan 里的 P02/F02/P03/F03）；本系统用人数或 ref_a+ref_b 判
TWO = re.compile(r"(两人|二人|双人|前后|并肩|对峙|同框)")


def bar_of(loc):
    for k, v in BAR:
        if k in (loc or ""):
            return v
    return "门框"


def _size_head(shot):
    """返回归一景别：wide / mid / close / ''。兼容中文与 ECU/MCU/MS 缩写。"""
    s = str(shot.get("shot_size") or "").strip()
    u = s.upper()
    code = {"ECU": "close", "CU": "close", "BCU": "close", "MCU": "mid",
            "MS": "mid", "FS": "wide", "WS": "wide", "LS": "wide"}
    if u in code:
        return code[u]
    if s.startswith(("大全景", "全景", "远景")) or "wide" in s.lower():
        return "wide"
    if s.startswith(("中近景", "中景")) or "medium" in s.lower():
        return "mid"
    if s.startswith(("大特写", "特写", "近景")) or "close" in s.lower():
        return "close"
    return ""


def _two_people(shot):
    if TWO.search((shot.get("body") or "") + " " + (shot.get("dialogue") or "")):
        return True
    return bool((shot.get("ref_a") or "").strip() and (shot.get("ref_b") or "").strip())


def contract(shot):
    """返回要追加的一句；不需要时返回空串。绝不写盘。"""
    body = (shot.get("body") or "").strip()
    if "画框" in body or "前景有一道" in body:      # 已经有契约了
        return ""
    if NO_BAR.search(body):
        return ""
    head = _size_head(shot)
    if head == "wide" or not head:
        return ""
    two = _two_people(shot)
    bar = bar_of(shot.get("scene"))
    if head == "mid":
        if two:
            return ("两人前后错开半个身位：前方人物实焦占画面主体，后方人物退到焦外"
                    "只剩轮廓和色块；画面前景有一道虚化的%s横过下缘，挡住两人腰以下。" % bar)
        return "画面前景有一道虚化的%s横过画面下缘，挡住他腰以下。" % bar
    if two:
        return "两人前后错开，前方人物实焦，后方只留轮廓和色块；画框下缘切在前方人物的腰带处。"
    return "画框下缘切在他的腰带处，腰以下全部在画外，画面里只有胸口到头顶。"


def anchors(shot):
    """按句拆构图锚点（去掉风格套话后取前 3 条），只读。"""
    body = (shot.get("body") or "")
    extra = contract(shot)
    parts = [x.strip(" 。，；") for x in re.split(r"[，；。]", body + ("。" + extra if extra else ""))
             if x.strip(" 。，；")]
    return parts[1:4]


def lint_lines(shot):
    """给 promptlint 的只读检查项：近/中景人物镜缺裁切契约 → warn。"""
    if not contract(shot):
        return []
    return [{"level": "warn", "code": "crop_contract",
             "text": "景别「%s」的人物镜建议补裁切契约，否则定妆图是全身、模型会照抄出全身证件照：%s"
                     % (shot.get("shot_size") or "近/中景", contract(shot)[:56])}]


def audit(project_id):
    """项目级只读清单。"""
    p = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
    if not p:
        raise ValueError("项目不存在")
    shots = db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (project_id,))
    rows, need = [], 0
    for s in shots:
        c = contract(s)
        if c:
            need += 1
        rows.append({"code": s["code"], "episode_no": s.get("episode_no"),
                     "shot_size": s.get("shot_size"), "scene": s.get("scene"),
                     "has_contract": not c, "contract": c,
                     "anchors": anchors(s)})
    return {"ok": True, "project_id": project_id, "shots": len(shots),
            "need_contract": need, "rows": rows,
            "note": "只读建议：契约不自动写入提示词，是否采用由人决定"}
