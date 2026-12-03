"""资产图回归测试：python tests/test_assetimage.py

覆盖：按类型的尺寸与取景提示词、类型化负面词、零参考工作流图结构、
按代号派生的稳定种子、收图搬进 input、落库并重指镜头参考槽。
"""
import json
import os
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import assetimage, compiler, config, db  # noqa: E402

TMP = tempfile.mkdtemp(prefix="sdstudio_ast_")
config.DB_PATH = os.path.join(TMP, "studio.db")
config.COMFY_INPUT = os.path.join(TMP, "input")
config.COMFY_OUTPUT = os.path.join(TMP, "output")
os.makedirs(config.COMFY_INPUT, exist_ok=True)
os.makedirs(config.COMFY_OUTPUT, exist_ok=True)
db.init()

PROJECT = {
    "id": "p1", "name": "资产测试", "episode": "E01", "seed": 100,
    "style_prefix": "山东农村现实主义短剧，9:16 竖屏，写实人像，情绪特写优先，自然光",
}

CHAR = {
    "id": "ast_c1", "code": "C01", "kind": "character", "role": "char_a",
    "name": "魏清禾",
    "summary": "22岁女性，貌美沉静，眼神坚韧，素色布衣，情绪克制不外放",
}
SCENE = {
    "id": "ast_s1", "code": "S03", "kind": "scene", "role": "scene",
    "name": "魏家老宅院子",
    "summary": "枣庄魏家村土坯老宅，土院墙、木门、门槛，北方农村日景",
}
PROP = {
    "id": "ast_p1", "code": "P01", "kind": "prop", "role": "prop",
    "name": "油布铁盒",
    "summary": "锈迹斑斑的长方形铁盒，油布层层包裹，盒盖有五角星刻痕",
}


def fake_object_info():
    """资产图用到的 13 个节点；TextEncode 的 images 是自动增长槽（可为 0 项）。"""
    return {
        "UNETLoader": {"input": {"required": {"unet_name": ["A"], "weight_dtype": ["default"]}}, "output": ["MODEL"]},
        "QwenImage21Cache": {"input": {"required": {"model": ["MODEL"], "device": ["auto"], "dtype": ["default"]}}, "output": ["MODEL"]},
        "CLIPLoader": {"input": {"required": {"clip_name": ["A"], "type": ["qwen_image"], "device": ["default"]}}, "output": ["CLIP"]},
        "VAELoader": {"input": {"required": {"vae_name": ["A"]}}, "output": ["VAE"]},
        "EmptyLatentImage": {"input": {"required": {"width": ["INT"], "height": ["INT"], "batch_size": ["INT"]}}, "output": ["LATENT"]},
        "TextEncodeQwenImage21": {"input": {"required": {
            "clip": ["CLIP"], "prompt": ["STRING"], "negative_prompt": ["STRING"],
            "resolution": ["INT"], "images": ["COMFY_AUTOGROW_V3", {"template": {}, "min": 0}],
        }}, "output": ["CONDITIONING", "CONDITIONING", "LATENT"]},
        "CFGGuider": {"input": {"required": {"model": ["MODEL"], "positive": ["CONDITIONING"],
                                              "negative": ["CONDITIONING"], "cfg": ["FLOAT"]}}, "output": ["GUIDER"]},
        "KSamplerSelect": {"input": {"required": {"sampler_name": ["euler"]}}, "output": ["SAMPLER"]},
        "ManualSigmas": {"input": {"required": {"sigmas": ["STRING"]}}, "output": ["SIGMAS"]},
        "RandomNoise": {"input": {"required": {"noise_seed": ["INT"]}}, "output": ["NOISE"]},
        "SamplerCustomAdvanced": {"input": {"required": {"noise": ["NOISE"], "guider": ["GUIDER"],
                                                         "sampler": ["SAMPLER"], "sigmas": ["SIGMAS"],
                                                         "latent_image": ["LATENT"]}}, "output": ["LATENT", "LATENT"]},
        "VAEDecode": {"input": {"required": {"samples": ["LATENT"], "vae": ["VAE"]}}, "output": ["IMAGE"]},
        "SaveImage": {"input": {"required": {"images": ["IMAGE"], "filename_prefix": ["STRING"]}}, "output": []},
    }


class AssetImageTests(unittest.TestCase):
    def test_sizes_by_kind(self):
        self.assertEqual(assetimage.size_of(CHAR), (768, 1344))
        self.assertEqual(assetimage.size_of(SCENE), (768, 1344))
        self.assertEqual(assetimage.size_of(PROP), (1024, 1024))
        # 显式传尺寸优先，用于临时试跑
        self.assertEqual(assetimage.size_of(CHAR, 512, 640), (512, 640))

    def test_prompt_character_sheet(self):
        """人物默认走用户给定的定型稿模板：上 2/3 面部特写 + 下 1/3 无头三视图。"""
        text = assetimage.prompt_text(PROJECT, CHAR)
        self.assertIn("山东农村现实主义短剧", text)
        self.assertIn("上边2/3画面超大面部正面特写", text)
        self.assertIn("无头三视图", text)
        self.assertIn("正面全身、侧面全身，背面全身", text)
        self.assertIn("纯灰平铺灰色背景", text)
        self.assertIn("人物描述：魏清禾", text)
        self.assertIn("素色布衣", text)
        self.assertTrue(text.endswith("。"))
        # 定型稿要平铺无景深，风格前缀里的"情绪特写优先"必须被剪掉
        self.assertNotIn("情绪特写优先", text)
        # 资产图不该带剧情语义（否则每镜的资产图都不一样）
        self.assertNotIn("雨", text)

    def test_prompt_character_portrait(self):
        """单人半身版：不铺版式，把脸和上身交代清楚。"""
        text = assetimage.prompt_text(PROJECT, CHAR, layout="portrait")
        self.assertIn("只出现这一位人物", text)
        self.assertIn("膝盖以上", text)
        self.assertIn("五分之一", text)
        self.assertIn("768×1344", text)
        self.assertNotIn("无头三视图", text)
        self.assertNotIn("情绪特写优先", text)

    def test_layout_of(self):
        self.assertEqual(assetimage.layout_of(CHAR), "sheet")
        self.assertEqual(assetimage.layout_of(CHAR, "portrait"), "portrait")
        self.assertEqual(assetimage.layout_of(CHAR, "胡说"), "sheet")
        # 场景/道具没有版式概念，传了也不生效
        self.assertEqual(assetimage.layout_of(SCENE, "sheet"), "single")
        self.assertEqual(assetimage.layout_of(PROP, "portrait"), "single")

    def test_prompt_scene_is_empty(self):
        text = assetimage.prompt_text(PROJECT, SCENE)
        self.assertIn("空镜", text)
        self.assertIn("不出现任何人物", text)
        self.assertIn("768×1344", text)
        # 风格前缀里"写实人像"这类分句不能带进空镜，否则模型会往人物特写走
        self.assertNotIn("写实人像", text)
        self.assertIn("山东农村现实主义短剧", text)

    def test_style_of_keeps_character_prefix(self):
        self.assertIn("写实人像", assetimage.style_of(PROJECT, "character"))
        scene_style = assetimage.style_of(PROJECT, "scene")
        self.assertNotIn("写实人像", scene_style)
        self.assertIn("9:16 竖屏", scene_style)
        # 前缀被剪空时要有兜底，不能生成"资产参考图，竖幅，832×1216"这种半截句子
        empty = assetimage.style_of({"style_prefix": "写实人像，情绪特写优先"}, "scene")
        self.assertIn("写实质感", empty)

    def test_ratio_label(self):
        self.assertEqual(assetimage.ratio_label(768, 1344), "竖幅 9:16")
        self.assertEqual(assetimage.ratio_label(832, 1216), "竖幅 2:3")
        self.assertEqual(assetimage.ratio_label(1024, 1024), "方形 1:1")

    def test_prompt_prop_is_still_life(self):
        text = assetimage.prompt_text(PROJECT, PROP)
        self.assertIn("静物特写", text)
        self.assertIn("只出现这一件道具", text)
        self.assertIn("1024×1024", text)

    def test_negative_by_kind(self):
        # 定型稿是一张画布里多视角：不能排"多人/全身像"，否则三视图会被压成一个全身像
        sheet = assetimage.negative(CHAR)
        self.assertIn("多余人物", sheet)
        self.assertIn("视图重叠", sheet)
        self.assertNotIn("合影", sheet)
        self.assertNotIn("全身像", sheet)
        # 单人半身版反过来，必须排掉全身/远景
        portrait = assetimage.negative(CHAR, "portrait")
        self.assertIn("全身像", portrait)
        self.assertIn("人物过小", portrait)
        self.assertIn("人影", assetimage.negative(SCENE))
        self.assertIn("多个同类物体", assetimage.negative(PROP))
        # 三类都要继承首帧那套通用负面词
        for a in (CHAR, SCENE, PROP):
            self.assertIn("畸形肢体", assetimage.negative(a))

    def test_compile_graph(self):
        api = assetimage.compile(PROJECT, CHAR, seed=42)
        p = api["prompt"]
        self.assertEqual(len(p), 13)
        self.assertEqual(p["5"]["inputs"]["width"], 768)
        self.assertEqual(p["5"]["inputs"]["height"], 1344)
        self.assertEqual(p["10"]["inputs"]["noise_seed"], 42)
        self.assertEqual(p["13"]["inputs"]["filename_prefix"], "短剧/资产/E01/C01")
        # 零参考：一张 LoadImage 都不该有
        self.assertFalse([k for k in p if p[k]["class_type"] == "LoadImage"])
        self.assertEqual(api["_sd_studio"]["template"], "qwen_asset")
        self.assertEqual(api["_sd_studio"]["refs"], 0)
        self.assertEqual(api["_sd_studio"]["layout"], "sheet")

    def test_compile_validates(self):
        for a in (CHAR, SCENE, PROP):
            ok, errors = compiler.validate_prompt(assetimage.compile(PROJECT, a),
                                                  fake_object_info())
            self.assertTrue(ok, errors)

    def test_seed_stable_per_code(self):
        """同一素材反复重生：不给 seed 也要落到同一个值，否则每次都换一张脸。"""
        a = assetimage.seed_of(PROJECT, CHAR)
        self.assertEqual(a, assetimage.seed_of(PROJECT, dict(CHAR)))
        self.assertNotEqual(a, assetimage.seed_of(PROJECT, dict(CHAR, code="C02")))
        # 显式给 seed 就照用（"就要这一版"），不再叠代号偏移
        self.assertEqual(assetimage.seed_of(PROJECT, CHAR, 7), 7)
        self.assertEqual(assetimage.seed_of(PROJECT, SCENE, 7), 7)
        self.assertGreaterEqual(a, 0)
        self.assertLess(a, 2 ** 31)

    def test_collect_moves_into_input(self):
        folder = assetimage.folder(PROJECT)
        os.makedirs(folder, exist_ok=True)
        old = os.path.join(folder, "C01_00001_.png")
        new = os.path.join(folder, "C01_00002_.png")
        stable = os.path.join(folder, "C01.png")
        for path, data in ((old, b"old"), (new, b"new"), (stable, b"stable")):
            with open(path, "wb") as f:
                f.write(data)
        os.utime(old, (time.time() - 90, time.time() - 90))
        os.utime(stable, (time.time() - 30, time.time() - 30))

        rel, meta = assetimage.collect(PROJECT, CHAR)
        self.assertTrue(rel.startswith("sd_studio/C01_"))
        self.assertTrue(rel.endswith(".png"))
        # 参考图必须落在 input：LoadImage 只读 input 目录
        with open(os.path.join(config.COMFY_INPUT, rel), "rb") as f:
            self.assertEqual(f.read(), b"new")
        self.assertEqual(meta["bytes"], 3)
        self.assertTrue(meta["sha256"])
        self.assertEqual(meta["source"], "短剧/资产/E01/C01_00002_.png")

    def test_collect_missing_returns_none(self):
        rel, meta = assetimage.collect(PROJECT, {"code": "NOPE", "kind": "prop"})
        self.assertIsNone(rel)
        self.assertEqual(meta, {})

    def test_save_repoints_shot_slots(self):
        db.execute(
            """INSERT OR IGNORE INTO projects(id,name,episode,seed,created_at,updated_at)
               VALUES(?,?,?,?,?,?)""",
            (PROJECT["id"], PROJECT["name"], "E01", 100, db.now(), db.now()),
        )
        asset = db.upsert_asset(PROJECT["id"], {
            "role": "char_a", "kind": "character", "code": "C01",
            "name": "魏清禾", "filename": "sd_studio/C01_old.png",
        })
        db.upsert_shot(PROJECT["id"], {
            "code": "E01_S01", "body": "魏清禾站在门槛", "ref_a": "sd_studio/C01_old.png",
            "ref_b": "sd_studio/C01_old.png",
        })
        rel = "sd_studio/C01_new.png"
        assetimage.save(asset["id"], rel, {"sha256": "abc"})
        saved = db.one("SELECT * FROM assets WHERE id=?", (asset["id"],))
        self.assertEqual(saved["filename"], rel)
        self.assertEqual(saved["image_at"][:4], db.now()[:4])
        shot = db.one("SELECT * FROM shots WHERE project_id=? AND code='E01_S01'",
                      (PROJECT["id"],))
        # 旧文件的槽位必须一起指过来，否则镜头还挂在已作废的路径上
        self.assertEqual(shot["ref_a"], rel)
        self.assertEqual(shot["ref_b"], rel)


if __name__ == "__main__":
    unittest.main(verbosity=2)
