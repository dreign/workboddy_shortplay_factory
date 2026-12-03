"""左下角队列面板的数据源：所有提交给本机 ComfyUI 的任务。

和 `supervisor.detail()['queue']` 的区别：那里只服务一条流水线，且只显示"本流水线多少"；
这里覆盖**全项目所有来源**——手动单镜预览/生产、首帧、资产图、预编码、批量，
以及一键直出的任务，只要进了 tasks 表（也就是真的提交给了 ComfyUI）都能看到。
ComfyUI 侧 `/queue` 的全局计数另放一项，方便分辨"在 GPU 上跑"还是"在排队"。
"""
from __future__ import annotations

from datetime import datetime

from . import comfy, db

KIND_NAME = {
    "preview": "预览", "render": "正式", "firstframe": "首帧", "asset": "资产图",
    "preencode": "预编码", "batch": "批量", "patch": "补镜",
}
STATUS_NAME = {
    "queued": "排队", "running": "运行", "success": "完成", "failed": "失败",
    "cancelled": "已取消", "interrupted": "中断",
}
ACTIVE = ("queued", "running")
RECENT_MINUTES = 10


def _elapsed(created_at):
    """任务排队/运行了多久（秒）；时间格式坏掉就返回 None。"""
    if not created_at:
        return None
    try:
        delta = datetime.now() - datetime.fromisoformat(created_at)
        return max(0, int(delta.total_seconds()))
    except (ValueError, TypeError):
        return None


def _decorate(row):
    kind = row.get("kind") or ""
    status = row.get("status") or ""
    out = dict(row)
    out["kind_name"] = KIND_NAME.get(kind, kind)
    out["status_name"] = STATUS_NAME.get(status, status)
    out["elapsed"] = _elapsed(row.get("created_at"))
    out["project_name"] = ""
    return out


def snapshot(limit=12, project_id=None):
    """返回 {comfy, tasks, active, total}；不抛异常，ComfyUI 掉线也能看任务表。"""
    q = comfy.queue_info(ttl=1.0)
    where = " WHERE status IN ('queued','running')"
    args = []
    if project_id:
        where += " AND project_id=?"
        args.append(project_id)
    sql = ("SELECT id,project_id,kind,stage,shot_code,status,prompt_id,"
           "created_at,updated_at,error FROM tasks" + where +
           " ORDER BY CASE status WHEN 'running' THEN 0 ELSE 1 END, created_at LIMIT ?")
    rows = db.rows(sql, tuple(args + [max(1, min(int(limit), 40))]))
    active_n = len(rows)

    # 刚结束的几条也带出来：用户点完"重出首帧"后想确认到底跑没跑成功
    recent = []
    if active_n < limit:
        rsql = ("SELECT id,project_id,kind,stage,shot_code,status,prompt_id,"
                "created_at,updated_at,error FROM tasks WHERE status IN ('success','failed','cancelled')")
        rargs = []
        if project_id:
            rsql += " AND project_id=?"
            rargs.append(project_id)
        rsql += " ORDER BY updated_at DESC LIMIT ?"
        rargs.append(min(limit - active_n, 6))
        recent = db.rows(rsql, tuple(rargs))

    names = {}
    for p in db.rows("SELECT id,name FROM projects"):
        names[p["id"]] = p["name"]
    items = []
    for r in list(rows) + list(recent):
        d = _decorate(r)
        d["project_name"] = names.get(r.get("project_id"), "")
        items.append(d)
    return {
        "comfy": q,
        "tasks": items,
        "active": active_n,
        "total": active_n,
    }
