"""Minimal ComfyUI HTTP client using only the standard library."""
from __future__ import annotations

import json
import mimetypes
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

from . import config

_cache = {"object_info": None, "ts": 0}
# 队列信息给界面轮询用（2.5s 一次），短缓存避免每个请求都去打 ComfyUI
_qcache = {"ts": 0.0, "data": None}


class ComfyError(RuntimeError):
    pass


def _request(method, path, payload=None, timeout=30, headers=None):
    url = config.COMFY_URL + path
    data = None
    hdr = dict(headers or {})
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        hdr["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=hdr, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        raise ComfyError(f"HTTP {e.code} {path}: {body[:600]}") from e
    except urllib.error.URLError as e:
        raise ComfyError(f"无法连接 ComfyUI {url}: {e}") from e


def health():
    try:
        stats = _request("GET", "/system_stats", timeout=8)
        return {"ok": True, "stats": stats}
    except ComfyError as e:
        return {"ok": False, "error": str(e)}


def object_info(force=False):
    now = time.time()
    if (
        not force
        and _cache["object_info"] is not None
        and now - _cache["ts"] < 60
    ):
        return _cache["object_info"]
    data = _request("GET", "/object_info", timeout=30)
    _cache["object_info"] = data
    _cache["ts"] = now
    return data


def submit(api, client_id=None):
    payload = {
        "prompt": api["prompt"],
        "client_id": client_id or "sd_studio_" + uuid.uuid4().hex[:8],
    }
    result = _request("POST", "/prompt", payload, timeout=30)
    if "prompt_id" not in result:
        raise ComfyError("提交失败，响应中没有 prompt_id: " + str(result)[:500])
    return result


def history(prompt_id):
    return _request("GET", "/history/" + urllib.parse.quote(prompt_id), timeout=20)


def queue():
    return _request("GET", "/queue", timeout=20)


def interrupt():
    return _request("POST", "/interrupt", {}, timeout=20)


def queue_state(prompt_id):
    """'running' / 'pending' / None。撤任务时先分清在哪个队列，别误伤别人的任务。

    以前取消一律发 /interrupt，而 /interrupt 打断的是"当前正在跑的那一个"——
    如果自己的任务还在排队，被打断的其实是别人提交的活儿。
    """
    if not prompt_id:
        return None
    try:
        q = queue()
    except ComfyError:
        return None
    for key, state in (("queue_running", "running"), ("queue_pending", "pending")):
        for it in q.get(key) or []:
            if isinstance(it, (list, tuple)) and len(it) > 1 and it[1] == prompt_id:
                return state
    return None


def _client_of(item):
    """队列项是 [no, prompt_id, prompt, extra_data, outputs]，client_id 在 extra_data 里。"""
    if not isinstance(item, (list, tuple)) or len(item) < 4:
        return ""
    extra = item[3]
    if not isinstance(extra, dict):
        return ""
    return str(extra.get("client_id") or "")


def queue_info(ttl=2.0, prefix="sd_studio"):
    """ComfyUI 队列现状：整体运行/排队数，以及其中有多少是本工作室提交的。

    ComfyUI 的 /queue 只有 queue_running / queue_pending 两个列表，没有累计完成数；
    完成数由流水线自己记（runs.done），这里只负责"当下排队了多少"。
    """
    now = time.time()
    if _qcache["data"] is not None and now - _qcache["ts"] < ttl:
        return _qcache["data"]
    info = {
        "ok": False, "running": 0, "pending": 0, "total": 0,
        "ours": 0, "ours_running": 0, "ours_pending": 0,
        "error": None, "at": round(now, 3),
    }
    try:
        q = queue()
    except ComfyError as e:
        info["error"] = str(e)[:200]
        _qcache.update({"ts": now, "data": info})
        return info
    run = [x for x in (q.get("queue_running") or []) if isinstance(x, (list, tuple))]
    pend = [x for x in (q.get("queue_pending") or []) if isinstance(x, (list, tuple))]
    info["running"] = len(run)
    info["pending"] = len(pend)
    info["total"] = len(run) + len(pend)
    info["ours_running"] = sum(1 for it in run if _client_of(it).startswith(prefix))
    info["ours_pending"] = sum(1 for it in pend if _client_of(it).startswith(prefix))
    info["ours"] = info["ours_running"] + info["ours_pending"]
    info["ok"] = True
    _qcache.update({"ts": now, "data": info})
    return info


def cancel(prompt_id):
    """尽量干净地撤掉一个 prompt：排队中的从队列删除，运行中的才发中断。"""
    state = queue_state(prompt_id)
    try:
        if state == "pending":
            _request("POST", "/queue", {"delete": [prompt_id]}, timeout=10)
            return "deleted"
        if state == "running":
            _request("POST", "/interrupt", {}, timeout=10)
            return "interrupted"
    except ComfyError:
        return "error"
    return "absent"


def upload_image(path, subfolder="", overwrite=True, name=None):
    """上传任意文件到 ComfyUI input。

    接口名叫 /upload/image，但 ComfyUI 按扩展名猜类型，音频/文本一样收；
    改名靠 multipart 里的 filename，不必先复制临时文件。
    """
    if not os.path.isfile(path):
        raise ComfyError("文件不存在: " + path)
    boundary = "----sdstudio" + uuid.uuid4().hex
    filename = name or os.path.basename(path)
    ctype = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    with open(path, "rb") as f:
        content = f.read()
    parts = []
    for key, value in (
        ("type", "input"),
        ("subfolder", subfolder),
        ("overwrite", "true" if overwrite else "false"),
    ):
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{key}\"\r\n\r\n{value}\r\n".encode()
        )
    parts.append(
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="image"; filename="{filename}"\r\n'
            f"Content-Type: {ctype}\r\n\r\n"
        ).encode()
        + content
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    body = b"".join(parts)
    req = urllib.request.Request(
        config.COMFY_URL + "/upload/image",
        data=body,
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Content-Length": str(len(body)),
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        raise ComfyError(
            "上传失败 HTTP %d: %s" % (e.code, e.read().decode("utf-8", "replace")[:400])
        ) from e
    except urllib.error.URLError as e:
        raise ComfyError("上传失败: " + str(e)) from e


def history_status(prompt_id):
    """Return (done, state, outputs, error)."""
    try:
        h = history(prompt_id)
    except ComfyError:
        return (False, "query_error", {}, "")
    entry = h.get(prompt_id)
    if not entry:
        return (False, "pending", {}, "")
    status = entry.get("status", {})
    state = status.get("status_str", "unknown")
    if state in ("error", "interrupt"):
        messages = status.get("messages", [])
        detail = json.dumps(messages, ensure_ascii=False)[:1200]
        return (True, state, {}, detail)
    if status.get("completed"):
        return (True, "success", entry.get("outputs", {}), "")
    return (False, state, entry.get("outputs", {}), "")
