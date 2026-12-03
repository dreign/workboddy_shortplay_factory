# 主线工作流程说明：Qwen2.1-Turbo 图像处理 + MiniMax H3 视频生成

> 版本：v1.2 · 2026-11-29（新增双档；复核更正画幅误判与 API 提交陷阱）
> 适用机器：本机 ComfyUI 1.47.12 / RTX 5080 Laptop 16 GB / 权重库 `D:\ai\models`
> 范围：图像处理只用 Qwen2.1-Turbo，视频只用 MiniMax H3。**LTX 2.3/2.5 不纳入主线**（相关权重与工作流保留但不使用）。

---

## 1. 主线总览

```
小说/剧本/创意
   ↓ ① 拆镜与对白轴（文本，ComfyUI 外）
Qwen2.1-Turbo 生图 → 角色定妆板 / 场景图 / 道具图
   ↓ ② 图像精修（改图 / 扩图 / 移除）
资产库：角色锚图 + 场景锚图 + 统一风格前缀
   ↓ ③ H3 一步：角色定妆板（01）
   ├─ 预览分支：05_Pika6步_384×672 → 节奏/走位/台词快速验片
   └─ 生产分支：06_预编码_608×1056 → 06_批量_20步 → 04_SeedVR2 2K
   ↓
质检 → 拼接 → 字幕/标识 → 成片与工程包
```

**为什么要分 02/03 两步**：文本编码器 `qwen3vl_32b_minimax_h3_int8_convrot` 约 25 GB，与采样放在同一张图里会导致每镜重复加载。拆开后 02 只编码、03 只读缓存，是本机已验证的工程做法。

**两档定位**：预览档用于「这一镜能不能用」，生产档用于「这一镜能不能交」。预览档单镜出片快、只判节奏与表演；生产档保留参考图锁身份、原生音轨和超分，是最终交付来源。两档不共用缓存，互不污染。

---

## 2. 已安装模型清单

### 2.1 本次新装（全部经国内镜像 `https://hf-mirror.com/` 下载）

| 文件 | 大小 | 安装路径 | 用途 | 镜像来源 |
|---|---:|---|---|---|
| `qwen_image_2.1_turbo_int8_convrot.safetensors` | 7.26 GB | `D:\ai\models\diffusion_models\Qwen\` | 扩图工作流 UNET | `hf-mirror.com/KENIC-1/Turbo-Qwen-Image-2.1-Turbo-Inpaint-LORA` |
| `Qwen2.1_扩图_GH_3750.safetensors` | 159 MB | `D:\ai\models\loras\Qwen-功能2.1\` | 扩图 LoRA，强度 0.7 | 同上 |
| `Qwen2.1 一致性无偏移_GH_V1.0.safetensors` | 159 MB | `D:\ai\models\loras\Qwen-功能2.1\` | 修像素偏移，强度 0.7，默认开启 | 同上（上游文件名用下划线，已按工作流要求改为空格） |
| `Qwen2.1_万物移除Remove_GH.safetensors` | 159 MB | `D:\ai\models\loras\Qwen-功能2.1\` | 遮罩区域移除，强度 1.0（备用） | 同上 |
| `Qwen21-换头bfs_head_v1.1_qwen_2.1.safetensors` | 260 MB | `D:\ai\models\loras\Qwen-功能2.1\` | 整头替换，强度 1.0，默认关闭 | `hf-mirror.com/Alissonerdx/BFS-Best-Face-Swap` |
| `Qwen21-换身bfs_body_swap_v1.0_qwen_2.1.safetensors` | 210 MB | `D:\ai\models\loras\Qwen-功能2.1\` | 全身替换，强度 1.0，默认关闭 | 同上 |

> **换头/换身使用边界**：仅限自有素材或取得明确授权的演员，不得用于公众人物或未经同意的人像。BFS 项目 MIT 许可，但作者明确要求遵守肖像授权。

### 2.2 主线已有、直接复用

| 能力 | 文件（均在 `D:\ai\models`） | 备注 |
|---|---|---|
| Qwen2.1-Turbo 生图/改图 UNET | `diffusion_models/qwen_image_2.1_int8_convrot.safetensors` | 6.76 GB |
| Qwen 文本编码器 | `text_encoders/qwen3vl_8b_int8_convrot.safetensors` | 8.71 GB，三个图像工作流共用 |
| 提示词优化编码器 | `text_encoders/qwen3.5_9b_qwen_image_2.1_pe_t2i.int8_convrot` / `..._pe_i2i.int8_convrot` | 分别用于生图 / 改图 |
| Qwen 图像 VAE | `vae/qwen_image_2.1_vae_bf16.safetensors` | 644 MB |
| H3 Ref2VA 质量档 UNET | `diffusion_models/Minimax-h3_Singularity_ref2va_v2_int8.safetensors` | 31.7 GB |
| H3 Ref2VA 快速档 UNET | `diffusion_models/minimax_h3_ref2va_pruned_int8_convrot.safetensors` | 19.5 GB |
| H3 4 步加速 LoRA | `loras/minimax_h3_turbo_4step_diffusion_model.safetensors` | 744 MB |
| H3 文本编码器 | `text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors` | 25.3 GB；显存紧可换 `..._nvfp4_awq`（14.6 GB） |
| H3 VAE | `vae/minimax_h3_video_vae_fp16.safetensors`、`vae/minimax_h3_audio_vae_fp32.safetensors` | 视频 + 音频 |
| H3 图像 UNET | `diffusion_models/minimax_h3_image_pruned_int8_convrot.safetensors` | 19.5 GB，用于角色定妆板 |
| 超分 | `diffusion_models/seedvr2_3b_int8_convrot.safetensors` + `vae/seedvr2_ema_vae_fp16.safetensors` | 一步超分 |
| 控制/参考 | `model_patches/minimax_h3_fun_controlnet_union_pruned_int8_convrot.safetensors`、`veda/minimax_h3_r2va_veda_preview_fp8.safetensors` | 可选 |

> **安装生效**：本次新增文件是在 ComfyUI 运行期间落盘的，需**重启 ComfyUI**才会出现在 loader 下拉列表里。重启后确认 `UNETLoader` 中能看到 `Qwen\qwen_image_2.1_turbo_int8_convrot.safetensors`，`LoraLoaderModelOnly` 中能看到 `Qwen-功能2.1\` 下的 5 个 LoRA。

---

## 3. 图像处理：Qwen2.1-Turbo 三个工作流

工作流位置：`C:\Users\Administrator\ComfyUI-Installs\ComfyUI\ComfyUI\user\default\workflows\`

> 共同注意事项：把工作流**复制到新页面**时会出现连线错乱（提示词错连到图片、宽高断开、VAE 断开），必须手动重连这三处。不要在新页面里直接改参数后运行。

### 3.1 生图：`Qwen2.1-Turbo-生图.json`（8 步）

**用途**：从文字生成角色概念图、场景图、道具图、分镜参考。

关键节点与参数：

| 节点 | 值 |
|---|---|
| UNETLoader | `qwen_image_2.1_int8_convrot.safetensors` |
| CLIPLoader（主） | `qwen3vl_8b_int8_convrot.safetensors` / `qwen_image` |
| CLIPLoader（提示词优化） | `qwen3.5_9b_qwen_image_2.1_pe_t2i.int8_convrot.safetensors` / `stable_diffusion` |
| VAELoader | `qwen_image_2.1_vae_bf16.safetensors` |
| ManualSigmas | `1.0, 0.978453, 0.95418, 0.926626, 0.89508, 0.845148, 0.704534, 0.414568, 0` |
| 采样器 / CFG | `euler` / `1` |
| 分辨率 | `ResolutionSelector`，短剧统一选 `9:16 (Portrait Widescreen)` |

操作：
1. 在「这里写提示词」填中文描述即可；提示词优化开关默认开，会改写成英文长句并在「最终提示词预览」显示。
2. 角色定妆图建议写清：年龄、发型、服装材质、体态、光线、背景；避免一句话塞多个主体。
3. `Seed (rgthree)` 设为 `-1` 每次随机；锁定角色时改成固定值并记入资产表。
4. 输出保存为 `QW21-<时间戳>`，重命名后移入项目 `assets/` 目录。

### 3.2 改图：`Qwen2.1-Turbo-改图.json`（9 步）

**用途**：换装、四视图、老照片修复、局部重绘——即「角色锚图」和「场景锚图」的主要加工工具。

| 节点 | 值 |
|---|---|
| UNETLoader | `qwen_image_2.1_int8_convrot.safetensors` |
| CLIPLoader（主） | `qwen3vl_8b_int8_convrot.safetensors` / `qwen_image` |
| CLIPLoader（提示词优化） | `qwen3.5_9b_qwen_image_2.1_pe_i2i.int8_convrot.safetensors` / `qwen_image` |
| Power Lora Loader | `Qwen2.1 一致性无偏移_GH_V1.0` **ON / 0.7**；换头、换身 **OFF** |
| ManualSigmas | 9 步（末项 `0.150000, 0`） |
| 默认尺寸 | 1 MP 等比；可切「自定义尺寸」 |
| 多图输入 | `LoadImage` × 2，提示词里的 `<image1>` / `<image2>` 按节点顺序对应 |

常用提示词模板（工作流 Note 内已内置）：
- **换装**：在 `<image1>` 中，将人物当前穿着的服装替换为 `<image2>` 中人物穿着的服装。保持面部特征、发型、妆容、姿态、身体比例完全不变，仅替换服装；光线方向与色温适配 `<image1>`，背景完全不变。
- **四视图**：从左到右为面部特写、全身正面、全身侧面、全身背面，灰色背景。
- **老照片修复**：去划痕/霉点 → 重建五官与布料细节 → 自然上色 → 严格保留脸型、五官比例与构图。

操作要点：
1. `<image1>` 放要改的图，`<image2>` 放参考图；**图片序号错了会全图错**。
2. 一致性 LoRA 保持 0.7，不要关，否则 Qwen2.1 容易出现像素偏移。
3. 需要换头/换身时，才把对应 LoRA 打开到 1.0，并遵守授权边界。

### 3.3 扩图：`Qwen2.1-Turbo-括图.json`（9 步）

**用途**：把 1:1 或局部素材扩成 9:16 竖屏，或补出场景边缘——短剧画幅适配的关键一步。

| 节点 | 值 |
|---|---|
| UNETLoader | `Qwen\qwen_image_2.1_turbo_int8_convrot.safetensors` ← **本次新装** |
| LoraLoaderModelOnly | `Qwen-功能2.1\Qwen2.1_扩图_GH_3750.safetensors` / **0.7** ← **本次新装** |
| CLIPLoader | `qwen3vl_8b_int8_convrot.safetensors` / `qwen_image` |
| VAELoader | `qwen_image_2.1_vae_bf16.safetensors` |
| 固定提示词 | 移除图像中的灰色区域，无缝自然延展为完整图像。 |
| 补充提示词 | 描述延展区域的内容，例如「一个年轻女性半身肖像，黑色连衣裙，手持玫瑰」 |
| 采样 | `euler` + ManualSigmas 9 步；最大采样尺寸（长边）2048 |

操作：
1. `LoadImageGoohai` 载入待扩图；在「孤海外补画板可视化」里拖动画板，灰色区域即待生成区。
2. `GH_MaskCropV2` / `GH_CropRestore` 负责裁切与还原，参数一般不动。
3. 生成后检查接缝与色差；有色差时改用 `Qwen2.1_万物移除Remove_GH` 走移除流程。

### 3.4 图像阶段产出规范

| 资产 | 命名 | 来源工作流 | 下游用途 |
|---|---|---|---|
| 角色正面锚图 | `<角色ID>_front.png` | 生图 / 改图 | H3 参考图槽位 1 |
| 角色定妆多视图 | `<角色ID>_sheet.webp` | 改图四视图 或 H3 01 | 服装/造型锁定 |
| 场景锚图 | `<场景ID>_ref.png` | 生图 / 扩图 | H3 参考图槽位 3 |
| 道具图 | `<道具ID>.png` | 生图 | 高风险特写参考 |

统一风格前缀在资产表里只写一份，后续每镜提示词原样拼接，避免风格漂移。

---

## 4. 视频阶段：MiniMax H3 短剧生产链

工作流位置：`...\user\default\workflows\短剧生产链\`（18 集模板：E01–E18）

### 4.0 预览档 / 生产档对照

| 项 | 预览档（最小分辨率最快） | 生产档（清晰交付） |
|---|---|---|
| 工作流 | `05_预览_Pika6步_384x672.json` | `06_生产_预编码_608x1056_E01.json` → `06_生产_批量_20步.json` → `04_超分_变量直出2K.json` |
| 画幅来源 | `PrimitiveInt` 11/12 直接给 384×672 | 预编码 `ResolutionSelector`（9:16 / 0.6MP / 32）算出 608×1056，批量侧从 `.pt` 元数据读取 |
| 模式 | Ref2VA + Pika Flex LoRA | Ref2VA + Singularity 身份锁 |
| UNET | `minimax_h3_ref2va_pruned_int8_convrot`（19.5 G） | `Minimax-h3_Singularity_ref2va_v2_int8`（31.7 G） |
| LoRA | `pika_h3_flex_ref2va_v1_bf16`，强度 **1.0** | 4 步加速 LoRA 强度 **0.0**（关闭） |
| 采样 | `lcm` + 6 步 ManualSigmas | `res_multistep` + `simple` **20 步** |
| 分辨率 | **384×672**（约 0.26 MP，9:16） | **608×1056**（0.64 MP，9:16）→ 超分 1216×2112 |
| 帧数/帧率 | 124 帧 / 24 fps（约 5 秒） | 124 帧 / 24 fps（约 5 秒，按镜头表可调） |
| 文本编码器 | `qwen3vl_32b_minimax_h3_nvfp4_awq`（14.6 G） | `qwen3vl_32b_minimax_h3_int8_convrot`（25.3 G） |
| 视频 VAE | `minimax_h3_video_vae_int8_convrot` | `minimax_h3_video_vae_fp16` |
| 参考图 | 2 张（角色 A / 角色 B） | 3 张（角色 A / 角色 B / 场景） |
| 参考强度 | `match` | `match`；主角特写改 `max` |
| 输出目录 | `output\短剧\预览` | `output\短剧\生产\E01` |
| 用途 | 节奏、走位、台词、音画同步验片 | 身份一致性、细节、交付 |

> 6 步 sigmas：`1.0, 0.972973, 0.923077, 0.8, 0.571429, 0.333333, 0.0`。这是 Pika Flex 的采样契约，不要换成普通 6 步调度器。

### 4.1 步骤 01 — 角色定妆板

- 工作流：`01_角色定妆_设定图.json`（另有 `01a_定妆_苏念念.json`、`01b_定妆_顾北辰.json` 两个角色实例）
- 模型：H3 图像 UNET `minimax_h3_image_pruned_int8_convrot` + 文本编码器 `qwen3vl_32b_minimax_h3_nvfp4_awq` + `minimax_h3_image_vae_fp16`
- 输入：4 个 `LoadImage` 都换成该演员的正面照
- 节点 `MiniMaxH3ImageCharacterSheetDesigner`：视图默认 `face_front / face_left / body_front / body_left / body_back`，`clothing_mode: garment`
- 输出：`output\短剧\E01_角色定妆_*.webp`

### 4.1a 预览档：Pika 6 步最小分辨率验片

工作流：`05_预览_Pika6步_384x672.json`（由本机 `pika_h3_flex_ref2va_production.json` 改造，已校验节点与权重齐全）。

操作：
1. `Reference Image 1/2` 换成角色 A / 角色 B 的锚图；当前占位名 `短剧模板_角色A.png`、`短剧模板_角色B.png` 需先在 ComfyUI `input/` 里放好同名文件。
2. `Ref2VA Full-Reference Prompt` 已写成短剧骨架（统一风格前缀 + `<Picture 1/2>` 锁人 + `CUT` 时间轴 + `<d>` 台词 + `non_diegetic_music: 无配乐`）。按镜替换其中的 `CUT` 与台词即可。
3. `Duration (seconds)` 默认 5 秒；`ComfyMathExpression` 自动按 17k+5 网格换算帧数。
4. Width/Height 已锁定 384×672；若要再快可降到 352×592，但身份细节会明显失真，**不建议低于 384×672**。
5. 输出在 `output\短剧\预览`，只看节奏、走位、台词与自然音，不用于评判细节清晰度。

### 4.2 步骤 02 — 逐镜预编码（只编码，不采样）

- 工作流：生产档用 **`06_生产_预编码_608x1056_E01.json`**（14 镜）。旧模板 `02_预编码_E01..E18.json` 的 `ResolutionSelector` 本来就是 `9:16 (Portrait Widescreen) / 0.6MP / multiple 32`，计算结果同样是 **608×1056**（已用本机分辨率函数复核）；界面上 `MiniMaxH3ReferenceToVideo` 显示的 `1280×736` 只是**未连线的 widget 默认值**，不参与运行。06 文件把这些默认值同步成 608×1056 只是为了避免误读，不是画幅修复。
- 文本编码器：`qwen3vl_32b_minimax_h3_int8_convrot.safetensors`（25.3 GB）
- VAE：`minimax_h3_video_vae_fp16` + `minimax_h3_audio_vae_fp32`
- 三个参考图槽位：Picture 1 = 角色 A（贯穿全片）、Picture 2 = 角色 B、Picture 3 = 场景
- 每镜一个 `MiniMaxH3ReferenceToVideo`（ref2va）+ `H3SaveConditioning`，输出 `output\E01_S01.pt …`
- 参考强度：`match`（默认，快）；主角特写可改 `max`（慢数倍，仅关键镜使用）

**提示词骨架（H3 认这个结构，三点都不能省）**：

```
统一风格前缀 + 使用<Picture 1>锁定角色A、<Picture 2>角色B、<Picture 3>场景
CUT 1（0-5s）：景别——主体与动作，机位/运镜，镜内是否切镜
台词：<d>[中文·气声]你终于来了。</d>
overall_soundscape: 雨打伞面、远处车流低频、鞋跟踩水的细碎声
non_diegetic_music: 无配乐，仅保留环境音与音效
```

- `CUT` 时间轴、` <d>...</d> ` 包住的台词、`non_diegetic_music` 的显式否定——三者缺一，原声底就不干净。
- 时长公式：`max(5, round(秒*24)) + (5 - ...%17)%17`，向上补到 17k+5 网格（4 秒 → 107 帧）。生产档用 124 帧、608×1056、24 fps。
- **重要**：`03_批量生成` 里的 `EmptyMiniMaxH3LatentAV` 宽高是从 `.pt` 元数据连线驱动的，界面上写的 608×1056 只是默认值；真正决定画幅的是 02 预编码里的 `ResolutionSelector`。旧 02 与 06 都是 9:16 / 0.6MP → 608×1056，都能出竖屏；只有手工改过 `ResolutionSelector` 或复用了旧 `.pt` 才会出问题。

### 4.3 步骤 03 — 生产档出片（**推荐：单次直出**）

> **⚠️ 重要实测结论（2026-11-29）**：`06_生产_预编码` + `06_生产_批量` 这条
> `.pt` 缓存链路在本机会**丢掉文本条件**。同一张参考图、两种完全不同的提示词
> （352 字长版 vs 310 字短版），生成的 `E01_S01.pt` md5 相同（`e34bb00e…`），
> 成片也逐字节相同（`545ebd56…`）。也就是说批量阶段的画面只由参考图决定，
> 提示词改了什么都不会体现。
>
> 因此**正式生产改为「单次直出」**：不做预编码，直接把提示词 + 两张人物图送进
> 采样，一次出 608×1056 成片。缺点是每镜都要重新过一遍 32B 文本编码，
> 单镜约 195 秒（原本预编码+批量的合计成本也没省多少）。

推荐路径（已在控制台里做成 `render` 任务）：

| 项 | 值 |
|---|---|
| 复用节点图 | `05_预览_Pika6步_384x672.json` 的完整结构 |
| UNET | `minimax_h3_ref2va_pruned_int8_convrot.safetensors` |
| 加速 LoRA | `pika_h3_flex_ref2va_v1_bf16.safetensors`，强度 **1.0**（不要设 0） |
| 文本编码 | `qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors` |
| 采样 | `lcm` + `ManualSigmas`（6 步归一化调度） |
| 分辨率 | **608×1056**（9:16 / 0.6 MP） |
| 参考图 | **只放 2 张人物定妆图**，场景由图外提示词描述 |
| 耗时 | 约 195 秒／镜；输出 124 帧 / 24 fps / 5.17 s / AAC 32 kHz 立体声 |

实验路径（保留但不建议作为主力）：`06_生产_批量_20步.json`

| 项 | 生产档值 | 说明 |
|---|---|---|
| UNET | `Minimax-h3_Singularity_ref2va_v2_int8.safetensors`（31.7 GB） | 与直出档不同底座 |
| 加速 LoRA | 强度 `0.0`（关闭） | 底座为蒸馏模型，0 强度等于不过 LoRA |
| 采样器 / 调度 | `res_multistep` / `simple` **20 步** | 约 470 秒／镜 |
| 循环 | `H3ForLoopStart` 读镜头列表 | 一集可整批 |
| 输出 | `output\短剧\生产\E01\E01_Sxx.mp4` | — |

- 走这两条之前**必须先删旧 `.pt`**（控制台已自动归档到 `_stale/`），否则
  `H3SaveConditioning` 只按文件名判存，直接 `SKIP (already cached)`，改了参数也不会生效。
- 场景图**不要**塞进第三个参考槽：9:16 实景照会被整张复刻，出片只剩空街、人物消失。
- 旧的 4 步配方（`00_使用说明.md`：ref2va pruned + 4 步 LoRA 1.0 + euler/beta，约 2.6 分钟/镜）保留作第三档「快速生产」，但**不属于本次两档主线**。


### 4.4 步骤 04 — SeedVR2 超分

- 工作流：`04_超分_变量直出2K.json`
- 模型：`seedvr2_3b_int8_convrot.safetensors` + `seedvr2_ema_vae_fp16.safetensors`
- 输入换成生产档 `output\短剧\生产\E01` 出的镜头，输出 `output\短剧\E01_2K`，一步出 2× 尺寸（1216×2112）。
- 只对要交付的镜头超分，不要全量跑，耗时成本高。

---

## 5. 一集的标准执行清单

1. **写镜头表**：`episode`、`prefix`、`seed`、`style`、`chars`、`shots[{name,sec,prompt}]`。
2. **准备资产**：用 Qwen2.1-Turbo 生图/改图/扩图产出角色与场景锚图，命名与 `chars` 一致，放入 ComfyUI `input/`。
3. **跑 01**：生成或确认角色定妆板，作为长期角色锚。
4. **[预览档] 逐镜验片**：用 `05_预览_Pika6步_384x672.json`，每镜替换提示词与角色图，只看节奏/走位/台词/自然音。不合格的镜头在这里改，不要进生产。
5. **[生产档] 单次直出**：控制台「提交生产直出」，608×1056，两参考图 + 每镜提示词，一镜一次。
   提示词写**动作驱动短句**（"{人物}把信封按在{人物}胸口，镜头缓推至胸口以上"），
   不要堆"全景—左侧—右侧—机位—禁止项"的并列长句，6 步蒸馏采样下反而会丢主体。
6. **抽查**：先单镜出片确认画幅（608×1056）、音轨、身份三件事，再往下批量。
7. **[生产档] 扩展**：确认首镜合格后逐镜复制任务；16 GB 显存下一次只跑一个渲染任务，并关闭浏览器里其他 ComfyUI 标签页。
8. **[生产档] 超分**：用 `04_超分_变量直出2K.json` 对要交付的镜头做 2× 超分。
9. **质检**：身份一致性、口型/音画同步、响度跳变（≤12 dB）、无文字/logo、无 LTX 残留流程。
10. **交付**：成片 MP4 + 剧本/分镜/提示词/剪辑单 + QA 报告 + AI 生成标识。

> 程序化调用注意：本机已有 `03_批量生成_E01..E18.api.json` 是界面另存的 API 格式，其中 `H3LoadConditioningList.shots` 被存成**单元素列表** `["E01_S01,E01_S02,..."]`。按 ComfyUI API 约定，列表表示节点连线，长度不为 2 会在校验阶段报 `bad_linked_input`。程序提交时必须改成逗号分隔的**纯字符串**，并给 `H3ShotNameByIndex` 补上 `prefix` 输入。控制台程序已内置这两项修正，不要直接 POST 旧 `.api.json`。

---

## 6. 质量闸门与常见问题

### 6.0 提示词写法（实测最影响成败的一条）

H3 是 6 步蒸馏采样，对提示词的**信息密度**很敏感。三镜连跑下来，稳定的写法是：

1. **先写地点，且要能定位**：`夜雨街口，两人站在湿斑马线上` 有效；
   只写 `夜雨，湿沥青路面反光` 会被两张**白底定妆参考图**带成白天室外（实测出过"木门店面前、透明伞"）。
2. **再写动作**，一句话一个动作，用破折号分段：`近景双人半身同框——顾北辰低头看胸口一只湿透的牛皮纸信封，右手捏住信封一角掀开`。
3. **补一句背景为虚化**：`两人背后是虚化的雨夜街道与暖黄路灯光斑`，否则背景会被参考图底色接管。
4. **不要堆禁止项**。`无文字、不要水印、禁止多手` 这类负面清单在 6 步下几乎无效，反而稀释主体。
5. **按成片回写下一条**：定稿后看首尾帧，把成片里的既成事实（谁撑伞、信封颜色、景别）写进下一镜。
   例：S01 分镜写"顾北辰撑黑伞"，成片里伞在苏念念手上；S02/S03 若照文字写就会来回跳，统一改成
   "苏念念撑黑伞"后三镜才连戏。
6. **单镜抽卡**：同一条提示词换 `seed` 重跑即可，不必改文案。程序侧 `POST /api/tasks` 支持 `seed`。

| 问题 | 处理 |
|---|---|
| 换镜后结果没变 | 同名 `.pt` 被复用；删掉 `output\E01_Sxx.pt` 重跑 02；直出档无此问题 |
| 出片是白天/木门店面 | 提示词缺地点锚点，参考图白底把背景带亮；按 6.0 第 1、3 条改写 |
| 画面只剩空景/无人 | 场景图进了第三参考槽会被整张复刻；场景交给提示词，不要放参考图 |
| 拿到旧成片做验收 | `SaveVideo` 会自动加序号，按 mtime 取最新；程序已生成 `<code>.mp4` 稳定副本 |
| `MarkdownNote` 显示红块 | 本机前端未注册该节点，不影响运行 |
| 两个目录都有同名 `.pt` | `output` 与 `output\h3_cond_cache` 都会搜索，不要重复放 |
| 显存不足 / 卡顿 | 先用预览档验片；生产档换 nvfp4 文本编码器；关其他标签页；不要并发 |
| 复制工作流后连线错乱 | 手动重连提示词、宽高、VAE 三处 |
| 像素偏移/色差 | 保持一致性 LoRA 0.7；扩图接缝用万物移除 LoRA |
| 音画不同步 | 检查时长公式与 `<d>` 台词长度；差异 >0.3 秒告警 |
| 人脸/身份漂移 | 主角特写把参考强度从 `match` 改 `max`，或用 Singularity 质量档 |
| 新增模型不在下拉列表 | 重启 ComfyUI 刷新模型缓存 |
| 界面显示 1280×736 但成片是竖屏 | 那是 `MiniMaxH3ReferenceToVideo` 未连线的 widget 默认值，不参与运行；以 `ResolutionSelector` 与 `.pt` 元数据为准 |
| 成片真是横屏 | 检查 02 的 `ResolutionSelector` 是否被改过；重编码后删掉 `output\E01_Sxx.pt` 旧缓存再批量 |
| API 提交报 `bad_linked_input` | 旧 `.api.json` 的 `H3LoadConditioningList.shots` 是单元素列表；改成逗号分隔纯字符串 |
| 预览档身份不像 | 预览档只验节奏；换用生产档 Singularity + 参考强度 `max` |

**合规**：交付内容需按国内要求添加显式 + 隐式 AI 生成标识；换头/换身仅用于授权素材；Sulphur-3 等无审查衍生权重禁止进入候选池。

---

## 7. 明确不使用的部分

- **LTX 2.3 / 2.5**：主体权重未安装，5 个 LTX 工作流不纳入主线；字幕擦除 LoRA 保留但不执行。
- **FlashVSR / TE 模式加速 / GGUF 变体**：非主线依赖，暂不安装。
- **voice-isolator**：本次未安装；H3 原生同生音轨已覆盖主线对白，若后续要做实拍对白降噪再单独接入。

---

## 8. 下载与安装记录

- 下载时间：2026-11-29 14:24:01 – 14:27:12。
- 全部 URL 由 `https://huggingface.co/` 替换为 `https://hf-mirror.com/` 前缀后下载，镜像 302 跳转到 Xet CDN 正常。
- 每个文件按源站 `Content-Length` 逐字节校验，6/6 通过；再用 safetensors 头解析复核，6/6 通过（turbo 主体 680 个张量，LoRA 272–384 个张量）。
- 安装目录：`D:\ai\models\diffusion_models\Qwen\`、`D:\ai\models\loras\Qwen-功能2.1\`。
- 下一步：重启 ComfyUI → 在 loader 中确认 6 个新文件可见 → 用 `Qwen2.1-Turbo-括图.json` 跑一张图做冒烟测试。

## 9. 预览档 / 生产档工作流生成记录

- 生成时间：2026-11-29 14:35 左右；存放于 `短剧生产链\` 目录。
- `05_预览_Pika6步_384x672.json`：由 `pika_h3_flex_ref2va_production.json` 改造，改 Width/Height 为 384/672、替换短剧提示词骨架与图片占位名、输出改为 `短剧/预览`。
- `06_生产_预编码_608x1056_E01.json`：由 `02_预编码_E01.json` 改造，把 14 个 `MiniMaxH3ReferenceToVideo` 的**未连线 widget 默认值**同步为 608×1056 / 124 帧（实际画幅仍由 `ResolutionSelector` 决定，旧文件本来就是 608×1056）。
- `06_生产_批量_20步.json`：由 `03_批量生成_E01.json` 改造，`BasicScheduler` 由 8 步改 20 步，输出前缀改为 `短剧/生产`。
- 三个新文件均通过审计：节点全部已注册，引用的权重全部在 `D:\ai\models` 中存在；未改动任何原有工作流。
- 2026-11-29 复核更正：旧 `02_预编码_E*` 的 `ResolutionSelector` 实为 9:16 / 0.6MP（本机函数算得 608×1056），此前"旧模板是 1280×736 横屏"的判断来自未连线的 widget 默认值，已在本文档全面更正。

---

## 10. 配套程序：短剧产线控制台

`sd_studio/` 是把上述双轨流程工程化的本地程序（Python 标准库，零第三方依赖）：

```bat
cd sd_studio
run.bat
:: 浏览器打开 http://127.0.0.1:8765
```

能力：项目/资产/镜头表持久化、提示词骨架编译、预览/预编码/20 步批量三套 API 模板、ComfyUI 提交与轮询、串行任务队列、预览批准闸门、镜头 QA、交付包导出与审计日志。开发契约见 `程序开发文档.md`。

> 程序**不会**直接 POST 本机旧 `03_批量生成_E*.api.json`；它使用修正过 `shots` 与 `prefix` 的自有模板。手工从 ComfyUI 界面跑旧工作流不受影响。
