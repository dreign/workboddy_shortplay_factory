"""本机 ComfyUI 进程看护：探活、拉起、卡死重启。

一键直出要连着跑几个小时，ComfyUI 中途崩一次，整条流水线就停在那儿等一个
永远不会回来的 prompt。这个模块只做三件事：

1. ``find_launch()`` 把「怎么启动 ComfyUI」还原成一条参数列表。命令行与 Comfy
   Desktop 实际在跑的那条一致（从进程命令行抄下来的），但用列表传给 Popen，
   不拼 shell 字符串：带空格的路径拼字符串会被截断，之前就踩过
   ``--extra-model-paths-config C:\\...\\AppData\\Roaming\\Comfy`` 的坑。
2. ``start()`` 用独立进程组拉起，日志落到 data/logs/，本进程退出后 ComfyUI 仍在。
3. ``ensure()`` 探活失败时先看端口被谁占着：占着却不应答 = 卡死，先 taskkill 再拉起；
   端口空着 = 进程没了，直接拉起。起来后等到 /object_info 可用才返回。

重启有冷却时间与次数上限（config.COMFY_RESTART_COOLDOWN / 调用方计数），
避免 ComfyUI 因为模型缺失之类的问题起不来时被无限重启刷屏。
"""
from __future__ import annotations

import glob
import os
import subprocess
import threading
import time

from . import comfy, config

_lock = threading.Lock()

_state = {
    "restarts": 0,       # 本次服务运行以来重启成功次数
    "last_at": 0.0,      # 上次重启时间戳
    "last_error": "",
    "last_action": "none",
    "pid": None,
    "log": "",
    "starting": False,
}

# 端口探测是几秒一次的事，缓存一下，别让界面每 2 秒都去 taskkill 一遍 netstat
_port_cache = {"ts": 0.0, "pids": []}


class LaunchError(RuntimeError):
    pass


def _model_yaml():
    """模型路径 yaml：环境变量优先，否则取 Comfy Desktop 实例目录里最新的那份。"""
    if config.COMFY_MODEL_YAML:
        return config.COMFY_MODEL_YAML
    home = os.path.expanduser("~")
    cands = glob.glob(os.path.join(
        home, "AppData", "Roaming", "Comfy Desktop", "instance-model-paths", "*.yaml"))
    if not cands:
        cands = glob.glob(os.path.join(
            home, "AppData", "Roaming", "ComfyUI", "extra_model_paths.yaml"))
    if not cands:
        fallback = os.path.join(config.COMFY_ROOT, "factory_paths.yaml")
        return fallback if os.path.isfile(fallback) else ""
    return max(cands, key=os.path.getmtime)


def build_cmd():
    """返回 (args, cwd, log_path)。args 是列表，带空格的路径天然安全。"""
    exe, main, cwd = config.COMFY_EXE, config.COMFY_MAIN, config.COMFY_CWD
    missing = [p for p in (exe, main, cwd) if not os.path.exists(p)]
    if missing:
        raise LaunchError("ComfyUI 启动路径不存在：" + "；".join(missing))
    args = [
        exe, "-s", main,
        "--feature-flag", "show_signin_button=true",
        "--feature-flag", "enable_telemetry=true",
        "--enable-assets", "--enable-manager",
    ]
    yaml = _model_yaml()
    if yaml and os.path.isfile(yaml):
        args += ["--extra-model-paths-config", yaml]
    args += [
        "--input-directory", config.COMFY_INPUT,
        "--output-directory", config.COMFY_OUTPUT,
    ]
    os.makedirs(config.COMFY_LOG_DIR, exist_ok=True)
    log = os.path.join(
        config.COMFY_LOG_DIR, "comfyui_" + time.strftime("%Y%m%d_%H%M%S") + ".log")
    return args, cwd, log


def parse_listening(text, port):
    """从 netstat -ano 的输出里挑出监听指定端口的 PID。

    ```
      TCP    127.0.0.1:8188    0.0.0.0:0    LISTENING    19972
    ```
    """
    pids = []
    want = ":" + str(port)
    for line in (text or "").splitlines():
        parts = line.split()
        if len(parts) < 5 or parts[0].upper() != "TCP":
            continue
        if not parts[1].endswith(want):
            continue
        if parts[3].upper() != "LISTENING":
            continue
        if parts[4].isdigit() and parts[4] not in pids:
            pids.append(parts[4])
    return pids


def port_pids(port=8188, force=False):
    now = time.time()
    if not force and now - _port_cache["ts"] < 5:
        return list(_port_cache["pids"])
    pids = []
    try:
        # 不能传 text=True：中文 Windows 的 netstat 输出是 GBK，按 UTF-8 解码会在
        # 读线程里抛 UnicodeDecodeError，结果永远拿不到 PID（卡死的进程也就杀不掉）。
        # 这里只要 ASCII 部分（TCP / 地址 / LISTENING / PID），坏字节忽略即可。
        raw = subprocess.run(
            ["netstat", "-ano", "-p", "TCP"],
            capture_output=True, timeout=15,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout
        out = raw.decode("utf-8", "ignore") if isinstance(raw, bytes) else raw
        pids = parse_listening(out, port)
    except Exception as e:  # netstat 不在 PATH / 权限不足：当作未知
        _state["last_error"] = "netstat 失败：" + str(e)
    _port_cache.update({"ts": now, "pids": pids})
    return pids


def _kill(pid):
    try:
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(pid)],
            capture_output=True, text=True, timeout=20,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return True
    except Exception as e:
        _state["last_error"] = "taskkill 失败：" + str(e)
        return False


def _alive():
    return bool(comfy.health().get("ok"))


def wait_ready(timeout=None):
    """等到 ComfyUI 能应答 /system_stats。返回 (ok, waited_seconds, error)。"""
    timeout = timeout or config.COMFY_READY_TIMEOUT
    start = time.time()
    while time.time() - start < timeout:
        if _alive():
            # object_info 缓存可能是上一代进程留下的；重启后强制刷一次
            try:
                comfy.object_info(force=True)
            except Exception:
                pass
            return True, round(time.time() - start, 1), ""
        time.sleep(3)
    return False, round(time.time() - start, 1), f"{timeout}s 内没能连上 ComfyUI"


def start():
    """拉起 ComfyUI（不等待就绪）。返回 pid。"""
    args, cwd, log = build_cmd()
    os.makedirs(os.path.dirname(log) or ".", exist_ok=True)
    env = dict(os.environ)
    env["PYTHONUNBUFFERED"] = "1"
    flags = 0
    if os.name == "nt":
        # 独立进程组 + 不带控制台：本进程退出/被关，ComfyUI 仍然在跑
        flags = (getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
                 | getattr(subprocess, "DETACHED_PROCESS", 0)
                 | getattr(subprocess, "CREATE_NO_WINDOW", 0))
    handle = open(log, "ab")
    try:
        # 日志开头留一行"谁在什么时候用什么命令拉起来的"，起不来时先看这里
        handle.write(("=== %s 拉起 ComfyUI ===\n%s\n"
                      % (time.strftime("%Y-%m-%d %H:%M:%S"), " ".join(args))).encode("utf-8"))
        handle.flush()
        p = subprocess.Popen(
            args, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
            stdout=handle, stderr=subprocess.STDOUT,
            creationflags=flags, close_fds=True,
        )
    except Exception as e:
        handle.close()
        raise LaunchError("拉起 ComfyUI 失败：" + str(e)) from e
    finally:
        try:
            handle.close()
        except Exception:
            pass
    _state.update({"pid": p.pid, "log": log, "last_error": ""})
    return p.pid


def ensure(reason=""):
    """挂了就拉起来。返回 {ok, action, waited, pid, log, error}。

    action: none（本来就活着）/ restarted / starting（另一个线程正在拉）/
    cooldown（刚重启过，等一等）/ disabled（环境变量关掉了自动拉起）/ error
    """
    h = comfy.health()
    if h.get("ok"):
        _state["last_action"] = "none"
        return {"ok": True, "action": "none", "pid": _state["pid"], "log": _state["log"]}

    if not config.COMFY_AUTO_RESTART:
        _state["last_action"] = "disabled"
        return {"ok": False, "action": "disabled",
                "error": "自动重启被 SD_STUDIO_NO_LAUNCH=1 关掉了"}

    with _lock:
        now = time.time()
        if _state["starting"]:
            return {"ok": False, "action": "starting"}
        if now - _state["last_at"] < config.COMFY_RESTART_COOLDOWN:
            return {"ok": False, "action": "cooldown",
                    "error": "距上次重启不足 %ds" % config.COMFY_RESTART_COOLDOWN,
                    "waited": round(now - _state["last_at"], 1)}
        _state["starting"] = True
        try:
            killed = []
            for pid in port_pids(force=True):
                if str(pid) == str(os.getpid()):
                    continue
                # 端口占着但健康检查不应答 → 进程卡死，先杀掉再起
                if _kill(pid):
                    killed.append(pid)
            if killed:
                # 等端口真的放开再拉，否则新进程会因端口占用直接退出
                for _ in range(20):
                    if not port_pids(force=True):
                        break
                    time.sleep(1)
                time.sleep(2)
            pid = start()
            _state.update({"last_at": time.time(), "last_action": "restarted"})
            ok, waited, err = wait_ready()
            if ok:
                _state["restarts"] += 1
                return {"ok": True, "action": "restarted", "pid": pid,
                        "waited": waited, "killed": killed, "log": _state["log"],
                        "reason": reason}
            _state["last_error"] = err
            return {"ok": False, "action": "error", "pid": pid,
                    "error": "已拉起但未就绪：" + err, "log": _state["log"],
                    "killed": killed}
        except LaunchError as e:
            _state["last_error"] = str(e)
            _state["last_action"] = "error"
            return {"ok": False, "action": "error", "error": str(e)}
        finally:
            _state["starting"] = False


def status():
    """给界面看的状态快照。"""
    return {
        "enabled": config.COMFY_AUTO_RESTART,
        "restarts": _state["restarts"],
        "last_at": (time.strftime("%H:%M:%S", time.localtime(_state["last_at"]))
                    if _state["last_at"] else ""),
        "last_action": _state["last_action"],
        "last_error": _state["last_error"][:200],
        "pid": _state["pid"],
        "log": _state["log"],
    }
