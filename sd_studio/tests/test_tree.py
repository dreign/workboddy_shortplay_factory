"""树状资源管理回归测试：python tests/test_tree.py

覆盖：项目→剧集→分镜三层、素材分类（人物/环境/道具）、绑定血缘、参考槽同步、删除保护。
"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import config  # noqa: E402

TMP = tempfile.mkdtemp(prefix="sdstudio_tree_")
config.DB_PATH = os.path.join(TMP, "studio.db")
config.DATA = os.path.join(TMP, "data")
config.COMFY_INPUT = os.path.join(TMP, "input")
os.makedirs(config.DATA, exist_ok=True)
os.makedirs(config.COMFY_INPUT, exist_ok=True)

from core import db, tree  # noqa: E402


def make_project():
    pid = db.new_id("prj")
    db.execute(
        """INSERT INTO projects(id,name,style_prefix,episode,seed,notes,created_at,updated_at)
           VALUES(?,?,?,?,?,?,?,?)""",
        (pid, "测试剧", "9:16", "E01-E02", -1, "", db.now(), db.now()),
    )
    return pid


class TreeTests(unittest.TestCase):
    def setUp(self):
        db.init()
        self.pid = make_project()

    def test_episode_shot_tree(self):
        e1 = tree.new_episode(self.pid, {"no": 1, "title": "客厅", "target_seconds": 120})
        e2 = tree.new_episode(self.pid, {"no": 2, "title": "院子"})
        self.assertEqual(e1["code"], "E01")
        for code, no in (("E01_S01", 1), ("E01_S02", 1), ("E02_S01", 2)):
            eid = e1["id"] if no == 1 else e2["id"]
            db.upsert_shot(self.pid, {
                "code": code, "seconds": 5, "body": "画面", "dialogue": "",
                "episode_id": eid, "episode_no": no,
            })
        t = tree.build(self.pid)
        self.assertEqual(t["counts"]["episodes"], 2)
        self.assertEqual(t["counts"]["shots"], 3)
        self.assertEqual([e["code"] for e in t["episodes"]], ["E01", "E02"])
        self.assertEqual(len(t["episodes"][0]["shots"]), 2)
        self.assertEqual(t["episodes"][0]["title"], "客厅")
        self.assertEqual(t["episodes"][0]["stats"]["seconds"], 10)

    def test_asset_kinds_and_lineage(self):
        e = tree.new_episode(self.pid, {"no": 1})
        s = db.upsert_shot(self.pid, {
            "code": "E01_S01", "seconds": 5, "body": "她走进院子",
            "episode_id": e["id"], "episode_no": 1,
        })
        char = db.upsert_asset(self.pid, {"kind": "character", "code": "C01", "name": "女主"})
        scene = db.upsert_asset(self.pid, {"kind": "scene", "code": "S01", "name": "院子"})
        prop = db.upsert_asset(self.pid, {"kind": "prop", "code": "P01", "name": "铁盒"})
        db.bind_asset(s["id"], char["id"], "ref_a")
        db.bind_asset(s["id"], scene["id"], "ref_scene")
        db.bind_asset(s["id"], prop["id"], "")

        t = tree.build(self.pid)
        self.assertEqual({k: len(t["library"][k]) for k in ("character", "scene", "prop")},
                         {"character": 1, "scene": 1, "prop": 1})
        names = [a["name"] for a in t["episodes"][0]["shots"][0]["assets"]]
        self.assertEqual(set(names), {"女主", "院子", "铁盒"})
        c = t["library"]["character"][0]
        self.assertEqual(c["used_by"], ["E01_S01"])
        self.assertEqual(c["used_count"], 1)
        self.assertEqual(t["counts"]["unbound_shots"], 0)

    def test_bind_reference_slot_syncs_shot(self):
        e = tree.new_episode(self.pid, {"no": 1})
        s = db.upsert_shot(self.pid, {"code": "E01_S01", "seconds": 5, "episode_id": e["id"]})
        a = db.upsert_asset(self.pid, {
            "kind": "character", "code": "C01", "name": "女主", "filename": "sd_studio/c1.png",
        })
        db.bind_asset(s["id"], a["id"], "ref_a")
        row = db.one("SELECT ref_a FROM shots WHERE id=?", (s["id"],))
        self.assertEqual(row["ref_a"], "sd_studio/c1.png")

    def test_placeholder_asset_does_not_touch_slots(self):
        e = tree.new_episode(self.pid, {"no": 1})
        s = db.upsert_shot(self.pid, {"code": "E01_S01", "seconds": 5, "episode_id": e["id"]})
        a = db.upsert_asset(self.pid, {"kind": "prop", "code": "P01", "name": "铁盒"})
        db.bind_asset(s["id"], a["id"], "ref_scene")
        row = db.one("SELECT ref_scene FROM shots WHERE id=?", (s["id"],))
        self.assertEqual(row["ref_scene"] or "", "")
        t = tree.build(self.pid)
        self.assertTrue(t["library"]["prop"][0]["placeholder"])

    def test_delete_episode_guard(self):
        e = tree.new_episode(self.pid, {"no": 1})
        s = db.upsert_shot(self.pid, {"code": "E01_S01", "seconds": 5, "episode_id": e["id"]})
        db.execute(
            """INSERT INTO tasks(id,project_id,kind,stage,shot_code,status,created_at,updated_at)
               VALUES(?,?,?,?,?,?,?,?)""",
            (db.new_id("tsk"), self.pid, "preview", "generate", "E01_S01", "success",
             db.now(), db.now()),
        )
        with self.assertRaises(ValueError):
            tree.delete_episode(e["id"])
        out = tree.delete_episode(e["id"], force=True)
        self.assertEqual(out["deleted_shots"], 1)
        self.assertEqual(db.one("SELECT COUNT(*) n FROM shots WHERE id=?", (s["id"],))["n"], 0)

    def test_legacy_assets_get_kind(self):
        aid = db.new_id("ast")
        db.execute(
            "INSERT INTO assets(id,project_id,role,name,filename,sha256,created_at) VALUES(?,?,?,?,?,?,?)",
            (aid, self.pid, "char_b", "旧素材", "", "", db.now()),
        )
        db.init()  # 迁移回填
        row = db.one("SELECT kind FROM assets WHERE id=?", (aid,))
        self.assertEqual(row["kind"], "character")


if __name__ == "__main__":
    unittest.main(verbosity=2)
