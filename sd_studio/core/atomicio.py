"""原子文件写入 + 按路径串行化（移植自 Toonflow packages/file 的 writeAtomic）。

面临的问题：首帧候选采用、任务落图、JSON 配置这些操作会被多个请求/线程同时碰到，
直接 open(path, 'w') 或 copy2 时进程被杀、磁盘满、并发写都会留下半文件，下游读到就崩。

做法：
  1. 同目录临时文件（.atomic-*.tmp）写完整再 os.replace(target) —— 读者要么看到旧文件，要么看到新文件；
  2. 进程内按 normalized absolute path 加 threading.Lock，串行化同一目标的读改写；
  3. 失败时清掉临时文件，不污染目标目录。

SQLite 里的状态本身有事务保护，这里只管磁盘上的图片 / JSON 文件。
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import threading

_LOCKS = {}
_LOCKS_GUARD = threading.Lock()


def _key(path):
    return os.path.normcase(os.path.abspath(os.fspath(path)))


def path_lock(path):
    """同一路径的读改写串行化；不同路径互不阻塞。"""
    key = _key(path)
    with _LOCKS_GUARD:
        lock = _LOCKS.get(key)
        if lock is None:
            lock = threading.RLock()   # 可重入：write_json 内部也拿同一把锁
            _LOCKS[key] = lock
        return lock


def write_bytes(path, data):
    """原子写字节：先写同目录临时文件，再 os.replace 提交。"""
    path = os.fspath(path)
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".atomic-", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return path


def write_json(path, obj, indent=2):
    data = json.dumps(obj, ensure_ascii=False, indent=indent).encode("utf-8")
    with path_lock(path):
        return write_bytes(path, data)


def copy_file(src, dst):
    """原子复制：目标要么不存在，要么是完整副本。"""
    src, dst = os.fspath(src), os.fspath(dst)
    folder = os.path.dirname(os.path.abspath(dst))
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".atomic-", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "wb") as fout, open(src, "rb") as fin:
            shutil.copyfileobj(fin, fout)
            fout.flush()
            os.fsync(fout.fileno())
        os.replace(tmp, dst)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return dst
