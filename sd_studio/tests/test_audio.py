"""响度对齐单测：只测命令构造与判定，不跑真实 ffmpeg。"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import audio  # noqa: E402

STATS = {
    "input_i": -8.39, "input_tp": -0.07, "input_lra": 2.4,
    "input_thresh": -21.22, "target_offset": -7.0,
}


class AudioTest(unittest.TestCase):
    def setUp(self):
        self._ffmpeg = audio.FFMPEG

    def tearDown(self):
        audio.FFMPEG = self._ffmpeg

    def test_target_and_tolerance(self):
        self.assertEqual(audio.TARGET_LUFS, -18.0)
        self.assertEqual(audio.MAX_TP, -1.0)
        self.assertTrue(audio.is_aligned({"input_i": -17.9, "input_tp": -2.0}))
        self.assertFalse(audio.is_aligned({"input_i": -16.0, "input_tp": -2.0}))
        self.assertFalse(audio.is_aligned({"input_i": -18.0, "input_tp": -0.5}))

    def test_two_pass_command(self):
        audio.FFMPEG = "ffmpeg"
        cmd = audio.normalize_cmd("in.mp4", "out.mp4", STATS)
        filt = cmd[cmd.index("-af") + 1]
        for part in ("I=-18.0", "TP=-1.0", "linear=true", "measured_I=-8.39",
                     "measured_TP=-0.07", "offset=-7.0"):
            self.assertIn(part, filt)
        self.assertIn("-c:v", cmd)
        self.assertEqual(cmd[cmd.index("-c:v") + 1], "copy")

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            r = audio.align(os.path.join(d, "no.mp4"), "E01_S99")
        self.assertEqual(r["status"], "error")


if __name__ == "__main__":
    unittest.main()
