# -*- coding: utf-8 -*-
"""镜头连贯回归：python tests/test_continuity.py

覆盖：开关持久化、同场次接上一镜、跨场次不接、首帧回退、尾帧作为最后一张参考图。
"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import config, continuity, db, firstframe  # noqa: E402

TMP = tempfile.mkdtemp(prefix="sdstudio_cont_")
config.DB_PATH = os.path.join(TMP, "studio.db")
config.COMFY_INPUT = os.path.join(TMP, "input")
config.COMFY_OUTPUT = os.path.join(TMP, "output")
os.makedirs(config.COMFY_INPUT, exist_ok=True)
os.makedirs(config.COMFY_OUTPUT, exist_ok=True)
db.init()

PID = "p1"
db.execute("INSERT INTO projects(id,name) VALUES(?,?)", (PID, "连贯测试"))
for code, scene in [("E01_S01", "村口"), ("E01_S02", "村口"), ("E01_S03", "县城宴会厅")]:
    db.execute("INSERT INTO shots(id,project_id,code,seconds,body,scene,episode_no,first_frame) "
               "VALUES(?,?,?,?,?,?,1,?)",
               (db.new_id("s"), PID, code, 6, "动作", scene,
                "短剧/首帧/E01/%s.png" % code))
for code in ("E01_S01", "E01_S02", "E01_S03"):
    full = os.path.join(config.COMFY_INPUT, "短剧", "首帧", "E01", code + ".png")
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")

PROJECT = db.one("SELECT * FROM projects WHERE id=?", (PID,))
SHOTS = db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (PID,))


class TestContinuity(unittest.TestCase):
    def test_01_default_off_and_save(self):
        self.assertFalse(continuity.enabled(PID))
        cfg = continuity.save(PID, {"enabled": True, "cross_scene": False})
        self.assertTrue(cfg["enabled"])
        self.assertTrue(continuity.enabled(PID))
        self.assertIn("continuity", db.one("SELECT * FROM projects WHERE id=?", (PID,)))

    def test_02_same_scene_links_prev_firstframe(self):
        cfg = continuity.load(PID)
        shot = SHOTS[1]
        p = continuity.plan(PROJECT, shot, cfg)
        self.assertTrue(p["ready"])
        self.assertEqual(p["from"], "E01_S01")
        self.assertEqual(p["source"], "firstframe")

    def test_03_cross_scene_skipped(self):
        cfg = continuity.load(PID)
        p = continuity.plan(PROJECT, SHOTS[2], cfg)
        self.assertFalse(p["ready"])
        self.assertIn("跨场次", p["reason"])
        cfg["cross_scene"] = True
        p2 = continuity.plan(PROJECT, SHOTS[2], cfg)
        self.assertTrue(p2["ready"])

    def test_04_tail_ref_goes_last_and_has_own_lock_line(self):
        refs = ["李宏远.png"]
        full = os.path.join(config.COMFY_INPUT, "李宏远.png")
        with open(full, "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n")
        api = firstframe.compile(PROJECT, SHOTS[1], refs=refs,
                                 tail_ref="短剧/衔接/p1/E01_S01_tail.png")
        p = api["prompt"]
        self.assertTrue(p["6"]["inputs"]["prompt"].find("<image2>") > 0)
        self.assertIn("上一镜尾帧", p["6"]["inputs"]["prompt"])
        self.assertEqual(p["22"]["inputs"]["image"], "短剧/衔接/p1/E01_S01_tail.png")
        self.assertTrue(api["_sd_studio"]["continuity"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
