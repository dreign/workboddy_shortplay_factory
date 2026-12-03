# MiniMax H3 提示词白皮书

> 版本：v1.0 · 2026-12-04
> 覆盖面：① MiniMax 官方 H3 提示词规则（2026-12-04 联网检索核对）；② 社区/分镜 skill 的方言约定；③ **本系统 sd_studio 实际使用的模板与踩坑规则**。
> 关联：[剧本到分镜设计详解.md](剧本到分镜设计详解.md)、[ComfyUI工作流与测试记录.md](ComfyUI工作流与测试记录.md)、[项目技术说明.md](项目技术说明.md)

---

## 0. 为什么单列一份白皮书

H3 把**画面、对白、音乐、音效在同一遍里联合生成**（native stereo、原生多镜头）。提示词不是"画面描述 + 一句台词"，而是带结构的多模态脚本。写错格式有两个直接后果：

1. **画面烧字幕**：`<d>` 外的中文元指令/时间窗数字会被画成乱码字幕。
2. **台词念错**：`<d>` 内的非台词文字（角色名、括注、语气词）会被逐字念出来。

本系统的 `PROMPT_VERSION=2` 就是为这套"干净版"口径设立的版本号。

## 1. 官方模型与提示词结构

### 1.1 模型规格（官方）

- H3-Base 33B；原生分辨率短边 **768**；时长 **4–15 秒任意整数**（不是只有 5/10/15）；24fps；32kHz 原生立体声。
- 2K 通过 `H3-Regenerate-2K`（context regeneration，非传统超分）；`H3-Context-IR` 做多模态提示词增强但不生成视频，且仍需独立传 duration。
- 生成方式：文生 / 首帧 / 首尾帧 / 参考（reference）。**首/尾帧输入与 reference 输入互斥**。

### 1.2 三段结构（Base / 首帧 / 首尾帧）

```text
integrated_multimodal_description: [Shot 1] ...
overall_soundscape: ...
non_diegetic_music: ...
```

- 按 `[Shot 1]`、`[Shot 2]` 写画面、动作、说话人、逐字对白、同步声音；单镜也保留 `[Shot 1]`。
- 第一镜不加切镜时间戳；后续切镜 `[Shot 2] At 00:03.500, ...`，时间递增且落在时长内。切点有小样本偏差，要精确需剪辑调整。
- `overall_soundscape`：1–4 句英文，写环境声/物理音效/非语言人声（风雨、脚步、衣物、呼吸、笑声）；**不重复对白与角色能听到的音乐**；完全静音才写 `N/A`。
- `non_diegetic_music`：1–3 句，写乐器/速度/节奏/力度变化，**不用抽象情绪词**；没有配乐写 `N/A`（不要留空让模型补乐）。角色能听到的音乐（收音机、场景歌手）属于 diegetic，写进主描述。

### 1.3 六段结构（Full-reference：有任何 reference_image/video/audio 时）

```text
subject_definitions: ...
summary: ...
retention_analysis: ...
detailed_description: [Shot 1] ...
overall_soundscape: ...
non_diegetic_music: ...
```

- 六段是**一条提示词一次整体提交**，不是六次生成。
- 素材标签 `<Picture N>` / `<Video N>` / `<Audio N>` / `<Subject N>`，按本镜输入参考图**顺序**递增；生产端与文档编号必须一致，不一致时接口不报错但模型收到矛盾说明。
- 保留强度：视觉 `fully_preserved / partially_preserved / attribute_transfer / weak_reference`；音频 `fully_copy / partially_copy / reference / weak_reference`。
- 每张图只负责一件事：起始帧锚构图/姿态，身份图锚长相体态，地理图锚空间关系，造型图锚服装损污——不要互相越界。
- 上限：一次最多 1 首帧 + 1 尾帧 + 9 reference_image + 3 reference_video + 3 reference_audio；视频/音频每段 2–15s 且各自合计 ≤15s。

## 2. 官方对话规则（核心中的核心）

### 2.1 `<d>` 标签

- 说话人使用稳定 ID `(S1)`、`(S2)`，多人同说用 `(S1,S2)`；不发声的角色不给 ID。
- **ID、音色、语气、说话方式、动作一律写在 `<d>` 外**；`<d>` 内**只放语言标签 + 逐字台词**。
- 台词原样保留每个词与标点，不翻译、不改写。中文用 `[Chinese]`，英文用 `[English]`。

```text
The young woman with a quiet, breathy voice (S1) says: <d>[English] I get off at the next station.</d>
The two children (S1,S2) shout together, <d>[English] Wait for us!</d>
```

### 2.2 画外音

固定句式 `says in an off-screen voiceover`，且 `<d>` 块之后**紧跟一句**对应画面角色嘴唇闭合：

```text
The man (S1) says in an off-screen voiceover: <d>[English] I still remember that road.</d> while his lips remain completely closed.
```

### 2.3 跨镜与截断

- 台词/歌词跨切镜：两边用 `<scenetrans>`，并声明声音连续（`continues seamlessly across the cut` 等）。
- 视频结束时有意截断发声：用 `<cutoff>`（只用于剧本要求的截断，不用于掩盖装不下）。

### 2.4 画内文字

画面中真实可见的招牌/标签/字幕/霓虹，用**英文双引号**原样引用：

```text
A red neon sign reading "营业中" glows above the doorway.
```

> 双引号是给"画面上能看到的字"的，**不是包台词的**。把台词塞进双引号是本系统早期烧字幕事故的成因之一。

## 3. 对白容量与自然语速

- H3 官方**没有独立 speech_rate 参数**，也没公布"中文每秒固定几字"的可靠公式。社区小样本参考约 **4.1 个可发声字/秒**（本系统按项目语速锁 4.2–5.0 估算）。
- 语速描述与音色放 `<d>` 外；**仅追加"自然语速"无法补上缺失的发声时间**——物理提速靠短句分段 + 合适镜长。
- 本系统口径：一条 cue ≤ `cps × 4.2` 字（5 字/秒时 21 字 ≈ 4.2s），夹在 16–26 字；镜长 5–10s、`max(台词秒, 画面秒)`、0.5s 向上取整；同镜多轮对白**累加**。
- 选模式由本镜输入参考图的**用途组合**决定，不由"想不想用多模态"决定。

## 4. 本系统 sd_studio 实际模板

### 4.1 编译出的提示词（`compiler.build_prompt_text`）

按顺序拼接：

```
① 时代锁中文前缀（era_lock.prefix_zh，压过正文任何年代暗示）
② 项目风格前缀 style_prefix
③ 参考锁定行：使用<Picture 1>锁定角色A，<Picture 2>锁定角色B（可加 Picture 3 锁场景）
④ 画面无字正向约束：画面干净通透，画面内不出现任何可读文字、字幕、水印与名条
⑤ 机位/打光英文前缀（lookdev.prefix_en，配置时才有）
⑥ CUT 1（0-{sec}s）：{body}
⑦ 每行台词：台词：<d>{纯台词}</d>
⑧ overall_soundscape: {sound}
⑨ non_diegetic_music: 无配乐，仅保留环境音与音效
```

### 4.2 台词行生成（`native_audio.speech_lines`）

- 输入是 `dialogue_cues()` 切好的短句；认出"角色名："前缀后**只取冒号后的纯台词**。
- 输出固定 `台词：<d>%s</d>`，**不带**角色名、时间窗数字、括注、语气词、收尾说明。
- 语速靠 `dialogue_cues` 短句分段 + duration 控制物理提速；音色用 H3 原生，不再用中文描述"指挥"音色。
- `speakers/pace` 配置层保留给未来 TTS 替换音轨方案。

### 4.3 cue 切分（`compiler.dialogue_cues`）

1. 用 `_SPEAKER` 认每一轮"说话人："，要求前面是行首/句末标点/空白（正文里的冒号不误判）。
2. 按 `。！？…；` 断句，`_CLAUSE_SPLIT` 处理逗号。
3. 贪心合并相邻短句到 `max_chars`；**单句超限不硬切**（念一半断句比稍长一句更伤节奏）。
4. `cue_chars(cps)` = `clamp(round(cps×4.2), 16, 26)`。

### 4.4 首帧提示词（`firstframe.prompt_text`）

风格前缀 + 竖屏单帧 + 镜头内容 + 景别机位 + 参考图锁定行（`lock_line` 说明第几张是谁、必须保持一致）+ 时代锁中文前缀。首帧用中文是因为 Qwen-Image 对中文风格描述响应好；视频用英文锚是因为 H3 会把中文元指令念出来。

## 5. 烧字/念错事故成因与规避（本项目实测）

| 事故 | 成因 | 规避 |
|---|---|---|
| 画面出现乱码字幕 | `<d>` 外塞了角色名/时间窗外置数字括注/中文元指令长句 | 全部移到 `<d>` 外只放画面描述；数字时间窗删掉 |
| 台词被念错 | `<d>` 内混进了说话人前缀、动作提示、情绪括注 | `<d>` 内只留纯台词；`PROMPT_VERSION=2` 强制重跑 |
| 画面烧出"字幕/文字" | 剧本里写"文字投屏/浮现文字"，与无字约束冲突 | `storyboard._strip_text_hints` 剔除；正向无字约束压住 |
| 音效字段错位 | `】9:16，近景…【啪嗒，落地音效` 被当画面描述 | `_note_kind` 按 `_SOUND_RE` 归类为 sfx |
| 中文时代词被念出来 | 中文时代锁进了 H3 视频提示词正文 | 视频用英文锚 `era_lock.prefix_en` |
| 场景图把夜戏带成白天/空镜 | 亮底定妆图 + 场景图参考槽权重过高 | `USE_SCENE_REF=0`，地点锚 + 虚化背景写进提示词 |
| 非画内配乐漏写 | `non_diegetic_music` 留空 | 一律显式写 `无配乐，仅保留环境音与音效` 或 `N/A` |

## 6. 检查清单（提交前）

- [ ] `<d>` 内只有语言标签/纯台词，无角色名、无时间数字、无中文元指令。
- [ ] 台词逐字保留原文与标点；说话人 ID 稳定、不发声者不给 ID。
- [ ] 画外音用固定句式 + 紧跟"嘴唇闭合"说明。
- [ ] 每条 cue ≤ `cps×4.2` 字；同镜多轮对白累加后仍 ≤ 镜长。
- [ ] 画面无字约束行存在；画内可见文字用英文双引号原样引用。
- [ ] `overall_soundscape` 不重复对白；`non_diegetic_music` 显式写 N/A 或配乐。
- [ ] 多图时按槽位顺序编号 `<Picture N>`，`retention_analysis` 每张图职责单一。
- [ ] 时长 4–15s 且与分镜秒数一致；首/尾帧与 reference 不混用。
- [ ] 跑 `/api/projects/<id>/promptlint?episode_no=` 通过（本项目只读体检，覆盖 `<d>` 配对/纯度、逐字覆盖、cue 字数、无字约束、音场行、CUT 秒数、参考锁定、台词时长）。

## 7. 参考来源

- 官方：MiniMax-H3 `skills/h3-prompt-writing/references/base-en.txt`、`ref-en.txt`；`minimax.io/news/minimax-h3-open-source`；`minimax.io/blog/minimax-h3`。
- 官方 API：`platform.minimax.io/docs/api-reference/video-generation-v2-create`、`.../h3-context-ir`、`.../regeneration`。
- 社区方言：`zenstory-ai/drama-skills` 与 `cnproduct/drama-skills` 的 `minimax-h3.md`；本项目分镜 skill `ai-short-drama-storyboard-prompt` V3。
- 本项目：`sd_studio/core/{compiler,native_audio,firstframe,era_lock,storyboard,promptlint}.py`、`H3视频生成路径测试报告.md`、历史事故记录。
