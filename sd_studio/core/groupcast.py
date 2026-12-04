"""群演卡（资产化）：把"每次随机脸"的群众角色登记成项目级资产。

设计取舍
--------
豆包短剧工厂把群演卡放在独立的 群演.json；本系统已有统一的 assets 资产表，
所以群演卡直接作为一类资产落库（kind="crowd"），**零 schema 改动**：
  - name    群演词/卡名（如「守卒」）
  - alias   别名，逗号分隔（如「甲士,兵士」），复用已有 alias 列
  - summary 服饰/身份（look）与补充（note），人类可读
  - tags    JSON：{"look","face","count","note","eps":[...],"aliases":[...]}
  - code    固定前缀 gc_ + 名字，保证 upsert 幂等
  - role    固定 "crowd"

关键边界（与"群演不占参考图槽"的产品口径一致）：
  - 群演**不生成锚图**：assets/images 批量与单张 generate 都要排除 kind=crowd；
  - 群演**不参与 binder 自动绑定**（binder 只认 character/scene/prop，天然排除）；
  - 群演**编译成文字约束**：groupcast.lines() 产出一句进首帧/视频提示词，
    不占 <image1..N> 槽位，避免"多人脸参考 → 多重曝光"。

兼容：老版本把卡存在 data/projects/<项目名>/群演.json，首次读取时自动
migrate() 进资产表，之后以资产表为唯一事实来源；JSON 保留不删，作追溯。
"""
from __future__ import annotations

import json
import os
import re
import time

from . import config, db

KIND = "crowd"
PREFIX = "gc_"
NOTE = ("群演卡：不进参考图、不生成锚图，编译成文字约束。"
        "look=服饰，face=面部处理，count=默认人数，note=补充（身份/器物），eps=出现集")

# 常见群演词（与 refcheck.CROWD_WORDS 同源，作为建档时的默认提示）
COMMON = ("守卒", "甲士", "衙役", "差役", "百姓", "众人", "路人", "侍从", "侍女", "婢女",
          "家丁", "随从", "兵士", "亲卫", "宫人", "太监", "宫女", "伙计", "小二", "宾客",
          "考生", "举子", "囚犯", "乞儿", "流民", "商贩", "护卫", "轿夫", "马夫",
          "围观者", "人群", "众官", "群臣")


def _json_path(project):
    name = (project.get("name") or project.get("id") or "default") if isinstance(project, dict) else str(project)
    safe = re.sub(r'[\\/:*?"<>|]', "_", str(name)).strip() or "default"
    return os.path.join(config.DATA, "projects", safe, "群演.json")


def _decode(a):
    """资产行 → 卡 dict。tags 里是 JSON，summary 是兼容旧数据的可读文本。"""
    raw = a.get("tags") or ""
    try:
        d = json.loads(raw) if raw.strip().startswith("{") else {}
    except Exception:
        d = {}
    aliases = [x.strip() for x in (a.get("alias") or "").split(",") if x.strip()]
    if d.get("aliases"):
        aliases = list(dict.fromkeys(aliases + [str(x).strip() for x in d["aliases"] if str(x).strip()]))
    return {
        "name": a.get("name") or "",
        "asset_id": a.get("id"),
        "look": d.get("look") or a.get("summary") or "",
        "face": d.get("face") or "",
        "count": d.get("count") or 0,
        "note": d.get("note") or "",
        "eps": d.get("eps") or [],
        "aliases": aliases,
        "at": a.get("updated_at") or a.get("created_at") or "",
    }


def cards(project_id):
    """列出项目全部群演卡（按名字）。"""
    rows = db.rows("SELECT * FROM assets WHERE project_id=? AND kind=? ORDER BY sort,name",
                   (project_id, KIND))
    return [_decode(a) for a in rows]


def names(project_id):
    """卡名 + 全部别名，用于 refcheck 判定「有没有建档」。"""
    out = set()
    for c in cards(project_id):
        if c["name"]:
            out.add(c["name"])
        out.update(c["aliases"])
    return out


def get_card(project_id, name):
    name = str(name or "").strip()
    if not name:
        return None
    for c in cards(project_id):
        if name == c["name"] or name in c["aliases"]:
            return c
    return None


def lines(project_id, hit_names):
    """命中的群演词 → 去重后的画面约束句（给首帧/视频提示词用）。

    同一张卡被多个别名命中只出一次；不占参考图槽，只做文字锚。
    """
    out, seen = [], set()
    for nm in hit_names or []:
        c = get_card(project_id, nm)
        if not c or c["name"] in seen:
            continue
        seen.add(c["name"])
        bits = []
        if c["look"]:
            bits.append(str(c["look"]).strip("。 "))
        if c["note"]:
            bits.append(str(c["note"]).strip("。 "))
        if c["face"]:
            bits.append("面部处理：" + str(c["face"]).strip("。 "))
        if c["count"]:
            bits.append("%s 人左右" % c["count"])
        if bits:
            out.append("群演「%s」：%s" % (c["name"], "，".join(bits)))
    return out


def upsert(project_id, name, **kw):
    """新建/更新一张群演卡。返回卡 dict。"""
    name = str(name or "").strip()
    if not name:
        raise ValueError("群演卡名字不能为空")
    old = get_card(project_id, name)
    key = old["name"] if old else name
    c = dict(old or {"name": key, "look": "", "face": "", "count": 0,
                      "note": "", "eps": [], "aliases": []})
    for k in ("look", "face", "note"):
        if k in kw and kw[k] is not None:
            c[k] = str(kw[k]).strip()
    if "count" in kw and kw["count"] is not None:
        try:
            c["count"] = int(kw["count"])
        except Exception:
            c["count"] = 0
    for k in ("eps", "aliases"):
        if k in kw and kw[k] is not None:
            v = kw[k]
            c[k] = [str(x).strip() for x in (v if isinstance(v, list) else re.split(r"[,，、\s]", str(v))) if str(x).strip()]
    payload = {k: c.get(k) for k in ("look", "face", "note", "count", "eps", "aliases")}
    a = db.upsert_asset(project_id, {
        "role": KIND, "kind": KIND, "name": key,
        "code": PREFIX + key,
        "summary": c["look"] or c["note"] or "",
        "tags": json.dumps(payload, ensure_ascii=False),
        "alias": ",".join(c["aliases"]),
        "filename": "", "sha256": "",
        "sort": 900,
    })
    # upsert_asset 不写 alias 列（迁移列），单独补一次
    db.execute("UPDATE assets SET alias=?,updated_at=? WHERE id=?",
               (",".join(c["aliases"]), db.now(), a["id"]))
    return get_card(project_id, key)


def delete(project_id, name):
    c = get_card(project_id, name)
    if not c:
        return False
    db.execute("DELETE FROM assets WHERE id=? AND project_id=? AND kind=?",
               (c["asset_id"], project_id, KIND))
    return True


def migrate(project_id):
    """把旧 群演.json 导入资产表（幂等）。返回导入卡数。"""
    p = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
    if not p:
        return 0
    fp = _json_path(p)
    if not os.path.isfile(fp):
        return 0
    try:
        with open(fp, encoding="utf-8") as f:
            d = json.load(f)
    except Exception:
        return 0
    n = 0
    for nm, c in (d.get("cards") or {}).items():
        if get_card(project_id, nm):
            continue
        upsert(project_id, nm, look=c.get("look"), face=c.get("face"),
               count=c.get("count"), note=c.get("note"),
               eps=c.get("eps"), aliases=c.get("aliases"))
        n += 1
    return n


def audit(project_id, crowd_words=None):
    """群演资产体检（只读）：已建档、常见词缺口、每卡命中镜数。"""
    words = crowd_words or COMMON
    cs = cards(project_id)
    have = names(project_id)
    shots = db.rows("SELECT code,body,dialogue FROM shots WHERE project_id=?", (project_id,))
    gaps, hits = [], {}
    for w in words:
        if w in have:
            continue
        n = sum(1 for s in shots if w in ((s.get("body") or "") + " " + (s.get("dialogue") or "")))
        if n:
            gaps.append({"word": w, "shots": n,
                         "suggest": "在资产库 → 群演里建卡：服饰/面部处理/人数，避免每次随机脸"})
    for c in cs:
        keys = [c["name"]] + c["aliases"]
        hits[c["name"]] = sum(1 for s in shots
                              if any(k and k in ((s.get("body") or "") + " " + (s.get("dialogue") or ""))
                                     for k in keys))
    return {"ok": True, "project_id": project_id, "cards": cs, "card_count": len(cs),
            "gaps": gaps, "hits": hits, "note": NOTE}
