"""HTTP 接口与闸门回归测试：python tests/test_api.py"""
import json
import os
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import config  # noqa: E402

TMP = tempfile.mkdtemp(prefix="sdstudio_test_")
config.DB_PATH = os.path.join(TMP, "studio.db")
config.EXPORTS = os.path.join(TMP, "exports")
config.COMFY_INPUT = os.path.join(TMP, "input")   # reference_bound 闸门要能找到参考图
os.makedirs(config.EXPORTS, exist_ok=True)
os.makedirs(config.COMFY_INPUT, exist_ok=True)
for _fn in ("a.png", "b.png", "c.png"):
    with open(os.path.join(config.COMFY_INPUT, _fn), "wb") as _f:
        _f.write(b"\x89PNG\r\n\x1a\n")
PORT = 8766
BASE = f"http://127.0.0.1:{PORT}"

from core import comfy, db, worker  # noqa: E402

CACHE = os.path.join(os.environ.get("TEMP", "/tmp"), "comfy_object_info_live.json")
with open(CACHE, encoding="utf-8") as f:
    _OI = json.load(f)
comfy.object_info = lambda force=False: _OI
comfy.submit = lambda api, client_id=None: {"prompt_id": "fake_" + str(int(time.time() * 1000))}
comfy.history_status = lambda pid: (True, "success", {"9": {"gifs": []}}, "")

import app  # noqa: E402


def req(method, path, body=None):
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    r = urllib.request.Request(
        BASE + path, data=data, method=method,
        headers={"Content-Type": "application/json"} if data else {},
    )
    try:
        with urllib.request.urlopen(r, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.init()
        worker.start()
        cls.server = ThreadingHTTPServer(("127.0.0.1", PORT), app.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        worker.stop()
        if worker._thread and worker._thread.is_alive():
            worker._thread.join(timeout=5)   # 避免别的用例改 DB_PATH 时后台线程还在写
        cls.server.shutdown()
        cls.server.server_close()

    def test_full_flow(self):
        code, r = req("POST", "/api/projects", {"name": "回归测试", "episode": "E01", "seed": 42})
        self.assertEqual(code, 200, r)
        pid = r["project"]["id"]

        shots = [
            {"code": f"E01_S{i:02d}", "seconds": 5, "body": "角色对视",
             "dialogue": "你来了", "soundscape": "雨声", "ref_a": "a.png",
             "ref_b": "b.png", "ref_scene": "c.png"}
            for i in range(1, 4)
        ]
        code, r = req("POST", "/api/shots", {"project_id": pid, "shots": shots})
        self.assertEqual(code, 200, r)
        self.assertEqual(len(r["shots"]), 3)
        shot_id = r["shots"][0]["id"]

        code, r = req("POST", "/api/compile", {"project_id": pid, "kind": "preview"})
        self.assertEqual(code, 200, r)
        self.assertTrue(r["ok"], r["errors"])

        # 闸门：未批准预览时生产任务必须被拒绝
        code, r = req("POST", "/api/tasks", {"project_id": pid, "kind": "preencode"})
        self.assertEqual(code, 409, r)

        code, r = req("POST", "/api/tasks", {"project_id": pid, "kind": "preview", "shot_code": "E01_S01"})
        self.assertEqual(code, 200, r)
        tid = r["task"]["id"]
        self._wait(tid)
        code, r = req("POST", f"/api/tasks/{tid}/approve", {})
        self.assertEqual(code, 200, r)

        code, r = req("POST", "/api/tasks", {"project_id": pid, "kind": "preencode"})
        self.assertEqual(code, 200, r)
        self._wait(r["task"]["id"])
        # 批量默认停用（18.7.7 已修语义，但配方/耗时无优势，见 R1），必须被拦住
        code, r = req("POST", "/api/tasks", {"project_id": pid, "kind": "batch"})
        self.assertEqual(code, 409, r)
        self.assertIn("批量出片已停用", r["error"])
        # 打开开关后链路本身仍要能走通（修好整段保存后就是这个路径）
        config.ALLOW_BATCH = True
        try:
            code, r = req("POST", "/api/tasks", {"project_id": pid, "kind": "batch"})
            self.assertEqual(code, 200, r)
            self._wait(r["task"]["id"])
        finally:
            config.ALLOW_BATCH = False

        code, r = req("POST", "/api/qa", {
            "project_id": pid, "shot_code": "E01_S01", "task_id": tid,
            "items": [{"key": k, "passed": True, "note": ""} for k in
                      ("identity", "av_sync", "loudness", "clean_frame", "spec")],
        })
        self.assertEqual(code, 200, r)
        self.assertEqual(r["passed"], 5)

        code, r = req("GET", "/api/export?project_id=" + pid)
        self.assertEqual(code, 200, r)
        self.assertTrue(os.path.isfile(r["path"]))
        self.assertGreater(r["size"], 100)

    def _wait(self, tid):
        for _ in range(40):
            code, t = req("GET", "/api/tasks/" + tid)
            if t.get("status") in ("success", "failed", "cancelled"):
                self.assertEqual(t["status"], "success", t.get("error"))
                return
            time.sleep(0.25)
        self.fail("任务超时: " + tid)


if __name__ == "__main__":
    unittest.main(verbosity=2)
