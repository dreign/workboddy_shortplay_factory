# -*- coding: utf-8 -*-
"""重新分镜（分镜 skill V3 规则）：行解析、5-10s 聚合、超长台词切分、整项目替换。"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import db, storyboard  # noqa: E402

SCRIPT = """【镜头开场】9:16，近景，张桂兰一把扫掉菜篮子，青菜滚了一地。【啪嗒音效】
张桂兰（叉腰，居高临下）：魏清禾！老姜要选带泥的，嫩菠菜不能带黄叶！
魏清禾（微微低头）：妈，菜市场剩下的就这些了。
【手机外放音，视频通话弹窗】
魏晓燕：清禾！别受这个气！
张桂兰叉腰冷笑，斜眼看向清禾。""" + (
    "\n魏晓燕（音量拔高）：" + "当初二叔吞了咱家房子地。" * 12)  # 尾接一段超长台词


class TestStoryboard(unittest.TestCase):
    def setUp(self):
        self._db = db.config.DB_PATH
        fd, self.tmp = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        os.remove(self.tmp)
        db.config.DB_PATH = self.tmp
        db.init()
        self.pid = "prj_sb"
        db.execute("INSERT INTO projects(id,name) VALUES(?,?)", (self.pid, "测试"))

    def tearDown(self):
        db.config.DB_PATH = self._db
        for p in (self.tmp, self.tmp + "-wal", self.tmp + "-shm"):
            if os.path.exists(p):
                os.remove(p)

    def _episode(self, text=SCRIPT, no=1):
        db.upsert_episode(self.pid, {"no": no, "title": "第%d场" % no, "script_text": text})
        return db.one("SELECT * FROM episodes WHERE project_id=? AND no=?", (self.pid, no))

    # ---- 行解析 ----
    def test_parse_lines_kinds(self):
        items = storyboard.parse_lines(SCRIPT.splitlines()[0])
        kinds = [i["kind"] for i in items]
        # 【镜头开场】是拍摄标注，丢弃；行尾【啪嗒音效】进音轨；中间是画面
        self.assertEqual(kinds, ["action", "sfx"])
        self.assertNotIn("镜头开场", items[0]["text"])
        d = storyboard.parse_lines("张桂兰（叉腰）：你好。")[0]
        self.assertEqual((d["kind"], d["who"], d["act"], d["say"]),
                         ("dialogue", "张桂兰", "叉腰", "你好。"))
        d2 = storyboard.parse_lines("魏晓燕：别受气！")[0]
        self.assertEqual((d2["who"], d2["act"]), ("魏晓燕", ""))
        a = storyboard.parse_lines("他转身离开。")[0]
        self.assertEqual((a["kind"], a["text"]), ("action", "他转身离开。"))

    # ---- 说话人/动作拆分、字幕类标注 ----
    def test_split_action_out_of_speaker(self):
        # 角色表里有「魏晓燕」，动作提示要被切回 body，不能混进角色名
        d = storyboard.parse_lines("魏晓燕往桌子上一拍，愤愤不平：我早就觉得不对劲！",
                                   {"魏晓燕"})[0]
        self.assertEqual(d["kind"], "dialogue")
        self.assertEqual(d["who"], "魏晓燕")
        self.assertEqual(d["act"], "往桌子上一拍，愤愤不平")
        self.assertEqual(d["say"], "我早就觉得不对劲！")
        # 无角色表时按「名字+动词」兜底
        d2 = storyboard.parse_lines("魏建国闷声开口：前阵子我找老支书闲聊。")[0]
        self.assertEqual((d2["who"], d2["act"]), ("魏建国", "闷声开口"))

    def test_label_and_message_lines(self):
        # 照片/字幕上的字：归画面描述，不能当台词念
        a = storyboard.parse_lines("第一张：泛黄黑白合影，一群汉子靠在火车车头边。")[0]
        self.assertEqual(a["kind"], "action")
        self.assertIn("泛黄黑白合影", a["text"])
        # 微信消息：当画外消息念（画面无字约束下，内容不能丢）
        m = storyboard.parse_lines("微信文字：明天晚上李家宴请县城所有生意伙伴。")[0]
        self.assertEqual((m["kind"], m["who"]), ("msg", "微信"))
        self.assertEqual(m["say"], "明天晚上李家宴请县城所有生意伙伴。")

    def test_message_shot_gets_phone_visual(self):
        ep = self._episode("微信文字：明天晚上李家宴请县城所有生意伙伴。\n李宏远：别给我丢人。")
        shots = storyboard.plan_episode({"no": ep["no"], "script_text": ep["script_text"]}, self.pid)
        self.assertTrue(any("手机" in s["body"] for s in shots), [s["body"] for s in shots])
        self.assertTrue(all(s["body"].strip() for s in shots), "不允许空画面")

    # ---- 超长台词切分 ----    def test_split_long_dialogue(self):
        long = {"kind": "dialogue", "who": "张三", "act": "皱眉",
                "say": "你好。" * 60}  # 240 字 ≈ 48s
        chunks = storyboard.split_long_dialogue(long, 5.0)
        self.assertGreater(len(chunks), 2)
        self.assertTrue(all(c["who"] == "张三" for c in chunks))
        self.assertEqual(chunks[0]["act"], "皱眉")   # 动作提示只挂第一段
        self.assertTrue(all(c["act"] == "" for c in chunks[1:]))
        # 不超长的原样返回
        self.assertEqual(storyboard.split_long_dialogue(
            {"kind": "dialogue", "who": "李四", "act": "", "say": "好。"}, 5.0)[0]["say"], "好。")

    # ---- 聚合：全部落在 5-10s，对白不跨镜 ----
    def test_group_items_range_and_whole_dialogue(self):
        items = storyboard.parse_lines(SCRIPT)
        groups = storyboard.group_items(items, 5.0)
        self.assertGreaterEqual(len(groups), 2)
        for g in groups:
            sec = sum(storyboard.dur_of(it, 5.0) for it in g)
            self.assertLessEqual(round(sec, 1), 10.6, "超 10s：%s" % sec)
            # 台词条目不拆半：每一句 say 原文完整出现在同一组
            for it in g:
                if it["kind"] == "dialogue":
                    self.assertIn(it["say"], "".join(
                        x.get("say", "") for x in g))

    # ---- 整集计划 ----
    def test_plan_episode(self):
        ep = self._episode()
        shots = storyboard.plan_episode({"no": ep["no"], "script_text": ep["script_text"]}, self.pid)
        self.assertGreaterEqual(len(shots), 3)
        for i, s in enumerate(shots, 1):
            self.assertEqual(s["code"], "E%02d_S%02d" % (1, i))
            self.assertTrue(5.0 <= s["seconds"] <= 10.0)
            self.assertNotIn("【", s["body"])          # 方括号已剥离
            self.assertTrue(s["shot_size"] and s["camera"])
        # 音效备注进 soundscape；skill 的钩子判定也挂进去
        joined = "".join(s["soundscape"] for s in shots)
        self.assertIn("啪嗒音效", joined)
        # 对白完整保留（超长台词切多镜后仍在 dialogue 里）
        dlg = "".join(s["dialogue"] for s in shots)
        self.assertIn("别受这个气", dlg)
        self.assertIn("吞了咱家房子地", dlg)
        self.assertIn(storyboard.look_of("他震惊地瞪大眼睛")["lens"], ("85mm", "50mm", "24mm"))

    # ---- 台词必须装得下 ----
    def test_dialogue_fits_every_shot(self):
        ep = self._episode(SCRIPT)
        shots = storyboard.plan_episode({"no": 1, "script_text": ep["script_text"]}, self.pid)
        for s in shots:
            self.assertTrue(s["fits"], "%s 台词 %.1fs > 镜 %.1fs"
                            % (s["code"], s["dialogue_sec"], s["seconds"]))
            self.assertGreaterEqual(s["seconds"] + 0.01, s["dialogue_sec"])

    def test_single_long_sentence_splits_by_clause(self):
        # 一句 50+ 字、没有句号：按逗号切开，不能硬塞进一个 10s 镜
        say = ("前阵子我找老支书闲聊，老支书含糊说了一句，爷爷年轻的时候身上带过枪伤，"
               "但是老爷子生前再三嘱咐，不让村里人往外乱说。")
        item = {"kind": "dialogue", "who": "魏建国", "act": "", "say": say}
        chunks = storyboard.split_long_dialogue(item, 5.0)
        self.assertGreater(len(chunks), 1)
        for c in chunks:
            self.assertLess(storyboard.dur_of(c, 5.0), 10.01)

    def test_long_action_splits(self):
        text = "他推开门走进院子，四下打量，慢慢走到西墙前，抬手敲了两下。" * 6
        items = storyboard.parse_lines(text)
        self.assertEqual(len(items), 1)
        chunks = storyboard.split_long_action(items[0], 5.0)
        self.assertGreater(len(chunks), 1)
        for c in chunks:
            self.assertLessEqual(storyboard.dur_of(c, 5.0), 10.01)

    # ---- preview / apply ----
    def test_preview_and_apply_replace(self):
        self._episode()
        db.execute(
            "INSERT INTO shots(id,project_id,code,seconds,body,dialogue,episode_no,content_hash) "
            "VALUES(?,?,?,?,?,?,1,'old')", (db.new_id("s"), self.pid, "E01_S99", 30, "旧镜", "", ))
        db.execute(
            "INSERT INTO tasks(id,project_id,kind,shot_code,status,created_at,updated_at) "
            "VALUES(?,?,?,?,?,?,?)", (db.new_id("t"), self.pid, "preview", "E01_S99",
                                      "success", db.now(), db.now()))
        prev = storyboard.preview(self.pid)
        self.assertEqual(prev["total_old"], 1)
        self.assertGreaterEqual(prev["total_new"], 3)
        self.assertTrue(prev["skill"]["found"])
        self.assertEqual(prev["busy"], 0)

        res = storyboard.apply(self.pid)
        self.assertEqual(res["shots"], prev["total_new"])
        self.assertEqual(res["old"], 1)
        # 旧镜与任务记录清掉，新镜落库且 ref 槽为空
        self.assertIsNone(db.one("SELECT * FROM shots WHERE code='E01_S99'"))
        self.assertEqual(db.one("SELECT COUNT(*) c FROM tasks WHERE project_id=?", (self.pid,))["c"], 0)
        rows = db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (self.pid,))
        self.assertEqual(len(rows), res["shots"])
        self.assertTrue(all(r["ref_a"] is None for r in rows))
        self.assertTrue(all(r["first_frame"] is None for r in rows))
        # 再跑一遍幂等（旧数变成新数）
        prev2 = storyboard.preview(self.pid)
        self.assertEqual(prev2["total_old"], res["shots"])

    def test_apply_blocked_when_busy(self):
        self._episode()
        db.execute(
            "INSERT INTO tasks(id,project_id,kind,shot_code,status,created_at,updated_at) "
            "VALUES(?,?,?,?,?,?,?)", (db.new_id("t"), self.pid, "render", "E01_S01",
                                      "running", db.now(), db.now()))
        with self.assertRaises(ValueError):
            storyboard.apply(self.pid)
        # 没动数据
        self.assertEqual(db.one("SELECT COUNT(*) c FROM shots WHERE project_id=?", (self.pid,))["c"], 0)

    def test_apply_without_script(self):
        db.upsert_episode(self.pid, {"no": 1, "title": "空", "script_text": ""})
        with self.assertRaises(ValueError):
            storyboard.apply(self.pid)

    def test_skill_fallback(self):
        # 指向不存在的脚本路径 → 内置降级仍能出 5-10s 的镜
        old = storyboard.SKILL_SCRIPT
        try:
            storyboard.SKILL_SCRIPT = os.path.join(self.tmp, "no_such_shot_plan.py")
            ep = self._episode()
            shots = storyboard.plan_episode({"no": 1, "script_text": ep["script_text"]}, self.pid)
            self.assertTrue(shots)
            self.assertTrue(all(5.0 <= s["seconds"] <= 10.0 for s in shots))
            self.assertFalse(storyboard.skill_info()["found"])
        finally:
            storyboard.SKILL_SCRIPT = old


if __name__ == "__main__":
    unittest.main()
