"""跨进程 GPU 互斥锁（移植豆包短剧工厂 worker.py，旁路接入）.

为什么需要
----------
本系统 worker 单进程内已有 BUSY 锁串行，但「另一个 studio 进程 / 外部脚本
同时喂 ComfyUI」时会抢同一张卡（RTX 5080 Laptop 16GB），导致 OOM 或
两人任务交错。豆包项目用 gpu.lock 文件 + PID 复用防护解决，这里原样移植。

PID 复用防护（Windows 专项）
---------------------------
Windows 会回收 PID：一个旧 worker 退出后，同一个号可能发给 svchost。
只判「PID 还在不在」会把系统进程误当成作业还在跑，锁永远解不开。
所以锁文件同时记 (pid, born=进程创建时间 FILETIME, exe)，
校验时三者对不上就判定旧锁过期、直接接管，不需要人工删文件。

旁路原则（重要）
----------------
默认**关闭**：config.GPU_LOCK=0 时 hold() 是空上下文管理器，
出片链路一行都不变（包括 26 个回归测试）。只有显式设置
SD_STUDIO_GPU_LOCK=1 才启用跨进程互斥。同进程内可重入。

用法：
    with gpulock.hold("补首帧 E01"):
        ...占用 GPU 的工作...
"""
from __future__ import annotations

import contextlib
import ctypes
import json
import os
import sys
import time

from . import config

LOCK_FP = os.path.join(config.DATA, "gpu.lock")
_DEPTH = [0]


def _proc_info(pid):
    """(创建时间 FILETIME, exe 名)。拿不到返回 (None, "")。非 Windows 降级。"""
    if os.name != "nt":
        return (None, "")
    try:
        from ctypes import wintypes
        k = ctypes.windll.kernel32
        k.OpenProcess.restype = ctypes.c_void_p
        k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k.QueryFullProcessImageNameW.restype = wintypes.BOOL
        k.QueryFullProcessImageNameW.argtypes = [ctypes.c_void_p, wintypes.DWORD,
                                                 wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
        h = k.OpenProcess(0x1000, False, int(pid))   # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return (None, "")
        born = None
        c, e, kt, ut = (wintypes.FILETIME() for _ in range(4))
        if k.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(e),
                             ctypes.byref(kt), ctypes.byref(ut)):
            born = (c.dwHighDateTime << 32) | c.dwLowDateTime
        buf = ctypes.create_unicode_buffer(1024)
        n = wintypes.DWORD(1024)
        name = ""
        if k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)):
            name = os.path.basename(buf.value)
        k.CloseHandle(h)
        return (born, name)
    except Exception:
        return (None, "")


def _pid_alive(pid, born=None, exe=""):
    """持有者是否仍是「那个」活着的进程（而不是被复用了 PID 的别人）。"""
    if not pid:
        return False
    b, name = _proc_info(pid)
    if b is None and not name:
        # 查不到进程信息：Windows 下多半是已退出或权限不够；非 Windows
        # 用 /proc 或 os.kill(pid,0) 兜底
        if os.name != "nt":
            try:
                os.kill(int(pid), 0)
                return True
            except OSError:
                return False
        return False
    if born and b and abs(int(b) - int(born)) > 20_000_000:  # 2 秒，FILETIME 100ns
        return False
    if exe:
        return name.lower() == str(exe).lower()
    return not name or name.lower().startswith("python")


def status():
    """只读：当前锁状态，给 /api/health 展示。"""
    holder = None
    try:
        with open(LOCK_FP, encoding="utf-8") as f:
            holder = json.load(f)
    except Exception:
        holder = None
    if not holder:
        return {"enabled": bool(config.GPU_LOCK), "locked": False, "holder": None,
                "path": LOCK_FP}
    alive = _pid_alive(holder.get("pid"), holder.get("born"), holder.get("exe"))
    return {"enabled": bool(config.GPU_LOCK), "locked": bool(alive),
            "stale": not alive,
            "holder": {k: holder.get(k) for k in ("pid", "reason", "at", "exe")},
            "path": LOCK_FP}


def force_release():
    """手动清掉过期/残留锁（运维用）。返回是否真的删了文件。"""
    try:
        if os.path.isfile(LOCK_FP):
            os.remove(LOCK_FP)
            return True
    except Exception:
        pass
    return False


def _write(reason):
    with open(LOCK_FP, "w", encoding="utf-8") as f:
        json.dump({"pid": os.getpid(), "born": _proc_info(os.getpid())[0],
                   "exe": os.path.basename(sys.executable),
                   "at": time.strftime("%H:%M:%S"), "reason": reason}, f)


@contextlib.contextmanager
def hold(reason="", wait_s=None, log=None):
    """占用 GPU 的上下文；默认关闭时是 no-op，行为零变化。

    wait_s 超时后抛 RuntimeError，避免无限等待把队列卡死。
    """
    if not config.GPU_LOCK:
        yield {"acquired": False, "reason": "SD_STUDIO_GPU_LOCK=0（旁路）"}
        return
    if _DEPTH[0] > 0:                      # 同进程可重入
        _DEPTH[0] += 1
        try:
            yield {"acquired": True, "reentrant": True}
        finally:
            _DEPTH[0] -= 1
        return
    wait = config.GPU_LOCK_WAIT if wait_s is None else wait_s
    t0, last_say = time.time(), 0.0
    while True:
        holder = None
        try:
            with open(LOCK_FP, encoding="utf-8") as f:
                holder = json.load(f)
        except Exception:
            holder = None
        if not holder or not _pid_alive(holder.get("pid"), holder.get("born"), holder.get("exe")):
            break
        if time.time() - t0 > wait:
            raise RuntimeError(
                "GPU 被「%s」（PID %s，%s 开始）占着，已等 %.0f 秒，先停掉那个作业"
                % (holder.get("reason") or "作业", holder.get("pid"),
                   holder.get("at") or "?", time.time() - t0))
        if log and time.time() - last_say > 30:
            last_say = time.time()
            log("等待 GPU：%s（PID %s）还在跑" % (holder.get("reason") or "作业",
                                                holder.get("pid")))
        time.sleep(2)
    _write(reason)
    _DEPTH[0] = 1
    try:
        yield {"acquired": True, "reentrant": False, "reason": reason}
    finally:
        _DEPTH[0] = 0
        try:
            with open(LOCK_FP, encoding="utf-8") as f:
                h = json.load(f)
            if h.get("pid") == os.getpid():
                os.remove(LOCK_FP)
        except Exception:
            pass
