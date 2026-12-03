"""制作向导回归测试：python tests/test_guide.py

覆盖：空项目、素材缺图、回填参考槽、单人镜补 B 槽、阶段推进到试片/交付。
"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import config  # noqa: E402

TMP = tempfile.mkdtemp(prefix="sdstudio_guide_")
config.DB_PATH = os.path.join(TMP, "studio.db")
config.DATA = os.path.join(TMP, "data")
config.COMFY_INPUT = os.path.join(TMP, "input")
os.makedirs(config.DATA, exist_ok=True)
os.makedirs(config.COMFY_INPUT, exist_ok=True)

from core import db, guide, media, tree  # noqa: E402


def make_project():
    pid = db.new_id("prj")
    db.execute(
        """INSERT INTO projects(id,name,style_prefix,episode,seed,notes,created_at,updated_at)
           VALUES(?,?,?,?,?,?,?,?)""",
        (pid, "向导测试", "9:16", "E01", -1, "", db.now(), db.now()),
    )
    return pid


def touch(name):
    full = os.path.join(config.COMFY_INPUT, name)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
    return name


class GuideTests(unittest.TestCase):
    def setUp(self):
        db.init()
        self.pid = make_project()

    def _overview_guide(self):
        return media.overview(self.pid)["guide"]

    def test_empty_project_points_to_script(self):
        g = self._overview_guide()
        self.assertEqual(g["current"]["key"], "script")
        self.assertIn("剧本", g["headline"])
        self.assertEqual(len(g["steps"]), 7)

    def test_placeholder_assets_block_bind(self):
        e = tree.new_episode(self.pid, {"no": 1})
        s = db.upsert_shot(self.pid, {"code": "E01_S01", "seconds": 5,
                                      "episode_id": e["id"], "episode_no": 1})
        a = db.upsert_asset(self.pid, {"kind": "character", "code": "C01", "name": "女主"})
        db.bind_asset(s["id"], a["id"], "ref_a")

        g = self._overview_guide()
        self.assertEqual(g["current"]["key"], "assets")
        self.assertEqual(g["counts"]["assets_missing"], 1)
        bind = [x for x in g["steps"] if x["key"] == "bind"][0]
        self.assertEqual(bind["status"], "blocked")
        self.assertIn("缺图", bind["blocked"])
        self.assertTrue(g["current"]["actions"][0]["kind"] == "asset_gen")
        # 立设定这步要能直接出图：单张 + 一键补齐两条路
        kinds = [a["kind"] for a in g["current"]["actions"]]
        self.assertIn("asset_gen", kinds)
        self.assertTrue(any(a.get("asset_id") for a in g["current"]["actions"]))
        self.assertTrue(any("补齐" in (a.get("label") or "") for a in g["current"]["actions"]))

    def test_autofill_refs_and_advance_to_preview(self):
        e = tree.new_episode(self.pid, {"no": 1})
        s = db.upsert_shot(self.pid, {"code": "E01_S01", "seconds": 5,
                                      "episode_id": e["id"], "episode_no": 1})
        c1 = db.upsert_asset(self.pid, {"kind": "character", "role": "char_a", "code": "C01",
                                        "name": "女主", "filename": touch("c1.png")})
        c2 = db.upsert_asset(self.pid, {"kind": "character", "role": "char_b", "code": "C02",
                                        "name": "男主", "filename": touch("c02.png")})
        sc = db.upsert_asset(self.pid, {"kind": "scene", "code": "S01",
                                        "name": "院子", "filename": touch("s1.png")})
        for a in (c1, c2, sc):
            db.bind_asset(s["id"], a["id"], "")

        out = guide.autofill_refs(self.pid)
        self.assertEqual(out["filled_shots"], 1)
        self.assertEqual(out["slots"]["ref_a"], 1)
        self.assertEqual(out["slots"]["ref_b"], 1)
        self.assertEqual(out["slots"]["ref_scene"], 1)

        row = db.one("SELECT ref_a,ref_b,ref_scene FROM shots WHERE id=?", (s["id"],))
        self.assertTrue(row["ref_a"].endswith("c1.png"))
        self.assertTrue(row["ref_b"].endswith("c02.png"))
        self.assertTrue(row["ref_scene"].endswith("s1.png"))

        g = self._overview_guide()
        self.assertEqual(g["steps"][2]["status"], "done")       # 绑参考
        self.assertEqual(g["current"]["key"], "preview")
        # 参考槽齐了但还没有首帧：这一步仍算完成，并给出「生成首帧」入口
        bind = g["steps"][2]
        self.assertIn("首帧 0/1", bind["metric"])
        self.assertEqual(bind["actions"][0]["kind"], "firstframe")
        self.assertEqual(bind["actions"][0]["episode_no"], 1)

    def test_single_character_duplicates_b_slot(self):
        e = tree.new_episode(self.pid, {"no": 1})
        s = db.upsert_shot(self.pid, {"code": "E01_S01", "seconds": 5,
                                      "episode_id": e["id"], "episode_no": 1})
        c = db.upsert_asset(self.pid, {"kind": "character", "role": "char_a", "code": "C01",
                                       "name": "女主", "filename": touch("only.png")})
        db.bind_asset(s["id"], c["id"], "")
        out = guide.autofill_refs(self.pid)
        self.assertEqual(out["duplicated_b"], 1)
        row = db.one("SELECT ref_a,ref_b FROM shots WHERE id=?", (s["id"],))
        self.assertEqual(row["ref_a"], row["ref_b"])
        self.assertTrue(guide._refs_ok({"ref_a_exists": True, "ref_b_exists": True,
                                        "assets": [{"kind": "character"}]}))

    def test_autofill_keeps_manual_slot(self):
        e = tree.new_episode(self.pid, {"no": 1})
        s = db.upsert_shot(self.pid, {"code": "E01_S01", "seconds": 5, "ref_a": "manual.png",
                                      "episode_id": e["id"], "episode_no": 1})
        c = db.upsert_asset(self.pid, {"kind": "character", "role": "char_a", "code": "C01",
                                       "name": "女主", "filename": touch("c1.png")})
        db.bind_asset(s["id"], c["id"], "")
        guide.autofill_refs(self.pid)
        row = db.one("SELECT ref_a,ref_b FROM shots WHERE id=?", (s["id"],))
        self.assertEqual(row["ref_a"], "manual.png")
        self.assertEqual(row["ref_b"], "c1.png")

    def test_export_marked_done_per_episode(self):
        e = tree.new_episode(self.pid, {"no": 1})
        for code in ("E01_S01", "E01_S02"):
            db.upsert_shot(self.pid, {"code": code, "seconds": 5,
                                      "episode_id": e["id"], "episode_no": 1})
        db.audit("export", self.pid,
                 detail=os.path.join(config.DATA, "exports", "向导测试_E01_20261130_151500.zip"))
        g = self._overview_guide()
        exp = [x for x in g["steps"] if x["key"] == "export"][0]
        self.assertEqual(exp["status"], "done")
        self.assertEqual(g["counts"]["exported_episodes"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
