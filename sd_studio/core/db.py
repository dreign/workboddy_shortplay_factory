import contextlib
import hashlib
import json
import re
import sqlite3
import uuid
from datetime import datetime

from . import config

SCHEMA = """
PRAGMA journal_mode=DELETE;
CREATE TABLE IF NOT EXISTS projects(
  id TEXT PRIMARY KEY, name TEXT NOT NULL, style_prefix TEXT, episode TEXT,
  seed INTEGER DEFAULT -1, notes TEXT, created_at TEXT, updated_at TEXT);
-- 剧集：一个项目 = 一部小说/剧本，项目下多集
CREATE TABLE IF NOT EXISTS episodes(
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL, no INTEGER NOT NULL, code TEXT,
  title TEXT, synopsis TEXT, script_text TEXT, target_seconds REAL,
  status TEXT DEFAULT 'draft', notes TEXT, created_at TEXT, updated_at TEXT,
  UNIQUE(project_id, no));
-- 素材：项目级统一管理，kind 区分 人物/环境/道具
CREATE TABLE IF NOT EXISTS assets(
  id TEXT PRIMARY KEY, project_id TEXT, role TEXT, name TEXT, filename TEXT,
  sha256 TEXT, created_at TEXT,
  kind TEXT, code TEXT, summary TEXT, tags TEXT, first_episode INTEGER,
  sort INTEGER DEFAULT 0, updated_at TEXT, image_at TEXT);
CREATE TABLE IF NOT EXISTS shots(
  id TEXT PRIMARY KEY, project_id TEXT, code TEXT, seconds REAL, body TEXT,
  dialogue TEXT, soundscape TEXT, ref_a TEXT, ref_b TEXT, ref_scene TEXT,
  ref_strength TEXT DEFAULT 'match', preview_status TEXT DEFAULT 'draft',
  production_status TEXT DEFAULT 'none', qa_status TEXT DEFAULT 'pending',
  content_hash TEXT, updated_at TEXT,
  episode_id TEXT, episode_no INTEGER, scene TEXT, shot_size TEXT, camera TEXT,
  ref_locked INTEGER DEFAULT 0,
  UNIQUE(project_id, code));
-- 分镜 ↔ 素材 多对多绑定（同一素材可被多集多镜复用）
CREATE TABLE IF NOT EXISTS shot_assets(
  id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT, shot_id TEXT,
  shot_code TEXT, asset_id TEXT, slot TEXT, note TEXT, created_at TEXT,
  source TEXT DEFAULT 'auto',
  UNIQUE(shot_id, asset_id, slot));
CREATE TABLE IF NOT EXISTS tasks(
  id TEXT PRIMARY KEY, project_id TEXT, kind TEXT, stage TEXT, shot_code TEXT,
  prompt_id TEXT, status TEXT, error TEXT, params_json TEXT, outputs_json TEXT,
  cost_units REAL DEFAULT 0, created_at TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS qa_items(
  id INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT, shot_code TEXT, item TEXT,
  passed INTEGER, note TEXT, checked_at TEXT, source TEXT DEFAULT 'manual');
CREATE TABLE IF NOT EXISTS audit(
  id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, action TEXT, project_id TEXT,
  task_id TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS failed_stages(
  id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT, task_id TEXT,
  shot_code TEXT, stage TEXT, reason TEXT, attempt INTEGER, created_at TEXT);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
-- 一键直出：一条 run = 一次「补素材 → 绑定 → 出片 → 质检 → 导出」的监督流水线
CREATE TABLE IF NOT EXISTS runs(
  id TEXT PRIMARY KEY, project_id TEXT, mode TEXT, episode_no INTEGER,
  status TEXT, stage TEXT, total INTEGER DEFAULT 0, done INTEGER DEFAULT 0,
  failed INTEGER DEFAULT 0, current_task TEXT, message TEXT,
  params_json TEXT, created_at TEXT, updated_at TEXT, finished_at TEXT);
CREATE INDEX IF NOT EXISTS ix_runs_project ON runs(project_id, created_at);
-- 首帧候选：生成先落这里，人工采用才覆盖 shots.first_frame（旧图进历史）
CREATE TABLE IF NOT EXISTS frame_candidates(
  id TEXT PRIMARY KEY, project_id TEXT, shot_code TEXT, path TEXT, task_id TEXT,
  state TEXT DEFAULT 'pending', created_at TEXT);
CREATE INDEX IF NOT EXISTS ix_fcand_shot ON frame_candidates(project_id, shot_code, created_at);
-- 角色音色库：一人一条参考音 + 一组固定合成参数。
-- Breeze-TTS-2 是零样本克隆，音色由「参考音频」决定，所以「跨镜同一把嗓子」
-- 等价于「同一角色永远用同一条参考音 + 同一组 temperature/seed」。
CREATE TABLE IF NOT EXISTS voices(
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL, name TEXT NOT NULL,
  ref_path TEXT, ref_text TEXT, design TEXT, instruction TEXT,
  cfg REAL DEFAULT 2.0, temperature REAL DEFAULT 0.9, top_k INTEGER DEFAULT 50,
  top_p REAL DEFAULT 1.0, repetition_penalty REAL DEFAULT 1.1,
  seed INTEGER DEFAULT -1, speed REAL DEFAULT 1.0,
  source TEXT DEFAULT 'design', status TEXT DEFAULT 'empty', note TEXT,
  created_at TEXT, updated_at TEXT, UNIQUE(project_id, name));
-- 逐镜配音轨：一条 = 一镜的 wav（多句已按顺序拼接、按镜长对齐、响度归一）
CREATE TABLE IF NOT EXISTS dubs(
  id TEXT PRIMARY KEY, project_id TEXT, shot_code TEXT, episode_no INTEGER,
  path TEXT, seconds REAL, shot_seconds REAL, lines_json TEXT,
  status TEXT DEFAULT 'ok', qa_json TEXT, created_at TEXT, updated_at TEXT,
  UNIQUE(project_id, shot_code));
-- 配音作业：一集/多镜的批量配音，进度与取消都在这一行里
CREATE TABLE IF NOT EXISTS dub_jobs(
  id TEXT PRIMARY KEY, project_id TEXT, episode_no INTEGER, mode TEXT,
  status TEXT, total INTEGER DEFAULT 0, done INTEGER DEFAULT 0, failed INTEGER DEFAULT 0,
  current TEXT, message TEXT, params_json TEXT, cancel INTEGER DEFAULT 0,
  created_at TEXT, updated_at TEXT, finished_at TEXT);
CREATE INDEX IF NOT EXISTS ix_dub_jobs ON dub_jobs(project_id, created_at);
"""


def now():
    return datetime.now().isoformat(timespec="seconds")


def new_id(prefix):
    return prefix + "_" + uuid.uuid4().hex[:12]


@contextlib.contextmanager
def connect():
    conn = sqlite3.connect(config.DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


ASSET_KINDS = {"character": "人物", "scene": "环境", "prop": "道具"}
ROLE_KIND = {"char_a": "character", "char_b": "character", "scene": "scene", "prop": "prop"}


def _columns(c, table):
    return {r[1] for r in c.execute(f"PRAGMA table_info({table})").fetchall()}


def _add_columns(c, table, spec):
    """增量加列：SQLite 没有 ADD COLUMN IF NOT EXISTS，只能先查后加。"""
    have = _columns(c, table)
    for name, decl in spec.items():
        if name not in have:
            c.execute(f"ALTER TABLE {table} ADD COLUMN {name} {decl}")


def ep_no(value, default=1):
    """从 'E01' / 'E01-E24' / 3 这类写法里取集号。"""
    if isinstance(value, int):
        return value
    m = re.search(r"(\d+)", str(value or ""))
    return int(m.group(1)) if m else default


def init():
    with connect() as c:
        c.executescript(SCHEMA)
        # 增量升级：老库 qa_items 没有 source 列（自动质检 v0 引入）
        if "source" not in _columns(c, "qa_items"):
            c.execute("ALTER TABLE qa_items ADD COLUMN source TEXT DEFAULT 'manual'")
        # v4：项目→剧集→分镜 三层 + 素材分类
        _add_columns(c, "assets", {
            "kind": "TEXT", "code": "TEXT", "summary": "TEXT", "tags": "TEXT",
            "first_episode": "INTEGER", "sort": "INTEGER DEFAULT 0", "updated_at": "TEXT",
            # v6：资产图（Qwen-Image-2.1 按素材生成），存 input 下的相对路径
            "image_at": "TEXT",
        })
        _add_columns(c, "shots", {
            "episode_id": "TEXT", "episode_no": "INTEGER",
            "scene": "TEXT", "shot_size": "TEXT", "camera": "TEXT",
            # v5：首帧图（Qwen-Image-2.1 逐镜生成），存 COMFY_OUTPUT 下的相对路径
            "first_frame": "TEXT", "first_frame_at": "TEXT",
            # v7：参考槽手动锁（位掩码 1=A 2=B 4=场景），自动绑定不许覆盖
            "ref_locked": "INTEGER DEFAULT 0",
            # v8：出片时的内容指纹。一键直出按它判断"这镜的成片是不是当前版本"，
            # 没变就跳过（已有不重跑），改了提示词/参考图才重跑。
            "preview_hash": "TEXT", "render_hash": "TEXT",
            # v9：审片闭环。preview_status 多一个 rejected，理由与时间单独存
            "review_note": "TEXT", "reviewed_at": "TEXT",
            # v10：首帧图的内容指纹。一键首帧按它判断"这镜的首帧是不是当前版本"，
            # 与 preview_hash/render_hash 同一套约定。
            "firstframe_hash": "TEXT",
        })
        # v9：项目级开关——镜头连贯（把上一镜的尾帧当下一镜首帧的参考图）
        _add_columns(c, "projects", {"continuity": "INTEGER DEFAULT 0"})
        # v8：任务归属哪条流水线，便于运行面板按 run 统计与取消
        _add_columns(c, "tasks", {"run_id": "TEXT"})
        # v7：素材别名（"魏清禾|清禾"）+ 绑定来源（auto / manual），支撑自动绑定
        _add_columns(c, "assets", {"alias": "TEXT"})
        _add_columns(c, "shot_assets", {"source": "TEXT DEFAULT 'auto'"})
        # 一个槽只放一张图：老库可能同一 (shot, slot) 有两条，先留最新一条
        c.execute(
            """DELETE FROM shot_assets WHERE slot<>'' AND id NOT IN
               (SELECT MAX(id) FROM shot_assets WHERE slot<>'' GROUP BY shot_id, slot)"""
        )
        c.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS ux_shot_slot "
            "ON shot_assets(shot_id, slot) WHERE slot<>''"
        )
        c.execute("UPDATE assets SET kind=role WHERE kind IS NULL")
        for role, kind in ROLE_KIND.items():
            c.execute("UPDATE assets SET kind=? WHERE kind=? OR kind IS NULL", (kind, role))
        # kind 归一：crowd（群演卡，文字资产）必须保留，否则每次启动都会被改回
        # character，群演卡静默失效（refcheck.crowd_gaps 复现为「没建卡」）
        c.execute("UPDATE assets SET kind='character' WHERE kind IS NOT NULL "
                  "AND kind NOT IN ('character','scene','prop','crowd')")
        _backfill_episodes(c)
        c.execute(
            "INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)",
            ("schema_version", "12"),
        )
        c.execute("UPDATE settings SET value='12' WHERE key='schema_version'")


def _backfill_episodes(c):
    """老项目没有剧集：按 projects.episode 建一条默认集，并把镜头挂上去。"""
    ts = now()
    for p in c.execute("SELECT id, episode FROM projects").fetchall():
        have = c.execute(
            "SELECT COUNT(*) AS n FROM episodes WHERE project_id=?", (p["id"],)
        ).fetchone()["n"]
        if have:
            continue
        no = ep_no(p["episode"])
        eid = new_id("ep")
        c.execute(
            """INSERT INTO episodes(id,project_id,no,code,title,target_seconds,status,
               created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)""",
            (eid, p["id"], no, f"E{no:02d}", "", None, "ready", ts, ts),
        )
        c.execute(
            "UPDATE shots SET episode_id=?, episode_no=? WHERE project_id=? AND episode_id IS NULL",
            (eid, no, p["id"]),
        )


def rows(sql, params=()):
    with connect() as c:
        return [dict(r) for r in c.execute(sql, params).fetchall()]


def one(sql, params=()):
    with connect() as c:
        r = c.execute(sql, params).fetchone()
        return dict(r) if r else None


def execute(sql, params=()):
    with connect() as c:
        cur = c.execute(sql, params)
        return cur.lastrowid


def audit(action, project_id=None, task_id=None, detail=""):
    if isinstance(detail, (dict, list)):
        detail = json.dumps(detail, ensure_ascii=False)
    execute(
        "INSERT INTO audit(ts,action,project_id,task_id,detail) VALUES(?,?,?,?,?)",
        (now(), action, project_id, task_id, str(detail)[:4000]),
    )


def content_hash(project, shot):
    payload = {
        "pv": config.PROMPT_VERSION,   # 模板口径变化 → 全量指纹失效，自动重跑
        "style": project.get("style_prefix", ""),
        "body": shot.get("body", ""),
        "dialogue": shot.get("dialogue", ""),
        "sound": shot.get("soundscape", ""),
        "sec": shot.get("seconds", 5),
        "refs": [shot.get("ref_a"), shot.get("ref_b"), shot.get("ref_scene")],
        "strength": shot.get("ref_strength", "match"),
    }
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def upsert_shot(project_id, shot):
    ts = now()
    sid = shot.get("id") or new_id("shot")
    code = shot["code"]
    with connect() as c:
        old = c.execute(
            "SELECT id FROM shots WHERE project_id=? AND code=?", (project_id, code)
        ).fetchone()
        if old:
            sid = old["id"]
            # ref_* 用 COALESCE：只改剧本正文时不能把参考槽清空（槽归 binder 管）
            c.execute(
                """UPDATE shots SET seconds=?,body=?,dialogue=?,soundscape=?,
                   ref_a=COALESCE(?,ref_a), ref_b=COALESCE(?,ref_b),
                   ref_scene=COALESCE(?,ref_scene), ref_strength=?,content_hash=?,
                   episode_id=COALESCE(?,episode_id),
                   episode_no=COALESCE(?,episode_no),
                   scene=COALESCE(?,scene), shot_size=COALESCE(?,shot_size),
                   camera=COALESCE(?,camera), updated_at=?
                   WHERE id=?""",
                (
                    shot.get("seconds", 5), shot.get("body", ""),
                    shot.get("dialogue", ""), shot.get("soundscape", ""),
                    shot.get("ref_a"), shot.get("ref_b"), shot.get("ref_scene"),
                    shot.get("ref_strength", "match"), shot.get("content_hash", ""),
                    shot.get("episode_id"), shot.get("episode_no"),
                    shot.get("scene"), shot.get("shot_size"), shot.get("camera"),
                    ts, sid,
                ),
            )
        else:
            c.execute(
                """INSERT INTO shots(id,project_id,code,seconds,body,dialogue,soundscape,
                   ref_a,ref_b,ref_scene,ref_strength,content_hash,updated_at,
                   episode_id,episode_no,scene,shot_size,camera)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    sid, project_id, code, shot.get("seconds", 5),
                    shot.get("body", ""), shot.get("dialogue", ""),
                    shot.get("soundscape", ""), shot.get("ref_a"),
                    shot.get("ref_b"), shot.get("ref_scene"),
                    shot.get("ref_strength", "match"),
                    shot.get("content_hash", ""), ts,
                    shot.get("episode_id"), shot.get("episode_no"),
                    shot.get("scene"), shot.get("shot_size"), shot.get("camera"),
                ),
            )
    return one("SELECT * FROM shots WHERE id=?", (sid,))


def upsert_episode(project_id, ep):
    """按 (project_id, no) 幂等写入剧集，返回整行。"""
    ts = now()
    no = ep_no(ep.get("no") or ep.get("code"))
    code = ep.get("code") or f"E{no:02d}"
    with connect() as c:
        old = c.execute(
            "SELECT id FROM episodes WHERE project_id=? AND no=?", (project_id, no)
        ).fetchone()
        if old:
            eid = old["id"]
            merged = dict(c.execute("SELECT * FROM episodes WHERE id=?", (eid,)).fetchone())
            for k in ("title", "synopsis", "script_text", "target_seconds", "status", "notes", "code"):
                if ep.get(k) is not None:
                    merged[k] = ep[k]
            c.execute(
                """UPDATE episodes SET code=?,title=?,synopsis=?,script_text=?,target_seconds=?,
                   status=?,notes=?,updated_at=? WHERE id=?""",
                (merged["code"], merged["title"], merged["synopsis"], merged["script_text"],
                 merged["target_seconds"], merged["status"], merged["notes"], ts, eid),
            )
        else:
            eid = ep.get("id") or new_id("ep")
            c.execute(
                """INSERT INTO episodes(id,project_id,no,code,title,synopsis,script_text,
                   target_seconds,status,notes,created_at,updated_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                (eid, project_id, no, code, ep.get("title") or "",
                 ep.get("synopsis") or "", ep.get("script_text") or "",
                 ep.get("target_seconds"), ep.get("status") or "draft",
                 ep.get("notes") or "", ts, ts),
            )
    return one("SELECT * FROM episodes WHERE id=?", (eid,))


def upsert_asset(project_id, a):
    """素材幂等写入：优先按 code 匹配，其次 (kind, name)。"""
    ts = now()
    kind = a.get("kind") or ROLE_KIND.get(a.get("role") or "", "character")
    with connect() as c:
        row = None
        if a.get("code"):
            row = c.execute(
                "SELECT id FROM assets WHERE project_id=? AND code=?", (project_id, a["code"])
            ).fetchone()
        if not row and a.get("name"):
            row = c.execute(
                "SELECT id FROM assets WHERE project_id=? AND name=? AND kind=?",
                (project_id, a["name"], kind),
            ).fetchone()
        if row:
            aid = row["id"]
            merged = dict(c.execute("SELECT * FROM assets WHERE id=?", (aid,)).fetchone())
            for k in ("role", "name", "filename", "sha256", "kind", "code",
                      "summary", "tags", "first_episode", "sort"):
                if a.get(k) is not None:
                    merged[k] = a[k]
            c.execute(
                """UPDATE assets SET role=?,name=?,filename=?,sha256=?,kind=?,code=?,
                   summary=?,tags=?,first_episode=?,sort=?,updated_at=? WHERE id=?""",
                (merged["role"], merged["name"], merged["filename"], merged["sha256"],
                 merged["kind"], merged["code"], merged["summary"], merged["tags"],
                 merged["first_episode"], merged["sort"] or 0, ts, aid),
            )
        else:
            aid = a.get("id") or new_id("ast")
            c.execute(
                """INSERT INTO assets(id,project_id,role,name,filename,sha256,created_at,
                   kind,code,summary,tags,first_episode,sort,updated_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (aid, project_id, a.get("role"), a.get("name") or "", a.get("filename") or "",
                 a.get("sha256") or "", ts, kind, a.get("code"), a.get("summary") or "",
                 a.get("tags") or "", a.get("first_episode"), int(a.get("sort") or 0), ts),
            )
    return one("SELECT * FROM assets WHERE id=?", (aid,))


def bind_asset(shot_id, asset_id, slot="", note="", source="auto"):
    """分镜↔素材绑定（幂等）。slot 用 ref_a / ref_b / ref_scene / '' 。

    一个槽只留一个素材：先清掉同槽的旧绑定（老库可能有多条），再插新的。
    source='manual' 表示人工指定，自动绑定不会覆盖它。
    """
    with connect() as c:
        s = c.execute("SELECT * FROM shots WHERE id=?", (shot_id,)).fetchone()
        a = c.execute("SELECT * FROM assets WHERE id=?", (asset_id,)).fetchone()
        if not s or not a:
            raise ValueError("镜头或素材不存在")
        if a["project_id"] != s["project_id"]:
            raise ValueError("镜头与素材不属于同一项目")
        if slot:
            c.execute(
                "DELETE FROM shot_assets WHERE shot_id=? AND slot=?", (shot_id, slot)
            )
        c.execute(
            """INSERT INTO shot_assets(project_id,shot_id,shot_code,asset_id,slot,note,created_at,source)
               VALUES(?,?,?,?,?,?,?,?)
               ON CONFLICT(shot_id,asset_id,slot) DO UPDATE SET
                 note=excluded.note, source=excluded.source""",
            (s["project_id"], s["id"], s["code"], a["id"], slot or "", note or "",
             now(), source or "auto"),
        )
        # 绑定到参考槽时同步 shots.ref_*，让编译器直接可用
        fn = (a["filename"] or "") if "filename" in a.keys() else ""
        if slot in ("ref_a", "ref_b", "ref_scene") and fn:
            c.execute(f"UPDATE shots SET {slot}=?, updated_at=? WHERE id=?",
                      (fn, now(), s["id"]))
    return one(
        "SELECT * FROM shot_assets WHERE shot_id=? AND asset_id=? AND slot=?",
        (shot_id, asset_id, slot or ""),
    )


def unbind_asset(shot_id, asset_id=None, slot=None):
    sql, params = "DELETE FROM shot_assets WHERE shot_id=?", [shot_id]
    if asset_id:
        sql += " AND asset_id=?"
        params.append(asset_id)
    if slot is not None:
        sql += " AND slot=?"
        params.append(slot)
    with connect() as c:
        cur = c.execute(sql, tuple(params))
        if cur.rowcount and slot in ("ref_a", "ref_b", "ref_scene"):
            c.execute(f"UPDATE shots SET {slot}='' WHERE id=?", (shot_id,))
    return cur.rowcount
