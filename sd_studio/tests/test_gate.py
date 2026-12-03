"""质检闸门单测：注册表、硬/软失败、出包拦截、失败重试记录。"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import db, gate, media  # noqa: E402


class GateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.old = (db.config.DB_PATH, db.config.DATA, db.config.COMFY_INPUT)
        db.config.DB_PATH = os.path.join(self.tmp, "test.db")
        db.config.DATA = self.tmp
        db.config.COMFY_INPUT = os.path.join(self.tmp, "input")
        os.makedirs(db.config.COMFY_INPUT, exist_ok=True)
        db.init()
        self.pid = db.new_id("prj")
        db.execute("INSERT INTO projects(id,name) VALUES(?,?)", (self.pid, "G"))
        db.execute(
            "INSERT INTO shots(id,project_id,code,seconds,ref_a,ref_b) VALUES(?,?,?,?,?,?)",
            (db.new_id("shot"), self.pid, "E01_S01", 4.0, "a.png", "b.png"),
        )
        for fn in ("a.png", "b.png"):
            with open(os.path.join(db.config.COMFY_INPUT, fn), "wb") as f:
                f.write(b"x")

    def tearDown(self):
        db.config.DB_PATH, db.config.DATA, db.config.COMFY_INPUT = self.old

    def test_registry(self):
        keys = [m["key"] for m in gate.METRICS]
        self.assertEqual(len(keys), 9)
        self.assertEqual(len(set(keys)), 9)
        self.assertEqual(gate.BY_KEY["face_sim"]["type"], "hard")
        self.assertEqual(gate.BY_KEY["loudness_jump"]["type"], "soft")

    def test_retryable(self):
        self.assertTrue(gate.retryable("Read timed out"))
        self.assertTrue(gate.retryable("CUDA out of memory"))
        self.assertFalse(gate.retryable("Prompt has no valid nodes"))

    def test_export_blocked_by_hard_fail(self):
        # identity 人工勾不通过 → face_sim 硬失败 → 出包拦截
        db.execute(
            "INSERT INTO qa_items(shot_code,item,passed,note,source) VALUES(?,?,?,?,?)",
            ("E01_S01", "identity", 0, "脸型不一致", "manual"),
        )
        ev = gate.evaluate(self.pid)
        self.assertTrue(any(r["key"] == "face_sim" and r["passed"] is False
                            for r in ev["hard_fail"]))
        with self.assertRaises(gate.GateError) as ctx:
            gate.check_export(self.pid)
        self.assertIn("出包被阻断", str(ctx.exception))

    def test_export_allowed_after_fix(self):
        db.execute(
            "INSERT INTO qa_items(shot_code,item,passed,note,source) VALUES(?,?,?,?,?)",
            ("E01_S01", "identity", 1, "通过", "manual"),
        )
        self.assertTrue(gate.check_export(self.pid)["ok"])

    def test_reference_bound(self):
        db.execute("UPDATE shots SET ref_b='' WHERE code='E01_S01'")
        ev = gate.evaluate(self.pid)
        hit = [r for r in ev["results"] if r["key"] == "reference_bound"][0]
        self.assertIs(hit["passed"], False)
        self.assertIn("参考槽缺失", hit["note"])
        # media.resolve 仍指向测试输入目录，确认测试环境自洽
        self.assertTrue(media.resolve("a.png"))

    def test_failure_record(self):
        task = {"id": "task_x", "project_id": self.pid, "shot_code": "E01_S01", "kind": "render"}
        gate.record_failure(task, "timeout", 1)
        gate.record_failure(task, "timeout", 2)
        self.assertEqual(gate.attempts("task_x"), 2)


if __name__ == "__main__":
    unittest.main()
