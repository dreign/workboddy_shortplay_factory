"""素材 ↔ 分镜自动绑定，以及人工覆盖。

背景：《铁道遗忠》的 269 条绑定原本长在 `tools/import_tiedao.py` 里——那是导入脚本的一次性逻辑，
换一个项目、改一句台词都不会重新算。这个模块把同一套推断抽成常驻能力，并解决三件事：

1. **自动**：按镜头文本（body + dialogue）与场景头推断人物/环境/道具，写进 `shot_assets`；
2. **可改**：人工指定的槽带 `source='manual'` + `shots.ref_locked` 位掩码，自动绑定永不覆盖；
   人工也可以"清空并锁住"，避免下次自动又填回来；
3. **可重生成**：改完绑定直接重跑预览/生产即可（编译器每次都读最新的 shots.ref_*）；
   素材重新出图后，`refill_asset()` 会把新文件名回填到所有绑定过它的镜头。

优先级（高 → 低）：人工锁定 > 人工绑定 > 自动绑定 > 空。
"""
from __future__ import annotations

import re

from . import db

SLOTS = ("ref_a", "ref_b", "ref_scene")
LOCK_BIT = {"ref_a": 1, "ref_b": 2, "ref_scene": 4}
SLOT_NAME = {"ref_a": "槽 A", "ref_b": "槽 B", "ref_scene": "场景槽", "": "仅登记"}

# 场景头 "日｜内｜李家客厅" 的分隔符；也用来切别名
SPLIT_RE = re.compile(r"[｜|/／、,，;；\s]+")
ALIAS_RE = re.compile(r"[|｜,，、/／;；]+")
# 说话人：别名 + 冒号；中间允许空格/括号注释
_PAREN_RE = re.compile(r"[（(][^）)]*[）)]")
# 代词镜头：正文没有名字时，主角沿用同场上一镜
PRONOUNS = ("她", "他", "她们", "他们")


def _txt(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def aliases(asset):
    """素材可以被怎么称呼：正式名 + alias 字段（"魏清禾|清禾"）。"""
    out = []
    name = _txt(asset.get("name"))
    if name:
        out.append(name)
    for part in ALIAS_RE.split(_txt(asset.get("alias"))):
        part = part.strip()
        if len(part) >= 2 and part not in out:
            out.append(part)
    return out


def _speaker_pos(text, alias):
    """别名后面紧跟冒号 → 这是说话人，返回位置；不是说话人返回 -1。"""
    for m in re.finditer(re.escape(alias) + r"\s*[：:]", text):
        return m.start()
    return -1


def characters_in(text, char_assets):
    """按"先说话人、再出场顺序"排出的在场人物。

    排序很重要：槽 A 给说话人（短剧里 A 槽是主参考），其余按首次被提到的位置排。
    同一个人被 name 与 alias 同时命中也只算一次。
    """
    text = _txt(text)
    hits = []
    for a in char_assets:
        best = None
        for al in aliases(a):
            pos = _speaker_pos(text, al)
            if pos >= 0:
                best = (0, pos)
                break
        if best is None:
            for al in aliases(a):
                pos = text.find(al)
                if pos >= 0:
                    best = (1, pos)
                    break
        if best is not None:
            hits.append((best[0], best[1], a))
    hits.sort(key=lambda x: (x[0], x[1], x[2].get("sort") or 0))
    return [a for _k, _p, a in hits]


def scene_of(shot, scene_assets):
    """从场景头（"日｜内｜李家客厅"）或正文里认出环境。

    打分而不是硬匹配：场景头里地点通常是最长的一段，但也常有"院子/院门口"这种半截写法，
    所以完全相等 3 分、互相包含 2 分、正文提到 1 分；打平按 sort 取前面的。
    """
    header = _txt(shot.get("scene"))
    body = _txt(shot.get("body")) + " " + _txt(shot.get("dialogue"))
    tokens = [t for t in SPLIT_RE.split(header) if len(t) >= 2]
    best, best_score = None, 0
    for a in scene_assets:
        score = 0
        for al in aliases(a):
            if any(t == al for t in tokens):
                score = max(score, 3)
            elif any(al in t for t in tokens) or any(t in al for t in tokens):
                score = max(score, 2)
            elif al in body:
                score = max(score, 1)
        if score > best_score:
            best, best_score = a, score
    return best


def props_in(text, prop_assets):
    """道具只做资源归属（slot=''），不占参考槽：槽只有 3 个，人物和场景优先。"""
    text = _txt(text)
    out = []
    for a in prop_assets:
        if any(al in text for al in aliases(a)):
            out.append(a)
    return out


def plan_of(shot, assets):
    """一个镜头的理想绑定：{'ref_a': asset, 'ref_b': asset, 'ref_scene': asset} + props。"""
    chars = [a for a in assets if (a.get("kind") or "") == "character"]
    scenes = [a for a in assets if (a.get("kind") or "") == "scene"]
    props = [a for a in assets if (a.get("kind") or "") == "prop"]
    text = _txt(shot.get("body")) + " " + _txt(shot.get("dialogue"))
    want = {}
    if text:
        found = characters_in(text, chars)
        if found:
            want["ref_a"] = found[0]
            if len(found) >= 2:
                want["ref_b"] = found[1]
    scn = scene_of(shot, scenes) if (shot.get("scene") or text) else None
    if scn:
        want["ref_scene"] = scn
    want["props"] = props_in(text, props) if text else []
    return want


def _slot_rank(slot):
    return {"ref_a": 0, "ref_b": 1, "": 2, "ref_scene": 3}.get(slot or "", 9)


def registered_pool(own_links, assets):
    """镜头已挂钩的素材，按"原本占 A 槽的优先"排。

    正文认不出来时用它兜底（空镜、还没写正文、或者导入时已经人工挂过）。
    """
    by_id = {a["id"]: a for a in assets}
    seen, pool = set(), []
    for ln in sorted(own_links, key=lambda x: (_slot_rank(x.get("slot")),
                                               by_id.get(x["asset_id"], {}).get("sort") or 0)):
        a = by_id.get(ln["asset_id"])
        if not a or a["id"] in seen or not _fn(a):
            continue
        seen.add(a["id"])
        pool.append(a)
    return pool


# ---------------- 写库 ----------------


def _fn(asset):
    return (asset.get("filename") or "").replace("\\", "/")


def _set_ref(shot_id, slot, filename):
    db.execute(f"UPDATE shots SET {slot}=?, updated_at=? WHERE id=?",
               (filename or "", db.now(), shot_id))


def _unlink(shot_id, slot, asset_id=None):
    if asset_id:
        db.execute("DELETE FROM shot_assets WHERE shot_id=? AND slot=? AND asset_id=?",
                   (shot_id, slot, asset_id))
    else:
        db.execute("DELETE FROM shot_assets WHERE shot_id=? AND slot=?", (shot_id, slot))


def _link(shot, asset, slot):
    return db.bind_asset(shot["id"], asset["id"], slot, source="auto")


def auto_bind(project_id, shot_codes=None, episode_no=None, fill_single=True,
              overwrite=True):
    """按剧本推断并写入绑定。默认"同步"：跟着正文改动更新自己写过的槽。

    overwrite=False 时退化成老的 autofill 行为（只填空槽，不清旧值）——
    保留这个开关是因为批量导入时希望"只补不删"。
    """
    project = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
    if not project:
        raise ValueError("项目不存在")

    sql = "SELECT * FROM shots WHERE project_id=?"
    params = [project_id]
    if shot_codes:
        sql += " AND code IN (%s)" % ",".join("?" * len(shot_codes))
        params += list(shot_codes)
    if episode_no:
        sql += " AND episode_no=?"
        params.append(int(episode_no))
    shots = db.rows(sql + " ORDER BY code", tuple(params))
    if not shots:
        return {"ok": True, "shots": 0, "filled_shots": 0, "changed_shots": 0,
                "slots": {k: 0 for k in SLOTS}, "props": 0, "cleared": 0,
                "locked": 0, "manual": 0, "duplicated_b": 0,
                "remaining_no_ref_a": 0, "remaining": [], "missing": []}

    assets = db.rows("SELECT * FROM assets WHERE project_id=?", (project_id,))
    by_file = {_fn(a): a for a in assets if _fn(a)}
    links = db.rows(
        "SELECT * FROM shot_assets WHERE project_id=?", (project_id,))
    by_shot = {}
    for ln in links:
        by_shot.setdefault(ln["shot_id"], []).append(ln)

    stats = {
        "ok": True, "shots": len(shots), "filled_shots": 0, "changed_shots": 0,
        "slots": {k: 0 for k in SLOTS}, "props": 0, "cleared": 0,
        "locked": 0, "manual": 0, "duplicated_b": 0, "adopted": 0, "inherited": 0,
        "remaining_no_ref_a": 0, "remaining": [], "missing": [],
    }

    # 第一遍：认领历史值。槽里有路径但没有绑定记录（老 autofill 直接写字段），
    # 补一条自动绑定，否则它会被当成"无绑定"清掉，或者永远冻在那里不跟随剧本。
    adopted = 0
    for shot in shots:
        own = by_shot.get(shot["id"], [])
        for slot in SLOTS:
            if any((ln.get("slot") or "") == slot for ln in own):
                continue
            fn = (shot.get(slot) or "").replace("\\", "/")
            owner = by_file.get(fn) if fn else None
            if owner and _link(shot, owner, slot):
                adopted += 1
    if adopted:
        stats["adopted"] = adopted
        by_shot = {}
        for ln in db.rows("SELECT * FROM shot_assets WHERE project_id=?", (project_id,)):
            by_shot.setdefault(ln["shot_id"], []).append(ln)

    prev_of = {}   # 集号+场景 → 上一个镜头的主角，处理"她/他"这种代词镜头

    for shot in shots:
        own = by_shot.get(shot["id"], [])
        want = plan_of(shot, assets)
        text = _txt(shot.get("body")) + " " + _txt(shot.get("dialogue"))
        key = (shot.get("episode_no") or 0, (shot.get("scene") or ""))
        # 正文没有可用线索（空镜、无台词、还没写正文）→ 退回已挂的素材，
        # 别把导入/人工挂好的关系当成"过期"清掉
        if not want.get("ref_a") or not want.get("ref_scene"):
            pool = registered_pool(own, assets)
            reg_chars = [a for a in pool if (a.get("kind") or "") == "character"]
            reg_scene = [a for a in pool if (a.get("kind") or "") == "scene"]
            if not want.get("ref_a") and reg_chars:
                want["ref_a"] = reg_chars[0]
                if len(reg_chars) >= 2 and not want.get("ref_b"):
                    want["ref_b"] = reg_chars[1]
            if not want.get("ref_scene") and reg_scene:
                want["ref_scene"] = reg_scene[0]
        # 代词镜头（"她低头""他没说话"）：同一集同一场景里，主角沿用上一个镜头
        if not want.get("ref_a") and any(p in text for p in PRONOUNS):
            prev = prev_of.get(key)
            if prev:
                want["ref_a"] = prev
                stats["inherited"] += 1
        # 单人镜复用 A 图补 B：H3 的参考输入要两张图，B 空着就少一路条件
        if fill_single and want.get("ref_a") and not want.get("ref_b"):
            want["ref_b"] = want["ref_a"]
        if want.get("ref_a"):
            prev_of[key] = want["ref_a"]
        locked = int(shot.get("ref_locked") or 0)
        changed = False
        # 本地镜像：本次循环里改过的槽立刻生效，不然判断"槽里有值没绑定"会读到旧值
        cur_refs = {slot: (shot.get(slot) or "") for slot in SLOTS}

        # 先把"同一个人换了槽"的旧自动绑定撤掉（A↔B 互换是改台词后最常见的情况）
        desired = {(a["id"], slot) for slot, a in want.items()
                   if slot in SLOTS and isinstance(a, dict)}
        for ln in own:
            if (ln.get("slot") or "") not in SLOTS:
                continue
            if (ln.get("source") or "auto") != "auto":
                continue
            if locked & LOCK_BIT[ln["slot"]]:
                continue
            if (ln["asset_id"], ln["slot"]) not in desired:
                db.execute("DELETE FROM shot_assets WHERE id=?", (ln["id"],))
                # 链接没了就把槽也清空：老数据里字段和链接可能对不上（字段写 A、
                # 链接挂 B），只删链接会留下一个"有路径没人认领"的僵尸值
                if cur_refs[ln["slot"]]:
                    _set_ref(shot["id"], ln["slot"], "")
                    cur_refs[ln["slot"]] = ""
                stats["cleared"] += 1
                changed = True
                own = [x for x in own if x["id"] != ln["id"]]

        for slot in SLOTS:
            target = want.get(slot)
            cur = next((ln for ln in own if (ln.get("slot") or "") == slot), None)
            if locked & LOCK_BIT[slot]:
                stats["locked"] += 1
                continue
            if cur and (cur.get("source") or "auto") == "manual":
                stats["manual"] += 1
                continue
            if not cur and cur_refs[slot].strip():
                # 前面已认领过能对上素材的历史值；走到这里说明是来历不明的图，别删
                stats["manual"] += 1
                continue

            if target is None:
                if cur and overwrite:
                    db.execute("DELETE FROM shot_assets WHERE id=?", (cur["id"],))
                    _set_ref(shot["id"], slot, "")
                    cur_refs[slot] = ""
                    stats["cleared"] += 1
                    changed = True
                continue

            filename = _fn(target)
            if cur is None or cur["asset_id"] != target["id"]:
                _link(shot, target, slot)
                stats["slots"][slot] += 1
                changed = True
            # 素材还没图时只登记绑定，不占槽：空槽有值却没图会被闸门判成"假就位"
            if filename and cur_refs[slot] != filename:
                _set_ref(shot["id"], slot, filename)
                cur_refs[slot] = filename
                changed = True

        # 道具：登记型绑定，不占参考槽
        want_props = {a["id"] for a in want.get("props") or []}
        have_props = {ln["asset_id"] for ln in own if (ln.get("slot") or "") == ""
                      and (ln.get("source") or "auto") == "auto"}
        for aid in want_props - have_props:
            a = next((x for x in assets if x["id"] == aid), None)
            if a:
                _link(shot, a, "")
                stats["props"] += 1
                changed = True
        if overwrite and text:
            # 只在正文能判读时才清理道具；空正文应当保留手工登记
            for aid in have_props - want_props:
                db.execute(
                    "DELETE FROM shot_assets WHERE shot_id=? AND asset_id=? AND slot=''",
                    (shot["id"], aid))
                stats["props"] -= 0
                changed = True

        if want.get("ref_a") is want.get("ref_b") is not None:
            stats["duplicated_b"] += 1
        if changed:
            stats["changed_shots"] += 1
            # 参考图变了 → 旧的 preview/production 不再代表这一镜
            _invalidate(shot["id"])
        if not cur_refs["ref_a"].strip():
            stats["remaining_no_ref_a"] += 1
            stats["remaining"].append(shot["code"])

    stats["filled_shots"] = stats["changed_shots"]
    stats["remaining"] = stats["remaining"][:10]
    db.audit("bind_auto", project_id,
             detail={"shots": stats["shots"], "changed": stats["changed_shots"],
                     "slots": stats["slots"], "props": stats["props"],
                     "cleared": stats["cleared"], "locked": stats["locked"],
                     "manual": stats["manual"]})
    return stats


def _invalidate(shot_id):
    """参考图变了：把已批准的预览退回"待复核"，别让人拿着旧图批准新条件。"""
    db.execute(
        "UPDATE shots SET preview_status='previewed', updated_at=? "
        "WHERE id=? AND preview_status='approved'", (db.now(), shot_id))


def refill_asset(asset_id):
    """素材换图后，把新文件名回填到所有绑定过它的镜头槽（尊重锁）。"""
    asset = db.one("SELECT * FROM assets WHERE id=?", (asset_id,))
    if not asset:
        return {"ok": False, "error": "素材不存在"}
    filename = _fn(asset)
    if not filename:
        return {"ok": False, "error": "素材还没有图"}
    links = db.rows(
        "SELECT * FROM shot_assets WHERE asset_id=? AND slot<>''", (asset_id,))
    filled, skipped = [], []
    for ln in links:
        slot = ln.get("slot") or ""
        if slot not in SLOTS:
            continue
        shot = db.one("SELECT * FROM shots WHERE id=?", (ln["shot_id"],))
        if not shot:
            continue
        if int(shot.get("ref_locked") or 0) & LOCK_BIT[slot]:
            skipped.append(shot["code"])
            continue
        if (shot.get(slot) or "") != filename:
            _set_ref(shot["id"], slot, filename)
            _invalidate(shot["id"])
            filled.append(shot["code"])
    if filled:
        db.audit("bind_refill", asset["project_id"],
                 detail={"asset": asset.get("name"), "slots": filled[:20],
                         "count": len(filled)})
    return {"ok": True, "asset": asset.get("name"), "file": filename,
            "filled": len(filled), "shots": filled[:20], "skipped_locked": len(skipped)}


# ---------------- 人工覆盖 ----------------


def bind_manual(shot_id, asset_id, slot=""):
    """人工绑定：写 source='manual' 并锁住该槽，自动绑定从此不再碰它。"""
    shot = db.one("SELECT * FROM shots WHERE id=?", (shot_id,))
    asset = db.one("SELECT * FROM assets WHERE id=?", (asset_id,))
    if not shot or not asset:
        raise ValueError("镜头或素材不存在")
    link = db.bind_asset(shot_id, asset_id, slot or "", source="manual")
    if slot in SLOTS:
        if not _fn(asset):
            # 没有图也要能绑，但槽位先清空，等出图后由 refill_asset 补
            _set_ref(shot_id, slot, "")
        db.execute(
            f"UPDATE shots SET ref_locked=COALESCE(ref_locked,0)|?, updated_at=? WHERE id=?",
            (LOCK_BIT[slot], db.now(), shot_id))
    db.audit("shot_asset_bind", shot["project_id"],
             detail={"shot": shot["code"], "asset": asset.get("name"),
                     "slot": slot, "source": "manual"})
    return {"ok": True, "link": link,
            "shot": db.one("SELECT * FROM shots WHERE id=?", (shot_id,))}


def clear_slot(shot_id, slot):
    """人工清空该槽并锁住：清空是明确意图，自动绑定不该马上填回来。"""
    shot = db.one("SELECT * FROM shots WHERE id=?", (shot_id,))
    if not shot:
        raise ValueError("镜头不存在")
    if slot not in SLOTS:
        raise ValueError("只能清空参考槽")
    _unlink(shot_id, slot)
    _set_ref(shot_id, slot, "")
    db.execute(
        f"UPDATE shots SET ref_locked=COALESCE(ref_locked,0)|?, updated_at=? WHERE id=?",
        (LOCK_BIT[slot], db.now(), shot_id))
    db.audit("shot_ref_clear", shot["project_id"],
             detail={"shot": shot["code"], "slot": slot})
    return {"ok": True, "shot": db.one("SELECT * FROM shots WHERE id=?", (shot_id,))}


def unlock(shot_id, slot=None):
    """解除人工锁（槽级或整镜），之后可重新自动绑定。"""
    shot = db.one("SELECT * FROM shots WHERE id=?", (shot_id,))
    if not shot:
        raise ValueError("镜头不存在")
    mask = 0
    for s, bit in LOCK_BIT.items():
        if slot in (None, "", s):
            mask |= bit
            # 解锁 = 把这个槽交还给自动绑定，否则它还是 source='manual'，照样不会被覆盖
            db.execute("UPDATE shot_assets SET source='auto' WHERE shot_id=? AND slot=?",
                       (shot_id, s))
    db.execute("UPDATE shots SET ref_locked=COALESCE(ref_locked,0)&~?, updated_at=? WHERE id=?",
               (mask, db.now(), shot_id))
    db.audit("shot_ref_unlock", shot["project_id"],
             detail={"shot": shot["code"], "slot": slot or "all"})
    return {"ok": True, "shot": db.one("SELECT * FROM shots WHERE id=?", (shot_id,))}


def rebind_shot(shot_id):
    """单镜重新自动绑定（先解锁再算）。"""
    shot = db.one("SELECT * FROM shots WHERE id=?", (shot_id,))
    if not shot:
        raise ValueError("镜头不存在")
    unlock(shot_id)
    return auto_bind(shot["project_id"], shot_codes=[shot["code"]])


def locks_of(shot):
    """给界面用的：这一镜哪些槽是人工锁定的。"""
    mask = int(shot.get("ref_locked") or 0)
    return [s for s in SLOTS if mask & LOCK_BIT[s]]
