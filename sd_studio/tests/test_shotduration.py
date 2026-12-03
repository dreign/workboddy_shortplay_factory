# -*- coding: utf-8 -*-
"""按 H3 本机能力重算分镜时长：估算口径、dry_run、落库与指纹语义。"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import db, native_audio, shotduration  # noqa: E402


class TestShotduration(unittest.TestCase):
    def setUp(self):
        self._db = db.config.DB_PATH
        fd, self.tmp = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        os.remove(self.tmp)
        db.config.DB_PATH = self.tmp
        db.init()
        self.pid = "prj_dur"
        db.execute("INSERT INTO projects(id,name) VALUES(?,?)", (self.pid, "测试"))
        for code, secs, body, dlg in [
            ("E01_S01", 30.2, "暖黄台灯，房间精致，清禾坐在床边慢慢叠衣服，手机弹出婆婆微信消息",
             "李宏远：我妈的话你听见了。明天宴会上，别乱说话。你的出身，上不了台面。"),
            ("E01_S02", 30.2, "魏清禾停下手上动作，慢慢转头看向他，眼神平静",
             "魏清禾：如果我说，我爷爷的身份，是能吓到你们所有人的那种呢？"),
            ("E01_S03", 30.2, "特写：清禾伸手，从枕头底下摸出一把小小的铜钥匙，指尖摩挲。", ""),
            ("E01_S04", 5.0, "他转身离开。", ""),
        ]:
            db.execute(
                "INSERT INTO shots(id,project_id,code,seconds,body,dialogue,episode_no,content_hash) "
                "VALUES(?,?,?,?,?,?,1,'old_hash')", (db.new_id("s"), self.pid, code, secs, body, dlg))

    def tearDown(self):
        db.config.DB_PATH = self._db
        for p in (self.tmp, self.tmp + "-wal", self.tmp + "-shm"):
            if os.path.exists(p):
                os.remove(p)

    def test_estimate_clamps_and_reports_reason(self):
        e = shotduration.estimate({"body": "他转身离开。", "dialogue": ""})
        self.assertEqual(e["seconds"], 5.0)
        self.assertEqual(e["by"], "body")
        e = shotduration.estimate({"body": "", "dialogue": "李四：" + "你好" * 30})
        self.assertEqual(e["seconds"], 10.0)
        self.assertEqual(e["by"], "dialogue")
        e = shotduration.estimate({"body": "", "dialogue": "张三：你好。", "seconds": 8}, min_sec=3, max_sec=7)
        self.assertEqual(e["seconds"], 3.0)  # 0.4s 抬到下限 3s
        self.assertEqual(e["seconds"] <= 10, True)

    def test_estimate_uses_project_cps(self):
        native_audio.save(self.pid, {"pace": {"cps": 7.5}})   # 上限 8 字/秒
        e = shotduration.estimate({"body": "", "dialogue": "李四：" + "你好" * 25}, self.pid)
        self.assertEqual(e["cps"], 7.5)
        self.assertEqual(e["speech_sec"], 6.7)              # 50 字 ÷ 7.5

    def test_dry_run_does_not_write_and_keeps_hash(self):
        r = shotduration.retime(self.pid, dry_run=True)
        self.assertEqual(r["changed"], 3)
        self.assertEqual(r["total"], 4)
        self.assertTrue(r["dry_run"])
        row = db.one("SELECT seconds,content_hash FROM shots WHERE code='E01_S01'")
        self.assertEqual(row["seconds"], 30.2)
        self.assertEqual(row["content_hash"], "old_hash")

    def test_retime_applies_and_summary(self):
        r = shotduration.retime(self.pid)
        self.assertEqual(r["changed"], 3)
        row = db.one("SELECT seconds,content_hash FROM shots WHERE code='E01_S01'")
        self.assertTrue(5 <= row["seconds"] <= 10)
        # 保留旧指纹：下一轮编译按内容变化重新出片
        self.assertEqual(row["content_hash"], "old_hash")
        s = shotduration.summary(self.pid)
        self.assertEqual(s["shots"], 4)
        self.assertEqual(s["over10"], 0)
        self.assertEqual(s["in_range"], 4)
        # 第二遍幂等
        self.assertEqual(shotduration.retime(self.pid)["changed"], 0)

    def test_scope_filters(self):
        r = shotduration.retime(self.pid, shot_codes=["E01_S01"])
        self.assertEqual(r["changed"], 1)
        self.assertEqual(r["total"], 1)
        r = shotduration.retime(self.pid, episode_no=9)
        self.assertEqual(r["total"], 0)


if __name__ == "__main__":
    unittest.main()
