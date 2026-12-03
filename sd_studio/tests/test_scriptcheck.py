"""剧本质检回归测试：python tests/test_scriptcheck.py

覆盖八类里每类至少一条规则，以及「按集过滤」「正文解析」「空项目」三个边界。
测试只断言「该报的报了」，不锁死文案，避免改措辞就要改测试。
"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import config  # noqa: E402

TMP = tempfile.mkdtemp(prefix="sdstudio_qc_")
config.DB_PATH = os.path.join(TMP, "studio.db")
config.DATA = os.path.join(TMP, "data")
config.COMFY_INPUT = os.path.join(TMP, "input")
os.makedirs(config.DATA, exist_ok=True)
os.makedirs(config.COMFY_INPUT, exist_ok=True)

from core import db, scriptcheck, tree  # noqa: E402


def make_project():
    pid = db.new_id("prj")
    db.execute(
        """INSERT INTO projects(id,name,style_prefix,episode,seed,notes,created_at,updated_at)
           VALUES(?,?,?,?,?,?,?,?)""",
        (pid, "质检测试剧", "9:16 竖屏", "E01", -1, "", db.now(), db.now()),
    )
    return pid


def add_ep(pid, no, text, syn="日｜内｜客厅", title=None):
    return tree.new_episode(pid, {
        "no": no, "title": title or f"第{no}集", "synopsis": syn,
        "script_text": text, "target_seconds": 120,
    })


def rules_of(rep, cat=None):
    return {i["rule"] for i in rep["issues"] if not cat or i["cat"] == cat}


class ScriptCheckTests(unittest.TestCase):
    def setUp(self):
        db.init()
        self.pid = make_project()
        db.upsert_asset(self.pid, {"kind": "scene", "code": "S01", "name": "客厅",
                                   "summary": "室内，沙发、茶几"})

    def test_document_parses_lines_and_meta(self):
        add_ep(self.pid, 1,
               "【近景】门被推开，灰尘落下。\n"
               "林晚（低声）：有人吗？\n"
               "她走到墙边，抬手敲了敲。\n")
        db.upsert_asset(self.pid, {"kind": "character", "code": "C01", "name": "林晚"})
        doc = scriptcheck.document(self.pid, 1)
        self.assertEqual(doc["episode"]["no"], 1)
        self.assertEqual((doc["episode"]["day"], doc["episode"]["io"], doc["episode"]["scene"]),
                         ("日", "内", "客厅"))
        self.assertEqual([r["kind"] for r in doc["lines"]], ["block", "dialogue", "action"])
        dia = doc["lines"][1]
        self.assertEqual((dia["role"], dia["cue"], dia["said"]), ("林晚", "低声", "有人吗？"))
        self.assertFalse(doc["source"]["exists"])  # 临时目录里没有 md

    def test_grammar_empty_dialogue_is_error(self):
        add_ep(self.pid, 1, "林晚：\n【特写】她低下头。\n")
        rep = scriptcheck.run(self.pid)
        self.assertIn("G2", rules_of(rep))
        self.assertEqual(rep["summary"]["status"], "fail")
        self.assertEqual(rep["summary"]["error"], 1)

    def test_grammar_typo_and_brackets(self):
        add_ep(self.pid, 1, "【近景 她推门进来。\n即使这样，她也按装得很好，迫不急待地想走。\n")
        rep = scriptcheck.run(self.pid)
        got = rules_of(rep)
        self.assertIn("G1", got)
        self.assertIn("G4", got)

    def test_timeline_missing_day_io_and_gap(self):
        add_ep(self.pid, 1, "【近景】她坐下。\n", syn="客厅")
        add_ep(self.pid, 3, "【近景】她站起。\n", syn="日｜内｜客厅")
        rep = scriptcheck.run(self.pid)
        got = rules_of(rep, "timeline")
        self.assertIn("T1", got)   # 1 → 3 缺集
        self.assertIn("T2", got)   # 第 1 集缺日夜/内外

    def test_prop_buried_not_revealed(self):
        add_ep(self.pid, 1, "她把钥匙塞进抽屉，转身走了。\n【钩子字幕：那把钥匙还能开哪扇门？】\n")
        add_ep(self.pid, 2, "夜里，她翻来覆去睡不着。\n【钩子字幕：明天会有人来吗？】\n")
        db.upsert_asset(self.pid, {"kind": "prop", "code": "P01", "name": "铜钥匙"})
        rep = scriptcheck.run(self.pid)
        self.assertIn("F1", rules_of(rep))

    def test_prop_never_used(self):
        add_ep(self.pid, 1, "她坐在沙发上。\n【钩子字幕：有人敲门？】\n")
        db.upsert_asset(self.pid, {"kind": "prop", "code": "P02", "name": "旧居木牌"})
        rep = scriptcheck.run(self.pid)
        self.assertIn("F3", rules_of(rep))

    def test_character_unknown_role_and_first_episode(self):
        add_ep(self.pid, 1, "陌生人：这是谁家？\n林晚：出去。\n【钩子字幕：他是谁？】\n")
        db.upsert_asset(self.pid, {"kind": "character", "code": "C01", "name": "林晚",
                                   "first_episode": 2})
        rep = scriptcheck.run(self.pid)
        got = rules_of(rep, "character")
        self.assertIn("H1", got)   # 陌生人未建档
        self.assertIn("H3", got)   # 林晚首次出场记录不符

    def test_scene_not_in_library(self):
        add_ep(self.pid, 1, "【近景】她推门进来。\n【钩子字幕：他去哪了？】\n",
               syn="日｜内｜火锅店")
        rep = scriptcheck.run(self.pid)
        self.assertIn("E1", rules_of(rep, "scene"))

    def test_hook_not_caught(self):
        add_ep(self.pid, 1, "林晚：我明天就去。\n【钩子字幕：林晚要去找二叔算账！】\n")
        add_ep(self.pid, 2, "清早，街上下起了雨。\n【钩子字幕：雨会停吗？】\n",
               syn="日｜外｜街口")
        db.upsert_asset(self.pid, {"kind": "character", "code": "C01", "name": "林晚"})
        rep = scriptcheck.run(self.pid)
        self.assertIn("C1", rules_of(rep, "continuity"))

    def test_style_gap_and_payoff(self):
        add_ep(self.pid, 1, "林晚坐下。\n她看向窗外。\n【钩子字幕：谁会先来？】\n")
        rep = scriptcheck.run(self.pid)
        got = rules_of(rep)
        self.assertIn("S2", got)   # 开场没景别
        self.assertIn("S4", got)   # 【】标注不足

    def test_episode_scope_filter(self):
        add_ep(self.pid, 1, "林晚：\n【钩子字幕：怎么办？】\n")
        add_ep(self.pid, 2, "林晚：\n【钩子字幕：怎么办？】\n")
        full = scriptcheck.run(self.pid)
        one = scriptcheck.run(self.pid, 2)
        self.assertGreater(len(full["issues"]), len(one["issues"]))
        self.assertTrue(all(i["ep"] in (0, 2) for i in one["issues"]))
        self.assertEqual(one["scope"], 2)

    def test_summary_shape_and_empty_project(self):
        rep = scriptcheck.run(self.pid)
        self.assertEqual(rep["summary"]["episodes"], 0)
        self.assertEqual(len(rep["cats"]), 8)
        self.assertEqual(sum(c["rules"] for c in rep["cats"]), len(scriptcheck.RULES))
        add_ep(self.pid, 1, "林晚：好。\n【钩子字幕：真的好吗？】\n")
        light = scriptcheck.summarize(self.pid)
        self.assertIn("by_cat", light)
        self.assertEqual(light["episodes"], 1)

    def test_clean_script_has_no_error(self):
        add_ep(self.pid, 1,
               "【近景】林晚推门进来，把伞靠在墙边。\n"
               "林晚（低声）：妈，我回来了。\n"
               "【特写】桌上的信封，边角已经磨白。\n"
               "母亲：饭在锅里。\n"
               "林晚：我先看这个。\n"
               "母亲：先吃。\n"
               "林晚：吃完再看。\n"
               "【画面定格，钩子字幕：信封里是谁寄来的？】\n",
               syn="日｜内｜客厅")
        rep = scriptcheck.run(self.pid)
        self.assertEqual(rep["summary"]["error"], 0)
        self.assertNotIn("G1", rules_of(rep))
        self.assertNotIn("G2", rules_of(rep))


if __name__ == "__main__":
    unittest.main(verbosity=2)
