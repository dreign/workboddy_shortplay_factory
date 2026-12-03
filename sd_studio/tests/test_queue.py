"""队列可见性单测：来源区分与前方任务计数。"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import media  # noqa: E402


class QueueTest(unittest.TestCase):
    def setUp(self):
        self._queue = media.comfy.queue

    def tearDown(self):
        media.comfy.queue = self._queue

    def test_sources_and_ahead(self):
        media.comfy.queue = lambda: {
            "queue_running": [[8, "p1", {"1": {"class_type": "A"}},
                               {"client_id": "mvcanvas_x"}, []]],
            "queue_pending": [
                [9, "p2", {"1": {"class_type": "B"}},
                 {"client_id": "sd_studio_task1"}, []],
                [10, "p3", {}, {}, []],
            ],
        }
        r = media.queue_snapshot()
        self.assertTrue(r["ok"])
        self.assertEqual(r["ahead"], 1)      # 我方任务前面有 1 个外部任务
        self.assertEqual(r["mine"], 1)
        self.assertEqual(r["total"], 3)
        self.assertEqual(r["running"][0]["source"], "external")
        self.assertEqual(r["pending"][0]["source"], "studio")
        self.assertEqual(r["pending"][0]["classes"], ["B"])

    def test_all_external(self):
        media.comfy.queue = lambda: {
            "queue_running": [[1, "p1", {}, {"client_id": "manual"}, []]],
            "queue_pending": [],
        }
        r = media.queue_snapshot()
        self.assertEqual(r["ahead"], 1)
        self.assertEqual(r["mine"], 0)

    def test_error(self):
        def boom():
            raise RuntimeError("comfy down")
        media.comfy.queue = boom
        r = media.queue_snapshot()
        self.assertFalse(r["ok"])
        self.assertIn("comfy down", r["error"])


if __name__ == "__main__":
    unittest.main()
