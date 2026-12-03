"""给已有项目的成片补做 -18 LUFS 对齐 + AI 角标（阶段 A 验收用）。

原片先备份到 data/_archive/media/<时间戳>/，可随时回滚。
新任务不需要这个脚本：worker 出片后已自动做对齐与烧标。
"""
import json
import os
import shutil
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import audio, autocheck, branding, config, db, media  # noqa: E402


def main(project_id):
    shots = db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (project_id,))
    tasks = db.rows(
        "SELECT * FROM tasks WHERE project_id=? ORDER BY created_at DESC", (project_id,)
    )
    stamp = time.strftime("%Y%m%d_%H%M%S")
    backup_dir = os.path.join(config.DATA, "_archive", "media", stamp)
    os.makedirs(backup_dir, exist_ok=True)
    print("备份目录:", backup_dir, flush=True)

    out = []
    for s in shots:
        task = next((t for t in tasks if t.get("shot_code") == s["code"]
                     and t["kind"] in ("render", "batch") and t["status"] == "success"
                     and t.get("outputs_json")), None)
        items = media.media_of(task) if task else []
        if not items:
            print(s["code"], "SKIP 无成片", flush=True)
            continue
        path = media.resolve(items[0]["rel"])
        if not path:
            print(s["code"], "SKIP 文件不可达", items[0]["rel"], flush=True)
            continue
        before = audio.analyze(path)
        shutil.copy2(path, os.path.join(backup_dir, os.path.basename(path)))
        ar = audio.align(path, s["code"], project_id=project_id, task_id=task["id"])
        # 历史文件可能残留"标记在、角标已被 stabilize 覆盖掉"的状态，强制重烧
        br = branding.stamp(path, s["code"], project_id=project_id,
                            task_id=task["id"], force=True)
        after = audio.analyze(path)
        row = {
            "shot": s["code"], "file": items[0]["rel"],
            "before_i": before.get("input_i"), "after_i": after.get("input_i"),
            "before_tp": before.get("input_tp"), "after_tp": after.get("input_tp"),
            "align": ar.get("status"), "branding": br.get("status"),
        }
        out.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)

    res = autocheck.run(project_id)
    print("自动质检:", flush=True)
    for r in res.get("results", []):
        if r.get("skipped"):
            continue
        print(" ", r["shot"], "spec", r["spec"]["passed"],
              "loud", r["loudness"]["passed"], r["loudness"]["note"][:110], flush=True)
    path = os.path.join(config.DATA, "align_existing_report.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"shots": out, "qa": res}, f, ensure_ascii=False, indent=2)
    print("报告:", path, flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "prj_501c65bf0767")
