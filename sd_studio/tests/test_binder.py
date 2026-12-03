"""素材↔分镜自动绑定回归测试：python tests/test_binder.py

覆盖：别名、说话人优先、场景头识别、道具只登记、自动绑定写槽、
人工锁不被覆盖、剧本改动后自动同步、素材出图后回填、恢复自动。
"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import config  # noqa: E402

TMP = tempfile.mkdtemp(prefix="sdstudio_binder_")
config.DB_PATH = os.path.join(TMP, "studio.db")
config.DATA = os.path.join(TMP, "data")
config.COMFY_INPUT = os.path.join(TMP, "input")
os.makedirs(config.DATA, exist_ok=True)
os.makedirs(config.COMFY_INPUT, exist_ok=True)

from core import binder, db, guide, media, tree  # noqa: E402


def touch(name):
    full = os.path.join(config.COMFY_INPUT, name)
    os.makedirs(os.path.dirname(full) or config.COMFY_INPUT, exist_ok=True)
    with open(full, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
    return name


def make_project():
    pid = db.new_id("prj")
    db.execute(
        """INSERT INTO projects(id,name,style_prefix,episode,seed,notes,created_at,updated_at)
           VALUES(?,?,?,?,?,?,?,?)""",
        (pid, "绑定测试", "9:16 竖屏", "E01", 7, "", db.now(), db.now()),
    )
    return pid


class BinderDetectTests(unittest.TestCase):
    def test_aliases(self):
        a = {"name": "魏清禾", "alias": "清禾|小禾"}
        self.assertEqual(binder.aliases(a), ["魏清禾", "清禾", "小禾"])
        # 单字别名不用：太容易误命中
        self.assertEqual(binder.aliases({"name": "顾北辰", "alias": "顾|北辰"}),
                         ["顾北辰", "北辰"])
        self.assertEqual(binder.aliases({"name": "", "alias": ""}), [])

    def test_speaker_goes_first(self):
        chars = [
            {"id": "a", "name": "魏清禾", "kind": "character", "sort": 1},
            {"id": "b", "name": "张桂兰", "kind": "character", "sort": 2},
        ]
        # 魏清禾先出现在正文，但张桂兰才是说话人 → A 槽给张桂兰
        text = "魏清禾低头站着，张桂兰：你还有脸回来？"
        got = binder.characters_in(text, chars)
        self.assertEqual([x["id"] for x in got], ["b", "a"])

    def test_alias_does_not_double_count(self):
        chars = [{"id": "a", "name": "魏清禾", "alias": "清禾", "kind": "character"}]
        got = binder.characters_in("魏清禾看向清禾的影子", chars)
        self.assertEqual(len(got), 1)

    def test_scene_from_header(self):
        scenes = [
            {"id": "s1", "name": "李家客厅", "kind": "scene", "sort": 1},
            {"id": "s2", "name": "魏家老宅院子", "kind": "scene", "sort": 3},
        ]
        self.assertEqual(binder.scene_of({"scene": "日｜内｜李家客厅"}, scenes)["id"], "s1")
        # 半截写法：场景头写"老宅院子"，素材名是"魏家老宅院子"，要能认出来
        self.assertEqual(binder.scene_of({"scene": "夜｜外｜老宅院子"}, scenes)["id"], "s2")
        self.assertIsNone(binder.scene_of({"scene": "日｜内｜酒店走廊"}, scenes))

    def test_scene_from_body_only(self):
        scenes = [{"id": "s1", "name": "李家客厅", "kind": "scene"}]
        self.assertEqual(binder.scene_of({"body": "镜头扫过李家客厅"}, scenes)["id"], "s1")

    def test_props_do_not_take_slots(self):
        assets = [
            {"id": "c1", "name": "魏清禾", "kind": "character"},
            {"id": "p1", "name": "油布铁盒", "kind": "prop"},
        ]
        plan = binder.plan_of({"body": "魏清禾打开油布铁盒"}, assets)
        self.assertEqual(plan["ref_a"]["id"], "c1")
        self.assertNotIn("ref_b", plan)
        self.assertEqual([a["id"] for a in plan["props"]], ["p1"])


class BindWriteTests(unittest.TestCase):
    def setUp(self):
        db.init()
        self.pid = make_project()
        ep = tree.new_episode(self.pid, {"no": 1})
        self.c1 = db.upsert_asset(self.pid, {
            "code": "C01", "name": "魏清禾", "alias": "清禾", "kind": "character",
            "role": "char_a", "sort": 1, "filename": touch("c1.png")})
        self.c2 = db.upsert_asset(self.pid, {
            "code": "C02", "name": "张桂兰", "kind": "character",
            "role": "char_b", "sort": 2, "filename": touch("c2.png")})
        self.s1 = db.upsert_asset(self.pid, {
            "code": "S01", "name": "李家客厅", "kind": "scene", "role": "scene",
            "sort": 1, "filename": touch("s1.png")})
        self.p1 = db.upsert_asset(self.pid, {
            "code": "P01", "name": "油布铁盒", "kind": "prop", "role": "prop",
            "sort": 1, "filename": touch("p1.png")})
        self.shot = db.upsert_shot(self.pid, {
            "code": "E01_S01", "seconds": 5, "episode_id": ep["id"], "episode_no": 1,
            "scene": "日｜内｜李家客厅",
            "body": "张桂兰叉腰，指着魏清禾", "dialogue": "张桂兰：你还有脸回来？"})

    def _shot(self):
        return db.one("SELECT * FROM shots WHERE id=?", (self.shot["id"],))

    def test_auto_bind_fills_three_slots(self):
        res = binder.auto_bind(self.pid)
        s = self._shot()
        self.assertEqual(res["changed_shots"], 1)
        self.assertEqual(s["ref_a"], "c2.png")          # 说话人先占 A
        self.assertEqual(s["ref_b"], "c1.png")
        self.assertEqual(s["ref_scene"], "s1.png")
        self.assertEqual(res["slots"]["ref_scene"], 1)

    def test_prop_registered_without_slot(self):
        binder.auto_bind(self.pid)
        db.execute("UPDATE shots SET body=? WHERE id=?",
                   ("张桂兰把油布铁盒摔在桌上，魏清禾一抖", self.shot["id"]))
        binder.auto_bind(self.pid)
        links = db.rows("SELECT * FROM shot_assets WHERE shot_id=? AND slot=''",
                        (self.shot["id"],))
        self.assertEqual([x["asset_id"] for x in links], [self.p1["id"]])
        self.assertEqual(self._shot()["ref_scene"], "s1.png")

    def test_single_character_duplicates_b(self):
        db.execute("UPDATE shots SET body=?, dialogue=? WHERE id=?",
                   ("魏清禾低头", "魏清禾：我回来了", self.shot["id"]))
        res = binder.auto_bind(self.pid)
        s = self._shot()
        self.assertEqual(s["ref_a"], "c1.png")
        self.assertEqual(s["ref_b"], "c1.png")   # H3 要两张参考，单人镜复用 A
        self.assertEqual(res["duplicated_b"], 1)

    def test_manual_bind_is_locked(self):
        binder.bind_manual(self.shot["id"], self.c2["id"], "ref_a")
        # 剧本改成另一个角色说话，自动绑定不该动被锁的槽
        db.execute("UPDATE shots SET body=?, dialogue=? WHERE id=?",
                   ("魏清禾开口", "魏清禾：我走了", self.shot["id"]))
        res = binder.auto_bind(self.pid)
        s = self._shot()
        self.assertEqual(s["ref_a"], "c2.png")
        self.assertEqual(binder.locks_of(s), ["ref_a"])
        self.assertEqual(res["locked"], 1)
        self.assertEqual(s["ref_b"], "c1.png")

    def test_manual_clear_stays_empty(self):
        binder.auto_bind(self.pid)
        binder.clear_slot(self.shot["id"], "ref_scene")
        binder.auto_bind(self.pid)
        self.assertEqual(self._shot()["ref_scene"], "")
        self.assertIn("ref_scene", binder.locks_of(self._shot()))

    def test_unlock_then_rebind(self):
        binder.bind_manual(self.shot["id"], self.c1["id"], "ref_a")
        binder.unlock(self.shot["id"])
        binder.auto_bind(self.pid)
        self.assertEqual(self._shot()["ref_a"], "c2.png")   # 回到"说话人是 A"

    def test_stale_auto_binding_is_cleared(self):
        binder.auto_bind(self.pid)
        self.assertEqual(self._shot()["ref_b"], "c1.png")
        # 张桂兰独自一镜：魏清禾的 B 槽应被撤掉
        db.execute("UPDATE shots SET body=?, dialogue=? WHERE id=?",
                   ("张桂兰冷笑", "张桂兰：滚", self.shot["id"]))
        binder.auto_bind(self.pid)
        s = self._shot()
        self.assertEqual(s["ref_a"], "c2.png")
        self.assertEqual(s["ref_b"], "c2.png")   # 单人镜复用 A，不是留着旧人
        links = db.rows(
            "SELECT * FROM shot_assets WHERE shot_id=? AND slot IN ('ref_a','ref_b')",
            (self.shot["id"],))
        self.assertEqual({x["asset_id"] for x in links}, {self.c2["id"]})

    def test_asset_without_image_keeps_slot_empty(self):
        db.execute("UPDATE assets SET filename='' WHERE id=?", (self.c1["id"],))
        db.execute("UPDATE shots SET body=?, dialogue=? WHERE id=?",
                   ("魏清禾低头", "魏清禾：嗯", self.shot["id"]))
        binder.auto_bind(self.pid)
        s = self._shot()
        self.assertEqual(s["ref_a"] or "", "")   # 没图就不占槽，避免"假就位"
        links = db.rows("SELECT * FROM shot_assets WHERE shot_id=? AND slot='ref_a'",
                        (self.shot["id"],))
        self.assertEqual(len(links), 1)       # 但绑定关系先记下

    def test_refill_after_image(self):
        db.execute("UPDATE assets SET filename='' WHERE id=?", (self.c1["id"],))
        db.execute("UPDATE shots SET body=?, dialogue=? WHERE id=?",
                   ("魏清禾低头", "魏清禾：嗯", self.shot["id"]))
        binder.auto_bind(self.pid)
        self.assertEqual(self._shot()["ref_a"] or "", "")
        db.execute("UPDATE assets SET filename=? WHERE id=?", ("c1.png", self.c1["id"]))
        res = binder.refill_asset(self.c1["id"])
        self.assertEqual(res["filled"], 2)   # A 与复用的 B 同一张图，两个槽一起回填
        self.assertEqual(self._shot()["ref_a"], "c1.png")

    def test_refill_respects_lock(self):
        binder.bind_manual(self.shot["id"], self.c1["id"], "ref_a")
        db.execute("UPDATE assets SET filename=? WHERE id=?", ("c1_v2.png", self.c1["id"]))
        res = binder.refill_asset(self.c1["id"])
        self.assertEqual(res["skipped_locked"], 1)
        self.assertEqual(self._shot()["ref_a"], "c1.png")

    def test_bind_changes_invalidate_approval(self):
        binder.auto_bind(self.pid)
        db.execute("UPDATE shots SET preview_status='approved' WHERE id=?", (self.shot["id"],))
        db.execute("UPDATE shots SET body=?, dialogue=? WHERE id=?",
                   ("魏清禾抬头", "魏清禾：是我", self.shot["id"]))
        binder.auto_bind(self.pid)
        self.assertEqual(self._shot()["preview_status"], "previewed")

    def test_pronoun_inherits_previous_shot(self):
        """代词镜头（"她低头"）沿用同场上一镜的主角，别留空槽。"""
        ep = db.one("SELECT * FROM episodes WHERE project_id=? AND no=1", (self.pid,))
        db.execute("UPDATE shots SET body=?, dialogue=? WHERE id=?",
                   ("魏清禾站在院门口", "魏清禾：我回来了", self.shot["id"]))
        db.upsert_shot(self.pid, {
            "code": "E01_S02", "seconds": 5, "episode_id": ep["id"], "episode_no": 1,
            "scene": "日｜内｜李家客厅", "body": "她抬手按住桌沿，脚步很轻",
            "dialogue": ""})
        binder.auto_bind(self.pid)
        s2 = db.one("SELECT * FROM shots WHERE code='E01_S02'")
        self.assertEqual(s2["ref_a"], "c1.png")
        self.assertEqual(s2["ref_b"], "c1.png")

    def test_episode_scope(self):
        ep2 = tree.new_episode(self.pid, {"no": 2})
        db.upsert_shot(self.pid, {
            "code": "E02_S01", "seconds": 5, "episode_id": ep2["id"], "episode_no": 2,
            "scene": "夜｜内｜李家客厅", "body": "魏清禾坐在沙发", "dialogue": ""})
        binder.auto_bind(self.pid, episode_no=2)
        self.assertEqual(self._shot()["ref_a"] or "", "")   # 第 1 集没动
        e2 = db.one("SELECT * FROM shots WHERE code='E02_S01'")
        self.assertEqual(e2["ref_a"], "c1.png")

    def test_guide_autofill_wrapper(self):
        res = guide.autofill_refs(self.pid)
        self.assertEqual(res["ok"], True)
        self.assertEqual(res["filled_shots"], 1)
        self.assertEqual(self._shot()["ref_a"], "c2.png")

    def test_media_exposes_locks(self):
        binder.bind_manual(self.shot["id"], self.c2["id"], "ref_a")
        data = media.overview(self.pid)
        shot = next(x for x in data["shots"] if x["code"] == "E01_S01")
        self.assertEqual(shot["ref_manual"], ["ref_a"])
        self.assertEqual(shot["ref_a_asset"]["name"], "张桂兰")


if __name__ == "__main__":
    unittest.main(verbosity=2)
