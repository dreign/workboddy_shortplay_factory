"""制作向导：把「这部剧现在走到哪、这一步做什么、下一步是什么」算成七步。

为什么放在后端：阶段判定要同时看素材图、绑定、参考槽、预览批准、出片、质检和导出记录。
这些字段如果在前端拼一遍，规则就长在 JS 里；接口一改、闸门一加，两边立刻对不上。
本模块只读，不改任何状态；按钮对应的写操作仍走各自接口（见 actions 的 kind）。

七步与产线的对应关系：

    定本 → 立设定 → 绑参考 → 试片 → 出片 → 质检 → 交付

判定口径刻意偏保守：
- 素材「有图」按文件真实存在算，占位素材不算；
- 参考槽按生成闸门（gate.reference_bound）的口径算：A 槽必备，第二角色在场时 B 槽也必备；
- 预览按「已批准」算，不按「跑过预览」算，避免没看就投产；
- 导出按集算，某一集打过包就只算这一集完成。
"""
from __future__ import annotations

import re

from . import db, scriptcheck

STEPS = [
    ("script", "定本", "剧集与分镜"),
    ("assets", "立设定", "人物 / 环境 / 道具图"),
    ("bind", "绑参考", "镜头挂素材、写参考槽"),
    ("preview", "试片", "逐镜预览并批准"),
    ("render", "出片", "逐镜生产直出"),
    ("qa", "质检", "抽帧核对 + 自动测量"),
    ("export", "交付", "按集打包"),
]
STEP_NAME = {k: n for k, n, _ in STEPS}
STEP_SUB = {k: s for k, _, s in STEPS}
KIND_NAME = {"character": "人物", "scene": "环境", "prop": "道具"}


def _preview_ok(s):
    return ((s.get("preview") or {}).get("status")) == "success"


def _rendered(s):
    return ((s.get("render") or {}).get("status")) == "success"


def _n_chars(s):
    return sum(1 for a in (s.get("assets") or []) if a.get("kind") == "character")


def _refs_ok(s):
    """与出包闸门 gate.reference_bound 同口径：A/B 两个槽都要有图。

    单人镜会让同一个角色占两个槽（autofill 时补一张），
    这样向导的「就位」和出包门禁不会互相打脸。
    """
    return bool(s.get("ref_a_exists")) and bool(s.get("ref_b_exists"))


def _fmt_total(seconds):
    m = int(round(seconds / 60.0))
    return f"{m} 分钟" if m else f"{int(seconds)} 秒"


def _exported_episodes(project_id):
    """从审计记录反查哪些集打过包；整包导出（文件名无 _E01）视为全集已导。"""
    rows = db.rows(
        "SELECT detail FROM audit WHERE project_id=? AND action='export' ORDER BY id",
        (project_id,),
    )
    out, whole = set(), False
    for r in rows:
        detail = (r.get("detail") or "").replace("\\", "/")
        m = re.search(r"_E(\d+)_\d{8}_\d{6}\.zip$", detail)
        if m:
            out.add(int(m.group(1)))
        elif detail.endswith(".zip"):
            whole = True
    return out, whole


def build(project_id, shots, assets, episodes):
    """返回 {summary, current, next, steps, blockers, focus_episode, counts}。"""
    total = len(shots)
    eps = [e for e in (episodes or []) if int(e.get("shot_count") or 0)]
    exported, whole_exported = _exported_episodes(project_id)

    a_total = len(assets)
    a_ok = sum(1 for a in assets if a.get("exists"))
    a_miss = a_total - a_ok
    kind_stat = {}
    for k in ("character", "scene", "prop"):
        items = [a for a in assets if a.get("kind") == k]
        kind_stat[k] = {"total": len(items),
                        "ok": sum(1 for a in items if a.get("exists"))}

    bound = sum(1 for s in shots if s.get("assets"))
    refs_ok = sum(1 for s in shots if _refs_ok(s))
    manual_n = sum(1 for s in shots if int(s.get("ref_locked") or 0))
    single_need_b = sum(
        1 for s in shots if _n_chars(s) == 1 and s.get("ref_a_exists")
        and not s.get("ref_b_exists")
    )
    preview_ok = sum(1 for s in shots if _preview_ok(s))
    approved = sum(1 for s in shots if s.get("preview_status") == "approved")
    rendered = sum(1 for s in shots if _rendered(s))
    qa_pass = sum(1 for s in shots if s.get("qa_status") == "pass")
    qa_checked = sum(1 for s in shots if s.get("qa_status") in ("pass", "fail"))
    secs = round(sum(float(s.get("seconds") or 0) for s in shots), 1)

    by_ep = {}
    for s in shots:
        by_ep.setdefault(int(s.get("episode_no") or 0), []).append(s)

    def ep_done_render(e):
        rows = by_ep.get(int(e["no"]), [])
        return bool(rows) and all(_rendered(s) for s in rows)

    focus = next((e for e in eps if not ep_done_render(e)), None)
    if focus is None:
        focus = next((e for e in eps
                      if int(e["no"]) not in exported and not whole_exported), None)
    if focus is None and eps:
        focus = eps[0]
    focus_no = int(focus["no"]) if focus else 0
    focus_shots = by_ep.get(focus_no, [])

    # ---- 每步的指标、缺口与按钮 ----
    def first_shot(pred, pool=None):
        return next((s for s in (pool if pool is not None else shots) if pred(s)), None)

    miss_assets = sorted(
        [a for a in assets if not a.get("exists")],
        key=lambda a: ({"character": 0, "scene": 1, "prop": 2}.get(a.get("kind"), 3),
                       a.get("sort") or 0, a.get("name") or ""),
    )
    first_miss = miss_assets[0] if miss_assets else None
    need_ref = first_shot(lambda s: not _refs_ok(s), focus_shots) or first_shot(lambda s: not _refs_ok(s))
    need_preview = (first_shot(lambda s: not _preview_ok(s), focus_shots)
                    or first_shot(lambda s: not _preview_ok(s)))
    need_render = (first_shot(lambda s: s.get("preview_status") == "approved" and not _rendered(s), focus_shots)
                   or first_shot(lambda s: s.get("preview_status") == "approved" and not _rendered(s)))

    miss_eps = [e for e in eps if int(e["no"]) not in exported] if not whole_exported else []

    steps = []

    def add(key, status, metric, hint, actions=None, done=0, tot=0, blocked=""):
        steps.append({
            "key": key, "name": STEP_NAME[key], "sub": STEP_SUB[key],
            "index": len(steps) + 1, "status": status,
            "metric": metric, "hint": hint,
            "actions": actions or [], "done": done, "total": tot,
            "blocked": blocked,
        })

    # 1 定本：剧本 + 分镜 + 剧本质检（体检有严重项就不让往下走）
    qc = scriptcheck.summarize(project_id) or {}
    qc_err, qc_warn = qc.get("error", 0), qc.get("warn", 0)
    qc_note = ""
    if qc.get("chars"):
        qc_note = f" · 体检 {qc.get('score', 0)} 分"
        if qc_err:
            qc_note += f"（{qc_err} 处严重）"
        elif qc_warn:
            qc_note += f"（{qc_warn} 处警告）"
    if total and eps:
        if qc_err:
            add("script", "blocked", f"{len(eps)} 集 · {total} 镜{qc_note}",
                "剧本体检有严重项（空台词、集号断档、角色未建档等），这些会直接带进出片；先修完再往下走。",
                [{"kind": "section", "section": "script", "label": "看剧本体检"},
                 {"kind": "section", "section": "shots", "label": "看分镜表"}],
                done=total, tot=total, blocked=f"剧本 {qc_err} 处严重问题")
        else:
            add("script", "done", f"{len(eps)} 集 · {total} 镜 · {_fmt_total(secs)}{qc_note}",
                "剧本已拆成集与镜，并跑过 41 条规则体检；看正文与问题在「剧本」区，改台词在镜头抽屉里。",
                [{"kind": "section", "section": "script", "label": "看剧本与体检"},
                 {"kind": "section", "section": "shots", "label": "看分镜表"}],
                done=total, tot=total)
    else:
        add("script", "active",
            f"{len(eps)} 集 · {total} 镜",
            "还没有可用的剧集/分镜。先用导入脚本把剧本结构化，或在 Web 视图新增镜头。",
            [{"kind": "section", "section": "shots", "label": "去分镜区"}],
            done=total, tot=1, blocked="没有剧集或分镜")

    # 2 立设定
    if a_total and not a_miss:
        add("assets", "done", f"{a_total} 项素材已全部有图",
            "人物 / 环境 / 道具的锚图已就位，可作为参考图源。",
            [{"kind": "section", "section": "assets", "label": "看素材库"}],
            done=a_ok, tot=a_total)
    else:
        stat = "、".join(f"{KIND_NAME[k]} {v['ok']}/{v['total']}" for k, v in kind_stat.items() if v["total"])
        add("assets", "active" if a_total else "blocked",
            f"{a_total} 项 · {a_ok} 有图 · {a_miss} 待补" + (f"（{stat}）" if stat else ""),
            "占位素材只有名字和描述。可以按描述让 Qwen-Image-2.1 先出一版锚图"
            "（人物定妆 / 场景空镜 / 道具静物），不满意的再人工替换；"
            "出图后立刻成为参考图源，首帧与视频都能吃到。",
            ([{"kind": "asset_gen", "asset_id": first_miss["id"],
               "label": f"生成 · {first_miss.get('name') or '未命名'}"},
              {"kind": "asset_gen", "label": f"补齐全部缺图 {a_miss} 张"},
              {"kind": "section", "section": "assets", "label": "看全部待补"}]
             if first_miss else
             [{"kind": "section", "section": "assets", "label": "看素材库"}]),
            done=a_ok, tot=a_total, blocked="" if a_total else "素材库为空")

    # 3 绑参考
    # 首帧图（Qwen-Image-2.1）算在这一步里：九段流程把这一段叫"首帧与参考绑定"，
    # 参考槽决定"是谁"，首帧决定"这一镜长什么样"。首帧是可选项，不让它拖住 refs 的完成判定。
    ff_ok = sum(1 for s in shots if s.get("first_frame_exists"))
    ff_act = ({"kind": "firstframe", "episode_no": focus_no,
               "label": f"生成第 {focus_no} 集首帧"} if focus_no
              else {"kind": "firstframe", "label": "生成首帧"})
    if total and refs_ok == total:
        acts = [{"kind": "section", "section": "shots", "label": "抽查绑定"}]
        hint = "每镜的 A/B 参考图已写进镜头字段，编译器可直接使用。"
        if ff_ok < total:
            acts.insert(0, ff_act)
            hint += ("首帧图还没做全：同一组参考图喂给 Qwen-Image-2.1 先出静帧，"
                     "审片时看构图与身份，不用等整条视频跑完才发现站位不对。")
        add("bind", "done",
            f"{total}/{total} 镜参考槽就位 · 绑定 {bound}/{total} 镜 · 首帧 {ff_ok}/{total}",
            hint, acts, done=refs_ok, tot=total)
    else:
        can_fill = a_ok > 0 and (a_total - a_miss) > 0
        add("bind", "active" if can_fill else "blocked",
            f"绑定 {bound}/{total} 镜 · 参考槽 {refs_ok}/{total} 镜"
            + (f" · 手动锁定 {manual_n} 镜" if manual_n else "")
            + (f" · 首帧 {ff_ok}/{total}" if ff_ok else ""),
            ("素材语义绑定已完成，但参考槽还是空的——参考槽才是真正喂给模型的图。"
             if bound >= total and refs_ok < total else
             "按台词自动认人、按场景头认景，认错的槽可以手动改并锁住，改完直接重跑预览。")
            + (f" 单人镜 B 槽留空 {single_need_b} 镜，回填时会用同一张定妆图补齐。"
               if single_need_b else ""),
            ([{"kind": "autofill", "label": f"自动绑定 {total - refs_ok} 镜参考槽"},
              {"kind": "shot", "code": need_ref["code"], "label": f"手动看 {need_ref['code']}"}]
             if can_fill and need_ref else
             ([{"kind": "asset_gen", "asset_id": first_miss["id"],
                "label": f"先补一张素材图 · {first_miss.get('name') or '未命名'}"}]
              if first_miss else
              [{"kind": "section", "section": "assets", "label": "去素材库"}])),
            done=refs_ok, tot=total,
            blocked="" if a_miss == 0 else f"{a_miss} 项素材缺图，参考槽无文件可写")

    # 4 试片
    if total and approved == total:
        add("preview", "done", f"{preview_ok}/{total} 镜有预览 · {approved} 已批准",
            "预览已全部确认，可以进生产。",
            [{"kind": "section", "section": "shots", "label": "看分镜"}],
            done=approved, tot=total)
    else:
        acts = []
        if need_preview:
            acts.append({"kind": "shot", "code": need_preview["code"],
                         "label": f"打开 {need_preview['code']}"})
        if preview_ok > approved:
            acts.append({"kind": "approve_all", "label": f"批准 {preview_ok - approved} 镜预览"})
        add("preview", "active" if refs_ok else "blocked",
            f"{preview_ok}/{total} 镜出过预览 · {approved}/{total} 已批准",
            (f"先定第 {focus_no} 集：在镜头抽屉点「预览」，看完点「批准预览」。"
             if focus_no else "在镜头抽屉点「预览」，看完点「批准预览」。")
            + "没批准的镜头不会被算作可投产。",
            acts or [{"kind": "section", "section": "shots", "label": "去分镜区"}],
            done=approved, tot=total,
            blocked="" if refs_ok else "参考槽未就位，预览会缺人物/场景图")

    # 5 出片
    if total and rendered == total:
        add("render", "done", f"{rendered}/{total} 镜已出片",
            "整部剧的成片都在，可以进质检。",
            [{"kind": "section", "section": "shots", "label": "看成片"}],
            done=rendered, tot=total)
    else:
        acts = []
        if need_render:
            acts.append({"kind": "shot", "code": need_render["code"],
                         "label": f"打开 {need_render['code']}"})
            acts.append({"kind": "task", "task": "render", "code": need_render["code"],
                         "label": "直接生产这一镜"})
        add("render", "active" if approved else "blocked",
            f"{rendered}/{total} 镜出片 · {approved} 镜已批准待产",
            ("单卡串行，一次一镜；已批准的镜头可以直接开生产。"
             if approved else "还没有批准过的镜头，先把试片这步走完。"),
            acts or [{"kind": "section", "section": "shots", "label": "去分镜区"}],
            done=rendered, tot=total,
            blocked="" if approved else "没有已批准的镜头")

    # 6 质检
    if total and qa_pass == total:
        add("qa", "done", f"{qa_pass}/{total} 镜通过",
            "五项质检全部通过，可以打包。",
            [{"kind": "section", "section": "qa", "label": "看质检表"}],
            done=qa_pass, tot=total)
    else:
        add("qa", "active" if rendered else "blocked",
            f"{qa_pass} 通过 · {qa_checked - qa_pass} 不通过 · {total - qa_checked} 未检",
            "规格/响度可一键自动测量；身份、口型、画面需要抽帧后人工勾选。",
            [{"kind": "qa_auto", "label": "自动测量规格/响度"},
             {"kind": "section", "section": "qa", "label": "去质检表"}],
            done=qa_pass, tot=total,
            blocked="" if rendered else "还没有成片可检")

    # 7 交付
    if eps and not miss_eps:
        add("export", "done", f"{len(eps)}/{len(eps)} 集已打包",
            "交付包在 exports/ 下，含 manifest、镜头表、质检报告与成片。",
            [{"kind": "section", "section": "qa", "label": "看质检"}],
            done=len(eps), tot=len(eps))
    else:
        target = next((e for e in miss_eps if ep_done_render(e)), None) or (
            miss_eps[0] if miss_eps else None)
        add("export", "active" if target and ep_done_render(target) else "blocked",
            f"{len(eps) - len(miss_eps)}/{len(eps)} 集已打包",
            (f"第 {target['no']} 集已全部出片，可以单独打包；出包前会按硬指标复核参考槽与质检。"
             if target and ep_done_render(target) else
             "整集出片完成后才能打包；也可以先导已完成的集。"),
            ([{"kind": "export", "episode_no": int(target["no"]),
               "label": f"导出第 {target['no']} 集"}]
             if target and ep_done_render(target) else
             [{"kind": "section", "section": "shots", "label": "去分镜区"}]),
            done=len(eps) - len(miss_eps), tot=len(eps),
            blocked="" if target and ep_done_render(target) else "目标集还没出完片")

    # ---- 当前 / 下一步 ----
    goals = {
        "script": (f"{len(eps)} 集 · {total} 镜已结构化" if total else "至少 1 集 + 1 镜"),
        "assets": f"{a_total} 项素材都有图",
        "bind": f"{total} 镜参考槽就位",
        "preview": f"{total} 镜预览已批准",
        "render": f"{total} 镜生产出片",
        "qa": f"{total} 镜质检通过",
        "export": f"{len(eps)} 集都打过包",
    }
    for s in steps:
        s["goal"] = goals[s["key"]]

    # 流水线是串行的：第一步没走完，后面的「可做」都不作数，否则界面会同时亮好几盏灯。
    first_open = next((i for i, s in enumerate(steps) if s["status"] != "done"), len(steps))
    for i, s in enumerate(steps):
        if i > first_open and s["status"] in ("active", "blocked"):
            # 紧邻的下一步保留「受阻」并写清缺什么，再往后只是「未开始」
            if i == first_open + 1 and s["status"] == "blocked":
                continue
            s["blocked"] = s["blocked"] or "前一步还没完成"
            s["status"] = "todo"

    cur = next((s for s in steps if s["status"] != "done"), steps[-1])
    nxt = steps[cur["index"]] if cur["index"] < len(steps) else None
    done_n = sum(1 for s in steps if s["status"] == "done")

    if cur["key"] == "assets" and first_miss:
        headline = f"补齐 {a_miss} 张素材图"
    elif cur["key"] == "bind":
        headline = f"把已绑定素材写进 {total - refs_ok} 镜的参考槽"
    elif cur["key"] == "preview":
        headline = f"逐镜预览并批准（还差 {total - approved} 镜）"
    elif cur["key"] == "render":
        headline = f"逐镜生产直出（还差 {total - rendered} 镜）"
    elif cur["key"] == "qa":
        headline = f"完成质检（还差 {total - qa_pass} 镜）"
    elif cur["key"] == "export":
        headline = f"打包交付（{len(miss_eps)} 集未导）"
    elif total == 0:
        headline = "先把剧本拆成剧集与分镜"
    else:
        headline = "全流程已走完"

    blockers = []
    if a_miss:
        blockers.append({"key": "assets", "count": a_miss,
                         "label": f"{a_miss} 项素材缺图"})
    if total and refs_ok < total:
        blockers.append({"key": "bind", "count": total - refs_ok,
                         "label": f"{total - refs_ok} 镜参考槽未就位"})
    if total and approved < total:
        blockers.append({"key": "preview", "count": total - approved,
                         "label": f"{total - approved} 镜未批准预览"})
    if total and rendered < total:
        blockers.append({"key": "render", "count": total - rendered,
                         "label": f"{total - rendered} 镜未出片"})
    if total and qa_pass < total:
        blockers.append({"key": "qa", "count": total - qa_pass,
                         "label": f"{total - qa_pass} 镜未通过质检"})
    if miss_eps:
        blockers.append({"key": "export", "count": len(miss_eps),
                         "label": f"{len(miss_eps)} 集未打包"})

    return {
        "summary": f"已完成 {done_n}/7 步 · 当前 {cur['name']}（第 {cur['index']} 步）",
        "headline": headline,
        "detail": cur["hint"],
        "current": cur,
        "next": ({"key": nxt["key"], "name": nxt["name"], "sub": nxt["sub"],
                  "note": _next_note(nxt["key"])} if nxt else None),
        "steps": steps,
        "blockers": blockers,
        "focus_episode": focus_no,
        "counts": {
            "episodes": len(eps), "shots": total, "seconds": secs,
            "assets": a_total, "assets_ok": a_ok, "assets_missing": a_miss,
            "bound": bound, "refs_ok": refs_ok, "preview_ok": preview_ok,
            "approved": approved, "rendered": rendered,
            "qa_pass": qa_pass, "qa_checked": qa_checked,
            "exported_episodes": len(eps) - len(miss_eps),
        },
    }


def _next_note(nxt_key):
    """下一步为什么还不能马上做——给界面一句人话。"""
    if nxt_key == "assets":
        return "先把人物/环境/道具的锚图传齐，参考槽才有图可写。"
    if nxt_key == "bind":
        return "素材有图后，可以把已绑定素材一键写进 A/B 参考槽。"
    if nxt_key == "preview":
        return "参考槽就位后逐镜预览，成本低、改起来快。"
    if nxt_key == "render":
        return "预览批准后再投产，避免白跑长任务。"
    if nxt_key == "qa":
        return "出片后先跑自动测量，再抽帧核对身份与口型。"
    if nxt_key == "export":
        return "整集出片并过质检后打包，交付包按集生成。"
    return ""


def autofill_refs(project_id, fill_single=True, episode_no=None, overwrite=True):
    """把素材写进镜头参考槽；只填自动槽，人工锁定的槽一概不动。

    具体推断在 `binder.auto_bind`（人物按说话人→出场顺序、场景按场景头、道具只登记）。
    这里保留旧函数名与旧返回字段，界面与测试不必跟着改。
    """
    from . import binder

    res = binder.auto_bind(project_id, episode_no=episode_no, fill_single=fill_single,
                           overwrite=overwrite)
    return {
        "ok": True,
        "filled_shots": res.get("filled_shots", 0),
        "changed_shots": res.get("changed_shots", 0),
        "slots": res.get("slots", {}),
        "props": res.get("props", 0),
        "cleared": res.get("cleared", 0),
        "locked": res.get("locked", 0),
        "manual": res.get("manual", 0),
        "duplicated_b": res.get("duplicated_b", 0),
        "remaining_no_ref_a": res.get("remaining_no_ref_a", 0),
        "remaining": res.get("remaining", []),
    }
