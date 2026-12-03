# -*- coding: utf-8 -*-
"""时代锁定：配置读写、中英前缀、越界词（含豁免）。
测试用临时 settings 表，不碰真实项目。
"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import compiler, db, era_lock, firstframe  # noqa: E402


class TestEraLock(unittest.TestCase):
    def setUp(self):
        self._db = db.config.DB_PATH
        fd, self.tmp = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        os.remove(self.tmp)
        db.config.DB_PATH = self.tmp
        db.init()
        self.pid = "prj_test"

    def tearDown(self):
        db.config.DB_PATH = self._db
        for p in (self.tmp, self.tmp + "-wal", self.tmp + "-shm"):
            if os.path.exists(p):
                os.remove(p)

    def test_empty(self):
        self.assertIsNone(era_lock.load(self.pid))
        self.assertEqual(era_lock.prefix_zh(self.pid), "")
        self.assertEqual(era_lock.prefix_en(self.pid), "")
        self.assertEqual(era_lock.hits(self.pid, "旗袍"), [])
        self.assertFalse(era_lock.summary(self.pid)["enabled"])

    def test_prefix_and_hits(self):
        era_lock.save(self.pid, {
            "era": "当代中国", "era_en": "present-day China",
            "must_zh": ["现代服装", "智能手机"], "ban_zh": ["旗袍", "民国", "老爷子"],
            "ban_skip": ["老爷子"], "tone": "冷调",
            "must_en": ["modern clothing"],
        })
        zh = era_lock.prefix_zh(self.pid)
        self.assertIn("【时代锁定】当代中国", zh)
        self.assertIn("现代服装", zh)
        self.assertIn("严禁出现旗袍、民国", zh)
        self.assertIn("冷调", zh)
        en = era_lock.prefix_en(self.pid)
        self.assertIn("present-day China", en)
        self.assertIn("modern clothing", en)
        self.assertIn("Never period costume", en)
        # 豁免词先剔除：文本里有「老爷子」不算越界
        self.assertEqual(era_lock.hits(self.pid, "老爷子穿西装"), [])
        self.assertEqual(era_lock.hits(self.pid, "她穿着旗袍"), ["旗袍"])
        self.assertEqual(era_lock.summary(self.pid)["ban"], 3)

    def test_in_prompts(self):
        era_lock.save(self.pid, {
            "era": "当代", "era_en": "present-day",
            "ban_zh": ["旗袍"], "must_zh": ["智能手机"],
        })
        project = {"id": self.pid, "style_prefix": "都市写实"}
        shot = {"code": "E01_S01", "seconds": 5, "body": "两人在屋檐下对峙",
                "dialogue": "魏清禾：你来了。"}
        v = compiler.build_prompt_text(project, shot)
        self.assertTrue(v.startswith("【时代锁定】当代"))
        self.assertIn("智能手机", v)
        f = firstframe.prompt_text(project, shot, refs=[])
        self.assertTrue(f.startswith("【时代锁定】当代"))
        # 未配置的项目提示词不变
        plain = compiler.build_prompt_text({"id": "other", "style_prefix": "s"}, shot)
        self.assertFalse(plain.startswith("【时代锁定】"))

    def test_episode_override_and_inherit(self):
        # 项目默认 + 第 2 集覆盖（回忆集是 1980 年代）
        era_lock.save(self.pid, {"era": "项目默认当代", "era_en": "present-day",
                                 "ban_zh": ["旗袍"], "must_zh": ["智能手机"]})
        era_lock.save(self.pid, {"era": "1980 年代鲁南乡村", "era_en": "1980s rural Shandong",
                                 "space": "山东枣庄，秋末清晨",
                                 "must_zh": ["中山装"], "ban_zh": ["智能手机"]},
                      episode_no=2)
        self.assertIn("1980 年代鲁南乡村", era_lock.prefix_zh(self.pid, 2))
        self.assertIn("时空坐标：山东枣庄", era_lock.prefix_zh(self.pid, 2))
        self.assertIn("项目默认当代", era_lock.prefix_zh(self.pid, 1))   # 没覆盖 → 继承
        self.assertEqual(era_lock.resolved(self.pid, 2)[1], "episode")
        self.assertEqual(era_lock.resolved(self.pid, 1)[1], "project")
        # 越界词按集解析：第 1 集禁「旗袍」，第 2 集禁「智能手机」
        self.assertEqual(era_lock.hits(self.pid, "她穿着旗袍", 1), ["旗袍"])
        self.assertEqual(era_lock.hits(self.pid, "她穿着旗袍", 2), [])
        self.assertEqual(era_lock.hits(self.pid, "掏出智能手机", 2), ["智能手机"])
        # 清掉本集覆盖 → 回到继承
        era_lock.clear(self.pid, 2)
        self.assertEqual(era_lock.resolved(self.pid, 2)[1], "project")
        self.assertIn("项目默认当代", era_lock.prefix_zh(self.pid, 2))

    def test_episode_summary_and_prompts(self):
        db.upsert_episode(self.pid, {"no": 1, "title": "当代线", "script_text": "…"})
        db.upsert_episode(self.pid, {"no": 2, "title": "回忆线", "script_text": "…"})
        era_lock.save(self.pid, {"era": "当代", "era_en": "present-day"})
        era_lock.save(self.pid, {"era": "1940 年代抗战", "era_en": "1940s wartime China"},
                      episode_no=2)
        eps = era_lock.episodes(self.pid)
        self.assertEqual([e["override"] for e in eps], [False, True])
        self.assertIn("1940", eps[1]["era"])
        # 提示词按镜所属集取锁：同一项目两种年代锚
        project = {"id": self.pid, "style_prefix": "写实"}
        s1 = {"code": "E01_S01", "seconds": 5, "body": "屋内", "episode_no": 1}
        s2 = {"code": "E02_S01", "seconds": 5, "body": "土屋", "episode_no": 2}
        self.assertIn("【时代锁定】当代", compiler.build_prompt_text(project, s1))
        self.assertIn("【时代锁定】1940 年代抗战", compiler.build_prompt_text(project, s2))
        self.assertIn("1940s wartime China", era_lock.prefix_en(self.pid, 2))

    def test_presets_have_required_fields(self):
        for p in era_lock.presets():
            for key in ("id", "label", "era", "era_en", "space", "must_zh", "ban_zh"):
                self.assertTrue(p.get(key), "%s 缺 %s" % (p.get("id"), key))

    def test_invalid_and_clear(self):
        with self.assertRaises(ValueError):
            era_lock.save(self.pid, {"ban_zh": "旗袍"})
        era_lock.save(self.pid, {"era": "当代"})
        era_lock.clear(self.pid)
        self.assertIsNone(era_lock.load(self.pid))


if __name__ == "__main__":
    unittest.main()
