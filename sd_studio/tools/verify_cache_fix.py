#!/usr/bin/env python
"""18.7.6 方案 A 验收脚本：验证 .pt 是否整段保存、batch 是否与直出同画面。

背景：H3SaveConditioning 未声明 INPUT_IS_LIST 时，ComfyUI 会把多段
CONDITIONING 展开，一次保存被调用 N 次、每次覆盖同名 .pt，最后只剩最后
一段（无文本 token），batch 因此等于「无提示词生成」。

用法（必须用 ComfyUI 自带 python，脚本要 import torch 读 .pt）：
    "C:/Users/Administrator/ComfyUI-Installs/ComfyUI/ComfyUI/.venv/Scripts/python.exe" \
        sd_studio/tools/verify_cache_fix.py --shot E01_S02

参数：
    --shot CODE        要验证的镜头，默认 E01_S02
    --ref PATH         直出参考成片，默认 成片_E01/<shot>_生产_608x1056.mp4
    --skip-preencode   不重跑预编码，直接检查现有 .pt 并跑 batch
    --skip-batch       只跑预编码 + 检查 .pt
    --timeout SEC      单个任务等待上限，默认 1800
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import comfy, compiler, config, db  # noqa: E402


def _shot_row(code):
    row = db.one("SELECT * FROM shots WHERE code=? ORDER BY id DESC LIMIT 1", (code,))
    if not row:
        raise SystemExit(f"没有这个镜头: {code}")
    return row


def _project(pid):
    row = db.one("SELECT * FROM projects WHERE id=?", (pid,))
    if not row:
        raise SystemExit(f"没有这个项目: {pid}")
    return row


def _wait(prompt_id, label, timeout):
    """轮询 /history 直到任务结束，返回 history 条目。"""
    t0 = time.time()
    last = ""
    while time.time() - t0 < timeout:
        hist = comfy.history(prompt_id)
        item = hist.get(prompt_id)
        if item:
            status = item.get("status") or {}
            state = status.get("status_str", "")
            if state == "success":
                print(f"[{label}] 完成，耗时 {time.time() - t0:.0f}s")
                return item
            if state == "error":
                msgs = [m for m in status.get("messages", []) if m[0] == "execution_error"]
                detail = json.dumps(msgs[-1][1], ensure_ascii=False)[:800] if msgs else "见 ComfyUI 控制台"
                raise SystemExit(f"[{label}] 执行失败: {detail}")
        q = comfy.queue()
        running = [x[1] for x in q.get("queue_running", [])]
        now = "running" if prompt_id in running else "queued"
        if now != last:
            print(f"[{label}] {now} ({time.time() - t0:.0f}s)")
            last = now
        time.sleep(5)
    raise SystemExit(f"[{label}] 超时 {timeout}s")


def _submit(api, label):
    ok, errors = compiler.validate_prompt(api, comfy.object_info())
    if not ok:
        raise SystemExit(f"[{label}] 工作流校验失败:\n  " + "\n  ".join(errors[:8]))
    res = comfy.submit(api)
    pid = res["prompt_id"]
    print(f"[{label}] 已提交 {pid}，节点数 {len(api['prompt'])}")
    return _wait(pid, label, _args.timeout)


def _outputs(item):
    """把 history.outputs 里所有产物解析成本地绝对路径。"""
    found = []
    for node_id, out in (item.get("outputs") or {}).items():
        for bucket in ("gifs", "videos", "images"):
            for f in out.get(bucket) or []:
                name = f.get("filename")
                if not name:
                    continue
                sub = f.get("subfolder") or ""
                base = config.COMFY_OUTPUT if f.get("type", "output") == "output" else config.COMFY_INPUT
                found.append(os.path.join(base, sub, name))
    if not found:
        # ComfyUI 0.46 + INPUT_IS_LIST 剥层后，H3SaveVideo 的产物未上报到
        # history.outputs（实测 outputs={} 但文件已落盘）。按验收脚本约定的
        # 输出前缀兜底查找，避免把成功任务误判为「没有产物」。
        hits = []
        root = os.path.join(config.COMFY_OUTPUT, "短剧", "生产", "verify_cache")
        if os.path.isdir(root):
            for fn in os.listdir(root):
                if fn.lower().endswith((".mp4", ".webm", ".mov")):
                    hits.append(os.path.join(root, fn))
        found = sorted(hits, key=os.path.getmtime, reverse=True)
    return found


def inspect_pt(code):
    """检查 .pt 里的段数与 tags 分布，判断文本是否还在。"""
    import torch

    path = os.path.join(config.COMFY_OUTPUT, "h3_cond_cache", code + ".pt")
    if not os.path.isfile(path):
        raise SystemExit(f"缓存不存在: {path}")
    size = os.path.getsize(path) / (1024 * 1024)
    mtime = time.strftime("%H:%M:%S", time.localtime(os.path.getmtime(path)))
    data = torch.load(path, map_location="cpu", weights_only=False)
    meta = data.get("metadata") or {}
    cond = data.get("conditioning")
    segs = cond if isinstance(cond, list) else [cond]
    print(f"\n=== {code}.pt  {size:.1f} MB  写入于 {mtime} ===")
    print(f"metadata: {json.dumps(meta, ensure_ascii=False)}")
    print(f"segments: {len(segs)}")
    total = 0
    tags_hist = {}
    for i, seg in enumerate(segs):
        t = seg[0] if isinstance(seg, (list, tuple)) else seg
        extra = seg[1] if isinstance(seg, (list, tuple)) and len(seg) > 1 else {}
        shape = tuple(getattr(t, "shape", ()))
        total += shape[1] if len(shape) > 1 else 0
        tagv = extra.get("minimax_token_tags") if isinstance(extra, dict) else None
        hist = {}
        if hasattr(tagv, "unique"):
            u, c = tagv.unique(return_counts=True)
            hist = {int(k): int(v) for k, v in zip(u.tolist(), c.tolist())}
            for k, v in hist.items():
                tags_hist[k] = tags_hist.get(k, 0) + v
        keys = sorted(extra.keys()) if isinstance(extra, dict) else []
        print(f"  seg{i}: shape={shape} tags={hist} keys={keys}")
    print(f"total tokens: {total}  tags 汇总: {tags_hist}")
    # 18.7.7 修正：修复后用 PrimitiveStringMultiline，正确形态是「1 段 / ~260 文本 token」。
    # 旧坏形态是 easy promptLine 按行拆 6 段、被覆盖到只剩最后一段（约 29 个文本 token）。
    # 所以不能用段数判定，要看 tag=1（文本 token）的数量。
    text_tokens = tags_hist.get(1, 0)
    verdict = "OK" if text_tokens >= 200 else f"BAD(文本 token 仅 {text_tokens}，疑似旧行为)"
    print(f"内容判定: {verdict}（文本 token={text_tokens}，阈值 200）")
    return {"segments": len(segs), "total": total, "text_tokens": text_tokens,
            "tags": tags_hist, "size_mb": round(size, 1), "verdict": verdict}


def _ssim(a, b):
    """ffmpeg ssim，返回 (all, y)。"""
    if not (os.path.isfile(a) and os.path.isfile(b)):
        return None
    cmd = ["ffmpeg", "-hide_banner", "-i", b, "-i", a, "-lavfi", "ssim", "-f", "null", "-"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    m = re.search(r"SSIM.*?All:([\d.]+).*?Y:([\d.]+)", r.stderr)
    if not m:
        return None
    return float(m.group(1)), float(m.group(2))


def _frame(video, at=1.0):
    """抽一帧存到项目 tmp，返回路径。"""
    if not os.path.isfile(video):
        return None
    out = os.path.join(config.DATA, "verify_frames")
    os.makedirs(out, exist_ok=True)
    png = os.path.join(out, os.path.splitext(os.path.basename(video))[0] + f"_{at:g}s.png")
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(at), "-i", video,
         "-frames:v", "1", png],
        check=False,
    )
    return png if os.path.isfile(png) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shot", default="E01_S02")
    ap.add_argument("--ref", default="")
    ap.add_argument("--skip-preencode", action="store_true")
    ap.add_argument("--skip-batch", action="store_true")
    ap.add_argument("--timeout", type=int, default=1800)
    global _args
    _args = ap.parse_args()

    shot = _shot_row(_args.shot)
    project = _project(shot["project_id"])
    ref = _args.ref or os.path.join(
        os.path.dirname(ROOT), "成片_E01", f"{_args.shot}_生产_608x1056.mp4"
    )
    print(f"镜头 {_args.shot} / 项目 {project['name']} / seed={project.get('seed')}")
    print(f"参考成片: {ref} ({'存在' if os.path.isfile(ref) else '缺失'})")

    if not _args.skip_preencode:
        # 同名 .pt 会被覆盖写（overwrite 默认 True），但先挪走一份保留现场。
        cache = os.path.join(config.COMFY_OUTPUT, "h3_cond_cache", _args.shot + ".pt")
        if os.path.isfile(cache) and os.path.getsize(cache) > 0:
            bak = cache + ".bak_" + time.strftime("%Y%m%d_%H%M%S")
            shutil.move(cache, bak)
            print(f"旧缓存已备份: {os.path.basename(bak)}")
        api = compiler.compile_preencode(project, [shot])
        _submit(api, "preencode")

    info = inspect_pt(_args.shot)
    if _args.skip_batch:
        print("\n结果:", json.dumps(info, ensure_ascii=False))
        return

    api = compiler.compile_batch(project, [shot])
    # 输出到独立目录，避免覆盖正式成片。
    ver = api.setdefault("_sd_studio", {})
    for node in api["prompt"].values():
        if node.get("class_type") == "H3ShotNameByIndex":
            node["inputs"]["prefix"] = "短剧/生产/verify_cache"
    item = _submit(api, "batch")
    outs = _outputs(item)
    print("batch 产物:", outs)
    video = next((p for p in outs if p.lower().endswith((".mp4", ".webm", ".mov"))), None)
    if not video:
        raise SystemExit("batch 没有产出视频，看上面 outputs")

    ssim = _ssim(ref, video)
    print(f"\n=== 对照（{_args.shot}）===")
    print(f"直出: {ref}")
    print(f"批量: {video}")
    if ssim:
        print(f"SSIM All={ssim[0]:.4f} Y={ssim[1]:.4f}")
    frame_a, frame_b = _frame(ref), _frame(video)
    print(f"抽帧: {frame_a} | {frame_b}")
    print("\n结果:", json.dumps({"pt": info, "batch": video, "ssim": ssim, "frames": [frame_a, frame_b]},
                                ensure_ascii=False))


if __name__ == "__main__":
    main()
