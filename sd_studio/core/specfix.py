"""按《H3 规范 V1.3.1》修复可机械判定的数据缺陷（会写库，先备份）。

修两类：
1. `body` / `soundscape` 的重复段（重分镜写回时把同一段拼了两遍）——纯去重，不改语义；
2. `shots.scene` 场景头（`日｜内｜地点`）——当前全部是「场1」，规范要求地点逐字对齐资产名；
   来源是 `episodes.synopsis`（剧本原文），只有剧本没写清的地方走 `LOC_OVERRIDE`。

用法：
    python -m core.specfix <project_id>            # 只看，不写
    python -m core.specfix <project_id> --apply    # 备份后写库
"""
from __future__ import annotations

import os
import re
import shutil
import time

from . import config, db
from .specaudit import dedupe_text

# 剧本地点写法 -> 场景资产名（仅在「互相包含」判不出来时使用）
LOC_OVERRIDE = {
    "枣庄魏家村老宅门口": ("外", "魏家老宅院子"),      # 门口属于院子这张图
    "魏家老宅·西屋窗外": ("外", "魏家老宅院子"),      # 窗外仍是院子，屋内由正文补
    "二姐晓燕的出租小屋": ("内", "二姐出租屋"),
    "麦垛旁兄妹汇合": ("外", "村外麦垛"),
    "李家酒店大门外": ("外", "酒店门外/村口"),
    "魏家老宅院内": ("外", "魏家老宅院子"),           # 剧本写「内」，实际是院内露天
    "宴会厅主厅": ("内", "李家宴会厅"),
    "李家宴会厅前厅": ("内", "李家宴会厅"),
}

SPLIT = re.compile(r"[｜|/／、,，;；\s]+")
PERIOD = ("日", "夜", "黄昏", "清晨", "傍晚", "午后", "晨")
TAGS = ("大结局", "结局", "预告", "片尾", "开场", "彩蛋", "上", "下")
# 剧作标记混进音效字段（规范 05 §2.6：overall_soundscape 只写画面内物理声）
HOOK_RE = re.compile(r"^(钩子|埋点|备注|注释|TODO)[：:]")


def clean_sfx(text):
    """音效字段：去重复段 + 摘掉剧作标记段。"""
    keep = [p for p in dedupe_text(text).split("；") if p and not HOOK_RE.match(p)]
    return "；".join(keep)


def _scene_assets(pid):
    return db.rows("SELECT name, filename FROM assets WHERE project_id=? AND kind='scene'",
                   (pid,))


def _resolve(place, scenes):
    """地点文本 -> 场景资产名：完全相等 > 互相包含 > 共享地名片段（≥2 字）。"""
    for a in scenes:
        if a["name"] == place:
            return a["name"]
    for a in scenes:
        if a["name"] and (a["name"] in place or place in a["name"]):
            return a["name"]
    fail = None
    for a in scenes:
        parts = [p for p in SPLIT.split(str(a["name"] or "")) if len(p) >= 2]
        for p in parts:
            if p in place:
                if len(p) >= len(place):
                    return a["name"]
                fail = fail or a["name"]
    return fail


def header_of(episode, scenes):
    """(场景头, 说明)；解析不出地点时返回 (None, 原因)。"""
    syn = str(episode.get("synopsis") or "").strip()
    toks = [t for t in SPLIT.split(syn) if t]
    if not toks:
        return None, "剧本无场次头"
    period = next((t for t in toks if t in PERIOD), "")
    inner = next((t for t in toks if t in ("内", "外")), "")
    place = "".join(t for t in toks if t not in PERIOD and t not in ("内", "外"))
    for tag in TAGS:                       # 「魏家老宅院内｜大结局」只留地点
        if place.endswith(tag) and len(place) > len(tag):
            place = place[: -len(tag)]
            break

    if place in LOC_OVERRIDE:
        inner, name = LOC_OVERRIDE[place]
        return "%s｜%s｜%s" % (period or "日", inner, name), "override"
    name = _resolve(place, scenes)
    if name:
        return "%s｜%s｜%s" % (period or "日", inner or "外", name), "matched"
    return "%s｜%s｜%s" % (period or "日", inner or "外", place), "unresolved"


def plan(project_id):
    pid = project_id
    project = db.one("SELECT * FROM projects WHERE id=?", (pid,))
    if not project:
        raise ValueError("项目不存在")
    shots = db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (pid,))
    eps = {int(e["no"]): e for e in db.rows(
        "SELECT * FROM episodes WHERE project_id=?", (pid,)) if e.get("no")}
    scenes = _scene_assets(pid)

    headers = {}
    for no, e in eps.items():
        h, why = header_of(e, scenes)
        headers[no] = {"header": h, "why": why, "script": e.get("synopsis")}

    dedupe_hits, scene_hits = [], []
    for s in shots:
        b, sfx = str(s.get("body") or ""), str(s.get("soundscape") or "")
        nb, nsfx = dedupe_text(b), clean_sfx(sfx)
        if nb != b or nsfx != sfx:
            dedupe_hits.append({"code": s["code"],
                                "body": (b, nb) if nb != b else None,
                                "sfx": (sfx, nsfx) if nsfx != sfx else None})
        h = (headers.get(int(s.get("episode_no") or 0)) or {}).get("header")
        if h and (s.get("scene") or "") != h:
            scene_hits.append({"code": s["code"], "from": s.get("scene"), "to": h})
    return {"project_id": pid, "shots": len(shots), "headers": headers,
            "dedupe": dedupe_hits, "scene": scene_hits}


def apply(project_id, backup=True):
    p = plan(project_id)
    if backup:
        stamp = time.strftime("%Y%m%d_%H%M%S")
        dst_dir = os.path.join(config.DATA, "_archive", "db")
        os.makedirs(dst_dir, exist_ok=True)
        dst = os.path.join(dst_dir, "studio_%s.db" % stamp)
        shutil.copy2(config.DB_PATH, dst)
        p["backup"] = dst
    for h in p["dedupe"]:
        row = db.one("SELECT body, soundscape FROM shots WHERE project_id=? AND code=?",
                     (project_id, h["code"]))
        if not row:
            continue
        db.execute("UPDATE shots SET body=?, soundscape=?, updated_at=? "
                   "WHERE project_id=? AND code=?",
                   (dedupe_text(row["body"]), clean_sfx(row["soundscape"]),
                    db.now(), project_id, h["code"]))
    for h in p["scene"]:
        db.execute("UPDATE shots SET scene=?, updated_at=? "
                   "WHERE project_id=? AND code=?",
                   (h["to"], db.now(), project_id, h["code"]))
    p["applied"] = {"dedupe": len(p["dedupe"]), "scene": len(p["scene"])}
    return p


if __name__ == "__main__":                                  # pragma: no cover
    import sys
    if len(sys.argv) < 2:
        print("用法: python -m core.specfix <project_id> [--apply]")
        raise SystemExit(2)
    pid = sys.argv[1]
    if "--apply" in sys.argv:
        r = apply(pid)
        print("备份:", r.get("backup"))
        print("已修：重复段 %d 镜 / 场景头 %d 镜" % (r["applied"]["dedupe"], r["applied"]["scene"]))
    else:
        r = plan(pid)
        print("待修：重复段 %d 镜 / 场景头 %d 镜" % (len(r["dedupe"]), len(r["scene"])))
        print("场景头映射：")
        for no in sorted(r["headers"]):
            h = r["headers"][no]
            print("  E%02d %-28s -> %-24s [%s]" % (no, h["script"], h["header"], h["why"]))
