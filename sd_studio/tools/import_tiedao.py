"""把《铁道遗忠》投产版剧本解析为 sd_studio 镜头结构并导入数据库。

用法：
    python tools/import_tiedao.py --parse   # 只解析，产出 shots.json 供复核
    python tools/import_tiedao.py --import  # 解析后写入 studio.db（建项目+资产+镜头）

拆镜规则（适配 H3 单镜 4-6 秒生成）：
- 每句「角色台词」= 一个镜头的锚点；台词自带动作括号的并入画面描述。
- 台词前累积的画面段（【...】/叙述行）作为该镜 body；无累积则用动作描写。
- 【钩子字幕】并入该集最后一镜的 soundscape 备注，不单独成镜。
- seconds 按「台词字数 / 语速」与「动作描述字数 / 视觉负荷」取较大值估算，
  夹在 H3 本机甜点 5–10s（core/shotduration.estimate）；不再按集时长均分——
  均分会把 4 镜的集写成 30s/镜，H3 根本生成不了那么长的单镜。
- 不调用 ComfyUI、不生成、不占 GPU；只做文档与数据库导入。
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import db, shotduration  # noqa: E402

DOC = os.path.join(ROOT, "data", "projects", "铁道遗忠", "剧本_投产版.md")
OUT = os.path.join(ROOT, "data", "projects", "铁道遗忠", "shots.json")

EP_RE = re.compile(r"^## 第(\d+)集｜时长：(\d+)分(\d+)秒｜([^｜]+)｜([^｜]+)｜(.+)$")

# 已知说话人（含群演），用于可靠识别台词行
SPEAKERS = [
    "魏清禾", "魏建国", "魏晓燕", "魏二根", "李宏远", "张桂兰", "李富贵",
    "老支书", "刘老师", "村干部", "讲解员", "老根", "魏老根", "老人",
    "清禾", "宏远", "晓燕", "建国", "二叔", "支书",
]
# 投屏/叠加文字前缀，不是人物台词
NON_DIALOGUE = ("微信文字", "钩子字幕", "画面定格", "字幕", "特写")
SPEAKER_ALT = "|".join(sorted(SPEAKERS, key=len, reverse=True))
# 台词行三种写法都覆盖：
#   ① 角色（动作）：台词
#   ② 角色+动作描述……：台词（如"李宏远掀开被子上床，淡淡看向清禾：我妈的话…"）
#   ③ 描述……，角色：台词
DIALOGUE_HEAD = re.compile(rf"^({SPEAKER_ALT})(（[^）]*）)?[：:](.+)$")
DIALOGUE_MID = re.compile(rf"^({SPEAKER_ALT})(（[^）]*）)?([^：:]+)[：:](.+)$")
DIALOGUE_TAIL = re.compile(rf"^(.+?[，。；]),?\s*({SPEAKER_ALT})[：:](.+)$")


def parse():
    with open(DOC, encoding="utf-8") as f:
        lines = f.read().splitlines()
    episodes = []
    cur = None
    for raw in lines:
        line = raw.strip()
        m = EP_RE.match(line)
        if m:
            if cur:
                episodes.append(cur)
            no, mm, ss, daynight, inout, place = m.groups()
            cur = {
                "ep": int(no), "duration": int(mm) * 60 + int(ss),
                "daynight": daynight, "inout": inout, "place": place, "lines": [],
            }
            continue
        if cur is None:
            continue
        if line.startswith("# 附加投产"):
            episodes.append(cur)
            cur = None
            break
        if not line or line.startswith("---") or line.startswith("## "):
            continue
        cur["lines"].append(line)
    if cur:
        episodes.append(cur)
    shots = []
    for ep in episodes:
        shots.extend(parse_episode(ep))
    return episodes, shots


def clean_scene(line):
    """去掉【】外的镜头元数据前缀，保留画面正文。"""
    s = line.strip("【】 ")
    s = re.sub(r"^镜头开场｜黄金3秒特写[｜]?", "", s)
    s = re.sub(r"^镜头[｜]?", "", s)
    s = re.sub(r"^慢镜头特写[，,]?", "", s)
    return s


def parse_episode(ep):
    """按「画面段落 + 台词」切镜。

    剧本里一个画面段（【…】或一段叙述）本身就是一个镜头；台词行挂到它前面最近的
    那个画面段上。这样纯动作集（如第 9 集拆油布给特写）也能拆出多镜，而不是挤成一镜。
    """
    done_blocks = []      # 已收口的画面段（每段将来可能是一镜）
    cur = []              # 正在累积的画面段
    pending_sound = []
    buckets = []
    hook = ""

    def flush():
        if cur:
            done_blocks.append("；".join(x for x in cur if x.strip()).strip("；"))
            cur.clear()

    for line in ep["lines"]:
        # 钩子字幕：收集，最后并入末镜
        if "钩子字幕" in line or "片尾钩子" in line:
            t = re.sub(r"^【?[^：]*[：:]", "", line).strip("】 ")
            hook = t
            continue
        # 音效标注行
        if line.startswith("【") and ("音效" in line or "背景音" in line or "外放音" in line):
            pending_sound.append(clean_scene(line))
            continue

        is_dlg = False
        leading_desc = ""
        m = DIALOGUE_HEAD.match(line)
        if m:
            name, action, text = m.group(1), m.group(2) or "", m.group(3)
            is_dlg = True
        else:
            m2 = DIALOGUE_MID.match(line)
            if m2:
                name, action, desc, text = m2.group(1), m2.group(2) or "", m2.group(3), m2.group(4)
                leading_desc = f"{name}{desc}".strip()
                is_dlg = True
            else:
                m3 = DIALOGUE_TAIL.match(line)
                if m3:
                    leading_desc, name, text = m3.group(1), m3.group(2), m3.group(3)
                    action = ""
                    is_dlg = True

        if is_dlg:
            flush()
            lead = [b for b in done_blocks if b]
            done_blocks.clear()
            body_text = lead[-1] if lead else ""
            if leading_desc:
                body_text = (body_text + "；" if body_text else "") + leading_desc
            if action:
                body_text = (body_text + "；" if body_text else "") + f"{name}{action.strip('（）')}"
            # 台词前面的画面段各自成镜（无台词）
            for extra in lead[:-1]:
                buckets.append({"body": extra, "dialogue": "", "sound": "", "hook": ""})
            buckets.append({
                "body": body_text,
                "dialogue": f"{name}：{text.strip()}",
                "sound": "；".join(pending_sound) if pending_sound else "",
                "hook": "",
            })
            pending_sound.clear()
            continue

        # 画面行：【…】开新段，普通叙述追加到当前段
        if line.startswith("【"):
            flush()
            cur.append(clean_scene(line))
        else:
            cur.append(line.strip())

    # 收尾：剩余画面段
    flush()
    tail = [b for b in done_blocks if b]
    done_blocks.clear()
    for extra in tail:
        if buckets and not buckets[-1]["dialogue"]:
            # 末镜本来就是纯画面，直接合并，避免碎片
            buckets[-1]["body"] = (buckets[-1]["body"] + "；" + extra).strip("；")
        else:
            buckets.append({"body": extra, "dialogue": "", "sound": "", "hook": ""})
    if pending_sound and buckets:
        buckets[-1]["sound"] = (buckets[-1]["sound"] + "；" + "；".join(pending_sound)).strip("；")
    if hook and buckets:
        buckets[-1]["hook"] = hook

    out = []
    for i, b in enumerate(buckets):
        body = b["body"][:220] + ("…" if len(b["body"]) > 220 else "")
        # 时长按内容量估算（H3 甜点 5–10s），不再按集时长均分
        secs = shotduration.estimate({"body": b["body"], "dialogue": b["dialogue"]})["seconds"]
        sound = b["sound"] or "环境音，无背景音乐"
        if b["hook"]:
            sound += f"；集末钩子：{b['hook']}"
        out.append({
            "ep": ep["ep"],
            "code": f"E{ep['ep']:02d}_S{i+1:02d}",
            "seconds": secs,
            "body": body,
            "dialogue": b["dialogue"],
            "soundscape": sound,
            "scene_header": f"{ep['daynight']}｜{ep['inout']}｜{ep['place']}",
            "scene": ep["place"],
            "hook": b["hook"],
        })
    return out


STYLE = ("9:16竖屏短剧，电影感自然光，写实人像，山东枣庄鲁南乡村风貌，"
         "农家土屋/县城现代宴会厅，情绪特写优先，景深柔和，色调偏写实；"
         "人物表情克制有张力，避免过度美颜；红色历史道具做旧还原，不浮夸。")

# ---- 项目级素材库：人物 / 环境 / 道具（先占位，定妆图后续补） ----
# (代号, 名称, 用于提示词的外貌描述, 剧本里的别名)
CHARACTERS = [
    ("C01", "魏清禾", "22岁女性，貌美沉静，眼神坚韧，素色布衣，山东鲁南乡村出身，情绪克制不外放", "魏清禾|清禾"),
    ("C02", "李宏远", "25岁男性，县城富家子，衣着讲究但神态局促，妈宝懦弱，习惯和稀泥", "李宏远|宏远"),
    ("C03", "张桂兰", "52岁女性，婆婆，旗袍浓妆，势利刻薄，下巴微抬的优越感姿态", "张桂兰"),
    ("C04", "魏二根", "54岁男性，乡下二叔，油滑精明，深色旧夹克，眼神躲闪", "魏二根"),
    ("C05", "魏晓燕", "24岁女性，二姐，短马尾，性子火爆护短，说话带冲劲", "魏晓燕|晓燕"),
    ("C06", "魏建国", "26岁男性，大哥，憨厚黑瘦，旧棉衣，手上有农活痕迹", "魏建国|建国"),
    ("C07", "李富贵", "55岁男性，公公，县城生意人，西装但俗气，一切看利弊", "李富贵"),
    ("C08", "老支书", "68岁男性，村里老支书，灰布褂、旱烟袋，稳重有原则", "老支书|支书"),
    ("C09", "刘老师", "40岁女性，铁道游击队纪念馆工作人员，深色职业装，严谨", "刘老师"),
    ("C10", "村干部", "45岁男性，村委会干部，衬衫外套，公事公办", "村干部"),
    ("C11", "讲解员", "30岁女性，纪念馆讲解员，制服，普通话标准", "讲解员"),
]

# (代号, 名称, 场景描述, 剧本里 place 字段的关键词)
# 顺序即优先级：越具体的场景排越前（「老宅西屋」要先于「老宅院子」命中）
SCENES = [
    ("S04", "老宅西屋", "老宅西屋，昏暗土房，泥坯夹墙，阳光从门缝斜射，灰尘浮动", "西屋"),
    ("S01", "李家客厅", "山东县城李家，欧式沙发+水晶灯，整洁精致但压抑，暖黄室内光", "客厅"),
    ("S02", "李家卧室", "县城李家卧室，暖黄台灯，精致陈设对比女主朴素衣着", "卧室"),
    ("S05", "二姐出租屋", "县城边缘简陋出租屋，小方桌、旧窗帘，暖灯", "出租"),
    ("S06", "村头老槐树", "村头老槐树下，石墩、旱烟袋，午后村道", "槐树"),
    ("S07", "村外麦垛", "村外麦垛堆旁，月光，虫鸣，夜色中的开阔农田", "麦垛"),
    ("S08", "李家宴会厅", "县城酒店宴会厅，水晶吊灯、圆桌、地毯，宾客云集，华贵俗艳", "宴会厅"),
    ("S09", "村委办公室", "村委会办公室，办公桌、文件、政策宣传栏，日光灯", "村委"),
    ("S10", "纪念馆展厅", "铁道游击队纪念馆展厅，玻璃展柜、老照片墙、柔和射灯", "纪念馆"),
    ("S03", "魏家老宅院子", "枣庄魏家村土坯老宅，土院墙、木门、门槛，北方农村日景", "老宅|院门|院子|院内|院外"),
    ("S11", "酒店门外/村口", "县城酒店大门台阶 / 魏家村村口水泥路，白天", "酒店|村口|大路"),
]

# (代号, 名称, 道具描述, 剧本里的关键词)
PROPS = [
    ("P01", "油布铁盒", "锈迹斑斑的长方形铁盒，油布层层包裹，盒盖有五角星刻痕，红色历史文物做旧质感", "铁盒|油布包|油布"),
    ("P02", "铁道游击队合影", "泛黄黑白老照片，短打扮挎枪的汉子倚在火车头前，颗粒感强", "照片|合影"),
    ("P03", "队员证明书", "褪色纸质证明书，红色印章模糊，竖排繁体字", "证明书|证明|证件"),
    ("P04", "军功章", "氧化发暗的铜质军功章，边缘磨损，红绸已褪色", "军功章"),
    ("P05", "铜钥匙", "小巧的老式铜钥匙，表面磨亮", "钥匙"),
    ("P06", "离婚协议书", "A4 打印离婚协议书，钢笔字签名", "离婚协议|协议书"),
    ("P07", "旧居木牌", "崭新木质牌匾：魏老根同志旧居｜鲁南铁道大队队员", "木牌"),
]

SCENE_FALLBACK = "S11"


def _scene_of(place, scenes):
    """把剧本的自由文本场景名归一到素材库里的环境。"""
    for code, name, _desc, keys in scenes:
        if any(k in (place or "") for k in keys.split("|")):
            return code
    return SCENE_FALLBACK


def _first_ep(name, episodes):
    keys = [k for k in name.split("|") if k]
    for ep in episodes:
        text = "\n".join(ep["lines"])
        if any(k in text for k in keys):
            return ep["ep"]
    return None


def do_import(episodes, shots, force=False):
    # 幂等：同名项目默认只补空项目；已有镜头时要求 --force 重建，避免重复建项目
    old = db.one("SELECT * FROM projects WHERE name=?", ("铁道遗忠",))
    if old:
        pid = old["id"]
        have = db.one("SELECT COUNT(*) n FROM shots WHERE project_id=?", (pid,))["n"]
        if have and not force:
            raise SystemExit(
                f"项目「铁道遗忠」已有 {have} 个镜头；如需按剧本重建请加 --force"
            )
        for t in ("shot_assets", "shots", "episodes", "assets"):
            db.execute(f"DELETE FROM {t} WHERE project_id=?", (pid,))
        db.execute(
            "UPDATE projects SET style_prefix=?,episode=?,updated_at=? WHERE id=?",
            (STYLE, "E01-E24", db.now(), pid),
        )
    else:
        pid = db.new_id("prj")
        ts = db.now()
        db.execute(
            """INSERT INTO projects(id,name,style_prefix,episode,seed,notes,created_at,updated_at)
               VALUES(?,?,?,?,?,?,?,?)""",
            (pid, "铁道遗忠", STYLE, "E01-E24", -1, "", ts, ts),
        )
        db.audit("project_create", pid, detail="铁道遗忠 24集全剧导入")

    notes = (
        "《铁道遗忠》24集全剧（AI竖屏短剧投产版）。"
        "剧本文档：data/projects/铁道遗忠/剧本_投产版.md；"
        "结构化镜头：data/projects/铁道遗忠/shots.json。"
        f"共 {len(episodes)} 集 / {len(shots)} 镜。红色题材正向，"
        "铁道游击队史实背景，地域锚定山东枣庄魏家村。"
        "素材库分人物/环境/道具三类，项目级共用。"
    )
    db.execute("UPDATE projects SET notes=?,updated_at=? WHERE id=?", (notes, db.now(), pid))

    # ---- 剧集 ----
    ep_ids = {}
    for ep in episodes:
        row = db.upsert_episode(pid, {
            "no": ep["ep"],
            "code": f"E{ep['ep']:02d}",
            "title": ep["place"],
            "synopsis": f"{ep['daynight']}｜{ep['inout']}｜{ep['place']}",
            "script_text": "\n".join(ep["lines"]),
            "target_seconds": ep["duration"],
            "status": "ready",
        })
        ep_ids[ep["ep"]] = row["id"]

    # ---- 素材库（占位：先登记名字+描述，定妆图后补） ----
    lib = {"character": {}, "scene": {}, "prop": {}}
    for code, name, desc, alias in CHARACTERS:
        lib["character"][code] = db.upsert_asset(pid, {
            "kind": "character", "code": code, "name": name, "summary": desc,
            # alias 供 binder 自动认人（"魏清禾|清禾"），台词里叫"清禾"也能对上
            "alias": alias,
            "role": "char_a" if name == "魏清禾" else "char_b",
            "sort": int(code[1:]), "first_episode": _first_ep(alias, episodes),
        })
    for code, name, desc, keys in SCENES:
        lib["scene"][code] = db.upsert_asset(pid, {
            "kind": "scene", "code": code, "name": name, "summary": desc,
            "role": "scene", "sort": int(code[1:]),
            "first_episode": _first_ep(keys, episodes),
        })
    for code, name, desc, keys in PROPS:
        lib["prop"][code] = db.upsert_asset(pid, {
            "kind": "prop", "code": code, "name": name, "summary": desc,
            "role": "prop", "sort": int(code[1:]),
            "first_episode": _first_ep(keys, episodes),
        })
    db.audit("assets_upsert", pid, detail=f"{len(CHARACTERS)}人 {len(SCENES)}景 {len(PROPS)}物")

    # ---- 镜头 + 素材绑定 ----
    char_by_name = {}
    for code, name, _d, alias in CHARACTERS:
        for k in alias.split("|"):
            if k:
                char_by_name[k] = lib["character"][code]
    scene_by_code = lib["scene"]
    prop_keys = [(p[0], p[3].split("|")) for p in PROPS]

    saved, bound = [], 0
    for s in shots:
        row = db.upsert_shot(pid, {
            "code": s["code"], "seconds": s["seconds"],
            "body": s["body"], "dialogue": s["dialogue"],
            "soundscape": s["soundscape"],
            "ref_a": "", "ref_b": "", "ref_scene": "", "ref_strength": "match",
            "content_hash": db.content_hash({"style_prefix": STYLE}, s),
            "episode_id": ep_ids.get(s["ep"]), "episode_no": s["ep"],
            "scene": s.get("scene_header") or s.get("scene") or "",
        })
        saved.append(row["code"])

        text = f"{s['body']} {s['dialogue']}"
        # 人物：说话人优先占角色槽 A，其余在场角色进 B
        picked = []
        if s["dialogue"]:
            speaker = s["dialogue"].split("：")[0].strip()
            if speaker in char_by_name:
                picked.append(char_by_name[speaker])
        for k, asset in char_by_name.items():
            if asset in picked:
                continue
            if k in text and len(picked) < 2:
                picked.append(asset)
        for i, asset in enumerate(picked[:2]):
            db.bind_asset(row["id"], asset["id"], "ref_a" if i == 0 else "ref_b")
            bound += 1
        # 环境：按 place 归一
        sc = scene_by_code.get(_scene_of(s.get("scene") or s.get("scene_header"), SCENES))
        if sc:
            db.bind_asset(row["id"], sc["id"], "ref_scene")
            bound += 1
        # 道具：仅登记（不占参考槽，避免挤掉人物锚）
        for pcode, keys in prop_keys:
            if any(k in text for k in keys):
                db.bind_asset(row["id"], lib["prop"][pcode]["id"], "")
                bound += 1

    db.audit("shots_upsert", pid, detail=f"{len(saved)} shots, {bound} binds")
    return pid, len(saved), bound


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--parse", action="store_true")
    ap.add_argument("--import", dest="do_import", action="store_true")
    ap.add_argument("--force", action="store_true", help="项目已有镜头时按剧本重建（清空该项目剧集/镜头/素材）")
    args = ap.parse_args()

    episodes, shots = parse()
    ep_dist = {}
    for s in shots:
        ep_dist[s["ep"]] = ep_dist.get(s["ep"], 0) + 1
    print(f"解析：{len(episodes)} 集 / {len(shots)} 镜")
    print("每集镜数：", ep_dist)
    json.dump(
        {"episodes": [{k: v for k, v in e.items() if k != "lines"} for e in episodes], "shots": shots},
        open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2,
    )
    print("已写", OUT)
    if args.do_import:
        db.init()
        pid, n, b = do_import(episodes, shots, force=args.force)
        print(f"导入完成：project_id={pid}, episodes={len(episodes)}, shots={n}, binds={b}")


if __name__ == "__main__":
    main()
