"""质检闸门（FR-9）：指标注册表、失败重试与出包拦截。

设计取舍：
- 指标定义集中在这里，前端/QA 报告/出包检查共用一份，避免阈值散落；
- 五项人工/自动勾选映射到需求文档的九条默认指标；未勾选的算「未检」，
  不冒充通过、也不直接阻断（否则任何项目都无法导出）；
- 硬指标明确 FAIL 才阻断出包，软指标只告警；
- 瞬时错误（超时/连接/限流/OOM）在 worker 侧自动重投 <= MAX_RETRY 次，
  每次都写 failed_stages，不静默重试、不静默交付。
"""
from __future__ import annotations

import re

from . import config, db, media

METRICS = [
    {"key": "file_exists", "label": "成片存在", "type": "hard",
     "threshold": "必须存在", "on_fail": "retry"},
    {"key": "resolution", "label": "规格", "type": "hard",
     "threshold": "按项目预设（608×1056 / 24fps）", "on_fail": "alert"},
    {"key": "shot_duration", "label": "单镜时长", "type": "soft",
     "threshold": "2.5–5.0 s", "on_fail": "alert"},
    {"key": "face_sim", "label": "身份一致", "type": "hard",
     "threshold": "≥ 0.85（人工勾选）", "on_fail": "rework"},
    {"key": "reference_bound", "label": "参考槽绑定", "type": "hard",
     "threshold": "每镜槽 A / B 非空且文件存在", "on_fail": "block"},
    {"key": "dialogue_align", "label": "音画同步", "type": "soft",
     "threshold": "|TTS − 视频| ≤ 0.3 s（人工勾选）", "on_fail": "alert"},
    {"key": "loudness_jump", "label": "响度稳定", "type": "soft",
     "threshold": "-18 LUFS ±1，镜头间跳变 ≤ 12 dB", "on_fail": "alert"},
    {"key": "audio_present", "label": "音轨存在", "type": "hard",
     "threshold": "成片必须含音轨", "on_fail": "retry"},
    {"key": "total_duration", "label": "整集时长", "type": "hard",
     "threshold": "与分集计划误差 ≤ 5%", "on_fail": "block"},
]

BY_KEY = {m["key"]: m for m in METRICS}

# 五项 QA → 九条指标的映射。clean_frame 暂不入指标集（需求未列）。
QA_TO_METRIC = {
    "spec": ("file_exists", "resolution", "shot_duration", "audio_present", "total_duration"),
    "identity": ("face_sim",),
    "av_sync": ("dialogue_align",),
    "loudness": ("loudness_jump",),
}

RETRYABLE = (
    "timeout", "timed out", "connection", "refused", "reset by peer",
    "429", "rate limit", "503", "502", "overload", "temporarily",
    "cuda out of memory", "out of memory",
    # ComfyUI 进程没了 / 队列被重启清空：这些不是内容问题，重投一次就好
    "无法连接 comfyui", "comfyui 连接中断", "不在 comfyui 队列",
    "comfyui 可能重启", "comfyui 重启", "重启后 comfyui",
)


class GateError(Exception):
    pass


def retryable(err):
    low = (err or "").lower()
    return any(p in low for p in RETRYABLE)


def attempts(task_id):
    row = db.one("SELECT COUNT(*) AS c FROM failed_stages WHERE task_id=?", (task_id,))
    return int(row["c"]) if row else 0


def record_failure(task, reason, attempt, stage=None):
    db.execute(
        """INSERT INTO failed_stages(project_id,task_id,shot_code,stage,reason,attempt,created_at)
           VALUES(?,?,?,?,?,?,?)""",
        (task["project_id"], task["id"], task.get("shot_code"),
         stage or task.get("kind") or task.get("stage"),
         (reason or "")[:1500], attempt, db.now()),
    )
    db.audit("stage_failed", task["project_id"], task["id"],
             {"attempt": attempt, "reason": (reason or "")[:400]})


def _spec_failures(note):
    """从自动规格项的自然语言备注里反推具体挂了哪条指标。"""
    note = note or ""
    if "无成片" in note:
        return {"file_exists", "total_duration"}
    out = set()
    if "缺音轨" in note:
        out.add("audio_present")
    if re.search(r"\b(width|height|fps)\b", note):
        out.add("resolution")
    if "时长" in note or ("帧≠" in note):
        out.add("shot_duration")
    return out


def _latest_qa(codes):
    if not codes:
        return {}
    ph = ",".join("?" * len(codes))
    rows = db.rows(
        f"SELECT shot_code,item,passed,note FROM qa_items WHERE shot_code IN ({ph}) "
        "ORDER BY checked_at,id", tuple(codes),
    )
    out = {}
    for r in rows:
        out[(r["shot_code"], r["item"])] = r
    return out


def evaluate(project_id, shot_codes=None):
    """返回每条指标的逐镜结果，以及硬/软失败汇总。"""
    shots = db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (project_id,))
    if shot_codes:
        shots = [s for s in shots if s["code"] in shot_codes]
    qa = _latest_qa([s["code"] for s in shots])
    results = []
    for shot in shots:
        code = shot["code"]
        for metric in METRICS:
            key = metric["key"]
            passed, note = None, "未检"
            if key == "reference_bound":
                missing = [f for f in ("ref_a", "ref_b")
                           if not media.resolve(shot.get(f) or "")]
                passed = not missing
                note = "槽 A/B 均就位" if passed else "参考槽缺失：" + "、".join(missing)
            elif key == "total_duration":
                rows = [r for q, r in qa.items() if q[0] == code and q[1] == "spec"]
                if rows:
                    passed = bool(rows[-1]["passed"]) and "无成片" not in (rows[-1]["note"] or "")
                    note = rows[-1]["note"] or ""
            else:
                for qk, mapped in QA_TO_METRIC.items():
                    if key not in mapped:
                        continue
                    row = qa.get((code, qk))
                    if not row:
                        continue
                    if qk == "spec" and not row["passed"]:
                        bad = _spec_failures(row["note"])
                        if key in bad:
                            passed, note = False, row["note"] or "规格不符"
                        elif passed is None:
                            passed, note = True, row["note"] or "规格通过"
                    elif not row["passed"]:
                        passed, note = False, row["note"] or qk + " 未通过"
                    elif passed is None:
                        passed, note = True, row["note"] or qk + " 通过"
            results.append({
                "shot": code, "key": key, "label": metric["label"],
                "type": metric["type"], "threshold": metric["threshold"],
                "on_fail": metric["on_fail"], "passed": passed, "note": note,
            })
    return {
        "results": results,
        "hard_fail": [r for r in results if r["type"] == "hard" and r["passed"] is False],
        "soft_fail": [r for r in results if r["type"] == "soft" and r["passed"] is False],
        "unchecked": [r for r in results if r["passed"] is None],
    }


def check_export(project_id, shot_codes=None):
    """出包前调用：硬指标 FAIL 一律拦截，软指标只返回告警。

    shot_codes 用于按集出包：只校验这一集的镜头，不因为别集未完成而挡住。
    """
    ev = evaluate(project_id, shot_codes)
    if ev["hard_fail"]:
        detail = "；".join(f"{r['shot']} {r['label']}（{r['note'][:80]}）"
                          for r in ev["hard_fail"][:6])
        db.audit("export_blocked", project_id, detail={"count": len(ev["hard_fail"])})
        raise GateError("质检硬指标未通过，出包被阻断：" + detail)
    return {"ok": True, "warn": ev["soft_fail"], "unchecked": len(ev["unchecked"])}
