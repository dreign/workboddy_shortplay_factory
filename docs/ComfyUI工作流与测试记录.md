# ComfyUI 工作流与测试记录

> 版本：v1.0 · 2026-12-04
> 事实来源：`H3视频生成路径测试报告.md`、`本机ComfyUI模型与工作流清单_20261202.md`、`主线工作流程说明_Qwen21图像+H3视频.md`、历史对话实测记录
> 说明：本文 record 的是**已经做过的测试与结论**，供复用与避坑；工作流模板以 `sd_studio/templates/` 为准

---

## 1. 本机环境

| 项 | 值 |
|---|---|
| ComfyUI | `127.0.0.1:8188`，v1.47.12 → 0.46.3，节点数 3580 → 3584 |
| 控制台 | `127.0.0.1:8765` |
| 权重库 | `D:\ai\models` |
| 共享目录 | `C:\Users\Administrator\ComfyUI-Shared\{input,output}` |
| 缓存目录 | `output\h3_cond_cache` |
| 显卡 | RTX 5080 Laptop 16GB 单卡，串行执行 |
| 网络 | HuggingFace 全部走 `https://hf-mirror.com/` |
| 项目工作流目录 | 自建：`05_预览_Pika6步_384x672.json`、`06_生产_预编码_608x1056_E01.json`、`06_生产_批量_20步.json`、`2步/4步 pi-H3 工作流` |

## 2. 最终五条工作流与模型清单

| 工作流 | 分辨率 | 耗时（5.17s/124帧） | 说明 |
|---|---|---|---|
| pi2 + Sage | 480p | 66.5s | 最快预览档 |
| pi4 + Sage | 768×1376 | 140.3s | 主力生产档，画质最实 |
| lightx2v4 + Sage | 768p | 186.0s | 备选 |
| 多角色 Ref2VA4 | 608p | 128.1s | 多角色锁脸 |
| 首尾帧4 | 480p | 120.0s | 首尾帧衔接（尚未接入 studio） |

官方 20 步 480p 为 275.9s，作为对照组。**约 32–54 镜/小时**。

### 2.1 模型精确到文件

- **pi2 / pi4 共用**：fl2va 19.53 GB + nvfp4 文本编码 14.61 GB + video VAE int8 2.62 GB + audio VAE 0.56 GB；2 步与 4 步只差 2.04 GB adapter。
- **lightx2v4**：换 int8 文本 25.28 GB + fp16 VAE 4.85 GB + lx LoRA 1.82 GB。
- **多角色**：ref2va 19.53 GB + ref2v LoRA 1.82 GB。

磁盘：只跑 pi2+pi4 = **39.4 GB**；五条全用 = **94.7 GB**。

## 3. 实测数据汇总

### 3.1 双轨出片

| 项 | 数据 |
|---|---|
| 预览档 | 384×672 / 6 步，约 210s（含加载）；顺序跑生产只多 <15s |
| 生产档 | 608×1056 / 124 帧 / 24fps / 5.17s / AAC 32kHz 立体声，约 195–200s/镜（早期 176–342s，中位 290s），显存 14–15GB |
| 三镜连排 | 372 帧 / 15.53s，发型/西装/黑伞/信封连贯 |
| 批量 vs 直出 | SSIM All 0.6877 / Y 0.5827（原 0.515），PSNR 4.65dB；batch 332s vs render 200s；batch 出的是定妆图复刻 → `ALLOW_BATCH=0` |

### 3.2 三工作流测速（初轮）

i2v 111.1s、muti 111.2s、pika6 146.8s、pika6@384 98.6s、pika6+Sage 112.8s、i2v@384 96.3s。**双参考不比单首帧贵**。

### 3.3 4 步补测（同种子 445566 配对）

- 480p+Sage：63.5 → 79.5s（+25%）
- 768p+Sage：100.7 → 140.3s（+39%）
- 固定开销：480p ≈ 47.5s + 8s/步；768p ≈ 61s + 19.8s/步
- 画质：4 步发丝分层、下颌硬边；2 步发际涂抹 + 肩头水滴伪影

### 3.4 三条反直觉结论

1. 降分辨率省 35% 时间但丢 62% 像素——480p 单位像素成本反而高 66%。
2. Sage 在 480p 只省 3%，在 768p 省 46%——挂 Sage 是高分辨率前提。
3. pi-H3 裸跑 768p 190.8s，慢于 lx4 的 186.0s。

### 3.5 环境与业务实测

| 项 | 数据 |
|---|---|
| dlib | 20.0.1 SHA256 校验，节点 3580→3583 |
| inworld AC-11 | 重建误差 1.16e-10，节点 3583→3584，实跑 3.4s |
| 剧本体检 | 90 分 · 0 严重 · 3 警告 · 10 提示；21/24 集零警告；`/api/script` 200/9.1KB、`/api/scriptcheck` 200/12.7KB |
| 自动绑定 | 99 镜第一遍改 44 镜，第二遍 0；95/99 双参考 + 99/99 场景槽 |
| 资产图 | 热跑 10–26s/张，首张 90s，29 项约 10 分钟 |
| 20 镜压测 | overview 103ms/15.1KB、编译 2.4ms、100 项 QA 落库 1.74s、闸门 31ms、导出 76ms |
| 响度 | 原生 −7.6/−8.4/−9.8 LUFS → 对齐后 −18.0/−18.0/−18.6 LUFS，TP ≤ −9 |
| 界面验收 | 无头 Chromium 1600×950：3 卡 608×1056/5.167s、Range 206、封面 32KB、PNG 2.4MB；三栏两模式两状态无重叠 |
| 测试 | 全库 26 模块逐文件通过；新接口 200 |

## 4. 踩坑与修复记录（重点）

### 4.1 缓存与节点

| 坑 | 现象 | 修复 |
|---|---|---|
| 旧 `.pt` 复用 | `H3SaveConditioning` 仅按文件名判存，`SKIP (already cached)` 复用 11-27 旧缓存 | 备份 `.bak_*` 后重编码 |
| `.pt` 根因误判两轮 | 先归咎"只存参考图"，再归咎"SKIP" | 实测只有图像 token `(1,1309,5120)`、tags 0×1280/1×29；真因是 easy promptLine 拆 6 段逐项覆盖只留最后一行 → 模板 14 处改 `PrimitiveStringMultiline` |
| `BasicGuider IndexError c[1]` | ComfyUI 0.46 在 `INPUT_IS_LIST=True` 下多包一层 | 节点加 `_unwrap_pair()` |
| `history.outputs={}` | 剥层后取不到产物 | `_outputs()` 加 `verify_cache` 兜底 |
| 旧 API 陷阱 | `H3LoadConditioningList.shots` 单元素列表 `bad_linked_input`、`H3ShotNameByIndex` 缺 `prefix` | 改逗号分隔字符串 + 补 prefix |
| 自动增长槽 | `images` 写 list 被当节点链接 | 用点号键 `images.image_1` + 放宽校验 |
| BlockSparseAttention 误判 | 误以为未启用 | 实际内置默认开（mode=0），INT8 Sol-Attn 肉眼退化 → 两条 pi 工作流旁路 + 文档纠错 |
| 官方 4 步残留 widgets | `[2,0,0.93,0.6]`（4 步权重跑 2 步调度） | 按 `docs/piH3.md` 写 `4/0.96` |
| bench_paths 节点 id | 非数字 "9p"/"3l" 导入失败 | 改 "91"/"31"；`PYTHONPATH="$PWD"`；换种子避免整图缓存 |

### 4.2 画面与提示词

| 坑 | 现象 | 修复 |
|---|---|---|
| 生产画面三连错 | 木纹桌面 → 米色袖子 → 逐字节相同 | 白底定妆图带亮背景 + 场景图（法式餐厅木桌）与雨夜街口冲突 → 地点锚点 + 恢复三图结构、`USE_SCENE_REF=0` |
| 伞归属跳变 | S02 透明伞 / 其他镜黑伞 | 按成片回写"苏念念撑黑伞" |
| 配音不对/烧字幕 | `<d>` 带角色名、时间窗数字括注、长句被画成乱码字幕并念进音轨 | `speech_lines()` 纯台词 + `CLEAN_FRAME_LINE` + `_clean_soundscape()` + `PROMPT_VERSION=2` |
| 音效字段错位 | `】9:16，近景…【啪嗒，落地音效` | 修正测试断言（原断言写反） |
| 单人镜画两人 / 空镜塞角色 | 参考图重复、风格前缀污染 | `refs_of()` 按文件名去重 + `has_person()` 分流 + `style_of()` 剪并列项 |

### 4.3 服务与工程

| 坑 | 现象 | 修复 |
|---|---|---|
| DB 只读/500 | 外部 python 连接触发 WAL checkpoint 删 `-wal` | `PRAGMA journal_mode=WAL` → `DELETE` |
| 服务重启后 running 悬挂 | 任务卡住 | `worker.recover()` |
| 代理环境变量冲突 | 网络请求失败 | 先清除 `https_proxy/http_proxy` |
| `SaveVideo` 自增序号 | 抽错 `_00001_/_00002_` 文件 | `stabilize()` 按 mtime 取最新 |
| `archive_stale` 误伤 | 稳定副本被挪走 | render 跳过并从 `_stale` 恢复 |
| `dry_run` 误建真实任务 | 产生幽灵任务 | cancel；交付包去重 9.1MB→5.2MB |
| 拆镜过少 | 38→86→99 | 画面段成镜、台词挂最近画面段 + 三种台词正则；场景归一 specificity 排序 |
| 剧本体检误报 | 21 条警告 | 问号钩子判定、场景前缀只比对命中词、泛称后缀全名化、synopsis+title 纳入 |
| ETA 跳变 | 重启后 5h 跳 7h14m | 改用 tasks 实测耗时并区分素材/镜头 |
| 角标 marker 残留 | 重片无角标 | 复制后删 marker 重烧 |
| binder 非幂等 | 删链接未清字段留僵尸值 | 删除时同步 `_set_ref("")`；老数据加"认领"步骤 |
| TTS ASR 回读失败 | 本机缺 whisper 权重 | 可选降级 |
| 配响度不足 | linear loudnorm 只到 −19.5 LUFS、TP 顶 −1 | 改增益+限幅迭代 `volume` + `alimiter=limit=0.800:level=0` + 真峰值守门 |

## 4-bis. 首帧废图检测与裁切契约（第二轮移植，12-04）

来自豆包 `tools/detect_bad_frames.py` 与 `tools/apply_crop_contract.py`。**本机 numpy / PIL / cv2
均未安装**，因此几何旁证改为「ffmpeg 抽 96×168 灰度 rawvideo 到 stdout + 纯 Python 算特征」，
零第三方依赖，且默认关闭（慢），只在 `?geometry=1` 时跑；文本硬判据始终跑。

### 判据与分级

| 类别 | flag | 级别 | 依据 |
|---|---|---|---|
| 图比文本旧 | `stale` | fail | `first_frame_at` 早于 `updated_at` 超过 2 秒，改了 body/参考没重出 |
| 单人档叠影 | `ghost` | fail | 景别 `ECU/CU/BCU/MCU` 却挂了 A+B 两张人物参考 → 多重曝光或并排画两人 |
| 占位/过空描述 | `frame_todo` / `frame_weak` | fail / suspect | 英文模板中文 <70 字、中文描述 <12 字、无空间锚/无主体 |
| 有人无参考 | `no_person_ref` | suspect | 正文含人体动作词但槽 A/B 全空 |
| 几何旁证 | `flat` / `bands2` / `triptych` | suspect | 拉普拉斯方差 <25、≥2 条横贯低方差带、上下三段相似度 >0.92 且 h/3 处行跳变 |
| 缺图 | `frame_missing` | suspect | 文件不在 ComfyUI input/output（本项目 109 镜确未出首帧） |

> **关键修正**：豆包原脚本在「找不到图」时直接 `continue`，整份报告空白。本系统改为
> **文本判据与有无图无关**，缺图只作为附加 flag，这样还没出首帧的项目也能查出
> `frame_todo` / `ghost` 这类必须先改分镜才能救的结构性问题。

### 本项目实测（`prj_a50e9b99b458`，109 镜）

- 结果：fail 23 / suspect 86 / ok 0；`frames_missing=109`；无 `stale` 误报（`first_frame_at` 全为 None，判据自动跳过）。
- 23 个 fail 全是 `frame_todo`：正文只有「撇嘴」「音量拔高」「低声自语」「长舒一口气」等
  2–10 字纯情绪/动作词，没有景别、主体、空间位置——这是分镜时台词挂在画面段留下的历史遗留，
  模型只能画概念设定图。body 长度分布：min 2 / p25 17 / median 35 / p75 82 / max 135，
  median 35 字的正常镜不触发，阈值 12 字经校准合理。
- `no_person_ref` 68 镜、`flag_counts` 里 `frame_missing` 109 —— 与 `/refcheck` 报的
  97 裸奔镜、188 槽位漂移、99 孤儿绑定互相印证：**这个项目重分镜后绑定没回填**。

### 裁切契约规则（只吸收规则，不搬一次性脚本）

豆包实测（E07_S05 四变体 + S02/S10/S06）：只写「中景/近景」→ 出全身证件照（定妆图是全身，
模型照抄）；写「画框切在腰带」→ 变近景但靠运气；写「前景一道木栏横在画面下缘」→ 最稳还自带景深；
双人档竖幅装两人 → 无论怎么裁都出全身，只能改「前后错开、一实一虚」。

本系统 `core/cropcontract.py` 提炼为纯函数：

- **BAR 场景→遮挡物映射**：县衙大牢→牢门木栅、证物房→木箱边沿、县衙门口→石栏、
  客栈→桌沿、客房/房/门→门框、二堂/厅→案沿、老宅→廊柱栏杆、街→石墩、院→砖沿。
- **景别×人数**：中景/中近景单人 →「前景一道虚化的 X 横过下缘，挡住腰以下」；
  双人 →「前后错开半个身位，前方实焦、后方焦外轮廓色块」；近景单人 →「画框下缘切在腰带处」。
- **豁免**：大全景/全景/远景不裁；跪/伏/趴/磕头类动作不加腰部遮挡（会挡住头）。
- `anchors()` 按句拆构图锚点；`lint_lines()` 只进 promptlint 的 `crop_hints`（**不并入 issues，
  不改变任何镜头的 pass/warn 结论**）；`/cropcontract` 返回只读建议清单，是否采用由人决定。
- 本项目实测：109 镜中 107 镜建议补契约（绝大多数是 `ECU/MCU/MS` 人物镜）。

## 5. 尚未接入的能力（待办）

- H3 参考生视频仍不吃首帧（需接 i2v）。
- 4 步工作流未接进 studio 模板（模板仍是 pika6）。
- 首尾帧未接 `kind=flf`。
- EasyCache / ComfyUI-SolAttn_triton 未测/未装。
- 全量 29 张资产图未跑。
- 代码审查发现但未修复的风险：无鉴权 + CSRF、`/api/file` 白名单含 DATA、assets 任意路径、请求体无上限、`m.thumb` 未转义、overview 无缓存、DB 每请求新建连接。
