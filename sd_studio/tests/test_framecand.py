# -*- coding: utf-8 -*-
"""首帧候选：生成落候选 → 采用才覆盖正式图（旧图进历史）。
用临时库 + 临时 ComfyUI 输出目录，不碰真实项目。
"""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import config  # noqa: E402

TMP = tempfile.mkdtemp(prefix="sdstudio_fcand_")
config.DB_PATH = os.path.join(TMP, "studio.db")
config.COMFY_OUTPUT = os.path.join(TMP, "output")
os.makedirs(config.COMFY_OUTPUT, exist_ok=True)

from core import db, firstframe, worker  # noqa: E402

db.init()
PID = "prj_fc"
db.execute("INSERT INTO projects(id,name,style_prefix,episode,seed,created_at,updated_at) "
           "VALUES(?,?,?,?,?,?,?)", (PID, "候选测试", "写实", "E01", 1, db.now(), db.now()))
PROJECT = db.one("SELECT * FROM projects WHERE id=?", (PID,))
CODE = "E01_S01"
db.execute("INSERT INTO shots(id,project_id,code,episode_no,seconds,body,updated_at) "
           "VALUES(?,?,?,?,?,?,?)", ("sh_fc", PID, CODE, 1, 5, "测试镜头", db.now()))


class TestFrameCandidates(unittest.TestCase):
    def setUp(self):
        db.execute("DELETE FROM frame_candidates WHERE project_id=?", (PID,))
        db.execute("UPDATE shots SET first_frame=NULL WHERE project_id=?", (PID,))
        folder = firstframe.folder(PROJECT)
        if os.path.isdir(folder):
            shutil.rmtree(folder)

    def _fake_output(self, tag):
        folder = firstframe.folder(PROJECT)
        os.makedirs(folder, exist_ok=True)
        p = os.path.join(folder, "%s_%s.png" % (CODE, tag))
        with open(p, "wb") as f:
            f.write(("PNG-" + tag).encode())
        return p

    def test_candidate_then_adopt(self):
        # 先有一张"正式"首帧，确认候选阶段不会动它
        old = self._fake_output("old")
        shutil.copy2(old, os.path.join(firstframe.folder(PROJECT), CODE + ".png"))
        firstframe.save(PID, CODE, firstframe.rel_path(PROJECT, CODE))
        old_formal = db.one("SELECT first_frame FROM shots WHERE project_id=? AND code=?",
                            (PID, CODE))["first_frame"]

        self._fake_output("new1")
        row = firstframe.collect_candidate(PROJECT, CODE, "task1")
        self.assertIsNotNone(row)
        self.assertEqual(row["state"], "pending")
        self.assertTrue(os.path.isfile(config.COMFY_OUTPUT + "/" + row["path"]))
        # 候选阶段正式首帧没变
        self.assertEqual(db.one("SELECT first_frame FROM shots WHERE project_id=? AND code=?",
                                (PID, CODE))["first_frame"], old_formal)
        self.assertEqual(len(firstframe.candidates(PID, CODE)), 1)

        # 第二张候选，采用第一张后第二张作废
        self._fake_output("new2")
        row2 = firstframe.collect_candidate(PROJECT, CODE, "task2")
        res = firstframe.adopt(PID, row["id"])
        self.assertEqual(res["code"], CODE)
        formal = db.one("SELECT first_frame FROM shots WHERE project_id=? AND code=?",
                        (PID, CODE))["first_frame"]
        self.assertEqual(formal, firstframe.rel_path(PROJECT, CODE))
        self.assertTrue(os.path.isfile(config.COMFY_OUTPUT + "/" + formal))
        states = {c["id"]: c["state"] for c in firstframe.candidates(PID, CODE)}
        self.assertEqual(states[row["id"]], "adopted")
        self.assertEqual(states[row2["id"]], "discarded")
        # 旧图进历史
        stale = os.path.join(firstframe.folder(PROJECT), "_stale")
        self.assertTrue(os.path.isdir(stale) and os.listdir(stale))

    def test_discard_and_errors(self):
        self._fake_output("x")
        row = firstframe.collect_candidate(PROJECT, CODE, "task3")
        firstframe.discard(PID, row["id"])
        self.assertEqual(firstframe.candidates(PID, CODE)[0]["state"], "discarded")
        with self.assertRaises(ValueError):
            firstframe.adopt(PID, "not-exist")
        with self.assertRaises(ValueError):
            firstframe.discard(PID, "not-exist")

    def test_worker_candidate_skips_archive(self):
        # 候选模式提交时不许把正式首帧挪走
        old = self._fake_output("keep")
        formal = os.path.join(firstframe.folder(PROJECT), CODE + ".png")
        shutil.copy2(old, formal)
        moved = worker.archive_stale(PROJECT, [CODE], "firstframe", skip=True)
        self.assertEqual(moved, [])
        self.assertTrue(os.path.isfile(formal))
        # 非候选模式照旧归档
        moved = worker.archive_stale(PROJECT, [CODE], "firstframe")
        self.assertEqual(len(moved), 1)
        self.assertFalse(os.path.isfile(formal))


if __name__ == "__main__":
    unittest.main()
