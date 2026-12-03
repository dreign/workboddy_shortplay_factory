"""成片 AI 显式标识（FR-11.1）：右下角烧录「AI 生成」角标。

标识直接烧进画面，而不是只写在 README——后者在二次分发时最容易丢。
视频流重编码、音频流 copy，因此不会破坏前面做的响度对齐。
"""
from __future__ import annotations

import os
import shutil
import subprocess

from . import db

FFMPEG = shutil.which("ffmpeg")

TEXT = "AI 生成"
FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def fontfile():
    for p in FONT_CANDIDATES:
        if os.path.isfile(p):
            return p
    return None


def _filter_font(path):
    """ffmpeg filter 里 Windows 盘符的冒号必须转义。"""
    return path.replace("\\", "/").replace(":", "\\:")


def stamp_cmd(path, out, text=TEXT):
    font = fontfile()
    if font:
        draw = (
            f"drawtext=fontfile='{_filter_font(font)}':text='{text}':"
            "fontcolor=white:fontsize=22:box=1:boxcolor=black@0.55:boxborderw=8:"
            "x=w-tw-20:y=h-th-20"
        )
    else:
        # 没有中文字体时退化为英文，保证标识不缺席
        draw = (
            "drawtext=text='AI GENERATED':fontcolor=white:fontsize=20:"
            "box=1:boxcolor=black@0.55:boxborderw=8:x=w-tw-20:y=h-th-20"
        )
    return [
        FFMPEG, "-y", "-loglevel", "error", "-i", path,
        "-vf", draw, "-c:a", "copy", "-movflags", "+faststart", out,
    ]


def stamp(path, shot_code="", project_id=None, task_id=None, force=False):
    """原地烧角标。幂等：备注里带 BRAND 标记时跳过，除非 force。"""
    if not FFMPEG or not path or not os.path.isfile(path):
        return {"status": "error", "error": "ffmpeg 不可用或文件不存在", "shot": shot_code}
    marker = os.path.join(os.path.dirname(path), "." + os.path.basename(path) + ".brand")
    if os.path.isfile(marker) and not force:
        return {"status": "already", "shot": shot_code, "note": "已烧录 AI 标识"}
    tmp = path + ".brand.tmp.mp4"
    try:
        p = subprocess.run(stamp_cmd(path, tmp), capture_output=True, text=True, timeout=240)
        err = p.stderr or ""
    except Exception as e:
        err, p = str(e), None
    if (not p or p.returncode != 0) or not os.path.isfile(tmp) or os.path.getsize(tmp) < 1024:
        if os.path.isfile(tmp):
            os.remove(tmp)
        return {"status": "error", "shot": shot_code,
                "error": (err.strip().splitlines() or ["ffmpeg 失败"])[-1][:200]}
    os.replace(tmp, path)
    with open(marker, "w", encoding="utf-8") as f:
        f.write("AI 生成 · " + db.now() + "\n")
    res = {"status": "stamped", "shot": shot_code, "text": TEXT, "marker": marker}
    db.audit("ai_branding", project_id, task_id, res)
    return res
