"""编译与校验回归测试：python tests/test_compiler.py"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import compiler, config  # noqa: E402

CACHE = os.path.join(os.environ.get("TEMP", "/tmp"), "comfy_object_info_live.json")


def object_info():
    if os.path.exists(CACHE):
        with open(CACHE, encoding="utf-8") as f:
            return json.load(f)
    import urllib.request
    with urllib.request.urlopen("http://127.0.0.1:8188/object_info", timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


PROJECT = {
    "id": "p1", "name": "测试", "episode": "E01", "seed": 42,
    "style_prefix": "统一风格：都市写实，9:16 竖屏",
}
SHOTS = [
    {
        "code": f"E01_S{i:02d}", "seconds": 5, "body": "角色走进房间并对视",
        "dialogue": "你终于来了。", "soundscape": "雨声与远处车流",
        "ref_a": "a.png", "ref_b": "b.png", "ref_scene": "c.png",
        "ref_strength": "match",
    }
    for i in range(1, 4)
]


class CompilerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.oi = object_info()

    def test_dialogue_cues_split_long_lines(self):
        # 长台词 → 拆成 ≤5s 短句（念出字数 ≤ 上限），说话人前缀逐条保留
        d = ("张桂兰：魏清禾！我跟你说多少遍了，老姜要选带泥的，嫩菠菜不能带黄叶！"
             "你是耳朵不好使，还是乡下带来的穷毛病改不掉？")
        cues = compiler.dialogue_cues(d)
        self.assertGreater(len(cues), 1)
        for c in cues:
            self.assertTrue(c.startswith("张桂兰："))
            # 预算按"念出来的字"算，说话人前缀不算
            self.assertLessEqual(compiler._chars(c.split("：", 1)[1]),
                                 compiler.CUE_MAX_CHARS)
        self.assertEqual(sum(compiler._chars(c.split("：", 1)[1]) for c in cues),
                         compiler._chars(d.split("：", 1)[1]))   # 念出的字数不丢（说话人前缀不计）

    def test_dialogue_cues_short_untouched(self):
        # 短台词单条、无说话人台词原样；多说话人各成一条
        self.assertEqual(compiler.dialogue_cues("你终于来了。"), ["你终于来了。"])
        self.assertEqual(compiler.dialogue_cues(""), [])
        two = "张桂兰：他什么他？少做梦！\n魏清禾：我不做！"
        cues = compiler.dialogue_cues(two)
        self.assertEqual([c.split("：")[0] for c in cues], ["张桂兰", "魏清禾"])

    def test_prompt_speech_pace_and_cues(self):
        long_shot = dict(SHOTS[0], dialogue=(
            "张桂兰：魏清禾！我跟你说多少遍了，老姜要选带泥的，嫩菠菜不能带黄叶！"
            "你是耳朵不好使，还是乡下带来的穷毛病改不掉？"))
        text = compiler.build_prompt_text(PROJECT, long_shot)
        self.assertIn(compiler.CLEAN_FRAME_LINE, text)   # 画面无字约束
        self.assertNotIn(compiler.PACE_LINE, text)        # 中文元指令不进 prompt
        self.assertEqual(text.count("<d>"), text.count("</d>"))
        self.assertGreaterEqual(text.count("台词：<d>"), 2)
        # <d> 内是纯台词：无角色名前缀、无时间窗
        for line in text.splitlines():
            if "台词：<d>" in line:
                inner = line.split("台词：<d>", 1)[1].rsplit("</d>", 1)[0]
                self.assertNotIn("：", inner)
                self.assertFalse(inner[:1].isdigit())
        # 短台词保持单条 <d>，不引入额外结构
        text2 = compiler.build_prompt_text(PROJECT, SHOTS[0])
        self.assertEqual(text2.count("台词：<d>"), 1)

    def test_clean_frame_and_soundscape(self):
        shot = dict(SHOTS[0], soundscape="】9:16，近景，张桂兰一把狠狠扫掉菜篮子。【啪嗒，重物落地音效")
        text = compiler.build_prompt_text(PROJECT, shot)
        self.assertIn("画面干净通透", text)
        self.assertNotIn("】", text)
        self.assertNotIn("9:16，近景", text)
        self.assertNotIn("一把狠狠扫掉", text)
        # 【】后是有效音效，保留；前面错位的画面描述被清掉
        self.assertIn("overall_soundscape: 啪嗒，重物落地音效", text)

    def test_soundscape_keeps_real_sfx(self):
        shot = dict(SHOTS[0], soundscape="雨打伞面、远处车流低频、鞋跟踩水的细碎声")
        text = compiler.build_prompt_text(PROJECT, shot)
        self.assertIn("overall_soundscape: 雨打伞面、远处车流低频、鞋跟踩水的细碎声", text)

    def test_preview(self):
        api = compiler.compile_preview(PROJECT, SHOTS[0])
        p = api["prompt"]
        self.assertEqual(p["11"]["inputs"]["value"], 384)
        self.assertEqual(p["12"]["inputs"]["value"], 672)
        self.assertEqual(p["15"]["inputs"]["sampler_name"], "lcm")
        self.assertEqual(p["2"]["inputs"]["strength_model"], 1.0)
        self.assertEqual(p["16"]["inputs"]["sigmas"].count(","), 6)
        text = p["8"]["inputs"]["value"]
        for token in ("<Picture 1>", "<Picture 2>", "CUT 1", "<d>你终于来了。</d>", "non_diegetic_music: 无配乐"):
            self.assertIn(token, text)
        self.assertNotIn("<Picture 3>", text)
        ok, errors = compiler.validate_prompt(api, self.oi)
        self.assertTrue(ok, errors)

    def test_preencode(self):
        # 默认两参考图（不含场景槽）：共享节点 6 个 + 每镜 5 个
        api = compiler.compile_preencode(PROJECT, SHOTS, with_scene=False)
        p = api["prompt"]
        self.assertEqual(p["4"]["inputs"], {
            "aspect_ratio": "9:16 (Portrait Widescreen)",
            "megapixels": 0.6, "multiple": 32,
        })
        self.assertEqual(len(p), 6 + 5 * len(SHOTS))
        self.assertNotIn("6", p)
        self.assertEqual(p["104"]["inputs"]["filename"], "E01_S01")
        self.assertEqual(p["114"]["inputs"]["filename"], "E01_S03")
        self.assertNotIn("<Picture 3>", p["102"]["inputs"]["value"])
        self.assertNotIn("ref_images.ref_image_2", p["103"]["inputs"])
        ok, errors = compiler.validate_prompt(api, self.oi)
        self.assertTrue(ok, errors)

    def test_preencode_with_scene(self):
        # 显式开启场景槽时才回到三参考图结构
        api = compiler.compile_preencode(PROJECT, SHOTS, with_scene=True)
        p = api["prompt"]
        self.assertEqual(len(p), 7 + 5 * len(SHOTS))
        self.assertIn("<Picture 3>", p["102"]["inputs"]["value"])
        self.assertIn("ref_images.ref_image_2", p["103"]["inputs"])
        ok, errors = compiler.validate_prompt(api, self.oi)
        self.assertTrue(ok, errors)

    def test_render_direct(self):
        api = compiler.compile_preview(
            PROJECT, SHOTS[0], width=608, height=1056,
            prefix="短剧/生产/E01/E01_S01", direct=True,
        )
        p = api["prompt"]
        self.assertEqual(p["11"]["inputs"]["value"], 608)
        self.assertEqual(p["12"]["inputs"]["value"], 1056)
        self.assertEqual(p["22"]["inputs"]["filename_prefix"], "短剧/生产/E01/E01_S01")
        self.assertTrue(api["_sd_studio"]["direct"])
        ok, errors = compiler.validate_prompt(api, self.oi)
        self.assertTrue(ok, errors)

    def test_batch(self):
        api = compiler.compile_batch(PROJECT, SHOTS)
        p = api["prompt"]
        self.assertIsInstance(p["8"]["inputs"]["shots"], str)
        self.assertEqual(p["8"]["inputs"]["shots"], "E01_S01,E01_S02,E01_S03")
        self.assertEqual(p["6"]["inputs"]["steps"], config.PROD_STEPS)
        self.assertEqual(p["11"]["inputs"]["prefix"], "短剧/生产/E01")
        self.assertIsInstance(p["9"]["inputs"]["total"], list)
        ok, errors = compiler.validate_prompt(api, self.oi)
        self.assertTrue(ok, errors)

    def test_seed_never_negative(self):
        """项目 seed=-1（随机）会让 RandomNoise 校验失败，必须换成合法种子。"""
        p_src = dict(PROJECT, seed=-1)
        api = compiler.compile_preview(p_src, SHOTS[0])
        seed = api["prompt"]["17"]["inputs"]["noise_seed"]
        self.assertGreaterEqual(seed, 0)
        # 同一镜稳定复现，不同镜不共用一个种子
        self.assertEqual(compiler.seed_for(p_src, SHOTS[0]), seed)
        self.assertNotEqual(compiler.seed_for(p_src, SHOTS[1]), seed)
        # 显式 seed 与项目 seed 原样生效
        self.assertEqual(compiler.seed_for(PROJECT, SHOTS[0], 123), 123)
        self.assertEqual(compiler.seed_for(PROJECT, SHOTS[0]), 42)
        ok, errors = compiler.validate_prompt(api, self.oi)
        self.assertTrue(ok, errors)

    def test_validate_rejects_out_of_range_int(self):
        api = compiler.compile_preview(PROJECT, SHOTS[0])
        api["prompt"]["17"]["inputs"]["noise_seed"] = -1
        ok, errors = compiler.validate_prompt(api, self.oi)
        self.assertFalse(ok)
        self.assertTrue(any("noise_seed" in e and "下限" in e for e in errors), errors)

    def test_old_api_trap_rejected(self):
        from core import config
        old = os.path.join(
            config.COMFY_ROOT, "user", "default", "workflows",
            "短剧生产链", "03_批量生成_E01.api.json",
        )
        if not os.path.isfile(old):
            self.skipTest("旧 API 文件不存在")
        with open(old, encoding="utf-8") as f:
            api = json.load(f)
        ok, errors = compiler.validate_prompt(api, self.oi)
        self.assertFalse(ok)
        self.assertTrue(any("H3LoadConditioningList" in e or "node 8" in e for e in errors))


if __name__ == "__main__":
    unittest.main(verbosity=2)
