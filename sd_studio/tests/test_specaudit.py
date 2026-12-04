# -*- coding: utf-8 -*-
"""规范校对回归：python tests/test_specaudit.py

覆盖《H3 规范 V1.3.1》校对引擎与修复器：
- 去重/去剧作标记的文本清理
- 场景头从剧本 synopsis 解析到场景资产名
- 分镜规则命中（场景头不可解析 / 重复段 / 台词超容量 / 说话人未建档 / 裸奔）
- 素材规则命中（场景名含斜杠 / 场景未被引用 / 人物未绑定）
- 视频提示词结构层开关
"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import compiler, config, db, era_lock, specaudit, specfix  # noqa: E402

TMP = tempfile.mkdtemp(prefix="sdstudio_spec_")
config.DB_PATH = os.path.join(TMP, "studio.db")
db.init()

PID = "prj_spec_test"


def _shot(code, **kw):
    base = {"code": code, "project_id": PID, "episode_no": 1, "seconds": 6.0,
            "body": "日｜内｜李家客厅。张桂兰抬手打翻菜篮子，青菜滚了一地",
            "dialogue": "张桂兰：魏清禾，你耳朵不好使吗？",
            "soundscape": "啪嗒，重物落地音效", "scene": "日｜内｜李家客厅",
            "shot_size": "MS", "camera": "固定机位", "ref_a": "", "ref_b": "",
            "ref_scene": ""}
    base.update(kw)
    return base


class TestTextClean(unittest.TestCase):
    def test_dedupe_removes_repeated_segment(self):
        self.assertEqual(specaudit.dedupe_text("甲；甲；乙"), "甲；乙")

    def test_dedupe_drops_placeholder(self):
        self.assertEqual(specaudit.dedupe_text("镜头；镜头；全景，院子"), "全景，院子")

    def test_clean_sfx_strips_hook_tag(self):
        self.assertEqual(specfix.clean_sfx("环境音；钩子：C08 记忆闪回"), "环境音")

    def test_header_from_synopsis_matches_asset(self):
        scenes = [{"name": "李家客厅"}, {"name": "酒店门外/村口"}]
        ep = {"synopsis": "日｜内｜李家客厅"}
        h, why = specfix.header_of(ep, scenes)
        self.assertEqual(h, "日｜内｜李家客厅")
        self.assertEqual(why, "matched")

    def test_header_override_and_trailing_tag(self):
        scenes = [{"name": "魏家老宅院子"}]
        h, why = specfix.header_of({"synopsis": "日｜内｜魏家老宅院内｜大结局"}, scenes)
        self.assertEqual(h, "日｜外｜魏家老宅院子")
        self.assertEqual(why, "override")


class TestShotRules(unittest.TestCase):
    def _seed(self, shots, assets=None):
        db.execute("DELETE FROM shots WHERE project_id=?", (PID,))
        db.execute("DELETE FROM shot_assets WHERE project_id=?", (PID,))
        db.execute("DELETE FROM episodes WHERE project_id=?", (PID,))
        db.execute("DELETE FROM assets WHERE project_id=?", (PID,))
        db.execute("DELETE FROM projects WHERE id=?", (PID,))
        db.execute("INSERT INTO projects(id,name,episode,seed,style_prefix) "
                   "VALUES(?,?,?,?,?)", (PID, "校对测试", "E01", 1, ""))
        db.execute("INSERT INTO episodes(id,project_id,no,code,title,synopsis,status) "
                   "VALUES(?,?,?,?,?,?,?)",
                   ("ep1", PID, "1", "E01", "李家客厅", "日｜内｜李家客厅", "ready"))
        for s in shots:
            db.upsert_shot(PID, s)
        for a in (assets or []):
            db.upsert_asset(PID, a)

    def _issues(self):
        r = specaudit.audit(PID)
        return {x["id"]: x for x in r["rules"]}, r["counts"]

    def test_clean_shot_has_no_content_block(self):
        self._seed([_shot("E01_S01", ref_a="C01.png")], [
            {"project_id": PID, "kind": "scene", "name": "李家客厅", "filename": "S01.png"},
            {"project_id": PID, "kind": "character", "name": "张桂兰",
             "filename": "C01.png"}])
        rules, _ = self._issues()
        self.assertNotIn("J-01", rules)          # 描述非空
        self.assertNotIn("J-02", rules)          # 无重复段
        self.assertNotIn("J-03", rules)          # 场景头可解析
        self.assertNotIn("J-07", rules)          # 台词装得下
        self.assertNotIn("J-08", rules)          # 说话人已建档
        self.assertNotIn("J-10", rules)          # 已绑参考图

    def test_bad_scene_header_detected(self):
        # 正文不出现地点词，场景头又是「场1」，binder 才能真的解析不到
        self._seed([_shot("E01_S01", scene="场1", ref_a="C01.png",
                          body="张桂兰抬手打翻菜篮子，青菜滚了一地")],
                   [{"project_id": PID, "kind": "scene", "name": "李家客厅",
                     "filename": "S01.png"}])
        rules, _ = self._issues()
        self.assertIn("J-03", rules)
        self.assertEqual(rules["J-03"]["count"], 1)

    def test_duplicate_body_detected(self):
        self._seed([_shot("E01_S01", body="甲动作；甲动作")])
        rules, _ = self._issues()
        self.assertIn("J-02", rules)

    def test_j06_mcu_word_not_mismatched(self):
        """「中近景」含子串「近景」，MCU 镜不该因此被判景别矛盾。"""
        self._seed([_shot("E01_S01", shot_size="MCU",
                          body="中近景，李家客厅沙发前，暖黄灯从侧面落下，张桂兰叉腰开口")])
        rules, _ = self._issues()
        self.assertNotIn("J-06", rules)

    def test_j06_real_mismatch_still_flagged(self):
        """字段 MS、正文写「全景」，仍要报。"""
        self._seed([_shot("E01_S01", shot_size="MS",
                          body="全景，李家客厅沙发前，暖黄灯从侧面落下，张桂兰叉腰开口")])
        rules, _ = self._issues()
        self.assertIn("J-06", rules)
        self.assertEqual(rules["J-06"]["count"], 1)

    def test_j05_template_passes(self):
        """按模板补足「景别+空间锚+光位」后不再报 J-05。"""
        self._seed([_shot("E01_S01", body="中近景，李家客厅沙发前，暖黄灯从侧面落下，张桂兰叉腰开口")])
        rules, _ = self._issues()
        self.assertNotIn("J-05", rules)

    def test_m06_ignores_quoted_address(self):
        """引号里转述的「二叔」不是对张桂兰的称呼，不该要求登记别名。"""
        self._seed([_shot("E01_S01", body='中景，李家客厅沙发旁，张桂兰听见"二叔""老家"，嗤笑一声')],
                   [{"project_id": PID, "kind": "character", "name": "张桂兰",
                     "filename": "C01.png"}])
        rules, _ = self._issues()
        self.assertNotIn("M-06", rules)

    def test_m06_unquoted_address_still_flagged(self):
        """正文直呼「二叔魏二根」而 alias 没登记，仍要报。"""
        self._seed([_shot("E01_S01", body="中景，老宅院子里，二叔魏二根叉腰站在门槛前")],
                   [{"project_id": PID, "kind": "character", "name": "魏二根",
                     "filename": "C02.png"}])
        rules, _ = self._issues()
        self.assertIn("M-06", rules)

    def test_dialogue_over_capacity_detected(self):
        long_line = "张桂兰：" + "你" * 60
        self._seed([_shot("E01_S01", dialogue=long_line, seconds=5.0)])
        rules, _ = self._issues()
        self.assertIn("J-07", rules)

    def test_unknown_speaker_detected(self):
        self._seed([_shot("E01_S01", dialogue="微信：明天晚上李家宴请县里领导")])
        rules, _ = self._issues()
        self.assertIn("J-08", rules)

    def test_bare_shot_detected(self):
        self._seed([_shot("E01_S01")], [{"project_id": PID, "kind": "character",
                                         "name": "张桂兰",
                                         "filename": "C01.png"}])
        rules, _ = self._issues()
        self.assertIn("J-10", rules)

    def test_asset_scene_slash_detected(self):
        self._seed([_shot("E01_S01")], [
            {"project_id": PID, "kind": "scene", "name": "酒店门外/村口",
             "filename": "S11.png"}])
        rules, _ = self._issues()
        self.assertIn("M-02", rules)

    def test_unused_scene_detected(self):
        self._seed([_shot("E01_S01")], [
            {"project_id": PID, "kind": "scene", "name": "李家客厅", "filename": "S01.png"},
            {"project_id": PID, "kind": "scene", "name": "闲置场景", "filename": "S02.png"}])
        rules, _ = self._issues()
        self.assertIn("M-03", rules)
        self.assertEqual(rules["M-03"]["hits"][0]["name"], "闲置场景")


class TestPromptStruct(unittest.TestCase):
    def test_structure_line_maps_orbit(self):
        line, motion = compiler.structure_line(
            {"shot_size": "ECU", "scene": "日｜外｜宫殿", "camera": "缓慢环绕"})
        self.assertIn("大特写", line)
        self.assertIn("truck", motion)
        self.assertNotIn("环绕运镜", motion)

    def test_switch_off_keeps_legacy_prompt(self):
        old = config.PROMPT_STRUCT
        config.PROMPT_STRUCT = False
        try:
            p = compiler.build_prompt_text({"id": PID, "style_prefix": ""}, _shot("E01_S01"))
            self.assertNotIn("【镜头结构】", p)
        finally:
            config.PROMPT_STRUCT = old

    def test_switch_on_injects_structure(self):
        old = config.PROMPT_STRUCT
        config.PROMPT_STRUCT = True
        try:
            p = compiler.build_prompt_text({"id": PID, "style_prefix": ""},
                                          _shot("E01_S01", scene="日｜内｜李家客厅"))
            self.assertIn("【镜头结构】", p)
            self.assertIn("中景", p)
            self.assertIn("李家客厅", p)
            self.assertIn("Static Shot", p)
        finally:
            config.PROMPT_STRUCT = old

    def test_struct_default_on(self):
        """按校对报告默认开启；仍可 SD_STUDIO_PROMPT_STRUCT=0 退回。"""
        self.assertTrue(config.PROMPT_STRUCT)

    def test_empty_struct_not_injected(self):
        """三项全空的 shot 不该塞「【镜头结构】。」这种半截元指令。"""
        line, motion = compiler.structure_line({"body": "只有正文"})
        self.assertEqual(line, "")
        self.assertEqual(motion, "")
        p = compiler.build_prompt_text({"id": PID, "style_prefix": ""}, {"body": "只有正文"})
        self.assertNotIn("【镜头结构】", p)

    def test_j16_downgraded_when_struct_on(self):
        """camera 保留中文枚举，结构层已译成官方运镜句时 J-16 只作 info。"""
        pid = "prj_j16"
        db.execute("INSERT INTO projects(id,name) VALUES(?,?)", (pid, "环绕测试"))
        db.execute("INSERT INTO shots(id,project_id,code,seconds,body,shot_size,camera,"
                   "episode_no,scene) VALUES(?,?,?,?,?,?,?,?,?)",
                   ("sh_j16", pid, "E01_S01", 6, "清禾走过院子", "MS", "缓慢环绕", 1,
                    "日｜外｜院子"))
        old = config.PROMPT_STRUCT
        try:
            config.PROMPT_STRUCT = True
            rules, _ = self._issues(pid)
            self.assertEqual(rules["J-16"]["level"], "info")
        finally:
            config.PROMPT_STRUCT = old
            db.execute("DELETE FROM shots WHERE project_id=?", (pid,))
            db.execute("DELETE FROM projects WHERE id=?", (pid,))

    def _issues(self, pid=None):
        r = specaudit.audit(pid or PID)
        return {x["id"]: x for x in r["rules"]}, r["counts"]


class TestEraGuard(unittest.TestCase):
    """J-17：1980 年代出现微信/手机这类物件，必须被拦下。
    真实事故：项目2 首轮重分镜把「手机弹出婆婆微信消息」写进了 1980 年代剧里。
    """

    PID = "prj_era_test"

    def setUp(self):
        db.execute("INSERT OR REPLACE INTO projects(id,name) VALUES(?,?)", (self.PID, "年代测试"))
        era_lock.save(self.PID, {
            "era": "1980年代，中国农村",
            "ban_zh": [],
            "ban_audit": ["微信", "手机", "视频通话"],
        })
        db.execute("INSERT INTO shots(id,project_id,code,seconds,body,shot_size,camera,"
                   "episode_no,scene) VALUES(?,?,?,?,?,?,?,?,?)",
                   ("sh_era", self.PID, "E01_S01", 6,
                    "清禾坐在床边，手机弹出婆婆微信消息", "MS", "固定机位", 1,
                    "日｜内｜李家客厅"))

    def tearDown(self):
        db.execute("DELETE FROM shots WHERE project_id=?", (self.PID,))
        db.execute("DELETE FROM projects WHERE id=?", (self.PID,))
        era_lock.clear(self.PID)

    def test_j17_flags_modern_device(self):
        rules, counts = specaudit.audit(self.PID)["rules"], specaudit.audit(self.PID)["counts"]
        rule = {x["id"]: x for x in rules}["J-17"]
        self.assertEqual(rule["level"], "block")
        self.assertEqual(rule["count"], 1)
        self.assertEqual(rule["hits"][0]["code"], "E01_S01")
        self.assertIn("微信", rule["hits"][0]["words"])
        self.assertIn("手机", rule["hits"][0]["words"])

    def test_ban_audit_not_injected_into_prompt(self):
        """穿帮词表只做审计：写进提示词等于提醒模型去画它。"""
        head = era_lock.prefix_zh(self.PID)
        self.assertIn("1980年代", head)
        self.assertNotIn("手机", head)
        self.assertNotIn("微信", head)

    def test_no_j17_without_era_lock(self):
        era_lock.clear(self.PID)
        self.assertNotIn("J-17", {x["id"]: x for x in specaudit.audit(self.PID)["rules"]})


if __name__ == "__main__":
    unittest.main(verbosity=2)
