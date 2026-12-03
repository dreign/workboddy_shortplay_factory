# -*- coding: utf-8 -*-
"""H3 提示词体检回归：python tests/test_promptlint.py

覆盖：干净提示词通过、<d> 混入元指令、台词漏行、音场缺失、整项目汇总。
"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import compiler, config, db, promptlint  # noqa: E402

TMP = tempfile.mkdtemp(prefix="sdstudio_lint_")
config.DB_PATH = os.path.join(TMP, "studio.db")
db.init()

PROJECT = {"id": "p1", "name": "体检测试", "episode": "E01", "seed": 3, "style_prefix": ""}
SHOT = {
    "code": "E01_S02", "seconds": 6, "episode_no": 1,
    "body": "魏清禾抬眼看向李宏远，语气平静",
    "dialogue": "李宏远：你回来啦。魏清禾：妈，我回来了。",
    "soundscape": "室内安静，远处车流", "ref_a": "李宏远.png", "ref_b": "魏清禾.png",
}


class TestPromptLint(unittest.TestCase):
    def test_clean_prompt_passes(self):
        p = compiler.build_prompt_text(PROJECT, SHOT)
        r = promptlint.audit_shot(PROJECT, SHOT, p)
        self.assertEqual(r["status"], "ok", r["issues"])
        self.assertEqual(r["code"], "E01_S02")

    def test_dirty_cue_is_error(self):
        p = compiler.build_prompt_text(PROJECT, SHOT)
        p = p.replace("台词：<d>你回来啦。</d>", "台词：<d>李宏远：0.5秒 你回来啦。</d>")
        r = promptlint.audit_shot(PROJECT, SHOT, p)
        codes = [i["code"] for i in r["issues"]]
        self.assertIn("dirty_cue", codes)
        self.assertEqual(r["status"], "error")

    def test_missing_cue_is_error(self):
        p = compiler.build_prompt_text(PROJECT, SHOT)
        p = "\n".join(x for x in p.splitlines() if "你回来啦" not in x)
        r = promptlint.audit_shot(PROJECT, SHOT, p)
        codes = [i["code"] for i in r["issues"]]
        self.assertIn("dialogue_diff", codes)

    def test_missing_soundscape_is_error(self):
        p = compiler.build_prompt_text(PROJECT, SHOT)
        p = "\n".join(x for x in p.splitlines() if not x.startswith("overall_soundscape:"))
        r = promptlint.audit_shot(PROJECT, SHOT, p)
        self.assertIn("soundscape", [i["code"] for i in r["issues"]])

    def test_audit_project_counts(self):
        db.execute("INSERT INTO projects(id,name) VALUES(?,?)", ("p1", "体检测试"))
        db.execute("INSERT INTO shots(id,project_id,code,seconds,body,dialogue,soundscape,episode_no) "
                   "VALUES(?,?,?,?,?,?,?,1)",
                   (db.new_id("s"), "p1", SHOT["code"], SHOT["seconds"], SHOT["body"],
                    SHOT["dialogue"], SHOT["soundscape"]))
        r = promptlint.audit_project("p1")
        self.assertEqual(r["total"], 1)
        self.assertIn(r["counts"]["ok"] + r["counts"]["warn"] + r["counts"]["error"], (1,))


if __name__ == "__main__":
    unittest.main(verbosity=2)
