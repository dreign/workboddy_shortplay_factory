"""参考图引用校验 + 群演卡（只读告警，不拦截出片）.

从豆包短剧工厂 refcheck.py 移植并适配本系统的数据模型：
- 豆包：shots.refs 是「资产名字列表」，解析不到就静默丢图。
- 本系统：shots.ref_a/ref_b/ref_scene 是「相对路径」+ shot_assets 绑定表，
  风险点是：路径写了但文件不在、绑定了资产但 filename 变了、正文点名角色
  却没挂人物图（裸奔镜）、群演从不建档导致每张脸随机。

本模块只做三件事，**不阻断任何生成**：
  1. resolve_slot(project, shot, slot)  槽位 -> ok / missing / unbound / disabled / drift
  2. audit(project_id)                  全剧扫描：未解析槽、裸奔镜、群演缺卡、孤儿绑定
  3. 群演卡：已资产化到 assets(kind=crowd)，由 core/groupcast.py 统一读写，
     旧 群演.json 首次读取时自动迁移；编译成文字约束，不占参考图槽

设计口径（与 config 一致）：
- ref_scene 槽在 config.USE_SCENE_REF=0 时是 disabled，不算错误（media.asset_lineage 同口径）。
- 特写/近景（EXTREME CLOSE/CU）没有人物参考是正常，豁免裸奔判定。
- 人名只作画面文字（榜/旨/信）或远景集体（兵马/人群）出现时不算裸奔。
"""
from __future__ import annotations

import json
import os
import re
import time

from . import config, db, firstframe, groupcast

# ---- 词表（来自豆包 refcheck，按本系统剧本风格微调）----
CROWD_WORDS = ("守卒", "甲士", "衙役", "差役", "百姓", "众人", "路人", "侍从", "侍女", "婢女",
               "家丁", "随从", "兵士", "亲卫", "宫人", "太监", "宫女", "伙计", "小二", "宾客",
               "考生", "举子", "囚犯", "乞儿", "流民", "商贩", "护卫", "轿夫", "马夫",
               "围观者", "人群", "众官", "群臣", "侍立", "两侧")
SIZE_CLOSE = ("大特写", "特写", "近景", "extreme close", "close-up", "close shot", "微距")
SIZE_FAR = ("大全景", "全景", "中景", "wide shot", "medium shot", "远景")
TEXT_CARRIER = ("榜", "圣旨", "诏书", "告示", "书信", "匾额", "名册", "名录", "文书", "卷宗",
                "案卷", "令牌", "腰牌", "牌位", "碑", "贴", "条陈", "题本", "奏折", "折子",
                "契", "路引", "银票", "账册", "字条", "纸条", "名单", "墨字", "题名", "手书")
COLLECTIVE = ("兵马", "军阵", "队伍", "仪仗", "车驾", "銮驾", "人马", "车马", "队列",
              "人群", "众人", "众官", "群臣", "街市", "长街", "两旁", "两侧")
WEAR_HINT = ("服", "袍", "衫", "衣", "甲", "胄", "裙", "冠", "帽", "巾", "靴", "裳", "蟒", "龙袍", "官服")
SLOT_LABEL = {"ref_a": "槽 A", "ref_b": "槽 B", "ref_scene": "场景槽"}
GC_NOTE = ("群演卡：不进参考图，编译成文字约束。look=服饰，face=面部处理，"
           "count=默认人数，note=补充（身份/器物），eps=出现集")


# ---------------- 群演卡（已资产化，保留兼容包装）----------------
#
# 群演卡现在是 assets 表里 kind="crowd" 的一类资产，由 core/groupcast.py
# 统一读写；下面这层只做签名兼容（老调用传 project dict，新实现收 project_id）。

def _pid(project):
    return project.get("id") if isinstance(project, dict) else str(project)


def gc_path(project):
    """旧版 JSON 路径，仅用于追溯/迁移，不再是事实来源。"""
    name = (project.get("name") or project.get("id") or "default") if isinstance(project, dict) else str(project)
    safe = re.sub(r'[\\/:*?"<>|]', "_", str(name)).strip() or "default"
    return os.path.join(config.DATA, "projects", safe, "群演.json")


def gc_load(project):
    """兼容视图：{"cards": {name: card}}。首次调用会尝试迁移旧 JSON。"""
    pid = _pid(project)
    groupcast.migrate(pid)
    return {"_note": GC_NOTE,
            "cards": {c["name"]: c for c in groupcast.cards(pid)}}


def gc_names(project):
    return groupcast.names(_pid(project))


def gc_get(project, name):
    return groupcast.get_card(_pid(project), name)


def gc_lines(project, names):
    return groupcast.lines(_pid(project), names)


def gc_upsert(project, name, **kw):
    return groupcast.upsert(_pid(project), name, **kw)


def gc_delete(project, name):
    return groupcast.delete(_pid(project), name)


# ---------------- 槽位四态解析 ----------------

def resolve_slot(project, shot, slot, links=None):
    """(status, detail)；status ∈ ok / missing / unbound / disabled / drift.

    ok      槽位有文件且存在
    missing 槽位写了文件但 ComfyUI input/output 里找不到
    unbound 槽位为空（未绑定）
    disabled 场景槽且 config.USE_SCENE_REF=0（不算错误）
    drift   槽位为空但 shot_assets 有绑定（字段与绑定表不同步）

    本系统历史数据里大量镜头是「shot_assets 有绑定、shots.ref_* 为空」，
    编译走的是 ref_* 字段，所以这类要单独报 drift，而不是简单算 unbound。
    """
    label = SLOT_LABEL.get(slot, slot)
    if slot == "ref_scene" and not config.USE_SCENE_REF:
        return "disabled", {"label": label}
    rel = (shot.get(slot) or "").replace("\\", "/").lstrip("/")
    if rel:
        if firstframe._exists(rel):
            return "ok", {"label": label, "file": rel}
        return "missing", {"label": label, "file": rel}
    # 槽位空：看绑定表是否有该槽的资产
    binds = (links or {}).get(slot)
    if binds:
        return "drift", {"label": label, "asset_id": binds.get("asset_id"),
                         "source": binds.get("source"),
                         "suggest": "绑定表有资产但 shots.%s 为空，跑 binder 回填或手动绑定" % slot}
    return "unbound", {"label": label}


def _links_of(project_id, shot_id):
    return db.rows("SELECT asset_id, slot, source FROM shot_assets WHERE project_id=? AND shot_id=?",
                   (project_id, shot_id))


def _name_in_text(body, name, win=20):
    i = body.find(name)
    if i < 0:
        return False
    while i >= 0:
        seg = body[max(0, i - win): i + len(name) + win]
        if not any(w in seg for w in TEXT_CARRIER):
            return False
        i = body.find(name, i + 1)
    return True


def _named_only_as_text(body, names):
    names = [n for n in (names or []) if n]
    return bool(names) and all(_name_in_text(body, n) for n in names)


def guess_kind(name):
    n = str(name or "")
    if any(w in n for w in WEAR_HINT):
        return "造型"
    if any(w in n for w in ("府", "殿", "院", "街", "城", "门", "屋", "房", "楼", "牢", "厅", "村")):
        return "场景"
    if any(w in n for w in ("刀", "剑", "书", "箱", "灯", "伞", "案", "杯", "壶", "印")):
        return "道具"
    return "人物"


def suggest(name, kind):
    n = str(name or "")
    if kind == "造型":
        return "这是造型名，不是角色名：应挂在角色资产的 looks 上，不要当独立资产参考"
    if kind == "场景":
        return "确认场景资产是否已出图；没有就补场景锚图，或在分镜挂分场标题"
    if kind == "道具":
        return "道具占用人物参考槽会毁构图；确认绑定槽位是否正确"
    if re.search(r"卒|兵|士|卫|仆|婢|百姓|众人|路人|侍|衙役|差役|家丁|随从|小二", n):
        return "群演：建群演卡（服饰+面部处理+人数），不要当主角立资产"
    return "确认是漏建资产还是绑定写错；两者都不改就会静默丢参考图"


# ---------------- 全剧审计（只读） ----------------

def audit(project_id):
    """全剧引用扫描。返回 dict，不写库、不阻断。

    检查四类：
      missing_slots  槽位写了文件但文件不存在
      bare_shots     正文点名角色却没有人物参考（按景别/文字载体豁免）
      crowd_gaps     群演词出现但没建卡
      link_drift     绑定表有 asset_id 但该资产 filename 变了
    """
    proj = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
    if not proj:
        raise ValueError("项目不存在")
    # 旧版把群演卡存在独立 JSON，读审计前先幂等迁移进资产表
    groupcast.migrate(project_id)
    shots = db.rows("SELECT * FROM shots WHERE project_id=? ORDER BY code", (project_id,))
    assets = db.rows("SELECT * FROM assets WHERE project_id=?", (project_id,))
    links = db.rows("SELECT * FROM shot_assets WHERE project_id=?", (project_id,))
    by_asset = {a["id"]: a for a in assets}
    by_slot = {}          # 有效绑定：shot_id 与当前镜头一致
    by_code_all = {}      # 全部绑定（含孤儿）：仅用于展示 slot_drift
    valid_shot_ids = {s["id"] for s in shots}
    orphan_codes = set()
    for ln in links:
        by_code_all.setdefault(ln.get("shot_code"), {})[ln.get("slot")] = ln
        if ln.get("shot_id") not in valid_shot_ids:
            # 历史重分镜留下「shot_code 相同但 shot_id 是旧的」孤儿绑定，
            # 它永远不会参与编译，不能算有效人物参考。
            orphan_codes.add(ln.get("shot_code") or "")
            continue
        by_slot.setdefault(ln.get("shot_code"), {})[ln.get("slot")] = ln
    names = [a.get("name") or "" for a in assets if a.get("kind") == "character"]
    gcn = gc_names(proj)
    report = {"ok": True, "project_id": project_id, "shots": len(shots),
              "missing_slots": [], "bare_shots": [], "crowd_gaps": [],
              "link_drift": [], "slot_drift": [], "orphan_links": [],
              "waived": 0, "groupcast_shots": 0}
    if orphan_codes:
        report["orphan_links"] = [{"code": c,
                                   "why": "绑定指向旧 shot_id（重分镜遗留），不会参与编译",
                                   "suggest": "跑自动绑定重建，或删除旧绑定"} for c in sorted(orphan_codes) if c]
    crowd_seen = {}
    for s in shots:
        code = s["code"]
        body = (s.get("body") or "") + " " + (s.get("dialogue") or "")
        # 1. 槽位文件存在性（有效绑定兜底）；孤儿绑定单独提示
        sl = by_slot.get(code, {})
        sl_all = by_code_all.get(code, {})
        for slot in ("ref_a", "ref_b", "ref_scene"):
            st, info = resolve_slot(proj, s, slot, sl)
            if st == "missing":
                report["missing_slots"].append({"code": code, "slot": slot,
                                                "file": info["file"],
                                                "suggest": "文件不在 ComfyUI input/output，重出图或改绑定"})
            elif st == "drift" or (st == "unbound" and slot in sl_all):
                why = info.get("suggest") or "槽位为空但绑定表有资产（重分镜遗留的孤儿绑定）"
                report["slot_drift"].append({"code": code, "slot": slot,
                                             "suggest": why})
        # 2. 绑定漂移：asset.filename 与槽位文件名不一致
        #    by_slot / by_code_all 都以 shot_code 为键，不能用 s["id"] 查（会永远查不到）。
        sl = by_slot.get(code, {})
        for slot in ("ref_a", "ref_b", "ref_scene"):
            ln = sl.get(slot)
            if not ln:
                continue
            a = by_asset.get(ln["asset_id"])
            if not a:
                report["link_drift"].append({"code": code, "slot": slot,
                                             "why": "绑定指向已删除的资产"})
                continue
            fn = (a.get("filename") or "").replace("\\", "/")
            cur = (s.get(slot) or "").replace("\\", "/")
            if fn and cur and fn != cur:
                report["link_drift"].append({"code": code, "slot": slot,
                                             "why": "资产换图后镜头槽未回填",
                                             "asset": a.get("name"), "bound": fn, "shot": cur})
        # 3. 群演词统计（含已建卡）
        hit_cards = [w for w in CROWD_WORDS if w in body and w in gcn]
        if hit_cards:
            report["groupcast_shots"] += 1
        for w in CROWD_WORDS:
            if w not in body:
                continue
            c = crowd_seen.setdefault(w, {"word": w, "shots": 0, "has_card": w in gcn})
            c["shots"] += 1
        # 4. 裸奔镜：槽位没文件、绑定表也没有人物资产，但正文点名了角色/群体
        #    注意：绑定表有资产但槽字段空算 drift（已在上面单列），不算裸奔，避免重复报 97 次。
        ok_person = any(resolve_slot(proj, s, x, sl)[0] in ("ok", "drift") for x in ("ref_a", "ref_b"))
        bare = not ok_person and not hit_cards
        if bare and (s.get("body") or s.get("dialogue") or ""):
            is_close = any(w in body for w in SIZE_CLOSE) and not any(w in body for w in SIZE_FAR)
            named = [n for n in names if n and n in body]
            crowd_hit = [w for w in CROWD_WORDS if w in body]
            is_far = any(w in body for w in SIZE_FAR)
            if named:
                if _named_only_as_text(body, named):
                    report["waived"] += 1
                elif is_far and (crowd_hit or any(w in body for w in COLLECTIVE)):
                    report["waived"] += 1
                else:
                    report["bare_shots"].append({"code": code, "named": named[:4],
                                                 "why": "正文写了 %s 却没有人物参考图" % "、".join(named),
                                                 "frag": (s.get("body") or "")[:60]})
            elif crowd_hit:
                report["bare_shots"].append({"code": code, "crowd": crowd_hit[:4],
                                             "why": "有群体「%s」但没有人物参考，也没群演卡" % "、".join(crowd_hit[:3]),
                                             "frag": (s.get("body") or "")[:60]})
            elif not is_close:
                report["waived"] += 1  # 大景别空镜，只提示不强拦
            else:
                report["waived"] += 1
    for w, c in crowd_seen.items():
        if not c["has_card"]:
            report["crowd_gaps"].append({"word": w, "shots": c["shots"],
                                         "suggest": "建群演卡：服饰/面部处理/人数，避免每次随机脸"})
    report["counts"] = {k: len(v) for k, v in report.items() if isinstance(v, list)}
    return report


def summary(project_id):
    """给顶栏/卡片用的一行摘要。"""
    r = audit(project_id)
    c = r["counts"]
    return {"ok": True, "shots": r["shots"], "issues": sum(c.values()),
            "missing": c.get("missing_slots", 0), "bare": c.get("bare_shots", 0),
            "crowd": c.get("crowd_gaps", 0), "drift": c.get("link_drift", 0),
            "waived": r["waived"]}
