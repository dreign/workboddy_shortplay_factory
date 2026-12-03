"""逐镜响度对齐（FR-6.2）：两遍 loudnorm，目标 -18 LUFS / TP <= -1 dBTP。

为什么两遍：单遍 loudnorm 在动态模式下会被真峰值限制拖住，输出往往停在
-11 LUFS 左右（实测 E01_S02：input_i=-8.39，output_i=-11.00）。
第一遍先量出 measured_I / TP / LRA / thresh / offset，第二遍以
linear=true 传入这些值，才能把整段按固定增益推到目标响度，且不会引入
逐帧变化的压缩 artifacts。

视频流用 -c:v copy，只重编码音频；失败时原文件保持不变。
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess

from . import config, db

FFMPEG = shutil.which("ffmpeg")

TARGET_LUFS = -18.0
MAX_TP = -1.0
TARGET_LRA = 11.0
TOLERANCE = 0.7          # 已有 +-0.7 LUFS 容差，不再重复重编码


def _run(cmd, timeout=240):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout or "", p.stderr or ""
    except Exception as e:
        return -1, "", str(e)


def analyze(path):
    """第一遍：返回 loudnorm 的 measured_* 字典，失败返回 {'error': ...}。"""
    if not FFMPEG or not path or not os.path.isfile(path):
        return {"error": "ffmpeg 不可用或文件不存在"}
    cmd = [
        FFMPEG, "-hide_banner", "-nostats", "-i", path,
        "-af", f"loudnorm=I={TARGET_LUFS}:TP={MAX_TP}:LRA={TARGET_LRA}:print_format=json",
        "-f", "null", "-",
    ]
    code, _out, err = _run(cmd)
    pos = err.rfind("{")
    if pos < 0:
        return {"error": (err.strip().splitlines() or [f"ffmpeg exit {code}"])[-1][:200]}
    try:
        data = json.loads(err[pos:err.rfind("}") + 1])
    except Exception as e:
        return {"error": "解析响度测量失败: " + str(e)[:120]}
    need = ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")
    if any(k not in data for k in need):
        return {"error": "响度测量缺字段: " + ",".join(k for k in need if k not in data)}
    return {k: float(data[k]) for k in need}


def normalize_cmd(path, out, stats):
    """第二遍命令，单独暴露便于单测与人工复核。"""
    filt = (
        f"loudnorm=I={TARGET_LUFS}:TP={MAX_TP}:LRA={TARGET_LRA}:linear=true"
        f":measured_I={stats['input_i']}:measured_TP={stats['input_tp']}"
        f":measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}"
        f":offset={stats['target_offset']}:print_format=summary"
    )
    return [
        FFMPEG, "-y", "-loglevel", "error", "-i", path,
        "-af", filt, "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart", out,
    ]


def is_aligned(stats):
    return (abs(stats.get("input_i", -999) - TARGET_LUFS) <= TOLERANCE
            and stats.get("input_tp", 0) <= MAX_TP)


def align(path, shot_code="", force=False, project_id=None, task_id=None):
    """原地对齐一镜。返回 status: aligned / already / error。"""
    if not FFMPEG or not path or not os.path.isfile(path):
        return {"status": "error", "error": "ffmpeg 不可用或文件不存在", "shot": shot_code}
    stats = analyze(path)
    if stats.get("error"):
        return {"status": "error", "error": stats["error"], "shot": shot_code}
    before = {"I": stats["input_i"], "TP": stats["input_tp"]}
    if is_aligned(stats) and not force:
        return {"status": "already", "shot": shot_code, "before": before,
                "note": f"I={stats['input_i']} LUFS · TP={stats['input_tp']} dBTP（已达标）"}

    tmp = path + ".loudnorm.tmp.mp4"
    code, _o, err = _run(normalize_cmd(path, tmp, stats))
    if code != 0 or not os.path.isfile(tmp) or os.path.getsize(tmp) < 1024:
        if os.path.isfile(tmp):
            os.remove(tmp)
        return {"status": "error", "shot": shot_code, "before": before,
                "error": (err.strip().splitlines() or [f"ffmpeg exit {code}"])[-1][:200]}
    os.replace(tmp, path)
    after = analyze(path)
    res = {
        "status": "aligned", "shot": shot_code, "before": before,
        "after": {"I": after.get("input_i"), "TP": after.get("input_tp")},
        "note": f"I {before['I']}→{after.get('input_i')} LUFS · TP {before['TP']}→{after.get('input_tp')} dBTP",
    }
    db.audit("audio_aligned", project_id, task_id, res)
    return res
