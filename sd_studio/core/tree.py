"""树状资源管理：项目（剧本）→ 剧集 → 分镜，素材库按 人物/环境/道具 统一管理。

为什么单独一层：镜头表回答"这一镜怎么拍"，资源树回答"这部剧有哪些集、每集有哪些镜、
某个角色/场景/道具被哪些镜用到"。两者查询形态不同，混在 overview 里会让接口越来越胖。

素材血缘有两条来源，按优先级合并：
1. shot_assets 绑定表（新，显式、支持一个镜头挂多个素材）；
2. shots.ref_a / ref_b / ref_scene 的文件名（旧，编译器的参考槽）。
只登记不绑定的素材会在树里标成"未使用"，避免"素材库看着齐全、实际没进提示词"。
"""
from __future__ import annotations

from . import config, db, media

KIND_ORDER = ("character", "scene", "prop", "crowd")
KIND_NAME = {"character": "人物", "scene": "环境", "prop": "道具", "crowd": "群演"}
# 群演卡不占参考图槽、不出锚图，不能算「缺图素材」
NO_IMAGE_KINDS = ("crowd",)
ROLE_SLOT = {"char_a": "ref_a", "char_b": "ref_b", "scene": "ref_scene", "prop": "ref_scene"}
SLOT_NAME = {"ref_a": "角色槽 A", "ref_b": "角色槽 B", "ref_scene": "场景/道具槽", "": "仅登记"}


def _assets_with_files(project_id):
    assets = db.rows(
        "SELECT * FROM assets WHERE project_id=? ORDER BY kind, sort, name", (project_id,)
    )
    for a in assets:
        fn = (a.get("filename") or "").replace("\\", "/")
        full = media.resolve(fn) if fn else None
        a["kind"] = a.get("kind") or "character"
        a["kind_name"] = KIND_NAME.get(a["kind"], a["kind"])
        # 群演卡是文字约束资产：没有图是正常的，标 exists=True 避免被
        # 「补齐缺图」批量任务误排队去生成锚图。
        if a["kind"] in NO_IMAGE_KINDS:
            a["exists"] = True
            a["no_image"] = True
            a["url"] = a["thumb"] = None
            a["summary"] = a.get("summary") or "文字约束，不占参考图槽"
            continue
        a["exists"] = bool(full)
        a["url"] = ("/api/file?p=" + fn) if full else None
        a["thumb"] = ("/api/thumb?p=" + fn) if full else None
        if full:
            info = media.probe(full)
            a["width"], a["height"] = info.get("width"), info.get("height")
            a["bytes"] = info.get("bytes")
    return assets


def _lineage(project_id, assets, shots):
    """素材 → 镜头 的反向索引：绑定表优先，旧参考槽文件名兜底。"""
    links = db.rows("SELECT * FROM shot_assets WHERE project_id=?", (project_id,))
    # (shot_id, asset_id) -> [slot...]，避免 A×S 全表扫描
    bind = {}
    for ln in links:
        bind.setdefault((ln["shot_id"], ln["asset_id"]), []).append(ln["slot"] or "")
    used_assets = {ln["asset_id"] for ln in links}

    for a in assets:
        used, slots = [], set()
        aid = a["id"]
        fn = (a.get("filename") or "").replace("\\", "/")
        for s in shots:
            hit = bind.get((s["id"], aid))
            if hit:
                used.append(s["code"])
                slots.update(hit)
                continue
            # 旧数据：素材文件名直接写在参考槽里
            if not fn:
                continue
            for field in ("ref_a", "ref_b", "ref_scene"):
                if (s.get(field) or "").replace("\\", "/") == fn:
                    used.append(s["code"])
                    slots.add(field)
                    break
        a["used_by"] = used
        a["used_count"] = len(used)
        a["slots"] = sorted(slots)
        a["bound"] = aid in used_assets
        a["active"] = bool(used)
        # 占位素材（只有名字没有图）用于剧本先行、定妆后补
        a["placeholder"] = (not (a.get("filename") or "").strip()
                            and a["kind"] not in NO_IMAGE_KINDS)
    return assets


def _render_map(project_id):
    rows = db.rows(
        "SELECT shot_code, status, updated_at FROM tasks WHERE project_id=? ORDER BY created_at",
        (project_id,),
    )
    out = {}
    for r in rows:
        if r["status"] == "success":
            out[r["shot_code"]] = "success"
        elif r["shot_code"] not in out:
            out[r["shot_code"]] = r["status"]
    return out


def build(project_id):
    """整棵资源树：剧集带分镜、素材库带血缘、顶部带汇总。"""
    project = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
    if not project:
        return None
    eps = db.rows("SELECT * FROM episodes WHERE project_id=? ORDER BY no", (project_id,))
    shots = db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (project_id,))
    assets = _lineage(project_id, _assets_with_files(project_id), shots)
    rendered = _render_map(project_id)

    amap = {}
    for a in assets:
        for code in a["used_by"]:
            amap.setdefault(code, []).append(
                {"id": a["id"], "name": a["name"], "kind": a["kind"],
                 "kind_name": a["kind_name"], "code": a.get("code")}
            )

    by_ep = {}
    for s in shots:
        key = s.get("episode_no") or 0
        by_ep.setdefault(key, []).append(s)

    ep_nodes = []
    used_keys = set()
    for e in eps:
        rows = by_ep.get(e["no"], [])
        used_keys.add(e["no"])
        node_shots = []
        for s in rows:
            node_shots.append({
                "id": s["id"], "code": s["code"], "seconds": s.get("seconds"),
                "scene": s.get("scene") or "", "shot_size": s.get("shot_size") or "",
                "camera": s.get("camera") or "",
                "dialogue": s.get("dialogue") or "",
                "body": s.get("body") or "",
                "qa_status": s.get("qa_status") or "pending",
                "render": rendered.get(s["code"]) or "none",
                "assets": amap.get(s["code"], []),
            })
        seconds = round(sum(float(x.get("seconds") or 0) for x in node_shots), 1)
        ep_nodes.append({
            **{k: e[k] for k in ("id", "no", "code", "title", "synopsis", "status",
                                 "target_seconds", "notes")},
            "shots": node_shots,
            "stats": {
                "shots": len(node_shots),
                "seconds": seconds,
                "rendered": sum(1 for x in node_shots if x["render"] == "success"),
                "qa_pass": sum(1 for x in node_shots if x["qa_status"] == "pass"),
                "assets": len({a["id"] for x in node_shots for a in x["assets"]}),
            },
        })

    # 没有剧集归属的镜头（历史脏数据）单独兜底展示，避免树里"丢镜"
    orphan = by_ep.get(0, [])
    if orphan:
        ep_nodes.append({
            "id": "", "no": 0, "code": "—", "title": "未归集镜头", "status": "draft",
            "synopsis": "这些镜头没有剧集归属，建议补 episode_no", "target_seconds": None,
            "shots": [{
                "id": s["id"], "code": s["code"], "seconds": s.get("seconds"),
                "scene": s.get("scene") or "", "shot_size": s.get("shot_size") or "",
                "camera": s.get("camera") or "", "dialogue": s.get("dialogue") or "",
                "body": s.get("body") or "", "qa_status": s.get("qa_status") or "pending",
                "render": rendered.get(s["code"]) or "none",
                "assets": amap.get(s["code"], []),
            } for s in orphan],
            "stats": {"shots": len(orphan)},
        })

    library = {k: [a for a in assets if a["kind"] == k] for k in KIND_ORDER}
    library["_meta"] = {
        k: {
            "name": KIND_NAME[k],
            "total": len(library[k]),
            "used": sum(1 for a in library[k] if a["used_count"]),
            "placeholder": sum(1 for a in library[k] if a["placeholder"]),
        } for k in KIND_ORDER
    }

    return {
        "project": project,
        "episodes": ep_nodes,
        "library": library,
        "counts": {
            "episodes": len([e for e in ep_nodes if e["no"]]),
            "shots": len(shots),
            "assets": len(assets),
            "seconds": round(sum(float(s.get("seconds") or 0) for s in shots), 1),
            "unused_assets": sum(1 for a in assets if not a["used_count"]),
            "unbound_shots": sum(1 for s in shots if not amap.get(s["code"])),
        },
        "slots": [{"key": k, "name": v} for k, v in SLOT_NAME.items() if k],
    }


def episodes(project_id):
    out = db.rows("SELECT * FROM episodes WHERE project_id=? ORDER BY no", (project_id,))
    shots = db.rows(
        "SELECT episode_no, COUNT(*) AS n, SUM(seconds) AS s FROM shots WHERE project_id=? GROUP BY episode_no",
        (project_id,),
    )
    agg = {r["episode_no"]: r for r in shots}
    for e in out:
        a = agg.get(e["no"]) or {}
        e["shot_count"] = int(a.get("n") or 0)
        e["seconds"] = round(float(a.get("s") or 0), 1)
    return out


def library(project_id, kind=None):
    assets = _assets_with_files(project_id)
    shots = db.rows("SELECT * FROM shots WHERE project_id=?", (project_id,))
    assets = _lineage(project_id, assets, shots)
    if kind:
        assets = [a for a in assets if a["kind"] == kind]
    return assets


def shot_assets(shot_id):
    links = db.rows(
        """SELECT ln.*, a.name, a.kind, a.code AS asset_code, a.filename
           FROM shot_assets ln LEFT JOIN assets a ON a.id=ln.asset_id
           WHERE ln.shot_id=? ORDER BY ln.id""",
        (shot_id,),
    )
    for ln in links:
        ln["slot_name"] = SLOT_NAME.get(ln["slot"] or "", ln["slot"] or "仅登记")
        ln["kind_name"] = KIND_NAME.get(ln["kind"] or "", ln["kind"] or "")
        if ln.get("filename"):
            ln["url"] = "/api/file?p=" + ln["filename"].replace("\\", "/")
    return links


def new_episode(project_id, body):
    """新建一集；集号缺省则取当前最大 +1。"""
    if not db.one("SELECT id FROM projects WHERE id=?", (project_id,)):
        raise ValueError("项目不存在")
    no = body.get("no")
    if not no:
        row = db.one("SELECT MAX(no) AS m FROM episodes WHERE project_id=?", (project_id,))
        no = int((row or {}).get("m") or 0) + 1
    ep = db.upsert_episode(project_id, {
        "no": int(no), "code": body.get("code") or f"E{int(no):02d}",
        "title": body.get("title") or "", "synopsis": body.get("synopsis") or "",
        "script_text": body.get("script_text") or "",
        "target_seconds": body.get("target_seconds"),
        "status": body.get("status") or "draft", "notes": body.get("notes") or "",
    })
    db.audit("episode_create", project_id, detail=f"{ep['code']} {ep['title']}")
    return ep


def delete_episode(episode_id, force=False):
    """删集：默认连镜头一起删（剧本重拆时用），先拦一下有产出/质检的集。"""
    e = db.one("SELECT * FROM episodes WHERE id=?", (episode_id,))
    if not e:
        raise ValueError("剧集不存在")
    shots = db.rows("SELECT * FROM shots WHERE episode_id=?", (episode_id,))
    codes = [s["code"] for s in shots]
    if codes and not force:
        ph = ",".join("?" * len(codes))
        done = db.one(
            f"SELECT COUNT(*) AS n FROM tasks WHERE project_id=? AND shot_code IN ({ph}) AND status='success'",
            tuple([e["project_id"]] + codes),
        )
        if int((done or {}).get("n") or 0):
            raise ValueError("该集已有出片记录，确认要删请加 force=1")
    for s in shots:
        db.execute("DELETE FROM shot_assets WHERE shot_id=?", (s["id"],))
        db.execute("DELETE FROM shots WHERE id=?", (s["id"],))
    db.execute("DELETE FROM episodes WHERE id=?", (episode_id,))
    db.audit("episode_delete", e["project_id"], detail=f"{e['code']} shots={len(shots)}")
    return {"deleted_shots": len(shots), "code": e["code"]}
