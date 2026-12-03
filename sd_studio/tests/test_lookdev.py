# -*- coding: utf-8 -*-
"""造型/打光预设：Toonflow 模板翻译、三处提示词出口接入、项目配置。"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import assetimage, compiler, db, firstframe, lookdev  # noqa: E402


class TestLookdev(unittest.TestCase):
    def setUp(self):
        self._db = db.config.DB_PATH
        fd, self.tmp = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        os.remove(self.tmp)
        db.config.DB_PATH = self.tmp
        db.init()
        self.pid = "prj_ld"

    def tearDown(self):
        db.config.DB_PATH = self._db
        for p in (self.tmp, self.tmp + "-wal", self.tmp + "-shm"):
            if os.path.exists(p):
                os.remove(p)

    def test_templates_translated(self):
        back = lookdev.multi_angle_prompt("back", "<Picture 1>")
        self.assertIn("NEW CAMERA POSITION", back)
        self.assertIn("REVERSE VIEW", back)
        self.assertIn("back of the head", back)
        self.assertIn("<Picture 1>", back)
        left = lookdev.multi_angle_prompt("left_front")
        self.assertIn("toward the LEFT edge", left)
        self.assertIn("new camera is (-3.394, 0.0, 3.394)", left)
        film = lookdev.lighting_prompt("film")
        self.assertIn("Relight the reference image", film)
        self.assertIn("analogue-film finish", film)
        self.assertIn("never depict lamps", film)
        self.assertIn("[relight key azimuth:0deg elevation:25deg intensity:85%", film)
        neon = lookdev.lighting_prompt("neon")
        self.assertIn("rim intensity 65%", neon)
        self.assertIn("#ff67ca", neon)

    def test_camera_position_and_inpaint(self):
        self.assertEqual(lookdev.camera_position(90, 0, 4.8)[0], 4.8)
        self.assertEqual(lookdev.normalize_azimuth(540), -180)
        self.assertEqual(lookdev.inpaint_prompt("把杯子换成碗"), lookdev.INPAINT_INSTRUCTION + "\n\n重绘要求：\n把杯子换成碗")
        self.assertEqual(lookdev.inpaint_prompt(lookdev.INPAINT_INSTRUCTION + "\n\n重绘要求：\n把杯子换成碗"),
                         lookdev.INPAINT_INSTRUCTION + "\n\n重绘要求：\n把杯子换成碗")

    def test_empty_config_keeps_prompts(self):
        self.assertIsNone(lookdev.load(self.pid))
        self.assertEqual(lookdev.prefix_zh(self.pid), "")
        self.assertEqual(lookdev.prefix_en(self.pid), "")
        project = {"id": self.pid, "style_prefix": "都市写实"}
        shot = {"code": "E01_S01", "seconds": 5, "body": "两人在屋檐下对峙"}
        v = compiler.build_prompt_text(project, shot)
        self.assertNotIn("造型机位", v)
        self.assertNotIn("NEW CAMERA POSITION", v)
        self.assertNotIn("【打光方案】", firstframe.prompt_text(project, shot, refs=[]))

    def test_config_and_prompt_wiring(self):
        cfg = lookdev.save(self.pid, {"angle": "back", "light": "noir"})
        self.assertEqual(cfg["angle"], "back")
        self.assertEqual(lookdev.summary(self.pid)["light_label"], "暗影悬疑")
        zh = lookdev.prefix_zh(self.pid)
        self.assertIn("【造型机位】", zh)
        self.assertIn("绕主体水平移动 180°", zh)
        self.assertIn("【打光方案】暗影悬疑", zh)
        en = lookdev.prefix_en(self.pid)
        self.assertIn("REVERSE VIEW", en)
        self.assertIn("monochromatic cinematic mood", en)

        project = {"id": self.pid, "style_prefix": "都市写实"}
        shot = {"code": "E01_S01", "seconds": 5, "body": "两人在屋檐下对峙"}
        self.assertIn("REVERSE VIEW", compiler.build_prompt_text(project, shot))  # 视频出口用 Toonflow 英文模板
        self.assertIn("【造型机位】", firstframe.prompt_text(project, shot, refs=[]))
        self.assertIn("【打光方案】", firstframe.prompt_text(project, shot, refs=[]))
        asset = {"kind": "character", "name": "林越", "summary": "青年男性"}
        self.assertIn("【造型机位】", assetimage.prompt_text(project, asset, layout="portrait"))
        # sheet 版式写死四视图光影统一，不叠加打光
        self.assertNotIn("【打光方案】", assetimage.prompt_text(project, asset, layout="sheet"))

        lookdev.clear(self.pid)
        self.assertIsNone(lookdev.load(self.pid))
        self.assertEqual(lookdev.prefix_zh(self.pid), "")

    def test_invalid_and_presets(self):
        with self.assertRaises(ValueError):
            lookdev.save(self.pid, {"angle": "sideways"})
        with self.assertRaises(ValueError):
            lookdev.save(self.pid, {"light": "disco"})
        p = lookdev.presets()
        self.assertEqual(len(p["angles"]), 10)
        self.assertEqual(len(p["lights"]), 8)


if __name__ == "__main__":
    unittest.main()
