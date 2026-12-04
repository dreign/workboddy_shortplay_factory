"""短剧产线控制台 · HTTP 路由处理（RouteMixin）.

保留原 app.py 的路由顺序与全部行为，仅做代码物理分层：
Handler 继承本 mixin，app.py 只留服务骨架与启动逻辑。
"""
from __future__ import annotations

import hashlib
import json
import mimetypes
import os
import re

from . import (  # noqa: E402
    assetimage, autocheck, badframe, binder, comfy, comfy_launch, compiler, config,
    cropcontract, db, continuity, dub, era_lock, exporter, firstframe, gate, gpulock,
    groupcast, guide, lookdev, media, native_audio, pacing, promptlint, qa, queueview,
    refcheck, review, scriptcheck, shotduration, specaudit, storyboard, supervisor,
    tree, tts, voice, worker,
)


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


class RouteMixin:
    """HTTP 路由处理；方法体与重构前完全一致，由 app.Handler 混入。"""

    def _get(self, path, q):
        if path == "/":
            return self._static("index.html")
        if path.startswith("/static/"):
            return self._static(path[len("/static/"):])
        if path == "/api/file":
            full = media.resolve(q.get("p", ""))
            if not full:
                return self._err(404, "文件不存在")
            return media.serve(self, full, self.headers.get("Range"))
        if path == "/api/thumb":
            full = media.resolve(q.get("p", ""))
            if not full:
                return self._err(404, "文件不存在")
            if full.lower().endswith((".mp4", ".webm", ".mov")):
                img = media.thumb(full)
                if not img:
                    return self._err(404, "缩略图生成失败")
                return media.serve(self, img)
            return media.serve(self, full)
        if path == "/api/tree":
            t = tree.build(q.get("project_id", ""))
            if not t:
                return self._err(404, "项目不存在")
            return self._json(200, t)
        if path == "/api/episodes":
            pid = q.get("project_id", "")
            return self._json(200, tree.episodes(pid))
        if path == "/api/library":
            pid = q.get("project_id", "")
            return self._json(200, tree.library(pid, q.get("kind") or None))
        if path.startswith("/api/shots/") and path.endswith("/assets"):
            sid = path.strip("/").split("/")[2]
            return self._json(200, tree.shot_assets(sid))
        if path == "/api/overview":
            ov = media.overview(q.get("project_id", ""))
            if not ov:
                return self._err(404, "项目不存在")
            return self._json(200, ov)
        if path == "/api/script":
            doc = scriptcheck.document(q.get("project_id", ""), q.get("episode_no"))
            if not doc:
                return self._err(404, "项目不存在")
            return self._json(200, doc)
        if path == "/api/scriptcheck":
            rep = scriptcheck.run(q.get("project_id", ""), q.get("episode_no"))
            if not rep:
                return self._err(404, "项目不存在")
            return self._json(200, rep)
        if path == "/api/qa/frame":
            name = os.path.basename(q.get("name", ""))
            full = os.path.join(config.DATA, "qa_frames", name)
            if not name or not os.path.isfile(full):
                return self._err(404, "抽帧不存在")
            return media.serve(self, full)
        if path == "/api/queue/tasks":
            # 左下角队列面板：所有提交给 ComfyUI 的任务 + ComfyUI 全局队列计数
            try:
                limit = int(q.get("limit") or 12)
            except (TypeError, ValueError):
                limit = 12
            return self._json(200, {"ok": True,
                                    **queueview.snapshot(limit, q.get("project_id") or None)})
        if path == "/api/health":
            h = comfy.health()
            try:
                h["nodes"] = len(comfy.object_info())
            except Exception as e:
                h["nodes"] = 0
                h["object_info_error"] = str(e)
            h["templates"] = sorted(
                f[:-9] for f in os.listdir(config.TEMPLATES) if f.endswith(".api.json")
            )
            # 首帧工作流是代码里搭的（Qwen-Image-2.1 的节点组合），不在 templates 目录
            h["firstframe"] = {
                "model": "Qwen-Image-2.1 Turbo",
                "unet": config.FIRSTFRAME_UNET,
                "clip": config.FIRSTFRAME_CLIP,
                "vae": config.FIRSTFRAME_VAE,
                "size": f"{config.FIRSTFRAME_W}x{config.FIRSTFRAME_H}",
                "steps": 8,
                "scene_ref": config.FIRSTFRAME_USE_SCENE,
            }
            h["worker_alive"] = bool(
                worker._thread and worker._thread.is_alive()
            )
            h["gpu_lock"] = gpulock.status()
            # 一键直出：看护线程与 ComfyUI 重启状态
            try:
                act = supervisor.active(q.get("project_id") or "")
            except Exception:
                act = None
            h["watchdog"] = comfy_launch.status()
            h["queue"] = comfy.queue_info()
            h["supervisor_alive"] = bool(
                supervisor._thread and supervisor._thread.is_alive()
            )
            h["run"] = supervisor.payload(act) if act else None
            # 资产图与首帧共用同一套权重，只是分辨率按类型分开
            h["assetimage"] = {
                "model": "Qwen-Image-2.1 Turbo",
                "unet": config.FIRSTFRAME_UNET,
                "sizes": {k: f"{w}x{h}" for k, (w, h) in assetimage.SIZES.items()},
                "steps": 8,
            }
            return self._json(200 if h["ok"] else 503, h)
        if path == "/api/projects":
            return self._json(200, db.rows("SELECT * FROM projects ORDER BY created_at"))
        if path == "/api/runs":
            pid = q.get("project_id", "")
            if not pid:
                return self._json(200, [])
            return self._json(200, [supervisor.payload(r)
                                    for r in supervisor.recent(pid, q.get("limit") or 5)])
        if path == "/api/runs/active":
            pid = q.get("project_id", "")
            run = supervisor.active(pid)
            if not run:
                # 没有在跑的就把最近一条带上，页面刷新后还能看到上次的结论
                rows = supervisor.recent(pid, 1) if pid else []
                run = rows[0] if rows else None
            return self._json(200, {"ok": True, "run": supervisor.payload(run) if run else None})
        if path.startswith("/api/runs/"):
            rid = path.rsplit("/", 1)[-1]
            run = db.one("SELECT * FROM runs WHERE id=?", (rid,))
            if not run:
                return self._err(404, "流水线不存在")
            return self._json(200, {"ok": True, "run": supervisor.payload(run)})
        if path.startswith("/api/projects/") and path.endswith("/runplan"):
            # 只算不跑：这回一键会动多少张素材、多少镜、多少已是最新、预计多久
            pid = path.strip("/").split("/")[2]
            try:
                res = supervisor.plan_summary(
                    pid, q.get("mode") or "preview",
                    episode_no=q.get("episode_no") or None)
            except supervisor.RunError as e:
                return self._err(409, e)
            return self._json(200, {"ok": True, **res})
        if path.startswith("/api/projects/") and path.endswith("/review"):
            pid = path.strip("/").split("/")[2]
            ep = q.get("episode_no") or None
            try:
                res = review.summary(pid, int(ep) if ep else None)
            except review.ReviewError as e:
                return self._err(404, e)
            return self._json(200, {"ok": True, **res})
        if path.startswith("/api/projects/") and path.endswith("/native-audio"):
            pid = path.strip("/").split("/")[2]
            cfg = native_audio.load(pid)
            return self._json(200, {
                "ok": True, "config": cfg,
                "pace": native_audio.pace_of(pid), "speakers": native_audio.speakers_of(pid),
                "presets": native_audio.PACE_PRESETS,
                "speech": {"cps": native_audio.pace_of(pid).get("cps"),
                           "cue_chars": compiler.cue_chars(native_audio.pace_of(pid).get("cps"))},
            })
        if path.startswith("/api/projects/") and "/voices" in path:
            # 角色音色库：列出现有音色 + 就绪情况
            parts = path.strip("/").split("/")
            pid = parts[2]
            if parts[4:] == ["voices"]:
                return self._json(200, {
                    "ok": True, "voices": voice.list_of(pid),
                    "summary": voice.summary(pid),
                    "default_instruction": voice.DEFAULT_INSTRUCTION,
                })
        if path.startswith("/api/projects/") and path.endswith("/dub/plan"):
            # 配音预检：多少镜有台词、哪些角色缺参考音、预计时长
            pid = path.strip("/").split("/")[2]
            ep = q.get("episode_no") or None
            return self._json(200, {"ok": True, **dub.plan(pid, int(ep) if ep else None)})
        if path.startswith("/api/projects/") and path.endswith("/dub/status"):
            pid = path.strip("/").split("/")[2]
            return self._json(200, {"ok": True, "job": dub.job_status(pid),
                                    "voices": voice.summary(pid)})
        if path.startswith("/api/projects/") and path.endswith("/framecands"):
            # 首帧候选列表（新→旧）；?shot_code=E01_S01 只看某一镜
            pid = path.strip("/").split("/")[2]
            return self._json(200, {"ok": True,
                                    "candidates": firstframe.candidates(pid, q.get("shot_code"))})
        if path.startswith("/api/projects/") and path.endswith("/lock"):
            # 时代锁定：读配置 + 拼好的中英提示词前缀 + 每镜越界词
            pid = path.strip("/").split("/")[2]
            ep = q.get("episode_no") or None
            L, src = era_lock.resolved(pid, ep)
            shots = db.rows("SELECT code,body,dialogue,scene,episode_no FROM shots "
                            "WHERE project_id=? ORDER BY code", (pid,))
            bad = {}
            for s in shots:
                text = " ".join(str(s.get(k) or "") for k in ("body", "dialogue", "scene"))
                if ep and int(s.get("episode_no") or 0) != int(ep):
                    continue
                h = era_lock.hits(pid, text, s.get("episode_no"))
                if h:
                    bad[s["code"]] = h
            return self._json(200, {
                "ok": True, "lock": L, "source": src,
                "episode_no": int(ep) if ep else None,
                "summary": era_lock.summary(pid, ep),
                "project_lock": era_lock.load(pid),
                "episodes": era_lock.episodes(pid),
                "presets": era_lock.presets(),
                "prefix_zh": era_lock.prefix_zh(pid, ep),
                "prefix_en": era_lock.prefix_en(pid, ep),
                "hits": bad,
            })
        if path.startswith("/api/projects/") and path.endswith("/lookdev"):
            # 造型/打光：项目级预设 + 中英提示词预览 + 候选清单
            pid = path.strip("/").split("/")[2]
            return self._json(200, {
                "ok": True, "config": lookdev.load(pid), "summary": lookdev.summary(pid),
                "presets": lookdev.presets(), "prefix_zh": lookdev.prefix_zh(pid),
                "prefix_en": lookdev.prefix_en(pid),
            })
        if path.startswith("/api/projects/") and path.endswith("/shots/retime"):
            # 时长分布 + 按 H3 口径的预览（dry_run，不写库）
            pid = path.strip("/").split("/")[2]
            try:
                res = shotduration.retime(
                    pid, q.get("episode_no") or None, q.get("shot_codes") or None,
                    dry_run=True, min_sec=q.get("min") or None, max_sec=q.get("max") or None)
            except ValueError as e:
                return self._err(400, e)
            return self._json(200, {"ok": True, **res, "current": shotduration.summary(pid)})
        if path.startswith("/api/projects/") and path.endswith("/pacing"):
            # 整集节奏体检（只读）：单镜多长、几个镜、台词密度、开场有没有钩子
            pid = path.strip("/").split("/")[2]
            ep = q.get("episode_no") or None
            try:
                res = pacing.report(pid, int(ep) if ep else None, q.get("preset") or None)
            except pacing.PacingError as e:
                return self._err(404, e)
            return self._json(200, res)
        if path.startswith("/api/projects/") and path.endswith("/promptlint"):
            # H3 提示词体检（只读）：标签、台词纯度、台词覆盖、音场与时长
            pid = path.strip("/").split("/")[2]
            ep = q.get("episode_no") or None
            try:
                res = promptlint.audit_project(pid, int(ep) if ep else None)
            except ValueError:
                return self._err(400, "episode_no 必须是数字")
            if res.get("error"):
                return self._err(404, res["error"])
            return self._json(200, {"ok": True, **res})
        if path.startswith("/api/projects/") and path.endswith("/continuity"):
            pid = path.strip("/").split("/")[2]
            if not db.one("SELECT id FROM projects WHERE id=?", (pid,)):
                return self._err(404, "项目不存在")
            cfg = continuity.load(pid)
            shots = db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (pid,))
            return self._json(200, {"ok": True, "config": cfg,
                                    "shots": continuity.plans(
                                        db.one("SELECT * FROM projects WHERE id=?", (pid,)),
                                        shots, cfg)})
        # ---- 只读审计分册（移植豆包第二轮）：全部不写库、不排队、不拦截 ----
        # 注意：必须排在通用 /api/projects/<id> 分支之前，否则会被它吞掉。
        if path.startswith("/api/projects/") and path.endswith("/refcheck"):
            pid = path.strip("/").split("/")[2]
            try:
                return self._json(200, refcheck.audit(pid))
            except ValueError as e:
                return self._err(404, e)
        if path.startswith("/api/projects/") and path.endswith("/badframe"):
            pid = path.strip("/").split("/")[2]
            ep = q.get("episode_no") or None
            geo = str(q.get("geometry") or "") in ("1", "true", "yes")
            try:
                return self._json(200, badframe.audit(pid, int(ep) if ep else None,
                                                      geometry=geo))
            except ValueError as e:
                return self._err(404, e)
        if path.startswith("/api/projects/") and path.endswith("/groupcast"):
            pid = path.strip("/").split("/")[2]
            if not db.one("SELECT id FROM projects WHERE id=?", (pid,)):
                return self._err(404, "项目不存在")
            return self._json(200, groupcast.audit(pid))
        if path.startswith("/api/projects/") and path.endswith("/specaudit"):
            pid = path.strip("/").split("/")[2]
            try:
                return self._json(200, specaudit.audit(pid))
            except ValueError as e:
                return self._err(404, e)
        if path.startswith("/api/projects/") and path.endswith("/cropcontract"):
            pid = path.strip("/").split("/")[2]
            try:
                return self._json(200, cropcontract.audit(pid))
            except ValueError as e:
                return self._err(404, e)
        if path == "/api/gpu/lock":
            return self._json(200, gpulock.status())
        if path.startswith("/api/projects/"):
            pid = path.rsplit("/", 1)[-1]
            p = db.one("SELECT * FROM projects WHERE id=?", (pid,))
            if not p:
                return self._err(404, "项目不存在")
            return self._json(200, {
                "project": p,
                "episodes": tree.episodes(pid),
                "shots": db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (pid,)),
                "assets": db.rows("SELECT * FROM assets WHERE project_id=? ORDER BY kind, role", (pid,)),
            })
        if path == "/api/assets":
            pid = q.get("project_id", "")
            return self._json(200, db.rows("SELECT * FROM assets WHERE project_id=? ORDER BY role", (pid,)))
        if path == "/api/shots":
            pid = q.get("project_id", "")
            return self._json(200, db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (pid,)))
        if path == "/api/tasks":
            pid = q.get("project_id", "")
            return self._json(200, db.rows("SELECT * FROM tasks WHERE project_id=? ORDER BY created_at DESC", (pid,)))
        if path.startswith("/api/tasks/"):
            tid = path.rsplit("/", 1)[-1]
            t = db.one("SELECT * FROM tasks WHERE id=?", (tid,))
            return self._json(200, t) if t else self._err(404, "任务不存在")
        if path == "/api/audit":
            pid = q.get("project_id", "")
            sql = "SELECT * FROM audit" + (" WHERE project_id=?" if pid else "") + " ORDER BY id DESC LIMIT 200"
            return self._json(200, db.rows(sql, (pid,) if pid else ()))
        if path == "/api/export":
            pid = q.get("project_id", "")
            ep = q.get("episode_no")
            try:
                out = exporter.export(pid, int(ep) if ep else None)
            except gate.GateError as e:
                return self._err(409, str(e))
            return self._json(200, {
                "ok": True, "path": out,
                "filename": os.path.basename(out),
                "size": os.path.getsize(out),
            })
        if path == "/api/download":
            name = os.path.basename(q.get("name", ""))
            full = os.path.join(config.EXPORTS, name)
            if not os.path.isfile(full):
                return self._err(404, "文件不存在")
            with open(full, "rb") as f:
                data = f.read()
            return self._send(200, data, "application/zip", {
                "Content-Disposition": f'attachment; filename="{name}"'
            })
        return self._err(404, "未找到路由")

    def _static(self, name):
        name = os.path.basename(name)
        full = os.path.join(config.STATIC, name)
        if not os.path.isfile(full):
            return self._err(404, "静态文件不存在")
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        if ctype.startswith("text/") or "javascript" in ctype:
            ctype += "; charset=utf-8"
        with open(full, "rb") as f:
            return self._send(200, f.read(), ctype, {"Cache-Control": "no-store"})

    def _post_asset_image(self, path, q):
        """素材图上传：body 是原始图片字节，文件名从 ?name= 取扩展名。

        本机单用户工具，直接落盘到 ComfyUI/input/sd_studio/，LoadImage 立刻可见；
        不走 multipart，省掉标准库里没有的解析器。
        """
        aid = path.strip("/").split("/")[2]
        asset = db.one("SELECT * FROM assets WHERE id=?", (aid,))
        if not asset:
            return self._err(404, "素材不存在")
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return self._err(400, "空文件")
        if length > 32 * 1024 * 1024:
            return self._err(413, "图片超过 32MB，请先压缩")
        raw = self.rfile.read(length)
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].lower()
        ext = mimetypes.guess_extension(ctype) if ctype.startswith("image/") else ""
        if not ext:
            ext = os.path.splitext(os.path.basename(q.get("name") or ""))[1].lower()
        ext = {".jpe": ".jpg", ".jpeg": ".jpg", ".jfif": ".jpg"}.get(ext.lower(), ext.lower())
        if ext not in (".png", ".jpg", ".webp", ".gif", ".bmp"):
            return self._err(400, "只支持 png / jpg / webp / gif / bmp")
        subdir = os.path.join(config.COMFY_INPUT, "sd_studio")
        os.makedirs(subdir, exist_ok=True)
        code = re.sub(r"[^A-Za-z0-9_-]", "", asset.get("code") or "") or "asset"
        stamp = db.now().replace("-", "").replace(":", "").replace("T", "_")[:15]
        name = f"{code}_{stamp}{ext}"
        full = os.path.join(subdir, name)
        with open(full, "wb") as f:
            f.write(raw)
        digest = sha256_of(full)
        rel = "sd_studio/" + name
        old = (asset.get("filename") or "").replace("\\", "/")
        # 换图后把引用过旧文件的镜头槽一起指向新文件，避免槽里留着已失效路径
        if old and old != rel:
            for field in ("ref_a", "ref_b", "ref_scene"):
                db.execute(
                    f"UPDATE shots SET {field}=? WHERE project_id=? AND {field}=?",
                    (rel, asset["project_id"], old),
                )
        db.execute(
            "UPDATE assets SET filename=?,sha256=?,updated_at=? WHERE id=?",
            (rel, digest, db.now(), aid),
        )
        db.audit("asset_image", asset["project_id"], detail={"asset": asset["name"],
                                                            "file": rel, "bytes": len(raw)})
        return self._json(200, {
            "ok": True, "filename": rel, "bytes": len(raw), "sha256": digest,
            "asset": db.one("SELECT * FROM assets WHERE id=?", (aid,)),
        })

    def _post(self, path, q, body):
        # 群演卡（资产化）：新建/更新/删除/迁移旧 JSON。
        # 单独走这里，不走 /api/assets 通用写入——群演不占参考图槽、
        # 没有 filename/sha256，不能被当成普通素材去生成锚图。
        if path.startswith("/api/projects/") and "/groupcast/" in path \
                and path.endswith("/delete"):
            pid, name = path.strip("/").split("/")[2], body.get("name") or q.get("name")
            ok = groupcast.delete(pid, name)
            db.audit("groupcast_delete", pid, detail=name)
            return self._json(200, {"ok": True, "removed": bool(ok),
                                    "cards": groupcast.cards(pid)})
        if path.startswith("/api/projects/") and path.endswith("/groupcast/migrate"):
            pid = path.strip("/").split("/")[2]
            n = groupcast.migrate(pid)
            db.audit("groupcast_migrate", pid, detail={"imported": n})
            return self._json(200, {"ok": True, "imported": n,
                                    "cards": groupcast.cards(pid)})
        if path.startswith("/api/projects/") and path.endswith("/groupcast"):
            pid, name = path.strip("/").split("/")[2], body.get("name")
            if not db.one("SELECT id FROM projects WHERE id=?", (pid,)):
                return self._err(404, "项目不存在")
            try:
                c = groupcast.upsert(pid, name, **{k: v for k, v in body.items() if k != "name"})
            except ValueError as e:
                return self._err(400, e)
            db.audit("groupcast_upsert", pid, detail=name)
            return self._json(200, {"ok": True, "card": c,
                                    "cards": groupcast.cards(pid)})
        if path == "/api/gpu/lock/release":
            return self._json(200, {"ok": True, "removed": gpulock.force_release(),
                                    **gpulock.status()})
        if path == "/api/projects":
            pid = db.new_id("prj")
            ts = db.now()
            db.execute(
                """INSERT INTO projects(id,name,style_prefix,episode,seed,notes,created_at,updated_at)
                   VALUES(?,?,?,?,?,?,?,?)""",
                (
                    pid, body.get("name") or "未命名项目",
                    body.get("style_prefix") or config.DEFAULT_STYLE,
                    body.get("episode") or "E01",
                    int(body.get("seed") or -1), body.get("notes") or "", ts, ts,
                ),
            )
            db.audit("project_create", pid, detail=body.get("name"))
            return self._json(200, {"ok": True, "project": db.one("SELECT * FROM projects WHERE id=?", (pid,))})
        if path == "/api/episodes":
            ep = tree.new_episode(body.get("project_id"), body)
            return self._json(200, {"ok": True, "episode": ep})
        if path.startswith("/api/projects/") and path.endswith("/native-audio"):
            pid = path.strip("/").split("/")[2]
            if body.get("clear"):
                native_audio.clear(pid)
                return self._json(200, {"ok": True, "config": None})
            try:
                cfg = native_audio.save(pid, body.get("config", body),
                                        unlock=bool(body.get("unlock")))
            except ValueError as e:
                return self._err(409, e)
            db.audit("native_audio_save", pid, detail="语速/角色声音配置")
            return self._json(200, {"ok": True, "config": cfg})
        if path.startswith("/api/projects/") and path.endswith("/framecand/adopt"):
            pid = path.strip("/").split("/")[2]
            try:
                res = firstframe.adopt(pid, body.get("candidate_id") or body.get("id"))
            except ValueError as e:
                return self._err(409, e)
            return self._json(200, {"ok": True, **res})
        if path.startswith("/api/projects/") and path.endswith("/framecand/discard"):
            pid = path.strip("/").split("/")[2]
            try:
                res = firstframe.discard(pid, body.get("candidate_id") or body.get("id"))
            except ValueError as e:
                return self._err(409, e)
            return self._json(200, res)
        if path.startswith("/api/projects/") and path.endswith("/lock"):
            # 时代锁定：保存 / 清空（body.clear=True）。改完只对后续生成的提示词生效
            pid = path.strip("/").split("/")[2]
            ep = body.get("episode_no") or None
            if body.get("clear"):
                era_lock.clear(pid, ep)
                if not ep:  # 清项目默认时，连各集覆盖一起清，避免留下"看不见的覆盖"
                    for row in db.rows("SELECT no FROM episodes WHERE project_id=?", (pid,)):
                        era_lock.clear(pid, row["no"])
                return self._json(200, {"ok": True, "lock": None,
                                        "summary": era_lock.summary(pid, ep),
                                        "episodes": era_lock.episodes(pid)})
            try:
                L = era_lock.save(pid, body.get("lock", body), ep)
            except ValueError as e:
                return self._err(400, e)
            db.audit("era_lock_save", pid,
                     detail=("E%s " % ep if ep else "") + (L.get("era") or "")[:90])
            return self._json(200, {
                "ok": True, "lock": L, "episode_no": int(ep) if ep else None,
                "summary": era_lock.summary(pid, ep),
                "episodes": era_lock.episodes(pid),
                "prefix_zh": era_lock.prefix_zh(pid, ep),
                "prefix_en": era_lock.prefix_en(pid, ep),
            })
        if path.startswith("/api/projects/") and path.endswith("/lookdev"):
            # 造型/打光配置：保存 / 清空；只影响之后新生成的提示词
            pid = path.strip("/").split("/")[2]
            if body.get("clear"):
                lookdev.clear(pid)
                return self._json(200, {"ok": True, "config": None, "summary": lookdev.summary(pid)})
            try:
                cfg = lookdev.save(pid, body.get("config", body))
            except ValueError as e:
                return self._err(400, e)
            db.audit("lookdev_save", pid, detail={"angle": cfg.get("angle"), "light": cfg.get("light")})
            return self._json(200, {
                "ok": True, "config": cfg, "summary": lookdev.summary(pid),
                "prefix_zh": lookdev.prefix_zh(pid), "prefix_en": lookdev.prefix_en(pid),
            })
        # ---------- 配音：音色库 + 逐镜配音 ----------
        if path.startswith("/api/projects/") and path.endswith("/voices"):
            # 新建/更新一个音色位（参数、指令、参考文本）；参考音另走上传/设计
            pid = path.strip("/").split("/")[2]
            try:
                row = voice.upsert(pid, body.get("name"), **{
                    k: v for k, v in body.items() if k != "name"})
            except ValueError as e:
                return self._err(400, e)
            return self._json(200, {"ok": True, "voice": row,
                                    "summary": voice.summary(pid)})
        if path.startswith("/api/projects/") and "/voices/" in path:
            parts = path.strip("/").split("/")
            pid, name = parts[2], parts[5]
            act = parts[6] if len(parts) > 6 else ""
            cur = voice.get(pid, name) or voice.upsert(pid, name)
            if act == "design":
                # 声音设计：按"年龄+性别+音色"生成一条参考音（冷启动最快）
                text = (body.get("text") or "").strip() or voice.sample_line(pid, name)
                instr = (body.get("instruction") or cur.get("instruction") or "").strip() \
                    or voice.suggest_instruction(name, cur.get("design") or "")
                params = dict(voice.params_of(cur), **(body.get("params") or {}))
                seed = int(body.get("seed") or voice.seed_for(cur))
                try:
                    f = tts.design(text, instr, params, seed,
                                   prefix="配音/设计/%s/%s" % (voice.safe_name(pid),
                                                             voice.safe_name(name)))
                    if not f:
                        return self._err(502, "声音设计没有返回音频")
                    src = f
                    if body.get("isolate"):
                        src = tts.prepare_reference(pid, name, src) or src
                    row = voice.set_ref(pid, name, src, ref_text=text, instruction=instr,
                                        design=cur.get("design") or "",
                                        source="design", status="ready")
                except Exception as e:
                    return self._err(502, str(e))
                db.audit("voice_design", pid, detail={"name": name, "seed": seed})
                return self._json(200, {"ok": True, "voice": row,
                                        "summary": voice.summary(pid)})
            if act == "ref":
                # 采用一条已有音频当参考音（可先做人声分离）
                src = body.get("src") or ""
                full = media.resolve(src) if src else None
                if not full:
                    return self._err(400, "src 文件不存在")
                try:
                    use = tts.prepare_reference(pid, name, full) \
                        if body.get("isolate") else full
                    row = voice.set_ref(pid, name, use,
                                        ref_text=(body.get("ref_text") or "").strip(),
                                        instruction=(body.get("instruction")
                                                     or cur.get("instruction") or ""),
                                        source=body.get("source") or "upload")
                except Exception as e:
                    return self._err(502, str(e))
                db.audit("voice_ref_set", pid, detail={"name": name, "src": src})
                return self._json(200, {"ok": True, "voice": row,
                                        "summary": voice.summary(pid)})
            if act == "preview":
                # 用当前参考音试听一句（不落参考，只验证音色）
                if not cur.get("ready"):
                    return self._err(409, "这个角色还没有参考音")
                text = (body.get("text") or "").strip() or voice.sample_line(pid, name)
                try:
                    files = tts.synth([{
                        "text": text, "ref_sub": dub._ref_sub(pid, cur),
                        "ref_text": cur.get("ref_text") or "",
                        "params": voice.params_of(cur), "seed": voice.seed_for(cur),
                    }], prefix="配音/试听/%s/%s" % (voice.safe_name(pid),
                                                   voice.safe_name(name)))
                except Exception as e:
                    return self._err(502, str(e))
                if not files or not files[0]:
                    return self._err(502, "试听合成失败")
                dst = voice.preview_abs(pid, name)
                tts.to_wav(files[0], dst)
                return self._json(200, {"ok": True, "text": text,
                                        "url": "/api/file?p=" + voice.preview_rel(pid, name),
                                        "seconds": voice.duration_of(dst)})
            return self._err(404, "未知音色操作")
        if path.startswith("/api/projects/") and path.endswith("/dub/shot"):
            # 单镜配音（卡片上的「重新配音」）
            pid = path.strip("/").split("/")[2]
            project = db.one("SELECT * FROM projects WHERE id=?", (pid,))
            shot = db.one("SELECT * FROM shots WHERE project_id=? AND code=?",
                          (pid, body.get("code")))
            if not project or not shot:
                return self._err(404, "项目或镜头不存在")
            try:
                r = dub.dub_shot(project, shot, qa=bool(body.get("qa")),
                                 cps=float(body.get("cps") or dub._pace(pid)))
            except Exception as e:
                return self._err(502, str(e))
            if not r.get("ok"):
                return self._err(409, r.get("error") or "配音失败")
            if body.get("mux", True):
                m = dub.mux(project, shot)
                r["mux"] = m
            db.audit("dub_shot", pid, detail={"shot": shot["code"]})
            return self._json(200, r)
        if path.startswith("/api/projects/") and path.endswith("/dub/start"):
            pid = path.strip("/").split("/")[2]
            res = dub.start_job(pid, body.get("episode_no"), body.get("codes"),
                                mode=body.get("mode") or "dub",
                                mux_after=body.get("mux", True),
                                qa=bool(body.get("qa")))
            if not res.get("ok"):
                return self._err(409, res.get("error"))
            db.audit("dub_start", pid, detail={"total": res.get("total"),
                                               "episode": body.get("episode_no")})
            return self._json(200, res)
        if path.startswith("/api/projects/") and path.endswith("/dub/cancel"):
            pid = path.strip("/").split("/")[2]
            res = dub.cancel_job(pid)
            return self._json(200 if res.get("ok") else 409, res)
        if path.startswith("/api/projects/") and path.endswith("/dub/mux"):
            # 只合轨：音轨已生成，等出片后补合
            pid = path.strip("/").split("/")[2]
            project = db.one("SELECT * FROM projects WHERE id=?", (pid,))
            shot = db.one("SELECT * FROM shots WHERE project_id=? AND code=?",
                          (pid, body.get("code")))
            if not project or not shot:
                return self._err(404, "项目或镜头不存在")
            res = dub.mux(project, shot)
            return self._json(200 if res.get("ok") else 409, res)
        if path.startswith("/api/projects/") and path.endswith("/storyboard"):
            # 重新分镜（分镜 skill V3 规则，5-10s/镜）：默认预演；apply=true 才删旧写新
            pid = path.strip("/").split("/")[2]
            try:
                if body.get("apply"):
                    res = storyboard.apply(pid)
                else:
                    res = storyboard.preview(pid)
            except ValueError as e:
                return self._err(409, e)
            return self._json(200, res)
        if path.startswith("/api/projects/") and path.endswith("/shots/retime"):
            # 按 H3 本机能力重写时长；dry_run=true 只看预览
            pid = path.strip("/").split("/")[2]
            try:
                res = shotduration.retime(
                    pid, body.get("episode_no"), body.get("shot_codes"),
                    dry_run=bool(body.get("dry_run")),
                    min_sec=body.get("min") or None, max_sec=body.get("max") or None)
            except ValueError as e:
                return self._err(400, e)
            if not res["dry_run"] and res["changed"]:
                db.audit("shots_retime", pid, detail={
                    "changed": res["changed"], "min": res["min"], "max": res["max"]})
            return self._json(200, {"ok": True, **res, "current": shotduration.summary(pid)})
        if path.startswith("/api/projects/") and path.endswith("/pacing"):
            # 人工选定配方（快/标准/慢）；不选就按每集自己的镜长自动认档
            pid = path.strip("/").split("/")[2]
            name = body.get("preset")
            try:
                if name:
                    pacing.set_preset(pid, name)
                res = pacing.report(pid, body.get("episode_no"), name or None)
            except pacing.PacingError as e:
                return self._err(409, e)
            db.audit("pacing_preset", pid, detail={"preset": name})
            return self._json(200, res)
        if path.startswith("/api/projects/") and path.endswith("/continuity"):
            # 镜头连贯开关：enabled / cross_scene / fallback_firstframe
            pid = path.strip("/").split("/")[2]
            if not db.one("SELECT id FROM projects WHERE id=?", (pid,)):
                return self._err(404, "项目不存在")
            cfg = continuity.save(pid, body.get("config") or body)
            return self._json(200, {"ok": True, "config": cfg})
        if path.startswith("/api/projects/") and path.endswith("/runs"):
            # 一键直出：建一条监督流水线，后台线程一步一步推
            pid = path.strip("/").split("/")[2]
            try:
                run = supervisor.create_run(
                    pid, body.get("mode") or "preview",
                    episode_no=body.get("episode_no"),
                    shot_codes=body.get("shot_codes"),
                    opts=body.get("options") or {},
                )
            except supervisor.RunError as e:
                return self._err(409, e)
            return self._json(200, {"ok": True, "run": supervisor.payload(run)})
        if path.startswith("/api/runs/") and path.count("/") >= 4:
            parts = path.strip("/").split("/")
            rid, act = parts[2], parts[3]
            fn = {"pause": supervisor.pause, "resume": supervisor.resume,
                  "cancel": supervisor.cancel}.get(act)
            if not fn:
                return self._err(404, "未知操作")
            try:
                run = fn(rid)
            except supervisor.RunError as e:
                return self._err(409, e)
            return self._json(200, {"ok": True, "run": supervisor.payload(run)})
        if path.startswith("/api/projects/") and (
                path.endswith("/refs/autofill") or path.endswith("/bind/auto")):
            pid = path.strip("/").split("/")[2]
            res = binder.auto_bind(
                pid,
                shot_codes=body.get("shot_codes") or None,
                episode_no=body.get("episode_no") or None,
                fill_single=bool(body.get("fill_single", True)),
                overwrite=bool(body.get("overwrite", True)),
            )
            return self._json(200, res)
        if path.startswith("/api/projects/") and path.endswith("/assets/images"):
            # 批量补资产图：默认只补缺图的，一项素材一个任务进串行队列
            pid = path.strip("/").split("/")[2]
            project = db.one("SELECT * FROM projects WHERE id=?", (pid,))
            if not project:
                return self._err(404, "项目不存在")
            # 群演卡是文字约束资产，不生成锚图；显式指定 kind=crowd 时直接返回空
            if body.get("kind") == "crowd":
                return self._json(200, {"ok": True, "queued": [], "skipped": [],
                                        "failed": [], "note": "群演卡不生成锚图"})
            sql, args = "SELECT * FROM assets WHERE project_id=? AND kind<>'crowd'", [pid]
            if body.get("kind"):
                sql += " AND kind=?"
                args.append(body["kind"])
            assets = db.rows(sql + " ORDER BY kind, sort, role", tuple(args))
            if not assets:
                return self._err(409, "这个范围里没有素材")
            want = body.get("asset_codes")
            only_missing = body.get("only_missing", True)
            targets, skipped = [], []
            for a in assets:
                key = a.get("code") or a["id"]
                if want and key not in want:
                    continue
                if only_missing and media.resolve(a.get("filename") or ""):
                    skipped.append(key)
                    continue
                targets.append(key)
            if not targets:
                return self._json(200, {"ok": True, "queued": [], "skipped": skipped,
                                        "failed": [], "note": "这些素材都已有图"})
            queued, failed = [], []
            for key in targets:
                try:
                    worker.enqueue(pid, "asset", key, body.get("seed"),
                                   layout=body.get("layout"))
                    queued.append(key)
                except worker.GateError as e:
                    failed.append({"code": key, "error": str(e)})
            db.audit("asset_image_batch", pid,
                     detail={"queued": queued, "skipped": skipped, "kind": body.get("kind")})
            return self._json(200, {"ok": True, "queued": queued, "skipped": skipped,
                                    "failed": failed})
        if path.startswith("/api/projects/") and path.endswith("/firstframe"):
            # 按集补齐首帧：默认只补还缺的，一镜一个任务进串行队列
            pid = path.strip("/").split("/")[2]
            project = db.one("SELECT * FROM projects WHERE id=?", (pid,))
            if not project:
                return self._err(404, "项目不存在")
            no = body.get("episode_no")
            sql, args = "SELECT * FROM shots WHERE project_id=?", [pid]
            if no:
                sql += " AND episode_no=?"
                args.append(int(no))
            shots = db.rows(sql + " ORDER BY code", tuple(args))
            if not shots:
                return self._err(409, "这个范围里没有镜头")
            want = body.get("shot_codes")
            only_missing = body.get("only_missing", True)
            targets, skipped = [], []
            for s in shots:
                if want and s["code"] not in want:
                    continue
                if only_missing and (s.get("first_frame") or "") and \
                        os.path.isfile(os.path.join(config.COMFY_OUTPUT, s["first_frame"].replace("\\", "/"))):
                    skipped.append(s["code"])
                    continue
                targets.append(s["code"])
            if not targets:
                return self._json(200, {"ok": True, "queued": [], "skipped": skipped,
                                        "failed": [], "note": "这些镜头都已有首帧"})
            queued, failed = [], []
            for code in targets:
                try:
                    worker.enqueue(pid, "firstframe", code, body.get("seed"))
                    queued.append(code)
                except worker.GateError as e:
                    failed.append({"code": code, "error": str(e)})
            db.audit("firstframe_batch", pid, detail={"queued": queued, "skipped": skipped})
            return self._json(200, {"ok": True, "queued": queued, "skipped": skipped,
                                    "failed": failed})
        if path == "/api/assets":
            pid = body.get("project_id")
            if not db.one("SELECT id FROM projects WHERE id=?", (pid,)):
                return self._err(404, "项目不存在")
            filename = body.get("filename") or ""
            if body.get("upload") and os.path.isfile(filename):
                res = comfy.upload_image(filename, subfolder="sd_studio")
                filename = res.get("subfolder", "") + "/" + res.get("name", "")
            resolved = filename if os.path.isabs(filename) else os.path.join(config.COMFY_INPUT, filename)
            digest = sha256_of(resolved) if os.path.isfile(resolved) else ""
            asset = db.upsert_asset(pid, {
                "role": body.get("role") or "char_a",
                "name": body.get("name") or filename,
                "filename": filename,
                "sha256": digest,
                "kind": body.get("kind"),
                "code": body.get("code"),
                "summary": body.get("summary"),
                "tags": body.get("tags"),
                "first_episode": body.get("first_episode"),
                "sort": body.get("sort"),
            })
            db.audit("asset_upsert", pid, detail=asset["name"])
            return self._json(200, {"ok": True, "asset": asset})
        if path.startswith("/api/assets/") and path.endswith("/generate"):
            # 单张资产图：Qwen-Image-2.1 按 name+summary 出锚图，落 assets.filename
            aid = path.strip("/").split("/")[2]
            asset = db.one("SELECT * FROM assets WHERE id=?", (aid,))
            if not asset:
                return self._err(404, "素材不存在")
            if asset.get("kind") == "crowd":
                return self._err(409, "群演卡是文字约束资产，不生成锚图")
            t = worker.enqueue(asset["project_id"], "asset",
                               asset.get("code") or asset["id"], body.get("seed"),
                               layout=body.get("layout"))
            return self._json(200, {"ok": True, "task": t})
        if path == "/api/shots":
            pid = body.get("project_id")
            project = db.one("SELECT * FROM projects WHERE id=?", (pid,))
            if not project:
                return self._err(404, "项目不存在")
            items = body.get("shots") or [body]
            saved = []
            for item in items:
                shot = dict(item)
                no = shot.get("episode_no") or db.ep_no(project.get("episode"))
                eid = shot.get("episode_id")
                if not eid:
                    row = db.one(
                        "SELECT id FROM episodes WHERE project_id=? AND no=?", (pid, no)
                    )
                    eid = row["id"] if row else tree.new_episode(pid, {"no": no})["id"]
                shot["episode_id"], shot["episode_no"] = eid, no
                if not shot.get("code"):
                    have = db.one(
                        "SELECT COUNT(*) AS n FROM shots WHERE project_id=? AND episode_no=?",
                        (pid, no),
                    )
                    shot["code"] = f"E{int(no):02d}_S{int((have or {}).get('n') or 0) + 1:02d}"
                shot["content_hash"] = db.content_hash(project, shot)
                saved.append(db.upsert_shot(pid, shot))
            db.audit("shots_upsert", pid, detail=[s["code"] for s in saved])
            rebound = None
            # 改了剧本正文/场景头 → 立刻按新文本重算自动绑定（人工锁定的槽不动）。
            # 调用方显式给了 ref_* 就尊重它，不再自动覆盖。
            touched_refs = any(k in it for it in items
                               for k in ("ref_a", "ref_b", "ref_scene"))
            if body.get("auto_bind", True) and not touched_refs and saved:
                try:
                    rebound = binder.auto_bind(
                        pid, shot_codes=[s["code"] for s in saved])
                except Exception as e:  # 绑不上不该让保存失败
                    rebound = {"ok": False, "error": str(e)}
            return self._json(200, {"ok": True, "shots": saved, "rebind": rebound})
        if path.startswith("/api/shots/") and path.endswith("/assets"):
            sid = path.strip("/").split("/")[2]
            try:
                res = binder.bind_manual(sid, body.get("asset_id"),
                                         body.get("slot") or "")
            except ValueError as e:
                return self._err(409, e)
            return self._json(200, {"ok": True, "link": res["link"],
                                    "shot": res["shot"]})
        if path.startswith("/api/shots/") and path.endswith("/bind/auto"):
            sid = path.strip("/").split("/")[2]
            try:
                res = binder.rebind_shot(sid)
            except ValueError as e:
                return self._err(409, e)
            return self._json(200, dict(res, shot=db.one(
                "SELECT * FROM shots WHERE id=?", (sid,))))
        if path.startswith("/api/shots/") and path.endswith("/refs/unlock"):
            sid = path.strip("/").split("/")[2]
            try:
                res = binder.unlock(sid, body.get("slot") or None)
            except ValueError as e:
                return self._err(409, e)
            if body.get("rebind"):
                binder.rebind_shot(sid)
            return self._json(200, {"ok": True, "shot": db.one(
                "SELECT * FROM shots WHERE id=?", (sid,))})
        if path == "/api/compile":
            pid = body.get("project_id")
            project = db.one("SELECT * FROM projects WHERE id=?", (pid,))
            if not project:
                return self._err(404, "项目不存在")
            kind = body.get("kind") or "preview"
            shots = db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (pid,))
            if kind == "preview":
                code = body.get("shot_code") or (shots[0]["code"] if shots else None)
                shot = next((s for s in shots if s["code"] == code), None)
                if not shot:
                    return self._err(404, "镜头不存在")
                api = compiler.compile_preview(project, shot)
            elif kind == "preencode":
                api = compiler.compile_preencode(project, shots)
            elif kind == "firstframe":
                code = body.get("shot_code") or (shots[0]["code"] if shots else None)
                shot = next((s for s in shots if s["code"] == code), None)
                if not shot:
                    return self._err(404, "镜头不存在")
                api = firstframe.compile(project, shot, seed=body.get("seed"))
            elif kind == "asset":
                key = body.get("asset_code") or body.get("asset_id")
                asset = db.one(
                    "SELECT * FROM assets WHERE project_id=? AND (code=? OR id=?)",
                    (pid, key, key),
                )
                if not asset:
                    return self._err(404, "素材不存在")
                api = assetimage.compile(project, asset, seed=body.get("seed"),
                                         layout=body.get("layout"))
            elif kind == "batch":
                api = compiler.compile_batch(project, shots)
            else:
                return self._err(400, "未知编译类型")
            ok, errors = compiler.validate_prompt(api, comfy.object_info())
            return self._json(200, {"ok": ok, "errors": errors, "api": api})
        if path == "/api/tasks":
            t = worker.enqueue(
                body.get("project_id"), body.get("kind"),
                body.get("shot_code") or body.get("asset_code") or body.get("asset_id"),
                body.get("seed"), body.get("episode_no"), body.get("layout"),
                candidate=bool(body.get("candidate")),
            )
            return self._json(200, {"ok": True, "task": t})
        if path.startswith("/api/shots/") and path.endswith("/review"):
            sid = path.split("/")[3]
            s = db.one("SELECT * FROM shots WHERE id=?", (sid,))
            if not s:
                return self._err(404, "镜头不存在")
            try:
                res = review.set_state(s["project_id"], sid,
                                       body.get("state") or "approved",
                                       body.get("note") or "")
            except review.ReviewError as e:
                return self._err(409, e)
            return self._json(200, {"ok": True, **res})
        if path.startswith("/api/projects/") and path.endswith("/review/batch"):
            pid = path.strip("/").split("/")[2]
            try:
                res = review.bulk(pid, body.get("state") or "approved",
                                  codes=body.get("shot_codes"),
                                  episode_no=body.get("episode_no"),
                                  note=body.get("note") or "")
            except review.ReviewError as e:
                return self._err(409, e)
            return self._json(200, res)
        if path.startswith("/api/shots/") and path.endswith("/approve"):
            sid = path.split("/")[3]
            s = db.one("SELECT * FROM shots WHERE id=?", (sid,))
            if not s:
                return self._err(404, "镜头不存在")
            db.execute(
                "UPDATE shots SET preview_status='approved',updated_at=? WHERE id=?",
                (db.now(), sid),
            )
            db.audit("preview_approved", s["project_id"], detail=s["code"])
            return self._json(200, {"ok": True, "shot": s["code"]})
        if path.endswith("/approve"):
            tid = path.split("/")[3]
            t = db.one("SELECT * FROM tasks WHERE id=?", (tid,))
            if not t:
                return self._err(404, "任务不存在")
            params = json.loads(t.get("params_json") or "{}").get("params", {})
            codes = params.get("shots") or ([params["shot_code"]] if params.get("shot_code") else [])
            for code in codes:
                db.execute(
                    "UPDATE shots SET preview_status='approved',updated_at=? WHERE project_id=? AND code=?",
                    (db.now(), t["project_id"], code),
                )
            db.audit("preview_approved", t["project_id"], tid, codes)
            return self._json(200, {"ok": True, "approved": codes})
        if path.endswith("/cancel"):
            tid = path.split("/")[3]
            t = db.one("SELECT * FROM tasks WHERE id=?", (tid,))
            if not t:
                return self._err(404, "任务不存在")
            db.execute("UPDATE tasks SET status='cancelled',updated_at=? WHERE id=?", (db.now(), tid))
            db.audit("task_cancel_request", t["project_id"], tid)
            return self._json(200, {"ok": True})
        if path == "/api/qa":
            res = qa.save(
                body.get("project_id"), body.get("shot_code"), body.get("task_id", ""),
                body.get("items") or [],
            )
            return self._json(200, {"ok": True, **res})
        if path == "/api/qa/auto":
            res = autocheck.run(body.get("project_id"), body.get("shot_code") or None)
            return self._json(200, res)
        return self._err(404, "未找到路由")

    def _put(self, path, q, body):
        if path.startswith("/api/episodes/"):
            eid = path.rsplit("/", 1)[-1]
            old = db.one("SELECT * FROM episodes WHERE id=?", (eid,))
            if not old:
                return self._err(404, "剧集不存在")
            allowed = ("code", "title", "synopsis", "script_text",
                       "target_seconds", "status", "notes")
            fields = {k: body[k] for k in allowed if k in body}
            if fields:
                sets = ",".join(f"{k}=?" for k in fields)
                db.execute(
                    f"UPDATE episodes SET {sets},updated_at=? WHERE id=?",
                    tuple(fields.values()) + (db.now(), eid),
                )
            db.audit("episode_update", old["project_id"], detail=fields)
            return self._json(200, {"ok": True, "episode": db.one("SELECT * FROM episodes WHERE id=?", (eid,))})
        if path.startswith("/api/assets/"):
            aid = path.rsplit("/", 1)[-1]
            old = db.one("SELECT * FROM assets WHERE id=?", (aid,))
            if not old:
                return self._err(404, "素材不存在")
            merged = dict(old)
            for k in ("role", "name", "filename", "kind", "code", "summary",
                      "tags", "first_episode", "sort"):
                if k in body:
                    merged[k] = body[k]
            if "filename" in body:
                fn = merged.get("filename") or ""
                full = fn if os.path.isabs(fn) else os.path.join(config.COMFY_INPUT, fn)
                merged["sha256"] = sha256_of(full) if os.path.isfile(full) else ""
                # 换图后同步引用过旧文件的镜头参考槽，避免槽里指向已删文件
                if old.get("filename") and old["filename"] != fn:
                    for field in ("ref_a", "ref_b", "ref_scene"):
                        db.execute(
                            f"UPDATE shots SET {field}=? WHERE project_id=? AND {field}=?",
                            (fn, old["project_id"], old["filename"]),
                        )
            db.execute(
                """UPDATE assets SET role=?,name=?,filename=?,sha256=?,kind=?,code=?,
                   summary=?,tags=?,first_episode=?,sort=?,updated_at=? WHERE id=?""",
                (merged["role"], merged["name"], merged["filename"], merged["sha256"],
                 merged["kind"], merged["code"], merged["summary"], merged["tags"],
                 merged["first_episode"], merged["sort"] or 0, db.now(), aid),
            )
            db.audit("asset_update", old["project_id"], detail=merged["name"])
            return self._json(200, {"ok": True, "asset": db.one("SELECT * FROM assets WHERE id=?", (aid,))})
        if path.startswith("/api/projects/"):
            pid = path.rsplit("/", 1)[-1]
            if not db.one("SELECT id FROM projects WHERE id=?", (pid,)):
                return self._err(404, "项目不存在")
            allowed = ("name", "style_prefix", "episode", "seed", "notes", "continuity")
            fields = {k: body[k] for k in allowed if k in body}
            if fields:
                sets = ",".join(f"{k}=?" for k in fields)
                db.execute(
                    f"UPDATE projects SET {sets},updated_at=? WHERE id=?",
                    tuple(fields.values()) + (db.now(), pid),
                )
            db.audit("project_update", pid, detail=fields)
            return self._json(200, {"ok": True, "project": db.one("SELECT * FROM projects WHERE id=?", (pid,))})
        if path.startswith("/api/shots/"):
            sid = path.rsplit("/", 1)[-1]
            old = db.one("SELECT * FROM shots WHERE id=?", (sid,))
            if not old:
                return self._err(404, "镜头不存在")
            merged = dict(old)
            for k in ("seconds", "body", "dialogue", "soundscape", "ref_a", "ref_b", "ref_scene", "ref_strength"):
                if k in body:
                    merged[k] = body[k]
            project = db.one("SELECT * FROM projects WHERE id=?", (old["project_id"],))
            merged["content_hash"] = db.content_hash(project, merged)
            db.execute(
                """UPDATE shots SET seconds=?,body=?,dialogue=?,soundscape=?,ref_a=?,ref_b=?,
                   ref_scene=?,ref_strength=?,content_hash=?,updated_at=? WHERE id=?""",
                (
                    merged["seconds"], merged["body"], merged["dialogue"], merged["soundscape"],
                    merged["ref_a"], merged["ref_b"], merged["ref_scene"],
                    merged["ref_strength"], merged["content_hash"], db.now(), sid,
                ),
            )
            db.audit("shot_update", old["project_id"], detail=old["code"])
            return self._json(200, {"ok": True, "shot": db.one("SELECT * FROM shots WHERE id=?", (sid,))})
        return self._err(404, "未找到路由")

    def _delete(self, path, q):
        if path.startswith("/api/projects/") and "/voices/" in path:
            parts = path.strip("/").split("/")
            pid, name = parts[2], parts[5]
            voice.remove(pid, name)
            db.audit("voice_remove", pid, detail={"name": name})
            return self._json(200, {"ok": True, "summary": voice.summary(pid)})
        if path.startswith("/api/episodes/"):
            eid = path.rsplit("/", 1)[-1]
            force = str(q.get("force") or "") in ("1", "true", "yes")
            try:
                return self._json(200, {"ok": True, **tree.delete_episode(eid, force)})
            except ValueError as e:
                return self._err(409, e)
        if path.startswith("/api/shots/") and path.endswith("/assets"):
            sid = path.strip("/").split("/")[2]
            slot = q.get("slot") if q.get("slot") is not None else None
            if slot in binder.SLOTS and not q.get("asset_id"):
                # 指定槽但没给素材 = 人工清空：清掉并锁住，自动绑定不会马上填回来
                res = binder.clear_slot(sid, slot)
                return self._json(200, {"ok": True, "removed": 1, "shot": res["shot"]})
            n = db.unbind_asset(sid, q.get("asset_id") or None, slot)
            db.audit("shot_asset_unbind", detail={"shot": sid, "removed": n})
            return self._json(200, {"ok": True, "removed": n})
        if path.startswith("/api/assets/"):
            aid = path.rsplit("/", 1)[-1]
            old = db.one("SELECT * FROM assets WHERE id=?", (aid,))
            if not old:
                return self._err(404, "素材不存在")
            db.execute("DELETE FROM shot_assets WHERE asset_id=?", (aid,))
            if old.get("filename"):
                for field in ("ref_a", "ref_b", "ref_scene"):
                    db.execute(
                        f"UPDATE shots SET {field}='' WHERE project_id=? AND {field}=?",
                        (old["project_id"], old["filename"]),
                    )
            db.execute("DELETE FROM assets WHERE id=?", (aid,))
            db.audit("asset_delete", old["project_id"], detail=old["name"])
            return self._json(200, {"ok": True})
        if path.startswith("/api/shots/"):
            sid = path.rsplit("/", 1)[-1]
            old = db.one("SELECT * FROM shots WHERE id=?", (sid,))
            if not old:
                return self._err(404, "镜头不存在")
            db.execute("DELETE FROM shots WHERE id=?", (sid,))
            db.audit("shot_delete", old["project_id"], detail=old["code"])
            return self._json(200, {"ok": True})
        if path.startswith("/api/projects/"):
            pid = path.rsplit("/", 1)[-1]
            if not db.one("SELECT id FROM projects WHERE id=?", (pid,)):
                return self._err(404, "项目不存在")
            for table in ("shots", "assets", "tasks", "audit", "episodes", "shot_assets"):
                db.execute(f"DELETE FROM {table} WHERE project_id=?", (pid,))
            db.execute("DELETE FROM projects WHERE id=?", (pid,))
            return self._json(200, {"ok": True})
        return self._err(404, "未找到路由")
