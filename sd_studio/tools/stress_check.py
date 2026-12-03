"""集级压测（R7）：20 镜项目的接口 / 编译 / 质检 / 导出链路。

不跑真实 GPU 渲染——单镜 3–6 分钟，20 镜要 1–2 小时，属于独立验收项。
这里压的是程序自身随镜数增长的表现：overview 体积、编译耗时、QA 落库、
闸门判定与导出耗时。使用独立临时 DB，不碰生产数据。
"""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import compiler, config, db, exporter, gate, media, qa  # noqa: E402

BASE = os.path.join(config.DATA, "_stress")
DB_PATH = os.path.join(BASE, "stress.db")
EXPORTS = os.path.join(BASE, "exports")
INPUT = os.path.join(BASE, "input")
N = int(os.environ.get("STRESS_SHOTS", "20"))


def _timed(fn):
    t0 = time.perf_counter()
    val = fn()
    return round((time.perf_counter() - t0) * 1000, 1), val


def main():
    os.makedirs(BASE, exist_ok=True)
    os.makedirs(EXPORTS, exist_ok=True)
    os.makedirs(INPUT, exist_ok=True)
    config.DB_PATH, config.EXPORTS, config.COMFY_INPUT = DB_PATH, EXPORTS, INPUT
    if os.path.isfile(DB_PATH):
        os.remove(DB_PATH)
    db.init()

    for fn in ("a.png", "b.png"):
        with open(os.path.join(INPUT, fn), "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n")

    pid = db.new_id("prj")
    db.execute(
        "INSERT INTO projects(id,name,style_prefix,episode,seed) VALUES(?,?,?,?,?)",
        (pid, "压测集", config.DEFAULT_STYLE, "E01", 42),
    )
    shots = [
        {
            "id": db.new_id("shot"), "project_id": pid, "code": f"E01_S{i:02d}",
            "seconds": 4.0, "body": "夜雨街口，两人撑伞对峙", "dialogue": "你来了",
            "soundscape": "雨声与远处车流", "ref_a": "a.png", "ref_b": "b.png",
        }
        for i in range(1, N + 1)
    ]
    SQL_INSERT = (
        "INSERT INTO shots(id,project_id,code,seconds,body,dialogue,soundscape,ref_a,ref_b) "
        "VALUES(?,?,?,?,?,?,?,?,?)"
    )
    KEYS = ("id", "project_id", "code", "seconds", "body", "dialogue", "soundscape", "ref_a", "ref_b")
    ms_insert, _ = _timed(lambda: [db.execute(SQL_INSERT, tuple(s[k] for k in KEYS)) for s in shots])

    project = db.one("SELECT * FROM projects WHERE id=?", (pid,))
    rows = db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (pid,))

    ms_compile, compiled = _timed(
        lambda: [compiler.compile_preview(project, s, seed=42, direct=True) for s in rows]
    )
    ms_overview, ov = _timed(lambda: media.overview(pid))
    payload_kb = round(len(json.dumps(ov, ensure_ascii=False).encode("utf-8")) / 1024, 1)

    ms_qa, _ = _timed(lambda: [
        qa.save(pid, s["code"], "", [
            {"key": k, "passed": True, "source": "auto" if k in ("spec", "loudness") else "manual"}
            for k, _ in qa.ITEMS
        ]) for s in rows
    ])
    ms_gate, ev = _timed(lambda: gate.evaluate(pid))
    ms_export, out = _timed(lambda: exporter.export(pid))

    report = {
        "generated_at": db.now(),
        "shots": N,
        "notes": "未含真实 GPU 渲染；只测程序自身随镜数增长的表现",
        "ms": {
            "insert_shots": ms_insert,
            "compile_all": ms_compile,
            "overview": ms_overview,
            "qa_save_all": ms_qa,
            "gate_evaluate": ms_gate,
            "export": ms_export,
        },
        "overview_payload_kb": payload_kb,
        "compile_nodes_each": sorted({len(a["prompt"]) for a in compiled}),
        "gate": {
            "hard_fail": len(ev["hard_fail"]),
            "soft_fail": len(ev["soft_fail"]),
            "unchecked": len(ev["unchecked"]),
        },
        "export": {"ok": bool(out and os.path.isfile(out)),
                   "size_kb": round(os.path.getsize(out) / 1024, 1) if out else 0},
    }
    path = os.path.join(config.DATA, "stress_report.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    main()
