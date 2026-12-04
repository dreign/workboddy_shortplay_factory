"""时代 / 时空锁定：给每个项目一份默认基准，每集可单独覆盖。

为什么按集覆盖：一部剧常见「当代主线 + 回忆里的抗战年代」，项目级一刀切会把
回忆镜也锁成当代（或反过来把主线锁成民国）。剧集级覆盖让 E01 是 1980 年代鲁南
乡村、E13 的宴会厅是当代县城，各自带自己的时代/空间锚。

配置存 settings：
  era_lock:<project_id>              项目默认
  era_lock:<project_id>:ep:<no>      剧集覆盖（没有则继承项目默认）

一份 JSON 同时供：
  - 中文首帧提示词（prefix_zh）
  - H3 视频提示词的英文时代锚（prefix_en）
  - 镜头板「时代越界」徽章（hits：禁词命中，ban_skip 先剔除）

字段：era / era_en（年代）、space / space_en（地域+季节+时段）、
must_*（必守元素）、ban_*（禁用元素）、ban_skip（豁免词）、tone（色调）。
"""
from __future__ import annotations

import json

from . import db

KEY = "era_lock:%s"
EP_KEY = "era_lock:%s:ep:%d"

# 新项目的兜底基准：默认当代，禁词表给一组常见年代错置元素。
DEFAULT = {
    "era": "当代（2020 年代）",
    "era_en": "present-day 2020s",
    "space": "",
    "space_en": "",
    "must_zh": ["当代服装与发型", "现代家居与器物", "智能手机与现代交通"],
    "must_en": ["contemporary 2020s setting", "modern clothing and interiors",
                "modern objects: smartphone, glassware, modern appliances"],
    "ban_zh": ["旗袍", "长衫", "马褂", "汉服", "发髻", "油灯", "蜡烛", "马车",
               "人力车", "留声机", "民国", "清朝", "古装", "木格窗", "太师椅",
               "铜钱", "银元", "丫鬟", "租界"],
    "ban_en": ["period costume", "hanfu", "qipao", "imperial China", "republic-era",
               "oil lamp", "wooden lattice window", "vintage sepia", "horse carriage"],
    "ban_skip": [],
    "tone": "",
}

# 一键套用的时代/时空预设（界面下拉）。只填时代与空间，禁用词用户可再改。
PRESETS = [
    {
        "id": "war_1940s",
        "label": "抗战·民国（1937–1945）鲁南乡村",
        "era": "1940 年代抗战时期的中国鲁南乡村",
        "era_en": "1940s wartime rural Shandong, China",
        "space": "山东枣庄鲁南乡村，土坯房与土院墙，秋末，清晨薄雾",
        "space_en": "rural Zaozhuang, southern Shandong; mud-brick houses, late autumn, misty morning",
        "must_zh": ["土布褂子与绑腿", "土坯墙、木格窗、煤油灯", "独轮车与柴垛"],
        "must_en": ["coarse cotton jackets and puttees",
                    "mud-brick walls, wooden lattice windows, kerosene lamp",
                    "wooden wheelbarrow and firewood stacks"],
        "ban_zh": ["智能手机", "塑料制品", "铝合金门窗", "现代汽车", "LED 灯", "西装"],
        "ban_en": ["smartphone", "plastic furniture", "aluminium window",
                   "modern car", "LED lighting", "business suit"],
        "tone": "低饱和土黄与灰绿，颗粒感，自然光",
    },
    {
        "id": "rural_1980s",
        "label": "改革开放初期（1980s）北方农村",
        "era": "1980 年代中国北方农村",
        "era_en": "1980s rural northern China",
        "space": "山东枣庄鲁南乡村，土院墙与红砖房，秋末，白天自然光",
        "space_en": "rural Zaozhuang, southern Shandong; mud walls and red-brick houses, late autumn, daylight",
        "must_zh": ["蓝灰中山装与的确良衬衫", "搪瓷缸、暖水瓶、二八自行车", "土炕与木柜"],
        "must_en": ["blue-grey Mao suits and polyester shirts",
                    "enamel mugs, thermos flask, old bicycles",
                    "brick bed and wooden cupboards"],
        "ban_zh": ["智能手机", "笔记本电脑", "高铁", "外卖", "LED 大屏", "共享单车"],
        "ban_en": ["smartphone", "laptop", "high-speed rail", "food delivery", "LED billboard"],
        "tone": "偏暖的胶片色，柔和高光，轻微颗粒",
    },
    {
        "id": "county_1990s",
        "label": "九十年代县城",
        "era": "1990 年代中国北方县城",
        "era_en": "1990s small-town northern China",
        "space": "县城老街与国营饭店，夏末，午后",
        "space_en": "old county-town street and state-run restaurant, late summer afternoon",
        "must_zh": ["夹克与喇叭裤", "白瓷杯、玻璃汽水瓶", "桑塔纳与自行车"],
        "must_en": ["jackets and flared trousers", "white porcelain cups, glass soda bottles",
                    "early sedans and bicycles"],
        "ban_zh": ["智能手机", "全面屏", "外卖", "网约车", "LED 灯箱"],
        "ban_en": ["smartphone", "bezel-less screen", "food delivery app",
                   "ride-hailing", "LED light box"],
        "tone": "偏黄的暖调，柔焦，轻微褪色",
    },
    {
        "id": "present_day",
        "label": "当代都市（2020s）",
        "era": "当代（2020 年代）中国城市",
        "era_en": "present-day 2020s urban China",
        "space": "现代住宅与写字楼，室内冷白光",
        "space_en": "modern apartment and office interiors, cool white light",
        "must_zh": ["当代服装与发型", "现代家居与器物", "智能手机与现代交通"],
        "must_en": ["contemporary clothing", "modern interiors and objects",
                    "smartphone and modern transport"],
        "ban_zh": ["旗袍", "长衫", "马褂", "汉服", "发髻", "油灯", "蜡烛", "马车",
                   "人力车", "留声机"],
        "ban_en": ["period costume", "hanfu", "qipao", "oil lamp",
                   "horse carriage", "gramophone"],
        "tone": "干净通透，轻冷调，浅景深",
    },
    {
        "id": "ancient",
        "label": "古装 / 架空王朝",
        "era": "中国古代架空王朝",
        "era_en": "fictional ancient Chinese dynasty",
        "space": "木构宅院与青石街道，春日，晨光",
        "space_en": "timber courtyard house and stone-paved street, spring morning",
        "must_zh": ["交领长袍与束发", "木构梁柱、纸窗、油灯", "青瓷与漆器"],
        "must_en": ["cross-collar robes and tied hair", "timber beams, paper windows, oil lamps",
                    "celadon and lacquerware"],
        "ban_zh": ["智能手机", "电灯", "塑料", "拉链", "牛仔裤", "运动鞋"],
        "ban_en": ["smartphone", "electric light", "plastic", "zipper", "jeans", "sneakers"],
        "tone": "低饱和青绿与暖木色，柔光",
    },
]


def _read(key):
    row = db.one("SELECT value FROM settings WHERE key=?", (key,))
    if not row:
        return None
    try:
        d = json.loads(row["value"])
        return d if isinstance(d, dict) else None
    except Exception:
        return None


def _ep_key(project_id, episode_no):
    try:
        return EP_KEY % (project_id, int(episode_no))
    except (TypeError, ValueError):
        return None


def load(project_id, episode_no=None):
    """读锁定：有剧集覆盖用剧集，否则继承项目默认；都没配返回 None。"""
    if episode_no:
        key = _ep_key(project_id, episode_no)
        ep = _read(key) if key else None
        if ep:
            return ep
    return _read(KEY % project_id)


def resolved(project_id, episode_no=None):
    """返回 (锁, 来源)：source = episode / project / None，界面用来标「继承」。"""
    if episode_no:
        key = _ep_key(project_id, episode_no)
        ep = _read(key) if key else None
        if ep:
            return ep, "episode"
    base = _read(KEY % project_id)
    return (base, "project") if base else (None, None)


def _clean(data):
    if not isinstance(data, dict):
        raise ValueError("锁定配置必须是一个 JSON 对象")
    for key in ("era", "era_en", "space", "space_en", "tone"):
        if key in data and not isinstance(data[key], str):
            raise ValueError("%s 必须是字符串" % key)
    for key in ("must_zh", "ban_zh", "ban_en", "must_en", "ban_skip", "ban_audit"):
        if key in data and (not isinstance(data[key], list)
                            or not all(isinstance(x, str) for x in data[key])):
            raise ValueError("%s 必须是字符串数组" % key)
    return data


def save(project_id, data, episode_no=None):
    data = _clean(data)
    key = (_ep_key(project_id, episode_no) if episode_no else None) or (KEY % project_id)
    db.execute("INSERT INTO settings(key,value) VALUES(?,?) "
               "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
               (key, json.dumps(data, ensure_ascii=False)))
    return data


def clear(project_id, episode_no=None):
    key = (_ep_key(project_id, episode_no) if episode_no else None) or (KEY % project_id)
    db.execute("DELETE FROM settings WHERE key=?", (key,))


def prefix_zh(project_id, episode_no=None):
    """拼在首帧提示词最前，压过正文里任何年代暗示。"""
    L = load(project_id, episode_no)
    if not L:
        return ""
    era = (L.get("era") or "").strip()
    space = (L.get("space") or "").strip()
    must = "、".join((L.get("must_zh") or [])[:4])
    ban = "、".join((L.get("ban_zh") or [])[:14])
    head = "【时代锁定】%s。" % era if era else "【时代锁定】"
    if space:
        head += "时空坐标：%s。" % space
    if must:
        head += "画面必须是该时代与该地点的实景，器物用：%s。" % must
    if ban:
        head += "严禁出现%s等任何年代错置元素（服装、发式、家具、窗格、灯具、餐具都要贴合设定）。" % ban
    tone = (L.get("tone") or "").strip()
    if tone:
        head += "色调%s。" % tone
    return head


def prefix_en(project_id, episode_no=None):
    """给 H3 视频提示词的英文时代锚，与中文锁定同源。"""
    L = load(project_id, episode_no)
    if not L:
        return ""
    era = (L.get("era_en") or "").strip()
    space = (L.get("space_en") or L.get("space") or "").strip()
    must = "; ".join((L.get("must_en") or [])[:3])
    where = ("Set in %s" % era) if era else "Set in a specific era"
    if space:
        where += ", %s" % space
    where += "."
    if must:
        where += " %s." % must
    where += (" Everything on screen — clothing, hair, interiors, objects and lighting —"
              " belongs to this era and place. Never period costume, hanfu, qipao,"
              " imperial furniture, oil lamp or any out-of-era artifact.")
    return where.strip()


def hits(project_id, text, episode_no=None):
    """越界词：ban_skip 先剔掉再判——「老爷子」这类当代口语不能误伤。

    只查 ban_zh（会进提示词的那份），历史行为不变。
    """
    L = load(project_id, episode_no)
    if not L or not text:
        return []
    body = text
    for w in (L.get("ban_skip") or []):
        if w:
            body = body.replace(w, "")
    return [w for w in (L.get("ban_zh") or []) if w and w in body]


def audit_hits(project_id, text, episode_no=None):
    """年代穿帮审计专用：ban_zh + ban_audit 一起查。

    为什么要分两份：`ban_zh` 会被拼进首帧/视频提示词（「严禁出现智能手机、微信……」），
    把「微信」「手机」这类词写进提示词反而等于让 H3 去画它——禁止项对扩散模型几乎无效。
    所以穿帮词表只用于**事后审计**（`ban_audit`），提示词里只保留器物层面的 ban_zh。
    """
    L = load(project_id, episode_no)
    if not L or not text:
        return []
    body = text
    for w in (L.get("ban_skip") or []):
        if w:
            body = body.replace(w, "")
    words = list(L.get("ban_zh") or []) + list(L.get("ban_audit") or [])
    out = []
    for w in words:
        if w and w in body and w not in out:
            out.append(w)
    return out


def summary(project_id, episode_no=None):
    """镜头板顶部用的一行配置摘要。"""
    L, src = resolved(project_id, episode_no)
    if not L:
        return {"enabled": False, "era": "", "ban": 0, "source": None}
    return {
        "enabled": True,
        "era": (L.get("era") or "").strip(),
        "space": (L.get("space") or "").strip(),
        "must": len(L.get("must_zh") or []),
        "ban": len(L.get("ban_zh") or []),
        "skip": len(L.get("ban_skip") or []),
        "source": src,
    }


def episodes(project_id):
    """每集的锁定状态：有覆盖的列自己的时代，没有的标「继承」。

    一次 LIKE 查询拿全项目的锁（24 集就是 24 次点查太浪费），
    再和 episodes 表按集号对齐。
    """
    base_key = KEY % project_id
    prefix = base_key + ":ep:"
    store = {}
    for row in db.rows("SELECT key,value FROM settings WHERE key=? OR key LIKE ?",
                       (base_key, prefix + "%")):
        try:
            d = json.loads(row["value"])
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        if row["key"] == base_key:
            store[0] = d
        else:
            try:
                store[int(row["key"][len(prefix):])] = d
            except ValueError:
                continue
    base = store.get(0)
    out = []
    for r in db.rows("SELECT no,title FROM episodes WHERE project_id=? ORDER BY no", (project_id,)):
        no = int(r["no"])
        ep = store.get(no)
        cur = ep or base
        out.append({
            "no": no, "title": r["title"] or "",
            "override": bool(ep),
            "era": (cur or {}).get("era") or "",
            "space": (cur or {}).get("space") or "",
            "enabled": bool(cur),
        })
    return out


def presets():
    return PRESETS
