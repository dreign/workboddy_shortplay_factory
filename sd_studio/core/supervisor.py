"""一键直出 · 自动监督。

一条 run = 一次「补资产图 → 自动绑定 → 逐镜出片（→ 自动质检 → 导出）」。
驱动方式是单线程 tick：一次只往串行队列里放一个任务，跑完再算下一步。
这样换来四件事：

- 断点续跑：计划与进度都落在 runs.params_json，进程重启/ComfyUI 重启后接着干；
- 不重复跑：每镜用 shots.render_hash / preview_hash 对当前内容指纹，
  没改过的直接跳过，改了提示词或换了参考图的才重跑；
- 停得干净：任务之间随时暂停/停止，不用去 ComfyUI 队列里捞已提交的 99 个任务；
- 看得见：界面上有当前阶段、当前这一镜、失败清单与最近日志。

为什么不把 99 个镜头一次性塞进队列：ComfyUI 崩一次队列就全没了，而且没法知道
哪些跑过、哪些没跑；一次一个任务，状态只认数据库，重启多少次都不会丢进度。
"""
from __future__ import annotations

import json
import os
import threading
import time

from . import (autocheck, binder, comfy, comfy_launch, config, db, exporter, firstframe,
               gate, media, review, worker)

_stop = threading.Event()
_thread = None

STAGE_NAME = {
    "assets": "补资产图",
    "bind": "自动绑定",
    "render": "逐镜出片",
    "qa": "自动质检",
    "export": "导出交付包",
    "done": "收尾",
}
MODE_NAME = {"preview": "预览", "prod": "正式", "ff": "首帧"}
# 各模式出片阶段用的任务类型：预览/正式各一条视频管线，首帧档只出静帧
MODE_TASK = {"preview": "preview", "prod": "render", "ff": "firstframe"}

# 单件耗时（秒，本机实测均值），只用来在界面上给个"大概还要多久"。
# 预览 384×672 实测 128~224s（含换模型与长镜），生产 608×1056 实测 128~186s。
EST_SECONDS = {"asset": 20, "preview": 150, "render": 170, "firstframe": 20}


class RunError(Exception):
    pass


# ---------------- run 行读写 ----------------

def _params(run):
    try:
        return json.loads(run.get("params_json") or "{}")
    except Exception:
        return {}


def _save(run_id, state, **fields):
    fields["params_json"] = json.dumps(state, ensure_ascii=False)
    fields["updated_at"] = db.now()
    sets = ",".join(f"{k}=?" for k in fields)
    db.execute(f"UPDATE runs SET {sets} WHERE id=?", tuple(fields.values()) + (run_id,))


def _log(state, msg, level="info"):
    state.setdefault("log", []).append({
        "t": time.strftime("%H:%M:%S"), "m": str(msg)[:240], "l": level,
    })
    state["log"] = state["log"][-60:]


def _short(text, n=90):
    text = str(text or "").replace("\n", " ")
    return text[:n] + ("…" if len(text) > n else "")


# ---------------- 产物判定 ----------------

def _prod_dir(project):
    ep = str(project.get("episode") or project["id"])
    return os.path.join(config.COMFY_OUTPUT, "短剧", "生产", ep)


def _preview_dir():
    return os.path.join(config.COMFY_OUTPUT, "短剧", "预览")


def _has_video(folder, code):
    if not os.path.isdir(folder):
        return False
    try:
        names = os.listdir(folder)
    except OSError:
        return False
    for fn in names:
        if not fn.endswith(".mp4"):
            continue
        if fn == code + ".mp4" or fn.startswith(code + "_"):
            return True
    return False


def _successes(project_id):
    rows = db.rows(
        "SELECT kind, shot_code FROM tasks WHERE project_id=? AND status='success'"
        " AND COALESCE(outputs_json,'')<>''", (project_id,))
    return {(r["kind"], r["shot_code"]) for r in rows}


def _ready(project, shot, kind, successes):
    """这一镜的产物是不是"当前内容"的。

    有指纹就比指纹；老数据（v8 之前出的片）没有指纹，只要文件在、任务成功过，
    就先认下来并补上指纹——"已有的不重复跑"靠这一步兜底，否则升级后第一次
    一键会把历史成片全部重跑。
    """
    if kind == "firstframe":
        # 首帧是单张图，没有 mp4 可找，直接看 shots.first_frame 登记的文件在不在
        if not firstframe._exists(shot.get("first_frame") or ""):
            return False
        field = "firstframe_hash"
    else:
        field = "preview_hash" if kind == "preview" else "render_hash"
        folder = _preview_dir() if kind == "preview" else _prod_dir(project)
        if not _has_video(folder, shot["code"]):
            return False
    cur = (shot.get("content_hash") or "").strip()
    have = (shot.get(field) or "").strip()
    if have and cur and have == cur:
        return True
    if not have and (kind, shot["code"]) in successes:
        db.execute(f"UPDATE shots SET {field}=? WHERE id=?", (cur, shot["id"]))
        shot[field] = cur
        return True
    return False


def build_plan(project, shots, mode, opts):
    kind = MODE_TASK[mode]
    successes = _successes(project["id"])
    asset_codes = []
    if opts.get("assets", True):
        for a in db.rows("SELECT * FROM assets WHERE project_id=? ORDER BY kind, sort, role",
                         (project["id"],)):
            if not media.resolve(a.get("filename") or ""):
                asset_codes.append(a.get("code") or a["id"])
    stale, ready = [], []
    for s in shots:
        key = "stale" if not _ready(project, s, kind, successes) else "ready"
        (stale if key == "stale" else ready).append(s["code"])
    return {
        "asset_codes": asset_codes,
        "shot_codes": stale,
        "ready": ready,
        "asset_total": len(asset_codes),
        "shot_total": len(stale),
    }


# ---------------- 创建 / 查询 ----------------

def _estimate(mode, plan):
    per = EST_SECONDS[MODE_TASK[mode]]
    return (len(plan.get("asset_codes") or []) * EST_SECONDS["asset"]
            + len(plan.get("shot_codes") or []) * per)


def _looks_blocked(project, plan):
    out = []
    for code in plan.get("shot_codes") or []:
        why = _refs_problem(project, code)
        if why:
            out.append({"code": code, "why": why})
    return out


def plan_summary(project_id, mode="preview", episode_no=None, shot_codes=None, opts=None):
    """开工前先算一遍：多少张素材、多少镜要跑、多少已是最新、多少缺参考。

    只读，不建 run、不排队；界面用它显示"预计 3.9 小时"，
    也方便命令行先看看这次一键会动多少东西。
    """
    if mode not in MODE_NAME:
        raise RunError("未知模式：" + str(mode))
    project = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
    if not project:
        raise RunError("项目不存在")
    shots = db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (project_id,))
    if episode_no:
        shots = [s for s in shots if int(s.get("episode_no") or 0) == int(episode_no)]
    if shot_codes:
        want = set(shot_codes)
        shots = [s for s in shots if s["code"] in want]
    if not shots:
        raise RunError("这个范围里没有镜头")
    opts = {"assets": True, "export": mode == "prod", "qa": mode == "prod",
            **{k: v for k, v in (opts or {}).items() if v is not None}}
    plan = build_plan(project, shots, mode, opts)
    blocked = _looks_blocked(project, plan)
    rv = review.summary(project_id, episode_no)
    return {
        "mode": mode, "mode_name": MODE_NAME[mode],
        "episode_no": int(episode_no) if episode_no else None,
        "assets": len(plan["asset_codes"]),
        "shots": len(plan["shot_codes"]),
        "ready": len(plan["ready"]),
        "blocked": blocked[:30],
        "blocked_count": len(blocked),
        "estimate_seconds": _estimate(mode, plan),
        # 正式档能不能开跑，点按钮之前就该看得见
        "review": rv,
        "review_blocked": bool(mode == "prod" and rv["enabled"] and not rv["ok"]),
    }


def create_run(project_id, mode="preview", episode_no=None, shot_codes=None, opts=None):
    if mode not in MODE_NAME:
        raise RunError("未知模式：" + str(mode))
    project = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
    if not project:
        raise RunError("项目不存在")
    running = active(project_id)
    if running:
        raise RunError("这个项目已有一条流水线在跑（%s · %s），先停掉它"
                       % (MODE_NAME.get(running["mode"], running["mode"]), running["id"]))

    shots = db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (project_id,))
    if episode_no:
        shots = [s for s in shots if int(s.get("episode_no") or 0) == int(episode_no)]
    if shot_codes:
        want = set(shot_codes)
        shots = [s for s in shots if s["code"] in want]
    if not shots:
        raise RunError("这个范围里没有镜头")

    opts = {
        "assets": True,
        "export": mode == "prod",
        "qa": mode == "prod",
        **{k: v for k, v in (opts or {}).items() if v is not None},
    }
    # 正式档开跑前先过审片闸门：审过片但不达标就拦下来（force 可越过）。
    # 单镜补跑（shot_codes）不拦——那是修片，不是整集交付。
    if mode == "prod" and not shot_codes:
        try:
            review.ensure_final(project_id, episode_no, force=bool(opts.get("force")))
        except review.ReviewError as e:
            raise RunError(str(e))
    plan = build_plan(project, shots, mode, opts)
    total = len(plan["asset_codes"]) + len(plan["shot_codes"])

    rid = db.new_id("run")
    state = {
        "plan": plan, "opts": opts,
        "done": [], "failed": [], "blocked": [],
        "tries": {}, "qa_done": [], "cur": None, "restarts": 0, "log": [],
        "estimate": _estimate(mode, plan),
        "scope": "shots" if shot_codes else ("episode" if episode_no else "all"),
    }
    _log(state, "%s启动：素材 %d 张待补 · 镜头 %d 镜待出片 · 已是最新 %d 镜"
                % (MODE_NAME[mode], len(plan["asset_codes"]), len(plan["shot_codes"]),
                   len(plan["ready"])))
    if not total:
        _log(state, "没有需要重跑的内容")
    ts = db.now()
    db.execute(
        """INSERT INTO runs(id,project_id,mode,episode_no,status,stage,total,done,failed,
           current_task,message,params_json,created_at,updated_at)
           VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (rid, project_id, mode, int(episode_no) if episode_no else None, "running",
         "assets", total, 0, 0, None,
         "排队中" if total else "已是最新，无需重跑",
         json.dumps(state, ensure_ascii=False), ts, ts),
    )
    db.audit("run_create", project_id, detail={
        "run": rid, "mode": mode, "episode_no": episode_no,
        "assets": len(plan["asset_codes"]), "shots": len(plan["shot_codes"]),
        "ready": len(plan["ready"]),
    })
    return db.one("SELECT * FROM runs WHERE id=?", (rid,))


def active(project_id):
    return db.one(
        "SELECT * FROM runs WHERE project_id=? AND status IN ('running','paused')"
        " ORDER BY created_at DESC LIMIT 1", (project_id,))


def recent(project_id, limit=5):
    return db.rows("SELECT * FROM runs WHERE project_id=? ORDER BY created_at DESC LIMIT ?",
                   (project_id, int(limit)))


def _elapsed_seconds(run, state):
    """这一条流水线已经跑了多久（秒）。结束的按 finished_at 截断，暂停的不再累加。"""
    from datetime import datetime
    try:
        start = datetime.fromisoformat(run["created_at"])
    except Exception:
        return 0
    end_raw = run.get("finished_at") if run.get("status") in (
        "done", "partial", "cancelled", "failed") else db.now()
    try:
        end = datetime.fromisoformat(end_raw)
    except Exception:
        end = datetime.now()
    return max(0, int((end - start).total_seconds()))


def _task_avgs(run_id):
    """按任务类型算实测单件耗时（秒）。

    用任务行自己的起止时间，而不是 run 的创建时间：服务重启、暂停、排队空转
    都不该算进"每镜要多久"里，否则一次重启就能把预计剩余时间翻倍。
    """
    out = {}
    try:
        for r in db.rows(
            """SELECT kind AS k, COUNT(*) AS n,
                      SUM((julianday(updated_at) - julianday(created_at)) * 86400.0) AS secs
               FROM tasks WHERE run_id=? AND status='success' GROUP BY kind""",
            (run_id,),
        ):
            n = int(r["n"] or 0)
            secs = float(r["secs"] or 0)
            if n and secs > 0:
                out[r["k"]] = secs / n
    except Exception:
        return {}
    return out


def _left_by_kind(state):
    """还剩多少件没跑：素材 / 镜头分开数（两者单件耗时差 5~8 倍）。"""
    done = set(state.get("done") or [])
    skip = _keys(state.get("failed")) | _keys(state.get("blocked"))
    plan = state.get("plan") or {}
    left = {"asset": 0, "shot": 0}
    for plan_key, kind in (("asset_codes", "asset"), ("shot_codes", "shot")):
        for code in plan.get(plan_key) or []:
            k = _item_key(kind, code)
            if k not in done and k not in skip:
                left[kind] += 1
    return left


def _eta_seconds(run, state, remaining, settled, elapsed):
    """剩余时间：按"素材 / 镜头"分别用实测均值外推。

    没实测数据时退回 EST_SECONDS；暂停中返回 None——暂停期间时间还在走，
    外推只会越算越长，不如不显示。
    """
    if remaining <= 0:
        return 0
    # 已停止 / 已失败：不会再自动往下跑，再给个"还剩多久"只是误导
    if run.get("status") not in ("running", "paused"):
        return 0
    if run.get("status") == "paused":
        return None
    avgs = _task_avgs(run["id"])
    shot_kind = "preview" if run["mode"] == "preview" else "render"
    left = _left_by_kind(state)
    # 一件都没跑完时还没有实测值；有的话优先用实测
    per_shot = avgs.get(shot_kind)
    if per_shot is None:
        per_shot = (elapsed / float(settled)) if settled else float(EST_SECONDS[shot_kind])
    per_asset = avgs.get("asset") or float(EST_SECONDS["asset"])
    per_shot = min(max(per_shot, 5.0), 1800.0)
    per_asset = min(max(per_asset, 3.0), 900.0)
    # _left_by_kind 数出来的件可能少于 remaining（比如计划里没有的补跑），差额按镜头算
    extra = max(0, remaining - left["asset"] - left["shot"])
    eta = left["asset"] * per_asset + (left["shot"] + extra) * per_shot
    return int(eta)


def _cur_image(run, state):
    """面板「当前处理」旁的小图。

    正在生成的镜还没有产物，显示的可能是它的上一版首帧，也可能是本项目
    最近出完的一张——都好过干巴巴一个编号。查不到（全新项目第一张）就不给。
    """
    cur = state.get("cur") or {}
    code = cur.get("code")
    if not code:
        return None
    try:
        if cur.get("kind") == "asset":
            a = db.one("SELECT filename FROM assets WHERE id=? OR code=?", (code, code))
            fn = (a.get("filename") or "").replace("\\", "/") if a else ""
            return "/api/file?p=" + fn if fn and media.resolve(fn) else None
        s = db.one("SELECT first_frame FROM shots WHERE project_id=? AND code=?",
                   (run["project_id"], code))
        ff = (s.get("first_frame") or "").replace("\\", "/") if s else ""
        if ff and media.resolve(ff):
            return "/api/file?p=" + ff
        # 当前镜还没图：退回最近出完的一张
        t = db.one(
            "SELECT shot_code FROM tasks WHERE project_id=? AND kind='firstframe' "
            "AND status='success' AND shot_code IS NOT NULL "
            "ORDER BY updated_at DESC LIMIT 1", (run["project_id"],))
        if t:
            s = db.one("SELECT first_frame FROM shots WHERE project_id=? AND code=?",
                       (run["project_id"], t["shot_code"]))
            ff = (s.get("first_frame") or "").replace("\\", "/") if s else ""
            if ff and media.resolve(ff):
                return "/api/file?p=" + ff
    except Exception:
        return None
    return None


def detail(run, with_log=True):
    if not run:
        return None
    state = _params(run)
    plan = state.get("plan") or {}
    total = int(run.get("total") or 0)
    done = int(run.get("done") or 0)
    failed = int(run.get("failed") or 0)
    blocked = state.get("blocked") or []
    blocked_n = len({b.get("key") for b in blocked})
    # 阻塞（缺参考）也算"处理完了"，但不进百分比会永远差几个百分点
    settled = done + failed + blocked_n
    remaining = max(total - settled, 0)
    elapsed = _elapsed_seconds(run, state)
    eta = _eta_seconds(run, state, remaining, settled, elapsed)
    percent = int(round(settled * 100.0 / total)) if total else (
        100 if run.get("status") in ("done", "partial") else 0)
    return {
        "id": run["id"], "project_id": run["project_id"],
        "mode": run["mode"], "mode_name": MODE_NAME.get(run["mode"], run["mode"]),
        "episode_no": run.get("episode_no"),
        "scope": state.get("scope") or ("episode" if run.get("episode_no") else "all"),
        "status": run["status"],
        "stage": run.get("stage") or "",
        "stage_name": ("逐镜出首帧" if (run["mode"] == "ff" and run.get("stage") == "render")
                       else STAGE_NAME.get(run.get("stage") or "", run.get("stage") or "")),
        "total": total, "done": done, "failed": failed, "percent": percent,
        "remaining": remaining,
        "blocked_count": blocked_n,
        "elapsed_seconds": elapsed,
        "eta_seconds": eta,
        "estimate_seconds": state.get("estimate") or 0,
        "current": state.get("cur"),
        "cur_image": _cur_image(run, state) if run.get("status") == "running" else None,
        "message": run.get("message") or "",
        "plan": {
            "assets": len(plan.get("asset_codes") or []),
            "shots": len(plan.get("shot_codes") or []),
            "ready": len(plan.get("ready") or []),
        },
        "queue": comfy.queue_info(),
        "review": review.summary(run["project_id"], run.get("episode_no")),
        "failed_items": (state.get("failed") or [])[-20:],
        "blocked_items": blocked[-20:],
        "log": (state.get("log") or [])[-14:] if with_log else [],
        "export": state.get("export"),
        "watchdog": comfy_launch.status(),
        "created_at": run.get("created_at"), "updated_at": run.get("updated_at"),
        "finished_at": run.get("finished_at"),
    }


def payload(run):
    """给 HTTP 层用的一行摘要（带最近几行日志）。"""
    d = detail(run, with_log=True)
    if not d:
        return None
    d["log_tail"] = d.pop("log", [])
    return d


# ---------------- 执行 ----------------

def _item_key(kind, code):
    return ("a:" if kind == "asset" else "s:") + str(code)


def _keys(items):
    return {x.get("key") for x in (items or [])}


def _next_code(state, plan_key):
    done = set(state.get("done") or [])
    skip = _keys(state.get("failed")) | _keys(state.get("blocked"))
    kind = "asset" if plan_key == "asset_codes" else "shot"
    for code in (state.get("plan") or {}).get(plan_key) or []:
        k = _item_key(kind, code)
        if k in done or k in skip:
            continue
        return code
    return None


def _save_progress(run_id, state, **fields):
    fields.setdefault("done", len(state.get("done") or []))
    fields.setdefault("failed", len(state.get("failed") or []))
    _save(run_id, state, **fields)


def _finish(run, status, message, state=None):
    state = state if state is not None else _params(run)
    _log(state, message, "error" if status == "failed" else "info")
    db.execute(
        """UPDATE runs SET status=?,stage='done',message=?,params_json=?,finished_at=?,
           updated_at=?,done=?,failed=? WHERE id=? AND status IN ('running','paused')""",
        (status, message, json.dumps(state, ensure_ascii=False), db.now(), db.now(),
         len(state.get("done") or []), len(state.get("failed") or []), run["id"]),
    )
    db.audit("run_finish", run["project_id"], detail={
        "run": run["id"], "status": status, "message": message[:300]})
    return db.one("SELECT * FROM runs WHERE id=?", (run["id"],))


def _fail_item(run, state, cur, err):
    key = _item_key(cur.get("kind"), cur.get("code"))
    state.setdefault("failed", []).append({
        "key": key, "kind": cur.get("kind"), "code": cur.get("code"),
        "error": _short(err, 160)})
    _log(state, "%s 失败：%s" % (cur.get("code"), _short(err, 120)), "error")


def _refs_problem(project, code):
    """出片前的参考槽检查：LoadImage 拿到空文件名会直接报 Invalid image file。"""
    s = db.one("SELECT * FROM shots WHERE project_id=? AND code=?", (project["id"], code))
    if not s:
        return "镜头不存在"
    miss = [f for f in ("ref_a", "ref_b") if not media.resolve(s.get(f) or "")]
    if miss:
        return "参考槽 " + "/".join(f.replace("ref_", "").upper() for f in miss) + " 缺图"
    return ""


def tick(run_id):
    """推进一步。返回最新的 run 行。"""
    run = db.one("SELECT * FROM runs WHERE id=?", (run_id,))
    if not run or run["status"] != "running":
        return run
    project = db.one("SELECT * FROM projects WHERE id=?", (run["project_id"],))
    if not project:
        return _finish(run, "failed", "项目不存在")
    state = _params(run)
    plan = state.get("plan") or {}

    # 1) 有任务在跑：等它；出来了就记账
    tid = run.get("current_task")
    if tid:
        task = db.one("SELECT * FROM tasks WHERE id=?", (tid,))
        status = (task or {}).get("status") or "missing"
        if status in ("queued", "running"):
            return run
        cur = state.get("cur") or {}
        if status == "success":
            state.setdefault("done", []).append(_item_key(cur.get("kind"), cur.get("code")))
            state["cur"] = None
            _log(state, "完成 %s（%d/%d）" % (
                cur.get("code"), len(state["done"]),
                int(run.get("total") or 0)))
            _save_progress(run_id, state, current_task=None, message="完成 " + str(cur.get("code")))
            return db.one("SELECT * FROM runs WHERE id=?", (run_id,))
        return _handle_failure(run, project, state, task, cur)

    # 2) 没在跑：按阶段推进
    stage = run.get("stage") or "assets"

    if stage == "assets":
        code = _next_code(state, "asset_codes")
        if code:
            return _enqueue(run, project, state, "asset", code)
        _log(state, "资产图齐了，转自动绑定")
        _save(run_id, state, stage="bind")
        return db.one("SELECT * FROM runs WHERE id=?", (run_id,))

    if stage == "bind":
        _do_bind(run, project, state)
        _save(run_id, state, stage="render")
        return db.one("SELECT * FROM runs WHERE id=?", (run_id,))

    if stage == "render":
        task_kind = MODE_TASK[run["mode"]]
        while True:
            code = _next_code(state, "shot_codes")
            if not code:
                break
            why = _refs_problem(project, code)
            if why:
                state.setdefault("blocked", []).append({
                    "key": _item_key("shot", code), "code": code, "why": why})
                _log(state, "%s 跳过：%s" % (code, why), "warn")
                continue
            return _enqueue(run, project, state, task_kind, code)
        if run["mode"] == "ff":
            # 首帧档到此为止：不质检、不导出——它是素材，不是交付物
            return _finish(run, _closing_status(state),
                           _closing_message(run, state) + "（首帧档，不含视频）", state)
        nxt = "qa" if (run["mode"] == "prod" and state.get("opts", {}).get("qa", True)) else "export"
        _log(state, "出片阶段结束，转" + STAGE_NAME[nxt])
        _save(run_id, state, stage=nxt)
        return db.one("SELECT * FROM runs WHERE id=?", (run_id,))

    if stage == "qa":
        failed_keys = _keys(state.get("failed"))
        pending = [c for c in (plan.get("shot_codes") or [])
                   if c not in set(state.get("qa_done") or [])
                   and _item_key("shot", c) not in failed_keys]
        if not pending:
            _log(state, "自动质检完成，转导出")
            _save(run_id, state, stage="export")
            return db.one("SELECT * FROM runs WHERE id=?", (run_id,))
        for code in pending[:config.RUN_QA_CHUNK]:
            try:
                autocheck.run(project["id"], code)
            except Exception as e:
                _log(state, "%s 自动质检失败：%s" % (code, _short(e)), "warn")
            state.setdefault("qa_done", []).append(code)
        _save_progress(run_id, state, message="自动质检 %d/%d"
                                             % (len(state["qa_done"]), len(plan.get("shot_codes") or [])))
        return db.one("SELECT * FROM runs WHERE id=?", (run_id,))

    if stage == "export":
        return _do_export(run, project, state)

    # 理论走不到；兜底收尾
    return _finish(run, "done", "结束", state)


def _handle_failure(run, project, state, task, cur):
    err = (task or {}).get("error") or "任务失败（无输出）"
    key = _item_key(cur.get("kind"), cur.get("code"))
    tries = state.setdefault("tries", {})
    tries[key] = tries.get(key, 0) + 1

    if not comfy.health().get("ok"):
        # 拉起要几十秒到几分钟，先把状态落库，界面上能看到"正在重启"
        _log(state, "ComfyUI 无响应，正在拉起…", "warn")
        _save_progress(run["id"], state, message="ComfyUI 无响应，正在拉起…")
        res = comfy_launch.ensure("出片失败且 ComfyUI 无响应")
        state["restarts"] = state.get("restarts", 0) + 1
        _log(state, "ComfyUI 无响应 → 重启：%s %s" % (
            res.get("action"),
            ("（等待 %ss）" % res.get("waited")) if res.get("waited") else ""),
            "warn" if res.get("ok") else "error")
        if res.get("ok") and state["restarts"] <= config.RUN_MAX_RESTARTS:
            state["cur"] = None
            _save_progress(run["id"], state, current_task=None,
                           message="ComfyUI 已重启，继续 " + str(cur.get("code")))
            return db.one("SELECT * FROM runs WHERE id=?", (run["id"],))
        return _finish(run, "failed", "ComfyUI 无法恢复："
                       + str(res.get("error") or res.get("action")), state)

    if gate.retryable(err) and tries[key] <= config.RUN_ITEM_RETRY:
        _log(state, "%s 第 %d 次重试：%s" % (cur.get("code"), tries[key], _short(err, 110)), "warn")
        state["cur"] = None
        _save_progress(run["id"], state, current_task=None)
        return db.one("SELECT * FROM runs WHERE id=?", (run["id"],))

    _fail_item(run, state, cur, err)
    state["cur"] = None
    _save_progress(run["id"], state, current_task=None)
    return db.one("SELECT * FROM runs WHERE id=?", (run["id"],))


def _enqueue(run, project, state, kind, code):
    try:
        task = worker.enqueue(project["id"], kind, code, run_id=run["id"])
    except Exception as e:
        h = comfy.health()
        if not h.get("ok"):
            _log(state, "提交前 ComfyUI 无响应，正在拉起…", "warn")
            _save_progress(run["id"], state, message="ComfyUI 无响应，正在拉起…")
            res = comfy_launch.ensure("提交任务前 ComfyUI 无响应")
            state["restarts"] = state.get("restarts", 0) + 1
            _log(state, "ComfyUI 无响应 → 重启：%s" % res.get("action"),
                 "warn" if res.get("ok") else "error")
            if res.get("ok") and state["restarts"] <= config.RUN_MAX_RESTARTS:
                _save_progress(run["id"], state, message="ComfyUI 已重启，继续排队")
                return db.one("SELECT * FROM runs WHERE id=?", (run["id"],))
            return _finish(run, "failed", "ComfyUI 无法恢复：" + str(res.get("error") or e), state)
        _fail_item(run, state, {"kind": kind, "code": code}, e)
        _save_progress(run["id"], state)
        return db.one("SELECT * FROM runs WHERE id=?", (run["id"],))

    state["cur"] = {"kind": kind, "code": code}
    _save_progress(run["id"], state, current_task=task["id"],
                   message="%s %s" % (STAGE_NAME.get("assets" if kind == "asset" else "render"),
                                      code))
    return db.one("SELECT * FROM runs WHERE id=?", (run["id"],))


def _do_bind(run, project, state):
    try:
        res = binder.auto_bind(project["id"], fill_single=True, overwrite=True)
    except Exception as e:
        _log(state, "自动绑定失败（继续出片）：" + _short(e), "warn")
        return
    slots = res.get("slots") or {}
    _log(state, "自动绑定 %d 镜 · A %d · B %d · 景 %d%s" % (
        res.get("changed_shots") or 0, slots.get("ref_a") or 0,
        slots.get("ref_b") or 0, slots.get("ref_scene") or 0,
        (" · 手动锁定 %d 槽" % res["locked"]) if res.get("locked") else ""))


def _do_export(run, project, state):
    if not state.get("opts", {}).get("export", True):
        # 预览档本来就不导出，别在这儿加"未要求导出"的噪音
        note = "（未要求导出）" if run["mode"] == "prod" else ""
        return _finish(run, _closing_status(state),
                       _closing_message(run, state) + note, state)
    # 正式档的出包闸门：审片通过率不达标就不打包（片已经出了，包不打）
    try:
        rv = review.summary(project["id"], run.get("episode_no"))
        if rv["enabled"] and not rv["ok"]:
            state["export"] = {"error": "审片未通过：" + rv["reason"]}
            _log(state, "未导出：审片未通过（%s）" % rv["reason"], "warn")
            return _finish(run, _closing_status(state),
                           _closing_message(run, state) + "；审片未通过，未打包", state)
    except Exception as e:
        _log(state, "审片状态读取失败：" + _short(e, 120), "warn")
    try:
        out = exporter.export(project["id"], run.get("episode_no"))
        state["export"] = {"path": out, "name": os.path.basename(out), "at": db.now()}
        _log(state, "交付包：" + os.path.basename(out))
    except gate.GateError as e:
        state["export"] = {"error": str(e)[:300]}
        _log(state, "导出被质检拦截：" + _short(e, 160), "warn")
    except Exception as e:
        state["export"] = {"error": str(e)[:300]}
        _log(state, "导出失败：" + _short(e, 160), "warn")
    return _finish(run, _closing_status(state), _closing_message(run, state), state)


def _closing_status(state):
    return "partial" if (state.get("failed") or state.get("blocked")) else "done"


def _closing_message(run, state):
    plan = state.get("plan") or {}
    assets = len(plan.get("asset_codes") or [])
    shots = len(plan.get("shot_codes") or [])
    if not assets and not shots and not state.get("failed"):
        return "无需重跑：%d 镜已是最新" % len(plan.get("ready") or [])
    parts = ["完成"]
    if assets:
        parts.append("素材 %d 张" % assets)
    if shots:
        parts.append("%s %d 镜" % (MODE_NAME.get(run["mode"]), shots))
    if plan.get("ready"):
        parts.append("跳过 %d 镜（已是最新）" % len(plan["ready"]))
    if state.get("failed"):
        parts.append("失败 %d" % len(state["failed"]))
    if state.get("blocked"):
        parts.append("缺参考跳过 %d" % len(state["blocked"]))
    if state.get("export", {}).get("error"):
        parts.append("导出未完成")
    return " · ".join(parts)


# ---------------- 暂停 / 继续 / 停止 ----------------

def pause(run_id):
    run = db.one("SELECT * FROM runs WHERE id=?", (run_id,))
    if not run:
        raise RunError("流水线不存在")
    if run["status"] != "running":
        raise RunError("当前状态不能暂停：%s" % run["status"])
    db.execute("UPDATE runs SET status='paused',message=?,updated_at=? WHERE id=?",
               ("已暂停（当前这一镜跑完后不再排新任务）", db.now(), run_id))
    db.audit("run_pause", run["project_id"], detail=run_id)
    return db.one("SELECT * FROM runs WHERE id=?", (run_id,))


def resume(run_id):
    run = db.one("SELECT * FROM runs WHERE id=?", (run_id,))
    if not run:
        raise RunError("流水线不存在")
    if run["status"] != "paused":
        raise RunError("当前状态不能继续：%s" % run["status"])
    db.execute("UPDATE runs SET status='running',message=?,updated_at=? WHERE id=?",
               ("继续", db.now(), run_id))
    db.audit("run_resume", run["project_id"], detail=run_id)
    return db.one("SELECT * FROM runs WHERE id=?", (run_id,))


def cancel(run_id):
    run = db.one("SELECT * FROM runs WHERE id=?", (run_id,))
    if not run:
        raise RunError("流水线不存在")
    if run["status"] not in ("running", "paused"):
        raise RunError("已经结束了：%s" % run["status"])
    # 当前这一镜交给 worker 去撤（它会判断是排队还是运行中，别误伤别人的任务）
    if run.get("current_task"):
        db.execute("UPDATE tasks SET status='cancelled',updated_at=? WHERE id=?"
                   " AND status IN ('queued','running')", (db.now(), run["current_task"]))
    state = _params(run)
    _log(state, "用户停止", "warn")
    db.execute(
        "UPDATE runs SET status='cancelled',message=?,params_json=?,finished_at=?,updated_at=?"
        " WHERE id=?", ("已停止", json.dumps(state, ensure_ascii=False), db.now(), db.now(), run_id))
    db.audit("run_cancel", run["project_id"], detail=run_id)
    return db.one("SELECT * FROM runs WHERE id=?", (run_id,))


# ---------------- 后台线程 ----------------

def _loop():
    while not _stop.is_set():
        try:
            run = db.one(
                "SELECT id FROM runs WHERE status='running' ORDER BY created_at LIMIT 1")
            if run:
                tick(run["id"])
                time.sleep(1.0)
            else:
                time.sleep(2.0)
        except Exception as e:
            try:
                db.audit("supervisor_error", detail=_short(e, 600))
            except Exception:
                pass   # 测试切换 DB 路径时不要因为写审计失败把线程打死
            time.sleep(3)


def start():
    global _thread
    if _thread and _thread.is_alive():
        return
    _stop.clear()
    _thread = threading.Thread(target=_loop, name="sd-studio-supervisor", daemon=True)
    _thread.start()


def stop():
    _stop.set()
