# 本机 ComfyUI 缺口盘点（短剧产线视角）

> 盘点时间：2026-11-29 · 方法：读取运行中的 ComfyUI（`127.0.0.1:8188`）节点注册表 + 扫描 118 个工作流 JSON 的节点/模型引用 + 核对磁盘实际权重文件 + 启动日志。
>
> **更新（同日 14:27）**：用户确定主线为「图像 Qwen2.1-Turbo + 视频 MiniMaxH3，放弃 LTX」。下表 P2 中 Qwen2.1-Turbo 相关缺失已全部从 `hf-mirror.com` 下载安装并校验通过；完整主线操作见 `主线工作流程说明_Qwen21图像+H3视频.md`。LTX、FlashVSR、TE/GGUF 变体按用户决定不再纳入。
>
> **复核更正（同日 14:45）**：本文早先关于「旧 `02_预编码_E01..E18` 是 1280×736 横屏」的判断有误。实际 `ResolutionSelector` 为 `9:16 / 0.6MP / 32`，本机函数算得 **608×1056**；界面里的 `1280×736` 只是未连线的 widget 默认值。另一个真实问题是 `03_批量生成_E*.api.json` 的 `H3LoadConditioningList.shots` 被存成单元素列表，直接 POST 会触发 `bad_linked_input`。两项均已在流程说明与控制台程序中修正。

## 1. 结论先行

**主线短剧生产链是通的**：本机已有一套 18 集模板化的 H3 产线（定妆 → 预编码缓存 → 批量出片 → SeedVR2 超分），节点与权重均齐备，使用说明标注静态校验通过。

**真正缺的是三块**：

1. **人声隔离**（结合上一轮关注的 `voice-isolator`）——现有 Demucs/MelBandRoformer 路线不等价，48 kHz 专用模型未装；
2. **备用视频路线**——LTX 2.3/2.5 只有 VAE 与文本编码器，缺主体 Transformer；FlashVSR 缺主模型与节点；
3. **工程健康度**——3 个节点加载失败、若干工作流引用了未安装权重，以及无本地 ASR/字幕回写能力。

## 2. 现状快照

| 项目 | 实际值 |
|---|---|
| ComfyUI 版本 | 1.47.12 |
| 主体路径 | `C:\Users\Administrator\ComfyUI-Installs\ComfyUI\ComfyUI` |
| 权重库 | `D:\ai\models`（另有 `D:\comfyui` 少量散落权重） |
| 自定义节点 | 34 个目录；注册节点 **3580** 个 |
| 工作流 | 118 个 JSON（42 个主工作流 + 短剧生产链 72 个 + 外部 4 个） |
| 权重文件 | 107 个，H3 全家族 + Qwen/Flux2/Z-Image + ACE-Step/YuE/MiniMax Music3 + SeedVR2 |
| GPU | RTX 5080 Laptop **16 GB**（盘点时显存已占 15.4 GB） |
| 磁盘余量 | C 35 GB / D 56 GB / F 120 GB |
| FFmpeg | 8.1-full_build，可用 |

## 3. 已经具备的能力（对照九段流程）

| 阶段 | 本机覆盖情况 |
|---|---|
| 资产设定 | `01_角色定妆_设定图.json` 多视图定妆板；H3 角色设定图编辑器；`h3-character-sheet-designer` |
| 分镜/预编码 | `02_预编码_E01..E18.json`，Ref2VA conditioning 缓存（`.pt`），把 25 GB 文本编码与采样解耦 |
| 逐镜生成 | `03_批量生成_E01..E18.json`，4 步 turbo 配方，608×1056、约 2.6 分钟/镜、原生音轨 |
| 一致性 | `minimax_h3_ref2va_pruned_int8_convrot`（19.5 G）、`Singularity_ref2va_v2_int8`（31.7 G）、`fun_controlnet_union`、`r2va_veda_preview_fp8` |
| 声音 | ACE-Step 1.5、Stable Audio Open 1.0、YuE2、MiniMax Music3、Omnivoice、H3 原生 `<d>` 对白 |
| 超分 | SeedVR2 3B int8 + `04_超分_变量直出2K.json`；4x-ClearRealityV1 |
| 质量闸门 | T8 节点包已内置大量闸门：语音复核 `MiniMaxH3VoiceReviewGateT8Advanced`、语音守卫、人脸 parity 审查、长视频 acceptance/compose、场景提示词票据、VRAM 预检 |
| 合成/导出 | `AudioVideoCombine`、VHS 系列、SoundFlow、LayerStyle、FFmpeg |

> 说明：`Fast Groups Bypasser (rgthree)`、`Label (rgthree)`、`GetNode/SetNode` 属于**前端-only 节点**，不在服务端 `object_info` 中，不用当作缺失安装。

## 4. 缺口清单（按优先级）

### P0-1 · 人声隔离（voice-isolator）

- **现状**：未安装 `inworld-voice-isolation`，也无对应 64M/58M 权重；注册表里与隔离相关的只有 `ElevenLabsAudioIsolation`（云端 API）和 `MiniMaxH3SaveVideoIsolatedEXPT8`（实验节点）。
- **现有替代**：`audio-separation-nodes-comfyui` 提供 Hybrid Demucs 四轨分离，`MelBandRoformer_fp32.safetensors`（870 MB）在库；但 Demucs checkpoint **尚未缓存**（`~/.cache/torch/hub/checkpoints` 为空），首次运行需联网下载。
- **不等价之处**：Demucs 是音乐分轨模型，不是 48 kHz 对白降噪；不保证"人声 + 背景 = 原输入"的严格对齐重建，也不提供流式 20 ms look-ahead。
- **补法**：`pip install inworld-voice-isolation`（Apache-2.0，代码与权重同许可）→ 下载离线 64M 检查点 → 封装成 ComfyUI 节点，固定 48 kHz 输入输出并暴露 `vocals / background` 双轨。验收按需求文档 AC-11：两轨相加可重建对齐输入，并提示背景残差可能含人声泄漏。
- **边界**：不要把它当音频修复工具（v2 才计划），也不要当说话人选择器。

### P0-2 · 节点加载故障（影响现有工作流）

| 现象 | 位置 | 处理 |
|---|---|---|
| `No module named 'dlib'` → 人脸自动矫正节点加载失败 | 启动日志 | 在 `.venv` 安装 `dlib`（或用已编译 wheel） |
| `uniblockswap/__init__.py` 不存在 | `custom_nodes/uniblockswap`、`ComfyUI_UniBlockSwap` | 重装插件或删除空目录，避免启动报错 |
| `pycryptodome` 缺失 | 启动日志 | `pip install pycryptodome`，影响部分云端节点 |
| ComfyUI-Manager 抓取扩展列表超时（WinError 121） | 启动日志 | 配置代理（启动器里 `enable_proxy` 已开，但未生效）/换镜像 |

### P1-1 · LTX 备用视频路线缺主体模型

- 5 个工作流引用了本机没有的权重：`video_ltx2_3_i2v_plus`、`video_ltx2_5_t2v/i2v/flf2v`。
- 缺失文件：`ltx-2.3-22b-dev-fp8.safetensors`、`ltx-2.5-22b-distilled-transformer-comfy-int8-convrot.safetensors`、`ltx-2.3-spatial-upscaler-x2-1.1`、`ltx-2.5-latent-spatial-upscaler-x2-bf16`、`ltx-av-step-1751000_vocoder_24K.safetensors`、LTX 2.3 蒸馏 LoRA。
- 已有的是：LTX 2.5 视频/音频 VAE、Gemma4-12B LTX 文本编码器、`taeltx2_3`，以及 `D:\comfyui\ltx2.3-ic-subtitles-remove-general.safetensors`（327 MB，擦字幕 LoRA）和输出目录里大量历史 LTX 2.3 成片——说明模型曾被移走或未随迁移过来。
- **判断**：主线 H3 不依赖 LTX，可暂缓；若要做"字幕擦除 + 首尾帧补镜"的备选路线，至少补主体 Transformer、x2 空间超分与 24K vocoder，注意 22B 权重对 16 GB 显存压力很大，优先 int8/nvfp4 版本。

### P1-2 · FlashVSR 套件不完整

- `D:\comfyui\FlashVSR工作流及模型` 里有 `TCDecoder.ckpt`（180 MB）和 prompt `.pth`，但缺 `LQ_proj_in.ckpt`、`Wan2.1_VAE.pth`、主 `diffusion_pytorch_model_streaming_dmd 1.1.safetensors`。
- `FlashVSR-B站分享.json` 还引用未注册节点 `FlashVSR_SM_Model`、`FlashVSR_SM_KSampler`、`LoadVideoDirectoryV2`。
- 注册表里有 `WavespeedFlashVSRNode` 和 3 个 T8 FlashVSR 节点，可先走这些替代路径。

### P1-3 · 无本地 ASR / 字幕回写

- 注册表中没有本地 transcribe / subtitle 节点；`Whisper*` 系列只做时间对齐与提示词行程，不做识别。
- 影响：需求文档 FR-3.4「对白轴」、FR-6.3「字幕时间轴」、FR-6.6「音画对齐 QA」缺一个自动校验来源，目前只能人工填。
- 补法：装 faster-whisper / Whisper ComfyUI 节点（本地推理，避免密钥），与 `<d>` 对白轴做时长比对告警。

### P1-4 · TE 模式节点未注册

- `▶▷MiniMaxH3-加速视频流整合.json` 引用 `QwenTE_ImageInfer`、`QwenTE_ModelLoader`、`TE_H3_Prompt_Enhancer`、`TE_prompt_text`、`TE_text_display`，当前"默认模式"下服务端未注册。
- 启动器存在 `wan` 模式且 TE 模式启动器已安装，切到对应模式后再校验；同时该工作流引用的 4 个 GGUF 权重（`MiniMax-H3-FL2VA-Q4_K_M`、`qwen3vl_32b_minimax_h3-Q4_K_M` 等）本机也没有。

### P2 · 可选优化项

- **Qwen2.1-Turbo 三件套**：`qwen_image_2.1_turbo_int8_convrot.safetensors` 与 3 个 GH 系 LoRA、换头/换身 LoRA 缺失；已有 `qwen_image_2.1_int8_convrot` 与 Qwen-Image-Edit-2511/Lightning，功能部分重叠。
- **Flux2 klein 变体**：4B-fp8、base-9b-fp8 缺（已有 9b-fp8）。
- **对口型模型**：`minimax_h3_t2va_veda_8nfe_600step_preview_fp8.safetensors` 缺，且 `VedaSparseAttention` 节点未在任何已装插件的 Python 源码中注册；已有 `minimax_h3_r2va_veda_preview_fp8` 可用但不等价。
- **空目录**：`controlnet/`、`frame_interpolation/`、`clip_vision/`、`optical_flow/`、`rembg/`（标准库内）为空。要补运动控制、首尾帧插帧、视觉参考时可按需下载；注意 `D:\ai\models\rembg` 有 BEN2_Base.pth，标准目录下的 rembg 是另一份。
- **磁盘**：D 盘仅剩 56 GB，补 22B 级模型前建议优先放 F 盘（120 GB）并用 `extra_model_paths.yaml` 挂载。

## 5. 建议执行顺序

1. **修节点故障**（半天内见效）：`dlib`、`pycryptodome`、清 `uniblockswap` 空目录、修 Manager 网络。
2. **装 voice-isolator**：补上唯一直接对应新需求（FR-6.7/6.8、AC-11）的能力，并做一个"带噪对白 → 双轨 → 重建误差"验证工作流。
3. **补 ASR 节点**：让对白轴和音画对齐 QA 有自动数据来源。
4. **按需补 LTX 2.5**：仅当确需字幕擦除/FLF2V 备选路线时；否则把 56 GB 留给 H3 主线。
5. **最后处理 FlashVSR、TE 模式、Qwen/Flux 变体**：都属于"锦上添花"，不影响 18 集 H3 主线出片。

## 6. 工作流可用性汇总

- 118 个工作流中，**107 个节点校验通过**；
- 11 个存在节点引用问题，其中 7 个只是前端-only 节点误报；
- 真正因节点缺失受影响：`FlashVSR-B站分享`、`MiniMax+H3 视频对口型极速版`、`▶▷MiniMaxH3-加速视频流整合`；
- 因模型缺失受影响：5 个 LTX 工作流、3 个 Qwen2.1-Turbo 工作流、3 个 Flux2 klein 工作流、3 个 GGUF 加速工作流、1 个对口型工作流；
- **短剧生产链 73 个文件（72 个工作流 + 1 份说明，18 集模板）未发现节点缺失**，唯一被审计脚本标出的 `加载全部镜头 .pt` 是注释文字，不是模型文件名。
