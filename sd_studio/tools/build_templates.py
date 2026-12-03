"""Build ComfyUI API-format templates from the verified UI workflows.

Run once when a template needs to be refreshed:
    python tools/build_templates.py
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF = r"C:\Users\Administrator\ComfyUI-Installs\ComfyUI\ComfyUI\user\default\workflows\短剧生产链"
TPL = os.path.join(ROOT, "templates")
COMFY = "http://127.0.0.1:8188"

LINK_ONLY = {
    "MODEL", "CLIP", "VAE", "LATENT", "CONDITIONING", "IMAGE", "MASK",
    "AUDIO", "VIDEO", "H3_COND_BATCH", "H3_COND_NAMES", "INT", "FLOAT",
} - {"INT", "FLOAT"}  # INT/FLOAT can be widgets; only excluded when linked.


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def object_info():
    try:
        with urllib.request.urlopen(COMFY + "/object_info", timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        cache = os.path.join(os.environ.get("TEMP", "/tmp"), "comfy_object_info_live.json")
        if os.path.exists(cache):
            return load(cache)
        raise RuntimeError("无法获取 ComfyUI /object_info")


def learn_widget_map(oi):
    learned = {}
    pairs = [
        ("02_预编码_E01.json", "02_预编码_E01.api.json"),
        ("03_批量生成_E01.json", "03_批量生成_E01.api.json"),
    ]
    for ui_fn, api_fn in pairs:
        ui = load(os.path.join(WF, ui_fn))
        api = load(os.path.join(WF, api_fn))["prompt"]
        ui_nodes = {str(n["id"]): n for n in ui["nodes"]}
        for nid, node in api.items():
            un = ui_nodes.get(nid)
            if not un:
                continue
            wv = un.get("widgets_values")
            if not isinstance(wv, list):
                continue
            used, mapping = set(), {}
            for idx, w in enumerate(wv):
                for k, v in node["inputs"].items():
                    if k in used or isinstance(v, list):
                        continue
                    if type(v) is type(w) and v == w:
                        used.add(k)
                        mapping[idx] = k
                        break
            learned.setdefault(un["type"], []).append(mapping)
    result = {}
    for t, maps in learned.items():
        length = max((max(m.keys()) + 1) if m else 0 for m in maps)
        seq = []
        for i in range(length):
            votes = [m[i] for m in maps if i in m]
            seq.append(max(set(votes), key=votes.count) if votes else None)
        result[t] = seq
    return result


def fallback_keys(node_type, filled, oi):
    spec = oi.get(node_type, {}).get("input", {})
    keys = list(spec.get("required", {})) + list(spec.get("optional", {}))
    out = []
    for k in keys:
        if k in filled:
            continue
        raw = spec.get("required", {}).get(k) or spec.get("optional", {}).get(k)
        typ = raw[0] if isinstance(raw, list) and raw else ""
        if typ in LINK_ONLY:
            continue
        out.append(k)
    return out


def convert_ui(ui, widget_map, oi):
    links = {l[0]: l for l in ui.get("links", [])}
    prompt = {}
    for n in ui["nodes"]:
        t = n.get("type", "")
        if not t or t.startswith("UUID") or n.get("mode") in (2, 4):
            continue
        nid = str(n["id"])
        inputs = {}
        for i in n.get("inputs", []):
            link = links.get(i.get("link"))
            if link:
                inputs[i["name"]] = [str(link[1]), link[2]]
        wv = n.get("widgets_values")
        if isinstance(wv, list):
            seq = widget_map.get(t)
            if seq is None:
                seq = fallback_keys(t, set(inputs), oi)
            for idx, val in enumerate(wv):
                if idx < len(seq) and seq[idx]:
                    inputs[seq[idx]] = val
        prompt[nid] = {
            "class_type": t,
            "inputs": inputs,
            "_meta": {"title": n.get("title", t)},
        }
    return {"prompt": prompt}


def patch_batch(api):
    p = api["prompt"]
    p["8"]["inputs"]["shots"] = ",".join(p["8"]["inputs"]["shots"])
    p["6"]["inputs"]["steps"] = 20
    p["6"]["_meta"]["title"] = "调度器 simple / 20 步（生产档）"
    p["11"]["inputs"]["prefix"] = "短剧/生产"
    p["11"]["_meta"]["title"] = "输出路径 短剧/生产"
    p["19"]["_meta"]["title"] = "保存 mp4 短剧/生产"
    p.pop("__api_note__", None)
    return api


def main():
    os.makedirs(TPL, exist_ok=True)
    oi = object_info()
    wmap = learn_widget_map(oi)

    preview = convert_ui(load(os.path.join(WF, "05_预览_Pika6步_384x672.json")), wmap, oi)
    save(os.path.join(TPL, "preview_pika6.api.json"), preview)

    preencode = load(os.path.join(WF, "02_预编码_E01.api.json"))
    save(os.path.join(TPL, "production_preencode.api.json"), preencode)

    batch = patch_batch(load(os.path.join(WF, "03_批量生成_E01.api.json")))
    save(os.path.join(TPL, "production_batch.api.json"), batch)

    patchmap = {
        "preview_pika6": {
            "prompt": ["8", "value"],
            "ref_a": ["6", "image"],
            "ref_b": ["7", "image"],
            "seconds": ["10", "value"],
            "seed": ["17", "noise_seed"],
            "output": ["22", "filename_prefix"],
            "width": ["11", "value"],
            "height": ["12", "value"],
        },
        "production_preencode": {
            "ref_a": ["7", "image"],
            "ref_b": ["5", "image"],
            "ref_scene": ["6", "image"],
            "shot_prompt": "102+5*i",
            "shot_seconds": "100+5*i",
            "shot_filename": "104+5*i",
            "i_from": 0,
        },
        "production_batch": {
            "shots": ["8", "shots"],
            "total": ["9", "total"],
            "steps": ["6", "steps"],
            "prefix": ["11", "prefix"],
        },
    }
    save(os.path.join(TPL, "patchmap.json"), patchmap)

    for fn in ("preview_pika6.api.json", "production_preencode.api.json", "production_batch.api.json"):
        data = load(os.path.join(TPL, fn))
        print(fn, "nodes=", len(data["prompt"]))
    print("preview key nodes:")
    for nid in ("8", "11", "12", "13", "16", "17", "22"):
        print(" ", nid, json.dumps(preview["prompt"][nid]["inputs"], ensure_ascii=False)[:160])


if __name__ == "__main__":
    main()
