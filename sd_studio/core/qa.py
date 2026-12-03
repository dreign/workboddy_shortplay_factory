import json

from . import db

ITEMS = [
    ("identity", "身份一致：脸型/发型/服装与锚图一致"),
    ("av_sync", "音画同步：口型与台词对齐，差异 ≤ 0.3 秒"),
    ("loudness", "响度：对齐 -18 LUFS ±1 dB，镜头间跳变 ≤ 12 dB"),
    ("clean_frame", "画面干净：无文字、水印、logo"),
    ("spec", "规格正确：档位分辨率、帧率、时长符合要求"),
]


def _latest(project_id, shot_code):
    """五项最新一条（人工或自动），用于重算结论。"""
    out = {}
    for r in db.rows(
        "SELECT item,passed,source FROM qa_items WHERE shot_code=? ORDER BY checked_at,id",
        (shot_code,),
    ):
        out[r["item"]] = r
    return out


def recompute(project_id, shot_code):
    """按五项齐全 + 全过判定，供人工保存与自动测量共用。"""
    latest = _latest(project_id, shot_code)
    ok = sum(1 for r in latest.values() if r["passed"])
    complete = all(k in latest for k, _ in ITEMS)
    if complete and ok == len(ITEMS):
        status = "pass"
    elif complete:
        status = "fail"
    else:
        status = "pending"
    db.execute(
        "UPDATE shots SET qa_status=?,updated_at=? WHERE project_id=? AND code=?",
        (status, db.now(), project_id, shot_code),
    )
    return {"status": status, "passed": ok, "total": len(ITEMS), "complete": complete}


def save(project_id, shot_code, task_id, items):
    normalized = []
    for item in items:
        if isinstance(item, dict):
            normalized.append((item.get("key"), item.get("passed"), item.get("note", ""),
                                item.get("source", "manual")))
        else:
            row = tuple(item)
            normalized.append((row[0], row[1], row[2] if len(row) > 2 else "",
                                row[3] if len(row) > 3 else "manual"))
    if not normalized:
        raise ValueError("质检项为空")
    ok = 0
    seen = {}
    for key, passed, note, source in normalized:
        if key not in dict(ITEMS):
            raise ValueError("未知质检项: " + str(key))
        db.execute(
            """INSERT INTO qa_items(task_id,shot_code,item,passed,note,checked_at,source)
               VALUES(?,?,?,?,?,?,?)""",
            (task_id, shot_code, key, 1 if passed else 0, note or "", db.now(), source),
        )
        seen[key] = bool(passed)
        ok += 1 if passed else 0
    res = recompute(project_id, shot_code)
    db.audit("qa_saved", project_id, task_id, {"shot": shot_code, "passed": ok})
    return {"shot": shot_code, **res}


def _artifacts(project_id):
    """每镜最新成功出片的文件名，供 QA 报告定位产物。"""
    out = {}
    tasks = db.rows(
        "SELECT * FROM tasks WHERE project_id=? AND status='success' "
        "AND kind IN ('render','batch') ORDER BY created_at DESC", (project_id,),
    )
    for t in tasks:
        code = t.get("shot_code")
        if not code or code in out:
            continue
        try:
            data = json.loads(t.get("outputs_json") or "{}")
        except Exception:
            continue
        names = []
        for node in data.values():
            for key in ("videos", "gifs", "images"):
                for it in node.get(key) or []:
                    if isinstance(it, dict) and it.get("filename"):
                        names.append(it["filename"])
        out[code] = names[0] if names else "-"
    return out


def report(project_id):
    project = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
    shots = db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (project_id,))
    retries = {
        r["shot_code"]: r["c"] for r in db.rows(
            "SELECT shot_code,COUNT(*) c FROM failed_stages WHERE project_id=? GROUP BY shot_code",
            (project_id,),
        )
    }
    arts = _artifacts(project_id)
    lines = [
        "# 质检报告",
        "",
        f"- 项目：{project['name'] if project else project_id}",
        f"- 集数：{project.get('episode') if project else ''}",
        f"- 生成时间：{db.now()}",
        "",
        "| 镜头 | 预览 | 生产 | 质检 | 重试 | 产物 | 备注 |",
        "|---|---|---|---|---|---|---|",
    ]
    for s in shots:
        notes = db.rows(
            "SELECT item,passed,note FROM qa_items WHERE shot_code=? ORDER BY item",
            (s["code"],),
        )
        failed = [n["item"] for n in notes if not n["passed"]]
        remark = "未检" if not notes else ("通过" if not failed else "不合格：" + ",".join(failed))
        lines.append(
            f"| {s['code']} | {s['preview_status']} | {s['production_status']} | "
            f"{s['qa_status']} | {retries.get(s['code'], 0)} | {arts.get(s['code'], '-')} | {remark} |"
        )
    lines.extend(["", "检查项定义：", ""])
    for key, label in ITEMS:
        lines.append(f"- `{key}`：{label}")
    lines.extend(["", "失败阶段与重试（FR-9.3）：", ""])
    fails = db.rows("SELECT * FROM failed_stages WHERE project_id=? ORDER BY id", (project_id,))
    if fails:
        for f in fails:
            lines.append(
                f"- {f['created_at']} {f['shot_code'] or '-'} / {f['stage']} "
                f"第 {f['attempt']} 次：{(f['reason'] or '')[:120]}"
            )
    else:
        lines.append("- 无")
    lines.extend([
        "",
        "交付前须为成片添加显式与隐式 AI 生成标识；换头/换身仅限授权素材。",
    ])
    return "\n".join(lines)
