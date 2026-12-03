"""自动质检 v0 单测：不依赖真实 ffmpeg，测判定逻辑与落库。"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import autocheck, db, media, qa  # noqa: E402


class AutoCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        old_db = db.config.DB_PATH
        old_data = db.config.DATA
        db.config.DB_PATH = os.path.join(self.tmp, "test.db")
        db.config.DATA = self.tmp
        db.init()
        self._old = (old_db, old_data)

    def tearDown(self):
        db.config.DB_PATH, db.config.DATA = self._old

    def test_recompute_all_five_required(self):
        pid = db.new_id("prj")
        db.execute("INSERT INTO projects(id,name) VALUES(?,?)", (pid, "T"))
        code = "E01_S01"
        db.execute(
            "INSERT INTO shots(id,project_id,code,qa_status) VALUES(?,?,?,?)",
            (db.new_id("shot"), pid, code, "pending"),
        )
        qa.save(pid, code, "", [{"key": "spec", "passed": True}])
        self.assertEqual(db.one("SELECT qa_status FROM shots WHERE code=?", (code,))["qa_status"], "pending")
        qa.save(pid, code, "", [
            {"key": k, "passed": True, "source": "auto" if k in ("spec", "loudness") else "manual"}
            for k, _ in qa.ITEMS
        ])
        self.assertEqual(db.one("SELECT qa_status FROM shots WHERE code=?", (code,))["qa_status"], "pass")
        row = db.one("SELECT source FROM qa_items WHERE item='spec' ORDER BY id DESC LIMIT 1")
        self.assertEqual(row["source"], "auto")

    def test_lufs_thresholds(self):
        self.assertTrue(autocheck.PASS_LUFS[0] <= -18 <= autocheck.PASS_LUFS[1])
        self.assertFalse(autocheck.PASS_LUFS[0] <= -16 <= autocheck.PASS_LUFS[1])
        self.assertFalse(autocheck.PASS_LUFS[0] <= -8.4 <= autocheck.PASS_LUFS[1])
        self.assertFalse(-0.5 <= autocheck.PASS_TP)

    def test_qa_map_source(self):
        db.execute("INSERT INTO qa_items(task_id,shot_code,item,passed,note,source) VALUES(?,?,?,?,?,?)",
                   ("", "E01_S01", "spec", 1, "auto note", "auto"))
        m = media.qa_map(["E01_S01"])
        self.assertEqual(m["E01_S01"]["spec"]["source"], "auto")
        self.assertEqual(m["E01_S01"]["spec"]["note"], "auto note")


if __name__ == "__main__":
    unittest.main()
