# -*- coding: utf-8 -*-
"""原生音轨：干净的 <d> 纯台词（无角色名/时间窗/中文元指令污染）。"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import config  # noqa: E402

_tmp = tempfile.mkstemp(suffix=".db")
config.DB_PATH = _tmp[1]
os.close(_tmp[0])
os.remove(config.DB_PATH)

from core import compiler, db, native_audio  # noqa: E402

db.init()


class TestNativeAudio(unittest.TestCase):
    def setUp(self):
        db.execute("DELETE FROM settings WHERE key LIKE 'native_audio:%'")

    def test_defaults(self):
        self.assertEqual(native_audio.pace_of("p")["line_cps"], 6.0)
        self.assertIn("_default", native_audio.speakers_of("p"))

    def test_pace_default_is_daily_fast_and_locked(self):
        p = native_audio.pace_of("p")
        self.assertEqual(p["cps"], 5.0)      # 日常偏快，5 字/秒
        self.assertTrue(p["locked"])
        self.assertEqual(compiler.cue_chars(5.0), 21)

    def test_pace_lock_blocks_silent_change(self):
        native_audio.save("p", {"pace": {"cps": 6.0, "locked": True}})
        with self.assertRaises(ValueError):
            native_audio.save("p", {"pace": {"cps": 4.0, "locked": True}})   # 已锁定
        with self.assertRaises(ValueError):
            native_audio.save("p", {"pace": {"cps": 99, "locked": True}}, unlock=True)  # 越界
        native_audio.save("p", {"pace": {"cps": 4.0, "locked": True}}, unlock=True)
        self.assertEqual(native_audio.pace_of("p")["cps"], 4.0)
        # set_cps 走同一把锁
        with self.assertRaises(ValueError):
            native_audio.set_cps("p", 6.0)
        native_audio.set_cps("p", 6.0, unlock=True)
        self.assertEqual(native_audio.pace_of("p")["cps"], 6.0)
        self.assertEqual(compiler.cue_chars(6.0), 25)

    def test_speech_lines_are_clean(self):
        native_audio.save("p", {
            "pace": {"line_cps": 6.0, "gap_sec": 0.2},
            "speakers": {"张桂兰": {"id": "S1", "delivery": "快而利落"}},
        })
        dialogue = "张桂兰：魏清禾！我跟你说多少遍了，老姜要选带泥的，嫩菠菜不能带黄叶！"
        cues = compiler.dialogue_cues(dialogue)
        lines = native_audio.speech_lines("p", dialogue, 8, cues)
        joined = "\n".join(lines)
        self.assertGreater(len(lines), 1)
        # 每条都是干净的纯台词 <d>
        for line in lines:
            self.assertTrue(line.startswith("台词：<d>"))
            inner = line[len("台词：<d>"):-len("</d>")]
            self.assertNotIn("：", inner)          # 无角色名前缀
            self.assertNotIn("张桂兰", inner)
            self.assertNotIn("s", inner[:6])       # 无 0.50-3.50s 时间窗
        # 关键污染串一律不出现
        for noise in ("0.50-", "角色声音", "说话人", "嘴唇保持闭合",
                      "不播音腔", "念完即停", "超过本镜"):
            self.assertNotIn(noise, joined)

    def test_short_line_untouched(self):
        lines = native_audio.speech_lines("p", "你终于来了。", 5, ["你终于来了。"])
        self.assertEqual(lines, ["台词：<d>你终于来了。</d>"])

    def test_prompt_integration(self):
        native_audio.save("p", {"speakers": {"魏清禾": {"id": "S2", "delivery": "慢而软"}}})
        shot = {"code": "E01_S01", "seconds": 6, "body": "屋檐下",
                "dialogue": "魏清禾：我爷爷他……"}
        text = compiler.build_prompt_text({"id": "p", "style_prefix": "写实"}, shot)
        self.assertIn(compiler.CLEAN_FRAME_LINE, text)
        self.assertIn("<d>我爷爷他……</d>", text)
        self.assertNotIn("魏清禾：", text)
        self.assertNotIn("角色声音", text)
        self.assertNotIn("语速", text)


if __name__ == "__main__":
    unittest.main()
