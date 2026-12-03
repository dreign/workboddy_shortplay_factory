"""AI 标识单测：命令构造与幂等标记，不跑真实 ffmpeg。"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import branding  # noqa: E402


class BrandingTest(unittest.TestCase):
    def setUp(self):
        self._ffmpeg = branding.FFMPEG
        branding.FFMPEG = "ffmpeg"

    def tearDown(self):
        branding.FFMPEG = self._ffmpeg

    def test_command(self):
        cmd = branding.stamp_cmd("in.mp4", "out.mp4")
        filt = cmd[cmd.index("-vf") + 1]
        self.assertIn("drawtext", filt)
        self.assertIn("box=1", filt)
        self.assertIn("x=w-tw-20", filt)
        self.assertEqual(cmd[cmd.index("-c:a") + 1], "copy")

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            r = branding.stamp(os.path.join(d, "no.mp4"))
        self.assertEqual(r["status"], "error")

    def test_marker_idempotent(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "E01_S01.mp4")
            with open(p, "wb") as f:
                f.write(b"fake")
            marker = os.path.join(d, ".E01_S01.mp4.brand")
            with open(marker, "w", encoding="utf-8") as f:
                f.write("already")
            r = branding.stamp(p, "E01_S01")
        self.assertEqual(r["status"], "already")


if __name__ == "__main__":
    unittest.main()
