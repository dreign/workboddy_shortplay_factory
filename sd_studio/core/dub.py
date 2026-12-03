"""配音链路：台词 → Breeze-TTS-2 逐句合成 → 拼接对齐 → 落到镜上。

路线选择（对照《本机 ComfyUI 模型与工作流清单》6.2）：

    混合路线 —— H3 原生出声定稿，配音轨做「一致性母版」

为什么不推翻 H3 原生音轨：原生音画同步、气息环境声一次成型，最省人力。
它唯一的问题是**每条镜头独立采样，音色会漂**。所以这里补一条可控的音轨：

1. 每个角色一条参考音（voice 表），全剧固定；
2. 每镜按台词顺序逐句克隆，句间留 0.18s；
3. 拼成一条与镜长对齐的 wav（短了补静音、长了 atempo ≤1.15 再不行裁尾）；
4. 两遍 loudnorm 到项目口径（-18 LUFS），与其它镜头的原生音轨同一响度；
5. 合轨时**只换音轨**（-c:v copy），画面不动，原片保留。

这样"对白音色跨镜恒定"由参考音保证，"口型对不对"仍由 H3 原生负责；
真遇到口型明显错的镜，再走 LipSync 工作流单独重渲（另一步，不在本模块）。
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import threading
import time

from . import audio, config, db, tts, voice

FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")

GAP_SEC = 0.18          # 句间留白：太短会像连读，太长会拖节奏
MAX_ATEMPO = 1.15       # 超过 15% 的加速会明显失真，宁可按镜长裁尾
MIN_DUB_SEC = 0.6       # 短于这个的轨没有意义（多半是合成失败）
DIALOGUE_TARGET = audio.TARGET_LUFS   # 与原生音轨同一响度口径

_SPEAKER = re.compile(r"^\s*([^。！？…；\n：:]{1,12})[：:]\s*(.+)$", re.S)
_SENT = re.compile(r"(?<=[。！？!?；;])")
_PUNCT = re.compile(r"[\s，。！？、,.!?;；:'\"“”‘’（）()…—\-~·《》<>\[\]【】]")

_job_lock = threading.Lock()
_ref_cache = {}
_active = {"thread": None, "job_id": None}


# ---------------- 台词解析 ----------------

def _clean(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def split_lines(dialogue):
    """台词 → [{who, text}]。按行切，每行认一次「角色名：」。

    超长句再按句号切成 ≤42 字的小段：Breeze 的单次生成越长越容易漂音色，
    而短剧台词本来就以短句为主，切开后句间留白反而更像对话。
    """
    out = []
    for raw in str(dialogue or "").splitlines():
        ln = _clean(raw)
        if not ln:
            continue
        m = _SPEAKER.match(ln)
        who, say = (m.group(1).strip(), m.group(2).strip()) if m else ("", ln)
        for seg in _split_long(say):
            out.append({"who": who, "text": seg})
    return out


def _split_long(text, limit=42):
    text = _clean(text)
    if len(_PUNCT.sub("", text)) <= limit:
        return [text] if text else []
    parts = [p.strip() for p in _SENT.split(text) if p.strip()]
    chunks, cur = [], ""
    for p in parts:
        if cur and len(_PUNCT.sub("", cur + p)) > limit:
            chunks.append(cur)
            cur = p
        else:
            cur += p
    if cur:
        chunks.append(cur)
    # 单句仍然超长的按逗号兜底
    out = []
    for c in chunks:
        if len(_PUNCT.sub("", c)) <= limit * 1.5:
            out.append(c)
            continue
        for seg in re.split(r"(?<=[，,])", c):
            if seg.strip():
                out.append(seg.strip())
    return out


def estimate_sec(text, cps):
    return len(_PUNCT.sub("", text or "")) / max(1.0, float(cps or 5.0))


# ---------------- 参考音准备 ----------------

def _ref_sub(project_id, vc):
    """把角色参考音送进 ComfyUI input，按 (项目, 角色, mtime) 缓存，避免每镜重复上传。"""
    path = voice.ref_abs(project_id, vc["name"])
    if not os.path.isfile(path):
        raise RuntimeError("角色「%s」还没有参考音" % vc["name"])
    key = (project_id, vc["name"])
    mtime = os.path.getmtime(path)
    hit = _ref_cache.get(key)
    if hit and hit[0] == mtime:
        return hit[1]
    sub = tts.upload(path, subfolder="配音/ref/" + voice.safe_name(project_id),
                     name=voice.safe_name(vc["name"]) + ".wav")
    _ref_cache[key] = (mtime, sub)
    return sub


# ---------------- 合轨工具 ----------------

def duration_of(path):
    if not FFPROBE or not path or not os.path.isfile(path):
        return 0.0
    try:
        p = subprocess.run(
            [FFPROBE, "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", path],
            capture_output=True, text=True, timeout=20)
        return round(float((p.stdout or "0").strip() or 0), 3)
    except Exception:
        return 0.0


def _silence(seconds, path):
    p = subprocess.run(
        [FFMPEG, "-y", "-loglevel", "error", "-f", "lavfi",
         "-i", "anullsrc=r=48000:cl=mono", "-t", "%.3f" % max(0.02, seconds),
         "-c:a", "pcm_s16le", path],
        capture_output=True, text=True, timeout=60)
    return path if p.returncode == 0 else None


def concat_wavs(parts, gaps, out):
    """按 parts 顺序拼接，part 之间插 gap 静音。空 part 跳过。"""
    parts = [p for p in parts if p and os.path.isfile(p)]
    if not parts:
        return None
    if len(parts) == 1:
        shutil.copy2(parts[0], out)
        return out
    tmpdir = os.path.dirname(out)
    os.makedirs(tmpdir, exist_ok=True)
    sil = _silence(gaps, os.path.join(tmpdir, ".gap.wav"))
    lines = []
    for i, p in enumerate(parts):
        lines.append("file '%s'" % p.replace("\\", "/").replace("'", "'\\''"))
        if sil and i < len(parts) - 1:
            lines.append("file '%s'" % sil.replace("\\", "/"))
    lst = os.path.join(tmpdir, ".concat.txt")
    with open(lst, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    p = subprocess.run(
        [FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
         "-i", lst, "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "1", out],
        capture_output=True, text=True, timeout=180)
    for f in (lst, sil):
        if f and os.path.isfile(f):
            os.remove(f)
    return out if p.returncode == 0 and os.path.isfile(out) else None


def _match_loudness(src, out, target=None, max_gain=12.0, rounds=4):
    """把一条人声轨推到目标响度，并且守住真峰值。

    为什么不用 loudnorm 的 linear 模式：Breeze 出来的音频峰值常常贴着 -1 dBTP，
    linear 只能按峰值能承受的增益走，实测停在 -19.5 LUFS（差 1.5 dB）。
    动态模式能到 -18.8，但会把对白压得忽大忽小。
    这里用「增益 + 限幅」迭代：整轨响度推到目标，峰值只做必要削顶。

    限幅器的 limit 放到 -1.4 dB 而不是 -1.0：alimiter 有约 0.1 dB 过冲，
    卡在 -1.0 实测会读到 -0.89，违反 -1 dBTP 的交付口径。
    """
    target = DIALOGUE_TARGET if target is None else target
    cur = src
    for i in range(rounds):
        st = audio.analyze(cur)
        if st.get("error"):
            return {"error": st["error"]}
        delta = target - st["input_i"]
        if abs(delta) <= 0.3 and st["input_tp"] <= audio.MAX_TP:
            break
        delta = max(-18.0, min(max_gain, delta))
        chain = ["volume=%.2fdB" % delta,
                 "alimiter=limit=0.800:level=0"]
        dst = out + ".g%d.wav" % i
        p = subprocess.run(
            [FFMPEG, "-y", "-loglevel", "error", "-i", cur, "-af", ",".join(chain),
             "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", dst],
            capture_output=True, text=True, timeout=300)
        if p.returncode != 0 or not os.path.isfile(dst):
            return {"error": (p.stderr or "")[-300:]}
        if os.path.abspath(cur) != os.path.abspath(src):
            os.remove(cur)
        cur = dst
    if os.path.abspath(cur) != os.path.abspath(out):
        shutil.move(cur, out)
    final = audio.analyze(out)
    # 收尾守门：真峰值还超过 -1 dBTP 就整体降一点（比再过一遍限幅器干净）
    if not final.get("error") and final.get("input_tp", 0) > audio.MAX_TP:
        gain = audio.MAX_TP - final["input_tp"] - 0.15
        subprocess.run(
            [FFMPEG, "-y", "-loglevel", "error", "-i", out, "-af", "volume=%.2fdB" % gain,
             "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", out + ".tp.wav"],
            capture_output=True, text=True, timeout=120)
        if os.path.isfile(out + ".tp.wav"):
            os.replace(out + ".tp.wav", out)
            final = audio.analyze(out)
    return {"lufs": final.get("input_i"), "tp": final.get("input_tp"),
            "error": final.get("error")}


def fit_and_normalize(src, out, target_sec, speed=1.0):
    """对齐镜长 + 两遍响度归一。

    顺序很重要：**先变形，再测响度，再归一**。
    早期把 loudnorm 和 atempo/apad 放同一条链里，linear 模式按变形前的测量值
    给增益，补齐静音后整段响度就掉到 -19.6 LUFS（实测 E01_S02）。
    现在拆成「变形 → 测量 → 归一」三步，最终稳定落在 -18 LUFS。

    - 比镜长多：先 atempo 加速（≤1.15），仍长就淡出裁尾；
    - 比镜长少：尾部补静音（不能让合轨把视频截短）。
    """
    dur = duration_of(src)
    if not dur:
        return None, {"error": "无法读取合成音频时长"}
    tempo = max(1.0, float(speed or 1.0))
    if target_sec and dur > target_sec * 1.02:
        tempo = min(MAX_ATEMPO, max(tempo, dur / max(0.5, target_sec)))
    shaped = out + ".shaped.wav"
    chain = []
    if abs(tempo - 1.0) > 0.005:
        chain.append("atempo=%.4f" % tempo)
    if target_sec:
        chain.append("apad=whole_dur=%.3f" % target_sec)
        chain.append("atrim=0:%.3f" % target_sec)
        # 裁尾/加速后可能有截断的尾音，补 120ms 淡出避免"咔"一声
        chain.append("afade=t=out:st=%.3f:d=0.12" % max(0.0, target_sec - 0.12))
    if chain:
        p = subprocess.run(
            [FFMPEG, "-y", "-loglevel", "error", "-i", src, "-af", ",".join(chain),
             "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", shaped],
            capture_output=True, text=True, timeout=300)
        if p.returncode != 0 or not os.path.isfile(shaped):
            return None, {"error": (p.stderr or "")[-300:]}
    else:
        shutil.copy2(src, shaped)

    norm = _match_loudness(shaped, out)
    if os.path.isfile(shaped):
        os.remove(shaped)
    if norm.get("error"):
        return None, {"error": norm["error"]}
    trimmed = max(0.0, round(dur / max(tempo, 0.001) - (target_sec or dur), 2)) \
        if target_sec else 0.0
    return out, {"tempo": round(tempo, 3), "raw_sec": dur,
                 "target_sec": target_sec, "trimmed_sec": trimmed,
                 "lufs": norm.get("lufs"), "tp": norm.get("tp")}


# ---------------- 单镜配音 ----------------

def folder(project_id, episode_no=None):
    """配音轨落 DATA/dub/<项目>/E01/。按镜的集号分目录，多集项目才不会堆一起。"""
    sub = "E%02d" % int(episode_no) if episode_no else "all"
    return os.path.join(config.DATA, "dub", str(project_id), sub)


def _rel(path):
    return os.path.relpath(path, config.DATA).replace("\\", "/")


def dub_shot(project, shot, force=False, qa=False, cps=None):
    """一镜配音：合成 → 拼接 → 对齐镜长 → 落库。返回结果字典。"""
    pid = project["id"]
    code = shot["code"]
    lines = split_lines(shot.get("dialogue") or "")
    if not lines:
        return {"ok": False, "shot": code, "error": "这一镜没有台词"}

    voices = {}
    missing = set()
    for ln in lines:
        vc = voice.resolve(pid, ln["who"])
        if not vc:
            missing.add(ln["who"] or "（无说话人）")
        else:
            voices[id(ln)] = vc
    if missing:
        return {"ok": False, "shot": code,
                "error": "这些角色还没有参考音：" + "、".join(sorted(missing))}

    out_dir = folder(pid, shot.get("episode_no"))
    os.makedirs(out_dir, exist_ok=True)
    raw_dir = os.path.join(out_dir, "_lines")
    os.makedirs(raw_dir, exist_ok=True)

    items, meta = [], []
    for i, ln in enumerate(lines):
        vc = voices[id(ln)]
        params = voice.params_of(vc)
        items.append({
            "text": ln["text"], "ref_sub": _ref_sub(pid, vc),
            "ref_text": vc.get("ref_text") or "",
            "params": params, "seed": voice.seed_for(vc),
        })
        meta.append({"who": vc["name"], "voice": vc["name"],
                     "text": ln["text"], "est": round(estimate_sec(ln["text"], cps or 5.0), 2),
                     "speed": float(params.get("speed") or 1.0)})

    prefix = "短剧_配音/%s/%s" % (voice.safe_name(pid), code)
    files = tts.synth(items, prefix=prefix)
    ok_files = [f for f in files if f]
    if not ok_files:
        return {"ok": False, "shot": code, "error": "合成失败，没有拿到音频"}

    # 逐句统一成 48k 单声道，再按顺序拼接
    norm = []
    for i, f in enumerate(files):
        if not f:
            norm.append(None)
            continue
        dst = os.path.join(raw_dir, "L%02d.wav" % i)
        norm.append(tts.to_wav(f, dst) or f)

    shot_sec = float(shot.get("seconds") or 0)
    total_speed = max([m["speed"] for m in meta] or [1.0])
    merged = os.path.join(raw_dir, "_merge.wav")
    if not concat_wavs(norm, GAP_SEC, merged):
        return {"ok": False, "shot": code, "error": "拼接失败"}

    out = os.path.join(out_dir, code + ".wav")
    final, info = fit_and_normalize(merged, out, shot_sec or None, speed=total_speed)
    if not final:
        return {"ok": False, "shot": code, "error": "对齐/归一失败: " + str(info.get("error"))}

    secs = duration_of(final)
    qa_res = None
    if qa:
        qa_res = run_qa(final, shot, lines)

    row = {
        "path": _rel(final), "seconds": secs, "shot_seconds": shot_sec,
        "lines": [dict(m, actual=round(duration_of(n), 2) if n else 0)
                  for m, n in zip(meta, norm)],
    }
    # 台词本身装不下（原速就超过镜长）时明确标出来：
    # 这是分镜该改的信号，不是配音该硬压的信号
    need = round(sum(duration_of(n) or 0 for n in norm) + GAP_SEC * max(0, len(norm) - 1), 2)
    row["need_seconds"] = need
    row["overflow"] = round(max(0.0, need - shot_sec), 2) if shot_sec else 0.0
    save_dub(pid, code, shot.get("episode_no"), row, qa_res)
    for f in norm:
        if f and os.path.isfile(f):
            os.remove(f)
    if os.path.isfile(merged):
        os.remove(merged)
    return {"ok": True, "shot": code, "path": row["path"], "seconds": secs,
            "shot_seconds": shot_sec, "line_count": len(meta),
            "items": row["lines"], "info": info, "qa": qa_res}


def save_dub(project_id, code, ep_no, row, qa_res=None):
    """一镜一条，重复配音覆盖旧的（音轨是派生物，不需要留历史）。"""
    cur = db.one("SELECT id FROM dubs WHERE project_id=? AND shot_code=?", (project_id, code))
    ts = db.now()
    lines = json.dumps(row.get("lines") or [], ensure_ascii=False)
    qa = json.dumps(qa_res or {}, ensure_ascii=False)
    if cur:
        db.execute(
            "UPDATE dubs SET lines_json=?, seconds=?, shot_seconds=?, path=?, qa_json=?, "
            "episode_no=?, status='ok', updated_at=? WHERE id=?",
            (lines, row.get("seconds"), row.get("shot_seconds"), row.get("path"),
             qa, ep_no, ts, cur["id"]))
        return cur["id"]
    did = db.new_id("dub")
    db.execute(
        "INSERT INTO dubs(id,project_id,shot_code,episode_no,path,seconds,shot_seconds,"
        "lines_json,status,qa_json,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
        (did, project_id, code, ep_no, row.get("path"), row.get("seconds"),
         row.get("shot_seconds"), lines, "ok", qa, ts, ts))
    return did


def get_dub(project_id, code):
    r = db.one("SELECT * FROM dubs WHERE project_id=? AND shot_code=?", (project_id, code))
    if not r:
        return None
    d = dict(r)
    d["url"] = "/api/file?p=" + (d.get("path") or "")
    try:
        d["lines"] = json.loads(d.get("lines_json") or "[]")
    except Exception:
        d["lines"] = []
    try:
        d["qa"] = json.loads(d.get("qa_json") or "{}")
    except Exception:
        d["qa"] = {}
    return d


# ---------------- 质检 ----------------

def run_qa(path, shot, lines):
    """轻量质检：时长是否装得下、响度是否达标、ASR 是否读对。

    ASR 不是必需的（本机默认没装 whisper 权重），装了就多一道"说的和写的一样吗"，
    没装就只报前两项，不因为缺少可选依赖把整条配音判失败。
    """
    dur = duration_of(path)
    shot_sec = float(shot.get("seconds") or 0)
    stats = audio.analyze(path)
    want = "".join(_PUNCT.sub("", ln["text"]) for ln in lines)
    out = {
        "seconds": dur, "shot_seconds": shot_sec,
        "overflow": round(max(0.0, dur - shot_sec), 2) if shot_sec else 0.0,
        "lufs": stats.get("input_i"), "tp": stats.get("input_tp"),
        "asr": None, "asr_match": None, "asr_error": None,
    }
    if stats.get("error"):
        out["error"] = stats["error"]
    try:
        text = tts.transcribe(path)
        out["asr"] = text
        got = _PUNCT.sub("", text or "")
        out["asr_match"] = _similarity(want, got) if got else 0.0
    except Exception as e:
        out["asr_error"] = str(e)[:200]
    return out


def _similarity(a, b):
    """字符级相似度：TTS 的同音字错误不该被当成"完全不对"。"""
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    # LCS 长度
    prev = [0] * (len(b) + 1)
    for ca in a:
        cur = [0]
        for j, cb in enumerate(b, 1):
            cur.append(prev[j - 1] + 1 if ca == cb else max(prev[j], cur[j - 1]))
        prev = cur
    return round(prev[-1] / max(len(a), len(b)), 3)


# ---------------- 合轨 ----------------

def video_of(project, shot):
    """取这一镜最该配音的画面：优先生产稳定副本，其次最新的预览。

    目录口径有过两次变化（早期按项目 episode、后来按镜的集号、预览不分集），
    这里把几种位置都试一遍，避免"明明出过片却说没有成片"。
    """
    code = shot["code"]
    eps = []
    if shot.get("episode_no"):
        eps.append("E%02d" % int(shot["episode_no"]))
    if project.get("episode"):
        eps.append(str(project["episode"]))
    eps.append(str(project.get("id")))
    for ep in eps:
        prod = os.path.join(config.COMFY_OUTPUT, "短剧", "生产", ep, code + ".mp4")
        if os.path.isfile(prod):
            return prod
    for sub in ("预览",):
        for ep in [""] + eps:
            d = os.path.join(config.COMFY_OUTPUT, "短剧", sub, ep) if ep \
                else os.path.join(config.COMFY_OUTPUT, "短剧", sub)
            if not os.path.isdir(d):
                continue
            cands = [os.path.join(d, f) for f in os.listdir(d)
                     if f.startswith(code) and f.endswith(".mp4")
                     and f != code + ".mp4"]
            if cands:
                return max(cands, key=os.path.getmtime)
    return None


def mux(project, shot, video=None, dub=None):
    """把配音轨换到画面上（只动音轨，画面 copy）。

    输出到 短剧/配音/<EP>/<code>.mp4，不覆盖原片：原片的 H3 原生音轨是
    "口型与气息的参考"，随时可以回去对比或退回。
    """
    pid = project["id"]
    code = shot["code"]
    video = video or video_of(project, shot)
    if not video or not os.path.isfile(video):
        return {"ok": False, "shot": code, "error": "这一镜还没有成片（先出预览或生产）"}
    row = get_dub(pid, code)
    dub_path = dub or (os.path.join(config.DATA, row["path"]) if row else None)
    if not dub_path or not os.path.isfile(dub_path):
        return {"ok": False, "shot": code, "error": "这一镜还没有配音轨"}

    ep = "E%02d" % int(shot["episode_no"]) if shot.get("episode_no") else \
        str(project.get("episode") or project["id"])
    out_dir = os.path.join(config.COMFY_OUTPUT, "短剧", "配音", ep)
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, code + ".mp4")
    p = subprocess.run(
        [FFMPEG, "-y", "-loglevel", "error", "-i", video, "-i", dub_path,
         "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out],
        capture_output=True, text=True, timeout=600)
    if p.returncode != 0 or not os.path.isfile(out):
        return {"ok": False, "shot": code, "error": (p.stderr or "")[-300:]}
    return {"ok": True, "shot": code, "path": _rel_out(out),
            "source": os.path.basename(video), "seconds": duration_of(out)}


def _rel_out(path):
    return os.path.relpath(path, config.COMFY_OUTPUT).replace("\\", "/")


def muxed_url(project, shot):
    eps = []
    if shot.get("episode_no"):
        eps.append("E%02d" % int(shot["episode_no"]))
    if project.get("episode"):
        eps.append(str(project["episode"]))
    eps.append(str(project.get("id")))
    for ep in eps:
        p = os.path.join(config.COMFY_OUTPUT, "短剧", "配音", ep, shot["code"] + ".mp4")
        if os.path.isfile(p):
            return "/api/file?p=" + _rel_out(p)
    return None


# ---------------- 批量作业 ----------------

def _set_job(job_id, **fields):
    if not fields:
        return
    cols = ", ".join("%s=?" % k for k in fields)
    db.execute("UPDATE dub_jobs SET %s, updated_at=? WHERE id=?" % cols,
               tuple(fields.values()) + (db.now(), job_id))


def start_job(project_id, episode_no=None, codes=None, mode="dub", mux_after=True,
              qa=False):
    """批量配音。一次只允许一个作业（ComfyUI 本来就是单队列）。"""
    with _job_lock:
        running = db.one("SELECT * FROM dub_jobs WHERE project_id=? AND status IN "
                         "('queued','running')", (project_id,))
        if running:
            return {"ok": False, "error": "已有一条配音作业在跑", "job": running}
        project = db.one("SELECT * FROM projects WHERE id=?", (project_id,))
        if not project:
            return {"ok": False, "error": "项目不存在"}
        shots = db.rows(
            "SELECT * FROM shots WHERE project_id=?" + (" AND episode_no=?" if episode_no else "")
            + " ORDER BY code",
            (project_id, int(episode_no)) if episode_no else (project_id,))
        if codes:
            want = set(codes)
            shots = [s for s in shots if s["code"] in want]
        shots = [s for s in shots if (s.get("dialogue") or "").strip()]
        if not shots:
            return {"ok": False, "error": "没有带台词的镜头可配音"}
        job_id = db.new_id("djob")
        ts = db.now()
        db.execute(
            "INSERT INTO dub_jobs(id,project_id,episode_no,mode,status,total,done,failed,"
            "current,message,params_json,cancel,created_at,updated_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (job_id, project_id, episode_no, mode, "queued", len(shots), 0, 0, "",
             "等待开始", json.dumps({"mux": bool(mux_after), "qa": bool(qa),
                                     "codes": [s["code"] for s in shots]},
                                    ensure_ascii=False), 0, ts, ts))
        t = threading.Thread(target=_run_job, name="dub-" + job_id, daemon=True,
                             args=(job_id, project, shots, mux_after, qa))
        _active.update({"thread": t, "job_id": job_id})
        t.start()
        return {"ok": True, "job_id": job_id, "total": len(shots)}


def _cancelled(job_id):
    row = db.one("SELECT cancel FROM dub_jobs WHERE id=?", (job_id,))
    return bool(row and row.get("cancel"))


def _run_job(job_id, project, shots, mux_after, qa):
    pid = project["id"]
    ok = bad = 0
    _set_job(job_id, status="running", message="开始配音")
    cps = _pace(pid)
    for i, shot in enumerate(shots, 1):
        if _cancelled(job_id):
            _set_job(job_id, status="cancelled", message="已取消",
                     finished_at=db.now())
            db.audit("dub_cancelled", pid, job_id, {"done": ok, "failed": bad})
            return
        code = shot["code"]
        _set_job(job_id, current=code, message="第 %d/%d 镜：%s" % (i, len(shots), code))
        try:
            r = dub_shot(project, shot, qa=qa, cps=cps)
            if not r.get("ok"):
                raise RuntimeError(r.get("error") or "未知错误")
            if mux_after:
                m = mux(project, shot)
                if not m.get("ok"):
                    # 还没有成片不算配音失败：音轨已生成，等出片后再合
                    db.audit("dub_mux_skipped", pid, job_id,
                             {"shot": code, "reason": m.get("error")})
            ok += 1
        except Exception as e:
            bad += 1
            db.audit("dub_item_failed", pid, job_id, {"shot": code, "error": str(e)[:300]})
        _set_job(job_id, done=ok, failed=bad)
    _set_job(job_id, status="done", current="", finished_at=db.now(),
             message="完成：成功 %d 镜，失败 %d 镜" % (ok, bad))
    db.audit("dub_done", pid, job_id, {"ok": ok, "failed": bad})


def _pace(project_id):
    from . import native_audio
    try:
        return float(native_audio.pace_of(project_id).get("cps") or 5.0)
    except Exception:
        return 5.0


def job_status(project_id):
    row = db.one("SELECT * FROM dub_jobs WHERE project_id=? ORDER BY created_at DESC LIMIT 1",
                 (project_id,))
    if not row:
        return None
    d = dict(row)
    d["percent"] = round(100.0 * (d.get("done") or 0) / max(1, d.get("total") or 1), 1)
    return d


def cancel_job(project_id):
    row = db.one("SELECT * FROM dub_jobs WHERE project_id=? ORDER BY created_at DESC LIMIT 1",
                 (project_id,))
    if not row or row.get("status") not in ("queued", "running"):
        return {"ok": False, "error": "没有在跑的配音作业"}
    db.execute("UPDATE dub_jobs SET cancel=1, updated_at=? WHERE id=?", (db.now(), row["id"]))
    return {"ok": True, "job_id": row["id"]}


def plan(project_id, episode_no=None):
    """配音预检：哪些镜有台词、哪些角色缺参考音、预计时长与句数。"""
    voice_rows = {v["name"]: v for v in voice.list_of(project_id)}
    shots = db.rows(
        "SELECT * FROM shots WHERE project_id=?" + (" AND episode_no=?" if episode_no else "")
        + " ORDER BY code", (project_id, int(episode_no)) if episode_no else (project_id,))
    cps = _pace(project_id)
    items, missing = [], {}
    for s in shots:
        lines = split_lines(s.get("dialogue") or "")
        if not lines:
            continue
        who = sorted({ln["who"] or "（无说话人）" for ln in lines})
        lack = []
        for w in who:
            vc = voice_rows.get(w)
            if not vc or not vc.get("ready"):
                lack.append(w)
                missing[w] = missing.get(w, 0) + 1
        items.append({
            "code": s["code"], "episode_no": s.get("episode_no"),
            "seconds": s.get("seconds"), "lines": len(lines),
            "speakers": who, "missing": lack,
            "est": round(sum(estimate_sec(ln["text"], cps) for ln in lines), 2),
            "dub": get_dub(project_id, s["code"]),
            "muxed": bool(muxed_url({"id": project_id}, s)),
        })
    return {
        "total": len(items), "seconds": round(sum(i["est"] for i in items), 1),
        "lines": sum(i["lines"] for i in items),
        "missing": missing, "cps": cps, "items": items,
        "voices": voice.summary(project_id), "job": job_status(project_id),
    }
