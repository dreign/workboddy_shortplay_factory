import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATES = os.path.join(ROOT, "templates")
DATA = os.path.join(ROOT, "data")
DB_PATH = os.path.join(DATA, "studio.db")
EXPORTS = os.path.join(DATA, "exports")
STATIC = os.path.join(ROOT, "static")

COMFY_URL = os.environ.get("SD_STUDIO_COMFY", "http://127.0.0.1:8188").rstrip("/")
# 运行中的 ComfyUI 使用共享目录作为 input/output（不是安装目录）。
COMFY_ROOT = os.environ.get(
    "SD_STUDIO_COMFY_ROOT",
    r"C:\Users\Administrator\ComfyUI-Shared",
)
COMFY_INPUT = os.path.join(COMFY_ROOT, "input")
COMFY_OUTPUT = os.path.join(COMFY_ROOT, "output")

HOST = os.environ.get("SD_STUDIO_HOST", "127.0.0.1")
PORT = int(os.environ.get("SD_STUDIO_PORT", "8765"))
POLL_INTERVAL = 5
TASK_TIMEOUT = 6 * 60 * 60
MAX_RETRY = 2   # FR-9.3：瞬时失败自动重投上限（不含首次提交）

# 生产档是否把场景图放进第三个参考槽。默认关闭：实测场景图（空街、深空马路一类）
# 会把构图带成空镜，白底/亮底参考图还会把夜戏带成白天；地点改由提示词里的
# "地点锚 + 虚化背景"表达。要重开请先换成"有人物站位空间"的中景场景图做 A/B。
USE_SCENE_REF = os.environ.get("SD_STUDIO_USE_SCENE_REF", "0") == "1"

# 提示词模板版本：参与 content_hash。模板口径变化时 +1，让所有镜头指纹失效、
# 下一轮自动重跑。v2 = 干净版（<d> 纯台词、去时间窗/角色名元指令、加画面无字约束）；
# v1 = 旧版（把说话人/时间窗注记塞进 prompt，导致画面烧乱码字幕、台词念错）。
PROMPT_VERSION = 2


# 生产档采样步数。当前直出配方是 pika_h3_flex_ref2va LoRA + lcm + ManualSigmas 6 步，
# 实测已能出片；原始生产链的 Singularity int8 + res_multistep 20 步未采用（更慢）。
PROD_STEPS = int(os.environ.get("SD_STUDIO_PROD_STEPS", "6"))

# 生产档单次直出的分辨率（与 ResolutionSelector 9:16 0.6MP 一致）
PROD_W = int(os.environ.get("SD_STUDIO_PROD_W", "608"))
PROD_H = int(os.environ.get("SD_STUDIO_PROD_H", "1056"))

# 是否允许 preencode + batch 批量出片。默认关闭。
# 18.7.7 已查明根因：预编码模板用 easy promptLine 把提示词按行拆成 6 段 conditioning，
# 旧保存节点只留下最后一段（29 个文本 token），所以 batch 出的是定妆图复刻。
# 模板已改为 PrimitiveStringMultiline（与直出一致，1 段 / 260 文本 token），
# 实测 batch 画面已恢复提示词语义；但采样配方（sigmas/VAE/CLIP）与直出仍不同，
# 且单镜耗时未见优势，因此继续保持关闭，待配方对齐与性能复测后再置 1。
ALLOW_BATCH = os.environ.get("SD_STUDIO_ALLOW_BATCH", "0") == "1"

# ---- 首帧图：Qwen-Image-2.1（本地 ComfyUI）----
# 实测 2026-12-01：turbo int8 + qwen3vl_8b 文本编码器 + 2.1 VAE，
# 两张定妆图作 <image1>/<image2> 时人物身份能稳住，8 步出图约 20s（384×672 试跑）。
FIRSTFRAME_UNET = os.environ.get(
    "SD_STUDIO_FF_UNET", r"Qwen\qwen_image_2.1_turbo_int8_convrot.safetensors")
FIRSTFRAME_CLIP = os.environ.get(
    "SD_STUDIO_FF_CLIP", "qwen3vl_8b_int8_convrot.safetensors")
FIRSTFRAME_VAE = os.environ.get(
    "SD_STUDIO_FF_VAE", "qwen_image_2.1_vae_bf16.safetensors")
# turbo 是 8 步蒸馏模型；换成全能版 qwen_image_2.1_int8_convrot 时把 sigmas 换成
# 空串（走 KSampler 分支）或按官方 25 步配方给一段新的 sigmas。
FIRSTFRAME_SIGMAS = os.environ.get(
    "SD_STUDIO_FF_SIGMAS",
    "1.0, 0.978453, 0.95418, 0.926626, 0.89508, 0.845148, 0.704534, 0.414568, 0")
FIRSTFRAME_CFG = float(os.environ.get("SD_STUDIO_FF_CFG", "1.0"))
FIRSTFRAME_SAMPLER = os.environ.get("SD_STUDIO_FF_SAMPLER", "euler")
# 参考图送进文本编码器前统一缩到约 resolution² 像素（模型原生按 32 对齐）
FIRSTFRAME_REF_RES = int(os.environ.get("SD_STUDIO_FF_REF_RES", "1024"))
# 出图分辨率：竖屏 9:16 ≈ 1MP，比生产档 608×1056 高一档，留给裁切与图生视频
FIRSTFRAME_W = int(os.environ.get("SD_STUDIO_FF_W", "768"))
FIRSTFRAME_H = int(os.environ.get("SD_STUDIO_FF_H", "1344"))
# 场景图是否作第三个参考。默认关，与视频档同一条经验：整张实景照会被复刻成空镜。
FIRSTFRAME_USE_SCENE = os.environ.get("SD_STUDIO_FF_SCENE", "0") == "1"

# ---- 一键直出：ComfyUI 进程看护 ----
# 长跑几小时，ComfyUI 崩一次整条流水线就停在那儿。这里保存「怎么把它重新拉起来」：
# 命令行与 Comfy Desktop 实际启动的完全一致（从进程命令行抄的），
# 参数用列表传，不做 shell 拼接——带空格的路径曾经把 --extra-model-paths-config
# 截断成 C:\Users\...\AppData\Roaming\Comfy，ComfyUI 直接起不来。
COMFY_AUTO_RESTART = os.environ.get("SD_STUDIO_NO_LAUNCH", "0") != "1"
COMFY_EXE = os.environ.get(
    "SD_STUDIO_COMFY_EXE",
    r"C:\Users\Administrator\ComfyUI-Installs\ComfyUI\ComfyUI\.venv\Scripts\python.exe",
)
COMFY_MAIN = os.environ.get(
    "SD_STUDIO_COMFY_MAIN",
    r"C:\Users\Administrator\ComfyUI-Installs\ComfyUI\ComfyUI\main.py",
)
COMFY_CWD = os.environ.get(
    "SD_STUDIO_COMFY_CWD", r"C:\Users\Administrator\ComfyUI-Installs\ComfyUI")
# 模型路径配置：留空则自动在 Comfy Desktop 的实例目录里找最新的 yaml
COMFY_MODEL_YAML = os.environ.get("SD_STUDIO_COMFY_YAML", "")
COMFY_READY_TIMEOUT = int(os.environ.get("SD_STUDIO_COMFY_READY_TIMEOUT", "600"))
COMFY_RESTART_COOLDOWN = int(os.environ.get("SD_STUDIO_COMFY_COOLDOWN", "90"))
COMFY_LOG_DIR = os.path.join(DATA, "logs")

# ---- 一键直出：自动监督 ----
# 单个镜头/素材连续失败几次后不再重试（每次重试都算一次，不含首次）
RUN_ITEM_RETRY = int(os.environ.get("SD_STUDIO_RUN_RETRY", "3"))
# 一条流水线里最多重启几次 ComfyUI；超过就判定环境有问题，停下来报错
RUN_MAX_RESTARTS = int(os.environ.get("SD_STUDIO_RUN_MAX_RESTARTS", "8"))
RUN_QA_CHUNK = int(os.environ.get("SD_STUDIO_RUN_QA_CHUNK", "3"))

# ---- 跨进程 GPU 互斥（移植豆包 gpu.lock）----
# 默认关闭：单进程内 worker.BUSY 已串行，开启后主要防「另一个 studio 进程 /
# 外部脚本同时喂 ComfyUI」抢显存。开启方式：SD_STUDIO_GPU_LOCK=1
GPU_LOCK = os.environ.get("SD_STUDIO_GPU_LOCK", "0") == "1"
GPU_LOCK_WAIT = int(os.environ.get("SD_STUDIO_GPU_LOCK_WAIT", "1800"))

DEFAULT_STYLE = (
    "现代都市写实真人短剧，9:16 竖屏，浅景深，电影级皮肤质感与细腻光影，"
    "统一主色为暖白、深灰与木色，机位以固定与缓推为主"
)

for _d in (DATA, EXPORTS, COMFY_LOG_DIR):
    os.makedirs(_d, exist_ok=True)

# 视频提示词结构层：把 shot_size / scene（地点·内外·时段）/ camera 编进 H3 提示词。
# 规范 V1.3.1（02 §1/§2、05 §2.4）要求景别在开头、运镜写成句子、地点可解析；
# 本系统旧模板只编 body+dialogue+soundscape，三项全缺 —— 单镜无运镜时 H3 有概率
# 自己补切点，出来"一条镜两个画面"。按校对报告结论（影响出片质量最大的一项）
# 默认开启；确需退回旧行为（比对历史产物、平移旧 hash）用 SD_STUDIO_PROMPT_STRUCT=0。
# 注意：开启后 content_hash 变化，未锁定镜头会被判「内容已改」，属预期。
PROMPT_STRUCT = os.environ.get("SD_STUDIO_PROMPT_STRUCT", "1") == "1"
