# MiniMax‑H3 提示词全库 V1.1

## 第一页：全书目录

> 
> 以下内容可直接粘贴到存档文档开头，作为文档首页目录；后续扩充分类时，只需在对应部分追加同级条目，层级编号不会被打乱。

---

### 文档信息与使用指引

- 版本记录：V1.0 初始合并 → V1.1 开源社区校验补充
- 校验来源：官方 API 文档 / GitHub 开源仓库 / ComfyUI 社区实测 / 项目实测踩坑
- 适用场景：短剧批量生产、数字人口播、武侠仙侠打斗、法术特效、场景空镜、多角色对手戏
- 阅读路径建议：编剧看第三、四部分 → 分镜师看第三部分 → 提示词工程师看第一、二、三部分 → QA 看第五部分 → 工程对接看第六部分
- 工程红线速览（8 条强制约束）

### 全书结构总览

| 部分 | 主题 | 定位 |
| --- | --- | --- |
| 第一部分 | 基础总则与核心规范 | 模型参数、结构范式、术语底座 |
| 第二部分 | 分类提示词模板库 | 打斗 / 法术 / 场景 / 人物四大生产库 |
| 第三部分 | 分镜制作工业化规范 | 分镜语法、状态继承、资产分级、锚定防错 |
| 第四部分 | 台词与音频全规范 | 台词语法、音色、语速、乱语抑制 |
| 第五部分 | 质量管控体系 | 检查卡、全分类清单、故障排坑总表 |
| 第六部分 | 短剧工厂工程化落地 | 流水线、分镜表、JSON 索引、API 对接 |
| 第七部分 | 附录 | 枚举对照、正反对照、来源索引、片段库 |

---

### 第一部分 基础总则与核心规范

**第1章 模型基础与官方参数**

- 1.1 模型核心规格与 Ref2VA 素材硬上限
- 1.2 两种标准结构：三段式 / 六段式（Full‑Reference）

**第2章 提示词底层规则**

- 2.1 五大生成模式路由（T2VA / I2VA / FL2VA / L2VA / Ref2VA）
- 2.2 三大字段职责边界隔离
- 2.3 锚定纪律总纲
- 2.4 正向约束原则

**第3章 专业术语总库**

- 3.1 运镜与景别术语
- 3.2 光影画质术语
- 3.3 打斗专项术语（六拍 / 因果链 / 力场 / 轴线）
- 3.4 法术专项术语（碰撞轴线 / 激活顺序 / 反作用链）
- 3.5 场景专项术语（空间锚定 / 深度分层 / 环境反馈）
- 3.6 人物专项术语（身份锚定 / 保留强度枚举）
- 3.7 音效与配乐术语

### 第二部分 分类提示词模板库（核心生产库）

**第4章 打斗类模板（六拍冲击体系）**

- 4.1 方法论：单次决定性交锋六拍结构与因果链
- 4.2 徒手格斗模板（重量传递链、接触形变）
- 4.3 刀剑兵器对决模板（中线控制、交剑杠杆）
- 4.4 软兵器（鞭 / 绳镖）专项模板
- 4.5 现代近身格斗模板
- 4.6 单人武术套路模板
- 4.7 群战混战模板
- 4.8 Boss 战模板（体型差、惯性制动、阶段转换）
- 4.9 打斗类通用约束与排坑清单

**第5章 法术与特效类模板**

- 5.1 方法论：能量因果链（来源‑路径‑反作用）
- 5.2 灵力汇聚迸发模板
- 5.3 火系、雷系单体法术模板
- 5.4 双方法术对轰模板（碰撞轴线、径向冲击波）
- 5.5 结界护盾防御模板
- 5.6 法阵结印模板（激活顺序、传导路径）
- 5.7 召唤兽成形模板
- 5.8 变身 / 觉醒过渡模板
- 5.9 法术类通用约束与排坑清单

**第6章 场景空镜类模板**

- 6.1 方法论：空间锚定清单、连续性原则
- 6.2 古风建筑空镜（古殿晨雾、江南雨夜长街）
- 6.3 玄幻秘境空镜（云海山巅、水晶洞窟）
- 6.4 赛博都市空镜
- 6.5 自然山水空镜
- 6.6 古战场废墟空镜
- 6.7 动态追逐场景模板
- 6.8 场景类通用约束与排坑清单

**第7章 人物角色类模板**

- 7.1 方法论：身份逐项锚定原则
- 7.2 仙侠角色模板
- 7.3 真人影视剧角色模板
- 7.4 二次元动漫角色模板
- 7.5 数字人口播模板
- 7.6 双人对手戏对话模板
- 7.7 变身 / 觉醒 / 黑化过渡模板
- 7.8 多角色同框模板（身份区分，同镜开口≤4 人）
- 7.9 人物类通用约束与排坑清单

### 第三部分 分镜制作工业化规范

**第8章 分镜语法基础规则**

- 8.1 切镜原则：无新信息，绝不切镜
- 8.2 Shot 编号与时间戳语法铁则
- 8.3 字段归属规范
- 8.4 五大模式分镜特殊限制

**第9章 跨镜头状态继承机制**

- 9.1 全局上下文前置区标准写法
- 9.2 单镜头继承锁标准短句
- 9.3 状态变更显式声明规则
- 9.4 坐骑 / 载具 / 关键道具防丢失方案

**第10章 资产分级管理规范**

- 10.1 资产三级分类：永久主体 / 临时一次性资产 / 场景基底
- 10.2 subject_definitions 定义规范与优先级声明
- 10.3 临时群演 / 临时道具标注与退出机制
- 10.4 锚定错误根因、现象、修复对照表

**第11章 人物锚定防错完整规范**

- 11.1 锚定错误四大根因
- 11.2 参考图制作标准
- 11.3 提示词内匹配强化写法
- 11.4 分镜时序编排防错策略
- 11.5 音画双绑定锁定方案（Subject‑S‑Audio 一一对应）

### 第四部分 台词与音频全规范

**第12章 台词基础语法规范**

- 12.1 `<d>` 标签铁则
- 12.2 说话人 ID 分配与复用规则
- 12.3 字段边界隔离
- 12.4 画外音 / 旁白专项写法
- 12.5 跨镜头连续台词与截断标记

**第13章 音色一致性控制**

- 13.1 音色描述标准范式
- 13.2 Ref2VA 音频参考绑定写法与素材上限
- 13.3 跨镜头音色统一策略
- 13.4 音频保留强度枚举对照表

**第14章 语速控制与字数预算**

- 14.1 核心机制：词数驱动语速
- 14.2 中文语速档位系数
- 14.3 中文台词长度速查表
- 14.4 气口、停顿、吸气标记用法
- 14.5 台词超限时处置流程

**第15章 乱语抑制与故障排查**

- 15.1 常见台词故障现象‑根因‑修复
- 15.2 乱语抑制兜底约束短语
- 15.3 规避画面烧字幕策略

### 第五部分 质量管控体系

**第16章 分镜提交前终极检查卡**

- 16.1 模式终审
- 16.2 语法与镜头逻辑检查
- 16.3 人物稳定性检查
- 16.4 台词与音频专项检查
- 16.5 特效、光影与场景检查
- 16.6 高风险镜头专项强检
- 16.7 终审 6 条黄金铁律

**第17章 全分类总检查清单**

- 17.1 全局通用检查项
- 17.2 打斗类专项检查项
- 17.3 法术类专项检查项
- 17.4 场景类专项检查项
- 17.5 人物类专项检查项
- 17.6 跨分类组合检查项
- 17.7 致命错误快速对照清单

**第18章 全大类故障排坑总表**

- 18.1 画面类故障
- 18.2 人物类故障
- 18.3 台词音频类故障
- 18.4 分镜与连续性故障

### 第六部分 短剧工厂工程化落地

**第19章 剧本‑分镜‑提示词完整流水线**

- 19.1 全流程步骤
- 19.2 数据库分镜表标准字段设计
- 19.3 提示词自动编译规则

**第20章 模板库结构化索引 JSON**

- 20.1 JSON 分类索引结构
- 20.2 模板拼接调用规则

**第21章 API 对接与批量生成最佳实践**

- 21.1 API 字段映射表
- 21.2 Ref2VA 素材数量硬限制
- 21.3 批量渲染策略
- 21.4 版本管理与迭代归档机制

### 第七部分 附录

- 附录A 保留强度枚举完整对照表（视觉 A‑1 / 音频 A‑2）
- 附录B 失效否定写法 → 正向可验证写法对照表
- 附录C 参考来源索引（官方 / GitHub / 社区 / 文档衍生说明）
- 附录D 重要生产警告（工程红线 8 条）
- 附录E 通用约束片段库（E‑1 身份防互换 / E‑2 台词乱语抑制 / E‑3 特效光影 / E‑4 继承锁 / E‑5 打击减速 / E‑6 旁白模板）
- 附录F 全套文档版本变更记录

---

### 第八部分 分类经验全档（一手底稿 · 未删减）

- 8.0 篇章索引与正文对照
- 8.1 校对记录（整合时核对出的冲突与差异）
- 8.2 经验档全文（打斗/徒手/剑斗/Boss/法术/场景/人物/检查清单/台词/语速/字数/时间轴）

### 后续扩充位（预留）

- 第22章 妖兽 / 坐骑类模板（预留）
- 第23章 回忆闪回 / 慢镜头模板（预留）
- 第24章 港风 / 恐怖 / 水墨等国风分支风格库（预留）
- 第25章 校验脚本与自动化工具说明（预留）

---


## 第一部分：基础总则与核心规范

> 
> 版本：V1.1；更新时间：2026‑12‑04
> 校验来源：MiniMax官方API文档、GitHub开源社区（ayase0307/h3‑combat‑impact、kangarooking/ai‑short‑drama‑resources、benny108/minimax‑h3‑prompt‑engineering‑cn）、ComfyUI社区实测踩坑汇总
> 文档性质：正式存档文档，用于短剧工厂流水线，支持人工审阅、脚本解析、JSON提取

## 第1章 模型基础与官方参数

### 1.1 模型核心规格与Ref2VA素材硬上限

- 基础模型：**H3‑Base**；再生增强模块：**H3‑Regenerate‑2K**
- 原生帧率固定：**24fps**；音频输出：32kHz立体声
- 分辨率规则：短边强制 **768像素（64对齐）**
  - 竖屏标准：`768×1344`
  - 横屏标准：`1344×768`
  - 说明：2K属于后再生输出，模型原生不直接输出2K分辨率
- 时长约束：单次生成片段 **4‑15秒**，不可小于4秒，不可大于15秒

**Ref2VA 官方API素材硬上限（生产必须遵守，超限直接报错）**

| 素材类型 | 最大数量 | 单段时长限制 | 合计总时长限制 | 补充规则 |
| --- | --- | --- | --- | --- |
| 参考图像 | 9张 | ‑ | ‑ | 用于身份、场景、构图锚定 |
| 参考视频 | 3段 | 2‑15s | ≤15s | 动作、镜头节奏参考 |
| 参考音频 | 3段 | 2‑15s | ≤15s | 音色、语速、韵律参考；**音频不可单独提交，必须搭配图像/视频素材** |
| 全部素材总和 | ≤12个 | ‑ | ‑ | 图像+视频+音频总数不能超过12 |

### 1.2 两种标准结构：三段式 / 六段式（Full‑Reference）

#### ① 三段式 Base 结构

适用模式：T2VA / I2VA / FL2VA / L2VA；用于无参考素材，或者仅首尾帧图片参考。

```
integrated_multimodal_description: [Shot1] 视觉时序、动作、台词、运镜、光影、一致性约束
overall_soundscape: 画内物理音效、非语言人声（呼吸、喘息）
non_diegetic_music: 观众侧BGM；不需要配乐填写 N/A
```

#### ② 六段式 Full‑Reference（Ref2VA，短剧工厂主力生产结构）

适用模式：Ref2VA多参考生成，同时传入人物、场景、音频、动作参考素材。

```
subject_definitions: 全部参考资产定义，写明身份、职责边界、不迁移内容
summary: 本段视频物理目标，可验证终点状态，禁止纯情绪化描述
retention_analysis: 每一项资产使用官方枚举声明保留强度，写明禁止迁移的内容
detailed_description: [Shot1][Shot2...]分镜时序，全部视觉、动作、台词、运镜
overall_soundscape: 画内物理音效
non_diegetic_music: 观众侧背景音乐
```

## 第2章 提示词底层规则

### 2.1 五大生成模式路由表

| 模式 | 触发条件 | 使用结构 | 锚定规则 |
| --- | --- | --- | --- |
| T2VA 文生视频 | 完全不提供任何图片、音频、视频素材 | 三段式 | 禁止任何`<Picture>`、帧对齐语句 |
| I2VA 首帧图生视频 | 仅上传1张首帧参考图 | 三段式 + 首帧对齐行 | 仅0.00s做首帧锚定；**禁止重复描述首帧已有的静态形象、服装、构图，仅补充动态变化** |
| FL2VA 首尾帧插值 | 上传首帧+末帧两张参考图 | 三段式 + 双帧对齐行 | 优先单连续镜头；大量切镜会破坏平滑过渡，引发跳变 |
| L2VA 末帧反推 | 仅上传结束帧参考图 | 三段式 + 末帧对齐行 | 全部镜头状态向末帧收敛，避免镜头结尾发生突变 |
| Ref2VA 多参考生成 | 上传人物/场景/动作/音色等多项参考素材 | 六段式 | subject_definitions先定义资产，detailed_description后调用；音频素材不可单独提交 |

### 2.2 三大字段职责边界隔离

> 
> 核心：字段越界是乱音、乱台词、配乐异常最主要诱因。

| 字段 | 主要职责 | 严禁写入内容 |
| --- | --- | --- |
| integrated_multimodal_description / detailed_description | 画面时序逻辑：风格、景别、主体、动作、切镜、台词`<d>`标签、运镜、光影、转场、一致性约束 | 环境音效、观众侧背景音乐 |
| overall_soundscape | 画内物理音效：碰撞声、脚步声、风声、物体交互声、呼吸喘息等非语言人声 | 角色对白台词、观众侧BGM；   ⚠️画内角色可听见的音乐（收音机、现场演奏）写进视觉描述字段，不要写在此处 |
| non_diegetic_music | **只有观众能听见的背景音乐**，乐器、节奏、动态强弱变化 | 角色对白、画内物理音效 |

> 
> 重要：不需要背景音乐，必须显式填写 `N/A`；字段留空模型会自动随机生成BGM。

### 2.3 锚定纪律总纲

1. **无参考绝不写锚定标签**：没有上传对应素材，禁止书写 `<Picture>`、`<Subject>`、`<Audio>` 任何锚定标签。
2. 每一项参考资产职责必须单一，在`subject_definitions`明确写明：**该参考负责什么，不负责什么**。
3. `retention_analysis`必须使用官方4种保留强度枚举，禁止自由散文式描述保留规则。
4. 临时群演、路人、一次性道具：**禁止注册为全局 Subject**；仅在本镜头描述，标注：`only exist in this shot, untracked`。
5. I2VA模式约束：首帧图片已经呈现的形象、服装、构图，文字描述不再重复复述，仅补充画面会发生的动态变化。

### 2.4 正向约束原则

> 
> H3不存在独立negative‑prompt负向提示词字段，单纯否定句式约束力极弱。**所有禁止类要求，全部改写为可验证的正向状态描述。**

| 无效否定写法（不推荐） | 改写为正向生效写法 |
| --- | --- |
| 不要两个人物互换屏幕侧 | 冷色刃光始终在画面左侧，暖色刃光始终在画面右侧 |
| 不要爆炸乱发光 | 风压先压平衣料，瓦片震松弹起，无火光爆发 |
| 不要变脸 | 保留：脸型、发型、服装层次、标志性配饰（至少三项具体特征） |
| 不要AI乱加台词 | 严格朗读`<d>[Chinese]`内部全部文字，不增、不减、不改写、不即兴发挥 |

## 第3章 专业术语总库

### 3.1 运镜与景别术语

#### 景别

```
extreme wide shot 极远景
wide shot 全景
medium‑wide shot 中全景
medium shot 中景
medium close‑up 中近景（口播镜头优先选用）
close‑up 特写
extreme close‑up 大特写
two‑shot 双人同框
over‑the‑shoulder 过肩镜头
POV shot 主观视角
```

#### 官方运镜动词（标准拼装范式：**运动类型 + 幅度 + 速度**）

- 机位纵深移动：`Push In`向前推进 / `Pull Out`向后拉远
- 焦距变化（机位不动）：`Zoom In` / `Zoom Out`
- 机位不动，镜头摇转：`Pan Left / Pan Right`水平摇；`Tilt Up / Tilt Down`俯仰摇
- 整机位空间平移：`Truck Left / Truck Right`横向平移；`Pedestal Up / Pedestal Down`垂直升降
- 环绕主体：`Arc Shot`环绕主体
- 跟随运动主体：`Tracking Shot`跟拍
- 稳定度控制：`Static Shot`固定机位；`Shake Slightly`轻微手持晃动

#### 幅度与速度修饰短语

```
with small amplitude 小幅度
with large amplitude 大幅度
at slow speed 慢速
at fast speed 快速
```

> 
> 社区实测提示：环绕运镜稳定性，`Truck Left + Pan Right`组合写法优于单独写`Arc Shot`。

### 3.2 光影画质术语

```
volumetric light 体积光
soft diffused light 柔光漫射
rim light 轮廓光
backlight 逆光
golden‑hour sunset light 黄昏黄金光
high‑contrast 高对比度
shallow depth of field 浅景深虚化
volumetric fog 体积雾
light bloom 辉光
wet‑surface reflections 湿润表面反光
35mm film grain 胶片颗粒
```

### 3.3 打斗专项术语（来源：ayase0307/h3‑combat‑impact 开源仓库六拍冲击体系）

**六拍冲击 six‑beat‑impact**

1. **Anticipation 蓄力**：占比最大；硬性规则：**蓄力时长 ≥ 接触时长的5倍；只书写身体运动，禁止写光效特效**
2. **Contact 接触**：约5%总时长，1‑2帧；做视觉断裂，画面过曝纯白或者压黑；不写大量火花特效
3. **Hit‑stop 打击停顿**：约15%时长；时间近乎冻结，碎屑尘土悬停；⚠️禁止角色摆pose、做表情表演
4. **Release 释放**：约25%时长；势能向外释放；**单次冲击仅允许一个视觉高潮**
5. **Reaction 反应**：约15%时长；受击方发生位移，头部、兵器滞后躯干运动
6. **Recovery 恢复**：约5%时长；落回防守架势，镜头回归稳定，为下一轮动作建立条件

**因果链 causal chain（不可跳过）**

> 
> 发起者 → 攻击目标 → 接触结果 → 对手先行反应 → 双方位移 → 下一动作启用条件

**力场 Force‑field 优先级（必须遵守）**
`air`空气交互 > `matter`物质破坏 > `light`光线效果 > `particles`粒子特效

**轴线 Alignment‑line**
双人打斗，必须使用画面内**可见标记锁定轴线**；禁止仅写抽象句子“180‑degree axis lock”。

### 3.4 法术专项术语

```
collision axis 碰撞轴线
midpoint 碰撞中点
radial propagation 径向冲击波
activation sequence 激活顺序
conduction path 能量传导路径
recoil chain 施法者反作用链
persistent mark 持续留存标记
```

> 
> 硬性约束：法术描述必须写明**能量来源、可追踪运动路径、环境/人物反作用反馈**；禁止直接写一团亮光凭空出现。

### 3.5 场景专项术语

```
scene‑anchor‑inventory 场景锚定清单（≥3项可验证空间位置 + 1项光照方向 + 1项材质）
screen‑side‑lock 屏幕侧位置锁定
floor‑plan‑lock 平面布局锁定
foreground/midground/background 前景‑中景‑背景分层
environmental‑feedback 环境对动作的物理反馈
```

### 3.6 人物专项术语

#### 保留强度枚举（retention_analysis固定枚举，**禁止自行创造新词**）

| 枚举值 | 释义 | 使用硬性要求 |
| --- | --- | --- |
| `fully_preserved` | 完整保留指定一组特征集 | **必须点名至少三项具体特征，不能只写“保留该角色”** |
| `partially_preserved` | 保留部分特征，允许指定局部发生改变 | 用于护甲破损、变身局部形态变化 |
| `attribute_transfer` | 仅迁移部分属性，不复制完整个体 | 仅迁移色调、画风等属性 |
| `weak_reference` | 仅借鉴氛围、色调、压迫感；**不复制构图、姿势、原始光照** | 氛围类参考专用 |

### 3.7 音效与配乐术语

1. **音效分类**：自然环境音、打斗碰撞音、法术能量音、室内底噪、非语言人声（呼吸、喘息）
2. **配乐描述维度**：乐器组成、节拍速度、动态强弱变化；

> 
> 限制：H3对复杂旋律走向遵循度很低，不要写大段旋律细节。

---

# MiniMax‑H3 短剧工厂提示词全库 V1.1

## 第二部分：分类提示词模板库（核心生产库）

> 
> 版本：V1.1；更新时间：2026‑12‑04
> 校验来源：MiniMax官方API文档、GitHub开源社区（ayase0307/h3‑combat‑impact、kangarooking/ai‑short‑drama‑resources、benny108/minimax‑h3‑prompt‑engineering‑cn）、ComfyUI社区实测踩坑汇总
> 文档性质：正式存档文档，用于短剧工厂流水线，支持人工审阅、脚本解析、JSON提取

## 第4章 打斗类模板（六拍冲击体系）

> 
> 底层理论来源：`ayase0307/h3‑combat‑impact` 六拍冲击结构；硬性规则：蓄力时长≥接触时长5倍；hit‑stop打击停顿阶段禁止角色摆pose、做表情。

### 4.1 方法论：单次决定性交锋六拍结构与因果链

#### 六拍时间与任务总览

| 拍 | 英文标识 | 时间占比 | 画面核心任务 | 禁止操作 |
| --- | --- | --- | --- | --- |
| ① | Anticipation 蓄力 | **35%**（六拍中最大，需 ≥ 接触瞬间的 5 倍） | 重心下沉、反向运动积蓄势能，只做身体动作 | 此处不写光效、能量爆发 |
| ② | Contact 接触 | 约5%(1‑2帧) | 接触瞬间视觉断裂，过曝纯白/压黑 | 不要大量火花特效，只做视觉断点 |
| ③ | Hit‑stop 打击停顿 | 约15% | 时间近乎冻结，碎屑、火星悬停；兵器/肢体保持接触 | 角色不能摆姿势、冷笑、做表演表情 |
| ④ | Release 释放 | 约25% | 势能向外释放；冲击波、尘环、物质碎屑 | **单次冲击只允许一个视觉高潮** |
| ⑤ | Reaction 反应 | 约15% | 受击方产生位移，头部、兵器滞后躯干运动 | 不要写受击方立刻稳住架势反击 |
| ⑥ | Recovery 恢复 | 约5% | 落回防守架势，镜头归稳，建立下一轮动作的条件 | 不要跳过恢复直接进入下一次攻击 |

#### 因果链 causal chain（不可跳过任意环节）

起手 → 攻击轨迹 → **对手应对（在碰撞前就已开始的预判反应）** → 碰撞 → 身体受力 → 环境反馈

> （2026‑12‑04 校正）旧稿写作「发起者 → 攻击目标 → 接触结果 → 对手先行反应 → 双方位移 → 下一动作启用条件」，把「对手反应」排在碰撞之后。按经验档的物理逻辑，对手的**预判反应**（重心先动、兵器先格）发生在碰撞之前，碰撞之后的是**受击反应**。两段都不可省，故合并为上面这条链。六拍对照：起手=蓄力、攻击轨迹=蓄力末段、对手应对=蓄力末段至接触前、碰撞=接触、身体受力=打击停顿与反应、环境反馈=释放。

#### 力场优先级

`air`空气交互 > `matter`物质破坏 > `light`光线效果 > `particles`粒子特效

#### 轴线规则

双人打斗禁止仅写“锁定180°轴线”否定语句；**必须使用画面可见标记（刃光颜色、身体朝向）锁定屏幕侧方位**。

### 4.2 徒手格斗模板（重量传递链、接触形变）

> 
> 核心要点：徒手格斗没有金属咬合；接触点写身体皮肉/衣物向内凹陷形变；重量传递链：后脚蹬地→髋部旋转→肩部随动→攻击肢体抵达接触点。

#### T2VA基础版

```
integrated_multimodal_description: [Shot 1] live‑action cinematic, medium shot, eye level, two fighters in casual wear, close grapple, elbow strike, dodge and counter, wet neon alley, wet asphalt reflections, high contrast cool lighting, Shake Slightly with small amplitude, tracking shot follows action, preserve identity of both fighters, no facial morph, no deformed limbs, stable lighting
overall_soundscape: dull body thud, rain splash, fabric tear sound, pavement footsteps, panting breath
non_diegetic_music: N/A
```

#### Ref2VA六段式完整模板（右直拳击打躯干）

```
subject_definitions:
<Subject 1>：防守方，脸型、发型、上衣层次、体型比例明确。
<Subject 2>：进攻方，体型、手部状态、标志性特征明确。
<Picture 1>：仅作为<Subject 1>身份锚点，不提供动作、光照、构图参考。

summary:
一次由<Subject 2>发起的右直拳击中<Subject 1>躯干。接触点在腹部中央偏左，<Subject 1>躯干先向内折叠，随后整体被推向画面右侧。

retention_analysis:
<Subject 1>: fully_preserved — 保留脸型、发型、上衣层次、体型比例。禁止迁移<Picture 1>的光照与背景。
<Subject 2>: partially_preserved — 保留体型与手部状态，禁止迁移参考图站姿。
镜头节奏: weak_reference — 仅借鉴压迫感，不复制机位与切点。

detailed_description:
[Shot 1｜中近景｜侧面低机位｜进攻方胸口始终朝右，承重脚为后脚；防守方胸口始终朝左]
Beat 1 · Anticipation 蓄力
<Subject 2> 后脚蹬入地面，髋部先于肩膀旋转，右肩随髋向后拉开，右拳停在防守位后方，衣物肩胛处绷紧。
Beat 2 · Contact 接触
右拳抵达<Subject 1>腹部中央偏左，拳面将衣物和皮肉向内压出凹陷，躯干在接触点周围开始向内折叠。画面过曝纯白2帧。
Beat 3 · Hit‑stop 打击停顿
接触点保持压入状态，拳面与躯干未分开。躯干在受力方向弯折但尚未整体位移。后脚溅起的水滴灰尘悬停空中，双方身体轮廓保持连接。
Beat 4 · Release 释放
<Subject 2> 后脚碾地，地面承重脚下方出现细微裂纹。<Subject 1>躯干沿出拳方向被推开，衣物冲击点周围向外翻卷。仅一个力场高潮。
Beat 5 · Reaction 反应
<Subject 1>躯干先向后弓，头部滞后于躯干甩向一侧，肩部不自主旋转。膝盖弯曲卸力，后脚拖地，踉跄半步。震颤在三分之一秒内衰减。
Beat 6 · Recovery 恢复
<Subject 1>落回防守架势，重心重新沉入前脚，呼吸可见。<Subject 2>右拳收回下颌附近，后脚保持在原始位置。

overall_soundscape:
蓄力：后脚碾地闷响，衣物绷紧摩擦声，鼻腔短促呼气。
接触：沉闷短促击打声，被白闪切断。
打击停顿：环境声骤降，只剩悬停水滴嘶声与受压短促呼气。
释放：后脚碾碎地面声，衣物翻卷布料声。
反应：脚步拖地声，膝盖卸力关节轻响。
恢复：两人呼吸声重回前景。

non_diegetic_music:
蓄力阶段低频持续音；接触瞬间完全静音2帧；打击停顿仅极高频悬停音；释放时低频回归，但不压过击打声与地面碾碎声。
```

### 4.3 刀剑兵器对决模板（中线控制、交剑杠杆）

> 
> 核心要点：接触优先刃‑刃中段咬合；交剑必须写明杠杆方向（向哪一侧施压）；强制约束：五指包握护手下方剑柄，剑身保持笔直，规避橡胶剑、手抓刃口bug。

#### T2VA基础版

```
integrated_multimodal_description: [Shot 1] Chinese historical drama realistic, wide shot, low angle, two swordsmen clash blades, slash, thrust and parry, bright sparks at contact point, misty bamboo grove, soft dawn volumetric fog, Arc Shot orbiting the fighters slowly, preserve identity of both fighters, weapon stays consistently in‑hand, no hand‑grab blade, preserve identity of both fighters, no facial morph, no deformed limbs, stable lighting, bamboo background consistent
overall_soundscape: metallic clang of blades, blade whoosh, bamboo rustle, heavy breathing, gravel footsteps
non_diegetic_music: epic ethnic strings, rhythmic heavy drum beats
```

#### Ref2VA交剑杠杆核心片段（嵌入detailed_description）

```
Beat 2 · Contact接触：两把剑在剑身中段刃对刃接触，steel‑on‑steel，画面短暂白闪2帧
Beat 3 · Hit‑stop打击停顿：两把剑保持咬合进入tsubazeriai交剑状态；明确向下施加压力；肩线收拢，肘部不锁死；剑尖持续锁定中线；火花钢屑悬停于接触点；脚下持续调整站姿，施加杠杆压力，不要只写blades locked
```

### 4.4 软兵器（鞭/绳镖）专项模板【V1.1开源社区补充】

```
subject_definitions:
<Subject 1>：防守方；脸型、发型、上衣层次、体型比例明确。
<Subject 2>：进攻方；体型；握持长软鞭；手部状态；标志性配饰。
<Picture 1>：仅作为<Subject1>身份锚点，不迁移姿势、光照、背景。

summary:
<Subject2>挥舞长鞭发起攻击；鞭身先舒展弯曲，鞭梢收紧击打目标；攻击后鞭身回弹，不凭空穿模。

retention_analysis:
<Subject 1>: fully_preserved — 保留脸型、发型、上衣层次、体型比例。禁止迁移参考图光照与背景。
<Subject 2>: partially_preserved — 保留体型、手部握持软鞭状态；禁止迁移参考图原始站姿。
武器软鞭: partially_preserved — 保留鞭的形制；允许物理弯曲、回弹；禁止凭空消失、穿入角色身体。
镜头节奏: weak_reference — 仅借鉴压迫感，不复制机位切点。

detailed_description:
[Shot 1｜中近景｜侧面机位｜进攻方胸口始终朝画面右侧，防守方胸口朝画面左侧]
Beat1·Anticipation蓄力
<Subject2>重心沉入后腿，肩腰依次旋转，长鞭沿着肩‑腰‑手臂依次舒展弯曲，鞭身保持连续，无断裂穿模。
Beat2·Contact接触
鞭梢收紧，抽打在<Subject1>前臂外侧；接触瞬间画面短暂白闪2帧。
Beat3·Hit‑stop打击停顿
鞭梢收紧点保持接触，鞭身处于张力拉直状态；碎屑、尘土悬停在接触位置；双方身体轮廓不分离。
Beat4·Release释放
鞭子张力释放向后回弹；被击中位置布料向内凹陷；地面被鞭风扫动扬起尘土；仅一个力场高潮。
Beat5·Reaction反应
<Subject1>受击打后身体向侧后方踉跄，手臂滞后躯干；震颤在1/3秒内衰减。
Beat6·Recovery恢复
<Subject2>收回软鞭落回防守姿态；鞭身自然垂落，呼吸可见。

overall_soundscape:
蓄力：鞭身挥舞划破空气呼啸声，脚步碾地闷响。
接触：鞭子抽打尖锐脆响，被白闪短暂切断。
打击停顿：环境声压低，仅有细微尘土嘶声。
释放：鞭身回弹呼啸声，布料抽打摩擦声。
反应：踉跄脚步摩擦声。
恢复：两人呼吸声回到前景。

non_diegetic_music:
蓄力低频持续音；接触瞬间静音2帧；打击停顿高频悬停音；释放低频回归，不覆盖鞭子抽打音效。
```

### 4.5 现代近身格斗模板

```
integrated_multimodal_description: [Shot 1] gritty live‑action, Shake Slightly with small amplitude, medium shot, two fighters in casual wear close combat, grapple and dodge, quick elbow strike, rainy alley, neon reflection, camera follows action, weapon stays in‑hand if exists, preserve both fighters identity, no extra limbs and distorted anatomy
overall_soundscape: body thud, wet pavement footsteps, cloth tearing, heavy panting
non_diegetic_music: N/A
```

### 4.6 单人武术套路模板

```
integrated_multimodal_description: [Shot 1] Chinese historical drama realistic, full shot, eye level, lone martial artist performs continuous spinning kick and palm strike, fluid weight transfer, stable grounded stance, ancient stone temple courtyard, golden hour warm side light, Static Shot, preserve character identity, no facial morph, no deformed limbs
overall_soundscape: sharp controlled breath, foot strike on stone, soft wind
non_diegetic_music: gentle guzheng, steady slow rhythm
```

### 4.7 群战混战模板

> 
> 生产约束：群战优先广角高机位，禁止特写混战；禁止给每一个群演分配Subject；群演标记 `anonymous background crowd, untracked, only exist in this shot`。

```
integrated_multimodal_description: [Shot 1] live‑action cinematic, extreme wide shot, high angle, a group of ancient soldiers fight in melee, spears and swords clash, bodies dodge and strike, dust kicked up, ruined battlefield at sunset, Push In slowly toward the center of combat, main hero in foreground center, anonymous background crowd, untracked, only exist in this shot, each combatant keeps stable proportion, no duplicated characters, preserve main hero identity
overall_soundscape: overlapping metal clangs, shouts, footsteps, dust wind rumble
non_diegetic_music: large epic orchestral score, rising tension
```

### 4.8 Boss战模板（体型差、惯性制动、阶段转换）

> 
> 核心规则：体型不靠数字描述，依靠**惯性制动+尺度参照物**；阶段转换必须是可验证物理事件，不能写“变得愤怒”；阶段切换使用硬切，不要单镜头渐变。

```
subject_definitions:
<Subject 1>：Boss，4‑5米级巨物；独眼、巨大肩甲、双手巨斧为不可变标志性特征。尺度参照物：翻倒矿车高度仅抵达Boss膝盖。
<Subject 2>：我方英雄，体型远小于Boss；服装、标志性配饰明确。
<Picture 1>：仅Boss身份锚定，不迁移光照、构图、原始姿势。

summary:
Phase1教学切片，Boss挥出横向重斩；英雄在最后一刻侧身闪避；Boss依靠踏出一脚完成惯性制动，刹车硬直作为本次交锋唯一输出窗口。

retention_analysis:
<Subject 1>: fully_preserved — 保留独眼、粗糙皮肤、巨大肩甲、巨斧形制。禁止迁移参考图光照背景构图。
<Subject 2>: partially_preserved — 保留体型、服装配饰，禁止迁移参考站姿。
场地: weak_reference — 仅继承矿坑阴冷潮湿氛围；允许墙体、轨道被武器破坏变形。

detailed_description:
[Shot 1｜低机位仰拍｜英雄位于画面下三分之一，Boss躯体从画面上方压入；翻倒矿车高度只到Boss膝盖]
Beat1·Anticipation蓄力
Boss将巨斧从右侧水平抬起，斧刃挥斩前存在短暂可观察悬停。英雄重心压低，视线紧盯斧刃。
Beat2·Contact接触
巨斧水平横扫向前，英雄在攻击有效距离的最后一刻侧身压低身体闪避；斧刃擦过英雄衣料，风压将布料贴紧身体。画面短暂黑闪2帧。
Beat3·Hit‑stop打击停顿
巨斧没有停下，Boss巨大质量带着武器继续向前旋转；斧刃狠狠劈砍砸入矿坑轨道地面；碎石金属碎片向外爆开；Boss必须踏出沉重一脚完成惯性制动。脚重重砸落地面，膝盖大幅弯曲，躯体向前倾；巨斧卡在轨道缝隙，形成硬直窗口。矿车作为尺度参照物保持可见。
Beat4·Release释放
地面裂纹从斧刃撞击点向外放射；尘土石块向外飞溅。只保留这一个视觉高潮。
Beat5·Reaction反应
Boss被自身惯性束缚，暂时无法发起下一击；英雄抓住窗口重新站直躯体，呼吸急促。
Beat6·Recovery恢复
Boss开始发力撬动卡在轨道的巨斧，窗口即将关闭；镜头逐步回归稳定。

overall_soundscape:
蓄力：厚重皮革金属绑带摩擦低频轰鸣，Boss风箱般沉重呼吸。
接触：巨斧破风低沉呼啸声，被黑闪切断。
打击停顿：巨斧撞击地面沉闷巨响，轨道金属撕裂脆响，石块碎片落地滞后音效。
释放：地面开裂震动闷响，碎石滚落。
反应：英雄鞋底泥地滑擦声，Boss受惯性的粗重喘息。
恢复：巨斧撬动金属摩擦刺耳声响。

non_diegetic_music:
蓄力低频缓慢抬升；斧刃撞击地面瞬间音乐完全静音一拍；窗口阶段仅稀疏悬停高频音，不建立完整旋律。
```

### 4.9 打斗类通用约束与排坑清单

1. ✅蓄力时长必须≥接触时长5倍，否则打击观感软绵绵如同摆拍。
2. ✅hit‑stop打击停顿阶段兵器/肢体必须保持接触；禁止角色做冷笑、摆pose表演。
3. ✅软兵器强制约束：鞭身保持连续，无断裂、无穿模。
4. ✅刀剑必须写明杠杆施压方向；仅写`blades locked`会生成两人举剑对脸无受力关系。
5. ✅单镜头运镜最多2条；高速打斗追加 `impact slows down for a beat`打击瞬间短暂减速。
6. ✅兵器统一约束：`weapon stays consistently in‑hand, no disappearance, no hand‑grab blade`五指包握护手下方剑柄，禁止手抓刃口。
7. ✅群战：广角高机位，临时群演标记untracked，**不要注册Subject**。
8. ❌禁止在hit‑stop写角色稳住身形反击，反击属于Recovery之后的下一回合动作。

## 第5章 法术与特效类模板

> 
> 底层方法论：能量因果链：**能量来源 → 可追踪运动路径 → 人物/环境反作用反馈**；禁止凭空生成一团亮光。

### 5.1 方法论：能量因果链（来源‑路径‑反作用）

1. 来源：掌心、法器、地面法阵、天空
2. 路径：可追踪运动轨迹、传导方向
3. 反作用：施法者自身受力形变位移；环境物体被推动、碎裂；粒子必须设置边界约束。

### 5.2 灵力汇聚迸发模板

#### T2VA版

```
integrated_multimodal_description: [Shot 1] 3D CG xianxia style, medium shot, eye level, robed cultivator raises one palm, spiritual particles swirl inward and condense above the palm, then energy pulse bursts outward, soft light bloom, volumetric glow, mist drifts around, Push In slowly toward the palm, magic effect localized only around the hand, preserve cultivator identity, no facial morph, no deformed limbs, stable lighting
overall_soundscape: low resonant energy hum, crackling particle sound, soft shockwave whoosh, quiet wind
non_diegetic_music: ambient synth pad, volume rises at the moment of burst
```

### 5.3 火系、雷系单体法术模板

##### 火球术 T2VA

```
integrated_multimodal_description: [Shot 1] fantasy cinematic, medium shot, eye level, sorcerer gathers blazing flame between hands, a fire orb forms, then launches forward with a trailing streak of embers, heat haze distortion along the path, sparks scatter, dark cavern background, Tracking Shot follows the flying fireball, magic effect localized to fire orb and trail, preserve sorcerer identity
overall_soundscape: fire roar, sizzle, pop of embers, cave echo
non_diegetic_music: deep orchestral bass swell, peak when fireball launches
```

##### 雷法闪电 T2VA

```
integrated_multimodal_description: [Shot 1] dark fantasy CG, medium full shot, low angle, caster channels lightning along the forearm, jagged electric branches crackle outward, brief flash strobing at discharge point, fine static sparks, stormy rainy cliff background, Arc Shot with small amplitude, lightning effect limited to arm and discharge path, preserve caster identity
overall_soundscape: sharp thunder crack, static hiss, steady rain patter
non_diegetic_music: tense low strings, sharp accents on each lightning strike
```

### 5.4 双方法术对轰模板（碰撞轴线、径向冲击波）

> 
> 硬性规则：建立`collision axis`碰撞轴线；两侧蓄力态外观至少两项区分（颜色、几何形态、运动方式）；冲击波沿垂直轴线径向释放；施法双方具备反作用链。

### 5.5 结界护盾防御模板

```
integrated_multimodal_description: [Shot 1] stylized fantasy CG, medium shot, eye level, character unfolds translucent hexagonal energy barrier in front of body, an impact strikes the shield, concentric ripple shockwaves spread across the surface, particles disperse at impact point, Static Shot, barrier stays centered in front of character, magic effect localized on barrier surface, preserve character identity
overall_soundscape: sustained low energy hum, resonant thrum on impact, glass‑like faint resonance
non_diegetic_music: N/A
```

### 5.6 法阵结印模板（激活顺序、传导路径）

> 
> 硬性：符文按顺序点亮（内环→外环 /顺时针），禁止全部同时亮起；写明能量传导路径`conduction path`；激活完成后保留`persistent mark`持续标记。

### 5.7 召唤兽成形模板【V1.1社区kangarooking/ai‑short‑drama‑resources补充】

```
subject_definitions:
<Subject1>施法者；脸型发型服装配饰；
<Subject‑Creature1>召唤目标巨兽；外形、体型特征；
<Picture1>仅为施法者身份锚定，不迁移姿势光照背景。

summary:
施法者脚下法阵按顺序激活；能量从法阵向上凝聚，逐步勾勒巨兽轮廓；实体逐步成形；新旧形态存在连续过渡，不直接凭空跳变。

retention_analysis:
<Subject1>: fully_preserved，保留脸发型服装；禁止迁移参考图光照背景。
<Subject‑Creature1>: partially_preserved；保留巨兽外形轮廓；成形过程允许逐步显现。
法阵标记: partially_preserved；符文顺序点亮；激活完成后地面留存持续发光印记。

detailed_description:
[Shot1｜中全景｜低机位]
Beat1·法阵激活
脚下地面法阵由内环向外环依次点亮；符文顺时针依次激活，不同时全部亮起；能量传导路径从地面向上。
Beat2·凝聚起始
稀薄半透明轮廓从法阵中心升起；粒子被约束在轮廓边界以内，禁止粒子随机乱飞。
Beat3·轮廓勾勒
巨兽轮廓逐步加厚，躯体从下向上依次成形；每一段躯体成形可见过渡帧；旧的能量光晕没有瞬间消失。
Beat4·实体固化
躯体完成实体化；四肢、头部轮廓完整；巨兽站立在法阵上方。
Beat5·反作用反馈
施法者承受反作用力，后脚向后滑动半步；衣袍被上升气流向外推开。
Beat6·恢复
法阵亮度降低，地面残留淡符文印记；巨兽稳定站立，呼吸可见。

overall_soundscape:
法阵嗡鸣逐步升高；粒子凝聚细微嘶声；巨兽躯体成形低沉轰鸣；地面石块细微震动；施法者呼吸声。

non_diegetic_music:
蓄力阶段缓慢上升低频；成形瞬间短暂静音；实体完成后氛围音乐铺开，不覆盖实体轰鸣音效。
```

### 5.8 变身/觉醒过渡模板

> 
> 硬性约束：新旧形态必须具备连续过渡帧，禁止旧形态直接消失、新形态凭空弹出；核心身份特征（脸型、标志性配饰）全程可读。

### 5.9 法术类通用约束与排坑清单

1. ✅所有光效必须写 `magic effect localized only at xxx`，限定生效范围，防止光效到处乱飞。
2. ✅法阵必须写明符文**激活顺序**，禁止写所有符文同时亮起。
3. ✅召唤/变身必须存在连续过渡帧，禁止直接跳变形态。
4. ✅施法角色必须写反作用链，不能全程纹丝不动站桩。
5. ✅粒子必须绑定约束：边界约束 /路径约束 /触发约束 /密度梯度，禁止无约束随机粒子云。
6. ❌禁止只写“绚丽神光”，必须写明能量来源、运动路径、环境反作用。

## 第6章 场景空镜类模板

### 6.1 方法论：空间锚定清单、连续性原则

> 
> 一致性不靠“保持场景不变”空话；**每段场景至少≥3项可验证空间锚点+1个明确光照方向+1项材质描述**。
> 锚点：门窗、标志性建筑、道具的屏幕方位；光照写明光源来自哪一个空间方向；材质写明墙面地面表面类型。

### 6.2 古风建筑空镜

#### 古殿晨雾

```
integrated_multimodal_description: [Shot 1] Chinese historical realistic, wide shot, low angle, ancient wooden temple with upturned eaves, thin morning mist drifts slowly between pillars, smoke curls upward from incense burner, soft golden dawn volumetric light, Pedestal Up slowly, architectural layout and details remain consistent, stable lighting, no random floating objects
overall_soundscape: soft wind through wooden beams, faint distant bird chirp, quiet incense hum
non_diegetic_music: slow guzheng ambient, gentle and quiet
```

#### 江南雨夜长街

```
integrated_multimodal_description: [Shot 1] Chinese historical realistic, medium wide shot, eye level, stone flagstone alley, grey tile roof, continuous fine rain falls, puddles ripple when raindrops land, dim paper lantern glow reflects on wet ground, Truck Right slowly, building layout consistent, stable lighting
overall_soundscape: continuous light rain patter, distant dripping water, soft wind
non_diegetic_music: N/A
```

### 6.3 玄幻秘境空镜

#### 云海山巅

```
integrated_multimodal_description: [Shot 1] Xianxia 3D CG, extreme wide shot, high angle, towering mountain peak above endless sea of clouds, cloud layers flow and roll slowly, pale blue backlight, faint scattered glowing spirit motes drift in air, Push In slowly toward the cliff edge, terrain fixed, cloud movement smooth
overall_soundscape: deep wind roar across mountain, faint low resonant ambient hum
non_diegetic_music: spacious ethereal orchestral ambient, slow build
```

#### 水晶洞窟

```
integrated_multimodal_description: [Shot 1] Fantasy 3D CG, medium wide shot, eye level, huge underground cave, crystal stalactites hang from ceiling, pale cyan light radiates from crystal clusters, thin mist drifts along cave floor, Arc Shot with small amplitude, cave structure unchanged, glow intensity stable
overall_soundscape: water dripping, low cave reverberation, quiet energy hum
non_diegetic_music: mysterious sparse flute ambient
```

### 6.4 赛博都市空镜

#### 雨夜霓虹小巷

```
integrated_multimodal_description: [Shot 1] Live‑action cyberpunk cinematic, wide shot, high angle, narrow city alley, tall dense buildings, colorful neon signs glow, heavy rain falls, wet pavement distorts neon reflections, steam rises from ground vents, Truck Left slowly, sign layout fixed, neon glow stable, no sign text random change
overall_soundscape: rain splashing, distant city traffic hum, steam hiss
non_diegetic_music: low slow synth ambient
```

### 6.5 自然山水空镜

#### 湖面晨光

```
integrated_multimodal_description: [Shot 1] Photorealistic landscape, wide shot, eye level, quiet lake surrounded by green hills, calm water surface, soft golden morning light, gentle ripples spread outward when breeze passes, water mist hovers low above water, Static Shot, shoreline fixed, smooth natural movement
overall_soundscape: soft wind, water lapping shore, bird chirps
non_diegetic_music: light acoustic piano
```

### 6.6 古战场废墟空镜

```
integrated_multimodal_description: [Shot 1] Historical cinematic, extreme wide shot, high angle, ruined ancient battlefield, broken spears and scattered stone debris on dry earth, thin dust drifts slowly, warm orange sunset side light, Push In slowly toward the wreckage distribution center, terrain and ruins fixed, dust movement slow and local
overall_soundscape: dry wind whistling, faint distant stone scrape
non_diegetic_music: solemn low strings, melancholy tone
```

### 6.7 动态追逐场景模板

> 
> 速度依靠**背景视差、拖拽碎屑气流**表达，不要单纯写“极速飞驰”形容词；主体画面相对位置固定，环境产生运动模糊。

### 6.8 场景类通用约束与排坑清单

1. ✅每个场景至少设置≥3个可验证空间锚点，1个光照方向，1个材质。
2. ✅会被破坏变化的场地，retention_analysis设置为`weak_reference`或者`partially_preserved`，不要`fully_preserved`锁死。
3. ✅运镜单镜头最多1条主运镜。
4. ❌禁止只依靠“宏大、阴森”等氛围形容词，缺少空间锚定，会发生建筑漂移、道具跳变。

## 第7章 人物角色类模板

> 
> 核心原则：`fully_preserved`后面必须点名至少3项具体特征（脸型/发型/服装层次/标志性配饰）；不能仅写“完整保留角色”。
> ⚠️社区实测高危：单镜头同时开口说话角色建议≤4；超过4人必须拆分正反打，其余标记`untracked background‑extra`，否则台词张冠李戴概率暴涨。

### 7.2 仙侠角色模板

```
integrated_multimodal_description: [Shot 1] 3D CG xianxia style, medium close‑up, eye level, young cultivator in pale flowing silk robe, long hair tied with jade hairpin, calm expression, slight robe edge flutters in breeze, soft volumetric rim light, mountain mist in background, Static Shot, preserve facial features, hairstyle and robe, identity consistent, no facial morph, no deformed limbs
overall_soundscape: soft wind rustling fabric, quiet ambient mountain breeze
non_diegetic_music: faint ethereal xiao melody, slow and tranquil
```

### 7.3 真人影视剧角色模板

```
integrated_multimodal_description: [Shot 1] live‑action cinematic, medium shot, eye level, adult character in simple linen outfit, natural relaxed facial expression, slight shoulder movement, subtle head turn, soft indoor window side light, shallow depth of field, Static Shot, preserve facial features, hairstyle and clothing, identity consistent
overall_soundscape: quiet room tone, soft fabric rustle
non_diegetic_music: N/A
```

### 7.4 二次元动漫角色模板

```
integrated_multimodal_description: [Shot 1] cel‑shaded 2D anime, medium shot, eye level, anime character with consistent hair and eye color, gentle smile, slow blink, slight head tilt, soft diffuse lighting, clean cel shading, Static Shot, preserve facial features, hairstyle and costume, identity consistent
overall_soundscape: quiet soft ambient breeze
non_diegetic_music: light warm piano melody
```

### 7.5 数字人口播模板

```
integrated_multimodal_description: [Shot 1] live‑action realistic, medium close‑up, eye level, digital human (S1) speaks naturally: <d>[Chinese] 各位朋友，欢迎来到这里。</d>, natural lip sync, slight head sway, subtle hand gesture, soft studio fill light, plain neutral background, Static Shot, preserve facial features, hairstyle and clothing, identity consistent, accurate lip sync
overall_soundscape: clean clear human voice, quiet studio background tone
non_diegetic_music: N/A
```

### 7.6 双人对手戏对话模板

```
integrated_multimodal_description: [Shot 1] live‑action cinematic, medium two‑shot, eye level, (S1) turns toward (S2), speaks: <d>[Chinese] 此事你确定要这么做？</d>, then (S2) replies: <d>[Chinese] 我心意已决。</d>, natural eye contact, subtle body movement, soft warm indoor lighting, Static Shot, preserve both characters' facial features, hairstyles and outfits, identity consistent, do not swap identity of S1 and S2, accurate lip sync
overall_soundscape: clear dialogue voice, quiet indoor room tone
non_diegetic_music: low subtle string pad, understated
```

### 7.7 变身/觉醒/黑化过渡模板

> 
> 硬性：0‑1秒展示原始形态；变化从局部开始推进；核心身份特征全程可读；新旧形态存在过渡帧，禁止直接跳变。

### 7.8 多角色同框模板

> 
> 身份区分至少满足两项硬差异：①服装冷暖色彩对立；②发型轮廓差异；③屏幕侧位置固定；④专属道具归属明确。
> 高危：同镜头同时说话角色≤4；多余人物标记`anonymous background extra, untracked, only exist in this shot`。

### 7.9 人物类通用约束与排坑清单

1. ✅`fully_preserved`必须写明≥3项具体特征，禁止笼统写“保留角色”。
2. ✅特写镜头明确归属：`this close‑up belongs to <Subject X> only`。
3. ✅广角镜头主角放置画面前景中心，强化模型识别优先级。
4. ✅多角色设置`primary subject` /`secondary subject`优先级，防止身份互换。
5. ✅参考图：一张参考图仅包含单个人物，干净正脸，无多余路人杂物。

---

# MiniMax‑H3 短剧工厂提示词全库 V1.1

## 第三部分：分镜制作工业化规范

> 
> 版本：V1.1；更新时间：2026‑12‑04
> 校验来源：MiniMax官方API文档、GitHub开源社区（ayase0307/h3‑combat‑impact、kangarooking/ai‑short‑drama‑resources、benny108/minimax‑h3‑prompt‑engineering‑cn）、ComfyUI社区实测踩坑汇总
> 文档性质：正式存档文档，用于短剧工厂流水线，支持人工审阅、脚本解析、JSON提取

## 第8章 分镜语法基础规则

### 8.1 切镜原则：无新信息，绝不切镜

只有发生下面任意一类变化，才允许使用`the camera cuts to`执行硬切：

1. 切换全新主体人物、新出场关键角色
2. 切换完全不同的场景、地点、时间环境
3. 机位发生重大改变：全景↔特写、正反打切换、视角完全变更
4. 角色剧情状态发生重大转折（重伤、变身、阶段转换）

❌禁止切镜场景（应当改用运镜实现，不要切镜）

- 仅仅轻微拉近、小幅角度偏转
- 同空间下连续小动作、轻微姿态变化

> 
> 轻微构图变化：`Push In / Pull Out / Truck`等运镜，而不是`cut to`。

转场写法：

- 默认：硬切 `the camera cuts to`
- 淡入淡出柔化：`cross‑dissolve`（叠化） / `fade to black`（渐黑）

### 8.2 Shot编号、时间戳语法铁则

1. `[Shot 1]` **不写任何时间戳，固定从0.000秒开始**。
2. 后续镜头格式：`[Shot N] At shtur, the camera cuts to …`；时间格式统一为三位小数，例 `At 3.200`。
3. 时间序列**严格单调递增，不能重叠、不能回退、不能跳时间**；全部镜头总时长必须落在4‑15s区间。
4. 编号连续，不跳号；**单镜头实际时长 ≥2.5秒**，禁止生成碎镜，碎镜极易动作崩坏、口型错位。
5. 阶段转换、Boss战形态切换优先使用硬切，不要在同一个Shot内部做渐变式状态跳转。

示例标准时序片段：

```
[Shot 1] medium two‑shot, eye level, Static Shot, S1 speaks: <d>[Chinese] 你决定好了吗？</d>
[Shot 2] At 3.000, the camera cuts to close‑up of S1's face, Static Shot …
[Shot 3] At 5.800, the camera cuts to over‑the‑shoulder shot of S2 …
```

### 8.3 字段归属规范

1. 全部`[Shot]`分镜序列、景别、运镜、角色动作、台词、光影、转场写在：
   - 三段式：`integrated_multimodal_description`
   - 六段式Ref2VA：`detailed_description`
2. `overall_soundscape`音效：可以按照镜头时序描述音效变化，但是**不能写cut切镜语法**。
3. `non_diegetic_music`：写整体配乐变化，不做逐镜头细碎切分。
4. ❌禁止：把`[Shot]`、`At shtur`、`cut to`写进音效、配乐字段。

### 8.4 五大模式分镜特殊限制

| 模式 | 分镜特殊约束 |
| --- | --- |
| T2VA | 分镜自由度最高，但是没有参考锚定，跨镜头人物身份漂移风险高；长连续对手戏不推荐大量切镜 |
| I2VA | Shot1由首帧图片锁死画面；后续可以切镜，**但是每一次切镜都会提升人物/服装漂移风险**；不适合大量连续多镜头长对话 |
| FL2VA（首尾帧插值） | ⚠️强烈优先使用**单个Shot不切镜**；大量切镜会破坏首尾帧平滑插值过渡，出现画面跳变、姿态断裂；如果必须切镜，镜头数量尽量≤2 |
| L2VA（末帧反推） | 所有镜头时序最终必须收敛到末帧画面；禁止最后一个镜头发生无预兆突变；越靠近视频末尾，尽量减少大幅度动作 |
| Ref2VA多参考 | 适合大量切镜的长场次；依靠subject锚定维持人物一致性；长片段建议拆成多条12‑15s片段分段渲染，后期拼接，降低长时序衰减漂移 |

## 第9章 跨镜头状态继承机制（解决剧本省略、坐骑/道具丢失）

> 
> 业务痛点：原始剧本文学写法经常省略持续状态，例如“角色骑在马上”只写在第一镜，后面只写台词，模型容易忘记坐骑、道具、环境条件。
> 解决方案三层防护：全局上下文前置区 + 每个新镜头继承锁短句 + 状态变更显式改写。

### 9.1 全局上下文前置区标准写法

放在所有`[Shot 1]`之前，描述整场片段全局不变的环境、光照、角色基础状态、关键道具坐骑。

> 
> 注意：全局上下文属于强提示，**不是绝对锁死**，必须搭配单镜头继承锁双重防护。

模板示例：

```
Global scene context for all shots:
Location: forest clearing at dusk, soft warm sunset light, lighting stays consistent in every shot.
S1: male cultivator, black robe, long hair, riding a white horse, remains mounted on horseback in all following shots;
S2: female, blue dress, standing on the ground beside the horse.
No change to location, costumes, horse, basic layout unless explicitly stated.
```

### 9.2 单镜头继承锁标准短句

每个新Shot镜头描述末尾追加一行简短继承锁；**只写容易丢失的关键资产，不要大段复制全部人设，避免提示词膨胀**。

标准复用短句：

```
Consistency lock: S1 remains mounted on the white horse, scene, lighting, costumes unchanged.
```

### 9.3 状态变更显式声明规则

当角色状态发生改变（下马、丢弃道具、场景局部改动），**不能只靠删掉旧继承锁**，必须在本镜头显式写明新状态，更新继承锁。

✅状态变更示例（下马）：

```
Consistency lock: S1 dismounts from the white horse now, scene and lighting unchanged.
```

❌错误做法：直接删掉“骑在马上”那行，不写新状态。模型不会自动推断状态发生改变。

### 9.4 坐骑、载具、关键道具防丢失完整方案

1. 在`Global scene context`全局区登记坐骑/核心道具。
2. 每一个后续镜头追加继承锁短句重申。
3. 如果资产消失、状态改变，本镜头显式改写继承锁。
4. 对稳定性要求极高的场次：Ref2VA模式，增加对应坐骑/道具参考图作为Subject。
5. 资产退场：下一镜写明`XX prop no longer exists within this frame`。

## 第10章 资产分级管理规范（解决群演、临时道具锚定错误）

### 10.1 资产三级分类

| 资产分类 | 定义 | 处理策略 |
| --- | --- | --- |
| 永久主体 | 主角、核心配角、标志性核心道具、固定大场景结构 | 注册为`Subject`；`fully_preserved`；跨镜头持续引用 |
| 一次性临时资产 | 本场临时群演、路人、一次性火把、临时桌子、转瞬即逝特效 | **禁止注册全局Subject**；仅写在本Shot内部描述；标记：`only exist in this shot, untracked` |
| 场景基底 | 建筑整体框架、地形、整体光照；内部零散小件路人允许变化 | 注册环境Subject；retention写明：`minor‑props and background passers‑by are not required to persist` |

> 
> 核心坑：把临时群演注册成Subject，模型把路人识别成高优先级追踪主体，抢占主角身份，发生人物互换锚定错乱。

### 10.2 subject_definitions定义规范、优先级声明

每一条Subject定义必须包含：身份描述、**优先级声明**、保留强度、职责边界（负责什么，不负责什么）。

✅标准写法：

```
<Subject 1>: S1 protagonist, primary speaking character, highest priority. Preserve face, hairstyle, outfit, identity across all shots.
<Subject 2>: S2 secondary speaking character, lower priority than S1. Preserve identity when present.
```

- `primary speaking character, highest priority`：主角最高优先级。
- `secondary`：次要角色，优先级低于主角。

### 10.3 临时群演、临时道具标注与退出机制

#### 本镜头临时群演标注示例

```
several anonymous crowd extras stand in the background, these background extras only exist in this shot and do not need to appear in subsequent cuts, non‑speaking, untracked.
```

#### 临时资产退出（下一镜头不再出现）显式声明

```
The temporary wooden box from previous shot no longer exists in this frame.
```

### 10.4 锚定错误根因、现象、修复对照表

| 现象 | 根因 | 修复方案 |
| --- | --- | --- |
| 背景路人抢占主角，台词给到路人 | 临时群演错误注册为全局Subject | 移除Subject绑定；标记`anonymous background extra, untracked, only exist this shot` |
| 上一镜临时道具莫名其妙残留画面 | 没有标记一次性，没有写退出声明 | 本镜标记仅本镜头有效；下一镜写明该道具不再存在 |
| 两个角色经常身份互换、台词串位 | 没有设置primary/secondary优先级；角色外观区分不足 | 增加优先级声明；强化服装/发型/屏幕侧位置差异；特写写明`this close‑up belongs to <Subject X> only` |
| 参考图的姿势被强制带入后续镜头 | 没有写明禁止迁移姿势 | retention_analysis写明：禁止迁移参考图站姿、姿势；参考仅用于身份锚定 |

## 第11章 人物锚定防错完整规范

### 11.1 锚定错误四大根因

1. **参考图质量缺陷**：一张图多人同框、人脸严重遮挡、光照角度与成片差异巨大。
2. **缺少优先级区分**：多角色没有设置`primary / secondary`，模型随机匹配主体。
3. **时序编排问题**：毫无过渡直接切到大广角多人镜头，模型丢失主角识别。
4. **无效引用**：本镜头不存在的角色，依然写了该`<Subject X>`引用。

### 11.2 参考图制作官方+社区联合标准

1. **单张参考图只包含1个目标人物**；禁止一张图同时放S1+S2。
2. 优先清晰正脸，人脸无大面积遮挡；侧脸、远景图不适合做身份锚定。
3. 参考图光照、色调尽量接近本场生成画面的光影基调，光照差异过大会降低匹配成功率。
4. 同一个角色有多张角度参考，全部分配给同一个`<Subject X>`，**不要拆分成多个Subject编号**。
5. 参考图内部不要带入多余路人、杂乱前景杂物。

### 11.3 提示词内匹配强化写法

1. 只要角色在本镜头出镜，就绑定对应`<Subject X>` + 优先级声明。
2. **特写镜头必须明确归属**，防止模型抓取背景人脸填充特写画面。
```
the close‑up belongs to <Subject 1> only
```
3. 广角多人镜头：主角放置在`foreground center`前景画面中心，利用画面位置辅助模型识别主体。
4. 增加防互换约束：
```
Do not swap the identity of S1 and S2; dialogue belongs exclusively to the assigned subject.
```

### 11.4 分镜时序编排防错策略

1. 连续对手戏优先使用**中近景正反打**；避免毫无铺垫直接切超大广角多人混战镜头。
2. 角色不在当前镜头画面内，**绝不写该Subject的引用**。
3. 角色进场、退场，显式声明：
   - 进场：`<Subject 2> enters the frame at this shot`
   - 退场：`<Subject 2> leaves the frame, will not appear in subsequent shots`
4. 长时序连续剧情，不要全部塞进单条Ref2VA；**拆分为多条12‑15s片段，分段渲染后期拼接**，缓解长时序匹配衰减漂移。

### 11.5 音画双绑定锁定方案（Subject‑S‑Audio一一对应）

> 
> 高稳定短剧生产必用手段：把视觉主体、说话人ID、音频参考三者一一绑定，音画互相校验，大幅降低身份张冠李戴。

映射关系强制一一对应：

- `<Subject 1>`（视觉人物） ↔ `(S1)`（说话人ID） ↔ `<Audio 1>`（音色参考）

片段示例：

```
subject_definitions:
<Subject 1>: S1 protagonist, primary speaking character, highest priority.
<Audio 1>: voice reference for S1.

detailed_description:
[Shot 1] medium close‑up, eye level, <Subject 1> (S1) speaks: <d>[Chinese] 台词文本</d>, dialogue belongs only to S1 the speaking character <Subject 1>.
```

retention_analysis中补充音频保留规则：

```
<Audio 1>: reference — follow voice timbre and measured delivery, do not copy raw audio signal verbatim.
```

---

# MiniMax‑H3 短剧工厂提示词全库 V1.1

## 第四部分：台词与音频全规范（解决乱说台词、音色漂移、语速失控）

> 
> 版本：V1.1；更新时间：2026‑12‑04
> 校验来源：MiniMax官方API文档、GitHub开源社区、ComfyUI社区实测踩坑汇总
> 文档性质：正式存档文档，用于短剧工厂流水线，支持人工审阅、脚本解析、JSON提取

## 第12章 台词基础语法规范

### 12.1 `<d>`标签铁则（核心，乱台词根源）

1. **`<d>[Chinese]`标签内部只存放原始台词文本、少量时序标记**
   - 允许内部标记：`<inhale>`吸气、`<pause>`短停顿、`<cutoff>`末尾截断、`<scenetrans>`跨镜头连续台词标记
   - ❌标签内部**禁止写入**：角色名、情绪、神态、动作、音色、语速描述；这些全部写在标签外侧。
2. 台词必须**逐字原文录入**，禁止概括、改写、润色，标点原样保留。AI即兴编造台词绝大多数是标签内外内容混淆导致。
3. 中文强制语言标记`[Chinese]`，不可以省略。
4. 禁止使用普通双引号替代`<d>`标签，会引发画面烧字幕、语音错乱。

✅正确示例

```
(S1), middle‑aged male, moderate pace, speaks: <d>[Chinese] 此事我心意已决。<pause>前路凶险。</d>
```

❌错误示例

```
(S1) speaks: <d>[Chinese] 中年男人严肃的说，此事我心意已决。</d>
```

### 12.2 说话人ID分配、复用规则

1. 每一个独立发声主体分配**唯一固定ID**：`(S1)`、`(S2)`；多人同时齐言使用`(S1,S2)`。
2. **同一个角色全片所有镜头必须复用同一个ID，不允许中途更换编号**。
3. 不发声的背景人物，不要分配说话人ID。
4. ID旁边书写音色、语速描述，写在`<d>`标签外面。

> 
> ⚠️社区实测高危约束：**同一个镜头同时开口说话的角色数量 ≤4**；超过该阈值，台词张冠李戴、分配错乱概率急剧上升；超出的人物改为非说话背景`untracked background‑extra`，拆分正反打镜头。

### 12.3 字段边界隔离

1. 角色说话动作、说话人ID、`<d>`台词、口型约束：写在`detailed_description` / `integrated_multimodal_description`（视觉描述字段）。
2. `overall_soundscape`：只存放环境物理音效、呼吸喘息等非语言人声；**禁止存放对白台词**。
3. `non_diegetic_music`：观众侧BGM，禁止写对白。
4. 画内世界角色可以听见的音乐（现场演奏、收音机），写进视觉描述，不属于配乐字段。

### 12.4 画外音 / 旁白专项写法

画外音必须同时标注两点：`off‑screen voiceover` + `the on‑screen character's lips remain completely closed`（画面角色嘴唇保持闭合）。
旁白使用独立说话人ID，不要复用画面内角色S编号。

✅标准模板

```
(S3) says in an off‑screen voiceover: <d>[Chinese] 自那一夜之后，世间格局彻底发生改变。</d>, the on‑screen character's lips remain completely closed.
```

### 12.5 跨镜头连续台词、截断标记

1. **跨镜头连续台词**：台词两端包裹`<scenetrans>`，并且写明`continues seamlessly across the cut`。

```
<d>[Chinese]<scenetrans>我们本以为一切已经结束。</scenetrans></d>
```

2. **视频末尾故意截断台词**：台词末尾追加标记`<cutoff>`，代表音频在片段末尾被截断。

```
<d>[Chinese] 这场纷争究竟何时才会<cutoff></d>
```

3. 禁止在标签之外写大段台词文本。

## 第13章 音色一致性控制

### 13.1 音色描述标准范式

> 
> 禁止使用空泛形容词：好听、霸气、氛围感拉满、深情。
> 标准句式结构：`年龄 + 性别 + 音高 + 质感 + 语速 + 韵律`

✅示例

```
young female, clear bright tone, soft breathy, moderate pace, calm delivery
middle‑aged male, low pitch, steady warm timbre, moderate speed, solemn delivery
```

### 13.2 Ref2VA音频参考绑定完整写法、素材上限约束

> 
> 重要API硬限制：**音频参考不能单独上传，必须搭配至少一张图片/视频素材，否则API直接返回报错**；单段音频2‑15s，音频总合计时长≤15s，音频最多3个。

1. 在`subject_definitions`定义音频资产，绑定对应说话人ID。
2. 在`retention_analysis`设置音频保留强度，优先使用`reference`（参考音色节奏，生成全新台词，生产最常用）。
3. 在分镜描述中，说话人与`<Audio X>`做绑定。

示例片段

```
subject_definitions:
<Subject 1>：S1主角，最高优先级，人物身份锚定。
<Audio 1>：voice reference for S1，用于参考音色、语速韵律，不复制原始音频信号。

retention_analysis:
<Subject 1>: fully_preserved — 保留脸型、发型、服装、标志性配饰。禁止迁移参考图光照姿势。
<Audio 1>: reference — reference timbre and speaking rhythm, do not copy raw audio signal verbatim.

detailed_description:
[Shot 1] medium close‑up, eye level, <Subject 1> (S1) speaks: <d>[Chinese] 前路充满未知。</d>, S1 voice follows <Audio 1> reference, accurate lip sync.
```

### 13.3 跨镜头音色统一策略

1. 同一角色，所有镜头使用**同一套音色描述文本，禁止随意改写形容词**。
2. 每一个镜头追加一致性约束短句：

```
S1 maintains consistent timbre, pitch and speaking speed across shots, no sudden voice change.
```

3. 高稳定性需求，全程复用同一份音频参考；分段生成的多条片段，每一段都上传同一份音频参考。
4. 纯文本音色描述仅作为辅助；多镜头长期音色统一优先Ref2VA+音频参考。

### 13.4 音频保留强度枚举对照表

| 枚举 | 释义 | 适用场景 |
| --- | --- | --- |
| `fully_copy` | 1:1完整复制原始音频，不生成新台词 | 原声片段原样复用 |
| `partially_copy` | 复制部分音层，局部替换内容 | 局部保留原声素材 |
| `reference` | 参考音色、语速、韵律，生成全新台词（生产高频） | 音色克隆，生成新对白 |
| `weak_reference` | 仅宽泛参考性别年龄大类 | 只需要大致类别匹配，不追求音色高度一致 |

## 第14章 语速控制与字数预算

### 14.1 核心机制：词数驱动语速

> 
> H3一体音画生成**没有独立speed数字参数**。语速主要由「台词总汉字数量 ÷ 片段时长」决定；
> **（2026‑12‑04 校正）** 旧稿在此处多乘了一个「有效说话窗口 ≈ 总时长 × 0.57」的系数，实测证明属**重复扣减**：4.1 字/秒的自然语速基准本身已经包含了动作、呼吸、气口的间隙，再乘 0.57 会把可用字数压到真实容量的一半。现已废止，直接按「片段时长 × 档位字速」预算（见 14.3）；
> 单纯写“说快一点”不会生效，塞过多文字会吞字、赶读、截断台词。

> 
> 独立MiniMax TTS接口才有speed参数0.5‑2.0；如果追求极致语速可控，推荐工作流：**TTS预先生成音频，音频作为Ref2VA参考，驱动视频口型**。

### 14.2 中文语速档位系数（不含标点；标点占用额外时间，密集标点降一档）

| 档位 | 汉字/秒 | 听感 | 适用业务场景 |
| --- | --- | --- | --- |
| 保守档 | 2.5‑3.0 | 从容、句间停顿充足 | 遗言、金句、郑重独白、情绪沉重台词 |
| 自然档【默认生产推荐】 | 3.5‑4.1 | 正常对话，不赶不拖 | 绝大多数短剧日常对白、文戏对话 |
| 快念档（仅限短句） | 5.0‑6.0 | 明显加速、气口被压缩 | 争吵、逼问、抢话、短促命令 |

> ✅ **口径已统一（2026‑12‑04）**：本档按经验档实测基准修订，自然档 **3.5—4.1**（4.1 为 H3 中文自然语速上限，5 秒约 20 字），快念档 **5.0—6.0**。原稿的 3.0—3.8 / 4.2—5.0 已作废。

> 
> 警告：不要超过 **6 字/秒**，超过 6 字/秒需显式授权且口型可能漂移；超过 **9 字/秒**会静默截断（接口不报错，只有回听才发现）。

### 14.3 中文台词长度速查表（按实测语速基准，不扣留白窗口）

> ✅ **口径已统一（2026‑12‑04）**：本表按「片段时长 × 档位字速」直接推算，与经验档字数表完全一致，**两表可互相替代**。只数可发音汉字，标点不计数但占时间——标点密集时降一档取值。原稿那张按 0.57 窗口折算的表（5 秒给 10 字）已作废。

| 视频总时长 | 保守档 2.5—3.0 | 自然档 3.5—4.1【默认】 | 快念档 5.0—6.0（仅限短句） |
| --- | --- | --- | --- |
| 4s | 10‑12 | **14‑16** | 20‑24（接近「赶」的边界） |
| 5s | 12‑15 | **18‑20** | 25‑30（不建议超过 25） |
| 6s | 15‑18 | **21‑24** | 30‑36（容易吞字） |
| 7s | 17‑21 | **25‑28** | 35‑42（接近截断阈值，慎用） |
| 8s | 20‑24 | **28‑32** | 40‑48（不建议） |
| 9s | 22‑27 | **32‑36** | 45‑54（不建议） |
| 10s | 25‑30 | **35‑41** | 50‑60（不建议） |

> “不建议”≠不能用，而是该区间大概率出现吞字、口型漂移或**静默截断**。剧情确需快念长句时，正确做法是**拆镜**，不是加字。

> **工厂实现（已同步）**：`story_lint.py` 常量 `CPS = 4.1`（自然档上限），超镜长按三级标注——`偏快`（>4.1）、`快念`（≥6.0）、`截断`（≥9.0）；「偏书面」改为按平均语速判定（平均台词 > 平均镜长 × 4.1 × 1.15 才提示），不再用绝对字数。跑 `python story_lint.py project2` 输出 `projects/<p>/状态/叙事体检_全剧.md`。

### 14.4 气口、停顿、吸气标记用法

1. `<pause>`：短停顿；`<inhale>`：角色吸气；仅写在`<d>`标签**内部**。
2. 优先利用中文标点制造自然停顿，句号停顿长于逗号。
3. 台词结束后镜头预留少量时间，写角色细微动作、呼吸，防止台词直接被视频末尾截断。

示例

```
<d>[Chinese] 此事非同小可。<pause>你真的做好决定了吗？<inhale></d>
```

### 14.5 台词超限时处置流程（优先级从高到低）

1. **拆分镜头**：长对白切分到多个Shot，完整保留原文，优先方案。
2. **加长视频总时长**，匹配台词的字数预算。
3. 精简冗余修饰文字，保留核心剧情信息。
❌禁止：仅靠增加“快速说话”文字描述解决字数过载。

## 第15章 乱语抑制、故障排查对照表

### 15.1 常见台词故障现象‑根因‑修复

| 现象 | 根因 | 修复方案 |
| --- | --- | --- |
| AI自行编造、增加删减台词 | 台词没有放入`<d>`；标签内外内容混杂；字数过载 | 全部原文放入`<d>[Chinese]`；追加逐字朗读约束；控制字数预算 |
| 台词安错人物，张冠李戴 | 说话人ID混乱；同镜头开口角色过多；缺少归属约束 | 固定S编号；单镜头开口≤4人；增加`dialogue belongs exclusively to assigned subject` |
| 台词结尾被音频截断 | 台词靠近片段末尾，无留白 | 拆镜/加长时长；末尾减少文字，预留气口 |
| 画外音画面角色张嘴 | 没有写嘴唇闭合约束 | 追加`lips remain completely closed` |
| 画面出现乱码字幕、烧字 | 非标签中文指令过多；没有无字约束 | 增加`no subtitles, no readable text inside frame` |
| 口齿含糊听不清 | 字数过载，超过档位上限 | 降低单段台词字数，拆分镜头 |

### 15.2 乱语抑制兜底约束短语（直接追加到镜头末尾）

```
speak exactly the text inside <d>[Chinese] ... </d>, no addition, omission, paraphrase, no ad‑lib dialogue, dialogue belongs exclusively to the assigned speaking subject.
no subtitles, no watermarks, no readable text in the frame.
accurate lip sync, no mismatched mouth shape.
```

### 15.3 规避画面烧字幕策略

1. 业务台词全部收纳进`<d>`标签，不要在描述段写大段中文对白文本。
2. 每一个包含对白的镜头，追加正向约束：`no subtitles, no readable text inside frame`。
3. 不要把剧本大段原文直接粘贴进prompt，做字段拆分，台词剥离到标签内。

---

# MiniMax‑H3 短剧工厂提示词全库 V1.1

## 第五部分：质量管控体系（检查卡、故障排坑总表）

> 
> 版本：V1.1；更新时间：2026‑12‑04
> 校验来源：MiniMax官方API文档、GitHub开源社区（ayase0307/h3‑combat‑impact、kangarooking/ai‑short‑drama‑resources、benny108/minimax‑h3‑prompt‑engineering‑cn）、ComfyUI社区实测踩坑汇总
> 文档性质：正式存档文档，用于短剧工厂流水线，支持人工审阅、脚本解析、JSON提取

## 第16章 分镜提交前终极检查卡（可打印勾选）

> 
> 使用说明：每次提交生成任务前逐项核对；【致命】项任意不通过禁止提交；【重要】尽量全部满足；【建议】可根据业务酌情放宽。

### 16.1 模式终审【致命】

- T2VA：无任何`<Picture>`、`<Subject>`锚定标签，无帧对齐语句
- I2VA：仅有`0.00 seconds`首帧锚定，不存在多余图片/音频锚定
- FL2VA：首尾双帧锚定时间配置正确；尽量少切镜，不做大量碎切
- L2VA：末帧锚定在视频结束时刻；时序向末帧收敛，结尾无突变
- Ref2VA：全部参考资产在`subject_definitions`先定义后调用，无空引用；素材总数量≤12；音频不单独提交
- 不存在模式混用：禁止I2VA与Ref2VA无序混搭

### 16.2 语法与镜头逻辑检查【致命 / 重要】

- `[Shot 1]`无时间戳，从0.000开始；后续镜头时间严格递增，无重叠、无回退
- 单镜头时长≥2.5s；整体片段时长落在4‑15s合法区间
- 每一次`the camera cuts to`切镜均产生新信息；小幅拉近、角度微调使用运镜，不滥用切镜
- 单个镜头运镜数量≤2，无冲突方向运镜叠加
- 转场写法标准；自定义非官方转场词汇不使用
- 切镜语法仅写在视觉描述字段，音效、配乐字段不存在`[Shot]`/`cut to`语法

### 16.3 人物稳定性检查【致命 / 重要】

- 人物出镜镜头均配置身份锁定约束
- `fully_preserved`后至少写明3项具体特征（脸型、发型、服装层次、配饰），不只写“保留角色”
- 多人镜头S编号唯一；设置primary/secondary优先级，禁止身份互换
- 跨镜头：人物朝向、道具、姿态逻辑连续；使用继承锁锁定关键坐骑/道具
- 约束齐全：无肢体畸形、无多手指、无面部形变
- 特写镜头写明归属：`this close‑up belongs to <Subject X> only`
- 同镜头同时开口说话角色≤4人，多余人物标记untracked背景群演

### 16.4 台词与音频专项检查【致命】

- 所有对白100%包裹在`<d>[Chinese] ... </d>`标签内
- `<d>`标签内部只有台词与`<inhale>/<pause>/<cutoff>`标记，不混入动作情绪描述
- 说话人S编号全程固定，不存在中途更换ID
- 画外音已写明`off‑screen voiceover` + `lips remain completely closed`
- 台词字数符合语速档位预算，不超负载
- 追加乱语兜底约束：逐字朗读、禁止即兴发挥、口型匹配
- 音效、配乐字段不存在对白文本；不需要配乐写`N/A`，不留空
- Ref2VA音频参考与S编号一一绑定；音频素材满足API硬限制

### 16.5 特效、光影与场景检查【重要】

- 法术特效添加`magic effect localized only at xxx`范围限定，防止光效乱飞
- 添加`no rapid flickering`抑制频闪
- 场景具备≥3个可验证空间锚点；建筑、地形布局约束到位
- 跨镜头光照保持统一，无忽明忽暗跳变
- 临时一次性资产：标记仅本镜头存在；退出时显式声明不再出现在画面
- 需要发生破坏、形变的场景，保留强度设置为`partially_preserved`或`weak_reference`，不要`fully_preserved`锁死

### 16.6 高风险镜头专项强检【致命‑高风险场景】

- 高速打斗：追加`impact slows down for a beat`打击瞬间短暂减速；蓄力时长≥接触时长5倍
- 法术爆发：限定特效生效范围，禁止全屏无边界爆炸
- 多人混战：广角高机位，禁止特写下大量混战
- 口播镜头：使用`Static Shot`固定机位，禁用晃动
- 夜景镜头：约束`glow stable`，抑制噪点与频闪

### 16.7 终审6条黄金铁律（全部必须满足）

1. 不乱切镜、不乱堆叠运镜
2. 不改写台词、不增加即兴台词、不发生台词串位
3. 不变脸、不换服装、不随意改变人物体型
4. 音色、语速跨镜头不发生跳变
5. 特效不乱飞、画面无频闪
6. 三大字段严格隔离，语法规范

## 第17章 全分类总检查清单

> 
> 严重等级说明：**致命=直接导致生成失败/严重不可用；重要=大概率出现瑕疵；建议=优化项，可酌情放宽**

### 17.1 全局通用检查项

| # | 检查内容 | 严重等级 |
| --- | --- | --- |
| G01 | 使用三段式/六段式标准结构，字段完整，顺序正确 | 致命 |
| G02 | retention_analysis全部使用官方枚举，无自由散文式保留描述 | 致命 |
| G03 | `fully_preserved`后至少列举3项具体可验证特征，禁止笼统描述 | 致命 |
| G04 | 至少一处`weak_reference`，写明借鉴范围，避免全部强保留导致动作僵硬 | 重要 |
| G05 | 全部否定要求改写为正向可验证状态，不依赖单纯否定句 | 致命 |
| G06 | 跨镜头复用锚定特征短语，不使用模糊代词指代角色 | 重要 |
| G07 | 每一份参考资产写明职责：负责什么、不迁移什么 | 致命 |
| G08 | 单个镜头只完成一个核心业务目标，不混合冲突子类型（例如不要同时做对轰+召唤） | 致命 |

### 17.2 打斗类专项检查项

| # | 检查内容 | 严重等级 |
| --- | --- | --- |
| F01 | 蓄力时间≥接触时长5倍 | 致命 |
| F02 | Hit‑stop打击停顿阶段兵器/肢体保持接触，角色不摆pose冷笑 | 致命 |
| F03 | 单次冲击只设置一个视觉高潮 | 重要 |
| F04 | 力场遵循air>matter>light>particles优先级 | 重要 |
| F05 | 双人打斗使用画面可见标记锁定轴线，不只写180‑degree文字 | 致命 |
| F06 | 刀剑：写明握柄约束，五指包握护手下方，禁止手抓刃口；兵器不消失 | 重要 |
| F07 | 软兵器：鞭身保持连续，禁止穿模断裂 | 重要 |
| F08 | Boss战具备惯性制动、尺度参照物；阶段转换为可验证物理事件，不是“变得愤怒” | 重要 |

### 17.3 法术类专项检查项

| # | 检查内容 | 严重等级 |
| --- | --- | --- |
| M01 | 法术写明能量来源、运动路径、反作用反馈，禁止凭空出现亮光 | 致命 |
| M02 | 特效设置localized生效范围约束 | 致命 |
| M03 | 法阵写明符文激活顺序，禁止全部同时点亮 | 重要 |
| M04 | 召唤/变身具备连续过渡帧，禁止形态直接跳变消失 | 致命 |
| M05 | 施法角色具备反作用力反馈，禁止全程站桩纹丝不动 | 重要 |
| M06 | 对轰镜头明确碰撞轴线与碰撞中点 | 重要 |

### 17.4 场景类专项检查项

| # | 检查内容 | 严重等级 |
| --- | --- | --- |
| S01 | 场景至少具备3项空间锚点、明确光照方向 | 重要 |
| S02 | 会被破坏的场景保留强度不使用fully_preserved | 重要 |
| S03 | 运镜单镜头最多1条主运镜 | 建议 |
| S04 | 临时路人、小件道具标记为untracked，不注册Subject | 致命 |

### 17.5 人物类专项检查项

| # | 检查内容 | 严重等级 |
| --- | --- | --- |
| C01 | fully_preserved至少3项具体特征 | 致命 |
| C02 | 多角色设置primary/secondary优先级，强化外观区分 | 重要 |
| C03 | 特写镜头明确归属该Subject | 重要 |
| C04 | 同镜头同时开口角色≤4人 | 致命 |
| C05 | 参考图单张只包含一个人物，无多余杂物路人 | 重要 |

### 17.6 跨分类组合检查项

1. 打斗+法术：同时满足打斗六拍规则 + 法术能量因果链，必要时拆分为两条片段
2. 人物+打斗：变身过渡和打斗六拍冲突时拆分镜头，不要塞在同一个shot
3. Boss+法术：保留巨物惯性逻辑，不因施法抹除体型感
4. 场景+人物：人物与场景光影反射逻辑统一

### 17.7 致命错误快速对照清单（命中任意一条必须修改，禁止提交）

1. retention_analysis自由措辞，不使用官方4种枚举
2. `fully_preserved`仅写“完整保留角色”，无3项以上具体特征
3. 大量业务逻辑依赖单纯否定句，没有改写正向状态
4. 打斗蓄力时长小于接触5倍
5. 法术无来源、无路径，凭空生成光效
6. 台词没有放入`<d>[Chinese]`标签
7. Ref2VA音频素材单独提交，没有搭配图像/视频
8. 临时群演、路人注册为全局Subject
9. FL2VA模式大量切镜破坏插值平滑
10. 单镜头同时开口说话角色大于4人

## 第18章 全大类故障排坑总表

### 18.1 画面类故障

| 现象 | 根因 | 修复方案 |
| --- | --- | --- |
| 画面闪烁、光影跳变 | 缺少稳定光照约束；特效无频闪限制 | 增加`stable lighting, no rapid flickering`；限定特效亮度变化 |
| 建筑漂移、地形变形 | 缺少足够数量空间锚点；没有锁定layout | 补充≥3处空间锚点；添加`background layout consistent` |
| 特效乱飘溢出主体 | 未设置localized局部范围约束 | 添加`magic effect localized only at [目标部位]` |
| 肢体扭曲、多手指 | 单镜头动作堆叠过多；高速动作缺少打击减速 | 精简单镜头动作；追加`impact slows down for a beat`；拆分镜头 |
| 参考图姿势被强制复用至后续镜头 | retention_analysis没有写明禁止迁移姿势 | 明确：参考仅用于身份锚定，姿势由分镜描述定义 |

### 18.2 人物类故障

| 现象 | 根因 | 修复方案 |
| --- | --- | --- |
| 跨镜头变脸 | 身份锚定特征不足；缺少参考；长时序漂移 | 补充至少3项fully_preserved特征；使用Ref2VA人物参考；长片段拆分段渲染 |
| 两个人物身份互换、台词串给对方 | 没有设置主次优先级；角色外观差异不足；特写未写明归属 | 设置primary / secondary；强化服装发型屏幕侧位置差异；特写写明归属Subject；增加禁止互换约束 |
| 服装、坐骑、关键道具无故消失 | 缺少全局上下文+单镜头继承锁双重防护 | 全局登记资产；每个镜头追加consistency lock；高稳定性增加Subject参考 |
| 群演抢占主角画面优先级 | 路人被注册成Subject | 移除Subject绑定；标记`anonymous background extra, untracked, only exist in this shot` |

### 18.3 台词音频类故障

| 现象 | 根因 | 修复方案 |
| --- | --- | --- |
| AI编造、增删改写台词 | 台词不在`<d>`标签内；标签内外混杂描述；字数过载 | 全部原始台词移入标签；追加逐字朗读兜底约束；控制字数预算，超限拆镜 |
| 每段生成音色不一致 | 仅靠文本描述，无音频参考锚定 | Ref2VA绑定对应`<Audio X>`；同角色全片段复用同一份音频参考 |
| 吞字、语速过快、截断 | 台词字数超过该镜头可承载上限 | 拆分镜头 / 加长片段时长，降低每镜头台词字数；严格遵守语速档位表 |
| 画外音画面人物张嘴 | 缺少嘴唇闭合约束 | 追加`the on‑screen character's lips remain completely closed` |
| 画面出现乱码字幕烧字 | 大量中文剧本文本放在标签外；缺少无字约束 | 业务台词全部剥离放入`<d>`；镜头追加`no subtitles, no readable text in the frame` |

### 18.4 分镜与连续性故障

| 现象 | 根因 | 修复方案 |
| --- | --- | --- |
| 模型自动乱切镜头，提示没有写cut | 同一个shot内机位视角变化过多冲突 | 非必要视角变化改用运镜；增加`no unnecessary automatic camera cuts` |
| 切镜之后坐骑/临时道具残留 | 未标记一次性资产；没有写退出声明 | 本镜标记only exist in this shot；下一镜头显式声明该资产不再存在 |
| FL2VA首尾帧画面衔接断裂 | 大量切镜破坏插值过渡 | 减少切镜数量，优先使用单个Shot |
| 时间戳重叠、回退 | 人工编排分镜表格时间错误 | 校验全部时间严格单调递增，总时长4‑15s |

---

# MiniMax‑H3 短剧工厂提示词全库 V1.1

## 第六部分：短剧工厂工程化落地

> 
> 版本：V1.1；更新时间：2026‑12‑04
> 校验来源：MiniMax官方API文档、GitHub开源社区（ayase0307/h3‑combat‑impact、kangarooking/ai‑short‑drama‑resources、benny108/minimax‑h3‑prompt‑engineering‑cn）、ComfyUI社区实测踩坑汇总
> 文档性质：正式存档文档，用于短剧工厂流水线，支持人工审阅、脚本解析、JSON提取

## 第19章 剧本‑分镜‑提示词完整流水线

### 19.1 全流程步骤

1. **剧本拆解**
   - 拆分独立场次，提取：场景环境、光照、出场角色、核心道具、坐骑、全部台词、关键动作；
   - 做资产标记：区分`persist永久主体` / `one_shot一次性临时资产` / `background_base场景基底`。
2. **镜头切片**
   - 按照4‑15秒上限做切片；
   - 根据语速速查表计算每一段镜头最大可承载台词字数；
   - 填写分镜表，设置start_time、duration、mode模式、inherit_state继承状态、asset_scope资产范围。
3. **模板匹配**
   - 根据场景类型（打斗/法术/人物对话/空镜）从模板库调取基础模板；
   - 选择对应模式：T2VA / I2VA / FL2VA / Ref2VA。
4. **变量填充**
   - 替换角色、场景、运镜、台词变量；
   - 台词自动封装`<d>[Chinese] 原始台词</d>`；
   - 填充`Global scene context`全局上下文；
   - 每个Shot追加`Consistency lock`继承锁，只填写容易丢失的关键资产，避免提示词过度膨胀。
5. **质量体检**
   - 执行【第五部分】第16章分镜提交前终极检查卡逐项校验；
   - 致命项不通过禁止提交生成。
6. **提交API生成**
   - Ref2VA模式：先上传图片/音频/视频素材，获取资源ID；填入subject_definitions；
   - 批量场景优先做少量测试镜头，参数稳定后批量提交剩余任务。
7. **归档迭代**
   - 每条生成记录绑定模板版本号、分镜原始数据、提示词完整文本；
   - 优质样例、失败案例归档，反向迭代优化模板约束。

### 19.2 数据库分镜表标准字段设计

| 字段名 | 字段说明 |
| --- | --- |
| shot_id | 镜头唯一编号 |
| start_time | 镜头起始时间，单位秒，保留3位小数 |
| duration | 镜头持续时长，单位秒 |
| mode | 生成模式：T2VA / I2VA / FL2VA / Ref2VA |
| framing | 景别：wide shot / medium close‑up等 |
| camera_move | 运镜描述文本 |
| action | 角色、物体动作描述 |
| speaker | 说话人ID，多个用逗号分隔 S1,S2 |
| dialogue | 原始纯台词文本（脚本原始文本，不带标签） |
| inherit_state | 继承状态：需要保留的角色、坐骑、核心道具 |
| asset_scope | 资产作用范围枚举：persist / one_shot / background_base |
| lighting | 光影、光照方向描述 |
| sound_effect | overall_soundscape音效内容 |
| music | non_diegetic_music配乐内容，无配乐填写N/A |
| constraints | 本镜头专项约束短句集合 |

> 
> 工程提示：`dialogue`字段存储原始裸文本；编译脚本自动包裹`<d>[Chinese]{dialogue}</d>`，**不要在数据库存储带标签的字符串**，方便后期批量修改台词。

### 19.3 提示词自动编译规则（脚本逻辑，用于工厂自动化）

1. 根据mode模式，自动选择三段式 / 六段式骨架；
2. 如果存在全局继承状态，自动在所有`[Shot 1]`之前拼接`Global scene context for all shots`；
3. subject_definitions：根据分镜表`asset_scope=persist`的资产自动组装定义；one_shot资产**不进入subject_definitions**，仅注入对应shot的描述；
4. summary：自动生成本片段可验证物理终点状态，禁止情绪化形容词；
5. retention_analysis：读取每一项subject配置的保留强度枚举，自动组装；
6. detailed_description / integrated_multimodal_description：循环遍历shot列表，拼接镜头时序；dialogue字段自动封装`<d>`标签；自动追加本镜头consistency_lock继承锁；
7. 自动注入兜底约束：逐字朗读约束、无字幕约束、口型对齐约束；
8. 拼接overall_soundscape、non_diegetic_music；
9. 输出完整prompt文本；输出前执行简易语法校验（检查时间戳递增、单镜头时长、开口角色数量）。

## 第20章 模板库结构化索引JSON

### 20.1 JSON分类索引结构

```
[
  {
    "category": "fight",
    "subcategories": ["unarmed", "sword", "soft_weapon", "modern_melee", "solo_form", "group_battle", "boss_fight"],
    "modes": ["T2VA", "I2VA", "Ref2VA"],
    "tags": ["武侠", "格斗", "兵器", "Boss战"]
  },
  {
    "category": "magic",
    "subcategories": ["spirit_energy", "fire_lightning", "energy_clash", "shield_barrier", "rune_seal", "summon_transform"],
    "modes": ["T2VA", "I2VA", "Ref2VA"],
    "tags": ["仙侠", "法术", "特效", "法阵"]
  },
  {
    "category": "scene",
    "subcategories": ["ancient_architecture", "mystery_realm", "cyber_city", "nature_landscape", "battlefield_ruin", "dynamic_chase"],
    "modes": ["T2VA"],
    "tags": ["空镜", "古风", "玄幻", "赛博", "自然"]
  },
  {
    "category": "character",
    "subcategories": ["xianxia_role", "live_action_role", "anime_role", "digital_human", "two_person_dialogue", "transformation", "multi_character"],
    "modes": ["T2VA", "I2VA", "Ref2VA"],
    "tags": ["人物", "口播", "对话", "变身"]
  }
]
```

### 20.2 模板拼接调用规则

1. 基础模板只保留固定结构、通用约束，业务变量使用占位符标记；
2. 业务层：按`category → subcategories → modes`三级检索模板；
3. 填充业务变量后，脚本自动追加全局上下文、继承锁、专项约束；
4. 多模板拼接生成复杂镜头时，必须检查子模板之间规则是否冲突；冲突则手动改写，禁止直接无脑拼接。

## 第21章 API对接与批量生成最佳实践

### 21.1 API字段映射表

| 本文档逻辑字段 | MiniMax H3 API对应入参 |
| --- | --- |
| integrated_multimodal_description / detailed_description | `prompt` |
| overall_soundscape | `sound_effect_prompt` |
| non_diegetic_music | `bgm_prompt` |
| subject_definitions / retention_analysis | 写入prompt文本内部 |
| 图片/音频/视频参考素材 | 先上传资源，拿到`resource_id`，在prompt文本内引用标签 |

> 
> 说明：H3开放平台API没有独立字段用于subject_definitions、retention_analysis，全部写进prompt字符串内。

### 21.2 Ref2VA素材数量硬限制（官方API强制约束）

1. 参考图像：最多9张；
2. 参考视频：最多3段，单段2‑15秒，视频合计总时长≤15s；
3. 参考音频：最多3段，单段2‑15s，音频合计总时长≤15s；
4. **音频不可单独提交，必须搭配图片/视频资源，否则API直接报错**；
5. 全部素材总和（图像+视频+音频） ≤12个。

### 21.3 批量渲染策略

1. **同一场次连续镜头，复用同一组参考素材资源ID**，减少重复上传开销；
2. 优先做**小样本冒烟测试**：抽取2‑3条关键镜头先生成，确认人物形象、音色、动作表现稳定，再大批量提交剩余任务；
3. 单条生成片段不要拉满15s极限时长；业务建议控制在 8‑12s，降低长时序匹配衰减漂移风险；超长剧情拆分成多条片段，后期剪辑拼接；
4. 批量任务增加任务ID、场次ID、shot_id标签，方便回查失败案例；
5. 失败任务不要直接原样重跑：查阅故障排坑表，定位根因修改约束/素材，再重新提交。

### 21.4 版本管理与迭代归档机制

1. 模板库设置语义化版本号：Vx.y，y为小版本迭代，x大版本结构性改动；本文档当前版本`V1.1`；
2. 每一次API提交任务，元数据归档：`模板版本号、原始分镜数据、完整prompt、素材resource_id列表、返回状态码、生成视频地址`；
3. 案例库分类存储：✅成功案例 / ⚠️瑕疵案例 / ❌失败案例；记录故障现象、根因、修复后的prompt片段；
4. 迭代规则：社区、生产中发现新坑点，更新模板库、更新检查卡、更新故障对照表；版本号小版本+1；
5. 不随意删除旧版本模板，保留历史版本用于旧项目回溯。

---

# MiniMax‑H3 短剧工厂提示词全库 V1.1

## 第七部分：附录

> 
> 版本：V1.1；更新时间：2026‑12‑04
> 校验来源：MiniMax官方API文档、GitHub开源社区（ayase0307/h3‑combat‑impact、kangarooking/ai‑short‑drama‑resources、benny108/minimax‑h3‑prompt‑engineering‑cn）、ComfyUI社区实测踩坑汇总
> 文档性质：正式存档文档，用于短剧工厂流水线，支持人工审阅、脚本解析、JSON提取

## 附录A 保留强度枚举完整对照表

> 
> ⚠️重要：`retention_analysis`只能使用下面4个官方枚举值，禁止自行编造形容词、自定义描述。

### A‑1 视觉参考枚举（Subject / Picture / Video）

| 枚举值 | 中文释义 | 使用硬性要求 | 典型业务用途 |
| --- | --- | --- | --- |
| `fully_preserved` | 完整保留指定特征集合 | **必须点名至少3项具体特征（脸型/发型/服装层次/标志性配饰等），禁止只写“完整保留该角色”** | 主角、核心配角身份锚定；标志性不可更换道具 |
| `partially_preserved` | 部分保留，允许指定项发生变化 | 明确写明哪一部分保留、哪一部分允许改变 | Boss护甲破损、变身局部形态变化、武器磨损 |
| `attribute_transfer` | 仅迁移部分属性，不复制完整个体 | 只迁移画风、色调等属性，不复制人物身份与构图 | 风格迁移，保留原画色调但不照搬人物姿势 |
| `weak_reference` | 弱参考，仅借鉴氛围、压迫感、节奏 | **禁止迁移构图、原始姿势、原始光照** | 场景氛围参考、打斗压迫感参考，不照搬原图画面 |

### A‑2 音频参考枚举（Audio）

| 枚举值 | 中文释义 | 典型业务用途 |
| --- | --- | --- |
| `fully_copy` | 1:1完整复制原始音频，不生成新台词 | 直接复用原始录制原声片段，不做新语音合成 |
| `partially_copy` | 复制部分音层，其余内容替换 | 保留部分环境底噪，替换人物对白（少用，稳定性一般） |
| `reference` | 参考音色、语速、韵律，生成全新台词（**生产最常用**） | 音色克隆，输入新中文台词，复用参考音频人声特质 |
| `weak_reference` | 仅宽泛参考性别、年龄大类特征 | 粗略匹配人声类别，不追求高度复刻音色 |

## 附录B 失效否定写法 → 正向可验证写法对照表

> 
> H3无独立negative‑prompt字段，纯否定句约束力极弱，全部改写为可观测正向状态。

| 无效否定写法（禁止直接使用） | 改写后的正向生效写法 | 业务场景说明 |
| --- | --- | --- |
| 不要两个人物互换屏幕侧 | 冷色刃光始终在画面左侧，暖色刃光始终在画面右侧 | 武打打斗防止人物换边 |
| 不要爆炸乱发光 | 风压先压平衣料，瓦片震松弹起，无火光爆发 | 法术特效，抑制无约束爆炸闪光 |
| 不要变脸 | 保留：脸型、发型、服装层次、标志性配饰 | 人物身份锁定 |
| 不要AI乱加台词 | 严格朗读`<d>[Chinese]`内部全部文字，不增、不减、不改写、不即兴发挥 | 抑制AI自编台词 |
| 不要复制参考图姿势 | `<Picture1>`为weak_reference，仅借鉴色调氛围，姿势完全由分镜描述定义 | 防止参考图姿势被强行复用 |
| 不要出现字幕水印 | `no subtitles, no watermarks, no readable text in the frame` | 规避画面烧字、水印乱入 |
| 不要镜头自动乱切 | `no unnecessary automatic camera cuts, camera changes only occur on explicit cut‑to statements` | 抑制模型自主随机切镜 |
| 打斗不要软绵绵 | 蓄力时长显著大于接触时长，重量通过承重脚、髋部位移传递 | 提升打斗打击重量感 |
| 不要粒子到处乱飞 | particles are constrained within the effect boundary, no random drifting particles | 约束法术粒子范围 |

## 附录C 参考来源索引

### C‑1 官方来源

1. MiniMax开放平台 H3‑Base、Ref2VA API官方文档
2. MiniMax H3提示词工程官方指南、参数限制说明、素材上传约束
3. MiniMax官方示例工程与公开样例prompt

### C‑2 GitHub开源仓库

1. **ayase0307/h3‑combat‑impact**：六拍冲击打斗体系，打斗因果链、力场物理规则
2. **kangarooking/ai‑short‑drama‑resources**：短剧法术、召唤变身、Boss战镜头语言库
3. **benny108/minimax‑h3‑prompt‑engineering‑cn**：中文Ref2VA身份锚定、连续性写作规范
4. **SkyNotSilent/awesome‑MiniMax‑H3‑cases**：大量公开完整prompt案例参考

### C‑3 社区实测来源

1. Hugging‑Face、ModelScope社区ComfyUI‑MiniMaxH3工作流踩坑案例
2. 国内AI短剧创作者社区实测汇总：锚定错乱、台词乱编、音色漂移、打斗摆拍等真实故障案例
3. 本项目多轮迭代对话沉淀的生产模板、检查卡、排坑规则

### C‑4 本文档衍生说明

> 
> 本文档V1.1是综合官方文档、开源仓库、社区踩坑、多轮对话模板进行**校正、去重、标准化重构**的工程存档文档；不直接复制第三方仓库原始片段，做适配短剧工厂流水线改造。

## 附录D 重要生产警告（工程红线）

1. Ref2VA音频素材**不能单独上传**，必须搭配图片/视频素材，否则API直接报错。
2. 全部参考素材总和（图像+视频+音频）≤12个，超出直接报错。
3. 单镜头同时开口说话角色建议≤4人；超过4人必须拆分正反打镜头，多余角色标记`untracked background‑extra`。
4. `fully_preserved`枚举**不能只写“保留角色”**，必须列出至少三项具体可验证特征，否则锚定大概率失效。
5. FL2VA首尾帧插值模式，尽量少切镜，大量切镜会破坏平滑过渡，出现跳变。
6. 单次生成片段时长范围：**4‑15秒**，小于4秒、大于15秒API拒绝执行。
7. H3一体生成模式没有独立speed语速参数；严格执行「字数‑时长预算」，高可控语速建议走独立TTS预生成音频再做Ref2VA。
8. 禁止大量依赖单纯否定描述；所有禁止行为全部转换为正向可验证状态描述。

## 附录E 快速复制通用约束片段库（生产直接粘贴）

> 
> 日常开发高频复用片段，直接复制插入prompt末尾。

### E‑1 人物身份&防互换约束

```
preserve facial features, hairstyle and outfit, identity consistent, no facial morph, no deformed limbs.
Do not swap the identity of S1 and S2; dialogue belongs exclusively to the assigned subject.
```

### E‑2 台词乱语抑制+口型约束

```
speak exactly the text inside <d>[Chinese] ... </d>, no addition, omission, paraphrase, no ad‑lib dialogue, dialogue belongs exclusively to the assigned speaking subject.
no subtitles, no watermarks, no readable text in the frame.
accurate lip sync, no mismatched mouth shape.
```

### E‑3 特效光影约束

```
magic effect localized only at target position, no rapid flickering, glow intensity stable.
stable lighting across shots, no random light bloom.
```

### E‑4 继承锁通用模板（坐骑、道具、场景）

```
Consistency lock: key‑character remains mounted on mount, scene, lighting, costumes unchanged.
```

### E‑5 打斗打击减速约束

```
impact slows down for a beat at moment of contact.
```

### E‑6 画外音旁白模板

```
(S3) says in an off‑screen voiceover: <d>[Chinese] 旁白文本</d>, the on‑screen character's lips remain completely closed.
```

## 附录F 全套文档版本变更记录

| 版本号 | 更新日期 | 变更说明 |
| --- | --- | --- |
| V1.0 | 2026‑11‑XX | 初始合并版本，汇总对话历史与fetch文档内容 |
| V1.1 | 2026‑12‑04 | 开源社区校验补充；新增软兵器、召唤兽模板；补充API硬限制；完善检查卡、故障对照表；分7大分部完整结构化存档 |
| V1.2 | 2026‑12‑04 | 整合《经验》原档全文为第八部分（未删减，标题统一降级）；新增 8.0 篇章索引、8.1 校对记录（语速/字数两套口径等 6 项冲突标注）、第九部分维护说明 |
| V1.3 | 2026‑12‑04 | **按经验档统一口径**：14.1 废止 0.57 留白系数（属重复扣减）；14.2 自然档改 3.5—4.1、快念档改 5.0—6.0、红线改为 6 字/秒授权与 9 字/秒截断；14.3 速查表重算（5 秒 18—20 字、10 秒 35—41 字，补 9 秒行）；4.1 六拍蓄力补 35% 与「≥接触 5 倍」、因果链按经验档合并（预判反应移到碰撞前） |

---

## 第八部分：分类经验全档（原素材 · 未删减）

> 用途：本部分完整收录《经验》原档的全部内容，作为前面七部分的**一手底稿与备份**。
> 前面各章是从这份底稿提炼、压缩、重排后的成文规范；两份内容重叠度很高，但**表述颗粒度不同**——
> 正文偏向「可直接照抄的模板」，本档偏向「为什么这样写」的推理与证据。
> 出现分歧时以正文的模板为准，以本档的解释为准；本档末尾的「校对记录」列出了已核对出的实质冲突。

### 8.0 篇章索引与正文对照

| 序 | 本档篇章 | 起笔标识 | 对应正文 |
| --- | --- | --- | --- |
| 1 | 总述 · 资源地图与模板库结构建议 | 开篇「核心资源地图」 | 附录C 参考来源索引 |
| 2 | 打斗（兵器篇） | 「一、打斗术语库」 | 3.3、第4章 |
| 3 | 徒手篇 | 「一、徒手术语库」 | 4.2 |
| 4 | 剑斗篇 | 「一、剑术语库」 | 4.3 |
| 5 | Boss 战篇 | 「一、Boss 战术语库」 | 4.8 |
| 6 | 法术篇 | 「一、法术术语库」 | 3.4、第5章 |
| 7 | 场景篇 | 「一、场景术语库」 | 3.5、第6章 |
| 8 | 人物篇 | 「一、人物术语库」 | 3.6、第7章 |
| 9 | 提交前检查清单 | 「使用说明」→「不合格写法→合格写法」 | 第16章 |
| 10 | 台词篇 | 「一、台词语法：〈d〉标签与(Sx)ID」 | 第12–13章 |
| 11 | 语速篇 | 「一、核心机制：词数驱动」 | 第14章 |
| 12 | 字数速查表 | 「先定基准：H3 的中文自然语速」→「速查表使用检查清单」 | 14.3 |
| 13 | 时间轴篇 | 「一、时间轴语法」 | 第8章 |

### 8.1 校对记录（整合时核对出的冲突与差异）

以下为逐条核对两文档后确认的问题。**2026‑12‑04 已决定「按经验档统一」，六条均已处置：前五条直接修改了正文（14.1/14.2/14.3、4.1），第六条仅作说明保留。** 本档 8.2 的经验原文一律未改，作为底稿对照。

**（1）语速与字数：两套口径差近一倍【重要·建议优先统一】**

- 正文 14.3 的表按「**总时长 × 0.57 有效说话窗口 × 字速**」推算，5 秒自然档给 **10 字**、10 秒给 **20 字**。
- 经验档速查表按「**总时长 × 字速**」推算，5 秒自然档给 **18—20 字**、10 秒给 **35—41 字**。
- 两者相差约 2 倍。根因不是算错，是**是否扣除动作/呼吸/环境留白的 0.57 窗口**。
- 经验档所依据的社区实测为「5 秒镜头自然容量约 20 字」，对应约 4 字/秒，与中文正常对话语速（约 200—280 字/分即 3.3—4.7 字/秒）吻合；正文口径等价于 2 字/秒，偏保守。
- **处置（2026‑12‑04，按经验档统一）**：14.1 已声明 0.57 系数废止（属重复扣减）；14.3 表按「时长 × 档位字速」重算，5 秒自然档改为 **18—20 字**、10 秒改为 **35—41 字**，并补入 9 秒行，与经验档表逐格一致，两表可互相替代。**这是本次最主要的改动，直接影响每镜台词量，旧稿按此口径所写台词需复核（约可增产一倍字数）。**

**（2）自然档区间不一致**

正文 14.2 原写「自然档 3.0—3.8」，经验档写「自然档 3.5—4.1」。**处置：已按经验档统一为 3.5—4.1**（与 4.1 社区实测基准一致，14.2 表已更新）。

**（3）快念档上限不一致**

正文 14.2 原写「快念档 4.2—5.0」并警告「不要超过 5 字/秒」；经验档写「快念档 5.0—6.0」，并说明「超过 6 字/秒需显式授权」。两处阈值相差 1 字/秒，**同一句台词会一个被判超限、一个被判合规**。**处置：已按经验档统一为 5.0—6.0，红线改到 6 字/秒需授权、9 字/秒静默截断**（14.2 表与警告已更新）。

**（4）六拍占比表述可补齐**

经验档给出完整占比 **35 / 5 / 15 / 25 / 15 / 5（合计 100%）**，并明确「蓄力时长必须 ≥ 接触瞬间的 5 倍」。**处置：已按经验档写入 4.1 六拍表首行（35% + 5 倍关系）**，不再只写「占比最大」。

**（5）因果链环节顺序不同（非错误，但会导致两种写法）**

- 正文 4.1：发起者 → 攻击目标 → 接触结果 → 对手先行反应 → 双方位移 → 下一动作启用条件
- 经验档：起手 → 攻击轨迹 → 对手应对 → 碰撞 → 身体受力 → 环境反馈
- 差别在「对手先行反应」的位置：正文放在接触之后，经验档放在碰撞之前（更符合六拍里「对手已经在蓄力时就已经在反应」的物理逻辑）。**处置：已按经验档合并改写 4.1 因果链**——预判反应放在碰撞前、受击反应放在碰撞后，两段都保留，并附六拍对照说明。

**（6）经验档中的时间敏感陈述**

开篇「目前没有一个仓库完全按打斗/法术/场景/人物四维度做纯净分类」属调研时点的状态描述，会随社区变化失效，**不应当作规范引用**，保留在此仅作来源说明。

---

### 8.2 经验档全文

在GitHub上，MiniMax H3（海螺H3）的提示词资源已经形成了一个相当完整的生态，但**目前没有一个仓库完全按照“打斗/法术/场景/人物”这四个维度做纯净分类**。不过，几个高质量仓库的组合，可以很好地支撑你建立这个模板库。

##### 核心资源地图

**打斗类首选：`ayase0307/h3-combat-impact`**
这是目前最专业的打斗提示词结构库，专门解决AI打斗“软绵绵、像摆拍”的问题。它的核心是**六拍冲击结构**：蓄力 → 接触 → 打击停顿 → 释放 → 反应 → 恢复，并为每一拍分配了明确的时间预算。同时强调“速度即动作密度”（1-2秒镜头内安排3个命名动作），以及用“力场”替代单纯的发光特效，通过衣袍/发丝被推开来体现力量感。仓库内附有完整的 `examples/` 文件夹，包含刀光、水墨爆发、超高速无人机镜头等可直接取用的 `.txt` 模板。

**法术类首选：`kangarooking/ai-short-drama-resources` 中的“武打、法术与冲击镜头”章节**
这份指南将法术场面拆解为可执行的镜头语言，例如 **“法术对轰”（energy-clash wide shot）** 必须写清：双方站位、两股能量方向、碰撞中心、冲击波扩散方向。对于 **“冲击波爆发”（radial shockwave reveal）** ，则要求明确爆心、环形波前、尘土和衣袍向外运动，避免粒子向内外同时乱飞。这比单纯描述“一个火球飞过去”要稳定得多。

**人物类：需要组合使用**
`kangarooking/ai-short-drama-resources` 的 **“人物变化与能力展示”** 章节覆盖了变身、铠甲附体、武器召唤、觉醒/爆气、魔化/黑化等高频场面，每一类都列出了“必须写清的内容”和“高风险问题”（例如变身时“人形与妖形同时出现”）。此外，`benny108/minimax-h3-prompt-engineering-cn` 提供了官方的中文提示词工程手册，涉及 Ref2VA 和角色连续性，适合作为人物一致性的底层规则参考。

**场景类：借力案例库的筛选功能**
`SkyNotSilent/awesome-MiniMax-H3-cases` 收录了 **781 条完整公开提示词**和 3145 个可播放案例，其在线画廊支持按 **category / style / scene** 筛选，并可以只查看“完整提示词”的案例。`xianyu110/awesome-minimax-h3-prompts` 则区分了“作者原文”（202条）和“AI反推”（72条），反推条目虽然无法恢复原始参考图工作流，但作为场景写法的参考仍然有价值。

##### 建议的模板库结构

你可以建立一个仓库，按以下目录组织：

```
minimax-h3-prompt-library/
├── 01-打斗/
│   ├── six-beat-impact.md        # 六拍冲击核心结构
│   ├── named-moves.md            # 16种命名动作的四层拆解
│   └── force-field-vfx.md        # 力场物理层写法
├── 02-法术/
│   ├── energy-clash.md           # 对轰站位与冲击波方向
│   ├── radial-shockwave.md       # 环形波前与粒子约束
│   └── transformation-ritual.md  # 法阵/符文/结印镜头
├── 03-场景/
│   ├── scene-continuity.md       # 全局机位锚点与空间轴线
│   └── speed-curve.md            # 追逐/飞行场景的速度与情绪曲线
├── 04-人物/
│   ├── character-dna.md          # 角色一致性锚定（外貌/情绪/呼吸）
│   ├── transformation.md         # 变身/爆气/黑化的变化顺序
│   └── ref2va-checklist.md       # 多参考图身份保持检查清单
└── _sources.md                   # 每条模板的GitHub来源与署名
```

**一个关键的统一写法原则**：MiniMax H3 对**声音**的绑定是原生能力，音频和画面在同一次生成中完成。因此无论哪个分类，提示词中都建议显式加入 `Sounds/Voices` 或环境音描述，而不是事后配乐。



以下术语库与六段式模板，**只服务于“单次决定性交锋”**。连续乱斗、追逐或高频攻防需要切换到四拍/ULTRA_SPEED模式，不能直接套用。

---

#### 术语库

##### 六拍核心术语（单次冲击的时间骨架）

每一拍不是“表演阶段”，是**时间预算 + 画面任务 + 提示词关键短语**的绑定单元。

**① Anticipation｜蓄力｜35%**
- **定义**：冲击发生前，身体重心下沉、反向运动积累势能的过程。
- **术语**：`counter-motion`（反向运动）、`weight sinks into the rear leg`（重心沉入后腿）、`loaded foot`（承重脚）。
- **硬规则**：蓄力时长必须 **≥ 接触瞬间的 5 倍**。没有蓄力，冲击没有重量。
- **禁入锚定**：不要在这里写任何“光效”“能量聚集”的形容词。蓄力是**身体动作**，不是 VFX 事件。

**② Contact｜接触｜5%**
- **定义**：兵器/肢体第一次发生物理咬合的那一瞬间，通常只占 1—2 帧。
- **术语**：`impact frame`（冲击帧）、`white-out / black-out`（全白/全黑闪帧）。
- **画面任务**：整个画面在 1—2 帧内过曝为纯白或压黑，接触点是唯一视觉焦点。
- **禁入锚定**：不要写“火花四溅”“光芒爆发”。接触帧的任务是**制造视觉断裂**，不是展示特效。

**③ Hit stop｜打击停顿｜15%**
- **定义**：接触后时间近乎冻结的短暂停顿，让观众**注册到“打中了”**。
- **术语**：`decelerates to a near-freeze for two frames`（减速至两帧近乎冻结）、`dust and sparks hang`（尘埃与火星悬停）。
- **关键区分**：hit stop 是**摄影机对接触点的可读性延长**，不是角色停下来摆 pose。角色不能在这 15% 里“定住表演”。

**④ Release｜释放｜25%**
- **定义**：积累的势能在接触后向外释放，表现为冲击波、碎屑、尘环、光线偏移。
- **术语**：`shockwave`（冲击波）、`debris`（碎屑）、`dust ring`（尘环）、`light shift`（光线偏移）。
- **约束**：一次冲击**只允许一个视觉高潮**。释放阶段不能叠加第二个“更炸”的事件。

**⑤ Reaction｜反应｜15%**
- **定义**：受击方被推离、抛出或失衡，头部与兵器**滞后于躯干**。
- **术语**：`delayed cloth and hair`（衣袍与头发滞后）、`decaying shake`（衰减震颤）、`the shake decays within a third of a second`（震颤在三分之一秒内衰减）。
- **禁入锚定**：受击方**不能**在反应阶段“稳住身形然后冷笑”。那是下一轮蓄力的事。

**⑥ Recovery｜恢复｜5%**
- **定义**：落回架势、余烬飘落、镜头稳定，为下一轮建立**新的可用条件**。
- **术语**：`settles into a low guard`（落回低架）、`embers fall`（余烬飘落）、`camera steadies`（镜头稳定）。

---

##### 交叉术语（贯穿六拍的约束）

**Causal chain｜因果链**
一轮完整攻防的最小单元：**起手 → 攻击轨迹 → 对手应对 → 碰撞 → 身体受力 → 环境反馈**。不允许跳过“对手应对”直接写“击中”，也不允许只写“碰撞”不写“身体受力”。

**Weight transfer｜重量转移**
最便宜、最可靠的冲击来源。四个可写参数，**每一镜选 1—2 个**，不必全写：`loaded foot`（承重脚）、`hip travel`（髋部位移）、`pivot point`（支点）、`lost balance`（失衡）。

> ✗ 她挥动长戟。
>
> ✓ 她的重量沉入后腿，从那只脚跟蹬出，前脚承接全身，髋部先于肩膀旋转，质量在接触瞬间抵达刃头后方。

**Force field｜力场**
力量感来自**环境对力量的被动反应**，不来自发光。每击**最多打开 3 个通道**，优先级：**air > matter > light > particles**。
- **air**：风压把丝绸压平在身体上，空气挤出热浪环。
- **matter**：屋顶瓦片震松弹起，地面碎砖被掀离。
- **light**：光线偏移，但 VFX 本身就是一个光源。
- **particles**：最后才用，且只作为辅助。

**Named move｜命名动作**
不写“攻击”“挥砍”，写**哪个身体部位、沿哪条路径、把对方的哪个部位推到哪**。H3 对孤立动词不敏感，需要看到**发力源 → 轨迹 → 瞄准部位 → 对方的先行反应**这条链。

**Alignment line｜轴线**
双人打斗必须锁死 180° 轴线，并用冷/暖双色刃光或运动尾迹持续标识双方的屏幕侧。否则 H3 会在中途把两个人换边。

---

#### 六段式模板（带锚定禁入）

以下模板把 H3 官方六段结构中的 `detailed_description` 替换为**六拍分镜**，其余五段保留，并在每一段嵌入“禁入什么”的约束。

##### 第 1 段：subject_definitions

只定义**会被六拍用到的东西**，不写背景故事。

```
<Subject 1>：防守方。必须点名：脸型、发型、服装层次、一件不可变的配饰。
<Subject 2>：进攻方。必须点名：体型、兵器形制、一件不可变的标记。
<Picture 1>：仅作为 <Subject 1> 的身份锚点，不提供动作或光照参考。
```

**禁入**：不要在这里定义“氛围”“风格”“世界观”。这些不进入六拍，写进来只会让模型在蓄力阶段分心。

##### 第 2 段：summary

一句话交代这一击的**物理目标**，不是剧情目标。

```
一次由 <Subject 2> 发起的决定性斩击。<Subject 1> 在有效距离边缘尝试格挡但重心未完成转移。
```

**禁入**：不写“激烈的对决”“史诗般的碰撞”。summary 的任务是给六拍一个**可验证的终点状态**，不是定调。

##### 第 3 段：retention_analysis（锚定禁入的核心段）

H3 的锚定强度是**固定枚举**，不是自由措辞：`fully_preserved` / `partially_preserved` / `attribute_transfer` / `weak_reference`。`weak_reference` 是“只借氛围、色彩、构图或节奏，不要求逐项一致”的**合法不参考方式**。

**禁入清单必须逐项点名“禁止迁移什么”**：

```
<Subject 1>：fully_preserved（身份/脸/发型/服装层次/配饰）。禁止迁移 <Picture 1> 中的光照方向与背景。
<Subject 2>：partially_preserved（体型/兵器形制），但禁止迁移参考图中的站姿。
镜头节奏：weak_reference（仅借参考的压迫感，不复制其机位）。
```

**关键规则**：`fully_preserved` 后面**不能只写“完整保留角色”**。必须点名脸、发型、服装、身材比例、标志性配饰中的至少三项，否则这条锚定在模型侧无法生效。

**禁止的锚定写法**（H3 没有独立的 negative prompt 字段，散文否定是唯一的负向控制，且必须写成**可验证的正向状态**）：

| 禁掉的写法 | 原因 | 改为 |
|---|---|---|
| “不要换边” | 否定无法告诉模型“锁什么” | “冷色刃光始终在画面左侧，暖色刃光始终在右侧” |
| “不要发光爆炸” | 否定词不保证生效 | “风压先把衣料压平，瓦片震松弹起，无火光” |
| “参考图的风格不要带进来” | 模糊否定 | `<Picture 1> 的 retention 设为 weak_reference，仅借色调，不迁移构图与光照` |

##### 第 4 段：detailed_description（六拍分镜）

每一拍写成**时间预算 + 画面任务 + 关键短语**，不写成形容词堆叠。

```
[镜头 1｜中近景｜侧面低机位｜180°轴线锁定在两人连线左侧]

Beat 1 · 蓄力（≥ 接触的 5 倍）
<Subject 2> 重量沉入后腿，前脚碾入地面，兵器沿对角线向后拉至极点，衣袍向后绷直。

Beat 2 · 接触（约 5%）
刃身咬入对方兵器的瞬间，画面过曝为纯白，持续 2 帧。

Beat 3 · 打击停顿（约 15%）
时间减速至近乎冻结，碎屑与火星悬停在接触点周围，双方兵器保持咬合，无位移。

Beat 4 · 释放（约 25%）
风压先把 <Subject 1> 的衣料压平在身体上，空气在接触点外围挤出热浪环，地面碎屑向外爆开。不叠加第二个视觉高潮。

Beat 5 · 反应（约 15%）
<Subject 1> 被向后抛出，双脚离地，头部与兵器滞后于躯干，震颤在三分之一秒内衰减。

Beat 6 · 恢复（约 5%）
<Subject 1> 落回低架，余烬飘落，镜头稳定，呼吸可见。
```

**禁入**：六拍内部**不再拆出独立的“镜头切换”**。一次单次决定性交锋保持一条镜头，轴线不跳。切镜是连续乱斗或 ULTRA_SPEED 的事，不是六拍的事。

##### 第 5 段：overall_soundscape

H3 的声音是**同一次生成内绑定**的，不是后期配乐。每一拍的声音与画面在同一时间预算里。

```
蓄力：脚跟碾入地面的闷响，衣料绷紧的摩擦声。
接触：一声短促、干硬的金属咬合，被画面白闪切断。
打击停顿：环境声骤降，只剩悬停碎屑的细微嘶声。
释放：低频冲击波先于视觉尘环到达，瓦片弹起的脆响滞后。
反应：身体落地的一声闷响，震颤余音在三分之一秒内消失。
恢复：呼吸声重新进入前景。
```

**禁入**：不要在这里写“史诗配乐”“紧张弦乐”。那是第 6 段的事。第 5 段只写**画面世界里真实存在的声音**。

##### 第 6 段：non_diegetic_music

只写**观众能听见、但画面世界里不存在**的配乐。单次决定性交锋的配乐原则是**不覆盖六拍的时间结构**：

```
蓄力阶段保持低频持续音，接触瞬间完全静音 2 帧，打击停顿期间只有极高频的悬停音，释放时低频回来但不压过冲击波本身。
```

**禁入**：不要在配乐段描述具体的旋律走向或乐器独奏。H3 对配乐的逐拍同步能力有限，写得太细只会增加噪声。


#### 提交前锚定检查清单

1. **每一条 `fully_preserved` 后面是否点名了至少三项具体特征**？（脸/发型/服装层次/比例/配饰）——只有“完整保留角色”不算。
2. **每一处“不要 X”是否已经改写成“正向状态 Y”**？“不要发光” → “风压压平衣料，无火光”。
3. **是否至少有一处锚定被显式设为 `weak_reference` 并写明了“只借什么”**？全 `fully_preserved` 的提示词在打斗中反而容易导致动作僵硬。
4. **蓄力时长是否 ≥ 接触的 5 倍**？这是六拍里最容易被压缩、也最致命的一项。
5. **释放阶段是否只有一个视觉高潮**？叠加第二个冲击事件会让 hit stop 失去意义。
6. **轴线是否用冷/暖双色或运动尾迹持续标识**？仅写“180°轴线锁定”不够，模型需要**画面内可见的持续标记**。

如果你手头有具体的兵器类型或角色设定，下一步可以直接把上面的六段骨架填成一条完整的中文提示词。



**第一篇：打斗（单次决定性交锋 + 有限连续交锋）**

本篇只覆盖“打斗”这一分类，目标是把“两个人在摆姿势”改写成**可验证的物理因果链**。术语库先行，六段式模板随后，锚定禁入规则单独成节，最后给出按兵器类型展开的写法变体。


#### 一、打斗术语库

##### 1.1 六拍核心术语（单次冲击的时间骨架）

来源：ayase0307/h3-combat-impact 的 six-beat impact 结构，每拍带时间份额和“画面需要什么”的绑定。

| 拍 | 术语 | 时间份额 | 画面任务 | 提示词关键短语 |
|---|---|---|---|---|
| ① | **Anticipation｜蓄力** | 最大，须 ≥ 接触的 5 倍 | 身体重心下沉、反向运动积累势能 | `weight sinks into the rear leg`；`counter-motion`；`loaded foot` |
| ② | **Contact｜接触** | 约 5%（1—2 帧） | 画面过曝为纯白或压黑，接触点是唯一焦点 | `impact frame`；`white-out / black-out` |
| ③ | **Hit stop｜打击停顿** | 约 15% | 时间近乎冻结，碎屑悬停，双方兵器保持咬合**无位移** | `decelerates to a near-freeze for two frames`；`dust and sparks hang` |
| ④ | **Release｜释放** | 约 25% | 势能向外释放，**一次冲击只允许一个视觉高潮** | `shockwave`；`dust ring`；`debris` |
| ⑤ | **Reaction｜反应** | 约 15% | 受击方被推离，**头部与兵器滞后于躯干** | `delayed cloth and hair`；`the shake decays within a third of a second` |
| ⑥ | **Recovery｜恢复** | 约 5% | 落回架势，为下一轮建立可用条件 | `settles into a low guard`；`embers fall`；`camera steadies` |

**硬规则**：蓄力必须 ≥ 接触的 5 倍。没有蓄力，冲击没有重量；蓄力被压缩到和接触差不多长，H3 会直接跳过“打中了”的注册，把动作拍成滑过。

**Hit stop 的禁入**：hit stop 是**摄影机对接触点的可读性延长**，不是角色停下来摆 pose。角色不能在这 15% 里“定住表演”或“稳住身形然后冷笑”。这 15% 里**双方兵器保持咬合、无位移**，碎屑悬停，但**没有人停下来做表情**。


##### 1.2 因果链术语（决定“这一下为什么打得中”）

来源：fight-prompt-director 的 observable relationships 结构，每个交锋必须回答六个问题。

**Causal chain｜因果链** 的最小单元是六项，**顺序固定，不可跳项**：

1. **谁先发起**（initiator）
2. **动作指向哪里**（target）
3. **接触、格挡还是落空**（contact outcome）
4. **对方怎样回应**（reaction）
5. **双方位置怎样变化**（displacement）
6. **什么状态让下一拍成立**（enabling state）

**最容易被省略、也最致命的一项是第 4 项“对方怎样回应”**。很多提示词只写“A 挥刀砍中 B”，但 B 在刀到达之前**已经做出了什么先行反应**，决定了这一下是“打中了”还是“穿模了”。

> ✗ 武士挥剑砍中对手。
>
> ✓ 武士前脚踏实，髋部先旋，剑刃沿右上到左下对角线加速切入；**对手在剑刃进入有效距离前已经开始后仰，但重心尚未完成转移**，剑刃擦过肩甲上缘，肩甲片被掀起后滞后于身体向外翻开。

**Weight transfer｜重量转移**：每镜只选 1—2 个参数，不要全写——`loaded foot`（承重脚）、`hip travel`（髋部位移）、`pivot point`（支点）、`lost balance`（失衡）。


##### 1.3 力场术语（决定“这一下有多重”）

来源：h3-combat-impact 的 force field 规则：**每击最多打开 3 个通道，优先级 air > matter > light > particles**。

| 通道 | 写什么 | 禁入 |
|---|---|---|
| **air** | 风压把衣料压平在身体上；空气在接触点外围挤出热浪环 | 不写“气流漩涡”这种无被动受体的空词 |
| **matter** | 瓦片震松弹起；地面碎砖被掀离；丝绸被压出褶皱后回弹 | 不写“碎石飞舞”却不写**什么材质、从哪被掀起** |
| **light** | 光线偏移；**VFX 本身就是一个光源** | 不把“光效”当力量来源；光是被力量推动的结果，不是力量本身 |
| **particles** | 只作为辅助，且必须由 air/matter 触发 | 不单独用粒子制造“能量感” |

**砸地专项**：如果动作是重武器下劈或重踏落地，matter 通道必须写**冲击坑 + 放射裂纹 + 碎石飞溅**三者中的至少两项，并在音效段对应写上砸击低频与地裂声。


##### 1.4 命名动作术语（决定“这一下具体是怎么打的”）

**Named move｜命名动作**：不写“攻击”“挥砍”“出拳”这类孤立动词。H3 对孤立动词不敏感，需要看到**发力源 → 轨迹路径 → 瞄准部位 → 对方的先行反应**这条链。

按兵器类型的展开方式，见本篇第三部分。


##### 1.5 轴线与空间连续性术语

来源：fight-prompt-director 和 h3-fight 共同强调的屏幕方向、空间连续性和“两人换边”问题。

**Alignment line｜轴线锁定**：双人打斗必须锁死 180° 轴线，并用**画面内可见的持续标记**标识双方屏幕侧。仅写“不要换边”无效——否定词不告诉模型“锁什么”。**必须写成正向状态**：

- 冷色刃光/运动尾迹**始终在画面左侧**，暖色**始终在右侧**。
- 或者：进攻方始终从**画面左向右**推进，防守方始终**面朝画面左侧**。

**Spatial continuity｜空间连续性**：每镜必须可验证的四个量——**站位（屏幕左/右/前/后）、朝向（面朝哪一侧）、唯一道具的接触关系、场景损伤的累积**。跨镜时这四个量必须能对上，不能重置。


##### 1.6 速度与密度术语（决定“这是单次交锋还是连续交锋”）

| 模式 | 适用 | 关键约束 |
|---|---|---|
| **六拍单次** | 一锤定音的重击 | 蓄力 ≥ 接触 5 倍；释放只有一个视觉高潮 |
| **四拍连续** | 2—4 次快速攻防 | 接触→释放→反应→再蓄力，不重复完整六拍 |
| **ULTRA_SPEED 切割** | 追逐/高频攻防 | 10—14 镜在短时长内切换，轴线可跳但**空间连续性四量必须保留** |
| **全程连打（无蓄力无停顿）** | 明确的“不停”要求 | 节奏只能表示**攻击频率/位移距离/镜头速度/接触密度**的变化；**绝不能写角色停住、收势、站定、凝视、蓄力、制动**——这些在“连打”语境下是禁入项 |

15 秒内的交锋密度参考：高强度 7—9 次交锋 / 16—22 个微动作；中间型 6—8 次 / 12—16 个微动作。**第一个有效动作必须在 0.15 秒内出现**，纯调整或纯恢复动作不超过 0.3 秒。


##### 1.7 机位与震屏术语

来源：Sakuga Style 的“景别和机位高度写在句首”原则，以及 KinetiX 的“贴地跟拍 + 轻微震屏”写法。

可用机位词：`low-angle hold`（低角度固定）、`tracking drift`（跟拍漂移）、`shallow depth of field`（浅景深）、`ground-level tracking`（贴地跟拍）、`slight camera shake on impact`（接触时轻微震屏）、`dutch tilt`（荷兰角，**只在失衡/失控瞬间用，不用于稳定对峙**）。

**机位禁入**：单次六拍交锋**不切镜**。机位词只写“当前镜头怎么运动”，不写“下一镜切到哪里”。切镜属于连续乱斗或 ULTRA_SPEED 的事。


#### 二、六段式模板（打斗专用）

以下模板保留 H3 官方六段结构，`detailed_description` 替换为六拍分镜，其余五段嵌入打斗专用约束。六段顺序为：subject_definitions → summary → retention_analysis → detailed_description → overall_soundscape → non_diegetic_music。

##### 第 1 段：subject_definitions

只定义**六拍实际会用到的东西**，不写背景故事。

```
<Subject 1>：防守方。点名：脸型、发型、服装层次、一件不可变配饰、体型比例。
<Subject 2>：进攻方。点名：体型、兵器形制、一件不可变标记（刃光颜色/护手形制/纹样）。
<Picture 1>：仅作为 <Subject 1> 的身份锚点，不提供动作、光照或构图参考。
```

**禁入**：不在这里定义“氛围”“风格”“世界观”。这些不进入六拍，写进来只会让模型在蓄力阶段分心。

##### 第 2 段：summary

一句话交代这一击的**物理终点状态**，不交代剧情目标。

```
一次由 <Subject 2> 发起的决定性斩击。<Subject 1> 在有效距离边缘尝试格挡，但重心未完成转移，接触后防守方被推向画面右侧。
```

**禁入**：不写“激烈的对决”“史诗般的碰撞”。summary 的任务是给六拍一个**可验证的结束状态**（谁被推到哪里、谁还在原地），不是定调。

##### 第 3 段：retention_analysis（锚定禁入核心段）

H3 的保留关系是**固定枚举**，不是自由措辞。视觉参考的合法值：`fully_preserved` / `partially_preserved` / `attribute_transfer` / `weak_reference`。

**禁入清单必须逐项点名“禁止迁移什么”**，并且 `fully_preserved` 后面**不能只写“完整保留角色”**，必须点名至少三项具体特征：

```
<Subject 1>（appears in [Shot 1]）：fully_preserved — 保留同一张脸、同一发型、同一服装层次与同一配饰。禁止迁移 <Picture 1> 的光照方向与背景。
<Subject 2>：partially_preserved — 保留体型与兵器形制，但禁止迁移参考图中的站姿。
镜头节奏：weak_reference — 仅借参考的压迫感，不复制其机位与切点。
```

**禁掉的锚定写法与替换**：

| 禁掉 | 原因 | 改为 |
|---|---|---|
| “不要换边” | 否定不告诉模型锁什么 | “冷色刃光始终在画面左侧，暖色始终在右侧” |
| “不要发光爆炸” | 否定词不保证生效 | “风压先把衣料压平，瓦片震松弹起，无火光” |
| “参考图风格不要带进来” | 模糊否定 | `<Picture 1>` 设为 `weak_reference`，仅借色调，**不迁移构图与光照** |
| `fully_preserved` 后只写“完整保留角色” | 锚定在模型侧无法生效 | 点名脸/发型/服装层次/比例/配饰中至少三项 |

##### 第 4 段：detailed_description（六拍分镜）

**单次决定性交锋保持一条镜头，轴线不跳，不拆出独立切镜。**

```
[Shot 1｜中近景｜侧面低机位｜180°轴线锁定在两人连线左侧｜冷色刃光在左，暖色在右]

Beat 1 · 蓄力（≥ 接触的 5 倍）
<Subject 2> 重量沉入后腿，前脚碾入地面，兵器沿对角线向后拉至极点，衣袍向后绷直。

Beat 2 · 接触（约 5%）
刃身咬入对方兵器的瞬间，画面过曝为纯白，持续 2 帧。

Beat 3 · 打击停顿（约 15%）
时间减速至近乎冻结，碎屑与火星悬停在接触点周围，双方兵器保持咬合，无位移，无人停顿摆姿。

Beat 4 · 释放（约 25%）
风压先把 <Subject 1> 的衣料压平在身体上，空气在接触点外围挤出热浪环，地面碎屑向外爆开。只保留这一个视觉高潮。

Beat 5 · 反应（约 15%）
<Subject 1> 被向后抛出，双脚离地，头部与兵器滞后于躯干，震颤在三分之一秒内衰减。

Beat 6 · 恢复（约 5%）
<Subject 1> 落回低架，余烬飘落，镜头稳定，呼吸可见。
```

##### 第 5 段：overall_soundscape

H3 的声音是**同一次生成内绑定**的，每一拍的声音与画面在同一时间预算里。只写**画面世界里真实存在的声音**。

```
蓄力：脚跟碾入地面的闷响，衣料绷紧的摩擦声。
接触：一声短促、干硬的金属咬合，被白闪切断。
打击停顿：环境声骤降，只剩悬停碎屑的细微嘶声。
释放：低频冲击波先于视觉尘环到达，材质碎片落地的脆响滞后。
反应：身体落地的一声闷响，震颤余音在三分之一秒内消失。
恢复：呼吸声重新进入前景。
```

##### 第 6 段：non_diegetic_music

只写**观众能听见、画面世界里不存在**的配乐。原则是**不覆盖六拍的时间结构**：

```
蓄力阶段保持低频持续音；接触瞬间完全静音 2 帧；打击停顿期间只有极高频的悬停音；释放时低频回来，但不压过冲击波本身。
```

**禁入**：不在这里描述具体旋律走向或乐器独奏。H3 对配乐的逐拍同步能力有限，写得太细只会增加噪声。


#### 三、按兵器类型的展开变体

##### 3.1 硬兵器对硬兵器（刀/剑/枪/戟）

核心是**刃身咬合**的接触帧和**刃光轴线标记**。蓄力阶段必须写清**刃身向后拉至极点**的方向和承重脚；接触帧写“刃身咬入对方兵器”；打击停顿写“双方兵器保持咬合，无人位移”；释放阶段**只写一个方向的力场**——通常是向外爆开的尘环或地面碎屑，不同时叠加第二个方向的冲击。

##### 3.2 徒手/拳脚

核心是**接触点的身体形变**和**重量从承重脚到拳面的传递**。接触帧不写“白光”，写**皮肤/衣物在接触点被压出凹陷后回弹**；打击停顿写“沙尘悬停，双方身体保持接触但无位移”；反应阶段写**受击方的头部滞后于躯干，双脚离地或后脚拖地**。如果加入环境破坏，matter 通道优先写**脚底碾碎地面**或**身体撞入物体**，而不是凭空碎石。

##### 3.3 软兵器（鞭/锁链/绳镖）

软兵器的特殊约束是**轨迹必须先于接触被看到**。蓄力阶段写“鞭身沿肩—腰—腿的顺序依次展开，先柔韧弯曲，再爆发力量”；接触帧不写“兵器咬合”，写**鞭梢/锁链末端在目标表面收紧或划过**；打击停顿写**鞭身因张力而短暂拉直**，碎屑悬停在收紧点周围；释放阶段写**张力释放后鞭身回弹的尾迹**。

如果软兵器的作用是**缠绕/绑定**，不走六拍的“释放”逻辑，改走**绑定升级链**：每一次攻击者的发力都让缠绕收紧一档，但**双方身份和空间位置必须始终可读**，结束时以一个**稳定的固定证据**收束（控制方未受伤，被控方原兵器仍然可辨认）。


#### 四、锚定禁入清单（打斗专用，提交前逐项核对）

1. **每一条 `fully_preserved` 后面是否点名了至少三项具体特征**（脸/发型/服装层次/比例/配饰）？只写“完整保留角色”不合格。
2. **每一处“不要 X”是否已改写成“正向状态 Y”**？“不要换边” → “冷色刃光始终在左侧”。
3. **是否至少有一处锚定被显式设为 `weak_reference` 并写明“只借什么”**？全 `fully_preserved` 在打斗中反而容易导致动作僵硬。
4. **蓄力时长是否 ≥ 接触的 5 倍**？这是六拍里最容易被压缩、也最致命的一项。
5. **hit stop 期间是否有人停下来摆 pose 或做表情**？如果有，删掉。
6. **释放阶段是否只有一个视觉高潮**？叠加第二个冲击事件会让 hit stop 失去意义。
7. **力场是否最多只开了 3 个通道，且 air/matter 优先于 light/particles**？纯光效+粒子的“能量感”不合格。
8. **因果链的六项是否齐全**，尤其是“对方的先行反应”没有被省略？
9. **轴线是否用画面内可见的冷/暖标记持续标识**，而不仅仅是写“180°轴线锁定”？
10. **如果是“全程连打”模式，是否误写了“停住、收势、站定、凝视、蓄力、制动”**？这些在无停顿模式下是禁入项。


**下一篇你可以选：法术、场景、人物，或者先把“打斗”里的某一个子类（徒手、软兵器、以小打大、Boss 战）单独展开成一条完整可粘贴的中文提示词。** 告诉我优先做哪个。


**第二篇：徒手（拳脚/近身缠斗）**

徒手和兵器的根本区别在于：兵器打斗的“接触”发生在**兵器与兵器之间**，徒手的“接触”直接发生在**身体与身体之间**。这意味着接触帧不能写“刃身咬合”，而要写**接触点的形变、凹陷、回弹**；力场不能只写“尘环”，而要优先写**承重脚对地面的碾压**和**躯干在受力后的被动弯折**。兵器打斗靠刃光标记轴线，徒手没有刃光，轴线必须靠**身体朝向和承重脚的固定关系**来锁。


#### 一、徒手术语库（仅列与兵器篇不同的部分，未列出的沿用第一篇）

##### 1.1 六拍在徒手中的改写

| 拍 | 兵器篇写法 | 徒手篇必须替换为 |
|---|---|---|
| **蓄力** | 刃身向后拉至极点 | **重心沉入后腿，前脚掌碾地，肩髋反向扭转**（`hip and shoulder counter-rotation`） |
| **接触** | 刃身咬入对方兵器 | **拳面/脚背/膝盖在接触点将对方皮肉压出凹陷，衣物在冲击点被推向内后回弹**；过曝帧仍然保留，但焦点是**形变点**而非金属咬合 |
| **打击停顿** | 双方兵器保持咬合 | **接触点保持压入状态，对方躯干在受力方向上开始弯折但尚未位移**；悬停的是**汗珠、灰尘、被挤出的空气**，不是火星 |
| **释放** | 风压压平衣料，尘环向外 | **承重脚碾碎地面/鞋底与地面摩擦发出尖锐声；对方躯干被推开的方向与出拳方向严格一致**；如果地面是湿的，写水花从承重脚处向外挤出 |
| **反应** | 头部与兵器滞后于躯干 | **躯干先动，头部滞后；肩部被扭转后回弹；膝盖弯曲卸力或踉跄后退** |
| **恢复** | 落回低架 | **呼吸可见，重心重新沉回承重脚，手回到防守位置**；不写“站稳后冷笑” |

##### 1.2 徒手核心：重量传递链（Weight transfer chain）

兵器打斗中重量传到刃头就够了；徒手必须把重量从**地面**一路写到**接触点**。这条链是徒手提示词里唯一最不能省略的东西。

> **后脚蹬地 → 髋部旋转 → 肩部随动 → 肘/膝伸展 → 拳面/脚背/膝盖抵达接触点**

四个可写参数，每镜选 1—2 个，不必全写：`rear foot drives into the ground`（后脚蹬地）、`hips rotate ahead of shoulders`（髋先于肩旋转）、`shoulder follows the hip`（肩随髋动）、`the strike arrives with the mass of the whole body behind it`（质量抵达接触点后方）。

**最常见的徒手翻车写法**是只写“他打出一拳”。缺了蹬地和髋部，H3 会让手臂自己飞出去，接触帧看起来像手贴在对方脸上而不是打进去。

##### 1.3 接触点的身体形变（Deformation at contact）

这是徒手独有的术语，兵器篇没有。**每击必须点名形变发生在哪个身体部位、向哪个方向凹陷/扭转**：

- **拳击躯干**：`the abdomen caves inward at the point of contact, the torso folds forward slightly before the recoil`（腹部在接触点向内凹陷，躯干在回弹前先向前折叠）
- **踢击腿部/躯干**：`the thigh muscle compresses then rebounds, the standing leg bends to absorb`（大腿肌肉压缩后回弹，支撑腿弯曲卸力）
- **掌击/肘击面部**：`the head snaps to the side, the neck follows with a slight delay, the shoulder rotates involuntarily`（头部向一侧甩去，颈部滞后，肩部不自主旋转）
- **膝击腹部**：`the opponent’s upper body folds over the knee, feet momentarily leave the ground`（对方上半身折向膝盖，双脚短暂离地）

**禁入**：不写“一拳打飞”“轰飞”。徒手接触首先产生的是**局部形变**，然后才是**整体位移**。先写形变，再写位移，顺序不能反。

##### 1.4 轴线标记（徒手替代刃光）

徒手没有冷/暖双色刃光，轴线必须用**身体朝向 + 承重脚位置**持续标识：

- **进攻方的胸口始终朝向画面右侧，承重脚始终是后脚；防守方的胸口始终朝向画面左侧，承重脚始终是前脚。**
- 或者：**进攻方始终从画面左向右推进，每次接触后回到画面左侧重新蓄力；防守方始终背靠画面右侧的固定物。**

如果中途有人换边，H3 会直接重置空间关系。轴线标记必须在**每一拍的动作描述里被间接重复**，不能只在镜头块开头写一次。

##### 1.5 徒手专用力场通道（优先级与兵器篇不同）

兵器篇：air > matter > light > particles。徒手篇调整为：**matter（地面与身体） > air（汗/呼吸） > light > particles**。

- **matter 优先**：承重脚碾碎地面（湿地面写水被挤出）、拳套/赤脚与皮肤接触的闷响对应可见的**局部凹陷**、身体撞入物体（墙、柱、地面）产生可见的**凹陷或裂纹**。OpenPromptLib 的徒手示例把这一点命名为 `FAULT-LINE PHYSICS`：每一次重踏和砸击都从**精确的冲击点**产生裂纹，伴随可见的振动和灰尘。
- **air 第二**：汗珠被甩出、呼吸在冷空气中可见、接触瞬间被挤出的空气造成衣物短暂贴附。
- **light/particles 最后**：徒手打斗**默认不写光效**。如果必须写，只写“光线因冲击而短暂偏移”，不写“能量波”“气场”。

##### 1.6 打击停顿的徒手版本

打击停顿期间，**接触点不能分开**。拳面仍然压在对方躯干上，或者膝盖仍然顶在对方腹部，双方的**身体轮廓保持连接**。悬停的是：

- 从承重脚溅起后悬在空中的**水滴/灰尘**
- 对方脸上被震出的**汗珠**
- 被挤压后正在回弹的**衣物褶皱**

**禁入**：打击停顿期间不要写“双方分开对峙”。那是恢复拍的事。


#### 二、六段式模板：徒手·单次重击（可直接粘贴）

以下以“右直拳击中躯干”为例。替换 `<Subject>` 和身体部位即可用于踢击、膝击、肘击。

##### 第 1 段：subject_definitions

```
<Subject 1>：防守方。点名：脸型、发型、上衣层次（是否穿外套/紧身衣）、体型比例。
<Subject 2>：进攻方。点名：体型、手部状态（赤手/缠手带/拳套）、一件不可变标记（发色/护齿/纹身位置）。
<Picture 1>：仅作为 <Subject 1> 的身份锚点，不提供动作、光照或构图参考。
```

##### 第 2 段：summary

```
一次由 <Subject 2> 发起的右直拳击中 <Subject 1> 躯干。接触点在腹部中央偏左，<Subject 1> 的躯干先向内折叠，随后整体被推向画面右侧。
```

##### 第 3 段：retention_analysis

```
<Subject 1>（appears in [Shot 1]）：fully_preserved — 保留同一张脸、同一发型、同一上衣层次与同一体型比例。禁止迁移 <Picture 1> 的光照方向与背景。
<Subject 2>：partially_preserved — 保留体型与手部状态，但禁止迁移参考图中的站姿。
镜头节奏：weak_reference — 仅借参考的压迫感，不复制其机位与切点。
```

##### 第 4 段：detailed_description（六拍分镜）

```
[Shot 1｜中近景｜侧面低机位｜进攻方胸口始终朝向画面右侧，承重脚为后脚；防守方胸口始终朝向画面左侧]

Beat 1 · 蓄力（≥ 接触的 5 倍）
<Subject 2> 后脚蹬入地面，髋部先于肩膀向右旋转，右肩随髋向后拉开，右拳停在防守位置后方。衣物在肩胛处绷紧。

Beat 2 · 接触（约 5%）
右拳抵达 <Subject 1> 腹部中央偏左。拳面将衣物和皮肉向内压出凹陷，<Subject 1> 的躯干在接触点周围开始向内折叠。画面过曝为纯白，持续 2 帧。

Beat 3 · 打击停顿（约 15%）
接触点保持压入状态，拳面与躯干没有分开。<Subject 1> 的躯干在受力方向上弯折但尚未整体位移。从 <Subject 2> 后脚溅起的水滴/灰尘悬停在空中。双方身体轮廓仍然连接。

Beat 4 · 释放（约 25%）
<Subject 2> 后脚碾地，地面在承重脚下方出现细微裂纹或水被挤出。<Subject 1> 的躯干沿出拳方向被推开，衣物在冲击点周围向外翻卷。只保留这一个力场高潮，不叠加第二个冲击事件。

Beat 5 · 反应（约 15%）
<Subject 1> 的躯干先向后弓，头部滞后于躯干甩向一侧，肩部不自主旋转。膝盖弯曲卸力，后脚拖地，踉跄半步。震颤在三分之一秒内衰减。

Beat 6 · 恢复（约 5%）
<Subject 1> 落回防守架势，重心重新沉入前脚，呼吸可见。<Subject 2> 的右拳收回到下颌附近，后脚仍然踩在裂纹/水渍的原始位置。
```

##### 第 5 段：overall_soundscape

```
蓄力：后脚碾入地面的闷响，衣物在肩胛处绷紧的摩擦声，呼吸从鼻腔短促呼出。
接触：一声沉闷、短促的击打声，被白闪切断；没有金属声。
打击停顿：环境声骤降，只剩悬停水滴/灰尘的细微嘶声和 <Subject 1> 被压出的短促呼气。
释放：后脚碾碎地面或水被挤出的声音，<Subject 1> 衣物在冲击点周围翻卷的布料声。
反应：踉跄的脚步拖地声，<Subject 1> 膝盖弯曲卸力时关节的轻微响动。
恢复：两个人的呼吸声重新进入前景。
```

##### 第 6 段：non_diegetic_music

```
蓄力阶段低频持续音；接触瞬间完全静音 2 帧；打击停顿期间只有极高频的悬停音；释放时低频回来，但不压过击打声和地面碾碎声本身。
```


#### 三、徒手连续组合（拳—拳—踢）的写法变体

如果用户要的不是单次重击，而是**2—4 次快速攻防的连续组合**，不要重复完整六拍。改用**四拍连续**：**接触 → 释放/反应合并 → 再蓄力 → 下一次接触**。

关键约束：**每一次接触的“形变点”必须变化**，不能三次都打同一个位置。H3 对“同一位置连续击打”的阅读能力很弱，会退化成“手在对方身上抖动”。正确的写法是：

```
第一次接触：拳面压入腹部，躯干前折。
再蓄力：前脚碾地，髋部反向旋转。
第二次接触：左拳压入右侧肋部，躯干向另一侧侧弯。
再蓄力：承重脚切换，右腿抬起。
第三次接触：脚背抽入大腿外侧，腿部肌肉压缩后回弹，支撑腿弯曲。
```

**第一个有效动作必须在 0.15 秒内出现**（极速版）或 0.3 秒内（标准版）；纯恢复动作不超过 0.3 秒（极速版）或 0.7 秒（标准版）。


#### 四、徒手篇锚定禁入清单（在兵器篇基础上追加）

1. **接触帧是否写了“刃身咬合”或“兵器碰撞”**？徒手必须写**身体形变**（凹陷/折叠/扭转），不能借用兵器篇的接触词汇。
2. **重量传递链是否至少出现了“蹬地”和“髋部旋转”中的一项**？只写“出拳”不合格。
3. **接触和位移的顺序是否被颠倒**？必须先写**局部形变**，再写**整体位移**。先“打飞”再“凹陷”是错的。
4. **轴线是否用“胸口朝向 + 承重脚位置”持续标识**？徒手没有刃光，只写“180°轴线锁定”不够。
5. **打击停顿期间拳面/膝盖/脚背是否仍然压在对方身体上**？如果停顿期间双方分开了，那是恢复拍，不是 hit stop。
6. **是否在徒手打斗中默认写了光效/能量波/气场**？徒手篇的 light/particles 是最后选项，air 和 matter 优先。
7. **连续组合中每一次接触的形变点是否变化**？同一位置连续击打会让 H3 退化成抖动。


**下一篇你可以选：法术、场景、人物，或者继续展开徒手内部的其他子类（以小打大、地面缠斗、多人围攻中的徒手）。** 告诉我优先做哪个。

**第三篇：剑（刀/剑/刺剑，硬质单刃或双刃兵器）**

剑与徒手的根本区别：徒手靠**身体形变**注册接触，剑靠**刃筋（blade edge alignment）与剑尖指向**注册接触。剑与刀剑对砍的根本区别：刀剑对砍的“接触”是刃与刃的咬合，而剑斗的核心不是“砍中”，是**在距离（maai）边缘用剑尖控制对方剑身的中线，迫使对方的刃筋偏移**。H3 生成剑斗最常翻的车不是“不够快”，是**剑身发软、手抓刃口、交剑时两人各自举剑摆姿势而没有杠杆关系**。

---

#### 一、剑术语库

##### 1.1 剑斗的六拍改写（与兵器篇/徒手篇的差异）

剑斗保留六拍时间骨架，但每一拍的**画面任务**必须从“刃身咬合”或“身体形变”替换为**剑尖指向与刃筋控制**。

| 拍 | 剑斗专项画面任务 | 关键短语（英文可直接入提示词） | 禁入 |
|---|---|---|---|
| **蓄力** | 剑尖**稳定指向对方中线或前手**，重心沉入后腿，**剑身不晃**；前脚掌碾地，**suriashi 滑步**进入距离 | `the tip holds steady on the center line`；`suriashi into measure`；`the blade does not waver` | 不写“高举过头蓄力”作为默认起手（除非是上段构）；高举会让剑尖离开中线，H3 容易把剑生成成“举着不动的道具” |
| **接触** | **刃筋与对方剑身相抵**，不是刃砍身体；接触点是**剑身中段或剑尖前三分之一**；画面白闪仍然保留，但焦点是**两把剑的几何关系** | `edge-to-edge contact at the middle third`；`the blades meet, steel on steel` | 不写“砍中身体”作为接触帧；剑斗的接触首先是**剑对剑**，身体命中是后续拍的事 |
| **打击停顿** | 两把剑**保持咬合**，双方**肩线压低**，**手肘不锁死**；悬停的是**火花/钢屑/被挤出的空气**；双方的**剑尖仍然指向对方身体**，哪怕剑身正在相抵 | `shoulders close, guards locked`；`each testing leverage`；`steel sliding` | 交剑时**不能写“两人分开对峙”**；交剑的本质是**杠杆争夺**，分开就没有杠杆了 |
| **释放** | **一方拨开/压偏对方的剑身**（harai / beat aside），或者**交剑后撤步拉开距离**；不是“爆炸”，是**剑身几何关系的变化** | `harai — beating the opposing blade off-line`；`the bind breaks as one blade slides free` | 释放阶段**不叠加第二个冲击**；剑斗的“释放”是**控制权的转移**，不是力场爆发 |
| **反应** | 被拨开的一方**剑尖偏离中线**，**肩线被迫打开**，**前脚被迫撤步或交叉步恢复**；身体**没有飞出去**，是**结构被破坏后重新组织** | `the tip is knocked off the center line`；`the shoulder line opens involuntarily`；`a recovery step, not a stumble` | 不写“被砍飞”；剑斗的受击首先是**结构失衡**，不是位移 |
| **恢复** | 重新**建立剑尖指向**，**suriashi 回到测距**，呼吸可见；**剑身重新稳定** | `the tip reacquires the center line`；`suriashi resets the measure` | 恢复阶段**不能写“站稳后冷笑”**；剑斗的恢复是**几何关系的重建** |

##### 1.2 剑斗核心：中线（center line）与距离（maai）

**这是剑斗篇最不能省略的两件事。** 徒手篇的核心是“重量传递链”，剑斗篇的核心是“**谁在控制中线，谁在控制距离**”。

**中线（center line）** ：双方身体中轴之间的那条假想线。剑斗的每一次有效攻击，都是**剑尖先占据中线**，然后身体跟进。提示词里必须持续写出**剑尖与中线的关系**：

- `the tip occupies the center line`（剑尖占据中线）
- `the tip drifts off the center line`（剑尖偏离中线——这是被压制的信号）
- `the blade reacquires the center line`（剑身重新夺回中线）

**距离（maai）** ：不是“远/近”，是**可操作的三档**——`issoku-itto-no-maai`（一刀一足的距离，双方各进一步即可斩到）、`chika-ma`（近间，交剑/体碰）、`to-ma`（远间，需要两步以上进入）。提示词里写距离，不写“拉开距离”，写**当前处于哪一档，以及是谁在迫使距离变化**。

##### 1.3 剑斗专用步法：suriashi 与 tai-sabaki

剑斗的步法**不是跑步**。`suriashi`（滑步）是**脚掌贴地滑行**，重心不起伏；`tai-sabaki`（体捌き）是**身体绕轴让开对方的剑尖**，不是向后跳。

提示词写法：`advances with suriashi, the rear foot never crosses, the hips do not rise`；`tai-sabaki — the body rotates off the line of the thrust, the feet stay under the center of mass`。

**禁入**：不写“冲刺”“飞奔”“跃起”作为剑斗的默认移动。剑斗的移动是**低、稳、贴地**。只有在明确的“突进/间合を詰める”语境下才写爆发步。

##### 1.4 交剑（bind / tsubazeriai）：杠杆，不是推土机

交剑是剑斗区别于所有其他打斗类型的**标志性状态**。H3 对交剑最常见的错误是生成**两个人各自举着剑、脸对脸站着**，没有杠杆关系。

正确的交剑提示词必须包含**四个可验证的量**：

1. **接触位置**：`the blades cross at the middle third`（两剑在中段交叉），不是剑尖对剑尖，也不是护手对护手。
2. **谁在压谁**：`one fighter drives downward pressure through the bind`（一方通过交剑施加向下的压力），**方向必须明确**——向下压、向侧推、向上挑，三选一。
3. **肩线与肘部**：`shoulders close, elbows do not lock`（肩线收拢，肘部不锁死）。锁死的手肘会让交剑看起来像“推箱子”。
4. **脚下在做什么**：`feet and hips during the bind — stance adjustment, pressure, balance shift`（交剑时脚和髋在调整站姿、施加压力、转移重心），**不要写上半身随机晃动**。

交剑的**释放**不是“推开”，是**一方通过杠杆让另一方的剑尖偏离中线**：`one blade slides free and the tip is beaten off-line`（一方剑身滑脱，剑尖被拨离中线）。`tsubazeriai` 之后可以接 `harai`（拨开）或 `tsuba-zeriai` 后的短刺 `tsuki`。

##### 1.5 剑的物理锁：刃筋、剑身刚性、五指握柄

H3 在剑斗中的**结构性缺陷**是：剑身会发软弯曲、手指会抓在剑刃上、剑柄会悬浮脱手。CROWN 的 LoRA 专门解决这个问题，在提示词层面可以用**正向状态**来约束：

- **刃筋**：`the blade edge stays aligned with the direction of the cut throughout the arc`（刃口在整个弧线中始终与斩击方向对齐）。H3 容易让剑身以平面拍打，而不是刃口切入。
- **剑身刚性**：`the forged-steel blade remains ruler-straight during cuts, thrusts, and edge-to-edge parries`（锻造钢剑身在斩击、刺击和刃对刃格挡中保持笔直）。
- **握柄**：`all five fingers wrap cleanly around the hilt below the crossguard`（五指完整包握护手下方的剑柄），**禁止写“抓住剑刃”或“手在护手附近模糊”**。

这些不是“风格偏好”，是**物理锁**。不写这些，H3 生成的剑斗在接触帧会暴露“橡胶剑”质感。

##### 1.6 剑斗音效的分层

剑斗的音效不能用徒手的“闷响”或兵器的笼统“金属声”。需要三层：

1. **接触/碰撞层**：`a sharp, high-frequency metallic clang on first contact`（首次接触时尖锐的高频金属撞击声），随后是**短促的钢刃摩擦** `steel sliding against steel`。
2. **交剑/持续层**：`a sustained, grinding metallic scrape during the bind, pitch rising as pressure increases`（交剑期间持续的金属刮擦声，压力增大时音调上升）。这是交剑的**声音签名**，不能省略。
3. **释放/空气层**：`the blade cuts through air with a clean whoosh on release`（释放时剑刃划过空气的干净呼啸），以及**撤步时鞋底与地面的摩擦**。

**禁入**：剑斗音效段**不写“爆炸声”“能量嗡鸣”**（除非是明确的奇幻能量剑）。钢对钢的声音是**高频、干、短**，不是低频轰鸣。


#### 二、六段式模板：剑斗·交剑夺取中线（可直接粘贴）

以下以“防守方在交剑中压偏进攻方的剑身，夺回中线并反击”为例。替换 `<Subject>`、剑的形制和具体招式即可复用。

##### 第 1 段：subject_definitions

```
<Subject 1>：防守方。点名：脸型、发型、服装层次、剑的形制（刃长/护手/柄头）、一件不可变配饰。
<Subject 2>：进攻方。点名：体型、剑的形制、一件不可变标记（刃光颜色/护手纹样/缠柄颜色）。
<Picture 1>：仅作为 <Subject 1> 的身份锚点，不提供动作、光照或构图参考。
```

##### 第 2 段：summary

```
一次由 <Subject 2> 发起的先手斩击，<Subject 1> 以 uke-nagashi 承接并进入 tsubazeriai 交剑；在交剑中 <Subject 1> 通过向下压剑偏转 <Subject 2> 的刃筋，夺回中线，以 harai 拨开后的短刺结束。
```

##### 第 3 段：retention_analysis

```
<Subject 1>（appears in [Shot 1]）：fully_preserved — 保留同一张脸、同一发型、同一服装层次、同一剑的形制（刃长、护手、柄头）与同一配饰。禁止迁移 <Picture 1> 的光照方向与背景。
<Subject 2>：partially_preserved — 保留体型与剑的形制，但禁止迁移参考图中的站姿。
镜头节奏：weak_reference — 仅借参考的压迫感与机位高度，不复制其切点与构图。
```

##### 第 4 段：detailed_description

**单次交剑保持一条镜头，轴线不跳。轴线标记用剑尖指向与剑身反光持续标识：进攻方的剑尖始终指向画面右侧的中线，防守方的剑尖始终指向画面左侧的中线。**

```
[Shot 1｜中近景｜侧面低机位｜进攻方剑尖指向画面右侧中线，防守方剑尖指向画面左侧中线｜两把剑的刃口反光分别标识屏幕侧]

Beat 1 · 蓄力（≥ 接触的 5 倍）
<Subject 2> 以 suriashi 滑步进入一刀一足的距离，后脚不交叉，髋部不起伏。剑尖稳定指向 <Subject 1> 的前手中线，剑身不晃。五指完整包握护手下方的剑柄。

Beat 2 · 接触（约 5%）
<Subject 2> 以 yokomen-giri 从右上向左下斩出，刃筋与斩击方向对齐。<Subject 1> 以 uke-nagashi 承接，两把剑在中段刃对刃接触，钢对钢。画面过曝为纯白，持续 2 帧。

Beat 3 · 打击停顿（约 15%）
两把剑保持咬合，进入 tsubazeriai。双方肩线收拢，肘部不锁死。剑尖仍然指向对方身体，没有分开。火花与钢屑悬停在接触点周围。脚下在调整站姿，压力可见。

Beat 4 · 释放（约 25%）
<Subject 1> 通过交剑向下施加压力，<Subject 2> 的剑身被压偏，刃筋偏离中线。<Subject 1> 的剑尖重新占据中线。接触点钢刃摩擦，发出持续的高频刮擦声。只保留这一个控制权转移，不叠加第二个冲击。

Beat 5 · 反应（约 15%）
<Subject 2> 的剑尖被拨离中线，肩线被迫打开。前脚被迫撤半步以恢复结构，但不是踉跄——是 tai-sabaki 体捌き的恢复步。剑身重新稳定，但中线已经丢失。

Beat 6 · 恢复（约 5%）
<Subject 1> 以 harai 拨开 <Subject 2> 的剑身，剑尖保持指向 <Subject 2> 的中线。<Subject 2> 的剑身回到 gedan 低架，以 suriashi 重置距离。呼吸可见。
```

##### 第 5 段：overall_soundscape

```
蓄力：suriashi 滑步时脚掌贴地滑行的低摩擦声，剑身在空气中保持稳定的轻微气声，呼吸从鼻腔短促呼出。
接触：一声尖锐、高频的金属撞击（steel on steel），被白闪切断。
打击停顿：交剑期间持续的金属刮擦声，压力增大时音调上升；火花悬停的细微嘶声。
释放：剑身滑脱时一声较长的钢刃摩擦，音调随压力释放而下降。
反应：撤步时鞋底与地面的短促摩擦，剑身重新稳定时的轻微金属颤音。
恢复：呼吸声重新进入前景，滑步声回到低间。
```

##### 第 6 段：non_diegetic_music

```
蓄力阶段低频持续音；接触瞬间完全静音 2 帧；交剑期间只有极高频的悬停音，不压过金属刮擦；释放时低频回来，但不覆盖钢刃摩擦的尾音。
```


#### 三、剑斗连续交锋（2—4 次攻防）的写法变体

如果用户要的不是单次交剑，而是连续交锋，不要重复完整六拍。改用**四拍连续**，但剑斗的四拍有一条特殊规则：**每一次接触的“剑尖与中线的关系”必须变化**，不能两次都在同一个位置交剑。

```
第一次接触：uke-nagashi 承接，交剑，防守方压偏，夺回中线。
再蓄力：双方以 suriashi 调整 maai，进攻方回到远间。
第二次接触：进攻方以 tsuki 短刺突进，防守方以 harai 拨开，剑尖再次偏离。
再蓄力：防守方前进一步，进入近间。
第三次接触：防守方以 kesa-giri 袈裟斩反击，进攻方以 tsubazeriai 重新咬合。
```

**剑斗连续交锋的硬约束**：`maai` 必须在每一轮之间**可见地变化**。如果距离不变，H3 会把连续交锋生成成“原地重复挥剑”。每一次“再蓄力”都要写**是谁在迫使距离变化、从哪一档到哪一档**。


#### 四、剑斗篇锚定禁入清单（在通用清单基础上追加）

1. **接触帧是否写成了“砍中身体”而不是“剑对剑”**？剑斗的接触首先是**刃与刃**，身体命中是后续拍的事。除非是明确的“命中”终结拍，否则接触帧必须是 steel-on-steel。
2. **交剑时是否只有“两剑相抵”而没有杠杆关系**？必须写出**谁在压谁、向哪个方向压、脚下在做什么**。只写“blades locked”会让 H3 生成两个举剑站着的人。
3. **剑尖是否在每一拍都可见地指向中线或偏离中线**？剑斗的轴线标记不是刃光，是**剑尖指向**。没有持续的中线关系，H3 会丢失空间逻辑。
4. **是否写了“五指包握护手下方的剑柄”**？不写这条，H3 有概率让手指抓在剑刃上或让剑柄悬浮。
5. **是否写了“剑身在斩击/刺击/格挡中保持笔直”**？不写这条，剑斗的剑会发软弯曲，接触帧看起来像橡胶。
6. **步法是否写成了“冲刺/飞奔/跳跃”**？剑斗的默认移动是 **suriashi 滑步**——脚贴地、重心不起伏、后脚不交叉。除非明确是突进，否则不写爆发跑。
7. **音效是否只有“叮当”而没有交剑的持续刮擦**？交剑的声音签名是**持续的高频金属摩擦**，不是单次碰撞。缺少这一层，交剑在声音上是“空的”。
8. **连续交锋中 maai 是否在每一轮之间发生了变化**？距离不变，H3 会退化成原地重复。


**下一篇你可以选：法术、场景、人物，或者继续展开剑斗内部的其他子类（刺剑/rapier、双剑/双刀、居合/拔刀、剑盾）。** 告诉我优先做哪个。

**第四篇：Boss 战（体型差 + 阶段转换）**

Boss 战不是“更强的小怪”。小怪战的核心是**命中与闪避**，Boss 战的核心是**惯性与窗口**。Boss 的每一击都有更长的前摇、更大的收招硬直，英雄的每一次有效行动都发生在**Boss 自己制造的硬直窗口**里。如果提示词把 Boss 写成“动作更快的人形敌人”，H3 会把体型差直接抹平，生成一个穿着巨大盔甲的正常人。

Boss 战的第二个核心是**阶段转换**。H3 没有独立的“阶段字段”，阶段必须被写成**画面内可验证的状态变化**：护甲开裂后露出弱点、攻击模式从单次重击变为连续两次、场地的一部分在阶段转换时被破坏并改变可用空间。


#### 一、Boss 战术语库

##### 1.1 体型差的物理锁：惯性，不是“巨大”

Boss 的体型感不来自“4 到 5 米高”这一句描述，而来自**每一击之后 Boss 自己无法立刻停下**。H3 的巨物示例反复出现同一个词：`heavy inertia`——Boss 挥出巨斧后，因为惯性，必须先 `plants a foot` 才能发起第二击。这个“必须先用一脚刹车”的瞬间，就是英雄的窗口。

**IInertia｜惯性**：Boss 的质量在攻击后继续带着它向前/向侧移动，Boss 必须主动制动。提示词写法：`the boss’s mass carries it forward past the strike, one foot slams down to arrest the momentum`。**禁入**：不写“Boss 迅速转身继续攻击”。Boss 的“迅速”是相对于它自己的质量而言的，不是相对于英雄。

**Telegraph window｜前摇窗口**：Boss 的重击在发生前必须有一个**可被肉眼注册的预备动作**。gd-level-design 的三阶段框架明确要求 Phase 1 的 telegraph 必须“obvious”，Phase 3 才收窄为“subtle cues”。提示词写法：`the axe rises overhead and hangs for a beat before the downward arc begins`。

**Punish window｜惩罚窗口**：Boss 攻击落空或命中环境后，收招阶段的**固定时长硬直**。这是英雄唯一能安全输出的时间。提示词必须写出**窗口从哪一刻开始、到哪一刻关闭**：`the axe buries into the ground; the boss is stuck for two full beats pulling it free`。

**Scale feedback｜尺度反馈**：Boss 的每一步、每一击都在**改变英雄脚下的地面**。英雄的闪避不是“跳开”，是**被 Boss 攻击产生的碎片和冲击推着走**。matter 通道优先于一切光效：`the ground cracks outward from the axe’s impact point, the hero is forced to sidestep the spreading fracture`。


##### 1.2 三阶段的结构：每一阶段只完成一件事

gd-level-design 给出的三阶段框架是 Boss 战提示词的默认骨架，但 H3 的单条提示词通常只承载**一个阶段切片**。如果一条提示词要跨越阶段，必须用**可验证的触发事件**作为分界，不能只写“变得更愤怒”。

| 阶段 | 功能 | H3 提示词必须写出的可验证事件 | 禁入 |
|---|---|---|---|
| **Phase 1｜教学** | 让观众看清 Boss 的攻击模式 | **同一个 telegraph 出现两次**，第一次落空，第二次被英雄以同一方式闪避 | 不在 Phase 1 写“狂暴”“全力” |
| **Phase 2｜新机制** | 引入一个之前不存在的行为 | **可验证的物理变化**：护甲开裂、武器折断后换招、场地边缘塌陷、召唤物出现 | 不写“Boss 变得更认真了” |
| **Phase 3｜狂暴** | 组合已有机制，压缩窗口 | **窗口时长缩短 + 攻击频率上升 + 场地规则改变**，三选二 | 不写“Boss 失去理智”——H3 会把“失去理智”读成随机运动 |

script-to-shot-engine 的规则更严格：**每个阶段至少改变 Boss 行为、场地规则或弱点窗口中的一项**，且**一条 Clip 只完成一个阶段目标**（观察招式、逼出弱点、避开范围攻击、利用场地、完成反击）。这意味着 15 秒的 Boss 战提示词通常应该聚焦于**一个阶段内的一个目标**，而不是“从 Phase 1 打到 Phase 3”。


##### 1.3 Boss 的锚定：身份锁与状态锁分开

Boss 的锚定比普通角色多一层。普通角色只需要 `fully_preserved` 锁脸和服装；Boss 需要同时锁**身份**和**阶段状态**。

**身份锁**：`<Subject 1>`（Boss 的本体）→ `fully_preserved`，点名脸/头部结构、体型轮廓、**不可变的标志性特征**（独眼、肩甲形制、武器形制）。这些在整个 Boss 战中不能变。

**状态锁**：`<Subject 1>` 的**阶段状态** → 用 `partially_preserved` 或 `attribute_transfer`，并**明确写出“允许变化的是什么、禁止变化的是什么”**。例如 Phase 2 的护甲开裂：`partially_preserved — the shoulder plate may crack and hang loose, but the head, eye, and axe remain unchanged`。

**场地锁**：Boss 战的场地是**会被阶段转换改变的**。如果场地在 Phase 2 塌陷，那么 Phase 2 的 `<Picture 1>`（如果提供了场地参考）的 retention 必须从 `fully_preserved` 降为 `weak_reference`，否则 H3 会拒绝让场地发生结构变化。

**禁入**：不写“Boss 参考图的风格/氛围不要带进来”。Boss 的压迫感往往恰好来自参考图的氛围，正确的做法是把参考图的**构图和光照**设为 `weak_reference`，只借氛围，不复制机位。


##### 1.4 Boss 战的镜头语法：低机位 + 尺度参照

Boss 战不能沿用普通打斗的机位逻辑。普通打斗的“中近景”在 Boss 战中会让 Boss 失去体型感。默认机位是**低机位、仰拍、把英雄放在画面下三分之一**，让 Boss 的肩线和武器从画面上方压入。

**尺度参照物**是必须被写进提示词的第三个对象：英雄的身体、地面上的矿车、门框、石柱。没有参照物，H3 会把 Boss 生成成“正常大小但离镜头很近”。提示词写法：`the overturned mine cart reaches only to the boss’s knee`。

Boss 战允许**一条提示词内保持单镜头**，但如果要表现阶段转换，**阶段转换点必须是切镜点**。阶段转换不是在一镜内渐变完成的，而是一个**硬切到新状态**——Boss 的新形态、新场地损伤、新武器位置在同一帧内全部到位。


#### 二、六段式模板：Boss 战 · Phase 1 教学切片（可直接粘贴）

以下以“英雄在矿坑中面对 4—5 米高的独眼重装 Boss，Phase 1：看清横斩，闪避，Boss 因惯性刹车”为例。骨架来自 minimaxh3.studio 的巨物 Boss 示例，按六段式重新组织。

##### 第 1 段：subject_definitions

```
<Subject 1>：Boss。点名：4—5 米高，独眼位于面部中央，灰粉色粗糙皮肤，一侧巨大肩甲，厚重双腿，双手持巨斧。不可变特征：独眼、肩甲形制、巨斧形制。
<Subject 2>：英雄。点名：体型（远小于 Boss）、服装层次、手部状态、一件不可变标记。
<Picture 1>：仅作为 <Subject 1> 的身份与体型锚点，不提供动作、光照或构图参考。
尺度参照物：画面中必须可见一辆翻倒的矿车，其高度只到 Boss 膝盖。
```

##### 第 2 段：summary

```
Phase 1 教学切片。Boss 以横斩发起第一次重击，英雄在最后一刻侧闪；Boss 的巨斧带着惯性继续向前，Boss 必须踏出一脚才能制动。这一脚刹车是本次交锋的唯一窗口。
```

##### 第 3 段：retention_analysis

```
<Subject 1>（appears in [Shot 1]）：fully_preserved — 保留独眼、灰粉色皮肤、一侧巨大肩甲、厚重双腿与巨斧形制。禁止迁移 <Picture 1> 的光照方向与背景构图。
<Subject 2>：partially_preserved — 保留体型与手部状态，但禁止迁移参考图中的站姿。
场地：weak_reference — 仅借矿坑的冷灰色调与潮湿泥地氛围，不复制参考图的空间布局；矿车作为尺度参照物必须出现在画面中。
```

##### 第 4 段：detailed_description

**单镜头。低机位，仰拍，英雄在画面下三分之一，Boss 从画面上方压入。**

```
[Shot 1｜低机位仰拍｜英雄在画面下三分之一｜Boss 的肩线与巨斧从画面上方压入｜翻倒矿车高度只到 Boss 膝盖]

Phase 1 · 教学窗口
Boss 的巨斧从右侧水平抬起，斧刃在横斩开始前有一个可被注册的短暂悬停。英雄的重心沉入前脚，眼睛盯着斧刃而不是 Boss 的身体。

Boss 的横斩启动。巨斧以沉重、不可逆的弧线扫过前景。英雄在斧刃进入有效距离的最后一刻侧闪，身体压低，斧刃擦过英雄的衣料，衣料被风压压平贴在身上。

巨斧没有在英雄身后停下。Boss 的质量带着它继续向前旋转，斧刃砍入地面和矿车轨道，泥土、火花和金属碎片向外爆开。

Boss 必须踏出一脚才能制动。那只脚砸入地面，膝盖弯曲，整个上半身因惯性前倾，巨斧卡在轨道之间——这是英雄唯一的窗口。英雄没有攻击，只是在窗口内重新站起，呼吸可见。

这个窗口在 Boss 拔出巨斧之前关闭。
```

##### 第 5 段：overall_soundscape

```
Boss 抬斧：厚重金属与皮革绑带摩擦的低频声响，Boss 的呼吸像风箱一样沉重。
横斩：斧刃切开空气的低沉呼啸，比普通兵器更低、更慢。
闪避：英雄的鞋底在湿泥上短促滑擦。
斧刃砍入地面：一声沉闷的撞击，随后是金属轨道被劈裂的脆响，碎片落地的声音滞后于视觉。
Boss 刹车：一只巨大的脚砸入地面的闷响，泥土被挤出的声音。
窗口：Boss 的呼吸从风箱声变为短促的、被卡住的吐气，巨斧在轨道之间被撬动的金属摩擦声。
```

##### 第 6 段：non_diegetic_music

```
Boss 抬斧时低频持续音缓慢上升；横斩启动时低频到达峰值但不覆盖斧刃的呼啸；斧刃砍入地面时音乐完全静音一拍，让撞击和碎片声独自存在；Boss 刹车时低频回落，窗口期间只有极稀疏的悬停音，不建立旋律。
```


#### 三、阶段转换的写法：Phase 1 → Phase 2 的切镜点

如果要在一条提示词内完成阶段转换，**阶段转换点必须是硬切**。不要在一镜内渐变。

```
[Shot 1] Phase 1 教学：Boss 横斩，英雄闪避，Boss 刹车，窗口关闭。
—— 硬切 ——
[Shot 2] Phase 2 新机制：同一只巨斧的刃口出现一道可见的缺口；Boss 没有再次横斩，而是把断斧向英雄掷出。场地边缘的矿架在切镜后的第一帧已经倒塌，英雄的可用空间比 Shot 1 更窄。
```

**阶段转换的可验证事件**（每条提示词至少写出一项）：
- 武器形制改变（断裂、脱手、更换握法）
- 护甲状态改变（肩甲脱落、独眼暴露）
- 场地可用面积改变（边缘塌陷、通道被封）
- 攻击模式改变（单次重击 → 两次连续重击；横斩 → 掷斧）

**禁入**：不写“Boss 进入第二阶段，变得更强”。H3 无法从“更强”推导出任何画面。必须写**什么物理上变了**。


#### 四、Boss 战篇锚定禁入清单（在通用清单基础上追加）

1. **Boss 的体型是否只靠“巨大/几米高”来写，而没有“惯性刹车”或“脚下地面反馈”**？没有惯性，H3 会把 Boss 生成成放大版正常人。
2. **每一击之后是否写出了 Boss 自己被迫制动的瞬间**？Boss 的“强”必须通过“它也要花代价停下”来证明。没有刹车，就没有窗口。
3. **阶段转换是否被写成了“更愤怒/更强”而不是可验证的物理事件**？只写情绪，H3 生成不出阶段变化。
4. **阶段转换点是否在一镜内渐变，而不是硬切**？Boss 的阶段变化是**状态跳变**，不是速度渐变。
5. **场地参考是否被锁死为 `fully_preserved`，导致 H3 拒绝让场地在阶段转换中变化**？场地在 Boss 战中本来就该变；需要变化的场地应设为 `weak_reference` 或 `partially_preserved`。
6. **是否缺少尺度参照物**？至少写一个画面内可见的物体（矿车、门框、石柱、英雄的身体比例），让 Boss 的体型有可对比的锚。
7. **Boss 的锚定是否只锁了身份、没有锁阶段状态**？Phase 2 的护甲开裂如果不在 `retention_analysis` 里显式声明为“允许变化”，H3 会拒绝让护甲变化。
8. **一条提示词是否试图从 Phase 1 打到 Phase 3**？15 秒内跨越三个阶段会让每个阶段都失去可读性。默认聚焦**一个阶段切片**；需要跨阶段时，用硬切，且最多跨一个边界。


**下一篇你可以选：法术、场景、人物，或者继续展开 Boss 战内部的其他子类（巨物 Boss 的攀爬/弱点打击、多阶段人形 Boss 的读招与弹反、群体 Boss 的仇恨切换）。** 告诉我优先做哪个。

**第五篇：法术（对轰 / 法阵结印 / 召唤与变身）**

法术与打斗的根本区别：打斗的因果链终点是**身体或兵器的接触**，法术的因果链终点是**能量对环境或身体的可验证反作用**。H3 生成法术最常见的翻车不是“不够亮”，而是**光效悬浮、没有来源、没有路径、没有反作用**——一团发光的东西凭空出现，既不知道从哪来，也不推动任何东西，角色站在原地被自己的法术照亮，像在拍一张发光海报。

法术提示词的第一原则：**先写能量的来源与路径，再写它的外观。** 来源是手、法器、地面法阵还是天空；路径是从施法者到目标的一条可追踪的线；反作用是**环境被推动了什么、施法者自己的身体被反作用力推成了什么状态**。光效是结果，不是原因。


#### 一、法术术语库

##### 1.1 法术的三种子类型（不要混写）

H3 对法术的阅读能力高度依赖于**子类型是否被明确区分**。三种子类型在提示词中的结构完全不同：

| 子类型 | 核心因果 | 关键约束 | 典型翻车 |
|---|---|---|---|
| **对轰（energy clash）** | 两股能量沿**同一条碰撞轴线**相向推进，在中间点相遇 | 必须写清**两侧的蓄力状态、轴线方向、碰撞点的位置、冲击波从碰撞点向外的传播方向** | 两团光在画面里各自膨胀，没有“相向”关系 |
| **法阵 / 结印（ritual / seal）** | 能量从**固定几何结构**中被依次激活，按顺序点亮或展开 | 必须写清**法阵的几何形状、符文点亮的顺序、能量从法阵向身体或天空的传导路径** | 法阵像一张贴图平铺在地上，符文随机闪烁，没有顺序 |
| **召唤 / 变身（summon / transformation）** | 能量**凝聚成一个有边界的新实体或新形态**，原身体与新形态之间必须有可见的过渡 | 必须写清**凝聚的起点、轮廓被勾勒的顺序、过渡期间原身体的状态** | 新形态直接出现，旧形态消失，两者之间没有任何过渡帧 |

**禁入**：一条提示词内不要同时完成“对轰”和“召唤”。对轰的终点是碰撞，召唤的终点是实体成形，两者的时间结构互相冲突。


##### 1.2 对轰专用术语：碰撞轴线（collision axis）

对轰的核心不是“两股能量好亮”，是**一条被双方共同锁定的空间轴线**。提示词必须在第一拍就建立这条轴线，并在后续每一拍中持续标识它。

**Collision axis｜碰撞轴线**：从施法者 A 的手/法器出发，穿过双方之间的中点，延伸到施法者 B 的身体或法器的一条直线。提示词写法：`the collision axis runs from Subject A's right palm through the midpoint to Subject B's chest`。

**Opposed charge states｜对向蓄力态**：两侧的蓄力必须**在外观上可区分**，不能都是“发光”。可区分的维度：颜色温度（冷/暖）、几何形态（射线/球体/螺旋）、运动方式（旋转/脉动/静止压缩）、来源位置（掌心/指尖/地面/天空）。T8mars 的硬性要求是 `two distinct opposed charge states across the established collision axis`——如果两侧的蓄力看起来一样，对轰在视觉上就退化成“一团光在中间爆炸”。

**Midpoint｜碰撞中点**：能量相遇的精确位置。提示词必须写出**中点落在空间的哪个可验证坐标上**：`the two energies meet at a point directly above the broken bridge's midpoint`。没有中点，两股能量会在画面里各自飘移。

**Radial propagation｜径向传播**：冲击波从碰撞中点**向外**传播，方向必须与轴线垂直或呈固定夹角。禁入：不写“冲击波向四面八方扩散”——“四面八方”会让 H3 生成一个均匀的球，而不是从碰撞点被挤出的环形波前。正确的写法是 `the shockwave expands outward in a ring perpendicular to the collision axis`。

**Sustained stalemate｜僵持态**：对轰不是一碰就炸。中间必须有一个**双方持续注入能量、碰撞点位置不变、但周围环境被持续破坏**的阶段。这个阶段的环境反馈优先写 **matter**：地面从碰撞点下方开始龟裂、碎石受引力影响向上漂浮、两侧的物体被径向风压向外推。


##### 1.3 法阵 / 结印专用术语：激活顺序与传导路径

法阵和结印的核心不是“图案好看”，是**能量按顺序经过一条可追踪的路径**。H3 对“同时亮起”的法阵阅读能力很弱，会把所有符文糊成一片；按顺序点亮的法阵才能被注册为一个**事件**。

**Activation sequence｜激活顺序**：符文/阵环不是同时亮的。提示词必须写出**谁先亮、沿什么方向传、谁最后亮**。可用的顺序模式：从中心向外环、沿圆周顺时针/逆时针、从指尖到全身、从地面向天空。示例：`the inner ring ignites first, then the light travels outward ring by ring, the outermost ring ignites last`。

**Conduction path｜传导路径**：结印的法术必须写清**能量从手到身体到环境的传导链**。`the light travels from the fingertips up the forearm, across the chest, and down into the ground`。H3 在缺少传导路径时，会把光效“贴”在角色周围，而不是从角色身上**发出**。

**Seal geometry｜印的几何**：结印的手势必须有**可读的几何关系**，不写“复杂的手印”。写法：`the index and middle fingers extended and pressed together, the thumbs crossed over the folded ring and little fingers`。日文法术提示词中的一个关键约束是 `掌、手首、肘、肩の接続を読ませ、リングで腕全体を隠さない`——手臂的连接必须可读，光环不能遮住整条手臂。

**Persistent mark｜持续标记**：法阵或道纹在激活后**不会立刻消失**，而是**留在身体或地面上持续发光**，并在后续拍中作为能量来源被反复引用。`faint golden script remains on the skin after the seal is released`。没有持续标记，法阵在下一拍就会“忘记自己存在过”。


##### 1.4 粒子约束：粒子必须被“什么”约束

H3 的粒子系统如果只写“大量粒子”，会生成一层均匀的噪点。粒子必须被**至少一个约束条件**绑定：

| 约束类型 | 写法 | 禁入 |
|---|---|---|
| **边界约束** | `particles are confined within the circular seal, none escape beyond its edge` | 不写“粒子向四周扩散”却不写边界 |
| **路径约束** | `particles spiral inward along the ring's circumference before converging at the center` | 不写“粒子随机飞舞” |
| **触发约束** | `particles only appear at the point of contact, not along the beam's entire length` | 不写“全程都有粒子” |
| **密度梯度** | `particles are dense at the core and sparse at the outer edge, with a clear density falloff` | 不写“均匀的粒子云” |

**粒子的消散方向也必须被写出**：`particles rise and dissipate upward after the seal breaks`，而不是“粒子慢慢消失”。消散方向决定了粒子在最后一帧的可见行为。


##### 1.5 法术的反作用（recoil）：施法者自己也会被推动

这是法术篇**最容易被省略、也最能让法术“有重量”** 的一项。打斗中受力的是对手；法术中，**施法者在释放能量的同时承受反作用力**。日文法术提示词明确要求 `反動は手首、肩、腰、支持脚へ連続して返り`——反作用力从手腕依次传到肩、腰、支撑脚。

**Recoil chain｜反作用链**：`the recoil travels from the palm back through the wrist, shoulder, and hip, and the rear foot is pushed half a step backward`。施法者**不能**在释放法术时站得笔直。反作用链是法术“有力量”的最直接证据。

**Brace state｜支撑态**：释放前施法者的站姿必须写出**哪个脚是支撑脚、重心在哪**：`the rear leg is planted, the front leg is light, the weight is on the back foot before release`。没有支撑态，反作用会让施法者看起来像被自己的法术“推飞”。


##### 1.6 法术的环境反作用：matter 优先于 light

与打斗篇一致，法术的力场通道优先级是 **matter > air > light > particles**。但法术篇的 matter 有一个特殊写法：**环境的损伤必须从碰撞点或法阵边缘开始，并按可预测的方向累积**。

- 对轰：`the ground beneath the collision midpoint fractures first, the cracks spread outward in the same direction as the radial shockwave`。
- 法阵：`the stone floor inside the seal's boundary begins to glow and melt, the melting front follows the activation sequence`。
- 召唤：`the air around the forming entity condenses into visible vapor, the condensation boundary matches the entity's silhouette`。

**禁入**：不写“天地变色”“山崩地裂”作为默认环境反应。法术的环境反作用必须是**从某个精确起点开始、沿某个方向累积、有可见边界**的局部事件。


#### 二、六段式模板：对轰 · 僵持→径向释放（可直接粘贴）

以下以“双方法术对轰，中间经历僵持，最终一方压过另一方，冲击波从碰撞中点径向释放”为例。骨架整合 T8mars 的 collision axis 要求和 minimaxh3.studio 的环形冲击波写法。

##### 第 1 段：subject_definitions

```
<Subject 1>：左方法师。点名：脸型、发型、服装层次、施法肢体（右掌/法器）、一件不可变标记。
<Subject 2>：右方法师。点名：体型、施法肢体/法器、一件不可变标记（能量颜色/纹样）。
<Collision axis>：从 <Subject 1> 的右掌出发，穿过双方之间的中点，延伸到 <Subject 2> 的胸口。
<Picture 1>：仅作为 <Subject 1> 的身份锚点，不提供动作、光照或构图参考。
```

##### 第 2 段：summary

```
一次对向法术碰撞。<Subject 1> 从右掌释放冷色射线，<Subject 2> 从胸口释放暖色球体能量；两股能量沿碰撞轴线相向推进，在双方中点相遇并进入僵持，随后 <Subject 1> 的能量压过中点，冲击波从碰撞点沿垂直于轴线的方向径向释放。
```

##### 第 3 段：retention_analysis

```
<Subject 1>（appears in [Shot 1]）：fully_preserved — 保留同一张脸、同一发型、同一服装层次与同一施法肢体。禁止迁移 <Picture 1> 的光照方向与背景。
<Subject 2>：partially_preserved — 保留体型与能量颜色，但禁止迁移参考图中的站姿。
能量形态：weak_reference — 仅借参考的冷暖对立色温关系，不复制其具体光效纹理。
```

##### 第 4 段：detailed_description

**单镜头。碰撞轴线在画面中始终可读：左方能量从左向右推进，右方能量从右向左推进，中点位于画面中央偏上。**

```
[Shot 1｜中全景｜侧面机位｜碰撞轴线从画面左侧延伸至右侧，中点位于画面中央偏上]

Beat 1 · 对向蓄力（两侧状态必须可区分）
<Subject 1> 的右掌前方形成一层紧密压缩的冷色同心环，环数少、边缘锐利、旋转速度慢。
<Subject 2> 的胸口前方凝聚一个暖色球体，表面呈脉动状，体积持续膨胀但不旋转。
两侧的蓄力在外观上不共享任何几何特征。支撑脚固定：<Subject 1> 重心在后脚，<Subject 2> 重心在前脚。

Beat 2 · 推进与相遇
冷色射线从 <Subject 1> 右掌射出，沿碰撞轴线向右推进；暖色球体从 <Subject 2> 胸口向左推进。两股能量在画面中央偏上的中点相遇。接触点出现一个可见的压缩边界，而不是爆炸。

Beat 3 · 僵持（matter 优先）
碰撞中点位置不变。地面从中点正下方开始龟裂，裂纹沿径向向外扩展，碎石受引力影响向上漂浮。两侧的衣袍和头发被径向风压向外推。双方的手臂保持连接可读，光环不遮挡肩、肘、腕的线条。施法者的反作用力可见：<Subject 1> 的后脚被推得向后滑了半步。

Beat 4 · 径向释放
<Subject 1> 的能量压过中点，<Subject 2> 的能量被压缩回自身一侧。冲击波从碰撞中点沿垂直于碰撞轴线的方向向外释放，形成一个清晰的环形波前。波前扫过的地面上，碎片被向外推倒。只保留这一个径向释放，不叠加第二个球形爆炸。

Beat 5 · 反应
<Subject 2> 的能量在自身一侧溃散，反作用力沿手腕、肩、腰传到支撑脚，<Subject 2> 被推得向后踉跄一步。衣袍和头发滞后于身体向后甩。施法手臂被反作用弹开，但手臂的连接仍然可读。

Beat 6 · 恢复
两股能量消散。碰撞中点下方的地面留下放射状裂纹和熔痕。<Subject 1> 的右掌收回，后脚回到承重位置，呼吸可见。<Subject 2> 重新建立支撑态，能量残余在指尖短暂明灭后消失。
```

##### 第 5 段：overall_soundscape

```
蓄力：冷色能量发出稳定、高频的嗡鸣，暖色能量发出低频脉动，两种声音在音高上可区分。
推进与相遇：两股能量接近时，声音向中间挤压，高频和低频各自被压缩，相遇瞬间出现一个短促的静音缺口。
僵持：持续的金属刮擦式高频声与低频地震式闷响同时存在，地面龟裂的脆响从下方传来。
径向释放：低频冲击波先于视觉波前到达，随后是环形波前扫过地面的宽频呼啸。
反应：施法者后脚滑擦地面的声音，能量溃散时的高频碎裂声。
恢复：呼吸声，残余能量明灭的细微电流声。
```

##### 第 6 段：non_diegetic_music

```
蓄力阶段不建立旋律，只保留两侧能量声音的音高对立；相遇瞬间音乐完全静音；僵持期间低频持续音缓慢上升但不覆盖地面龟裂声；径向释放时低频回到峰值，随后迅速回落到稀疏的悬停音，不进入收束和弦。
```


#### 三、法阵 / 结印变体：模板替换点

将上述模板的第 2、4 段替换为以下内容，即可切换为“结印→法阵激活→环形扩散”：

**第 2 段 summary 替换为**：

```
一次从结印到法阵激活的完整序列。<Subject 1> 在胸前完成印，淡金色道纹从指尖沿手臂、躯干传导至脚下的法阵；法阵由内环向外环逐环点亮，最终以环形灵光粒子向外扩散收束。
```

**第 4 段 detailed_description 替换为**：

```
Beat 1 · 结印
<Subject 1> 的右手抬起至胸前，食指与中指并拢伸直，拇指压住收拢的无名指与小指。手臂的连接可读：掌、腕、肘、肩依次可见，不被光环遮挡。

Beat 2 · 道纹传导
印完成的瞬间，淡金色纹路从指尖出现，沿前臂上行，越过肩膀，经过躯干，向下传导至双脚。传导路径在每一段都可追踪，不是全身同时亮起。

Beat 3 · 法阵激活（按顺序）
脚下的法阵开始激活：内环先点亮，光沿半径向外传播，中环其次，外环最后。符文点亮的顺序沿圆周顺时针推进，不是随机闪烁。

Beat 4 · 环形扩散
法阵完全激活后，灵光粒子从法阵边缘呈环形向外层层扩散。粒子被法阵边界约束，不超出外环范围；扩散方向垂直于地面向上。施法者的衣袍和头发被上升气流扬起，反作用力使双脚更紧地压入地面。

Beat 5 · 持续标记
法阵的外环保持发光，淡金色纹路留在 <Subject 1> 的手臂和躯干上，作为持续标记。法阵边缘的石板出现被灼烧的痕迹，痕迹沿激活顺序分布。

Beat 6 · 收束
粒子上升到一定高度后向上消散，法阵的外环逐渐变暗，但中心仍有余光。施法者放下手，呼吸可见，手臂上的纹路缓慢消退。
```


#### 四、法术篇锚定禁入清单（在通用清单基础上追加）

1. **法术是否有可追踪的来源和路径**？只写“一团光出现”不合格。必须写出**从哪来、沿什么路径、到哪里**。
2. **对轰的两侧蓄力状态是否在外观上可区分**？如果两侧都是“发光的球”，对轰在视觉上已经失败。必须从颜色温度、几何形态、运动方式中至少两项做出区分。
3. **碰撞轴线是否在每一拍中持续可读**？中点位置一旦飘移，两股能量就会各自独立运动，对轰关系消失。
4. **冲击波是否被写成了“向四面八方扩散”**？改为**从碰撞中点沿垂直于轴线的方向径向传播**，并写出环形波前的边界。
5. **粒子是否被至少一个约束条件绑定**（边界/路径/触发/密度梯度）？无约束的粒子会退化成均匀噪点。
6. **施法者是否有可见的反作用**？手臂被弹开、支撑脚后滑、身体后仰——缺少反作用，法术看起来像贴在角色身上的贴图。
7. **法阵/结印是否写出了激活顺序**？同时亮起的法阵在 H3 中阅读为“一张发光贴图”，按顺序点亮才能被注册为事件。
8. **传导路径是否可追踪**（指尖→手臂→躯干→地面）？全身同时发光等于没有路径。
9. **环境反作用是否从精确起点开始、有可见边界**？不写“天地变色”，写**哪个点先裂、裂纹往哪个方向走、边界在哪里**。
10. **召唤/变身是否写出了新旧形态之间的过渡**？如果新形态直接出现、旧形态直接消失，中间缺少的过渡帧会让 H3 把两个状态生成为两张不相关的画面。


**下一篇你可以选：场景（法术/打斗/日常通用）、人物（变身/觉醒/黑化的角色一致性），或者继续展开法术内部的其他子类（召唤兽成形、持续性领域展开、法术护盾承压）。** 告诉我优先做哪个。


**第六篇：场景（空间锚定 / 环境反馈 / 氛围控制）**

场景和打斗、法术的根本区别在于：打斗和法术的核心是**动作的因果链**，场景的核心是**空间的持续可读性**。H3 生成场景最常见的翻车不是“不够美”，而是**空间在镜头中悄悄漂移**：窗户从左边跑到了右边，桌子的材质在切镜后变了，光线方向在没有光源变化的情况下翻转，前景的一棵树在下一拍消失了。观众不会说“穿帮了”，但会觉得“这个场景是假的”。

场景提示词的第一原则：**先锁空间关系，再谈氛围。** 氛围词（“阴郁”“宏大”“温馨”）在 H3 中是不可验证的，空间关系是可验证的。一棵树在画面左侧、光源从右上方来、地面是湿的且有反光、桌面上只有一个杯子——这些是模型能逐帧核对的锚点。氛围是这些锚点组合之后**涌现出来的结果**，不是可以直接写进去的原因。


#### 一、场景术语库

##### 1.1 场景锚定清单（Scene anchor inventory）

这是场景篇的**核心工具**，替代“保持场景一致”这种空话。seeddance 的环境一致性工作流给出的原则是：**只列出关键几何、颜色、物体、材质和光照方向，不要把锚点埋在氛围形容词里**。

一份合格的场景锚定清单，**每条都必须是一个可验证的空间关系**，而不是形容词：

| 锚定维度 | 必须写出什么 | 可验证的写法 | 不可验证的写法（禁入） |
|---|---|---|---|
| **平面布局** | 门、窗、固定家具、主要物体的**屏幕位置** | `绿色窗户在画面左侧，黑色烤箱居中于瓷砖墙面，橡木长凳在画面右侧前方` | “一个温馨的厨房” |
| **开口方向** | 门和窗**朝向哪一侧**，光线从哪个开口进来 | `唯一的门在画面右后方，光源从画面左侧的窗户进入` | “光线充足” |
| **固定道具** | **三件**反复出现的道具及其位置 | `红色秤在左，蓝色碗在中，铜吊灯在上方` | “桌上摆着一些东西” |
| **材质** | 墙面、地面、主要家具的**表面类型** | `瓷砖墙面、橡木地板、铜质吊灯、亚麻桌布` | “质感丰富” |
| **光照方向** | 光源的**来源方向 + 软硬** | `暖钨丝光从左上方来，阴影柔和，空气中轻微薄雾` | “光线很好” |
| **时间与天气** | 一天中的时段 + 天气状态 | `黄昏，雨后，地面有湿润反光` | “傍晚的氛围” |

**硬规则**：场景锚定清单**至少包含三个屏幕位置关系 + 一个光照方向 + 一个材质**。少于这个数量，H3 会在镜头运动或切镜时自由重新设计空间。


##### 1.2 空间连续性（Spatial continuity）

场景的连续性不是“背景不要变”，而是**在镜头运动或切镜之后，空间关系仍然能被对上**。seeddance 明确区分了五层连续性：**空间布局、反复出现的道具、材质、光照方向、天气与反射**。这五层中，**空间布局和光照方向是最先崩的两层**。

**屏幕方向锁定（screen-side lock）** ：场景中至少有一个元素在整条镜头中**始终锚定在屏幕的同一侧**。写法：`the green window remains on the left side of the frame throughout the shot`。如果镜头会运动到让这个元素离开画面，需要另一个元素**接替它的屏幕侧锚定**。

**开口方向（opening orientation）** ：门和窗的朝向决定了光线的来源和角色进出画面的方向。一旦写出“门在画面右后方”，后续所有镜头中**从门进来的人必须从画面右侧或右后方进入**。H3 不会自动维护这个关系，必须每条提示词重新声明。

**平面布局锁（floor-plan lock）** ：镜头运动时，**主要家具之间的距离关系**必须保持。写法：`the oak bench remains between the black oven and the green window, no object is relocated, added, or removed`。Sora 时代的“保持背景一致”在 H3 中不够用，H3 需要的是**关系级的锚定**，不是像素级的冻结。


##### 1.3 光照：方向、软硬、材质响应

H3 对光照的阅读能力远高于对“氛围”的阅读能力。一条可信的光照描述必须包含**来源方向 + 软硬 + 至少一个表面响应**。

**光源方向（light direction）** ：`from the upper left` / `from behind the subject` / `from the window on the right`。**方向必须是一个空间位置**，不能是“从上方”这种模糊表述——H3 会把“从上方”读成均匀顶光，场景立刻失去立体感。

**软硬（hard/soft）** ：`hard direct sunlight with crisp shadows` vs `soft diffused overcast light with no visible shadow edge`。软硬决定了阴影的边缘是否清晰，也决定了材质的高光是锐利还是弥散。

**材质响应（material response）** ：光照必须写出**不同表面的不同反应**。comfyui-auto-drama 的七层规则明确要求：`皮肤、布料、道具不同表面不同反应`。可验证的写法：

- **湿地面**：`the wet pavement reflects the warm window light in a broken, elongated streak`。
- **金属**：`the copper pendant catches a sharp specular highlight on its curved underside`。
- **布料**：`the linen tablecloth absorbs the light with no specular, only a soft sheen at the folds`。
- **皮肤**：`the rim light traces the jawline without blowing out the cheek`。

**禁入**：不写“光线充足”“打光很好”“电影感光影”。这些在 H3 中不产生任何可执行约束。


##### 1.4 环境反馈（Environmental feedback）

场景不是背景板。**场景必须对发生在它内部的动作做出可见的、物理的回应**。这是场景篇与打斗篇共享的“力场”逻辑在环境层面的延伸：matter > air > light。

**可验证的环境反馈**，按优先级：

1. **matter**：动作或天气**改变了地面的状态**——`the wet pavement shows a fresh scuff mark where the crate was dragged`；`dust settles on the table after the door slams`。
2. **air**：空气**携带了可见的介质**——`mist hangs in the gap between the buildings`；`heat haze distorts the far end of the alley`。
3. **light**：光源**被遮挡或改变**——`a passing figure briefly blocks the window light, the room dims for half a second`。

**禁入**：不写“环境与动作融为一体”“场景有生命力”。环境反馈必须是**一个具体的东西被具体地改变了**，并且这个改变在画面内可见。


##### 1.5 深度层次：前景 / 中景 / 背景的分层规则

H3 对深度的阅读依赖**分层的清晰度**。FL MiniMax H3 Parallax Prompts 给出的分层规则可以直接借用为场景提示词的深度语法：

- **背景**：`不透明的、完整的、边缘到边缘的画面底层，禁止使用白色影棚背景`。背景是“一切东西坐在上面的底板”，如果背景出现纯白区域，整个合成会碎掉。
- **中景**：`场景的主要中距离地标（建筑、神社、较大的结构）作为一个连贯的簇`，不要在中景里塞满互不相关的物体。
- **近景物体**：靠近摄影机的前景物件，用于建立**视差和尺度参照**。
- **前景框**：最靠近镜头的遮挡元素（树枝、门框、肩膀），用于**制造纵深感和窥视感**。

**深度提示词写法**：`the foreground is anchored by a hanging branch on the upper left, the midground holds the shrine and the stone lanterns in a single cluster, the background is a continuous mountain ridge with atmospheric haze separating it from the midground`。

**禁入**：不写“前景中景背景层次丰富”。必须写出**每一层具体是什么物体**，以及**层与层之间用什么分隔**（薄雾、焦外、遮挡）。


##### 1.6 动态场景：相机链与速度曲线

追逐、飞行、奔跑场景的核心不是“快”，是**摄影机与主体的相对关系被持续写出**。minimaxh3.studio 的悬崖飞行器追逐示例展示了一条可复用的相机链：

> `dives toward`（俯冲接近）→ `lock-on`（锁定主体）→ `slingshots ahead`（弹射到前方）→ `whips back`（甩回后方）→ `drops tight to the rear thrusters`（贴近尾部推进器）

**相机链（camera chain）** 的写法：`起点构图 → 一个主运动（类型+幅度+速度） → 主体被跟随的方式 → 终点构图`。动态场景中，**主体在画面中的相对位置**比主体的绝对速度更重要：`the speeder stays in the lower third of the frame throughout, the camera never loses it`。

**速度感的可验证写法**：`strong background parallax`（背景视差）+ `slight motion blur on the environment but the subject remains readable`（环境轻微运动模糊，主体保持可读）+ `debris and dust trails pulled backward by the subject's passage`（碎屑和尘迹被主体的通过向后拖拽）。**禁入**：“极速”“飞快”“风驰电掣”——没有视差和拖尾，H3 只会生成匀速平移。


##### 1.7 场景的六段式位置

H3 官方的六段结构中，场景信息主要落在 `subject_definitions`（环境作为可复用主体）和 `detailed_description`（空间关系与光照变化）里，`overall_soundscape` 承担环境底床，`non_diegetic_music` 不承担场景功能。场景篇的模板围绕这一定位展开。


#### 二、六段式模板：室内场景 · 跨镜头空间连续性（可直接粘贴）

以下以“同一间面包房/厨房，两个镜头，镜头横向运动，空间关系不变”为例。骨架整合 seedance 的环境一致性模板和 H3 官方六段结构。

##### 第 1 段：subject_definitions

```
<Environment 1>：面包房内部。锚定清单：绿色窗户在画面左侧，黑色烤箱居中于瓷砖墙面，橡木长凳在画面右侧前方，铜吊灯悬挂在长凳上方，红色秤在左侧台面上，蓝色碗在中央台面上。
<Light source>：暖钨丝光从左上方窗户进入，硬光源，阴影边缘清晰。
<Picture 1>：仅作为 <Environment 1> 的几何与材质锚点，不提供人物动作或构图参考。
人物：如有人物，点名人数、身份、服装层次，禁止背景人群和重复角色。
```

##### 第 2 段：summary

```
同一面包房的两个连续镜头。镜头从广角缓慢横向运动到中景，空间布局、固定道具位置和光照方向全程不变。没有物体被重新设计、移动、增加或移除。
```

##### 第 3 段：retention_analysis

```
<Environment 1>（appears in [Shot 1] and [Shot 2]）：fully_preserved — 保留平面布局、绿色窗户的左侧位置、黑色烤箱的居中位置、橡木长凳的右前方位置、铜吊灯、红色秤和蓝色碗的固定位置，以及暖钨丝光从左上方来的方向。禁止迁移 <Picture 1> 的构图与人物姿势。
材质：partially_preserved — 保留瓷砖墙面、橡木地板、铜质吊灯和亚麻桌布的表面类型，但允许镜头运动造成的视角变化。
```

##### 第 4 段：detailed_description

```
[Shot 1｜广角｜固定机位｜绿色窗户在左，黑色烤箱居中，橡木长凳在右前方]

广角建立空间。暖钨丝光从左侧窗户进入，在橡木地板上投下清晰的硬阴影。铜吊灯在长凳上方静止。红色秤和蓝色碗分别位于左侧和中央台面的固定位置。没有人物进入画面。

—— 缓慢横向运镜 ——

[Shot 2｜中景｜横向运动后停稳｜同一空间，同一锚定关系]

镜头从广角缓慢横向移动到中景，停在橡木长凳附近。绿色窗户仍然在画面左侧（可能只露出边缘），黑色烤箱仍然居中，铜吊灯进入画面上方。暖钨丝光的方向没有改变，但阴影因视角变化而重新投射。湿地面（如果有）的反射方向与光源方向一致。没有任何固定道具被重新设计、移动、增加或移除。
```

##### 第 5 段：overall_soundscape

```
环境底床：面包房内部的低水平室内底噪，远处街道的模糊声响从左侧窗户方向传来，铜吊灯在轻微气流中极轻微的金属悬挂声。
空间声学：广角镜头中声音较散，横向运动到中景后，声音随距离收拢，烤箱方向的低频运转声逐渐清晰。
```

##### 第 6 段：non_diegetic_music

```
不建立旋律。仅在镜头运动期间保持极低水平的持续音，镜头停稳后持续音消失，让环境底床独自存在。
```


#### 三、动态场景变体：追逐 / 飞行（模板替换点）

将上述模板的第 2、4 段替换为以下内容，即可切换为动态场景：

**第 2 段 summary 替换为**：

```
单连续镜头。摄影机从高处俯冲接近主体，锁定后弹射到前方，甩回后方，最终贴近主体尾部。主体始终保持在画面下三分之一，背景视差和尘迹拖尾强调速度，主体轮廓保持可读。
```

**第 4 段 detailed_description 替换为**：

```
[Shot 1｜单连续镜头｜相机链：俯冲接近 → 锁定 → 弹射前方 → 甩回后方 → 贴近尾部]

摄影机从高处俯冲，画面中主体最初只是一个微小的光点。锁定后，主体保持在画面下三分之一，摄影机弹射到主体前方，背景产生强烈的视差位移。摄影机甩回主体后方，贴紧尾部，热浪和碎屑被主体的通过向后拖拽。主体在画面中的相对位置不变，环境运动模糊但主体轮廓保持可读。镜头最终随主体一起进入一个开阔空间，速度感在开阔空间中自然衰减。
```


#### 四、场景篇锚定禁入清单（在通用清单基础上追加）

1. **场景锚定是否只写了氛围形容词，而没有可验证的空间关系**？“温馨的厨房”不合格。必须写出**至少三个屏幕位置关系 + 一个光照方向 + 一个材质**。
2. **是否用“保持场景一致”替代了具体的锚定清单**？H3 需要关系级的锚定（“绿色窗户在左”），不是像素级的冻结（“不要变”）。
3. **光照是否只写了“光线好/电影感光影”，而没有来源方向、软硬和至少一个材质响应**？光照方向必须是一个空间位置，不能是“从上方”这种模糊表述。
4. **镜头运动或切镜后，开口方向和屏幕侧锚定是否仍然可读**？门在右后方，进来的人就必须从右侧或右后方进入。H3 不会自动维护这个关系。
5. **深度层次是否只写了“前景中景背景”，而没有每层的具体物体和层间分隔物**？必须写出**每一层是什么**，以及**层与层之间用什么分隔**（薄雾、焦外、遮挡）。
6. **动态场景是否只写了“极速/飞快”，而没有背景视差和尘迹拖尾**？没有视差和拖尾，H3 会生成匀速平移而不是速度感。
7. **环境是否对动作做出了可验证的物理反馈**（matter 优先）？场景不是背景板；动作必须**改变某个具体的东西**，且改变在画面内可见。
8. **场景参考是否被锁死为 `fully_preserved`，导致 H3 拒绝让光照或天气在镜头内发生变化**？如果场景需要在镜头内变化（云移动、灯开关、阴影转动），必须把对应维度降为 `partially_preserved` 或 `weak_reference`，并写明**允许变化的是什么**。


**下一篇只剩“人物”一个分类。** 人物篇会覆盖：角色一致性的锚定写法（脸/发型/服装/比例/配饰的逐项锁）、变身/觉醒/黑化的过渡帧结构、多角色同框时的身份区分，以及参考图只继承身份、排除姿势/构图/光照的 exclusion 规则。告诉我是否按这个结构继续，或者你想先回头把某一篇的某个子类展开成完整可粘贴的提示词。

**第七篇：人物（身份锁定 / 变身过渡 / 多角色同框 / 参考图排除）**

人物是所有分类中最“基础”也最容易“想当然”的一类。打斗和法术的失败是“动作不像”，人物的失败是**身份在镜头之间悄悄漂移**——脸还是那张脸，但颧骨高了一点；衣服还是那件衣服，但领口换了形状；同一场戏里两个角色在一镜之后互换了屏幕侧。H3 不会“认脸”，它只认**你在提示词里逐项点名了什么**。

人物提示词的第一原则：**身份不是“一个人”，身份是一组可枚举的、逐镜可核对的属性。** 只写“同一个女人”在 H3 中等于没有锁定；必须写出**脸、发型、肤色、体型比例、服装层次、配饰**中的至少三项，并在 `retention_analysis` 中逐项声明“这些进入每一镜且不变”。


#### 一、人物术语库

##### 1.1 身份锚定清单（Identity anchor inventory）

人物篇的核心工具，替代“保持角色一致”这种空话。ComfyUI 的负向提示词指南指出，H3 的官方检查点是 CFG-distilled，**没有传统的正向/负向双分支**；排除项必须写成**正向的场景契约**，而不是指望负向文本框生效。因此，身份锚定的写法必须是**肯定句式的逐项点名**，不是“不要变脸”。

| 锚定维度 | 必须写出什么 | 可验证的写法 | 不可验证的写法（禁入） |
|---|---|---|---|
| **脸** | 脸型、颧骨/下颌轮廓、鼻型、眼型 | `an oval face with a defined jawline, high cheekbones, and narrow eyes` | “漂亮的脸” |
| **发型** | 长度、颜色、分缝、束法 | `shoulder-length auburn hair, parted on the left, tucked behind the right ear` | “长头发” |
| **肤色** | 基础肤色 + 是否可见纹理 | `warm olive skin with a matte texture and no visible blemish` | “好皮肤” |
| **体型比例** | 身高参照 + 肩宽/腰线相对关系 | `tall and narrow-shouldered, the waist sits high relative to the leg length` | “身材很好” |
| **服装层次** | 从外到内的层数与领口/袖口关系 | `a grey knit sweater over a white collared shirt, the collar visible at the neckline` | “穿着毛衣” |
| **配饰** | 位置、材质、是否可移除 | `a thin gold chain at the collar, the clasp visible at the back of the neck` | “戴着项链” |

**硬规则**：`fully_preserved` 后面**不能只写“完整保留角色”**。必须点名上述六项中的**至少三项**，并逐项写出具体特征。只写“同一张脸、同一发型”是及格线，不是充分条件。

##### 1.2 保留关系的四种枚举

H3 的 `retention_analysis` 是**固定枚举**，不是自由措辞。人物篇主要用到其中三种：

| 标记 | 人物篇中的含义 | 典型用法 |
|---|---|---|
| **fully_preserved** | 定义的身份属性**全部进入每一镜且不变** | 主角的脸、发型、服装层次、配饰 |
| **partially_preserved** | 保留**指定部分**，同时**允许改动已说明的特征** | 保留脸/发型/肤色/体型，但把衣服换成黑色晚礼服 |
| **weak_reference** | 只借**类别相似性**（风格、氛围、构图），不锁具体特征 | 群众演员、背景人群、不需要逐项一致的次要角色 |

**变身场景的锚定拆分**：变身/觉醒/黑化时，身份属性必须**分层声明**。**脸、发型、肤色、体型比例**通常保持在 `fully_preserved` 或 `partially_preserved`（允许局部变化但身份可读）；**服装、配饰、体表装饰**可以设为 `partially_preserved` 并明确写出**允许变化的是什么**。如果变身会改变体型（如巨大化），体型比例必须从 `fully_preserved` 降为 `partially_preserved`，并写出**变化的上限**（`height increases by no more than one head`）。

##### 1.3 变身 / 觉醒 / 黑化的过渡结构

变身不是“从 A 直接跳到 B”。H3 对**没有过渡帧的形态切换**会生成为两张不相关的画面，或者直接忽略新形态。可复用的过渡结构是：**旧形态在开场只出现一次 → 变化按可追踪的顺序推进 → 每一段变化有独立的视觉/声音签名 → 新形态在结束时稳定**。

动漫情绪变身的完整案例给出了一个可操作的时间轴模板：`0-1 秒首次也是唯一一次展示普通形态 → 1-3 秒第一次变化 → 3-5 秒第二次变化 → ... → 最后一秒稳定在最终形态`，且**变化链条中不回到初始形态**。这个“开场单次展示旧形态 + 连续变形链”的结构可以迁移到任何变身场景。

**过渡帧的三条硬规则**：

1. **变化顺序必须可追踪**：不是“全身同时变”，而是**从某个部位开始，沿可读的方向推进**。机械盔甲变身的示例是“从手中冒出霓虹蓝光 → 启动腰带 → 盔甲向上延展至手臂”。可以写成 `the transformation begins at the fingertips, travels up the forearm, and reaches the shoulder last`。
2. **旧形态只展示一次，之后不回归**：如果在变化链条中反复回到旧形态，H3 会把整个片段生成为“闪烁”而不是“变身”。如果剧情需要变回来，应作为**独立的第二段**处理，而不是在同一连续变形链中往返。
3. **减特征比加特征更不稳定**：从“青年→老人（加特征）”单帧 morph 可行，但“老人→青年（减特征）”更容易失败，因为首帧的人物结构是强锚点，衣服颜色能变、脸和体态变不回去。**减特征方向建议用首尾帧模式，而不是单帧 morph。**

##### 1.4 多角色同框：身份与调度卡片

H3 可以呈现多个角色，但每位人物必须具备**明确的身份标识、空间位置、动作行为及对白职责**。防止互换的最可靠工具是 seedance 给出的**“身份与调度卡片”**，每个角色在写提示词之前先填一张卡：

| 控制项 | Subject 1 | Subject 2 |
|---|---|---|
| **可视身份** | 女性，30 岁出头，黑色短卷发 | 男性，30 多岁，极短平头 |
| **着装** | 锈红色羊毛大衣，棕色靴子 | 深青色工装夹克，黑色靴子 |
| **初始位置** | 屏幕左侧，靠坐长椅旁 | 屏幕右侧，靠近车站墙边 |
| **道具归属** | 握持箱体提手 | 托住箱体主体 |
| **说话人 ID** | S1 | S2 |
| **动作限制** | 不离开长椅范围 | 不跨过画面中线 |

**硬规则**：**差异必须一目了然**。“两个穿深色夹克的人”会直接导致身份混合。可操作的差异维度：**服装颜色（冷暖对立） + 发型轮廓（长/短/束/散） + 屏幕侧（左/右） + 道具归属（谁拿着什么）**。至少两项在整条提示词中**逐字复用**，不能在后续镜头中换说法。

##### 1.5 跨镜头的锚点传递

人物连续性不是“每一镜都完整重写一遍身份”，而是**上下镜头之间至少传递一个可验证的锚点**：同一动作方向、同一视线目标、同一道光、同一个道具、同一种轮廓、同一段声音或同一股受力。

**锚点短语逐字复用**：一致性指南的核心操作是把“全程不变”的部分抽成**全局提示词，三段一字不差**。人物篇的具体做法是：在 `subject_definitions` 中写一次身份块，然后在每一镜的 `detailed_description` 中用**完全相同的措辞**引用——不是“她”，而是 `the woman with shoulder-length auburn hair and a grey knit sweater`。H3 不会因为“她”而自动关联到前文的身份定义；逐字复用的锚点短语才是跨镜头一致性的实际抓手。

##### 1.6 景别与人物连续性的关系

不同景别对身份锚定的**要求不同**，不能一套锚定走天下：

- **特写**：脸和发型是主要锚定，服装只露出领口/肩线。特写中**脸部几何形状必须保持稳定**，不允许“微妙 morph”。
- **中景**：腰部或胸部以上，**手部和脸部都不要出框**。锚定需要同时覆盖脸、发型、服装层次和手部状态（是否戴手套/戒指）。
- **全景/大全景**：身份锚定退居其次，**体型比例和轮廓**成为主要识别依据。远景中 H3 无法承载特写级的脸部细节，不要在小脸远景中要求“肖像级细节”。

**禁入**：不写“保持一切一致”。改为**点名当前景别真正承载身份信息的具体细节**——“在特写中保持颧骨轮廓和左分缝，在中景中保持灰色毛衣领口和金色链坠的位置”。

##### 1.7 参考图排除：正向契约，不是负向列表

H3 的参考图工作流中，`<Picture N>` 的职责是“参考什么”和“保留到什么程度”，**不是**“不要带入什么”。排除规则必须写成**正向的职责声明**：

> ✗ “不要复制参考图的姿势和构图。”
>
> ✓ `<Picture 1>` 仅提供 `<Subject 1>` 的脸部身份、发型长度和肤色；**姿势、构图、光照方向和背景不进入生成**。`<Subject 1>` 在目标视频中的站姿由 `detailed_description` 定义。

`weak_reference` 是合法的“不逐项参考”方式：它明确告诉 H3 **只借类别相似性**（风格、氛围、色调、构图），不要求具体特征一致。如果参考图的姿势或构图确实不应该被带入，应该把对应维度设为 `weak_reference`，并在 `subject_definitions` 中**点名“参考图不负责什么”**。


#### 二、六段式模板：人物身份锁定 · 跨镜头一致性（可直接粘贴）

以下以“同一女性角色在两个镜头中的身份保持”为例。骨架整合 Tensor.Art 的 Ref2VA 示例和 seedance 的双人工作流卡片逻辑。

##### 第 1 段：subject_definitions

```
<Subject 1>：女性角色。身份锚定：椭圆脸、高颧骨、窄眼型；肩长赤褐色头发、左分缝、右耳后收；暖橄榄肤色、哑光纹理；高腰线、窄肩体型；灰色针织毛衣内搭白色衬衫，领口露出；细金链、扣环在颈后。
<Picture 1>：仅作为 <Subject 1> 的脸部身份、发型长度和肤色锚点。姿势、构图、光照方向和背景不进入生成。
```

##### 第 2 段：summary

```
同一女性角色在两个连续镜头中的身份保持。镜头 1 为特写，镜头 2 为中景；脸、发型、肤色、体型比例、灰色毛衣与金链在兩镜中逐项一致。没有新角色进入画面。
```

##### 第 3 段：retention_analysis

```
<Subject 1>（appears in [Shot 1], [Shot 2]）：fully_preserved — 保留椭圆脸与高颧骨、肩长赤褐色左分缝发型、暖橄榄肤色、高腰线窄肩体型、灰色针织毛衣与白色衬衫领口、细金链。逐镜进入，不得替换措辞。
<Picture 1>：weak_reference for 构图与光照 — 仅借参考图的冷灰色调与柔和光质，不迁移其姿势、机位和背景。
```

##### 第 4 段：detailed_description

```
[Shot 1｜特写｜固定机位｜脸部与肩线占满画面]

<Subject 1> 的椭圆脸、高颧骨和窄眼型在特写中清晰可辨。肩长赤褐色头发左分缝，右耳后收。暖橄榄肤色呈哑光纹理。灰色针织毛衣的领口和细金链进入画面下缘。她没有移动，只有眼睑和嘴角的细微变化。背景为纯色，无道具。

—— 硬切 ——

[Shot 2｜中景｜固定机位｜腰部以上，手部出框]

<Subject 1> 仍以同一张椭圆脸、同一高颧骨、同一肩长赤褐色左分缝发型出现。灰色针织毛衣的完整领口、白色衬衫领口和金链的位置与 Shot 1 一致。她的站姿改变，但体型比例不变：高腰线、窄肩。背景与 Shot 1 不同，但角色身份锚点逐项可对。
```

##### 第 5 段：overall_soundscape

```
特写：安静的室内底噪，呼吸声占前景。
中景：相同的室内底噪，呼吸声随距离退到中景，衣料摩擦声进入。
```

##### 第 6 段：non_diegetic_music

```
不建立旋律。两镜之间保持同一持续音，硬切时不中断，确保听觉上的连续性不干扰视觉上的身份核对。
```


#### 三、变身 / 觉醒变体：模板替换点

将上述模板的第 2、3、4 段替换为以下内容，即可切换为“变身/觉醒”场景。以“青年→机械盔甲觉醒”为例：

**第 2 段 summary 替换为**：

```
一次机械盔甲觉醒变身。开场 0-1 秒仅展示青年形态一次；1-3 秒霓虹蓝光从右手升起，3-5 秒腰带启动，5-10 秒盔甲从手臂向上延展至肩部，10-12 秒头盔闭合。变化链条中不回到青年形态。脸和发型全程保持可读。
```

**第 3 段 retention_analysis 替换为**：

```
<Subject 1>（appears in [Shot 1]）：partially_preserved — 保留面部身份、发型、肤色和体型比例；盔甲覆盖躯干和四肢，但脸部、发型和颈部皮肤在变化全程中保持可见且可识别。不允许脸部几何形状发生 morph。
<Subject 1> 的青年服装：partially_preserved — 允许被盔甲逐层覆盖，但覆盖顺序必须可追踪，且服装在被覆盖前不消失。
```

**第 4 段 detailed_description 替换为**：

```
[Shot 1｜中景｜固定机位｜青年在画面中央]

0-1 秒：青年仅出现这一次。他自然站立，呼吸可见，右手垂在身侧。

1-3 秒：霓虹蓝光从右手掌心开始，沿前臂向上蔓延。光的边界清晰，不是全身同时亮起。青年的脸和发型没有变化。

3-5 秒：光抵达腰部，腰带扣发出可见的机械展开声。盔甲片从腰带位置向上推进，覆盖躯干，但颈部以上没有盔甲。

5-10 秒：盔甲沿手臂向上延展至肩部。覆盖顺序可追踪：前臂→上臂→肩甲。灰色衣袖在被覆盖前仍然可见。

10-12 秒：头盔从颈后升起，闭合时遮住下半张脸，但眼睛、眉部、发型轮廓保持可读。青年的面部身份在盔甲闭合后仍然可被核对。
```


#### 四、多角色同框变体：身份与调度卡片的提示词化

将身份与调度卡片直接写入 `subject_definitions`，并用屏幕侧和服装颜色锁死差异：

```
<Subject 1>：女性，30 岁出头，黑色短卷发，锈红色羊毛大衣，棕色靴子。初始位置：屏幕左侧，靠坐长椅旁。道具：握持箱体提手。说话人 ID：S1。动作限制：不离开长椅范围。
<Subject 2>：男性，30 多岁，极短平头，深青色工装夹克，黑色靴子。初始位置：屏幕右侧，靠近车站墙边。道具：托住箱体主体。说话人 ID：S2。动作限制：不跨过画面中线。
```

**多角色同框的硬约束**：
- 两位角色的**服装颜色必须冷暖对立或明度对立**（锈红 vs 深青），不能都是深色。
- **发型轮廓必须有可区分的形状**（短卷 vs 极短平），不能都是“短发”。
- **屏幕侧在每一镜的动作描述中间接重复**：`Subject 1 remains on the left side of the frame, Subject 2 remains on the right`。只在开头写一次不够。
- 如果身份准确性至关重要，**使用独立参考图**，不要用一张图同时定义两个人。


#### 五、人物篇锚定禁入清单（在通用清单基础上追加）

1. **`fully_preserved` 后面是否只写了“完整保留角色/同一张脸”**？必须点名**至少三项具体特征**（脸型/发型/肤色/体型/服装层次/配饰），逐项写出可验证的细节。
2. **是否用“她/他”作为跨镜头的指代**？H3 不会自动关联。每一镜必须**逐字复用锚点短语**，或至少重复身份块中的关键属性。
3. **变身/觉醒是否写了“全身同时变化”**？变化必须**从某个部位开始、沿可读方向推进**，且旧形态在链条中**不反复回归**。
4. **减特征变身（如老人→青年）是否用了单帧 morph**？减特征方向建议用**首尾帧模式**，因为首帧结构是强锚点，单帧 morph 容易失败。
5. **多角色同框的差异是否“一目了然”**？如果两个角色的服装颜色、发型轮廓、屏幕侧中**没有至少两项硬差异**，身份混合的概率极高。
6. **参考图的排除是否写成了“不要复制姿势/构图”**？H3 没有传统负向分支，排除必须写成**正向职责声明**：`<Picture 1>` 仅提供什么、**不负责什么**。
7. **特写和中景是否用了同一套锚定**？特写承载脸和发型，中景承载服装层次和手部状态，**景别不同，锚定重心不同**。
8. **是否在小脸远景中要求“肖像级脸部细节”**？远景中 H3 无法承载特写级的身份信息，应把锚定退到**体型比例和轮廓**。


**人物篇到此结束，四个核心分类（打斗、法术、场景、人物）的模板库已经完整。** 你接下来可以选：① 把某一篇中的某个子类单独展开成一条**完整可粘贴的提示词**（如“徒手·以小打大”“剑斗·居合”“法术·召唤兽成形”“场景·动态追逐”“人物·黑化过渡”）；② 做一个**跨分类的实战组合模板**（如“打斗+法术”的能量剑交锋，或“场景+人物”的雨夜追逐）；③ 整理一份**提交前总检查清单**，把四篇的禁入项合并成一张逐项核对的表。告诉我优先做哪个。


**第八篇：提交前总检查清单（四类合并 · 逐项核对）**

这张表把打斗、徒手、剑斗、Boss 战、法术、场景、人物七篇的禁入项合并去重，按“全局 → 分类 → 跨分类”三层组织。每一项都有**合格标准**、**最常见的不合格写法**和**严重程度**。严重程度分三级：**致命**（不通过必须重写，否则生成结果不可用）、**重要**（不通过会显著降低可读性）、**建议**（不通过是瑕疵，但不影响核心）。

---

#### 使用说明

提交前按 A → B/C/D/E → F 的顺序核对。**A 组不通过，后面的检查没有意义**，因为六段结构或锚定枚举本身错了，分类专项再对也救不回来。F 组只在一条提示词跨多个分类时核对。

---

#### A 组：全局检查（所有分类通用）

| # | 检查项 | 合格标准 | 最常见的不合格写法 | 严重程度 |
|---|---|---|---|---|
| A1 | 六段是否齐全 | 六段顺序完整：`subject_definitions → summary → retention_analysis → detailed_description → overall_soundscape → non_diegetic_music` | 缺少 `retention_analysis`，或把声音写进 `detailed_description` | **致命** |
| A2 | 保留关系是否用了固定枚举 | 只用 `fully_preserved` / `partially_preserved` / `attribute_transfer` / `weak_reference` 四个值 | 写“保持角色一致”“尽量参考”这类自由措辞 | **致命** |
| A3 | `fully_preserved` 是否点名了至少三项具体特征 | 点名脸型/发型/肤色/体型/服装层次/配饰中的至少三项，逐项写出可验证细节 | 只写“完整保留角色”“同一张脸” | **致命** |
| A4 | 是否至少有一处 `weak_reference` 并写明“只借什么” | 至少一处锚定设为 `weak_reference`，并写明“仅借色调/氛围/压迫感，不迁移构图与光照” | 全部 `fully_preserved`，或 `weak_reference` 后不写“只借什么” | **重要** |
| A5 | 每一处“不要 X”是否改写成“正向状态 Y” | “不要换边”→“冷色刃光始终在左侧”；“不要发光”→“风压压平衣料，无火光” | 保留“不要换边”“不要发光爆炸”这类散文否定 | **致命** |
| A6 | 锚点短语是否逐字复用 | 每一镜用完全相同的措辞引用身份（`the woman with shoulder-length auburn hair and a grey knit sweater`） | 用“她/他/该角色”指代前文 | **重要** |
| A7 | 参考图是否写明了“负责什么、不负责什么” | `<Picture 1>` 仅提供 X，**姿势、构图、光照、背景不进入生成** | 写“不要复制参考图的姿势和构图” | **致命** |
| A8 | 是否混用了互相冲突的子类型 | 一条提示词只完成一个子类型目标（对轰不混召唤，单次六拍不混阶段转换） | 一条提示词内从 Phase 1 打到 Phase 3，或对轰中途召唤 | **致命** |
| A9 | 音效是否与画面同拍绑定 | 每一拍的声音写在同一时间预算里 | 声音段与分镜段完全脱节，或写“史诗配乐” | **重要** |
| A10 | 配乐是否只写“覆盖/不覆盖”而不写旋律 | 只写配乐与六拍的时间关系（何时静音、何时低频回来） | 写具体旋律走向、乐器独奏 | **建议** |

---

#### B 组：打斗类（含徒手、剑斗、Boss 战子项）

##### B1 六拍通用

| # | 检查项 | 合格标准 | 不合格写法 | 严重程度 |
|---|---|---|---|---|
| B1.1 | 蓄力是否 ≥ 接触的 5 倍 | 蓄力时间预算是接触的至少 5 倍 | 蓄力和接触差不多长 | **致命** |
| B1.2 | hit stop 期间是否有人摆 pose | 双方保持接触、无位移，但没有人停下来做表情或“稳住身形冷笑” | “她稳住身形，冷冷地看着他” | **致命** |
| B1.3 | 释放阶段是否只有一个视觉高潮 | 一次冲击只叠加一个视觉事件 | 尘环 + 爆炸 + 第二道冲击波同时出现 | **重要** |
| B1.4 | 力场通道是否 ≤ 3 个且 air/matter 优先 | 每击最多 3 个通道，空气和物质优先于光和粒子 | 纯光效 + 粒子制造“能量感” | **重要** |
| B1.5 | 因果链六项是否齐全 | 发起→目标→接触结果→对方先行反应→位移→下一拍条件，六项不跳项 | 只写“A 砍中 B”，省略 B 的先行反应 | **致命** |
| B1.6 | 轴线是否用画面内可见标记持续标识 | 冷/暖双色刃光或身体朝向 + 承重脚，在每一拍间接重复 | 只在镜头块开头写一次“180°轴线锁定” | **重要** |
| B1.7 | 单次六拍是否切镜 | 单次决定性交锋保持一条镜头，不拆独立切镜 | 在六拍中间插入“切到另一机位” | **重要** |
| B1.8 | “全程连打”是否误写了停顿 | 连打模式只写频率/位移/速度变化，不写停住、收势、站定、凝视、蓄力、制动 | “他停住脚步，凝视对手” | **致命** |

##### B2 徒手子项

| # | 检查项 | 合格标准 | 不合格写法 | 严重程度 |
|---|---|---|---|---|
| B2.1 | 接触帧是否写了身体形变而非刃身咬合 | 拳面/脚背将皮肉压出凹陷、躯干折叠、肌肉压缩回弹 | “刃身咬入对方兵器”“一拳打飞” | **致命** |
| B2.2 | 重量传递链是否至少出现“蹬地”或“髋部旋转” | 后脚蹬地 → 髋先于肩 → 肩随髋 → 质量抵达接触点，至少写出一项 | 只写“他打出一拳” | **致命** |
| B2.3 | 接触与位移的顺序是否正确 | 先写局部形变，再写整体位移 | 先“打飞”再“凹陷” | **致命** |
| B2.4 | 轴线是否用“胸口朝向 + 承重脚”标识 | 进攻方胸口始终朝右、承重脚为后脚；防守方反之 | 只写“180°轴线锁定”，没有身体朝向标记 | **重要** |
| B2.5 | hit stop 期间拳面/膝盖是否仍压在对方身体上 | 接触点保持压入，身体轮廓连接 | 停顿期间双方已经分开 | **重要** |
| B2.6 | 是否默认写了光效/能量波/气场 | 徒手默认不写光效；light/particles 是最后选项 | “一拳打出金色冲击波” | **重要** |
| B2.7 | 连续组合中每次接触的形变点是否变化 | 腹部→肋部→大腿，形变点逐次变化 | 三次都打同一个位置 | **重要** |

##### B3 剑斗子项

| # | 检查项 | 合格标准 | 不合格写法 | 严重程度 |
|---|---|---|---|---|
| B3.1 | 接触帧是否写成剑对剑 | 刃与刃在中段接触，steel-on-steel | “剑砍中身体”作为接触帧 | **致命** |
| B3.2 | 交剑是否有杠杆关系 | 写出谁压谁、向哪个方向压、脚下在做什么 | 只写“两剑相抵”“blades locked” | **致命** |
| B3.3 | 剑尖是否每拍可见地指向/偏离中线 | 每一拍都写出剑尖与中线的关系 | 全程不写中线，剑尖随机指向 | **致命** |
| B3.4 | 是否写了“五指包握护手下方的剑柄” | 明确写出五指完整包握护手下方 | 不写握柄，或写“抓住剑刃” | **重要** |
| B3.5 | 是否写了“剑身在斩击/刺击/格挡中保持笔直” | 明确写出剑身保持刚性 | 不写这条，剑身发软弯曲 | **重要** |
| B3.6 | 步法是否写成 suriashi 滑步 | 脚贴地、重心不起伏、后脚不交叉 | “冲刺”“飞奔”“跃起”作为默认移动 | **重要** |
| B3.7 | 音效是否有交剑的持续刮擦 | 三层音效：首次撞击 + 持续刮擦（音调随压力上升） + 释放呼啸 | 只有“叮当”单次碰撞 | **重要** |
| B3.8 | 连续交锋中 maai 是否变化 | 每一轮之间写出谁迫使距离从哪档到哪档 | 距离不变，原地重复挥剑 | **重要** |

##### B4 Boss 战子项

| # | 检查项 | 合格标准 | 不合格写法 | 严重程度 |
|---|---|---|---|---|
| B4.1 | 体型是否靠惯性和地面反馈而非“几米高” | 每一击后 Boss 被迫用一脚刹车，地面开裂 | 只写“4—5 米高” | **致命** |
| B4.2 | 每击后是否写出 Boss 被迫制动的瞬间 | 巨斧砍入地面后 Boss 卡住两拍 | 不写制动，Boss 无缝连击 | **致命** |
| B4.3 | 阶段转换是否可验证物理事件 | 护甲开裂/武器折断/场地塌陷/攻击模式改变 | “Boss 变得更愤怒/更强” | **致命** |
| B4.4 | 阶段转换是否硬切而非一镜渐变 | 阶段转换点是切镜点，新状态同一帧到位 | 一镜内渐变“越来越强” | **重要** |
| B4.5 | 场地参考是否允许变化 | 会变化的场地设为 `weak_reference` 或 `partially_preserved` | 场地锁死 `fully_preserved`，H3 拒绝塌陷 | **重要** |
| B4.6 | 是否有尺度参照物 | 矿车只到 Boss 膝盖、门框、石柱等可见参照 | 不写参照物，Boss 像正常人离镜头近 | **重要** |
| B4.7 | Boss 锚定是否同时锁身份和阶段状态 | 身份 `fully_preserved` + 阶段状态 `partially_preserved` 并写明允许变化什么 | 只锁身份，Phase 2 护甲无法开裂 | **重要** |
| B4.8 | 一条提示词是否聚焦一个阶段切片 | 15 秒内只完成一个阶段目标 | 从 Phase 1 打到 Phase 3 | **致命** |

---

#### C 组：法术类

| # | 检查项 | 合格标准 | 不合格写法 | 严重程度 |
|---|---|---|---|---|
| C1 | 法术是否有可追踪的来源和路径 | 从哪来（手/法器/法阵/天空）→ 沿什么路径 → 到哪里 | “一团光出现” | **致命** |
| C2 | 对轰两侧蓄力是否外观可区分 | 颜色温度/几何形态/运动方式至少两项不同 | 两侧都是“发光的球” | **致命** |
| C3 | 碰撞轴线是否每拍持续可读 | 中点落在可验证坐标上，每一拍都写出轴线关系 | 中点飘移，两股能量各自运动 | **致命** |
| C4 | 冲击波是否径向而非“四面八方” | 从碰撞中点沿垂直于轴线的方向传播，有环形波前边界 | “冲击波向四面八方扩散” | **重要** |
| C5 | 粒子是否被至少一个约束绑定 | 边界/路径/触发/密度梯度，四选一 | “大量粒子向四周扩散” | **重要** |
| C6 | 施法者是否有可见反作用 | 反作用沿手腕→肩→腰→支撑脚传递，后脚后滑 | 施法者站得笔直，无 recoil | **致命** |
| C7 | 法阵/结印是否写出激活顺序 | 内环先亮→中环→外环，或沿圆周顺时针 | “法阵亮起”，全部同时亮 | **重要** |
| C8 | 传导路径是否可追踪 | 指尖→手臂→躯干→地面，逐段可见 | 全身同时发光 | **重要** |
| C9 | 环境反作用是否从精确起点开始、有可见边界 | 哪个点先裂、裂纹往哪走、边界在哪 | “天地变色”“山崩地裂” | **重要** |
| C10 | 召唤/变身是否写出新旧形态过渡 | 凝聚起点→轮廓勾勒顺序→过渡期间原身体状态 | 新形态直接出现，旧形态直接消失 | **致命** |
| C11 | 法阵是否有持续标记 | 激活后留在身体/地面持续发光，后续拍反复引用 | 法阵激活后立刻消失 | **建议** |

---

#### D 组：场景类

| # | 检查项 | 合格标准 | 不合格写法 | 严重程度 |
|---|---|---|---|---|
| D1 | 场景锚定是否有可验证空间关系 | 至少三个屏幕位置关系 + 一个光照方向 + 一个材质 | “温馨的厨房”“宏大的殿堂” | **致命** |
| D2 | 是否用“保持场景一致”替代锚定清单 | 关系级锚定（绿色窗户在左、烤箱居中、长凳在右前） | “背景不要变” | **致命** |
| D3 | 光照是否写出方向 + 软硬 + 材质响应 | 从左上方来、硬光源、湿地面拉长反射 | “光线好”“电影感光影” | **重要** |
| D4 | 切镜后开口方向和屏幕侧锚定是否仍可读 | 门在右后方，进来的人从右侧进入；锚定元素仍在同侧 | 切镜后窗户换边 | **重要** |
| D5 | 深度层次是否写出每层具体物体和层间分隔 | 前景树枝、中景神社簇、背景山脊 + 薄雾分隔 | “前景中景背景层次丰富” | **重要** |
| D6 | 动态场景是否有视差和拖尾 | 背景强视差 + 碎屑被主体通过向后拖拽 | “极速”“风驰电掣” | **重要** |
| D7 | 环境是否对动作有可验证物理反馈 | matter 优先：地面新刮痕、灰尘落定、光源被遮挡 | “环境与动作融为一体” | **重要** |
| D8 | 会变化的场景维度是否降级保留关系 | 镜头内云移动/灯开关 → 对应维度 `partially_preserved` | 场景全锁 `fully_preserved`，H3 拒绝变化 | **重要** |

---

#### E 组：人物类

| # | 检查项 | 合格标准 | 不合格写法 | 严重程度 |
|---|---|---|---|---|
| E1 | `fully_preserved` 是否点名至少三项 | 脸型 + 发型 + 服装层次，逐项可验证 | “同一张脸”“完整保留角色” | **致命** |
| E2 | 是否用“她/他”跨镜头指代 | 逐字复用锚点短语或重复身份块关键属性 | “她仍然站在那里” | **重要** |
| E3 | 变身是否写了“全身同时变化” | 从指尖→前臂→肩部→躯干的顺序推进 | “全身同时亮起盔甲” | **致命** |
| E4 | 减特征变身是否用了单帧 morph | 老人→青年用首尾帧模式 | 单帧 morph 从老人变青年 | **重要** |
| E5 | 多角色同框差异是否一目了然 | 服装颜色 + 发型轮廓 + 屏幕侧 + 道具归属，至少两项硬差异 | 两个都是“深色夹克短发” | **致命** |
| E6 | 参考图排除是否写成正向职责声明 | `<Picture 1>` 仅提供脸部/发型/肤色，姿势构图光照背景不进入 | “不要复制参考图的姿势” | **致命** |
| E7 | 特写和中景是否用了同一套锚定 | 特写锚脸和发型，中景锚服装层次和手部状态 | 两镜都只写“同一张脸” | **重要** |
| E8 | 是否在小脸远景中要求肖像级细节 | 远景锚定退到体型比例和轮廓 | 远景要求“颧骨轮廓清晰可见” | **建议** |
| E9 | 变身链条中旧形态是否反复回归 | 旧形态开场只展示一次，之后不回归 | 变化中途又变回青年形态 | **重要** |
| E10 | 变身是否允许脸部几何 morph | 脸/发型/颈部皮肤全程可读，不允许脸部 morph | 头盔闭合后脸完全变形 | **重要** |

---

#### F 组：跨分类组合（只在一条提示词跨多个分类时核对）

| # | 组合 | 检查项 | 严重程度 |
|---|---|---|---|
| F1 | 打斗 + 法术（能量剑交锋） | 是否同时满足打斗的接触帧（剑对剑）和法术的来源路径（能量从哪来） | **致命** |
| F2 | 打斗 + 法术（能量剑交锋） | 能量剑的“剑身”是否写了刚性保持，否则会发软 | **重要** |
| F3 | 场景 + 人物（雨夜追逐） | 场景锚定（三个位置关系 + 光照方向）和人物锚定（三项身份特征）是否同时齐全 | **致命** |
| F4 | 场景 + 人物（雨夜追逐） | 湿地面反射方向是否与光照方向一致，而不是各写各的 | **重要** |
| F5 | 人物 + 打斗（变身战斗） | 变身的连续变化链（不回归旧形态）是否与打斗六拍的单镜头结构冲突 | **致命** |
| F6 | 人物 + 打斗（变身战斗） | 如果冲突，是否拆成两条提示词：一条变身，一条战斗 | **重要** |
| F7 | 法术 + 场景（召唤兽成形 + 场地） | 召唤物成形的凝聚边界是否与场景的空间锚定不冲突（召唤物不能穿过固定道具） | **重要** |
| F8 | Boss 战 + 法术（Boss 施法） | Boss 的惯性刹车是否仍然存在，还是被法术的“悬浮施法”抹掉了体型感 | **重要** |

---

#### 致命项快速对照（不通过直接重写）

以下 18 项是**最常见且后果最严重**的致命项，提交前优先核对：

1. A2：保留关系用了自由措辞而不是固定枚举。
2. A3：`fully_preserved` 后只写“完整保留角色”。
3. A5：保留“不要换边/不要发光”这类散文否定。
4. A7：参考图排除写成了“不要复制”。
5. B1.1：蓄力没有达到接触的 5 倍。
6. B1.2：hit stop 期间有人摆 pose。
7. B1.5：因果链省略了“对方先行反应”。
8. B2.1：徒手接触帧借用了兵器词汇。
9. B2.2：重量传递链缺少蹬地/髋部旋转。
10. B3.1：剑斗接触帧写成“砍中身体”。
11. B3.2：交剑没有杠杆关系。
12. B4.1：Boss 体型只靠“几米高”而没有惯性刹车。
13. B4.3：阶段转换写成“更愤怒/更强”。
14. C1：法术没有可追踪来源和路径。
15. C2：对轰两侧蓄力外观不可区分。
16. D1：场景锚定只有氛围形容词。
17. E3：变身写成“全身同时变化”。
18. E5：多角色同框差异不够一目了然。

---

#### 不合格写法 → 合格写法（精选 15 条）

| 不合格 | 合格 |
|---|---|
| “不要换边” | “冷色刃光始终在画面左侧，暖色始终在右侧” |
| “不要发光爆炸” | “风压先把衣料压平，瓦片震松弹起，无火光” |
| “完整保留角色” | “保留同一张椭圆脸、同一肩长赤褐色左分缝发型、同一灰色针织毛衣领口与细金链” |
| “参考图风格不要带进来” | `<Picture 1>` 设为 `weak_reference`，仅借色调，不迁移构图与光照 |
| “他打出一拳” | “后脚蹬地，髋先于肩旋转，右拳抵达腹部，拳面将皮肉压出凹陷” |
| “剑砍中身体” | “两把剑在中段刃对刃接触，steel-on-steel，火花悬停” |
| “两剑相抵” | “防守方通过交剑向下施加压力，进攻方剑尖被压偏中线，防守方后脚碾地” |
| “Boss 很巨大” | “翻倒矿车只到 Boss 膝盖，巨斧砍入地面后 Boss 必须踏出一脚才能制动” |
| “Boss 进入第二阶段” | “巨斧刃口出现缺口，Boss 将断斧掷出，场地边缘矿架在切镜后第一帧已倒塌” |
| “一团光出现” | “冷色射线从右掌射出，沿碰撞轴线推进，在画面中央偏上的中点与暖色球体相遇” |
| “冲击波向四面八方扩散” | “冲击波从碰撞中点沿垂直于轴线的方向径向释放，形成环形波前” |
| “温馨的厨房” | “绿色窗户在左，黑色烤箱居中于瓷砖墙面，橡木长凳在右前方，暖钨丝光从左上方来” |
| “光线很好” | “硬直射阳光从右上方来，阴影边缘清晰，湿地面拉长反射” |
| “她仍然站在那里” | “the woman with shoulder-length auburn hair and a grey knit sweater 仍然站在原位置” |
| “全身同时亮起盔甲” | “霓虹蓝光从右手掌心开始，沿前臂向上蔓延，经腰部→躯干→肩甲→头盔闭合” |

---

**四个核心分类的模板库到此完整，加上这张总检查清单，已经可以覆盖从单条提示词撰写到提交前核对的完整流程。** 接下来你可以选：① 把某个子类展开成**一条完整可粘贴的提示词**（如“徒手·以小打大”“剑斗·居合”“法术·召唤兽成形”“人物·黑化过渡”）；② 做一个**跨分类实战模板**（如“能量剑交锋”或“雨夜追逐”的完整六段式）；③ 针对某个具体场景，我帮你**按检查清单逐项过一遍**并指出需要修改的地方。告诉我选哪个。

**第九篇：台词规范（台词绑定 / 音色一致性 / 乱语抑制）**

台词和画面、动作的根本区别在于：画面错了可以“看起来还行”，台词错了就是**不可用的硬伤**。H3的台词翻车高度集中于两个源头：**台词没有被绑定到正确的说话人**，以及**音色没有从参考音频被正确继承**。前者导致“台词安错人”或“角色乱编词”，后者导致同一个人在不同镜头里换了声音。本规范围绕这两个问题展开，术语和模板与前面八篇的六段式结构对齐。


#### 一、台词语法：`<d>`标签与`(Sx)`ID

##### 1.1 核心规则：台词必须被`<d>`标签框住

H3 训练时用一对专门的标记来区分“台词”和“描述”：`<d>` 开始，`</d>` 结束。**标签内的字被逐字念出来，标签外的字被当作描述**。这是台词乱语的第一大病因：把台词写成描述句，模型会生成“有人在说话”的行为，但具体说什么由它自己编。

> ✗ 她说自己刚收到这个杯子、真的太喜欢了。
>
> ✓ (S1) says: `<d>[中文] 我刚收到这个杯子，真的太喜欢了。</d>`

对照测试显示，标记版被语音识别逐字命中，而叙述版出现了“杯子”变成“衣服”、开头吞字、多出两个字等问题。

**硬规则**：`<d>` 内部**只放语言标签和台词原文**，不放任何表演说明、动作描述、情绪词。说话人的身份、ID、动作和说话方式**一律写在 `<d>` 外面**。

##### 1.2 说话人ID：`(Sx)`的分配与复用

每一个会说话、唱歌或发出画外人声的主体，都必须有一个**稳定的说话人ID**，格式为 `(S1)`、`(S2)`，按第一次发声的顺序分配。同一个角色在**整条提示词的所有镜头中必须复用同一个ID**，不能在中途更换编号，也不能用“她/他”代替。

**不发声的角色不给ID**。只有实际开口的主体才分配 `(Sx)`，旁观者、背景人群、不说话的英雄不占用说话人编号。

**说话人短语的写法**：ID 前面必须有一个**可读的说话人描述**，包含音色特征（音高、音质、口音、情绪），而不是只写一个孤零零的 `(S1)`。

```
The woman with a warm, low alto (S1) says: <d>[中文] 我们天亮出发。</d>
```

音色描述放在说话人短语里，是**台词层**的音色控制；如果同时使用参考音频，参考音频是**信号层**的音色控制，两者应当一致，不能互相矛盾。

##### 1.3 逐字原文：不允许改写、翻译、概括

`<d>` 内部的台词必须是**逐字原文**。官方指南的措辞是：台词的每一行都必须逐字给出，**从不翻译、不改写，保留标点**。概括、转述、意译都会让模型失去“该说什么”的约束，退回到自己编词。

**禁入清单**：
- “他说了一句关于雨的话”——模型会生成一段关于雨的即兴台词，而不是你要的那句。
- 把中文台词翻译成英文再放进去，除非目标就是英文口型。
- 在 `<d>` 内加省略号 `…` 或 `...`。省略号会损害语音可懂度，应替换为逗号或句号。


#### 二、音色一致性：`<Audio N>`与保留标记

##### 2.1 声音一致性不是“声纹模块”，是三层机制的叠加

H3 的声音一致性依赖三件事同时成立：① 音视频在同一个 packed 序列里被同一个 Transformer 联合去噪（结构上同源）；② 参考音频以 `<Audio N>` 条件进入上下文，用 `(Sx)` 绑定到人（身份上绑定）；③ 单次生成内的原生多镜头让一段台词跨切点不断（时间上连续）。

**超出单次生成 4—15 秒的跨调用一致性，官方没有机制**。如果一条台词需要跨多次生成保持同一音色，只能靠**重复上传参考音频 + 重复描述音色 + 固定 `(Sx)`** 来工程性弥补，这不是模型的原生保证。

##### 2.2 音色参考的四种保留标记

音频参考的 `retention_analysis` 使用**独立的固定枚举**，与视觉参考的枚举不同。在需要“音色一致但说新台词”的场景中，主要使用 `reference` 标记。

| 标记 | 含义 | 适用场景 |
|---|---|---|
| **fully_copy** | 整段源音频1:1作为目标视频的完整最终音轨 | 完全保留原声，不生成新台词 |
| **partially_copy** | 只复制部分时间线/部分音层，或复制后增删替换 | 部分保留原声，部分替换 |
| **reference** | 不直接复制信号，**只参考音色、节奏、台词内容或声音质感** | **音色克隆 + 新台词**的标准写法 |
| **weak_reference** | 只保留类别或氛围上的宽泛相似 | 只借“年轻女声”这类类别相似性 |



**“音色参考 + 新台词”的标准写法**：

```
retention_analysis:
<Audio 1>: reference — the target speaker follows <Audio 1>'s voice timbre and measured delivery without copying the original signal.
```

`<Audio 1>` 是音色来源，`(S1)` 是目标说话人，两者在 `detailed_description` 中通过同一个 `(S1)` 绑定：`<Audio 1>` 定义的是“这个ID听起来像什么”，`(S1)` 定义的是“谁在说话”。**不得在音频定义里另起编号**。

##### 2.3 音色一致性的“三重绑定”检查

一条使用音色参考的台词，必须同时满足三项绑定，缺一项音色就可能漂移：

1. **`<Audio N>` 的 retention 是 `reference`**，且写明“只参考音色、不复制原信号”。
2. **说话人 ID 与音频定义中的主体是同一个 `(Sx)`**，不能在音频段用 `(S1)`、在台词段用 `(S2)`。
3. **`detailed_description` 中的说话人短语包含音色描述**（音高、音质、语速），与参考音频的听感一致，而不是只写“她说”。

**不要写“参考音频不要变”“必须克隆”这类控制语句，也不要手动补 `<Audio N>`**。音色控制通过固定的枚举标记和 ID 绑定完成，散文式的“不要变”在 H3 中没有可执行约束。


#### 三、时长与语速：台词长度必须被预算

##### 3.1 字数决定语速，而不是片段时长决定语速

H3 的语速由**词数**驱动，不是由片段长度驱动。一条经验规则是：模型在任意片段中大约有 57% 的时长在说话，而**22 个词是清晰的（约3.3词/秒），28个词是上限，34个词太快**。

中文语速的参考区间：**克制、停顿多的台词约2.5—3.5字/秒**；**急促、连珠炮式的台词约5.5—7字/秒**。如果台词密度过高，正确的做法是**拆到下一段镜头**，而不是在同一个镜头里硬塞。

##### 3.2 时长预算公式

英文的快速估算：`词数 / 3.3 / 0.57 ≈ 秒数`。22词约等于12秒的片段。如果片段只有5秒，台词应控制在**12—15词**左右；6秒对应15—18词；8秒对应20—24词。

**中文的快速估算**：按目标语速档位选取字/秒。例如，克制语速取3字/秒，5秒片段的安全台词量约为**12—15字**；标准语速取4—5字/秒，5秒约为**20—25字**。**宁少勿多**，台词说完后要留一个气口，避免被切掉。

##### 3.3 说话镜头的景别约束

**会说话的角色，景别不应宽于中近景（medium close-up）** 。脸部越大，口型越可读；中景可以掩盖一定的同步误差，但**特写会放大任何时间错位**。说话镜头中角色应保持静止或仅轻微移动，行走、转身、全身动作应放在**不说话的镜头**里，因为没有口型同步可以丢失。

这条规则与口型精度的语言差异有关：H3 对非英语语言的口型精度本身低于英语，**提示词无法完全修复这一点**，能做的只是用景别和台词长度来降低暴露风险。


#### 四、乱语抑制：症状诊断与硬性修法

##### 4.1 五种症状与对应修法

| 症状 | 直接原因 | 修法 |
|---|---|---|
| **台词含糊、听不出字** | 台词没有放进 `<d>`，或放在了描述句里 | 改用 `<d>[语言] 逐字原文</d>` |
| **开头半秒杂音** | 片段开始时声音先于台词“预热” | 在台词前留一个极短的气口，或让第一个镜头以动作/环境声起拍，台词稍后进入 |
| **台词说完还在编** | 片段时长超过台词所需，模型用即兴语音填充空轨 | **缩短片段**或**加长台词**，使台词恰好覆盖说话窗口 |
| **表演说明被念出来** | 把“温暖、自信的声音”写在了 `<d>` 内部 | 表演说明移到 `<d>` **外面**的说话人短语中 |
| **台词安错了人** | 说话人 ID 不稳定，或台词放在了错误镜头的 `<d>` 里 | 每个镜头内只给实际说话的 `(Sx)` 分配台词，ID 全程复用 |

##### 4.2 结尾抑制短语（本地权重端/ComfyUI）

如果使用本地权重或 ComfyUI 工作流，**写自由文本是“台词乱语”的直接病因**，必须切换到 Ref2VA 模式并使用结构化语法。在此前提下，可以在提示词**末尾**追加一行抑制短语，将非台词类的人声倾向压到最低：

```
(speech, talking, spoken words, dialogue, narration, voice over, says, blathering, babbling, mumbling, saying, speaks, narrative, explains, narrator, voiceover, narration, off-screen voice, announcer:-1@a-)
```

这个短语的用途是**去除不需要的“说话行为”**，把它替换为中性的发声。它**不会阻止正常台词**——正常台词仍然通过 `<d>` 标签生效。注意：如果同时使用了参考音频，这个方法的有效性可能下降，参考音频应尽量保持在**90帧以内（约3—4秒）**。

##### 4.3 画外音的特殊写法

画外音（旁白、内心独白、不在画面中的说话人）必须**显式写出“off-screen”**，并同时声明**嘴唇闭合**，否则模型可能让画面中的角色开口，或者让画外音“长”在错误的角色身上。

标准写法：

```
The narrator (S3) says in an off-screen voiceover, while the on-screen character's lips remain completely closed: <d>[中文] 那天之后，他再也没有回来。</d>
```

旁白声音如果使用音色参考，同样走 `<Audio N>` 的 `reference` 绑定，`(S3)` 是旁白的独立 ID，不与画面中任何角色的 ID 混用。


#### 五、台词六段式模板（音色参考 + 新台词，单镜头）

以下模板将台词控制嵌入已有的六段结构。以“女性角色对镜头说一句中文台词，音色来自 `<Audio 1>`”为例。

##### 第 1 段：subject_definitions

```
<Subject 1>：说话的女性角色。身份锚定：椭圆脸、高颧骨、肩长赤褐色左分缝发型、灰色针织毛衣、细金链。
<Audio 1>：<Subject 1> 的音色参考源。只参考音色、语速和声音质感，不复制原音频中的台词内容。
<Picture 1>：仅提供 <Subject 1> 的脸部、发型和服装锚点，不提供姿势、构图、光照或背景。
```

##### 第 2 段：summary

```
<Subject 1> 在中近景中对镜头说出一句中文台词。台词使用新文案，音色继承 <Audio 1> 的音色和语速，不复制原音频内容。
```

##### 第 3 段：retention_analysis

```
<Subject 1>：fully_preserved — 保留椭圆脸、高颧骨、肩长赤褐色左分缝发型、灰色针织毛衣、细金链。
<Audio 1>：reference — the target speaker follows <Audio 1>'s voice timbre and measured delivery without copying the original signal. 只参考音色、语速和声音质感，台词内容由本提示词提供。
```

##### 第 4 段：detailed_description（台词只出现在它被听到的镜头里）

```
[Shot 1｜中近景｜固定机位｜胸部以上，脸部清晰可读]

<Subject 1> 静止站立，视线朝向镜头，嘴唇闭合。她的姿态自然，没有行走或转身动作。

The woman with a warm, slightly breathy mid-range voice (S1) says: <d>[中文] 你来了。剑等你好久了。</d>

台词结束后，她的嘴唇闭合，画面停留一个短暂的气口，镜头不切换。
```

##### 第 5 段：overall_soundscape

```
安静室内底噪。台词开始前有极短的环境声起拍，没有杂音预充。台词结束后，底噪继续存在，没有被即兴语音填充。没有其他人的说话声。
```

##### 第 6 段：non_diegetic_music

```
None.
```


#### 六、台词篇锚定禁入清单（提交前逐项核对）

1. **台词是否在 `<d>` 标签内**？标签内是否**只有语言标签和逐字原文**，没有表演说明、动作描述或情绪词？标签外的散文台词会导致乱语或即兴编词。
2. **说话人 ID 是否稳定且唯一**？同一个角色是否在所有镜头中复用**同一个 `(Sx)`**，没有中途换号或用“她/他”代替？不发声的角色是否**没有**被分配 ID？
3. **是否写了逐字原文**？有没有“他说了句关于X的话”这类概括？有没有在 `<d>` 内使用省略号（`…`/`...`）？
4. **使用音色参考时，`<Audio N>` 的 retention 是否为 `reference` 且写明“只参考音色、不复制原信号”**？是否同时写了“参考音频不要变”这类无约束力的控制语？
5. **`<Audio N>` 绑定的 `(Sx)` 是否与台词段的说话人 ID 一致**？音频定义里有没有另起编号？
6. **台词长度是否匹配片段时长**？英文是否超过 28—34 词的硬上限？中文是否按 2.5—7 字/秒的语速档位做了预算？台词说完后是否留有气口？
7. **说话镜头的景别是否宽于中近景**？是否让说话角色同时行走/转身/做全身动作？这些会放大口型误差或直接丢失同步。
8. **画外音是否显式写了 `off-screen` 并声明嘴唇闭合**？旁白的 `(Sx)` 是否独立于画面角色？
9. **是否在本地权重端写了自由文本**？本地/ComfyUI 工作流中，自由文本是台词乱语的结构性病因，必须使用结构化语法。
10. **如果出现不需要的人声**，是否在提示词末尾使用了抑制短语？抑制短语是否放在**所有内容之后**，且没有与正常台词的 `<d>` 冲突？


#### 七、台词控制的最小可行流程

如果只需要一条可用的台词，按以下顺序执行：

**① 确定模式**：需要音色克隆或对口型 → Ref2VA；不需要音色参考、只用描述性音色 → T2VA/I2VA 也可以，但音色稳定性弱于 Ref2VA。

**② 分配 ID**：每个实际开口的主体一个 `(Sx)`，按第一次发声顺序编号，不发声者不给。

**③ 写说话人短语**：`(Sx)` 前面放音色描述（音高、音质、语速、口音/情绪），这些**全部在 `<d>` 外面**。

**④ 写 `<d>`**：`<d>[语言] 逐字原文。</d>`，内部不放任何描述，不用省略号。

**⑤ 算长度**：按语速档位估算字数，确保台词能在说话窗口内说完并留气口；超了就拆镜头或缩短台词。

**⑥ 定景别**：说话镜头不宽于中近景，角色静止或仅轻微移动。

**⑦ 绑音色（可选）**：`<Audio 1>: reference — ... without copying the original signal`，`(S1)` 与音频定义主体一致。


**下一篇你可以选**：① 把台词规范与前面某一篇做**跨分类组合模板**（如“打斗中的喊招/台词”“Boss战中的阶段转换台词”“法术咏唱/结印台词”）；② 针对一个具体的台词故障（如“台词安错人”“说完还在编”“音色每镜不同”）做**逐项诊断和修法**；③ 整理一份**台词专用的提交前检查卡**，单独抽出最致命的 8—10 项。告诉我优先做哪个。


**第十篇：语速控制（词数驱动 / 时长预算 / 节奏提示 / 避坑）**

H3 的语速不是由“片段有多长”决定的，而是由**台词里有多少词**决定的。模型在任何片段中大约只有 57% 的时长在说话，剩下的 43% 留给气口、环境声、动作和静默。这意味着：给 5 秒的片段塞 20 个词，模型不会“说快一点”，它会**压缩、吞字、赶在最后一帧前结束，或者干脆在音频里生成含糊的杂音**。语速控制的第一原则是：**先算词数，再定片段长度，而不是反过来。**


#### 一、核心机制：词数驱动，不是时长驱动

##### 1.1 英文语速的三条硬数字

来自官方训练结构和社区验证的共同结论：

| 词数 | 语速 | 可懂度 |
|---|---|---|
| **22 词** | 约 3.3 词/秒 | **清晰**，有气口 |
| **28 词** | 接近上限 | **勉强**，气口被压缩 |
| **34 词** | 超过 5 词/秒 | **太快**，吞字、含糊 |

**片段长度公式**：`词数 / 3.3 / 0.57 ≈ 秒数`。22 词约等于 12 秒的片段，这也解释了为什么 H3 的 4—15 秒片段窗口里，**最舒服的台词量是 22 词上下**。

##### 1.2 中文语速的参考区间

中文没有像英文那样被官方给出公式化的数字，但社区实践收敛在两个可操作的区间：

- **BeefTV 的 H3 技能文档**给出的参考是：**中文约 4—5 字/秒**，并且明确要求“语速与镜头秒数匹配（**留出起止气口**）”。
- **OrcaRouter 的 H3 指南**给出的经验规则更保守：**每五秒片段中的台词控制在一到两句话**，台词过长会导致语速仓促、音频超出最后一帧、口型同步吃力。

把这两条放在一起，中文的**安全预算**大致是：**5 秒片段 ≈ 15—22 字**（按 3—4.4 字/秒估算，并留出气口）。如果台词明显超过这个量，正确的做法是**加长片段或拆到下一镜**，而不是让模型“说快一点”。

##### 1.3 说话窗口不是片段全长

模型只在大约 57% 的片段时长里说话，剩余时间用于气口和环境声。更精确地说，社区工作流中还观察到，**链式风格在每个块中会花掉大约 5 秒在重放、气闸和稳定上**，所以实际可说话的跨度比片段总长还要短。这意味着预算时不能拿“片段长度”当说话窗口，要按**片段长度 × 0.57** 来估算。


#### 二、提示词层面的语速控制：写“节奏”，不写“快/慢”

H3 不会因为你在提示词里写“speaks slowly”就精确地放慢 20%。语速在提示词层面能控制的，是**说话人短语中的节奏描述**和**台词内部的气口设计**，而不是一个可标定的速度参数。

##### 2.1 在说话人短语中写节奏，而不是在 `<d>` 里写

节奏描述的位置是**说话人短语**，紧挨着音色描述，在 `<d>` 标签**外面**。可用词汇包括：`slowly`、`measured`、`brisk`、`clipped`、`with deliberate pauses`、`in a hurried whisper`。

```
The woman with a warm, low alto and a measured, unhurried delivery (S1) says: <d>[中文] 我们天亮出发。</d>
```

**禁入**：不要在 `<d>` 内部写“慢慢地说”“急促地”——`<d>` 内部只放语言标签和逐字原文，表演说明写在标签外。

##### 2.2 气口的写法：把停顿放进台词，而不是指望模型自己停

模型不会自动在标点处给出足够的停顿。**可控的气口**有两种写法：

**写法 A：用句号和逗号制造自然的气口**。句号后的停顿通常长于逗号。如果一句话内部需要明显的节奏断点，用逗号或分句，而不是连续的长句。

**写法 B：在台词结束后留出一个动作节拍**。社区工作流的标准做法是：**台词结束后至少留出一个气口，确保台词不被切掉**。在 `detailed_description` 中，台词结束后写一个**非语言的短暂动作**（嘴唇闭合、呼吸、视线微移），而不是立刻切镜或让下一句开始。

```
(S1) says: <d>[中文] 你来了。剑等你好久了。</d>
台词结束后，她的嘴唇闭合，画面停留一个短暂的气口，镜头不切换。
```

##### 2.3 景别与语速的可读性

说话镜头的景别**不应宽于中近景**。景别越宽，脸部越小，口型可读性越低，语速偏快时吞字和不同步会越明显。如果一条台词必须在宽景中说完，**优先缩短台词或加长片段**，而不是试图用景别掩盖语速问题。


#### 三、ComfyUI / 本地工作流的 pace 控制（有词汇，无标定）

在 ComfyUI 的 H3 音频工作流中，有一个专门的节点 `MiniMaxH3SpeechPerformanceT8`，提供 **pace** 字段，取值为五档枚举：**`very_slow` → `very_fast`**，中间是 `natural`。

**但这个节点自己明确声明这些控制是“uncalibrated”的**：`very_fast` 不保证是两倍速，`high pitch` 可能改变的是音色而不是音高。它**不是滑块**，而是**写进 speech plan 的“导演笔记”**，最终仍然作为提示词方向被模型阅读。

**可操作的使用建议**：
- 只在需要**方向性调整**时使用 pace 枚举（例如把 `natural` 改为 `slow` 来获得更从容的读法），**不要指望用它做精确的时长对齐**。
- 如果片段时长已经确定、台词长度也已经确定，**pace 枚举不能替代词数预算**。先算词数，再用 pace 微调感觉。
- `nonverbal_direction` 字段可以用来写 `inhale sharply before the line` 或 `trail off at the end`，这是 pace 之外真正能改变“听感节奏”的自由文本输入。


#### 四、语速相关的典型故障与修法

| 症状 | 直接原因 | 修法 |
|---|---|---|
| **语速仓促、吞字** | 词数超过片段的说话窗口（词数 / 3.3 / 0.57 > 片段时长） | **加长片段**或**删减台词**，不要试图用“说得慢一点”修复 |
| **台词说完还在动嘴** | 片段时长超过台词所需，模型用即兴语音或嘴部动作填充空轨 | 缩短片段，或让台词**恰好覆盖说话窗口**，并在结束后留一个气口 |
| **台词被切掉、最后一个词消失** | 台词结束得太靠近片段末尾，没有留出气口 | 台词结束后**至少留一个短节拍**再结束片段 |
| **口型在语音停止后仍在继续** | 台词长度与片段长度不匹配，音频先于画面结束或反之 | 按词数预算重新对齐；如果仍然漂移，**缩短台词或简化场景**，而不是堆更多指令 |
| **中文台词听起来像“赶火车”** | 按英文的 22 词标准直接套用到中文，或没有留出中文所需的起止气口 | 按 **4—5 字/秒**估算中文，并明确写出起止气口 |
| **fps 不是 24 时口音/语速感发生偏移** | 改变 fps 会**可听地改变口音和节奏感** | **保持 fps 24**，不要用其他帧率做“提速” |
| **链式工作流中台词总是不够用** | 链式风格每块会花约 5 秒在重放/气闸/稳定上，可说话窗口比片段短 | 按**实际可说话跨度**而不是片段总长来预算台词 |


#### 五、语速控制的提交前检查清单

1. **是否先算了词数/字数，再定片段长度？** 英文是否在 22 词清晰线附近、不超过 28 词？中文是否在 4—5 字/秒的区间内、并留出了起止气口？
2. **说话窗口是否按片段 × 0.57 估算，而不是按片段全长估算？** 链式工作流是否扣除了每块约 5 秒的重放/气闸开销？
3. **节奏描述是否写在说话人短语里，而不是 `<d>` 内部？** 是否使用了 `measured` / `slowly` / `with deliberate pauses` 这类**方向性**词汇，而不是期望精确的倍速？
4. **台词结束后是否留出了气口？** 是否写了一个嘴唇闭合、呼吸或视线微移的短节拍，避免台词被切掉或被即兴语音填充？
5. **说话镜头的景别是否宽于中近景？** 如果台词偏长，是否优先缩短台词或加长片段，而不是靠宽景掩盖？
6. **ComfyUI 工作流中是否误把 pace 枚举当成了精确时长控制？** pace 是“导演笔记”，不是标定滑块；精确对齐仍然靠词数预算和片段长度。
7. **fps 是否保持 24？** 非 24fps 会可听地改变口音和节奏感。
8. **口型漂移时，是否先缩短台词或简化场景，而不是增加更多指令？** 堆叠指令很少能修复时长问题。


**语速控制的核心可以压缩成一句话：台词的长度由词数决定，片段的长短去适配台词，而不是让台词去适配片段。** 提示词层面的“节奏词”和 ComfyUI 的 pace 枚举只能做方向性的微调，真正决定语速的是**你塞了多少字进多长的说话窗口**。

**下一篇你可以选**：① 把语速控制和台词规范合并成一份**台词提交前检查卡**（最致命的 10 项，逐项核对）；② 针对具体场景（如“打斗中的喊招”“Boss 战阶段台词”“旁白/画外音”）展开**带语速预算的完整台词模板**；③ 做一份**中文台词长度速查表**（按 4/5/6/8/10 秒片段分别给出安全字数区间和示例）。告诉我优先做哪个。


**第十一篇：中文台词长度速查表（按片段时长 × 语速档位）**

这张表只回答一个问题：**给定片段时长，在给定语速档位下，安全的可发音字数是多少。** 超过上限不会“说快一点”，而是进入“赶——但完整”的区间；再超，进入**静默截断**——台词后半段直接消失，接口不报错，只有回听才发现。


#### 先定基准：H3 的中文自然语速不是“经验值”，是 4.1 字/秒

社区实测给出的 H3 中文自然语速是**约 4.1 字/秒**，5 秒镜头的自然容量约**20 字**。超过这个值，模型不会拒绝执行，但会**加速**；加速到一定程度后，超出部分**根本不发声**。

因此本表把“安全区间”定义为**自然语速及以下**，把“快念区间”单独列出并标注风险。**日常默认应该落在自然区间**；快念区间只用于**短促、情绪驱动的台词**（逼问、惊呼、抢话），且只建议在**不超过 6 字/秒**的范围内使用。


#### 语速档位的字数系数

本表使用三档，每档一个“字/秒”系数，直接乘片段时长得到字数上限：

| 档位 | 系数（字/秒） | 听感 | 适用场景 | 风险 |
|---|---|---|---|---|
| **保守档** | **2.5—3.0** | 从容、有气口、句间停顿充足 | 金句、遗言、威慑、需要“一个字一个字落地”的台词 | 无；但可能显得拖 |
| **自然档（H3 默认）** | **3.5—4.1** | 正常对话，不赶不拖 | 绝大多数文戏、信息交代、人物对峙 | 无；**这是本表的默认档** |
| **快念档** | **5.0—6.0** | 明显加速，气口被压缩 | 逼问、争吵、抢话、短促命令 | **仅限短句**；超过 6 字/秒需要显式授权，且口型可能漂移 |

**标点不计入字数，但占用时间。** 顿号/逗号约 0.1—0.3 秒，句号/感叹/问号约 0.3—0.6 秒。下表给出的字数**只数可发音汉字**，如果台词里标点多，实际可用字数要**再降一档**。


#### 速查表：4—10 秒的安全字数区间

下表每格是**可发音字数**。**加粗**为自然档的推荐值（默认使用）；括号内为保守档的更低值（需要从容感时使用）。

| 片段时长 | 保守档 2.5—3.0 | 自然档 3.5—4.1（**默认**） | 快念档 5.0—6.0（**仅限短句**） |
|---|---|---|---|
| **4 秒** | 10—12 字 | **14—16 字** | 20—24 字（风险：接近“赶”的边界） |
| **5 秒** | 12—15 字 | **18—20 字** | 25—30 字（**不建议超过 25**） |
| **6 秒** | 15—18 字 | **21—24 字** | 30—36 字（风险：容易吞字） |
| **7 秒** | 17—21 字 | **25—28 字** | 35—42 字（**接近截断阈值，慎用**） |
| **8 秒** | 20—24 字 | **28—32 字** | 40—48 字（**不建议**） |
| **9 秒** | 22—27 字 | **32—36 字** | 45—54 字（**不建议**） |
| **10 秒** | 25—30 字 | **35—41 字** | 50—60 字（**不建议**） |

**“不建议”的含义**：不是绝对不能用，而是这个区间的台词在 H3 中**大概率出现吞字、口型漂移，或者触发静默截断**。如果剧情确实需要快念长句，正确的做法是**拆镜**，而不是加字。


#### 不同片段时长的示例台词（按场景类型）

以下示例**全部按自然档字数**撰写，并给出可发音字数。示例贴合本模板库前面篇章的场景，可以直接替换进对应的六段式模板。

##### 4 秒（自然档：14—16 字）

**剑斗 · 交剑后的低声对峙**（15 字）：
> “你的剑，比你的眼睛诚实。”

**法术 · 结印完成时的短促宣言**（14 字）：
> “阵成了。你走不出这个圈。”

**人物 · 特写中的一句冷语**（16 字）：
> “我认得你。三年前，北门。”

##### 5 秒（自然档：18—20 字）

**Boss 战 · Phase 1 窗口期的英雄自语**（19 字）：
> “它每次劈完，都要用左脚刹车。”

**徒手 · 连续组合前的短句**（18 字）：
> “别退。你一退，他就压上来了。”

**场景 · 空镜先声（声桥）的画外人声**（20 字）：
> “……你说他到底知不知道，那把剑是谁的。”

##### 6 秒（自然档：21—24 字）

**剑斗 · 交剑中的杠杆争夺**（23 字）：
> “你压得越低，你的中线就丢得越快。”

**法术 · 对轰僵持阶段的施法者台词**（22 字）：
> “再撑三息。三息之后，他的右手会抖。”

**人物 · 黑化过渡中的自白**（24 字）：
> “我不是变了。我只是把一直藏着的那面，翻过来了。”

##### 8 秒（自然档：28—32 字）

**Boss 战 · 阶段转换后的英雄判断**（30 字）：
> “斧子缺了口，他不会再横斩。下一次是掷出来，或者砸地。不管哪种，我只有一拍的时间。”

**场景 · 雨夜追逐中的喘息台词**（28 字）：
> “别回头。后面的脚步声不是人，它每一步的间隔都一样，它在数我们的步数。”

**人物 · 变身完成后的第一句话**（31 字）：
> “盔甲合上的时候，我听见了。它不是给我力量，它是在等我习惯疼。”

##### 10 秒（自然档：35—41 字）

**法术 · 召唤兽成形过程中的完整咏唱**（38 字）：
> “以血为界，以名为契。你从火里来，就回到火里去。我不命令你，我只问你一句：那边的风，是不是比这里暖。”

**Boss 战 · Phase 2 前的完整对峙台词**（36 字）：
> “你砍断了桥，以为我过不来。但你忘了一件事：我从一开始，就没打算从桥上走。”

**人物 · 长镜特写中的一段自述**（40 字）：
> “他们说黑化是丢了魂。不对。黑化是魂还在，只是它终于不再替你撒谎了。你现在看见的，是它本来的样子。”


#### 快念档的可用示例（只用于短句，且标注风险）

快念档**不应成为默认**。如果剧情确实需要，只建议在**4—5 秒内、不超过 22 字**的范围内使用，且台词内容应该是**逼问、命令、惊呼**，而不是信息密集的长句。

**5 秒 · 快念档（约 22 字，5 秒内说完）** ：
> “别动别动别动——你脚下那块砖是松的。”

**4 秒 · 快念档（约 18 字，逼问）** ：
> “谁让你来的？说。我只数一声。”

**风险提示**：快念档的台词在 H3 中**口型漂移概率明显高于自然档**。如果必须使用，说话镜头的景别**不要宽于中近景**，并且台词结束后**至少留一个短气口**，不要紧贴片段末尾。


#### 超限时的处置顺序

如果台词字数超过了所在时长的自然档上限，按以下顺序处置，**不要反过来**：

1. **拆镜**（首选）：把一句长台词拆到两个镜头，说话人换景别或机位，台词逐字保留。
2. **加长片段**：如果拆镜会破坏连续感，把片段从 5 秒延到 8 秒或 10 秒。实测中 37 字从 5 秒延到 10 秒后，语速从 7.0 降到 4.3 字/秒，恢复自然完整。
3. **删减台词**（最后手段）：只删**信息冗余**，不删情绪落点。不要用“说得快一点”来替代以上任何一步。


#### 速查表使用检查清单

1. **片段时长是否已经确定？** 先在表中找到对应行，锁定自然档的字数上限，再开始写台词。
2. **台词的可发音字数是否在自然档区间内？** 标点不计入字数，但标点多时要主动降一档。
3. **是否默认使用了快念档？** 如果是，问一句：这句台词是否**短到可以在 5 秒内以自然档说完**？能，就降回自然档。
4. **是否超过了 6 字/秒的硬线？** 超过 6 字/秒的台词，H3 的吞字和截断风险显著上升；超过 9 字/秒会**静默截断**。
5. **台词结束后是否留了气口？** 台词不能紧贴片段末尾；至少留一个嘴唇闭合或呼吸的短节拍。
6. **拆镜是否优先于加字？** 超限时第一反应是拆镜，不是“写短一点”或“说快一点”。


**下一篇你可以选**：① 把台词规范、语速控制和这张速查表合并成一份**台词提交前检查卡**（最致命的 10 项，一页纸）；② 针对**多角色对话**（正反打、抢话、重叠）做一篇台词绑定与轮次规范；③ 针对**旁白/内心独白**做一篇独立的长度与音色规范（旁白不占口型，但占时长预算）。告诉我优先做哪个。


**第十二篇：分镜规则（时间轴语法 / 信息预算 / 切镜合法性 / 运镜与轴线）**

分镜在 H3 中不是“后期剪辑”的事，而是**写进同一条提示词里的时间结构**。H3 在单次生成内具备基础分镜能力，会按提示词里的切点自己切。但这不意味着“多写几个镜头”是免费的——**镜头越多，身份漂移、空间断裂和声音拥挤的概率越高**。分镜规则的核心，是在“一次生成能稳定承载多少信息”的边界内，把每一个切点写成**有合法理由的、时间可验证的、空间可对上的事件**。


#### 一、时间轴语法：Shot 1 无时间戳，后续切点严格递增

##### 1.1 硬格式：`[Shot 1]` 不带时间，`[Shot N] At MM:SS.mmm` 带切点

H3 的分镜时间轴**不是按“时间范围”写的，是按“镜头块”写的**。每一个镜头以 `[Shot N]` 标记，但只有第一个镜头没有时间戳；从第二个镜头开始，每个镜头以**一个绝对切点时间**开头，格式固定为 `[Shot 2] At 00:04.500, the camera cuts to...`。

**`[Shot 1]` 不写 `From 00:00.000 to 00:05.000`**，直接写 `[Shot 1]` 然后接景别、主体、动作。切点时间的格式是 `MM:SS.mmm`，毫秒三位，逗号必须是 ASCII 逗号。时间点必须**严格递增、小于片段总时长、与对白和动作所需时间匹配**，且**不在同一瞬间要求多个冲突事件**。

```
[Shot 1] Medium close-up, static. The woman with a low alto (S1) says: <d>[中文] 你来了。</d>
[Shot 2] At 00:03.500, the camera cuts to a wide shot of the corridor. She walks away.
```

##### 1.2 时间戳的含义：切点，不是动作时长

时间戳标记的是**新镜头从哪一刻开始**，**不是这个动作要持续多久**。写 `At 00:03.500` 的意思是“从 3.5 秒起切到这个镜头”，而不是“这个镜头持续到 3.5 秒”。因此，写完之后要**反过来检查**：从这个切点到下一个切点之间的时间段里，动作**真的做得完吗**？四秒内让人物穿过房间再坐下是合理的；四秒内让他进门、脱外套、烧水、接电话、走到窗边、坐下、说台词再反应，动作一定会丢。


#### 二、信息预算：一次生成能承载几个镜头

##### 2.1 15 秒内的镜头数启发式

以下不是官方硬限制，是工程上反复验证的稳定区间：

| 镜头数 | 适用结构 | 稳定性 | 主要风险 |
|---|---|---|---|
| **1 镜** | 产品动作、情绪表演、首尾帧过渡 | 最高 | 无切点，但长镜内容易漂移 |
| **2 镜** | “建立—结果” | **通常最稳** | 几乎无空间断裂风险 |
| **3 镜** | “建立—行动—反应” | 可用 | 需要严格维护轴线与锚点 |
| **4 镜及以上** | 不建议在单次生成中使用 | **低** | 身份漂移、空间断裂、声音拥挤 |

**“~3 shots in 10 s”** 是另一个可用的经验上限；**4 个以上镜头**在 15 秒内已经进入高风险区。如果剧情确实需要 4 镜以上，正确的做法是**分段生成**：把连续的 2—4 个镜头合成一段 5—15 秒的素材，板块之间用参考图或首尾帧衔接，而不是在一条提示词里硬塞。

##### 2.2 每镜只承载一个主要动作目标

**每个镜头最好只有一个主要动作目标**；多个次要动作必须服务于同一个目标。**一条 4—6 秒的镜头只安排 1 个主动作节拍；8—12 秒的镜头最多 2 个连续因果节拍**，并写清动作结束后主体停在什么姿态。

> ✗ `[Shot 1] 他推开门，走到桌边，拿起杯子，喝了一口，然后坐下。`
>
> ✓ `[Shot 1] 他推开门，停在门口。` → `[Shot 2] At 00:03.000, cuts to the table. 他拿起杯子，喝了一口。`

镜头不是“把多个动作塞进一个时间窗”的工具。**复杂事件拆镜头**，是分镜预算的第一原则。


#### 三、切镜的合法性：没有新信息的 Cut 是浪费

##### 3.1 切镜必须带来至少一种新信息

**切镜应带来至少一种新信息**：新主体、新空间、新状态、新视角、新时间阶段、关键反应。如果只是**从中景轻微变近**，优先使用 `Push In` 或 `Zoom In`，不要浪费一个 Cut。

**合法切镜的典型场景**：
- **建立 → 结果**：`[Shot 1]` 建立空间，`[Shot 2]` 切到动作的结果。
- **行动 → 反应**：`[Shot 1]` 主体行动，`[Shot 2]` 切到另一主体的面部或身体反应。
- **空间转移**：`[Shot 1]` 在 A 空间，`[Shot 2]` 切到 B 空间，且**切点时间与位移所需时间一致**。

##### 3.2 切镜风格的显式声明

H3 的切镜风格有具体选项，写的时候直接挑：**普通切镜（cut）、叠化切镜（fade）、快切**等。**默认使用硬切（Direct cut）**，因为硬切是“最清晰的默认”；叠化、淡入淡出、划像只在明确需要时使用。不写切镜风格时，H3 倾向于默认硬切，但**显式写出切镜风格**可以减少歧义。

##### 3.3 切点必须避开台词与动作的冲突瞬间

切点**不能在台词中间突然切断一个音节**，也不能在动作的接触瞬间（如打斗的 hit stop 期间）切走。如果一句台词跨 Cut，使用明确的跨镜衔接标记，并让**声音无缝延续**；**不要在两个镜头各复制完整台词**，否则可能读两遍。打斗的六拍单次交锋**原则上不切镜**；如果必须在交锋中切，切点应落在**拍与拍之间**，而不是 hit stop 内部。


#### 四、运镜规范：类型 + 幅度 + 速度，一镜一主运镜

##### 4.1 运镜写成一个自然动作句，不堆标签

运镜的官方结构是**运动类型 + 幅度 + 速度**三个维度。写法是**一个自然动作句**，而不是在句尾堆叠多个运镜标签。

> ✓ `The camera pushes in with small amplitude at slow speed toward the letter in her hands.`
>
> ✗ `cinematic, push in, zoom, pan, orbit, handheld, fast, epic`

**幅度**用 `with small amplitude` / `with large amplitude`；**速度**用 `at slow speed` / `at fast speed`。**不运镜就明确写静态机位**（`Static locked-off shot`），不要留空让模型“自己决定”要不要动。

##### 4.2 一镜一主运镜：禁止在同一镜头内同时推、拉、摇、环绕

**每一个时间段只指定一个主运镜**，次级手持感只作为微小风格。以下组合容易产生不可执行或随机结果：

- 同一时间既 `Static Shot` 又 `Tracking Shot`；
- 一秒内同时推、拉、摇、环绕和翻滚；
- 摄影机向左平移，同时要求主体始终固定在画面最左边，却没有补偿逻辑；
- 硬切后仍要求上一镜头连续的单一物理运镜。

**“避免在同一条 5 秒镜头里同时塞入推、拉、摇、环绕”** 是 BeefTV 规则中的原话。

##### 4.3 运镜类型速查

官方常用运动类型：

| 类型 | 含义 | 适用 |
|---|---|---|
| `Zoom In / Zoom Out` | 机位不动，改变焦距 | 强调细节、压缩感 |
| `Push In / Pull Out` | 相机物理前移/后移 | 情绪推进、揭示空间 |
| `Pan Left / Right` | 固定机位水平摇 | 跟随横向信息 |
| `Truck Left / Right` | 摄影机水平平移 | 保持距离的横向运动 |
| `Tilt Up / Down` | 固定机位垂直摇 | 从脚到脸、地面到天空 |
| `Pedestal Up / Down` | 整体机位垂直移动 | 高度变化、空间揭示 |
| `Arc Shot` | 围绕主体弧线运动 | 英雄展示、关系变化 |
| `Tracking Shot` | 跟随移动主体 | 行走、奔跑、追逐 |
| `Static Shot` | 机位和镜头保持静止 | 数字人、产品、稳定对白 |
| `Shake Slightly / Strongly` | 轻微/强烈震动 | 冲击、灾难、主观紧张 |
| `POV` | 主观视角 | 代入、扫描、观察 |
| `Roll Clockwise / Counterclockwise` | 绕镜头轴旋转 | 失衡、梦境、转场 |


#### 五、空间连续性与轴线：每个 Cut 至少传递一个锚点

##### 5.1 跨镜连续性的“锚点传递”规则

**上下镜头之间必须有衔接——每个镜头至少传递一个锚点**：同一动作方向、同一视线目标、同一道光、同一个道具、同一种轮廓、同一段声音或同一股受力。**禁止无理由跳切**。

**屏幕轴线必须被记录并在跨镜时维护**：人物在左还是右、面朝哪个方向、视线指向哪个对象、主光来自哪侧、门/窗/显示器/桌子的相对位置。跨镜头若改变轴线，**要写明切到反打或新视角**，不要让模型猜。

##### 5.2 正反打：方向相反、机位侧成对

正反打两镜**方向必须相反、机位侧成对**：甲在右肩后朝乙拍，乙就在左肩后朝甲拍。**只写“过肩拍”会得到随机高度与朝向**。正反打不是“两个中景交替”，而是**一组空间关系被切成两个互补的视角**；如果不写清机位侧，H3 可能生成两个同侧镜头，空间关系直接崩塌。

##### 5.3 硬切后的连续性：状态衔接，不是口号

**弱**：`Keep everything consistent.`
**强**：`He remains on the right side of the desk, wearing the same navy shirt; the monitor stays on his left, and the warm window light continues from camera left.`

连续性必须写成**可验证的状态**，而不是“保持一切一致”的口号。每一个 Cut 之后，第一个镜头块里就要**重新声明**上一镜结束时的关键空间状态：人物在屏幕哪一侧、主光从哪边来、道具在什么位置。**不要指望 H3 自动记忆上一镜的空间关系**。


#### 六、首尾帧与转场的分镜规则

##### 6.1 首尾帧模式：两图最适合充当同一镜头的端点

在 FL2VA（首帧 + 尾帧）中，**两张图最适合充当同一镜头的端点**：第一张建立开场的视觉承诺，第二张定义一个合理的目标。**首帧固定为第 0 帧，尾帧固定为目标终点**；提示词应重点描述**两帧之间的连续变化**，而不是重写两帧中已经可见的细节。

**首尾帧模式下，默认只用一个镜头**；“除非真有必要，就用一个镜头；只有在明确需要的时候才用多镜头”。如果一条提示词同时使用首尾帧和多镜头，首帧锚定的是 Shot 1 的起点，尾帧锚定的是 Shot N 的终点，中间的切点仍然按 `At MM:SS.mmm` 写。

##### 6.2 转场类型的显式声明

硬切是默认，**叠化、淡入淡出、划像只在明确需要时写**。如果写叠化/淡入淡出，切点时间的含义仍然是“新镜头开始”，转场过程本身占用的是**切点前后的重叠时间**，需要在动作预算中把这段重叠算进去，否则台词或动作会被转场吞掉。首帧图与尾帧图如果宽高比或主体缩放不一致，需要在生成前**统一画布尺寸、对齐地平线和主体中心点**，否则端点会出现裁切或跳变。


#### 七、分镜篇锚定禁入清单（提交前逐项核对）

1. **`[Shot 1]` 是否写了时间戳（如 `From 00:00.000 to 00:05.000`）**？`[Shot 1]` 必须不带时间戳，后续镜头才用 `[Shot N] At MM:SS.mmm` 写切点。
2. **切点是否严格递增、且小于总时长**？切点不能重复、不能倒退、不能等于或超过片段时长；格式必须是 `MM:SS.mmm`，毫秒三位。
3. **是否把时间戳当成了“动作时长”**？时间戳是**新镜头的开始时刻**，不是这个动作持续多久。写完要反向检查：从切点到下一切点之间，动作做得完吗？
4. **15 秒内是否塞了 4 个以上镜头**？4 镜以上在单次生成中身份漂移、空间断裂、声音拥挤的风险显著上升；优先 1—3 镜，超过就分段生成。
5. **每镜是否只承载一个主要动作目标**？4—6 秒镜只安排 1 个主动作节拍，8—12 秒最多 2 个连续因果节拍；复杂事件必须拆镜头。
6. **每一个 Cut 是否带来了至少一种新信息**（新主体/新空间/新状态/新视角/新时间阶段/关键反应）？如果只是景别稍微变近，改用 `Push In` 或 `Zoom In`，不要浪费 Cut。
7. **同一镜头内是否同时写了推、拉、摇、环绕**？一镜一主运镜；`Static` 和 `Tracking` 不能同时写。
8. **不运镜的镜头是否留空让模型自己决定**？不运镜就显式写 `Static locked-off shot`，不要留空。
9. **每一个 Cut 之后，是否至少传递了一个空间锚点**（屏幕侧、视线方向、主光方向、道具位置）？**禁止无理由跳切**；硬切后不要指望 H3 自动记忆上一镜的空间关系。
10. **正反打是否写明了机位侧**（甲在右肩后拍乙，乙在左肩后拍甲）？只写“过肩拍”会得到随机高度与朝向。
11. **台词跨 Cut 时，是否使用了跨镜衔接标记并声明声音无缝延续**？是否在两个镜头各复制了完整台词（会导致读两遍）？
12. **首尾帧模式下是否默认只用一个镜头**？两图是同一镜头的端点，不是两个镜头的拼接；多镜头只在“真有必要”时使用。


**分镜规则的核心可以压缩成一句话：切点写的是“新镜头从哪一刻开始”，不是“这个动作持续多久”；每一个 Cut 必须换来新信息，换不来就用运镜，不要用 Cut。** 镜头数是信息预算问题，不是剪辑节奏问题——15 秒内 2—3 镜最稳，4 镜以上先分段。

**下一篇你可以选**：① 把分镜规则与前面的“打斗六拍”或“Boss 战阶段切片”合并成**跨分类的分镜时间轴模板**（如“15 秒三镜：建立—交锋—结果”）；② 做一份**分镜提交前的 10 项致命检查卡**（单页，逐项打勾）；③ 针对**首尾帧 + 多镜头**的组合写一篇独立规范（切点与首尾帧锚点如何共存）。告诉我优先做哪个。


**分镜提交前 · 10 项致命检查卡**

这张卡只做一件事：**在提交之前，拦住那些“不报错、但成片会静默失败”的分镜错误。** H3 的分镜错误有一个共同特征——它不会失败，它会渲染。你得到的是一个15秒的片段，第二个镜头从未发生，或者人物在切镜后从画面右侧换到了左侧，而接口没有任何提示。所以这张卡的价值不在于“写得更好”，在于**在渲染之前，用最低成本排除不可用**。

按风险优先级排序：**越靠前，失败越静默、越难在成片里追溯、越需要重写而不是微调。**


#### ☐ 1. `[Shot 1]` 是否带了时间戳？

**不合格**：`[Shot 1] From 00:00.000 to 00:05.000`，或 `[Shot 1] At 00:00.000`。
**合格**：`[Shot 1]` **后面直接接景别、主体和动作，没有任何时间格式**。时间戳只从 `[Shot 2]` 开始。

**为什么排第一**：这是结构性错误。`[Shot 1]` 带时间戳，等于告诉模型“第一镜也有一个切换点”，但切换点本身没有意义，模型可能在第一帧就切走，或者把时间范围当成动作时长来填充。后续所有切点的递增关系也会失去基准。


#### ☐ 2. 从 `[Shot 2]` 起，切点是否严格递增、格式为 `MM:SS.mmm`、且落在片段时长之内？

**不合格**：切点重复、倒退、等于总时长；写成 `[5s-8s]` 的区间而不是单一切点；毫秒位数不对（`00:03.5` 而不是 `00:03.500`）。
**合格**：每个切点是**一个绝对时刻**，不是区间，严格递增，小于片段总时长。

**为什么排第二**：切点是**新镜头从哪一刻开始**，不是动作持续多久。格式错了，模型可能把切点当成“这个镜头要演到这一刻”，导致前一镜的动作被拉长或压缩，切点本身失效。


#### ☐ 3. 每个切点到下一切点之间，动作**真的做得完**吗？

**不合格**：4秒内让人物进门、脱外套、烧水、接电话、走到窗边、坐下、说台词、反应。
**合格**：4—6秒镜只安排**1个主动作节拍**；8—12秒最多**2个连续因果节拍**，并写清动作结束后主体停在什么姿态。

**为什么排第三**：这是“静默失败”最典型的来源。模型不会说“动作太多做不完”，它会**丢掉后面的动作**，或者让人物以不合理的速度滑过空间。你回看成片时以为是“模型没理解”，实际是**时间预算超了**。


#### ☐ 4. 每一个 Cut 是否带来了**至少一种新信息**？

**不合格**：`[Shot 1]` 中景 → `[Shot 2]` 中近景，同一主体、同一空间、同一时刻，只是稍微近了一点。
**合格**：每一个 Cut 至少带来**新地点、新主体、新视角、新状态、新时间阶段、或关键反应**中的一项。只想拉近，用 `Push In` 或 `Zoom In`，不要用 Cut。

**为什么排第四**：无新信息的 Cut 不会“看起来更丰富”，它会让 H3 在切点处**重新生成**一个高度相似但不完全一致的画面，产生身份或光照的微小漂移。Cut 本身变成了噪声源。


#### ☐ 5. 单次生成内的镜头数是否控制在 **1—3 镜**，没有硬塞 4 镜以上？

**不合格**：15秒内排了5—6镜，每一镜都只有一两秒。
**合格**：默认 **1—3 镜**；4镜以上在单次生成中身份漂移、空间断裂、声音拥挤的风险显著上升，应**分段生成**，用首尾帧或参考图衔接。

**为什么排第五**：镜头数不是“剪辑节奏”问题，是**信息预算**问题。H3 在一次生成内能稳定承载的空间关系是有限的；超过3镜，你实际上是在要求它同时维护太多条互不相关的连续线。


#### ☐ 6. 每一个 Cut 之后，是否**显式重述**了上一镜结束时的空间锚点？

**不合格**：`[Shot 2] At 00:03.500, cuts to a close-up of her face.`（没有屏幕侧、没有主光方向、没有道具位置）
**合格**：`[Shot 2] At 00:03.500, cuts to a close-up of her face; she remains on the left side of the frame, the warm window light continues from camera left, the letter stays in her right hand.`

**为什么排第六**：H3 **不会自动记住**上一镜的空间关系。每一个 Cut 之后的第一句话，都是重新建立空间契约的唯一机会。不重述，人物就可能换边，光源就可能翻转，道具就可能消失。


#### ☐ 7. 是否在**同一镜头内**同时写了推、拉、摇、环绕？（一镜一主运镜）

**不合格**：`The camera pushes in while panning right and orbiting around her.`
**合格**：每一个时间段**只有一个主运镜**。不运镜就写 `Static locked-off shot`，不要留空让模型“自己决定”要不要动。

**为什么排第七**：多运镜叠加不会得到“更丰富的镜头运动”，会得到**不可执行或随机选择其中一个**的结果。而且这种失败在预览缩略图中往往看不出来，只有回放时才发现运镜逻辑是乱的。


#### ☐ 8. 台词是否跨了 Cut？如果跨了，声音是否声明了**无缝延续**，且没有在两个镜头各复制一遍？

**不合格**：`[Shot 1]` 说前半句，`[Shot 2]` 又说一遍完整台词；或者切点落在台词中间，但没有任何跨镜衔接声明。
**合格**：台词跨 Cut 时，切点**不在一个音节中间**，且明确写出声音继续，**不要在两个镜头重复完整台词**。

**为什么排第八**：台词跨切点本身是合法的，但缺少声明时，H3 可能把切点读成“这段语音结束了”，然后在第二镜重新开始一句完整的台词，结果是**同一句话被说两遍**，或者后半句被截掉。


#### ☐ 9. 首尾帧模式下，对齐句里的镜头序号是否指向**真正最后一个镜头**？

**不合格**：有2个镜头，但对齐句写 `from [Shot 1] to [Shot 1]`，或单镜头写成了 `Shot 2`。
**合格**：N 是**实际最后一个镜头的序号**。单镜头，两处都是 `Shot 1`；加了切点，尾帧就对 `Shot 2` 或 `Shot N`。

**为什么排第九**：对齐句错了，不会报错，但尾帧会被**静默忽略**或映射到错误的镜头端点。你会在成片末尾看到一个没有抵达的终点，却找不到原因。


#### ☐ 10. 切点是否避开了**动作的接触瞬间**和**hit stop**？

**不合格**：打斗的六拍单次交锋在 hit stop 中间切走，或者在拳面/刃身刚刚接触的那一帧切到另一机位。
**合格**：切点落在**拍与拍之间**，不落在接触帧或打击停顿内部。单次六拍交锋原则上不切镜；必须切时，切在蓄力结束前或恢复开始后。

**为什么排第十**：接触帧和 hit stop 是**因果链的注册点**。在那个瞬间切走，观众刚建立的“打中了”的注册会被打断，冲击力直接消失。这个错误单看每一镜都“没问题”，合在一起就是“打斗没有重量”。


#### 卡片使用方式

提交前按 **1 → 10** 的顺序过。**第 1—3 项任意一项不通过，先不要看后面的**，因为语法和动作预算是地基，地基歪了，后面修锚点、修运镜都是白费。第 4—7 项不通过，优先**删镜头、删运镜**，而不是加词解释。第 8—10 项是边界情况，只在你的分镜**确实**涉及跨镜台词、首尾帧或打斗接触帧时核对。

这张卡是前面十二篇规则的**最小可执行子集**。它不替代完整的六段式检查，只负责拦住那批**不检查就一定会在成片里暴露、但接口永远不会告诉你**的分镜错误。

剧本只在开头交代“在马上”，后面只写台词，分镜会丢东西——这个问题很具体，也很典型。H3不会自动继承上下文，它把每个镜头都当作一次独立的生成。上一镜结尾的马、缰绳、骑手姿态，不会因为“剧本里写过”就被带进下一镜。

解决这个问题的核心操作只有一条：把“全局交代”拆成“逐镜重述 + 状态承接”。具体分四步来做。

---

##### 🧠 先理解为什么会“丢”

H3 的底层逻辑是**状态守恒**：`State(N, end) ≈ State(N+1, start)`。每个镜头结束时形成的状态，必须被下一个镜头**显式地**当作起点。如果你在 `[Shot 2]` 只写了台词，没有写“她仍然骑在马上、缰绳在左手、马头朝画面右侧”，模型会认为这个镜头是一片空白，然后**自由发挥**——可能人还骑着，也可能已经下马了。

一个容易忽略的细节是：链式生成时，每个镜头的**开头约两秒会被重新生成并丢弃**，用来“气闸”衔接。这意味着你写在镜头开头的状态描述，如果不够显式，有概率被这个机制吞掉。所以状态必须**在每一镜的正文里逐字重述**，不能指望上一镜的结尾自动延续。


##### 🛡️ 建立“全局锚定块”，然后逐字复制到每一镜

先在建组镜头之前，写一个**不随镜头变化的状态块**。它包含两类信息：

- **场景锚定**：地点、光线方向、固定地标及其屏幕位置。例如：`马厩内部，暖光从左上方来，木栅栏在画面右侧。`
- **角色物理状态**：骑手**在马上**、面朝画面右侧、左手握缰、右手垂在身侧、马匹静止或慢步。

然后，**把这个状态块逐字复制到每一个镜头的正文里**。不是概括，不是“同上”，是**一字不差的重复**。HuggingFace 上经过渲染验证的规则写得很直白：*“逐字重述每个角色的完整外观描述和房间/光线描述。不是改述——是完全相同。在镜头之间改写角色描述是场景中脸变样的最常见原因。”*


##### ⚓ 每个镜头用“承接 + 状态 + 新动作”三段式写

以你描述的“在马上说台词”为例，第二镜可以写成这样：

> **[Shot 2] At 00:03.500, cuts to a medium close-up.**
> **承接**：She remains seated in the saddle, the reins still in her left hand, the horse still facing frame-right.
> **逐字状态块**：马厩内部，暖光从左上方来，木栅栏在画面右侧。骑手面朝画面右侧，左手握缰，右手垂在身侧。
> **新动作**：The woman with a low alto (S1) says: `<d>[中文] 天亮之前，我们必须过河。</d>`

“承接”那一句专门用来**显式守恒上一镜的结束状态**，一两句话即可。后面紧跟逐字状态块，再才是这一镜真正的新信息（台词、表情变化、手部微动）。

这里有一个必须避开的陷阱：**规则是“重述外观和场景”，不是“重述动作”**。如果你把上一镜的动作也一字不差地搬过来，第三镜会变成第二镜的复制品，整条镜头链会**停滞不动**。每一镜必须有一个**物理上的新变化**——哪怕只是“她的视线从马耳移到门边”“握缰的手指收紧了一寸”——来证明这是新的一镜，而不是卡住了。


##### 📋 用一个“状态交接清单”逐镜核对

在每写完一镜之后，用下面四项快速过一遍。这四项是必须显式守恒的连续性项目：

1. **人物位置与朝向**：还在马上吗？面朝哪一侧？在画面的左/中/右？
2. **道具状态**：缰绳在哪只手里？武器是收起还是出鞘？上一镜放下的杯子这一镜还在桌上吗？
3. **光线方向**：主光还是从左上来的吗？有没有在台词镜头里悄悄翻转？
4. **场景地标**：栅栏还在画面右侧吗？门框的位置有没有漂移？

任意一项对不上，就在这一镜的正文里**补一句显式声明**。不要写“保持一切一致”——那是口号，不是可执行的状态。


如果条件允许，最稳的工程做法是**用上一镜的最后一帧作为下一镜的参考图或首帧**。H3 的参考图或首尾帧模式可以把上一镜结尾的“马背上的姿态、缰绳位置、光线方向”直接锚定成下一镜的起点，比纯文本重述更不容易漂移。但如果只能用文本，**逐字重述状态块 + 每镜显式承接 + 每镜一个物理新变化**，就是最小可用的解法。


临时素材找不到参考图，真正要防的不是“找不到图”，而是**临时素材在生成时被模型悄悄改成了另一个东西**，或者**群演/背景人物抢了主角的身份锚定**。H3 在无参考图时的身份保持，依赖两条叠加的机制，而且**任何一条单独用都不够**：**帧接力**把上一镜的最后一帧当作下一镜的像素起点，身份作为画面像素直接传递；**逐字文本**用完全相同的描述重新声明那些帧无法固定的类别信息，并“编写”任何在镜头中途走进画面的人。临时素材的锚定错误，本质上是这两条机制中的某一条在“临时”这个前提下被绕开了。

---

##### 🎬 帧接力：把“临时”变成“已渲染的像素”

帧接力是解决临时素材锚定问题最直接的工具。它的规则是：**每一镜都从上一镜实际渲染出的最后一帧开始**，而不是从文字描述重新想象。上一镜里那个“临时群演”长什么样、站在哪、拿着什么道具，都以像素形式进入下一镜，漂移只会在**接缝处**累积，不会每帧重新随机。

操作上，这意味着**临时素材必须被“固定”进帧里，然后接力**。如果群演或临时道具在 `[Shot 1]` 里第一次出现，就让他/它在 `[Shot 1]` 的**最后一帧**里处于一个清晰、可辨认的姿态和位置；`[Shot 2]` 以这一帧为起点，而不是只写一句“那个群演还在”。一旦临时角色进入了被交接的帧，**它就加入了接力**，后续镜头不再需要从零描述他。

这里有一个容易忽略的细节：链式生成时，每一镜**开头约两秒会被重新生成并丢弃**，用来做“气闸”衔接。所以临时素材在 `[Shot N]` 开头的状态描述，有概率被气闸吞掉。安全做法是让临时素材在**气闸之后**才成为画面中需要被识别的对象，或者把它放在上一镜尾帧的稳定构图中，让帧接力而不是开头文本去承载它。


##### 📝 逐字文本：用“完全相同的描述”锁定临时素材的类别

帧接力负责“这个特定的人/物长什么样”，逐字文本负责“这类东西是什么、不能变成什么”。无参考图时，**在镜头之间改写角色描述是脸变样的最常见原因**。临时素材更容易犯这个错，因为它看起来“不重要”，写作者会下意识地换说法。

规则很硬：**每一镜都必须逐字重述临时角色/临时道具的完整外观描述，不是概括，不是“同上”**。如果 `[Shot 1]` 写的是“一个穿灰色连帽衫、背着帆布包的路人从画面右侧走过”，`[Shot 2]` 就必须**一字不差**地重复这串描述，而不是改成“那个路人还在”或“灰衣人”。对于临时道具，同理：`[Shot 1]` 里的“掉在长椅下的棕色皮手套”，在 `[Shot 2]` 中必须用完全相同的措辞再次出现，不能简化为“那只手套”。

这条规则还有一层防御作用：**逐字文本负责“编写任何在场景中途走进画面的人”** 。临时群演往往是中途入画的，他们不在第一镜的初始描述里。如果他们入画时没有被一个**固定不变的描述短语**绑定，H3 会把他们当作“背景噪声”自由生成，下一镜就可能换一张脸、换一件衣服，甚至消失。


##### 🚫 群演的核心风险不是“变脸”，是“抢锚定”

群演和临时道具最容易造成的不是它们自己漂移，而是它们**被模型误认成需要被保留的主要主体**，从而分走本该属于主角的身份锚定资源。comfyui-auto-drama 的 H3 扩写规则里有一条非常直接的正向锁写法：**“画面中恰好 N 名角色：A、B，各出现一次”**；紧接着必须写明 **“画面中只有这些主体，无背景人群、无倒影人物、无重复角色”** 。这条规则的价值在于，它用**精确数量和“各出现一次”** 把主要角色从背景中隔离出来，同时用“无背景人群/无倒影/无重复”堵住模型在背景里“造人”的倾向。

对于确实需要群演的镜头，不要把群演写成“一群路人”。把群演当作**功能化的临时资产**来写：`恰好 3 名背景行人，全部在画面后景、面朝远离镜头的方向、不与任何主要角色发生视线接触、不携带可识别道具`。把群演的面孔、朝向、与主角的关系全部**压到最低可识别度**，它们就不会和主角的身份锚定竞争。如果群演中有一个需要被后续镜头接力的人，就把他**单独提升为一个 `<Subject>`**，用逐字描述锁定，而不是让他混在“背景人群”里。


##### 🎒 临时道具：用“唯一性声明 + 接触关系”固定

道具的临时性通常表现为“随手拿的一个东西”，没有参考图。固定它的方式不是描述它的品牌或细节，而是**声明它在当前镜头中的唯一性，并写出它与某个主体的接触关系**。seedance 的双人工作流给出的道具写法是：描述**道具状态的变化顺序**，而不是只表达意图——谁握持、谁承托、何时共同承托、何时转移、最终归属谁。对于临时道具，至少要在它出现的每一镜里写清**“它是当前画面中唯一的该类物体”**，以及**“它接触的是哪个主体的哪个身体部位”**。接触关系是比外观描述更硬的锚：一只“棕色皮手套”可能被改颜色，但“戴在主角左手上的棕色皮手套”一旦在帧接力中被固定，就很难被换成另一只手或另一个人。


##### 🛡️ 临时素材的分层处理顺序

遇到临时素材，按以下顺序处理，不要反过来：

**① 先判断它是否需要跨镜存在。** 只在一镜中出现的群演/道具，不需要身份锚定，只需要**数量锁和最低可识别度**（不抢主角）。需要跨镜存在的临时素材，才进入下一步。

**② 让它在某一镜的尾帧里“落地”。** 临时角色或道具第一次需要被接力的那一镜，确保它在该镜**最后一帧**处于清晰、稳定的姿态和位置。下一镜以这一帧为起点，而不是从文本重新描述它。如果它是在镜头中途入画的，把它安排在**气闸之后**入画，并在它入画后立即用固定短语锁定。

**③ 给每个跨镜临时素材一个逐字复用的描述块。** 这个描述块**不随镜头改写**。主角的描述块和临时素材的描述块在格式上没有区别，只是临时素材的描述块可以更短，但**不能更模糊**。“灰色连帽衫、帆布包、背对镜头”比“一个路人”可靠得多。

**④ 每一镜用正向数量锁把主角和临时素材隔开。** 写 `画面中恰好 2 名主要角色（A、B）和 1 名背景行人（C）`，而不是 `A、B 和几个路人`。数量锁让模型知道谁是需要被保留的，谁是可以被压低识别度的。


如果条件允许使用 ComfyUI，**RefMods** 是一条值得考虑的补充路径。它把参考图预编码成一个很小的 `.safetensors` 文件，加载后像 LoRA 一样复用，而且可以在多角色场景中通过 `mod_1`/`mod_2` 分别加载不同身份，避免参考图之间的**姿势泄漏和身份混合**——原始参考图如果把背景、姿势一起带进来，反而会把临时角色的锚定“污染”。对于需要反复出现的临时角色，RefMod 比每次上传参考图更干净；但对于一次性群演，帧接力加逐字文本已经足够。


**核心可以压缩成一句话：临时素材的锚定不靠“找到参考图”，靠“让它在某一帧里被固定下来，然后用完全相同的文字反复声明它是什么、不是什么”。** 帧接力负责像素，逐字文本负责类别，数量锁负责隔离，三者叠在一起，临时素材就不会把主角的锚定带偏。

---

## 第九部分 本档维护说明

1. 本档为**一手底稿**，新增经验请先写入本档，再提炼进前面各部分；
2. 前面正文与本档冲突时，按 8.1 校对记录逐条决策后**同时修改两处**，避免再次分叉；
3. 本档不做删减式修订，废弃结论请用 `> 已废弃：原因` 标注，不要直接删除。
