"""ComfyUI 看护回归测试：python tests/test_comfy_launch.py

覆盖：netstat 解析、启动命令行（带空格的路径不能被拆开）、健康时不动作、
自动拉起被关掉时的拒绝、重启冷却期内不重复拉。
"""
import os
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import comfy, comfy_launch, config  # noqa: E402

TMP = tempfile.mkdtemp(prefix="sdstudio_launch_")


def touch(*parts):
    full = os.path.join(TMP, *parts)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "wb") as f:
        f.write(b"x")
    return full


class LaunchTest(unittest.TestCase):
    def setUp(self):
        self._cfg = (config.COMFY_EXE, config.COMFY_MAIN, config.COMFY_CWD,
                     config.COMFY_MODEL_YAML, config.COMFY_LOG_DIR,
                     config.COMFY_AUTO_RESTART, config.COMFY_RESTART_COOLDOWN)
        self.exe = touch("ComfyUI", ".venv", "Scripts", "python.exe")
        self.main = touch("ComfyUI", "main.py")
        self.cwd = os.path.join(TMP, "ComfyUI")
        self.yaml = touch("Comfy Desktop", "instance-model-paths", "inst-1.yaml")
        config.COMFY_EXE = self.exe
        config.COMFY_MAIN = self.main
        config.COMFY_CWD = self.cwd
        config.COMFY_MODEL_YAML = self.yaml
        config.COMFY_LOG_DIR = os.path.join(TMP, "logs")
        config.COMFY_AUTO_RESTART = True
        config.COMFY_RESTART_COOLDOWN = 90
        self._health = comfy.health
        self._popen = comfy_launch.subprocess.Popen
        self._state = dict(comfy_launch._state)
        comfy_launch._state.update({"starting": False, "last_at": 0.0})
        self.spawned = []

    def tearDown(self):
        (config.COMFY_EXE, config.COMFY_MAIN, config.COMFY_CWD,
         config.COMFY_MODEL_YAML, config.COMFY_LOG_DIR,
         config.COMFY_AUTO_RESTART, config.COMFY_RESTART_COOLDOWN) = self._cfg
        comfy.health = self._health
        comfy_launch.subprocess.Popen = self._popen
        comfy_launch._state.clear()
        comfy_launch._state.update(self._state)

    def _fake_popen(self):
        spawned = self.spawned

        class Fake:
            def __init__(self, args, **kw):
                spawned.append((args, kw))
                self.pid = 4321

        return Fake

    def test_parse_listening(self):
        text = (
            "活动连接\n\n"
            "  协议  本地地址          外部地址        状态           PID\n"
            "  TCP    127.0.0.1:8188         0.0.0.0:0              LISTENING       19972\n"
            "  TCP    127.0.0.1:8188         127.0.0.1:50977        TIME_WAIT       0\n"
            "  TCP    0.0.0.0:8765           0.0.0.0:0              LISTENING       888\n"
            "  TCP    [::1]:8188             [::1]:52000            LISTENING       12345\n"
        )
        self.assertEqual(comfy_launch.parse_listening(text, 8188), ["19972", "12345"])
        self.assertEqual(comfy_launch.parse_listening("", 8188), [])
        self.assertEqual(comfy_launch.parse_listening("garbage", 8188), [])

    def test_port_pids_survives_gbk_output(self):
        """中文 Windows 的 netstat 是 GBK：按 UTF-8 解码会崩在读线程里，PID 反而拿不到。"""
        class R:
            stdout = ("活动连接\r\n  TCP    127.0.0.1:8188    0.0.0.0:0    LISTENING    19972\r\n"
                      .encode("gbk"))
        old = comfy_launch.subprocess.run
        comfy_launch.subprocess.run = lambda *a, **k: R()
        try:
            comfy_launch._port_cache["ts"] = 0
            self.assertEqual(comfy_launch.port_pids(8188, force=True), ["19972"])
        finally:
            comfy_launch.subprocess.run = old
            comfy_launch._port_cache["ts"] = 0

    def test_build_cmd_keeps_space_path_whole(self):
        args, cwd, log = comfy_launch.build_cmd()
        self.assertEqual(cwd, self.cwd)
        self.assertIn(self.yaml, args)            # 带空格的路径是独立一项，不被拆开
        self.assertIn("--extra-model-paths-config", args)
        self.assertEqual(args[args.index("--extra-model-paths-config") + 1], self.yaml)
        self.assertEqual(args[0], self.exe)
        self.assertIn(self.main, args)
        self.assertIn(config.COMFY_INPUT, args)
        self.assertIn(config.COMFY_OUTPUT, args)
        self.assertTrue(log.endswith(".log"))
        self.assertTrue(os.path.isdir(os.path.dirname(log)))

    def test_build_cmd_missing_paths(self):
        config.COMFY_EXE = os.path.join(TMP, "nope", "python.exe")
        with self.assertRaises(comfy_launch.LaunchError):
            comfy_launch.build_cmd()

    def test_start_uses_list_args(self):
        comfy_launch.subprocess.Popen = self._fake_popen()
        pid = comfy_launch.start()
        self.assertEqual(pid, 4321)
        self.assertEqual(len(self.spawned), 1)
        args, kw = self.spawned[0]
        self.assertIsInstance(args, list)
        self.assertEqual(args[0], self.exe)
        self.assertEqual(kw["cwd"], self.cwd)
        self.assertIn("stdout", kw)

    def test_ensure_noop_when_alive(self):
        comfy.health = lambda: {"ok": True}
        comfy_launch.subprocess.Popen = self._fake_popen()
        r = comfy_launch.ensure("test")
        self.assertTrue(r["ok"])
        self.assertEqual(r["action"], "none")
        self.assertEqual(self.spawned, [])

    def test_ensure_disabled(self):
        config.COMFY_AUTO_RESTART = False
        comfy.health = lambda: {"ok": False, "error": "down"}
        comfy_launch.subprocess.Popen = self._fake_popen()
        r = comfy_launch.ensure("test")
        self.assertFalse(r["ok"])
        self.assertEqual(r["action"], "disabled")
        self.assertEqual(self.spawned, [])

    def test_ensure_cooldown(self):
        comfy.health = lambda: {"ok": False, "error": "down"}
        comfy_launch.subprocess.Popen = self._fake_popen()
        comfy_launch._state["last_at"] = time.time() - 5   # 刚重启过 5s
        r = comfy_launch.ensure("test")
        self.assertFalse(r["ok"])
        self.assertEqual(r["action"], "cooldown")
        self.assertEqual(self.spawned, [])

    def test_status_shape(self):
        s = comfy_launch.status()
        for k in ("enabled", "restarts", "last_at", "last_action", "log"):
            self.assertIn(k, s)


if __name__ == "__main__":
    unittest.main(verbosity=2)
