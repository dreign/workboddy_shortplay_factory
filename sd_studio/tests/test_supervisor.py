"""一键直出监督器回归测试：python tests/test_supervisor.py

覆盖：计划只挑"内容变了/没出过片"的镜头、按 素材→绑定→出片→质检→导出 推进、
失败不阻塞整条流水线、ComfyUI 掉线自动重启并重投、暂停/继续/停止、重复启动拦截。
"""
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import config  # noqa: E402

TMP = tempfile.mkdtemp(prefix="sdstudio_super_")
config.DB_PATH = os.path.join(TMP, "studio.db")
config.DATA = os.path.join(TMP, "data")
config.COMFY_INPUT = os.path.join(TMP, "input")
config.COMFY_OUTPUT = os.path.join(TMP, "output")
os.makedirs(config.DATA, exist_ok=True)
os.makedirs(config.COMFY_INPUT, exist_ok=True)
os.makedirs(config.COMFY_OUTPUT, exist_ok=True)

from core import comfy, comfy_launch, db, firstframe, supervisor, worker  # noqa: E402

db.init()

REFS = ("ref_a", "ref_b")


def touch_input(name):
    full = os.path.join(config.COMFY_INPUT, name)
    os.makedirs(os.path.dirname(full) or config.COMFY_INPUT, exist_ok=True)
    with open(full, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
    return name


def touch_output(project, code):
    folder = supervisor._prod_dir(project)
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, code + ".mp4"), "wb") as f:
        f.write(b"\x00" * 32)


def make_project(shots=2):
    pid = db.new_id("prj")
    db.execute(
        """INSERT INTO projects(id,name,style_prefix,episode,seed,notes,created_at,updated_at)
           VALUES(?,?,?,?,?,?,?,?)""",
        (pid, "一键测试", "9:16 竖屏", "E01", 7, "", db.now(), db.now()),
    )
    eid = db.new_id("ep")
    db.execute(
        """INSERT INTO episodes(id,project_id,no,code,title,target_seconds,status,created_at,updated_at)
           VALUES(?,?,?,?,?,?,?,?,?)""",
        (eid, pid, 1, "E01", "", None, "ready", db.now(), db.now()),
    )
    touch_input("char_a.png")
    touch_input("char_b.png")
    for i in range(shots):
        sid = db.new_id("shot")
        db.execute(
            """INSERT INTO shots(id,project_id,code,seconds,body,dialogue,soundscape,
               ref_a,ref_b,ref_scene,ref_strength,content_hash,updated_at,
               episode_id,episode_no,preview_status,production_status)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (sid, pid, "E01_S%02d" % (i + 1), 5, "两人站在门口", "你走吧",
             "雨声", "char_a.png", "char_b.png", "", "match",
             "hash%d" % (i + 1), db.now(), eid, 1, "draft", "none"),
        )
    for code, name in (("CHAR_A", "魏清禾"), ("CHAR_B", "张桂兰")):
        db.execute(
            """INSERT INTO assets(id,project_id,role,name,filename,sha256,created_at,kind,code,summary)
               VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (db.new_id("ast"), pid, "char_a", name, "", "", db.now(), "character", code, ""),
        )
    return pid


class SupervisorTest(unittest.TestCase):
    def setUp(self):
        for t in ("runs", "tasks", "shots", "assets", "projects", "episodes", "audit",
                  "failed_stages", "qa_items", "shot_assets"):
            db.execute("DELETE FROM %s" % t)
        self.pid = make_project()
        self.calls = []
        self.outcome = {}          # (kind, code) -> "success"/"failed"
        self.error = {}            # (kind, code) -> 错误文本
        self.health_ok = True
        self.restarts = []
        self.qa = []
        self.exports = []

        self._orig = {
            "enqueue": worker.enqueue,
            "health": comfy.health,
            "queueinfo": comfy.queue_info,
            "ensure": comfy_launch.ensure,
            "autobind": supervisor.binder.auto_bind,
            "autocheck": supervisor.autocheck.run,
            "export": supervisor.exporter.export,
        }
        worker.enqueue = self._enqueue
        comfy.health = lambda: {"ok": self.health_ok}
        comfy.queue_info = lambda **k: {
            "ok": True, "running": 1, "pending": 2, "total": 3,
            "ours": 1, "ours_running": 1, "ours_pending": 0, "error": None,
        }
        comfy_launch.ensure = self._ensure
        supervisor.binder.auto_bind = lambda *a, **k: {
            "changed_shots": 2, "slots": {"ref_a": 2, "ref_b": 2, "ref_scene": 2},
            "locked": 0}
        supervisor.autocheck.run = lambda pid, code: self.qa.append(code) or {"ok": True}
        supervisor.exporter.export = lambda pid, ep=None: (
            self.exports.append(ep) or os.path.join(TMP, "pack.zip"))

    def tearDown(self):
        worker.enqueue = self._orig["enqueue"]
        comfy.health = self._orig["health"]
        comfy.queue_info = self._orig["queueinfo"]
        comfy_launch.ensure = self._orig["ensure"]
        supervisor.binder.auto_bind = self._orig["autobind"]
        supervisor.autocheck.run = self._orig["autocheck"]
        supervisor.exporter.export = self._orig["export"]

    # ---- 打桩 ----
    def _enqueue(self, project_id, kind, code, seed=None, episode_no=None, layout=None,
                 run_id=None):
        self.calls.append((kind, code))
        status = self.outcome.get((kind, code), "success")
        tid = db.new_id("task")
        db.execute(
            """INSERT INTO tasks(id,project_id,kind,stage,shot_code,status,error,params_json,
               outputs_json,cost_units,created_at,updated_at,run_id)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (tid, project_id, kind, kind, code, status,
             self.error.get((kind, code), "") if status == "failed" else "",
             json.dumps({"params": {"shot_code": code}}),
             "{}" if status == "success" else "", 1, db.now(), db.now(), run_id),
        )
        return db.one("SELECT * FROM tasks WHERE id=?", (tid,))

    def _ensure(self, reason=""):
        self.restarts.append(reason)
        self.health_ok = True
        return {"ok": True, "action": "restarted", "waited": 12}

    def _drive(self, rid, max_ticks=60):
        run = None
        for _ in range(max_ticks):
            run = supervisor.tick(rid)
            if not run or run["status"] != "running":
                return run
        return run

    # ---- 用例 ----
    def test_preview_flow_and_skip(self):
        run = supervisor.create_run(self.pid, "preview")
        self.assertEqual(run["total"], 4)          # 2 张素材 + 2 镜
        run = self._drive(run["id"])
        self.assertEqual(run["status"], "done")
        self.assertEqual(run["done"], 4)
        self.assertEqual([c for k, c in self.calls if k == "asset"], ["CHAR_A", "CHAR_B"])
        self.assertEqual([c for k, c in self.calls if k == "preview"],
                         ["E01_S01", "E01_S02"])
        self.assertEqual(self.qa, [])              # 预览档不跑自动质检
        self.assertEqual(self.exports, [])         # 预览档不导出

    def test_progress_queue_and_eta(self):
        """面板上的 已完成/剩余/约剩多久/ComfyUI 队列 都来自 detail()。"""
        run = supervisor.create_run(self.pid, "preview")
        supervisor.tick(run["id"])
        d = supervisor.detail(db.one("SELECT * FROM runs WHERE id=?", (run["id"],)))
        self.assertEqual(d["total"], 4)
        self.assertEqual(d["done"] + d["failed"] + d["remaining"], d["total"])
        self.assertGreater(d["elapsed_seconds"], -1)
        self.assertTrue(d["queue"]["ok"])
        self.assertEqual(d["queue"]["total"], 3)
        if d["remaining"]:
            self.assertIsNotNone(d["eta_seconds"])
            self.assertGreater(d["eta_seconds"], 0)

        # 暂停时不给"还需多久"：暂停期间时间照走，外推只会越算越长
        db.execute("UPDATE runs SET status='paused' WHERE id=?", (run["id"],))
        d2 = supervisor.detail(db.one("SELECT * FROM runs WHERE id=?", (run["id"],)))
        self.assertIsNone(d2["eta_seconds"])

        # 全部跑完后剩余为 0，不再显示时间
        db.execute("UPDATE runs SET status='running' WHERE id=?", (run["id"],))
        run = self._drive(run["id"])
        d3 = supervisor.detail(db.one("SELECT * FROM runs WHERE id=?", (run["id"],)))
        self.assertEqual(d3["remaining"], 0)
        self.assertEqual(d3["eta_seconds"], 0)

        # 停掉的流水线：没做的件数照实报，但不再给"还要多久"（不会自动往下跑了）
        db.execute("UPDATE runs SET status='cancelled' WHERE id=?", (run["id"],))
        d4 = supervisor.detail(db.one("SELECT * FROM runs WHERE id=?", (run["id"],)))
        self.assertEqual(d4["eta_seconds"], 0)

    def touch_ff(self, project, code):
        """伪造一张已生成的首帧图，并按当前剧本内容盖上指纹。"""
        full = os.path.join(config.COMFY_OUTPUT, firstframe.rel_path(project, code)
                            .replace("/", os.sep))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n")
        s = db.one("SELECT * FROM shots WHERE project_id=? AND code=?",
                   (project["id"], code))
        db.execute("UPDATE shots SET first_frame=?, firstframe_hash=? WHERE id=?",
                   (firstframe.rel_path(project, code), s["content_hash"], s["id"]))

    def test_ff_flow_and_skip(self):
        # 首帧档：素材 → 绑定 → 逐镜出首帧，不质检、不导出
        run = supervisor.create_run(self.pid, "ff")
        self.assertEqual(run["total"], 4)          # 2 张素材 + 2 镜首帧
        run = self._drive(run["id"])
        self.assertEqual(run["status"], "done")
        self.assertEqual([c for k, c in self.calls if k == "firstframe"],
                         ["E01_S01", "E01_S02"])
        self.assertEqual(self.qa, [])
        self.assertEqual(self.exports, [])
        self.assertIn("首帧档", run["message"])
        d = supervisor.detail(db.one("SELECT * FROM runs WHERE id=?", (run["id"],)))
        self.assertEqual(d["stage"], "done")

        # 第二次：首帧都在、指纹没变 → 镜头部分全部跳过，只剩素材
        project = db.one("SELECT * FROM projects WHERE id=?", (self.pid,))
        for code in ("E01_S01", "E01_S02"):
            self.touch_ff(project, code)
        again = supervisor.create_run(self.pid, "ff")
        self.assertEqual(again["total"], 2)        # 只剩 2 张素材图待补
        self._drive(again["id"])
        self.assertEqual([c for k, c in self.calls if k == "firstframe"],
                         ["E01_S01", "E01_S02"])   # 没有新增首帧任务

        # 改了第二镜台词（content_hash 变了）→ 只重跑那一镜的首帧
        db.execute("UPDATE shots SET dialogue=?, content_hash=? WHERE code=?",
                   ("我偏不走", "changed", "E01_S02"))
        third = supervisor.create_run(self.pid, "ff")
        self.assertEqual(third["total"], 3)        # 2 张素材（桩不落库）+ 1 镜首帧
        self.assertEqual(third["done"], 0)
        self._drive(third["id"])
        self.assertEqual([c for k, c in self.calls if k == "firstframe"][-1],
                         "E01_S02")

    def test_prod_flow_qa_and_export(self):
        run = supervisor.create_run(self.pid, "prod")
        run = self._drive(run["id"])
        self.assertEqual(run["status"], "done")
        self.assertEqual(self.qa, ["E01_S01", "E01_S02"])
        self.assertEqual(len(self.exports), 1)
        d = supervisor.detail(db.one("SELECT * FROM runs WHERE id=?", (run["id"],)))
        self.assertEqual(d["export"]["name"], "pack.zip")
        self.assertIn("完成", d["message"])

    def test_second_run_skips_everything(self):
        run = supervisor.create_run(self.pid, "prod")
        self._drive(run["id"])
        # 第一次跑完后补上成片与指纹（生产环境由 worker._stamp_hash + 素材图落库完成）
        project = db.one("SELECT * FROM projects WHERE id=?", (self.pid,))
        shots = db.rows("SELECT * FROM shots WHERE project_id=?", (self.pid,))
        for s in shots:
            touch_output(project, s["code"])
            db.execute("UPDATE shots SET render_hash=? WHERE id=?", (s["content_hash"], s["id"]))
        db.execute("UPDATE assets SET filename='char_a.png' WHERE project_id=?", (self.pid,))
        again = supervisor.create_run(self.pid, "prod")
        self.assertEqual(again["total"], 0)
        run = self._drive(again["id"])
        self.assertEqual(run["status"], "done")
        self.assertIn("无需重跑", run["message"])

    def test_changed_shot_reruns_only_that_shot(self):
        project = db.one("SELECT * FROM projects WHERE id=?", (self.pid,))
        db.execute("UPDATE assets SET filename='char_a.png' WHERE project_id=?", (self.pid,))
        shots = db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (self.pid,))
        for s in shots:
            touch_output(project, s["code"])
            db.execute("UPDATE shots SET render_hash=? WHERE id=?", (s["content_hash"], s["id"]))
        # 改了第二镜的台词 → 只有它要重跑
        db.execute("UPDATE shots SET dialogue=?, content_hash=? WHERE code=?",
                   ("我偏不走", "changed", "E01_S02"))
        run = supervisor.create_run(self.pid, "prod")
        self.assertEqual(run["total"], 1)
        self._drive(run["id"])
        self.assertEqual([c for k, c in self.calls if k == "render"], ["E01_S02"])

    def test_legacy_output_adopted_without_rerun(self):
        """升级前出的片没有指纹：有文件 + 有成功任务就认下来，别整批重跑。"""
        project = db.one("SELECT * FROM projects WHERE id=?", (self.pid,))
        s = db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (self.pid,))[0]
        touch_output(project, s["code"])
        db.execute(
            """INSERT INTO tasks(id,project_id,kind,stage,shot_code,status,params_json,
               outputs_json,cost_units,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
            (db.new_id("task"), self.pid, "render", "render", s["code"], "success",
             "{}", '{"9": {}}', 1, db.now(), db.now()))
        run = supervisor.create_run(self.pid, "prod")
        self.assertEqual(run["total"], 3)              # 2 素材 + 剩 1 镜
        back = db.one("SELECT render_hash FROM shots WHERE id=?", (s["id"],))
        self.assertEqual(back["render_hash"], s["content_hash"])

    def test_failure_does_not_block_rest(self):
        self.outcome[("render", "E01_S01")] = "failed"
        self.error[("render", "E01_S01")] = "Invalid image file"
        run = supervisor.create_run(self.pid, "prod")
        run = self._drive(run["id"])
        self.assertEqual(run["status"], "partial")
        self.assertEqual(run["failed"], 1)
        self.assertIn(("render", "E01_S02"), self.calls)
        d = supervisor.detail(db.one("SELECT * FROM runs WHERE id=?", (run["id"],)))
        self.assertEqual(d["failed_items"][0]["code"], "E01_S01")

    def test_comfy_down_restarts_and_retries(self):
        # 第一次提交后 ComfyUI 挂了 → 任务失败 + 探活失败 → 重启 → 重跑成功
        state = {"n": 0}

        def wrapper(project_id, kind, code, seed=None, episode_no=None, layout=None,
                    run_id=None):
            task = self._enqueue(project_id, kind, code, seed, episode_no, layout, run_id)
            if kind == "render":
                state["n"] += 1
                if state["n"] == 1:
                    db.execute("UPDATE tasks SET status='failed',error=? WHERE id=?",
                               ("无法连接 ComfyUI http://127.0.0.1:8188", task["id"]))
                    self.health_ok = False
            return task

        worker.enqueue = wrapper
        run = supervisor.create_run(self.pid, "prod")
        run = self._drive(run["id"])
        self.assertEqual(len(self.restarts), 1)
        self.assertEqual(run["status"], "done")
        self.assertEqual(run["failed"], 0)
        self.assertEqual([c for k, c in self.calls if k == "render"].count("E01_S01"), 2)

    def test_pause_resume_cancel(self):
        run = supervisor.create_run(self.pid, "preview")
        supervisor.pause(run["id"])
        self.assertEqual(supervisor.tick(run["id"])["status"], "paused")
        self.assertEqual(self.calls, [])           # 暂停后不再排新任务
        supervisor.resume(run["id"])
        self.assertEqual(supervisor.tick(run["id"])["status"], "running")
        supervisor.cancel(run["id"])
        got = supervisor.tick(run["id"])
        self.assertEqual(got["status"], "cancelled")

    def test_double_start_rejected(self):
        supervisor.create_run(self.pid, "preview")
        with self.assertRaises(supervisor.RunError):
            supervisor.create_run(self.pid, "preview")

    def test_missing_refs_blocked_not_failed(self):
        db.execute("UPDATE shots SET ref_b='' WHERE code=?", ("E01_S01",))
        run = supervisor.create_run(self.pid, "preview")
        run = self._drive(run["id"])
        self.assertEqual(run["status"], "partial")
        self.assertNotIn(("preview", "E01_S01"), self.calls)
        self.assertIn(("preview", "E01_S02"), self.calls)
        d = supervisor.detail(db.one("SELECT * FROM runs WHERE id=?", (run["id"],)))
        self.assertEqual(d["blocked_items"][0]["code"], "E01_S01")
        # 阻塞的镜也算处理完了：剩余必须是 0、进度到 100，否则面板永远停在 90%
        self.assertEqual(d["blocked_count"], 1)
        self.assertEqual(d["remaining"], 0)
        self.assertEqual(d["percent"], 100)
        self.assertEqual(d["eta_seconds"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
