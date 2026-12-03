"""ComfyUI 队列信息解析：python tests/test_queueinfo.py

面板上的「队列 N 个 · 运行 X · 排队 Y（本流水线 Z）」全来自 comfy.queue_info()。
这里只测解析与容错，不打真机：
- /queue 的项是 [no, prompt_id, prompt, extra_data, outputs]，client_id 在 extra_data 里；
- 只有 client_id 以 sd_studio 开头的才算"本流水线"；
- 缓存 TTL 内不重复请求，ComfyUI 不可用时返回 ok=False 而不是抛异常。
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import comfy  # noqa: E402


def item(no, prompt_id, client_id=""):
    return [no, prompt_id, {"1": {"class_type": "X"}}, {"client_id": client_id}, ["9"]]


class QueueInfoTest(unittest.TestCase):
    def setUp(self):
        self._orig = comfy._request
        self.calls = 0
        comfy._qcache.update({"ts": 0.0, "data": None})

    def tearDown(self):
        comfy._request = self._orig
        comfy._qcache.update({"ts": 0.0, "data": None})

    def _fake(self, running=(), pending=()):
        def f(method, path, payload=None, timeout=30, headers=None):
            self.calls += 1
            self.assertEqual(path, "/queue")
            return {"queue_running": list(running), "queue_pending": list(pending)}
        return f

    def test_counts_and_ours(self):
        comfy._request = self._fake(
            running=[item(1, "p1", "sd_studio_task_a")],
            pending=[item(2, "p2", "sd_studio_task_b"), item(3, "p3", "somebody_else"),
                     item(4, "p4", "")],
        )
        q = comfy.queue_info()
        self.assertTrue(q["ok"])
        self.assertEqual((q["running"], q["pending"], q["total"]), (1, 3, 4))
        self.assertEqual((q["ours_running"], q["ours_pending"], q["ours"]), (1, 1, 2))
        self.assertIsNone(q["error"])

    def test_empty_queue(self):
        comfy._request = self._fake()
        q = comfy.queue_info()
        self.assertTrue(q["ok"])
        self.assertEqual((q["running"], q["pending"], q["total"], q["ours"]), (0, 0, 0, 0))

    def test_cache_avoids_hammering(self):
        comfy._request = self._fake(pending=[item(1, "p1", "sd_studio_x")])
        comfy.queue_info()
        comfy.queue_info()
        comfy.queue_info()
        self.assertEqual(self.calls, 1)
        # 关掉缓存能立刻再取
        comfy.queue_info(ttl=0)
        self.assertEqual(self.calls, 2)

    def test_down_returns_error_not_raise(self):
        def boom(*a, **k):
            raise comfy.ComfyError("无法连接 ComfyUI http://127.0.0.1:8188")
        comfy._request = boom
        q = comfy.queue_info()
        self.assertFalse(q["ok"])
        self.assertEqual(q["total"], 0)
        self.assertIn("无法连接", q["error"])

    def test_weird_items_ignored(self):
        # ComfyUI 偶尔会给出结构异常的项（插件/版本差异），不能把面板搞崩
        comfy._request = self._fake(
            running=[None, "junk", {"a": 1}, item(1, "p1", "sd_studio_x")],
            pending=[[2, "p2"], {"b": 2}],
        )
        q = comfy.queue_info()
        self.assertTrue(q["ok"])
        self.assertEqual(q["running"], 1)
        # 短列表仍算一个队列项（它确实是 ComfyUI 在排的活），只是认不出归属
        self.assertEqual(q["pending"], 1)
        self.assertEqual(q["ours"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
