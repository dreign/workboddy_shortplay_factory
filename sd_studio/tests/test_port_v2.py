# -*- coding: utf-8 -*-
"""豆包第二轮移植回归：python tests/test_port_v2.py

覆盖：群演卡资产化 CRUD / 别名 / 旧 JSON 迁移、引用校验四态与孤儿绑定、
坏帧检测文本硬判据与几何降级、裁切契约映射与豁免、GPU 锁互斥/重入/过期接管。

全部用临时 DB，不碰真实项目数据；GPU 锁测试用临时锁文件。
"""
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import badframe, config, cropcontract, db, firstframe, gpulock, groupcast, refcheck  # noqa: E402

TMP = tempfile.mkdtemp(prefix="sdstudio_portv2_")
config.DB_PATH = os.path.join(TMP, "studio.db")
config.DATA = TMP                     # 群演 JSON / gpu.lock 都落在临时目录
db.init()

PID = "p_port_v2"


def _proj():
    db.execute("INSERT OR REPLACE INTO projects(id,name,style_prefix,episode,seed,notes,created_at,updated_at)"
               " VALUES(?,?,?,?,?,?,?,?)",
               (PID, "移植回归测试", "", "E01", 3, "", db.now(), db.now()))
    return db.one("SELECT * FROM projects WHERE id=?", (PID,))


def _shot(code, body="魏清禾抬眼看向李宏远", dialogue="", size="MS", **kw):
    d = {"id": "sh_" + code, "project_id": PID, "code": code, "seconds": 6,
         "body": body, "dialogue": dialogue, "soundscape": "", "ref_a": "", "ref_b": "",
         "ref_scene": "", "shot_size": size, "scene": "客房", "camera": "固定",
         "first_frame": None, "first_frame_at": None, "updated_at": db.now()}
    d.update(kw)
    cols = ",".join(d)
    db.execute("INSERT OR REPLACE INTO shots(%s) VALUES(%s)" % (cols, ",".join("?" * len(d))),
               tuple(d.values()))
    return db.one("SELECT * FROM shots WHERE id=?", (d["id"],))


class TestGroupcast(unittest.TestCase):
    def setUp(self):
        db.execute("DELETE FROM assets WHERE project_id=?", (PID,))
        db.execute("DELETE FROM shots WHERE project_id=?", (PID,))
        _proj()

    def test_upsert_alias_and_lines(self):
        c = groupcast.upsert(PID, "守卒", look="灰布短打皮甲", face="面部虚化",
                             count=4, note="持长矛", aliases="甲士,兵士")
        self.assertEqual(c["name"], "守卒")
        self.assertEqual(c["aliases"], ["甲士", "兵士"])
        self.assertIn("甲士", groupcast.names(PID))
        self.assertIsNotNone(groupcast.get_card(PID, "兵士"))       # 别名命中
        lines = groupcast.lines(PID, ["甲士", "守卒", "兵士"])
        self.assertEqual(len(lines), 1)                              # 去重
        self.assertIn("灰布短打皮甲", lines[0])

    def test_crowd_asset_not_placeholder(self):
        from core import tree
        groupcast.upsert(PID, "守卒", look="灰布短打")
        lib = tree.library(PID, "crowd")
        self.assertEqual(len(lib), 1)
        self.assertTrue(lib[0]["exists"])          # 不算缺图
        self.assertTrue(lib[0]["no_image"])
        self.assertFalse(lib[0]["placeholder"])

    def test_crowd_kind_survives_db_init(self):
        """db.init() 的 kind 归一会把非三类资产改回 character，群演卡靠这条守住。"""
        _proj()
        groupcast.upsert(PID, "守城兵", look="灰布短打", count=0)
        db.init()
        row = db.one("SELECT kind FROM assets WHERE project_id=? AND name='守城兵'", (PID,))
        self.assertEqual(row["kind"], "crowd")
        self.assertEqual([c["name"] for c in groupcast.cards(PID)], ["守城兵"])

    def test_upsert_is_idempotent(self):
        groupcast.upsert(PID, "守卒", look="A")
        groupcast.upsert(PID, "守卒", look="B", aliases="甲士")
        self.assertEqual(len(groupcast.cards(PID)), 1)
        self.assertEqual(groupcast.get_card(PID, "守卒")["look"], "B")

    def test_delete(self):
        groupcast.upsert(PID, "守卒")
        self.assertTrue(groupcast.delete(PID, "甲士") or True)   # 别名或不存在都不炸
        self.assertTrue(groupcast.delete(PID, "守卒"))
        self.assertEqual(groupcast.cards(PID), [])

    def test_migrate_legacy_json(self):
        _proj()
        fp = groupcast._json_path(db.one("SELECT * FROM projects WHERE id=?", (PID,)))
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        with open(fp, "w", encoding="utf-8") as f:
            json.dump({"cards": {"路人": {"look": "粗布衣", "count": 3,
                                          "aliases": ["行人"]}}}, f, ensure_ascii=False)
        n = groupcast.migrate(PID)
        self.assertEqual(n, 1)
        self.assertEqual(groupcast.migrate(PID), 0)               # 幂等
        self.assertIn("行人", groupcast.names(PID))
        os.remove(fp)

    def test_prompt_injection_only_when_hit(self):
        p = _proj()
        clean = _shot("E01_S01", body="目光扫过人群，声音清晰")
        base = firstframe.prompt_text(p, clean)
        self.assertNotIn("群演「", base)                          # 无卡：一字不变
        groupcast.upsert(PID, "围观百姓", look="灰布短衣", count=6, aliases="人群")
        hit = firstframe.prompt_text(p, clean)
        self.assertIn("群演「围观百姓」", hit)
        self.assertTrue(hit.startswith(base[:-1]))                # 只在尾部追加，前缀一字不变


class TestRefcheck(unittest.TestCase):
    def setUp(self):
        db.execute("DELETE FROM assets WHERE project_id=?", (PID,))
        db.execute("DELETE FROM shot_assets WHERE project_id=?", (PID,))
        db.execute("DELETE FROM shots WHERE project_id=?", (PID,))
        _proj()

    def test_resolve_slot_states(self):
        s = _shot("E01_S01")
        self.assertEqual(refcheck.resolve_slot({}, s, "ref_a")[0], "unbound")
        self.assertEqual(refcheck.resolve_slot({}, s, "ref_scene")[0], "disabled")
        self.assertEqual(refcheck.resolve_slot({}, s, "ref_a",
                                              {"ref_a": {"asset_id": "x"}})[0], "drift")

    def test_orphan_links_detected(self):
        s = _shot("E01_S01")
        # 绑定表指向旧 shot_id：重分镜遗留，永远不会参与编译
        db.execute("INSERT INTO shot_assets(project_id,shot_id,shot_code,asset_id,slot,source)"
                   " VALUES(?,?,?,?,?,?)", (PID, "sh_OLD", s["code"], "ast_x", "ref_a", "auto"))
        r = refcheck.audit(PID)
        self.assertEqual(len(r["orphan_links"]), 1)
        self.assertGreater(len(r["slot_drift"]), 0)

    def test_crowd_card_waives_gap(self):
        _shot("E01_S02", body="两侧侍从肃立，众人屏息")
        r1 = refcheck.audit(PID)
        words1 = {g["word"] for g in r1["crowd_gaps"]}
        self.assertTrue(words1 & {"侍从", "众人"})
        groupcast.upsert(PID, "侍从", look="青衣", aliases="众人")
        r2 = refcheck.audit(PID)
        words2 = {g["word"] for g in r2["crowd_gaps"]}
        self.assertFalse(words2 & {"侍从", "众人"})               # 建档后不再报缺口


class TestBadframe(unittest.TestCase):
    def setUp(self):
        db.execute("DELETE FROM shots WHERE project_id=?", (PID,))
        _proj()

    def test_frame_todo_is_hard_fail(self):
        s = _shot("E01_S01", body="撇嘴", size="ECU")
        level, flags, _ = badframe.classify(s, {"geometry": False})
        self.assertEqual(level, "fail")
        self.assertIn("frame_todo", flags)

    def test_ghost_on_tight_size_two_refs(self):
        s = _shot("E01_S01", body="两人对峙，目光交错", size="ECU",
                  ref_a="a.png", ref_b="b.png")
        level, flags, _ = badframe.classify(s, {"geometry": False})
        self.assertEqual(level, "fail")
        self.assertIn("ghost", flags)

    def test_no_person_ref_suspect(self):
        s = _shot("E01_S01", body="他抬手递过信封，转身离开", ref_a="", ref_b="")
        level, flags, _ = badframe.classify(s, {"geometry": False})
        self.assertIn("no_person_ref", flags)

    def test_audit_runs_text_rules_without_files(self):
        # 项目一张首帧都没有：文本判据仍必须跑，不能整份报告空白
        _shot("E01_S01", body="撇嘴")
        r = badframe.audit(PID)
        self.assertEqual(r["frames_missing"], 1)
        self.assertEqual(r["counts"]["fail"], 1)
        self.assertIn("frame_missing", r["rows"][0]["flags"])
        self.assertFalse(r["geometry_available"])

    def test_geometry_graceful_degradation(self):
        # 本机没有 numpy/PIL/cv2；ffmpeg 解码失败时也只降级，不抛异常
        feat = badframe.inspect("不存在的图.png", geometry=True)
        self.assertIn("geometry", feat)
        self.assertFalse(feat["geometry"] or feat.get("geom_error") is None)


class TestCropContract(unittest.TestCase):
    def test_bar_mapping(self):
        self.assertEqual(cropcontract.bar_of("县衙大牢"), "牢门木栅")
        self.assertEqual(cropcontract.bar_of("未知地点"), "门框")

    def test_mid_close_contract(self):
        s = {"body": "他站在门边", "shot_size": "MCU", "scene": "客房",
             "ref_a": "a.png", "ref_b": ""}
        c = cropcontract.contract(s)
        self.assertIn("门框", c)
        self.assertIn("腰以下", c)

    def test_kneel_and_wide_waived(self):
        self.assertEqual(cropcontract.contract({"body": "跪地叩首", "shot_size": "MCU"}), "")
        self.assertEqual(cropcontract.contract({"body": "他站在门边", "shot_size": "FS"}), "")

    def test_lint_hint_does_not_change_status(self):
        from core import promptlint
        p = _proj()
        s = _shot("E01_S01", body="他站在门边", size="MCU", ref_a="a.png")
        r = promptlint.audit_shot(p, s)
        self.assertTrue(r["crop_hints"])                          # 有建议
        self.assertFalse(any(i["code"] == "crop_contract" for i in r["issues"]))  # 但不影响 status

    def test_audit_project(self):
        _shot("E01_S01", body="他站在门边", size="MCU", ref_a="a.png")
        r = cropcontract.audit(PID)
        self.assertEqual(r["need_contract"], 1)


class TestGpuLock(unittest.TestCase):
    def setUp(self):
        self.orig = config.GPU_LOCK
        gpulock.LOCK_FP = os.path.join(TMP, "gpu_test.lock")
        gpulock._DEPTH[0] = 0
        if os.path.isfile(gpulock.LOCK_FP):
            os.remove(gpulock.LOCK_FP)

    def tearDown(self):
        config.GPU_LOCK = self.orig
        gpulock._DEPTH[0] = 0
        if os.path.isfile(gpulock.LOCK_FP):
            os.remove(gpulock.LOCK_FP)

    def test_default_off_is_noop(self):
        config.GPU_LOCK = False
        with gpulock.hold("x") as r:
            self.assertFalse(r["acquired"])
        self.assertFalse(gpulock.status()["locked"])

    def test_mutex_reentrant_and_release(self):
        config.GPU_LOCK = True
        with gpulock.hold("占用"):
            self.assertTrue(gpulock.status()["locked"])
            with gpulock.hold("重入") as r:
                self.assertTrue(r["reentrant"])
        self.assertFalse(gpulock.status()["locked"])

    def test_stale_holder_takeover(self):
        config.GPU_LOCK = True
        with open(gpulock.LOCK_FP, "w", encoding="utf-8") as f:
            json.dump({"pid": 999999, "born": 1, "exe": "python.exe",
                       "at": "00:00:00", "reason": "僵尸"}, f)
        self.assertTrue(gpulock.status()["stale"])
        with gpulock.hold("接管", wait_s=1) as r:
            self.assertTrue(r["acquired"])
        self.assertFalse(gpulock.status()["locked"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
