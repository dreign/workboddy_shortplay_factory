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
| ① | Anticipation 蓄力 | 占比最大 | 重心下沉、反向运动积蓄势能，只做身体动作 | 此处不写光效、能量爆发 |
| ② | Contact 接触 | 约5%(1‑2帧) | 接触瞬间视觉断裂，过曝纯白/压黑 | 不要大量火花特效，只做视觉断点 |
| ③ | Hit‑stop 打击停顿 | 约15% | 时间近乎冻结，碎屑、火星悬停；兵器/肢体保持接触 | 角色不能摆姿势、冷笑、做表演表情 |
| ④ | Release 释放 | 约25% | 势能向外释放；冲击波、尘环、物质碎屑 | **单次冲击只允许一个视觉高潮** |
| ⑤ | Reaction 反应 | 约15% | 受击方产生位移，头部、兵器滞后躯干运动 | 不要写受击方立刻稳住架势反击 |
| ⑥ | Recovery 恢复 | 约5% | 落回防守架势，镜头归稳，建立下一轮动作的条件 | 不要跳过恢复直接进入下一次攻击 |

#### 因果链 causal chain（不可跳过任意环节）

发起者 → 攻击目标 → 接触结果 → 对手先行反应 → 双方位移 → 下一动作启用条件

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
> H3一体音画生成**没有独立speed数字参数**。语速主要由「台词总汉字数量 ÷ 有效说话窗口时长」决定；
> 说话有效窗口 ≈ 总片段时长 × 0.57，剩余时间分配给动作、呼吸、环境音效留白；
> 单纯写“说快一点”不会生效，塞过多文字会吞字、赶读、截断台词。

> 
> 独立MiniMax TTS接口才有speed参数0.5‑2.0；如果追求极致语速可控，推荐工作流：**TTS预先生成音频，音频作为Ref2VA参考，驱动视频口型**。

### 14.2 中文语速档位系数（不含标点；标点占用额外时间，密集标点降一档）

| 档位 | 汉字/秒 | 适用业务场景 |
| --- | --- | --- |
| 保守档 | 2.5‑3.0 | 遗言、金句、郑重独白、情绪沉重台词 |
| 自然档【默认生产推荐】 | 3.0‑3.8 | 绝大多数短剧日常对白、文戏对话 |
| 快念档（慎用） | 4.2‑5.0 | 争吵、逼问、抢话，仅限短句 |

> 
> 警告：不要超过5字/秒，极易出现口齿含糊、吞字、口型错位。

### 14.3 中文台词长度速查表（有效说话窗口按总时长57%估算，自然档3.5字/秒）

| 视频总时长 | 保守档(2.8字/s) | 自然档(3.5字/s) | 快念档(4.5字/s，慎用) |
| --- | --- | --- | --- |
| 4s | 6‑7 | 8 | 10 |
| 5s | 8‑9 | 10 | 13 |
| 6s | 10‑11 | 12 | 16 |
| 7s | 12‑13 | 14 | 18 |
| 8s | 14‑15 | 16 | 20 |
| 10s | 17‑19 | 20 | 25 |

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

---



