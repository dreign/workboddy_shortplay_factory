import csv
import datetime
import hashlib
import io
import json
import os
import re
import zipfile

from . import branding, compiler, config, db, gate, media, qa

README = """短剧产线控制台 · 交付包
========================

生成时间：{ts}

内容：
- manifest.json  项目、镜头、任务、模型参数、AI 标识与 SHA256
- shots.csv      镜头表
- qa_report.md   质检报告（含失败阶段、重试次数与产物路径）
- media/         可定位到的成片文件（已烧录「AI 生成」角标并对齐 -18 LUFS）

合规与验货：
1. 成片右下角已烧录「AI 生成」角标；manifest.generation 记录模型、seed、采样步数与响度目标。
2. manifest.checksums 给出每份成片的 SHA256，可校验交付完整性。
3. 换头/换身 LoRA 仅限自有或已授权素材，不得用于公众人物。
4. Sulphur-3 等无审查衍生权重不进入候选池。
"""


def _collect_media(tasks):
    """每镜只收最新一版成片。

    ComfyUI 的 SaveVideo 会自动加序号（_00001_/_00002_…），重跑几次就会留下
    多个文件。直接全收会把废弃的尝试版一起打进交付包，所以按镜头号归并、
    只保留 created_at 最新那次任务的产物。
    """
    found = {}
    for t in sorted(tasks, key=lambda x: x["created_at"] or "", reverse=True):
        if t["kind"] not in ("batch", "render") or t["status"] != "success":
            continue
        try:
            outputs = json.loads(t.get("outputs_json") or "{}")
        except Exception:
            continue
        for node_out in outputs.values():
            for key in ("gifs", "videos", "images"):
                for item in node_out.get(key, []) or []:
                    if not isinstance(item, dict):
                        continue
                    fn = item.get("filename")
                    if not fn:
                        continue
                    shot_key = _shot_key(fn)
                    if shot_key in found:
                        continue
                    sub = item.get("subfolder", "")
                    path = os.path.join(config.COMFY_OUTPUT, sub, fn)
                    # 交付包只收稳定副本：响度对齐与 AI 角标都烧在这份上。
                    stable = os.path.join(config.COMFY_OUTPUT, sub, shot_key + ".mp4")
                    if os.path.isfile(stable):
                        fn, path = shot_key + ".mp4", stable
                    if os.path.isfile(path):
                        found[shot_key] = (path, os.path.join("media", fn))
    return [found[k] for k in sorted(found)]


def _shot_key(filename):
    m = re.match(r"([A-Za-z0-9]+_S\d+)", os.path.basename(filename))
    return m.group(1) if m else filename


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def export(project_id, episode_no=None):
    """出交付包。episode_no 给定则只导这一集（短剧按集交付的常态）。"""
    project = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
    if not project:
        raise ValueError("项目不存在")
    shots = db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (project_id,))
    if episode_no:
        shots = [s for s in shots if int(s.get("episode_no") or 0) == int(episode_no)]
        if not shots:
            raise ValueError(f"第 {episode_no} 集没有镜头")
    codes = {s["code"] for s in shots}
    gate.check_export(project_id, sorted(codes) if episode_no else None)   # FR-9.3：硬指标 FAIL 不静默出包
    tasks = db.rows("SELECT * FROM tasks WHERE project_id=? ORDER BY created_at", (project_id,))
    if episode_no:
        tasks = [t for t in tasks if t.get("shot_code") in codes]
    audits = db.rows("SELECT * FROM audit WHERE project_id=? ORDER BY id", (project_id,))

    manifest = {
        "schema": "sd-studio-export/1",
        "generated_at": db.now(),
        "project": project,
        "episode_no": int(episode_no) if episode_no else None,
        "shots": [
            {
                "code": s["code"],
                "seconds": s["seconds"],
                "prompt": compiler.build_prompt_text(project, s, with_scene=config.USE_SCENE_REF),
                "preview_status": s["preview_status"],
                "production_status": s["production_status"],
                "qa_status": s["qa_status"],
                "content_hash": s["content_hash"],
            }
            for s in shots
        ],
        "tasks": [
            {
                "id": t["id"], "kind": t["kind"], "status": t["status"],
                "prompt_id": t["prompt_id"], "cost_units": t["cost_units"],
                "error": t["error"],
            }
            for t in tasks
        ],
        "audit_count": len(audits),
    }

    # FR-11.1 / FR-7.5：把「怎么生成的」和「怎么验货的」写进清单
    generation = {
        "loudness_target": {"integrated_lufs": -18.0, "true_peak_dbtp": -1.0},
        "ai_branding": {"burned_in": True, "text": branding.TEXT, "placement": "bottom-right"},
        "by_shot": {},
    }
    for t in tasks:
        if t["kind"] not in ("render", "batch") or t["status"] != "success":
            continue
        code = t.get("shot_code")
        if not code or code in generation["by_shot"]:
            continue
        try:
            api = json.loads(t.get("params_json") or "{}").get("api") or {}
        except Exception:
            api = {}
        sp = media.spec(api)
        generation["by_shot"][code] = {
            "task_id": t["id"], "prompt_id": t.get("prompt_id"),
            "models": sp.get("models"), "sampler": sp.get("sampler"),
            "steps": sp.get("steps"), "seed": sp.get("seed"),
            "width": sp.get("width"), "height": sp.get("height"),
            "frames": sp.get("frames"), "fps": sp.get("fps"), "nodes": sp.get("nodes"),
        }
    manifest["generation"] = generation
    media_files = _collect_media(tasks)
    manifest["checksums"] = {arc: _sha256(path) for path, arc in media_files}

    buf = io.StringIO(newline="")
    writer = csv.writer(buf)
    writer.writerow(["code", "seconds", "body", "dialogue", "soundscape", "preview", "production", "qa", "hash"])
    for s in shots:
        writer.writerow([
            s["code"], s["seconds"], s["body"], s["dialogue"], s["soundscape"],
            s["preview_status"], s["production_status"], s["qa_status"], s["content_hash"],
        ])

    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    name = "".join(c for c in project["name"] if c not in '\\/:*?"<>|')[:30] or "project"
    tag = f"_E{int(episode_no):02d}" if episode_no else ""
    out = os.path.join(config.EXPORTS, f"{name}{tag}_{stamp}.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        z.writestr("shots.csv", buf.getvalue().encode("utf-8-sig"))
        z.writestr("qa_report.md", qa.report(project_id).encode("utf-8"))
        z.writestr("README.txt", README.format(ts=db.now()).encode("utf-8"))
        for path, arc in media_files:
            try:
                z.write(path, arc)
            except OSError:
                pass
    db.audit("export", project_id, detail=out)
    return out
