"""审片闭环：待审 → 通过 / 退回（带理由），以及整集正式档的准入。

状态复用 `shots.preview_status`，不另立一套，免得两个字段打架：

    draft      还没出过预览
    previewed  出过预览，等着人看（= 待审）
    approved   已通过
    rejected   已退回（理由写在 review_note）

准入规则（短剧的实际做法）：**批准率 ≥ 80% 且没有未处理的退回**。
- 全都没审过（approved+rejected = 0）时不算启用审片，不拦——否则老项目第一次
  点一键正式会被自己的闸门挡住；
- 审过一部分就开始生效，没达标的先审片，或者显式 force。
"""
from __future__ import annotations

import math

from . import db

RATIO = 0.8
STATES = {"pending": "待审", "approved": "已通过", "rejected": "已退回"}


class ReviewError(Exception):
    pass


def state_of(shot):
    """把 preview_status 归一成三态：pending / approved / rejected。"""
    st = (shot or {}).get("preview_status") or "draft"
    if st in ("approved", "rejected"):
        return st
    return "pending"


def _has_preview(project_id, code):
    row = db.one(
        "SELECT 1 AS ok FROM tasks WHERE project_id=? AND shot_code=? AND kind='preview'"
        " AND status='success' LIMIT 1", (project_id, code))
    return bool(row)


def _get(project_id, key):
    return db.one(
        "SELECT * FROM shots WHERE project_id=? AND (id=? OR code=?)", (project_id, key, key))


def set_state(project_id, key, state, note=""):
    """改一镜的审片状态。state 取 approved / rejected / pending。"""
    if state not in STATES:
        raise ReviewError("未知审片状态：" + str(state))
    shot = _get(project_id, key)
    if not shot:
        raise ReviewError("镜头不存在：" + str(key))
    if state == "approved":
        value = "approved"
    elif state == "rejected":
        value = "rejected"
    else:
        # 退回后想撤回：出过预览的回到"待审"，没出过的回到"未出片"
        value = "previewed" if _has_preview(project_id, shot["code"]) else "draft"
    ts = db.now()
    db.execute(
        "UPDATE shots SET preview_status=?, review_note=?, reviewed_at=?, updated_at=?"
        " WHERE id=?",
        (value, (note or "").strip() or None, ts if state != "pending" else None, ts,
         shot["id"]),
    )
    db.audit("review_" + state, project_id, detail={
        "shot": shot["code"], "note": (note or "")[:200]})
    return {"shot": shot["code"], "state": state, "note": (note or "").strip(),
            "preview_status": value}


def bulk(project_id, state, codes=None, episode_no=None, note=""):
    """批量：给整集 / 指定若干镜打同一个状态。"""
    sql = "SELECT * FROM shots WHERE project_id=?"
    args = [project_id]
    if episode_no:
        sql += " AND COALESCE(episode_no,0)=?"
        args.append(int(episode_no))
    shots = db.rows(sql + " ORDER BY code", tuple(args))
    if codes:
        want = set(codes)
        shots = [s for s in shots if s["code"] in want]
    if not shots:
        raise ReviewError("这个范围里没有镜头")
    done = []
    for s in shots:
        set_state(project_id, s["id"], state, note)
        done.append(s["code"])
    db.audit("review_bulk", project_id, detail={
        "state": state, "count": len(done), "episode_no": episode_no})
    return {"ok": True, "state": state, "count": len(done), "codes": done}


def summary(project_id, episode_no=None):
    """整集（或整项目）的审片统计与准入结论。"""
    sql = "SELECT * FROM shots WHERE project_id=?"
    args = [project_id]
    if episode_no:
        sql += " AND COALESCE(episode_no,0)=?"
        args.append(int(episode_no))
    shots = db.rows(sql + " ORDER BY code", tuple(args))
    counts = {"pending": 0, "approved": 0, "rejected": 0}
    rejected, pending = [], []
    for s in shots:
        st = state_of(s)
        counts[st] += 1
        if st == "rejected":
            rejected.append({"code": s["code"], "note": s.get("review_note") or ""})
        elif st == "pending":
            pending.append(s["code"])
    total = len(shots)
    need = int(math.ceil(total * RATIO)) if total else 0
    reviewed = counts["approved"] + counts["rejected"]
    enabled = reviewed > 0
    ok = bool(total) and counts["approved"] >= need and not rejected
    if not total:
        reason = "没有镜头"
    elif not enabled:
        reason = "还没开始审片（不拦）"
    elif rejected:
        reason = "%d 镜已退回未处理" % len(rejected)
    elif counts["approved"] < need:
        reason = "已通过 %d/%d（需 %d 镜，%.0f%%）" % (
            counts["approved"], total, need, RATIO * 100)
    else:
        reason = "通过 %d/%d，无退回" % (counts["approved"], total)
    return {
        "total": total, "approved": counts["approved"], "rejected": counts["rejected"],
        "pending": counts["pending"], "reviewed": reviewed,
        "need": need, "ratio": RATIO, "enabled": enabled, "ok": ok,
        "rejected_items": rejected[:20], "pending_items": pending[:50],
        "reason": reason,
        "progress": round(counts["approved"] / total, 3) if total else 0,
    }


def ensure_final(project_id, episode_no=None, force=False):
    """正式档开跑前调用；不达标抛 ReviewError（force 可越过）。返回 summary。"""
    s = summary(project_id, episode_no)
    if force or not s["enabled"] or s["ok"]:
        return s
    raise ReviewError(
        "审片未通过：%s。先把待审的镜过一遍（通过 / 退回），或加 options.force 强制开跑。"
        % s["reason"])
