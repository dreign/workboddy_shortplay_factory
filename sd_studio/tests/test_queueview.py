# -*- coding: utf-8 -*-
"""左下角队列面板：所有来源的 ComfyUI 任务、状态顺序、掉线不抛。"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import comfy, db, queueview  # noqa: E402


class TestQueueView(unittest.TestCase):
    def setUp(self):
        self._db = db.config.DB_PATH
        self._qi = comfy.queue_info
        fd, self.tmp = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        os.remove(self.tmp)
        db.config.DB_PATH = self.tmp
        db.init()
        comfy.queue_info = lambda **kw: {"ok": True, "running": 1, "pending": 2, "total": 3,
                                         "ours": 2, "ours_running": 1, "ours_pending": 1}
        self.p1, self.p2 = "p1", "p2"
        for p in (self.p1, self.p2):
            db.execute("INSERT INTO projects(id,name) VALUES(?,?)", (p, "项目" + p[-1]))
        for i, (pid, kind, status, code) in enumerate([
            (self.p1, "preview", "queued", "E01_S01"),
            (self.p1, "render", "running", "E01_S02"),
            (self.p2, "firstframe", "queued", "E02_S03"),
            (self.p1, "asset", "success", "C01"),
        ]):
            db.execute("INSERT INTO tasks(id,project_id,kind,shot_code,status,created_at,updated_at) "
                       "VALUES(?,?,?,?,?,?,?)", ("t%d" % i, pid, kind, code, status, db.now(), db.now()))

    def tearDown(self):
        db.config.DB_PATH = self._db
        comfy.queue_info = self._qi
        for p in (self.tmp, self.tmp + "-wal", self.tmp + "-shm"):
            if os.path.exists(p):
                os.remove(p)

    def test_snapshot_order_and_labels(self):
        r = queueview.snapshot()
        self.assertEqual(r["active"], 3)
        self.assertEqual(r["comfy"]["total"], 3)
        # running 优先，再按创建顺序；最近完成的追加在后面
        self.assertEqual([t["status"] for t in r["tasks"][:3]], ["running", "queued", "queued"])
        labels = {t["id"]: t["kind_name"] for t in r["tasks"]}
        self.assertEqual(labels["t1"], "正式")
        self.assertEqual(labels["t2"], "首帧")
        self.assertEqual(labels["t3"], "资产图")
        self.assertTrue(all(t["elapsed"] is not None for t in r["tasks"]))
        self.assertTrue(r["tasks"][0]["project_name"])

    def test_project_filter_and_limit(self):
        r = queueview.snapshot(project_id=self.p1)
        self.assertEqual(r["active"], 2)
        self.assertTrue(all(t["project_id"] == self.p1 for t in r["tasks"]))
        self.assertEqual(queueview.snapshot(limit=1)["active"], 1)

    def test_comfy_down_still_lists_tasks(self):
        comfy.queue_info = lambda **kw: {"ok": False, "error": "connect refused"}
        r = queueview.snapshot()
        self.assertFalse(r["comfy"]["ok"])
        self.assertEqual(r["active"], 3)


if __name__ == "__main__":
    unittest.main()
