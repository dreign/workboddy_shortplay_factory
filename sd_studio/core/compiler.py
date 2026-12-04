"""Compile a shot list into validated ComfyUI API prompts."""
from __future__ import annotations

import copy
import hashlib
import json
import os
import re

from . import config, era_lock, lookdev, native_audio

BASE_BLOCK = [100, 101, 102, 103, 104]
SHARED_IDS = {"1", "2", "3", "4", "5", "6", "7"}

_TEMPLATES = {}
_PATCHMAP = {}


def _load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def templates():
    if not _TEMPLATES:
        for name in ("preview_pika6", "production_preencode", "production_batch"):
            _TEMPLATES[name] = _load_json(
                os.path.join(config.TEMPLATES, name + ".api.json")
            )
    return _TEMPLATES


def patchmap():
    if not _PATCHMAP:
        _PATCHMAP.update(_load_json(os.path.join(config.TEMPLATES, "patchmap.json")))
    return _PATCHMAP


# 画面无字约束：H3 把整段 prompt 一起编码，任何"画外说明"都会变成画面文字。
# 用一句正向的画面描述压住字幕/水印，而不是堆"禁止项"（6 步下禁止项几乎无效）。
CLEAN_FRAME_LINE = "画面干净通透，画面内不出现任何可读文字、字幕、水印与名条"

# 规范 V1.3.1：景别必须在开头、运镜要写成「类型+幅度+速度」的句子、地点要能解析
# （02 §1/§2，05 §2.4）。旧模板三项都没编进 H3 提示词，这里补齐，默认关闭。
SIZE_ZH = {"ECU": "大特写", "BCU": "大特写", "CU": "特写", "MCU": "中近景",
           "MS": "中景", "FS": "全景", "WS": "全景", "LS": "全景"}
MOTION_ZH = {
    "固定机位": "Static Shot，机位固定不动，只有主体自身动作",
    "缓慢推镜": "The camera pushes in with small amplitude at slow speed",
    "缓慢拉远": "The camera pulls out with small amplitude at slow speed",
    "手持跟随": "The camera follows the subject with small amplitude at slow speed, "
                "slight handheld drift",
    "缓慢环绕": "The camera trucks left while panning right with small amplitude at "
                "slow speed, circling the subject",   # 官方口径：环绕=truck+pan，不写「环绕」
    "摇镜": "The camera pans with large amplitude at slow speed",
    "俯拍": "The camera tilts down with small amplitude at slow speed",
}


def structure_line(shot):
    """景别 + 地点 + 运镜：编成一句可被模型直接执行的结构说明。

    三项全空时返回空串——旧项目/测试样本的 shot 常常只有 body+dialogue，
    此时不该往提示词里塞一句「【镜头结构】。」这种半截元指令（白占 token，
    还会诱导模型把中文标签画进画面）。
    """
    bits = []
    size = SIZE_ZH.get(str(shot.get("shot_size") or "").upper())
    if size:
        bits.append("景别：%s" % size)
    loc = str(shot.get("scene") or "").strip()
    if loc:
        bits.append("地点：%s" % loc)
    cam = str(shot.get("camera") or "").strip()
    motion = MOTION_ZH.get(cam) or (cam and "The camera moves as: %s" % cam)
    if not bits:
        return ("", motion or "")
    return ("【镜头结构】" + "；".join(bits) + "。", motion or "")
# 兼容旧测试/比对用的标识（不再进 prompt，避免中文元指令污染 H3）
PACE_LINE = "语速：自然稍快，符合日常对话节奏，每句干脆利落，不拖腔拖调"

_SOUND_BRACKET = re.compile(r"[【】]")
_SOUND_HOOK = re.compile(r"集末钩子[:：]?.*$")


def _clean_soundscape(text):
    """清掉导入错位的画面描述：】9:16，近景…【啪嗒，落地音效 → 啪嗒，落地音效。

    规则：去方括号标记；若【】里那段是画面/台词信息而非声音，取"音效"关键词
    附近内容；实在没有音效线索就退回环境音。避免 H3 把画面描述念出来/画出来。
    """
    s = (text or "").strip()
    if not s:
        return "环境音，无背景音乐"
    s = _SOUND_HOOK.sub("", s).strip()          # 钩子字幕不属于声音
    if "【" in s or "】" in s:
        # 取【】之间或之后的一段（导入错位时音效落在【之后）
        tail = s.split("【")[-1].replace("】", "").strip()
        s = tail or "环境音，无背景音乐"
    s = _SOUND_BRACKET.sub("", s).strip()
    # 明显是画面描述（含镜头/画幅词）就丢弃，不当音效念
    if re.search(r"\d+:\d+|近景|特写|全景|镜头|画面|9:16|扫掉|一把", s):
        s = "环境音，无背景音乐"
    return s or "环境音，无背景音乐"

# 台词切分上限：5 秒 × 4~4.5 字/秒。H3 会把一条 <d> 里的字匀速念完，
# 长句是"人物说话慢"的头号原因——40 字塞进 5 秒镜只能拖到 8 字/秒以下。
CUE_MAX_CHARS = 22


def cue_chars(cps=None):
    """一条 <d> 的最长字数：按约 4.2 秒口播算，夹在 16–26 字。

    跟着项目锁定的语速走——语速 5 字/秒时 21 字 ≈ 4.2s，落在 5–10s 镜里刚好。
    """
    try:
        n = int(round(float(cps) * 4.2))
    except (TypeError, ValueError):
        return CUE_MAX_CHARS
    return max(16, min(26, n))
_SPEAKER = re.compile(r"([^。！？…；\n：:]{1,10})[：:]\s*")
_SENT_SPLIT = re.compile(r"(?<=[。！？…；\n])")
_CLAUSE_SPLIT = re.compile(r"(?<=[，、,])")
_PUNCT = re.compile(r"[\s，。！？、,.!?;；:'\"“”‘’（）()…—\-~·《》<>\[\]【】]")


def _chars(text):
    return len(_PUNCT.sub("", text))


def dialogue_cues(dialogue, max_chars=CUE_MAX_CHARS):
    """把台词拆成每条 ≤5 秒的短句，说话人前缀逐条保留。

    拆法：先按「说话人：」认出每一轮（前面是行首/句末标点/空白才算，正文里的
    冒号不误判），再在句号/问号/感叹号处断句，最后贪心合并相邻短句到上限。
    单句超限不硬切——念一半断句比稍长一句更伤节奏。
    一句话都装不下长镜的（如 2 秒镜 20 字），由节奏体检的 字/秒 去报警，这里不管。
    """
    text = (dialogue or "").strip()
    if not text:
        return []
    # 1) 认说话人轮次
    starts = [0]
    for m in _SPEAKER.finditer(text):
        p = m.start()
        if p and (text[p - 1] in "。！？…；\n" or re.match(r"\s", text[p - 1])) \
                and p > starts[-1]:
            starts.append(p)
    turns = []
    for i, p in enumerate(starts):
        end = starts[i + 1] if i + 1 < len(starts) else len(text)
        mm = _SPEAKER.match(text[p:end])
        if mm:
            turns.append((mm.group(1), text[p + mm.end():end]))
        else:
            turns.append(("", text[p:end]))
    # 2) 轮内断句 + 贪心合并。整句超限的再按逗号拆成小句——
    #    "短句"的判定在念出来的字数，不在标点层级
    def _pieces(body):
        for s in _SENT_SPLIT.split(body.strip()):
            s = s.strip()
            if not s:
                continue
            if _chars(s) > max_chars:
                for c in _CLAUSE_SPLIT.split(s):
                    if c.strip():
                        yield c.strip()
            else:
                yield s

    cues = []
    for speaker, body in turns:
        prefix = f"{speaker}：" if speaker else ""
        cur, cur_n = [], 0
        for s in _pieces(body):
            n = _chars(s)
            if cur and cur_n + n > max_chars:
                cues.append(prefix + "".join(cur))
                cur, cur_n = [s], n
            else:
                cur.append(s)
                cur_n += n
        if cur:
            cues.append(prefix + "".join(cur))
    return cues


def build_prompt_text(project, shot, with_scene=False):
    style = (project.get("style_prefix") or "").strip()
    sec = float(shot.get("seconds") or 5)
    body = (shot.get("body") or "").strip()
    dialogue = (shot.get("dialogue") or "").strip()
    sound = _clean_soundscape(shot.get("soundscape"))
    lines = []
    # 时代锁定压在最前：压过正文里任何年代暗示（首帧提示词在 firstframe.py 同源）
    lock_prefix = era_lock.prefix_zh(project.get("id"), shot.get("episode_no"))
    if lock_prefix:
        lines.append(lock_prefix)
    if style:
        lines.append(style)
    lock = "使用<Picture 1>锁定角色A，<Picture 2>锁定角色B"
    if with_scene:
        lock += "，<Picture 3>锁定场景"
    lines.append(lock)
    # 画面无字约束（正向描述，压住字幕/水印；不堆禁止项）
    lines.append(CLEAN_FRAME_LINE)
    if config.PROMPT_STRUCT:
        struct, motion = structure_line(shot)
        if struct:
            lines.append(struct)
        if motion:
            lines.append(motion)
    # 造型/打光（Toonflow 机位与重打光模板）；未配置时为空，不扰动既有提示词
    framing = lookdev.prefix_en(project.get("id"))
    if framing:
        lines.append(framing)
    lines.append(f"CUT 1（0-{sec:g}s）：{body}")
    if dialogue:
        cps = native_audio.pace_of(project.get("id")).get("cps")
        cues = dialogue_cues(dialogue, cue_chars(cps))
        # 纯台词 <d>：只放要念的字，不带角色名前缀/时间窗/中文元指令，
        # 否则 H3 会把它们画到画面（乱码字幕）并念进音轨（台词念错）。
        lines.extend(native_audio.speech_lines(project.get("id"), dialogue, sec, cues))
    lines.append(f"overall_soundscape: {sound}")
    lines.append("non_diegetic_music: 无配乐，仅保留环境音与音效")
    return "\n".join(lines)


def _set(prompt, node_id, key, value):
    prompt[str(node_id)]["inputs"][key] = value


def _clone_block(prompt, src_ids, dst_ids):
    mapping = {str(s): str(d) for s, d in zip(src_ids, dst_ids)}
    for src, dst in zip(src_ids, dst_ids):
        node = copy.deepcopy(prompt[str(src)])
        for k, v in list(node["inputs"].items()):
            if (
                isinstance(v, list)
                and len(v) == 2
                and str(v[0]) in mapping
                and isinstance(v[1], int)
            ):
                node["inputs"][k] = [mapping[str(v[0])], v[1]]
        prompt[str(dst)] = node


def seed_for(project, shot, seed=None):
    """算出能通过 ComfyUI 校验的 noise_seed。

    ComfyUI 的 RandomNoise 是 INT(min=0)，项目 seed 填 -1（"随机"）会让 /prompt
    直接 400（value_smaller_than_min），整批镜头一个都出不来。这里把 -1 换成
    按镜头号派生的稳定值：同一镜重跑画面可复现，也不至于 99 镜共用一个种子。
    """
    for cand in (seed, project.get("seed")):
        if cand is None or cand == "":
            continue
        try:
            v = int(cand)
        except (TypeError, ValueError):
            continue
        if v >= 0:
            return v
    raw = hashlib.sha256(str(shot.get("code") or "").encode("utf-8")).hexdigest()[:8]
    return int(raw, 16) % (2 ** 31 - 1)


def compile_preview(project, shot, seed=None, width=None, height=None, prefix=None, direct=False):
    """单次直出。direct=True 时按生产分辨率出片（不走 .pt 缓存）。"""
    api = copy.deepcopy(templates()["preview_pika6"])
    p = api["prompt"]
    pm = patchmap()["preview_pika6"]
    _set(p, *pm["prompt"], build_prompt_text(project, shot, with_scene=False))
    _set(p, *pm["ref_a"], shot.get("ref_a") or "")
    _set(p, *pm["ref_b"], shot.get("ref_b") or "")
    _set(p, *pm["seconds"], float(shot.get("seconds") or 5))
    _set(p, *pm["seed"], seed_for(project, shot, seed))
    w = width or 384
    h = height or 672
    _set(p, *pm["width"], int(w))
    _set(p, *pm["height"], int(h))
    out = prefix or f"短剧/预览/{shot['code']}"
    _set(p, *pm["output"], out)
    api["_sd_studio"] = {
        "template": "preview_pika6",
        "shot": shot["code"],
        "resolution": f"{w}x{h}",
        "sampler": "lcm",
        "steps": 6,
        "direct": bool(direct),
    }
    return api


def compile_preencode(project, shots, with_scene=None):
    """生产档预编码。

    参考槽只放两张人物定妆图。场景图不要放进来：H3 ref2va 会把整张 9:16
    实景照当作画面直接复刻，导致出片只有空镜、人物完全不出现（实测过）。
    场景统一由提示词描述，这是预览档已验证有效的配置。
    """
    if with_scene is None:
        with_scene = config.USE_SCENE_REF
    api = copy.deepcopy(templates()["production_preencode"])
    p = api["prompt"]
    pm = patchmap()["production_preencode"]

    _set(p, *pm["ref_a"], shots[0].get("ref_a") or "")
    _set(p, *pm["ref_b"], shots[0].get("ref_b") or "")

    if with_scene:
        _set(p, *pm["ref_scene"], shots[0].get("ref_scene") or "")
    else:
        p.pop(str(pm["ref_scene"][0]), None)
        for node in p.values():
            if node.get("class_type") == "MiniMaxH3ReferenceToVideo":
                node["inputs"].pop("ref_images.ref_image_2", None)

    keep = set(SHARED_IDS)
    for i, shot in enumerate(shots):
        src = BASE_BLOCK
        dst = [100 + 5 * i, 101 + 5 * i, 102 + 5 * i, 103 + 5 * i, 104 + 5 * i]
        if i > 0:
            _clone_block(p, src, dst)
        keep.update(str(x) for x in dst)
        _set(p, dst[0], "value", float(shot.get("seconds") or 5))
        # 必须用 PrimitiveStringMultiline（整段一个字符串），不能用 easy promptLine：
        # 后者按行拆成多个 conditioning 段，采样时会变成 6 个独立项，
        # 旧 H3SaveConditioning 又只存最后一段，batch 于是只拿到最后一行提示词。
        # 实测直出是 1 段 1540 tokens / 260 文本 token，预编码旧链路是 6 段。
        _set(p, dst[2], "value", build_prompt_text(project, shot, with_scene=with_scene))
        _set(p, dst[4], "filename", shot["code"])
        strength = shot.get("ref_strength") or "match"
        _set(p, dst[3], "ref_image_size", strength)

    for nid in list(p):
        if nid not in keep:
            del p[nid]

    api["_sd_studio"] = {
        "template": "production_preencode",
        "resolution": "608x1056",
        "shots": [s["code"] for s in shots],
    }
    return api


def compile_batch(project, shots):
    api = copy.deepcopy(templates()["production_batch"])
    p = api["prompt"]
    pm = patchmap()["production_batch"]

    # ComfyUI API treats a list as a node link. shots must be a plain comma string.
    _set(p, *pm["shots"], ",".join(s["code"] for s in shots))
    _set(p, *pm["steps"], config.PROD_STEPS)
    prefix = f"短剧/生产/{project.get('episode') or project['id']}"
    p[pm["prefix"][0]]["inputs"]["prefix"] = prefix

    # total is a link from H3LoadConditioningList output 2; never overwrite with an int.
    api["_sd_studio"] = {
        "template": "production_batch",
        "steps": config.PROD_STEPS,
        "prefix": prefix,
        "shots": [s["code"] for s in shots],
    }
    return api


def validate_prompt(api, object_info):
    """Return (ok, errors). Rejects the known saved-API trap and broken links."""
    prompt = api.get("prompt", api)
    errors = []
    for nid, node in prompt.items():
        cls = node.get("class_type")
        spec = object_info.get(cls) if object_info else None
        if spec is None:
            errors.append(f"node {nid}: unregistered class_type {cls}")
            continue
        required = spec.get("input", {}).get("required", {})
        inputs = node.get("inputs", {})
        for key in required:
            if key in inputs:
                continue
            # 自动增长槽（COMFY_AUTOGROW_V3，如 Qwen-Image 的 images.image_1…）可以是 0 项：
            # 只有文本、没有参考图的镜头不会带任何 images.* 键，实测 ComfyUI 照常出图，
            # 这里不能按"必填缺失"拦下来。
            decl = required[key]
            if isinstance(decl, (list, tuple)) and decl and str(decl[0]) == "COMFY_AUTOGROW_V3":
                continue
            # ComfyUI dynamic inputs are serialized as "parent.child" keys.
            if any(k.startswith(key + ".") for k in inputs):
                continue
            errors.append(f"node {nid} ({cls}): missing required input {key}")
        for key, val in inputs.items():
            if isinstance(val, list):
                linked = (
                    len(val) == 2
                    and str(val[0]).isdigit()
                    and isinstance(val[1], int)
                )
                if not linked:
                    errors.append(
                        f"node {nid} ({cls}).{key}: list value would be read as a node link"
                    )
                    continue
                target = prompt.get(str(val[0]))
                if target is None:
                    errors.append(f"node {nid}.{key}: link target {val[0]} missing")
                    continue
                returns = object_info.get(target["class_type"], {}).get("output", [])
                if val[1] >= len(returns):
                    errors.append(f"node {nid}.{key}: slot {val[1]} out of range")
                continue
            # 数值范围：ComfyUI 的 /prompt 会按 input_config 的 min/max 校验，
            # 越界直接 400，而且报错埋在 node_errors 里很难看。seed 填 -1 就是这么翻车的。
            if isinstance(val, int) and not isinstance(val, bool):
                decl = required.get(key)
                cfg = {}
                if isinstance(decl, (list, tuple)) and len(decl) > 1 and isinstance(decl[1], dict):
                    cfg = decl[1]
                lo, hi = cfg.get("min"), cfg.get("max")
                if isinstance(lo, (int, float)) and val < lo:
                    errors.append(f"node {nid} ({cls}).{key}: 值 {val} 小于下限 {lo}")
                elif isinstance(hi, (int, float)) and val > hi:
                    errors.append(f"node {nid} ({cls}).{key}: 值 {val} 大于上限 {hi}")
    return (len(errors) == 0, errors)
