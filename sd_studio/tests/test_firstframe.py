"""首帧图回归测试：python tests/test_firstframe.py

覆盖：参考图去重与缺失过滤、提示词锁定行、工作流图结构（含自动增长槽）、
无参考图的空镜、收图改名、旧图归档、宽高/种子解析。
"""
import json
import os
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import compiler, config, db, firstframe  # noqa: E402

TMP = tempfile.mkdtemp(prefix="sdstudio_ff_")
config.DB_PATH = os.path.join(TMP, "studio.db")
config.COMFY_INPUT = os.path.join(TMP, "input")
config.COMFY_OUTPUT = os.path.join(TMP, "output")
os.makedirs(config.COMFY_INPUT, exist_ok=True)
os.makedirs(config.COMFY_OUTPUT, exist_ok=True)
db.init()

PROJECT = {
    "id": "p1", "name": "首帧测试", "episode": "E01", "seed": 7,
    "style_prefix": "现代都市写实真人短剧，9:16 竖屏",
}

SHOT = {
    "code": "E01_S01", "body": "夜雨街口，两人共撑一把黑伞站在斑马线上",
    "shot_size": "中景", "camera": "固定", "scene": "雨夜街口",
    "ref_a": "苏念念.png", "ref_b": "顾北辰.png",
}


def touch(rel, data=b"\x89PNG\r\n\x1a\n"):
    full = os.path.join(config.COMFY_INPUT, rel)
    os.makedirs(os.path.dirname(full) or config.COMFY_INPUT, exist_ok=True)
    with open(full, "wb") as f:
        f.write(data)
    return rel


def fake_object_info():
    """只放首帧工作流用到的节点；images 按真实 ComfyUI 的自动增长声明给出。"""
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
        "LoadImage": {"input": {"required": {"image": ["A"]}}, "output": ["IMAGE", "MASK"]},
    }


class FirstframeTests(unittest.TestCase):
    def setUp(self):
        touch("苏念念.png")
        touch("顾北辰.png")
        touch("场景A_夜雨街道.png")

    def test_refs_dedupe_and_missing(self):
        shot = dict(SHOT, ref_b="苏念念.png")
        self.assertEqual(firstframe.refs_of(shot), ["苏念念.png"])
        shot2 = dict(SHOT, ref_b="不存在.png")
        self.assertEqual(firstframe.refs_of(shot2), ["苏念念.png"])

    def test_refs_scene_switch(self):
        shot = dict(SHOT, ref_scene="场景A_夜雨街道.png")
        self.assertEqual(len(firstframe.refs_of(shot, use_scene=False)), 2)
        self.assertEqual(len(firstframe.refs_of(shot, use_scene=True)), 3)

    def test_prompt_locks_refs(self):
        text = firstframe.prompt_text(PROJECT, SHOT)
        self.assertIn("现代都市写实真人短剧", text)
        self.assertIn("斑马线", text)
        self.assertIn("<image1>", text)
        self.assertIn("<image2>", text)
        self.assertIn("中景", text)
        self.assertTrue(text.endswith("。"))

    def test_prompt_single_ref(self):
        shot = dict(SHOT, ref_b="苏念念.png")
        text = firstframe.prompt_text(PROJECT, shot)
        self.assertIn("<image1>", text)
        self.assertNotIn("<image2>", text)
        self.assertIn("只保留这一位主要人物", text)

    def test_prompt_no_ref(self):
        """空镜不给参考图时不能诱导模型自己编一个主角。"""
        shot = {"code": "E01_S09", "body": "空荡的村委办公室，一张旧木桌"}
        text = firstframe.prompt_text(PROJECT, shot, refs=[])
        self.assertIn("不出现无法确定身份的人物特写", text)
        self.assertNotIn("人物在中景", text)

    def test_prompt_no_ref_but_person(self):
        """正文里有动作/人名时，即使没有参考图也不能写成空镜。"""
        shot = {"code": "E01_S10", "body": "张桂兰叉腰，居高临下，尖声"}
        self.assertTrue(firstframe.has_person(PROJECT, shot))
        text = firstframe.prompt_text(PROJECT, shot, refs=[])
        self.assertIn("只保留描述中提到的人物", text)
        self.assertNotIn("不出现无法确定身份的人物特写", text)

    def test_person_by_asset_name(self):
        """正文没写动作词，但点到项目里的人物名，也要算有人。"""
        db.upsert_asset(PROJECT["id"], {"role": "char_a", "kind": "character",
                                        "name": "魏老根", "code": "wei"})
        shot = {"code": "E01_S11", "body": "魏老根坐在门槛上，木牌挂在门框"}
        self.assertTrue(firstframe.has_person(PROJECT, shot))

    def test_compile_graph(self):
        api = firstframe.compile(PROJECT, SHOT, width=512, height=896, seed=123)
        p = api["prompt"]
        self.assertEqual(p["5"]["inputs"]["width"], 512)
        self.assertEqual(p["5"]["inputs"]["height"], 896)
        self.assertEqual(p["10"]["inputs"]["noise_seed"], 123)
        # 两张参考图 → 两个 LoadImage + 两条自动增长槽
        refs = [k for k in p["6"]["inputs"] if k.startswith("images.")]
        self.assertEqual(sorted(refs), ["images.image_1", "images.image_2"])
        self.assertEqual(p["6"]["inputs"]["images.image_1"], ["21", 0])
        self.assertEqual(p["6"]["inputs"]["images.image_2"], ["22", 0])
        self.assertEqual(p["13"]["inputs"]["filename_prefix"], "短剧/首帧/E01/E01_S01")
        self.assertEqual(api["_sd_studio"]["steps"], 8)

    def test_compile_no_refs_validates(self):
        shot = {"code": "E01_S09", "body": "空荡的办公室"}
        api = firstframe.compile(PROJECT, shot, refs=[])
        self.assertFalse([k for k in api["prompt"]["6"]["inputs"] if k.startswith("images.")])
        ok, errors = compiler.validate_prompt(api, fake_object_info())
        self.assertTrue(ok, errors)

    def test_compile_with_refs_validates(self):
        ok, errors = compiler.validate_prompt(firstframe.compile(PROJECT, SHOT),
                                              fake_object_info())
        self.assertTrue(ok, errors)

    def test_seed_fallback(self):
        proj = dict(PROJECT, seed=-1)
        p = firstframe.compile(proj, SHOT)["prompt"]
        self.assertGreaterEqual(p["10"]["inputs"]["noise_seed"], 0)
        self.assertLess(p["10"]["inputs"]["noise_seed"], 2 ** 31)

    def test_collect_latest(self):
        folder = firstframe.folder(PROJECT)
        os.makedirs(folder, exist_ok=True)
        old = os.path.join(folder, "E01_S01_00001_.png")
        new = os.path.join(folder, "E01_S01_00002_.png")
        with open(old, "wb") as f:
            f.write(b"old")
        with open(new, "wb") as f:
            f.write(b"new")
        os.utime(old, (time.time() - 60, time.time() - 60))
        rel = firstframe.collect(PROJECT, "E01_S01")
        self.assertEqual(rel, "短剧/首帧/E01/E01_S01.png")
        with open(os.path.join(config.COMFY_OUTPUT, rel), "rb") as f:
            self.assertEqual(f.read(), b"new")

    def test_archive_moves_old(self):
        folder = firstframe.folder(PROJECT)
        os.makedirs(folder, exist_ok=True)
        target = os.path.join(folder, "E01_S01.png")
        with open(target, "wb") as f:
            f.write(b"v1")
        moved = firstframe.archive(PROJECT, ["E01_S01"])
        self.assertEqual(len(moved), 1)
        self.assertFalse(os.path.isfile(target))
        self.assertTrue(any("_stale" in m for m in moved))
        # 没有旧图时不能报错
        self.assertEqual(firstframe.archive(PROJECT, ["E01_S02"]), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
