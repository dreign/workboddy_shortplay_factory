"""Serialized ComfyUI task queue."""
from __future__ import annotations

import json
import os
import shutil
import threading
import time

from . import (assetimage, binder, comfy, comfy_launch, compiler, config, continuity,
               db, firstframe, gate, gpulock)

_stop = threading.Event()
_thread = None
BUSY = threading.Lock()


class GateError(Exception):
    pass


ARCHIVE = "_stale"


def archive_stale(project, codes, kind, skip=False):
    """把旧产物挪走再重跑。

    ComfyUI 侧 H3SaveConditioning 旧版只按文件名判存，同名 .pt 会被静默跳过
    （日志里只有 SKIP (already cached)），改了提示词或参考图也不会生效，
    出片与上一次逐字节相同。所以 preencode 提交前必须把同名 .pt 挪走。
    H3SaveVideo 不做跳过、总是覆盖写，但 batch 前仍归档同名 mp4，保留历史版本。
    render 是单次直出，SaveVideo 会自己加序号（_00001_/_00002_…），永远不撞名，
    所以不归档——否则会把 stabilize() 留的 <code>.mp4 稳定副本误挪走。
    skip=True（首帧候选模式）：出图先落候选、人工采用才替换，旧图必须原地不动。
    """
    if skip or kind == "render":
        return []
    if kind == "asset":
        # 资产图每次生成都落带时间戳的新文件（input/sd_studio/<code>_<stamp>.png），
        # 不会撞名；旧图仍被镜头参考槽引用着，挪走反而会让存量镜头找不到图。
        return []
    ep = project.get("episode") or project["id"]
    stamp = time.strftime("%Y%m%d_%H%M%S")
    if kind == "firstframe":
        moved = firstframe.archive(project, codes)
        if moved:
            db.audit("archive_stale", project["id"], None, {"kind": kind, "moved": moved[:8]})
        return moved
    cache_dir = os.path.join(config.COMFY_OUTPUT, "h3_cond_cache")
    video_dirs = [
        os.path.join(config.COMFY_OUTPUT, "短剧", "生产", str(ep)),
        config.COMFY_OUTPUT,
    ]
    moved = []
    for code in codes:
        targets = []
        if kind == "preencode":
            targets.append((cache_dir, code + ".pt"))
        else:
            for d in video_dirs:
                targets.append((d, code + ".mp4"))
        for d, fn in targets:
            src = os.path.join(d, fn)
            if not os.path.isfile(src):
                continue
            dest_dir = os.path.join(d, ARCHIVE)
            os.makedirs(dest_dir, exist_ok=True)
            dst = os.path.join(dest_dir, f"{os.path.splitext(fn)[0]}.{stamp}{os.path.splitext(fn)[1]}")
            shutil.move(src, dst)
            moved.append(dst)
    if moved:
        db.audit("archive_stale", project["id"], None, {"kind": kind, "moved": moved[:8]})
    return moved


def _shots(project_id):
    return db.rows(
        "SELECT * FROM shots WHERE project_id=? ORDER BY code", (project_id,)
    )


def _project(project_id):
    p = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
    if not p:
        raise GateError("项目不存在: " + project_id)
    return p


def stabilize(project, codes, kind):
    """给本轮产物补一份稳定文件名 <code>.mp4。

    ComfyUI 的 SaveVideo 遇到同名会自己加序号（_00001_/_00002_…），所以
    "哪个文件是这次的结果"不能靠固定名判断。这里按 mtime 取最新的那个，
    另存为 <code>.mp4，交给导出与人工核对用；带序号的原文件保留。
    """
    if kind not in ("render", "batch"):
        return []
    ep = project.get("episode") or project["id"]
    folder = os.path.join(config.COMFY_OUTPUT, "短剧", "生产", str(ep))
    if not os.path.isdir(folder):
        return []
    fixed = []
    for code in codes:
        cands = [
            os.path.join(folder, f) for f in os.listdir(folder)
            if f.startswith(code) and f.endswith(".mp4")
        ]
        if not cands:
            continue
        newest = max(cands, key=os.path.getmtime)
        dst = os.path.join(folder, code + ".mp4")
        if os.path.abspath(newest) == os.path.abspath(dst):
            continue
        shutil.copy2(newest, dst)
        # 复制会抹掉上一版的响度对齐与角标，标记文件也要一起失效，
        # 否则后面的 stamp() 会因 marker 存在而跳过，留下"有标记没角标"的成片。
        marker = os.path.join(folder, "." + os.path.basename(dst) + ".brand")
        if os.path.isfile(marker):
            os.remove(marker)
        fixed.append(dst)
    return fixed


def enqueue(project_id, kind, shot_code=None, seed=None, episode_no=None, layout=None,
            run_id=None, candidate=False):
    project = _project(project_id)
    if kind == "asset":
        # 资产图与镜头无关（素材是项目级、跨集复用），先分流，不参与镜头筛选
        return _enqueue_asset(project, shot_code, seed, layout, run_id=run_id)
    shots = _shots(project_id)
    if episode_no:
        shots = [s for s in shots if int(s.get("episode_no") or 0) == int(episode_no)]
    if not shots:
        raise GateError("项目还没有镜头" if not episode_no else f"第 {episode_no} 集没有镜头")

    if kind == "preview":
        if not shot_code:
            raise GateError("预览任务需要 shot_code")
        shot = next((s for s in shots if s["code"] == shot_code), None)
        if not shot:
            raise GateError("镜头不存在: " + shot_code)
        api = compiler.compile_preview(project, shot, seed=project.get("seed"))
        params = {"shot_code": shot_code}
    elif kind == "preencode":
        approved = [s for s in shots if s["preview_status"] == "approved"]
        if shot_code:
            approved = [s for s in approved if s["code"] == shot_code]
            if not approved:
                raise GateError("镜头不存在或未通过预览闸门: " + shot_code)
        if not approved:
            raise GateError("没有已通过预览的镜头，生产任务被闸门拦截")
        api = compiler.compile_preencode(project, approved)
        params = {"shots": [s["code"] for s in approved]}
    elif kind == "render":
        # 生产档单次直出：不走 .pt 缓存，一镜一图一提交。
        # 历史结论（18.7.3「.pt 只存参考图、无文本 token」）已被 18.7.7 推翻：
        # 真因是 easy promptLine 把提示词按行拆成 6 段，保存端逐项覆盖只留最后一行。
        # 模板与保存端已修，19.2.1 完整链路验收通过（画面正确、SSIM 0.688）。
        # 仍走直出的原因是产品决策：batch 配方未对齐直出、单镜采样 182s 加排队无产能收益；
        # 是否打开 ALLOW_BATCH 见 R1，批量任务本身由 config.ALLOW_BATCH 门禁阻断。
        if not shot_code:
            raise GateError("直出任务需要 shot_code")
        shot = next((s for s in shots if s["code"] == shot_code), None)
        if not shot:
            raise GateError("镜头不存在: " + shot_code)
        ep = project.get("episode") or project["id"]
        api = compiler.compile_preview(
            project, shot,
            seed=seed if seed is not None else project.get("seed"),
            width=config.PROD_W, height=config.PROD_H,
            prefix=f"短剧/生产/{ep}/{shot_code}",
            direct=True,
        )
        params = {"shot_code": shot_code}
    elif kind == "firstframe":
        # 首帧图与视频任务共用一条串行队列：同一张卡上先出静帧再接视频，
        # 省掉两套并发控制。这里只算工作流，收图与落库在 _finalize_success。
        if not shot_code:
            raise GateError("首帧任务需要 shot_code")
        shot = next((s for s in shots if s["code"] == shot_code), None)
        if not shot:
            raise GateError("镜头不存在: " + shot_code)
        # 镜头连贯：项目开关打开时，把上一镜尾帧作为最后一张参考图。
        # 抽帧失败不影响出片，只是这一镜退回普通首帧。
        tail = None
        if continuity.enabled(project["id"]):
            tail = continuity.tail_ref(project, shot)
        api = firstframe.compile(project, shot, seed=seed, tail_ref=tail)
        params = {"shot_code": shot_code}
        if tail:
            p = continuity.plan(project, shot)
            params["continuity_from"] = p.get("from")
        if candidate:
            params["candidate"] = True      # 出图落候选，等人工采用（不覆盖正式首帧）
    elif kind == "batch":
        if not config.ALLOW_BATCH:
            raise GateError(
                "批量出片已停用：18.7.7 修好了 conditioning 拆段问题，画面已恢复提示词语义，"
                "但采样配方与直出未对齐且耗时无优势。请用单镜生产，详见程序开发文档 18.7.7。"
            )
        ready = db.one(
            "SELECT * FROM tasks WHERE project_id=? AND kind='preencode' AND status='success' ORDER BY updated_at DESC LIMIT 1",
            (project_id,),
        )
        if not ready:
            raise GateError("尚无成功的预编码任务，批量出片被闸门拦截")
        targets = shots
        if shot_code:
            encoded = (json.loads(ready.get("params_json") or "{}").get("params", {}).get("shots") or [])
            if shot_code not in encoded:
                raise GateError("镜头尚未成功预编码: " + shot_code)
            targets = [s for s in shots if s["code"] == shot_code]
            if not targets:
                raise GateError("镜头不存在: " + shot_code)
        api = compiler.compile_batch(project, targets)
        params = {"shots": [s["code"] for s in targets]}
    else:
        raise GateError("未知任务类型: " + str(kind))

    if episode_no:
        params["episode_no"] = int(episode_no)
    return _submit(project, kind, api, params, shot_code, run_id=run_id)


def _enqueue_asset(project, code, seed, layout=None, run_id=None):
    """资产图：按 asset_code（或 id）出一张锚图。

    走同一条串行队列，理由与首帧一致：一张卡上串着跑，省掉两套并发控制；
    资产图还天然排在整批镜头之前（建项目后先立设定），顺序正好合理。
    """
    if not code:
        raise GateError("资产图任务需要 asset_code")
    asset = db.one(
        "SELECT * FROM assets WHERE project_id=? AND (code=? OR id=?)",
        (project["id"], code, code),
    )
    if not asset:
        raise GateError("素材不存在: " + str(code))
    api = assetimage.compile(project, asset, seed=seed, layout=layout)
    key = asset.get("code") or asset["id"]
    params = {"asset_id": asset["id"], "asset_code": key, "shot_code": key,
              "kind": asset.get("kind"), "layout": api["_sd_studio"].get("layout")}
    return _submit(project, "asset", api, params, None, run_id=run_id)


def _submit(project, kind, api, params, shot_code=None, run_id=None):
    """校验工作流 → 归档旧产物 → 落任务行 → 返回整行。三种任务共用。"""
    oi = comfy.object_info()
    ok, errors = compiler.validate_prompt(api, oi)
    if not ok:
        raise GateError("工作流校验失败: " + "; ".join(errors[:5]))

    codes = params.get("shots") or ([params["shot_code"]] if params.get("shot_code") else [])
    # 候选模式：出图先落候选目录，绝不能把当前正式首帧挪走
    archived = archive_stale(project, codes, kind,
                             skip=bool(params.get("candidate")))

    task_id = db.new_id("task")
    cost = len(api["prompt"]) * 0.01
    db.execute(
        """INSERT INTO tasks(id,project_id,kind,stage,shot_code,status,params_json,cost_units,
           created_at,updated_at,run_id)
           VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
        (
            task_id, project["id"], kind, kind, shot_code, "queued",
            json.dumps({"api": api, "params": params}, ensure_ascii=False),
            cost, db.now(), db.now(), run_id,
        ),
    )
    db.audit("task_enqueued", project["id"], task_id,
             {"kind": kind, "params": params, "archived": len(archived),
              "run": run_id})
    return db.one("SELECT * FROM tasks WHERE id=?", (task_id,))


def _update(task_id, **fields):
    if not fields:
        return
    sets = ",".join(f"{k}=?" for k in fields)
    db.execute(
        f"UPDATE tasks SET {sets},updated_at=? WHERE id=?",
        tuple(fields.values()) + (db.now(), task_id),
    )


def _mark_shots(task, status_field, value):
    params = json.loads(task.get("params_json") or "{}").get("params", {})
    codes = params.get("shots") or ([params["shot_code"]] if params.get("shot_code") else [])
    for code in codes:
        db.execute(
            f"UPDATE shots SET {status_field}=?,updated_at=? WHERE project_id=? AND code=?",
            (value, db.now(), task["project_id"], code),
        )


def _preencode_stale(task, codes):
    """预编码后核对 .pt 是否真的被重写。

    H3SaveConditioning 旧版对同名文件直接 return（日志 SKIP (already cached)），
    于是改了参考图，.pt 仍是上一版，batch 出来的片子与上次逐字节相同。
    archive_stale 已在提交前把同名 .pt 挪走，这里再做一道校验：
    文件在、但 mtime 早于任务创建时间 → 判定没重写。

    注意这道校验只管"文件有没有被写"，管不了内容。18.7.7 / 19.2.1 已查明
    内容问题出在提示词节点拆段（easy promptLine），模板与保存端均已修复；
    这里仍保留 mtime 校验，防止同名 SKIP 导致改了提示词却复用旧缓存。

    返回 (blocked, missing)：blocked 会让任务失败（旧条件被复用最危险）；
    missing 只记警告——节点没写过文件时 batch 侧会以 FileNotFoundError 报出来，
    而且打桩测试不产生真实 .pt。
    """
    cache_dir = os.path.join(config.COMFY_OUTPUT, "h3_cond_cache")
    started = (task.get("created_at") or "")[:19]
    blocked, missing = [], []
    for code in codes:
        path = os.path.join(cache_dir, code + ".pt")
        if not os.path.isfile(path):
            missing.append(code)
            continue
        if started:
            mtime = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(path)))
            if mtime < started:
                blocked.append(f"{code}（未重写，mtime={mtime} 早于提交 {started}）")
    return blocked, missing


def _stamp_hash(task, codes, kind):
    """给成片盖内容指纹，一键直出据此判断"这镜还要不要重跑"。

    出片期间剧本被改过就不盖章（成片代表的是旧内容，盖了以后会漏跑），
    留空即可让下一次一键把它重跑掉。
    """
    field = {"preview": "preview_hash", "render": "render_hash",
             "batch": "render_hash", "firstframe": "firstframe_hash"}.get(kind)
    if not field:
        return []
    stamped = []
    for code in codes:
        s = db.one("SELECT * FROM shots WHERE project_id=? AND code=?",
                   (task["project_id"], code))
        if not s:
            continue
        if (s.get("updated_at") or "") > (task.get("created_at") or ""):
            db.audit("hash_skipped", task["project_id"], task["id"],
                     {"shot": code, "why": "出片期间被编辑"})
            continue
        db.execute(f"UPDATE shots SET {field}=? WHERE id=?",
                   (s.get("content_hash") or "", s["id"]))
        stamped.append(code)
    return stamped


def _finalize_success(task, prompt_id, outputs):
    # 必须先盖章再改 shots：下面的状态更新会把 updated_at 推到"现在"，
    # 盖章逻辑用它判断"出片期间有没有被改过"，顺序反了就永远盖不上。
    _params = json.loads(task.get("params_json") or "{}").get("params", {})
    _codes = _params.get("shots") or ([_params["shot_code"]] if _params.get("shot_code") else [])
    _stamp_hash(task, _codes, task["kind"])
    _update(
        task["id"], status="success",
        outputs_json=json.dumps(outputs, ensure_ascii=False),
    )
    if task["kind"] == "preview":
        params = json.loads(task.get("params_json") or "{}").get("params", {})
        code = params.get("shot_code")
        if code:
            db.execute(
                """UPDATE shots SET preview_status=CASE WHEN preview_status='approved'
                   THEN 'approved' ELSE 'previewed' END, updated_at=?
                   WHERE project_id=? AND code=?""",
                (db.now(), task["project_id"], code),
            )
    elif task["kind"] == "firstframe":
        # 首帧只登记到 shots.first_frame，不动 preview/production 状态：
        # 它是审片与图生视频的素材，不是出片凭证。
        params = json.loads(task.get("params_json") or "{}").get("params", {})
        code = params.get("shot_code")
        project = _project(task["project_id"])
        if params.get("candidate"):
            # 候选模式：只落候选 + 登记，不覆盖 shots.first_frame（等人工采用）
            row = firstframe.collect_candidate(project, code, task["id"]) if code else None
            if row:
                db.audit("firstframe_candidate", task["project_id"], task["id"],
                         {"shot": code, "file": row["path"]})
            else:
                db.audit("firstframe_missing", task["project_id"], task["id"],
                         {"shot": code, "outputs": list(outputs)[:3]})
        else:
            rel = firstframe.collect(project, code) if code else None
            if rel:
                firstframe.save(task["project_id"], code, rel)
                db.audit("firstframe_saved", task["project_id"], task["id"],
                         {"shot": code, "file": rel})
            else:
                db.audit("firstframe_missing", task["project_id"], task["id"],
                         {"shot": code, "outputs": list(outputs)[:3]})
    elif task["kind"] == "asset":
        # 资产图落到 assets.filename，下游（参考槽 / 首帧 / 视频）立刻可用；
        # 但不自动写镜头槽——绑哪一镜、放 A 还是 B 是「绑参考」那一步的决策。
        params = json.loads(task.get("params_json") or "{}").get("params", {})
        aid = params.get("asset_id")
        project = _project(task["project_id"])
        asset = db.one("SELECT * FROM assets WHERE id=?", (aid,))
        if asset:
            rel, meta = assetimage.collect(project, asset)
            if rel:
                assetimage.save(aid, rel, meta)
                # 图出来了，按已有绑定回填槽：绑定在导入时就有了，图是后来补的，
                # 不回填的话「补齐缺图」补完等于白补（人工锁定的槽会跳过）
                try:
                    refill = binder.refill_asset(aid)
                except Exception as exc:  # 回填失败不影响图本身落库
                    refill = {"ok": False, "error": str(exc)}
                db.audit("asset_image_saved", task["project_id"], task["id"],
                         {"asset": asset.get("name"), "code": params.get("asset_code"),
                          "file": rel, "bytes": meta.get("bytes"),
                          "refilled": refill.get("filled")})
            else:
                db.audit("asset_image_missing", task["project_id"], task["id"],
                         {"asset": asset.get("name"), "outputs": list(outputs)[:3]})
    else:
        field, value = {
            "preencode": ("production_status", "encoded"),
            "batch": ("production_status", "rendered"),
            "render": ("production_status", "rendered"),
        }[task["kind"]]
        _mark_shots(task, field, value)
        p = json.loads(task.get("params_json") or "{}").get("params", {})
        codes = p.get("shots") or ([p["shot_code"]] if p.get("shot_code") else [])
        project = _project(task["project_id"])
        blocked, missing = (
            _preencode_stale(task, codes) if task["kind"] == "preencode" else ([], [])
        )
        if blocked:
            # 宁可报错也不要让 batch 拿着旧条件出片
            _update(
                task["id"], status="failed",
                error=".pt 未重写（H3SaveConditioning 同名跳过）：" + "；".join(blocked)
                      + "。请重启 ComfyUI 使 overwrite 参数生效后重试。",
            )
            db.audit("preencode_stale", task["project_id"], task["id"], {"shots": blocked})
            return
        if missing:
            db.audit("preencode_missing_pt", task["project_id"], task["id"], {"shots": missing})
        stabilize(project, codes, task["kind"])
        # FR-6.2：出片后立刻逐镜对齐到 -18 LUFS / TP <= -1 dBTP。
        # 只对稳定副本 <code>.mp4 动手：导出、质检抽帧、界面预览都走这个文件，
        # ComfyUI 带序号的原片保留不动，便于回溯。
        if task["kind"] in ("render", "batch") and not os.environ.get("SD_STUDIO_SKIP_AUDIO_ALIGN"):
            from . import audio
            ep = project.get("episode") or project["id"]
            folder = os.path.join(config.COMFY_OUTPUT, "短剧", "生产", str(ep))
            aligned = []
            for code in codes:
                stable = os.path.join(folder, code + ".mp4")
                if not os.path.isfile(stable):
                    continue
                r = audio.align(stable, code, project_id=task["project_id"], task_id=task["id"])
                if r.get("status") == "aligned":
                    aligned.append({"shot": code, "note": r.get("note")})
                elif r.get("error"):
                    db.audit("audio_align_error", task["project_id"], task["id"],
                             {"shot": code, "error": r["error"]})
                # FR-11.1：显式 AI 标识烧进画面（音频 copy，不影响上面的响度对齐）
                if not os.environ.get("SD_STUDIO_SKIP_BRANDING"):
                    from . import branding
                    b = branding.stamp(stable, code, project_id=task["project_id"],
                                       task_id=task["id"])
                    if b.get("error"):
                        db.audit("branding_error", task["project_id"], task["id"],
                                 {"shot": code, "error": b["error"]})
            if aligned:
                db.audit("audio_aligned_batch", task["project_id"], task["id"], {"shots": aligned})
    db.audit("task_success", task["project_id"], task["id"], {
        "prompt_id": prompt_id, "outputs": list(outputs)[:5]
    })


def _fail(task, msg):
    _update(task["id"], status="failed", error=msg[:2000])
    db.audit("task_failed", task["project_id"], task["id"], msg[:500])


def _wait(task, prompt_id):
    """等一个已提交的任务出结果；提交与等待拆开，重启后可以重新挂上。

    两处"别傻等"的保护：
    - ComfyUI 进程没了/卡死：连续三次查询失败后探活一次，确认挂了就调用看护模块
      重启，并把同一个工作流重新投一遍（ComfyUI 重启会丢队列，prompt_id 作废）；
    - 队列里查不到、历史里也没有：提交 25s 后还这样，连续 4 次就判定队列被重置，
      立刻失败交给上层重排——否则要干等 TASK_TIMEOUT（6 小时）。
    """
    start = time.time()
    bad = 0        # 连续查询失败
    lost = 0       # 连续"既不在队列、也没有历史"
    restarts = 0   # 本任务期间重启 ComfyUI 的次数
    while not _stop.is_set():
        cur = db.one("SELECT status FROM tasks WHERE id=?", (task["id"],))
        if cur and cur["status"] == "cancelled":
            # 排队中的直接删掉，只在真的跑到我们头上时才中断，避免误杀别人的任务
            how = comfy.cancel(prompt_id)
            db.audit("task_cancelled", task["project_id"], task["id"],
                     {"prompt_id": prompt_id, "how": how})
            return
        if time.time() - start > config.TASK_TIMEOUT:
            _update(task["id"], status="failed", error="轮询超时")
            return
        done, state, outputs, err = comfy.history_status(prompt_id)
        if done:
            if state == "success":
                _finalize_success(task, prompt_id, outputs)
                return
            # FR-9.3：瞬时失败自动重投 <= MAX_RETRY，每次留 failed_stages。
            # 非瞬时失败（提示词/节点报错）不重投，重试只会重复同一个错误。
            used = gate.attempts(task["id"])
            retried = False
            if gate.retryable(err) and used < config.MAX_RETRY:
                try:
                    api = json.loads(task["params_json"])["api"]
                    again = comfy.submit(api, client_id="sd_studio_" + task["id"])
                    prompt_id = again["prompt_id"]
                    gate.record_failure(task, err, used + 1)
                    _update(task["id"], prompt_id=prompt_id)
                    db.audit("task_retried", task["project_id"], task["id"],
                             {"attempt": used + 1, "prompt_id": prompt_id})
                    retried = True
                except Exception as e:
                    err = (err or "") + "；重试提交失败：" + str(e)
            if not retried:
                gate.record_failure(task, err or state, used + 1)
                _update(task["id"], status="failed", error=err[:2000] or state)
                db.audit("task_failed", task["project_id"], task["id"], err[:500])
                return
        elif state == "query_error":
            bad += 1
            if bad >= 3:
                bad = 0
                if comfy.health().get("ok"):
                    # 服务活着，只是这几次查询没通：继续等，别误杀
                    time.sleep(config.POLL_INTERVAL)
                    continue
                if restarts >= 3:
                    _fail(task, "ComfyUI 反复无响应，已重启 %d 次仍未恢复" % restarts)
                    return
                res = comfy_launch.ensure("任务等待中 ComfyUI 无响应")
                db.audit("comfy_restart", task["project_id"], task["id"],
                         {"action": res.get("action"), "waited": res.get("waited"),
                          "ok": res.get("ok"), "error": (res.get("error") or "")[:300]})
                if not res.get("ok"):
                    _fail(task, "ComfyUI 无响应，自动重启失败："
                                + (res.get("error") or res.get("action") or "未知原因"))
                    return
                # 重启后 ComfyUI 队列清空，原 prompt 已经不存在，必须重投同一份工作流
                try:
                    api = json.loads(task["params_json"])["api"]
                    again = comfy.submit(api, client_id="sd_studio_" + task["id"])
                    prompt_id = again["prompt_id"]
                    restarts += 1
                    gate.record_failure(task, "ComfyUI 重启后重投", gate.attempts(task["id"]) + 1)
                    _update(task["id"], prompt_id=prompt_id)
                    db.audit("task_resubmitted", task["project_id"], task["id"],
                             {"prompt_id": prompt_id, "restart": restarts})
                    start, lost = time.time(), 0
                except Exception as e:
                    _fail(task, "ComfyUI 重启后重投失败：" + str(e))
                    return
                continue
        else:
            bad = 0
            # 提交后 prompt 必须出现在 /queue 里；25s 宽限后还查不到，连续 4 次
            # （约 20s）判定 ComfyUI 队列被重置。返回 False 才作数，网络问题返回 None 不算。
            if time.time() - start > 25:
                inq = _in_queue(prompt_id)
                if inq is False:
                    lost += 1
                    if lost >= 4:
                        _fail(task, "任务已不在 ComfyUI 队列（ComfyUI 可能重启过），需要重跑")
                        return
                else:
                    lost = 0
        time.sleep(config.POLL_INTERVAL)


def _process(task):
    payload = json.loads(task["params_json"])
    api = payload["api"]
    _update(task["id"], status="running")
    db.audit("task_submit", task["project_id"], task["id"], {
        "kind": task["kind"], "nodes": len(api["prompt"])
    })
    try:
        submitted = comfy.submit(api, client_id="sd_studio_" + task["id"])
    except Exception as e:
        _update(task["id"], status="failed", error=str(e)[:2000])
        db.audit("task_failed", task["project_id"], task["id"], str(e)[:500])
        return

    prompt_id = submitted["prompt_id"]
    _update(task["id"], prompt_id=prompt_id)
    _wait(task, prompt_id)


def _in_queue(prompt_id):
    """prompt 是否还在 ComfyUI 的跑/等队列里；查不到返回 None（网络问题）。"""
    if not prompt_id:
        return False
    try:
        q = comfy.queue()
    except Exception:
        return None
    for key in ("queue_running", "queue_pending"):
        for it in q.get(key) or []:
            if isinstance(it, (list, tuple)) and len(it) > 1 and it[1] == prompt_id:
                return True
    return False


def recover():
    """进程重启后收拾遗留的 running 任务：能接上的重新等待，接不上的标失败。"""
    rows = db.rows("SELECT * FROM tasks WHERE status='running'")
    for t in rows:
        pid = t.get("prompt_id")
        if not pid:
            _update(t["id"], status="queued")
            db.audit("task_requeued", t["project_id"], t["id"], "重启时尚未提交")
            continue
        done, state, outputs, err = comfy.history_status(pid)
        if done:
            if state == "success":
                _finalize_success(t, pid, outputs)
            else:
                gate.record_failure(t, err or state, gate.attempts(t["id"]) + 1)
                _update(t["id"], status="failed", error=(err or state)[:2000])
            continue
        inq = _in_queue(pid)
        if inq:
            threading.Thread(target=_wait, args=(t, pid),
                             name="resume-" + t["id"], daemon=True).start()
            db.audit("task_resumed", t["project_id"], t["id"], pid)
        elif inq is False:
            _update(t["id"], status="failed", error="重启后 ComfyUI 队列与历史都没有该任务")
            db.audit("task_lost", t["project_id"], t["id"], pid)


def _loop():
    while not _stop.is_set():
        try:
            task = db.one(
                "SELECT * FROM tasks WHERE status='queued' ORDER BY created_at LIMIT 1"
            )
            if not task:
                time.sleep(1)
                continue
            with BUSY:
                # 跨进程 GPU 互斥：默认 SD_STUDIO_GPU_LOCK=0 时是空上下文，
                # 单进程内仍有 BUSY 串行；开启后才防别的进程同时喂 ComfyUI。
                with gpulock.hold("%s %s" % (task["kind"], task.get("shot_code") or ""),
                                  log=lambda m: db.audit("gpu_wait", detail=m)):
                    _process(task)
        except Exception as e:
            try:
                db.audit("worker_error", detail=str(e)[:1000])
            except Exception:
                pass   # 测试切换 DB 路径时不要因为写审计失败把线程打死
            time.sleep(2)


def start():
    global _thread
    if _thread and _thread.is_alive():
        return
    _stop.clear()
    threading.Thread(target=recover, name="sd-studio-recover", daemon=True).start()
    _thread = threading.Thread(target=_loop, name="sd-studio-worker", daemon=True)
    _thread.start()


def stop():
    _stop.set()
