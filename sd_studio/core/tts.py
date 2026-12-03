"""Breeze-TTS-2 的 ComfyUI 调用层：声音设计 / 零样本克隆 / 人声分离 / 回读。

本机没有独立的 TTS 服务，Breeze-TTS-2 是以 ComfyUI 自定义节点的形式提供的
（`ComfyUI-Breeze-TTS-2`）。所以这里做两件事：

1. 用代码搭 API 工作流（与 firstframe 一致：算工作流 + 收结果，排队交给 ComfyUI）；
2. 同步等结果——TTS 是秒级任务，没有必要再套一层任务表轮询。

节点事实（2026-12-02 从 /object_info 读到，本机 ComfyUI 0.46.x）：

    BreezeTTS2LoadModel(model, dtype, device, attention, decode_mode)
    BreezeTTS2VoiceDesign(breeze_model, text, instruction, cfg, temperature, …)
    BreezeTTS2VoiceClone(breeze_model, text, reference_audio, reference_text, …)
    InworldVoiceIsolate(audio) -> (vocals, background)
    BreezeWhisperTranscribe(audio) -> (audio, transcript)

关键纪律：**一条 prompt 只放一镜的几句台词**。同一个人物的多句共用一个
LoadModel，模型只加载一次；换成"一句一提交"会让 ComfyUI 反复换模型，
在 H3 占着显存时尤其慢。一镜一 prompt 也让失败重试的粒度正好对得上分镜。
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import time

from . import comfy, compiler, config, voice

FFMPEG = shutil.which("ffmpeg")
MODEL = "int8 hybrid (recommended)"

# 单条合成最长等待：排队在 H3 后面时可能要几分钟
TIMEOUT = float(os.environ.get("SD_STUDIO_TTS_TIMEOUT", "900"))
POLL = 1.5

_KEEP = re.compile(r"[\\/:*?\"<>|\s]+")


def _prefix(name):
    """ComfyUI 输出前缀：只允许字母数字/中文/_-/。"""
    return _KEEP.sub("_", str(name or "tts")).strip("_") or "tts"


def _model_node():
    return {
        "class_type": "BreezeTTS2LoadModel",
        "inputs": {
            "model": MODEL, "dtype": "auto", "device": "auto",
            "attention": "auto", "decode_mode": "eager",
            # 本机权重已就位，禁止联网下载：断网时卡住比报错更难查
            "download_if_missing": False,
        },
    }


def _clone_inputs(model_id, text, ref_node, ref_text, p, seed):
    return {
        "breeze_model": [model_id, 0],
        "text": text,
        "reference_audio": [ref_node, 0],
        "reference_text": ref_text or "",
        "cfg_scale": float(p.get("cfg", 2.0)),
        "max_new_tokens": int(p.get("max_new_tokens", 900)),
        "temperature": float(p.get("temperature", 0.9)),
        "top_k": int(p.get("top_k", 50)),
        "top_p": float(p.get("top_p", 1.0)),
        "repetition_penalty": float(p.get("repetition_penalty", 1.1)),
        "depth_temperature": float(p.get("depth_temperature", p.get("temperature", 0.9))),
        "depth_top_k": int(p.get("depth_top_k", 50)),
        "depth_top_p": float(p.get("depth_top_p", 1.0)),
        "seed": int(seed),
    }


def build_design(text, instruction, params=None, seed=0, prefix="配音/设计"):
    p = dict(params or {})
    return {"prompt": {
        "1": _model_node(),
        "2": {"class_type": "BreezeTTS2VoiceDesign", "inputs": {
            "breeze_model": ["1", 0],
            "text": text,
            "instruction": instruction,
            "cfg_scale": float(p.get("cfg", 2.0)),
            "max_new_tokens": int(p.get("max_new_tokens", 900)),
            "temperature": float(p.get("temperature", 0.9)),
            "top_k": int(p.get("top_k", 50)),
            "top_p": float(p.get("top_p", 1.0)),
            "repetition_penalty": float(p.get("repetition_penalty", 1.1)),
            "depth_temperature": float(p.get("depth_temperature", p.get("temperature", 0.9))),
            "depth_top_k": int(p.get("depth_top_k", 50)),
            "depth_top_p": float(p.get("depth_top_p", 1.0)),
            "seed": int(seed),
        }},
        "3": {"class_type": "SaveAudio", "inputs": {
            "audio": ["2", 0], "filename_prefix": prefix}},
    }, "_sd_studio": {"kind": "tts_design", "lines": 1}}


def build_clone(items, prefix="配音/轨"):
    """一镜的若干句 → 一张工作流。

    items: [{text, ref_sub, ref_text, params, seed}]
    ref_sub: 已上传到 ComfyUI input 的相对路径（如 配音/ref/魏清禾.wav）
    """
    nodes = {"1": _model_node()}
    mapping = {}
    nid = 2
    for i, it in enumerate(items):
        ref_id, clone_id, save_id = str(nid), str(nid + 1), str(nid + 2)
        nid += 3
        nodes[ref_id] = {"class_type": "LoadAudio", "inputs": {"audio": it["ref_sub"]}}
        nodes[clone_id] = {"class_type": "BreezeTTS2VoiceClone",
                           "inputs": _clone_inputs("1", it["text"], ref_id,
                                                   it.get("ref_text"), it.get("params") or {},
                                                   it.get("seed", 0))}
        nodes[save_id] = {"class_type": "SaveAudio", "inputs": {
            "audio": [clone_id, 0], "filename_prefix": "%s/L%02d" % (prefix, i)}}
        mapping[str(i)] = save_id
    return {"prompt": nodes,
            "_sd_studio": {"kind": "tts_clone", "lines": len(items), "slots": mapping}}


def build_isolate(audio_sub, prefix="配音/分离"):
    return {"prompt": {
        "1": {"class_type": "LoadAudio", "inputs": {"audio": audio_sub}},
        "2": {"class_type": "InworldVoiceIsolate", "inputs": {"audio": ["1", 0]}},
        "3": {"class_type": "SaveAudio", "inputs": {
            "audio": ["2", 0], "filename_prefix": prefix}},
    }, "_sd_studio": {"kind": "tts_isolate"}}


def build_transcribe(audio_sub, prefix="配音/回读"):
    return {"prompt": {
        "1": {"class_type": "LoadAudio", "inputs": {"audio": audio_sub}},
        "2": {"class_type": "BreezeWhisperTranscribe", "inputs": {
            "audio": ["1", 0], "model": "whisper-large-v3-turbo", "dtype": "auto",
            "language": "chinese", "task": "transcribe", "chunk_length_s": 30,
            "download_if_missing": False}},
        "3": {"class_type": "SaveText", "inputs": {
            "text": ["2", 1], "filename_prefix": prefix, "format": "txt"}},
    }, "_sd_studio": {"kind": "tts_transcribe"}}


# ---------------- 提交与收结果 ----------------

def run(api, timeout=TIMEOUT, label=""):
    """同步跑完一张工作流，返回 ComfyUI 的 outputs。失败抛 RuntimeError。"""
    ok, errors = compiler.validate_prompt(api, comfy.object_info())
    if not ok:
        raise RuntimeError("工作流校验失败: " + "；".join(errors[:4]))
    submitted = comfy.submit(api, client_id="sd_studio_tts")
    pid = submitted["prompt_id"]
    t0 = time.time()
    while time.time() - t0 < timeout:
        done, state, outputs, err = comfy.history_status(pid)
        if done:
            if state == "success":
                return outputs
            raise RuntimeError("%s 失败(%s): %s" % (label or "TTS", state, (err or "")[:400]))
        time.sleep(POLL)
    raise RuntimeError("%s 超时（%.0f 秒）" % (label or "TTS", timeout))


def _audio_files(outputs, save_ids):
    """从 outputs 里按节点顺序取音频文件绝对路径。"""
    out = []
    for sid in save_ids:
        block = (outputs or {}).get(sid) or {}
        items = block.get("audio") or []
        if not items:
            out.append(None)
            continue
        it = items[-1]
        rel = os.path.join(it.get("subfolder") or "", it.get("filename") or "")
        out.append(os.path.join(config.COMFY_OUTPUT, rel) if it.get("filename") else None)
    return out


def to_wav(src, dst=None, sr=48000):
    """统一成 48k 单声道 wav：拼接要求同格式，Breeze 内部也是 48k 单声道。"""
    if not FFMPEG or not src or not os.path.isfile(src):
        return None
    dst = dst or (os.path.splitext(src)[0] + ".wav")
    p = subprocess.run(
        [FFMPEG, "-y", "-loglevel", "error", "-i", src, "-ac", "1", "-ar", str(sr),
         "-c:a", "pcm_s16le", dst],
        capture_output=True, text=True, timeout=180,
    )
    return dst if p.returncode == 0 and os.path.isfile(dst) else None


def upload(path, subfolder="配音/ref", name=None):
    """把本地音频送进 ComfyUI input，返回 LoadAudio 需要的相对路径。"""
    if not os.path.isfile(path):
        raise RuntimeError("文件不存在: " + path)
    res = comfy.upload_image(path, subfolder=subfolder, overwrite=True,
                             name=name or os.path.basename(path))
    sub = (res or {}).get("subfolder") or subfolder
    fn = (res or {}).get("name") or name
    return "%s/%s" % (sub, fn) if sub else fn


def design(text, instruction, params=None, seed=0, prefix="配音/设计"):
    api = build_design(text, instruction, params, seed, prefix)
    outputs = run(api, label="声音设计")
    files = _audio_files(outputs, ["3"])
    return files[0] if files else None


def synth(items, prefix="配音/轨", timeout=TIMEOUT):
    """一镜多句一次合成。返回与 items 等长的本地 wav 路径列表（None=失败）。"""
    if not items:
        return []
    api = build_clone(items, prefix)
    outputs = run(api, timeout=timeout, label="配音合成")
    ids = [api["_sd_studio"]["slots"][str(i)] for i in range(len(items))]
    raw = _audio_files(outputs, ids)
    out = []
    for i, f in enumerate(raw):
        if not f:
            out.append(None)
            continue
        wav = os.path.join(os.path.dirname(f), "L%02d.wav" % i)
        out.append(to_wav(f, wav))
    return out


def isolate(path, dst=None, prefix="配音/分离"):
    sub = upload(path, subfolder="配音/isolate")
    api = build_isolate(sub, prefix)
    outputs = run(api, label="人声分离")
    files = _audio_files(outputs, ["3"])
    if not files or not files[0]:
        return None
    return to_wav(files[0], dst)


def transcribe(path, prefix="配音/回读"):
    sub = upload(path, subfolder="配音/asr")
    api = build_transcribe(sub, prefix)
    outputs = run(api, label="语音回读")
    # SaveText 落 .txt；history 里也可能直接带文本，两条路都试
    block = (outputs or {}).get("3") or {}
    for key in ("text", "string", "result"):
        v = block.get(key)
        if isinstance(v, list) and v and isinstance(v[0], str) and len(v[0]) > 1:
            return v[0].strip()
    folder = os.path.join(config.COMFY_OUTPUT, "配音", "回读")
    if os.path.isdir(folder):
        cands = [os.path.join(folder, f) for f in os.listdir(folder) if f.endswith(".txt")]
        if cands:
            newest = max(cands, key=os.path.getmtime)
            try:
                with open(newest, encoding="utf-8") as f:
                    return f.read().strip()
            except Exception:
                return ""
    return ""


def prepare_reference(project_id, name, src=None, isolate_first=True):
    """把一条音频准备成角色母版：可选先做人声分离，再落盘成参考音。

    参考音必须干净（无背景音乐/环境声），否则克隆会把噪声一起学进去。
    本机现成的 InworldVoiceIsolate 正好干这件事；分离不出来就退回原音。
    """
    src = src or voice.ref_abs(project_id, name)
    if not os.path.isfile(src):
        raise RuntimeError("参考音不存在: " + src)
    cleaned = None
    if isolate_first:
        try:
            cleaned = isolate(src, os.path.join(voice.folder(project_id),
                                                voice.safe_name(name) + ".vocals.wav"))
        except Exception:
            cleaned = None
    return cleaned or src
