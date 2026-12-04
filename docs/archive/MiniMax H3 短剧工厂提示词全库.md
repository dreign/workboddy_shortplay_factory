# MiniMax H3 短剧工厂提示词全库 V1.0

**文档版本**：V1.0  
**更新日期**：2026-12-04  
**适用场景**：短剧批量生产、数字人口播、武侠仙侠打斗、法术特效、场景空镜、多角色对手戏  
**核心原则**：

1. **锚定纪律**：无参考素材绝不写锚定标签；参考资产职责单一，不越界迁移
2. **字段隔离**：视觉、音效、配乐严格分属对应字段，禁止跨界混写
3. **正向约束**：所有禁用项均改写为可验证的正向状态，不依赖否定词
4. **可工业化**：所有模板标准化、可复用、可批量拼接，适配短剧工厂流水线

---

## 总目录

### 第一部分：基础总则与核心规范

第1章 模型基础与官方参数

- 1.1 模型核心规格
- 1.2 两种标准结构：三段式 / 六段式

第2章 提示词底层规则

- 2.1 五大生成模式路由
- 2.2 三大字段职责边界
- 2.3 锚定纪律总纲
- 2.4 正向约束原则

第3章 专业术语总库

- 3.1 运镜与景别术语
- 3.2 光影画质术语
- 3.3 打斗专项术语（六拍/因果链/力场/轴线）
- 3.4 法术专项术语（碰撞轴线/激活顺序/反作用链）
- 3.5 场景专项术语（空间锚定/深度分层/环境反馈）
- 3.6 人物专项术语（身份锚定/保留强度枚举）
- 3.7 音效与配乐术语

---

### 第二部分：分类提示词模板库（核心生产库）

第4章 打斗类模板（六拍冲击体系）

- 4.1 核心方法论：单次决定性交锋六拍结构
- 4.2 徒手格斗模板（重量传递链+接触形变）
- 4.3 刀剑兵器对决模板（中线控制+交剑杠杆）
- 4.4 现代近身格斗模板
- 4.5 单人武术套路模板
- 4.6 群战混战模板
- 4.7 Boss战模板（体型差+阶段转换）
- 4.8 打斗类通用约束与排坑

第5章 法术与特效类模板

- 5.1 核心方法论：能量因果链（来源-路径-反作用）
- 5.2 灵力汇聚迸发模板
- 5.3 火系 / 雷系单体法术模板
- 5.4 双方法术对轰模板（碰撞轴线+径向冲击波）
- 5.5 结界护盾防御模板
- 5.6 法阵结印模板（激活顺序+传导路径）
- 5.7 召唤与变身过渡模板
- 5.8 法术类通用约束与排坑

第6章 场景空镜类模板

- 6.1 核心方法论：空间锚定与连续性
- 6.2 古风建筑空镜模板
- 6.3 玄幻秘境空镜模板
- 6.4 赛博都市空镜模板
- 6.5 自然山水空镜模板
- 6.6 古战场废墟空镜模板
- 6.7 动态追逐场景模板
- 6.8 场景类通用约束与排坑

第7章 人物角色类模板

- 7.1 核心方法论：身份逐项锚定原则
- 7.2 仙侠角色模板
- 7.3 真人影视剧角色模板
- 7.4 二次元动漫角色模板
- 7.5 数字人口播模板
- 7.6 双人对话对手戏模板
- 7.7 变身/觉醒/黑化过渡模板
- 7.8 多角色同框身份区分模板
- 7.9 人物类通用约束与排坑

---

### 第三部分：分镜制作工业化规范

第8章 分镜语法基础规则

- 8.1 切镜原则：无新信息不切镜
- 8.2 Shot编号与时间戳语法铁则
- 8.3 分镜内容字段归属规范
- 8.4 各生成模式的分镜特殊限制

第9章 跨镜头状态继承机制

- 9.1 全局上下文前置区写法
- 9.2 单镜头继承锁标准短句
- 9.3 状态变更的显式声明规则
- 9.4 坐骑/载具/关键道具防丢失方案

第10章 资产分级管理规范

- 10.1 资产三级分类：永久主体 / 临时一次性资产 / 场景基底
- 10.2 Subject 定义规范与优先级声明
- 10.3 临时群演/道具的标注与退出机制
- 10.4 资产锚定错误的根因与修复

第11章 人物锚定防错规范

- 11.1 锚定错误的四大核心成因
- 11.2 参考图制作标准
- 11.3 提示词内匹配强化写法
- 11.4 分镜时序编排防错策略
- 11.5 音画双绑定辅助锁定方案

---

### 第四部分：台词与音频全规范

第12章 台词基础语法规范

- 12.1 `<d>` 标签铁则
- 12.2 说话人 ID 分配与复用规则
- 12.3 字段边界隔离要求
- 12.4 画外音 / 旁白专项规范
- 12.5 跨镜台词与截断标记

第13章 音色一致性控制

- 13.1 音色描述标准范式
- 13.2 Ref2VA 音频参考绑定方法
- 13.3 跨镜头音色统一策略
- 13.4 音频保留强度枚举对照表

第14章 语速控制与字数预算

- 14.1 核心机制：词数驱动语速
- 14.2 中文语速档位与系数
- 14.3 中文台词长度速查表
- 14.4 气口与节奏控制写法
- 14.5 超限时处置流程

第15章 乱语抑制与故障排查

- 15.1 常见台词故障对照表
- 15.2 乱语抑制兜底方案
- 15.3 烧字幕事故规避

---

### 第五部分：质量管控体系

第16章 分镜提交前终极检查卡

- 16.1 模式终审
- 16.2 语法与镜头逻辑检查
- 16.3 人物稳定性检查
- 16.4 台词与音频检查
- 16.5 特效光影与场景检查
- 16.6 高风险镜头专项检查
- 16.7 终审黄金铁律

第17章 全分类总检查清单

- 17.1 全局通用检查项
- 17.2 打斗类专项检查项
- 17.3 法术类专项检查项
- 17.4 场景类专项检查项
- 17.5 人物类专项检查项
- 17.6 跨分类组合检查项
- 17.7 致命项快速对照

第18章 常见故障排坑总表

- 18.1 画面类故障
- 18.2 人物类故障
- 18.3 台词音频类故障
- 18.4 分镜与连续性故障

---

### 第六部分：短剧工厂工程化落地

第19章 标准生产流水线

- 19.1 剧本 → 分镜 → 提示词全流程
- 19.2 分镜表标准字段设计
- 19.3 提示词自动编译规则

第20章 模板库结构化索引

- 20.1 JSON 分类索引结构
- 20.2 模板拼接与调用规则

第21章 API 对接与批量生成建议

- 21.1 字段映射规则
- 21.2 批量渲染最佳实践
- 21.3 版本管理与迭代机制

---

### 第七部分：附录

附录A 官方保留强度枚举对照表
附录B 失效词与正确写法对照表
附录C 参考来源与资料索引

---

---

## 第一部分：基础总则与核心规范

### 第1章 模型基础与官方参数

#### 1.1 模型核心规格

- **基础模型**：H3-Base 33B；原生短边分辨率 **768px**（64对齐），竖屏推荐 768×1344，横屏推荐 1344×768
- **时长范围**：4–15 秒任意整数，24fps，32kHz 原生立体声
- **画质增强**：支持 `H3-Regenerate-2K` 上下文再生超分，非传统插值
- **生成模式**：文生视频（T2VA）、首帧图生视频（I2VA）、首尾帧插值（FL2VA）、末帧反推（L2VA）、多参考生成（Ref2VA）
- **参考素材上限**：1首帧 + 1尾帧 + 9张参考图 + 3段参考视频 + 3段参考音频；视频/音频单段2–15s，合计时长≤15s

#### 1.2 两种标准结构

##### 三段式（Base 结构）

适用于 T2VA / I2VA / FL2VA / L2VA 无参考素材或仅首尾帧参考的场景。

```
integrated_multimodal_description: [Shot 1] 视觉时序、动作、台词、运镜、光影
overall_soundscape: 环境物理音效、非语言人声
non_diegetic_music: 观众侧配乐，无配乐写 N/A
```

##### 六段式（Full-Reference 结构）

适用于 Ref2VA 多参考素材（人物图、场景图、音频参考、动作参考）的场景，是短剧工业化生产的首选结构。

```
subject_definitions: 参考资产定义与职责说明
summary: 本段视频的物理目标与终点状态
retention_analysis: 每项资产的保留强度与禁迁移项
detailed_description: [Shot 1] 分镜时序、动作、台词、运镜
overall_soundscape: 环境物理音效
non_diegetic_music: 观众侧配乐
```

---

### 第2章 提示词底层规则

#### 2.1 五大生成模式路由

| 模式 | 触发条件 | 结构 | 锚定要求 |
| --- | --- | --- | --- |
| T2VA 文生视频 | 无任何参考素材 | 三段式 | ❌ 禁止出现任何 `<Picture>`、帧对齐语句 |
| I2VA 首帧图生 | 1张首帧参考图 | 三段式 + 首帧对齐行 | ✅ 仅写0.00秒首帧锚定 |
| FL2VA 首尾帧插值 | 首帧+末帧2张图 | 三段式 + 双帧对齐行 | ✅ 首尾帧分别对齐起止时间，优先单连续镜头 |
| L2VA 末帧反推 | 仅1张结束帧 | 三段式 + 末帧对齐行 | ✅ 参考图对齐视频结束时刻 |
| Ref2VA 多参考生成 | 人物/场景/动作/音频参考 | 六段式 | ✅ 所有参考资产先定义后调用，职责单一 |

#### 2.2 三大字段职责边界

| 字段 | 职责 | 禁止写入内容 |
| --- | --- | --- |
| `integrated_multimodal_description` / `detailed_description` | 视觉时间轴：风格、景别、主体、动作、切镜、台词、运镜、光影、一致性约束 | 环境底噪、观众侧配乐 |
| `overall_soundscape` | 画内物理音效：环境声、碰撞声、脚步声、呼吸声、非语言人声 | 台词、画内音乐、观众侧配乐 |
| `non_diegetic_music` | 观众侧背景音乐：乐器、节奏、动态变化 | 台词、画内音效、角色可听见的音乐 |

> 
> 角色能听到的音乐（收音机、现场演唱）属于画内内容，写入视觉描述字段，不归入配乐字段。

#### 2.3 锚定纪律总纲

1. **无参考不锚定**：没有对应素材时，绝不写 `<Picture>`、`<Subject>`、`<Audio>` 标签
2. **职责单一**：每张参考图只负责一件事（身份锚定/场景锚定/动作参考），禁止越界迁移光照、构图、姿势
3. **强度明确**：所有参考资产必须在 `retention_analysis` 中明确标注保留强度，不写模糊描述
4. **临时资产不进定义**：一次性群演、临时道具只写在单镜头描述内，不注册为全局 Subject
5. **I2VA 不重述静态**：首帧已有的形象、服装、构图，文字不再重复描述，仅补充动态内容

#### 2.4 正向约束原则

所有禁用要求必须改写为**可验证的正向状态**，禁止仅用否定词描述。

| 否定写法（无效） | 正向写法（生效） |
| --- | --- |
| 不要换边 | 冷色刃光始终在画面左侧，暖色刃光始终在右侧 |
| 不要发光爆炸 | 风压先把衣料压平，瓦片震松弹起，无火光 |
| 不要变脸 | 保留同一张脸、同一发型、同一服装层次 |
| 不要乱加台词 | 严格逐字念出 `<d>` 标签内的内容，不增不减 |

---

### 第3章 专业术语总库

#### 3.1 运镜与景别术语

##### 景别

`extreme wide shot` 极远景 / `wide shot` 全景 / `medium wide shot` 中全景 / `medium shot` 中景 / `medium close-up` 中近景 / `close-up` 特写 / `extreme close-up` 大特写 / `two-shot` 双人同框 / `over-the-shoulder` 过肩镜头 / `POV shot` 主观视角

##### 官方运镜指令（三段式拼装：类型+幅度+速度）

- 纵深运动：`Push In` 推进 / `Pull Out` 拉远
- 焦距变化：`Zoom In` / `Zoom Out`
- 原地摇转：`Pan Left/Right` 水平摇 / `Tilt Up/Down` 俯仰摇
- 整机位移：`Truck Left/Right` 横移 / `Pedestal Up/Down` 升降
- 环绕跟随：`Arc Shot` 环绕 / `Tracking Shot` 跟拍
- 稳定度：`Static Shot` 固定 / `Shake Slightly` 轻微手持晃动

##### 幅度与速度修饰

`with small/large amplitude`（小/大幅度） / `at slow/fast speed`（慢/快速）

#### 3.2 光影画质术语

`volumetric light` 体积光 / `soft diffused light` 柔光漫射 / `rim light` 轮廓光 / `backlight` 逆光 / `golden hour sunset light` 金色黄昏 / `high contrast` 高对比 / `shallow depth of field` 景深虚化 / `35mm film grain` 胶片颗粒 / `volumetric fog` 体积雾 / `light bloom` 辉光 / `wet surface reflections` 湿润反光

#### 3.3 打斗专项术语

##### 六拍核心结构

`Anticipation` 蓄力 / `Contact` 接触 / `Hit stop` 打击停顿 / `Release` 释放 / `Reaction` 反应 / `Recovery` 恢复

##### 因果链与重量传递

`Causal chain` 因果链 / `Weight transfer` 重量转移 / `loaded foot` 承重脚 / `hip travel` 髋部位移 / `pivot point` 支点 / `lost balance` 失衡

##### 力场与轴线

`Force field` 力场（优先级：air > matter > light > particles） / `Alignment line` 轴线 / `spatial continuity` 空间连续性 / `dust ring` 尘环 / `shockwave` 冲击波

##### 速度模式

六拍单次 / 四拍连续 / ULTRA_SPEED 高频切割 / 全程连打

#### 3.4 法术专项术语

`collision axis` 碰撞轴线 / `opposed charge states` 对向蓄力态 / `midpoint` 碰撞中点 / `radial propagation` 径向传播 / `activation sequence` 激活顺序 / `conduction path` 传导路径 / `recoil chain` 反作用链 / `brace state` 支撑态 / `persistent mark` 持续标记

#### 3.5 场景专项术语

`scene anchor inventory` 场景锚定清单 / `screen-side lock` 屏幕方向锁定 / `floor-plan lock` 平面布局锁 / `material response` 材质响应 / `environmental feedback` 环境反馈 / `foreground/midground/background` 前景/中景/背景分层 / `camera chain` 相机链 / `motion blur` 运动模糊

#### 3.6 人物专项术语

`identity anchor inventory` 身份锚定清单 / `fully_preserved` 完整保留 / `partially_preserved` 部分保留 / `attribute_transfer` 属性迁移 / `weak_reference` 弱参考 / `transformation sequence` 变身顺序

#### 3.7 音效与配乐术语

##### 音效分类

自然环境类、打斗碰撞类、法术能量类、室内底噪类、非语言人声类

##### 配乐描述维度

乐器组成 / 速度节奏 / 动态变化 / 情绪基调

---

## 第二部分：分类提示词模板库

### 第4章 打斗类模板（六拍冲击体系）

#### 4.1 核心方法论：单次决定性交锋六拍结构

| 拍 | 名称 | 时间占比 | 画面任务 | 核心规则 |
| --- | --- | --- | --- | --- |
| ① | 蓄力 | ≥接触的5倍 | 重心下沉、反向运动积累势能 | 只写身体动作，不写光效 |
| ② | 接触 | 约5%（1-2帧） | 画面过曝/压黑，接触点为唯一焦点 | 不写火花特效，只做视觉断裂 |
| ③ | 打击停顿 | 约15% | 时间近乎冻结，碎屑悬停，兵器保持咬合 | 角色不摆pose，无表情表演 |
| ④ | 释放 | 约25% | 势能向外释放，冲击波、尘环、碎屑 | 仅一个视觉高潮，不叠加第二事件 |
| ⑤ | 反应 | 约15% | 受击方被推离，头部与兵器滞后于躯干 | 不写“稳住身形冷笑” |
| ⑥ | 恢复 | 约5% | 落回架势，余烬飘落，镜头稳定 | 为下一轮建立可用条件 |

**因果链最小单元**：发起者→攻击目标→接触结果→对方先行反应→双方位移→下一拍启用状态，不可跳项。

#### 4.2 徒手格斗模板（重量传递链+接触形变）

##### T2VA 基础版

```
integrated_multimodal_description: [Shot 1] live-action cinematic, medium shot, eye level, two fighters in casual wear, close grapple, elbow strike, dodge and counter, wet neon alley, wet asphalt reflections, high contrast cool lighting, Shake Slightly with small amplitude, tracking shot follows action, preserve identity of both fighters, no facial morph, no deformed limbs, stable lighting
overall_soundscape: dull body thud, rain splash, fabric tear sound, pavement footsteps, panting breath
non_diegetic_music: N/A
```

##### 六拍进阶版（六段式）

```
subject_definitions:
<Subject 1>：防守方。脸型、发型、上衣层次、体型比例明确。
<Subject 2>：进攻方。体型、手部状态、标志性特征明确。
<Picture 1>：仅作为 <Subject 1> 身份锚点，不提供动作、光照、构图参考。

summary:
一次由 <Subject 2> 发起的右直拳击中 <Subject 1> 躯干。接触点在腹部中央偏左，<Subject 1> 躯干先向内折叠，随后整体被推向画面右侧。

retention_analysis:
<Subject 1>：fully_preserved — 保留脸型、发型、上衣层次、体型比例。禁止迁移 <Picture 1> 的光照与背景。
<Subject 2>：partially_preserved — 保留体型与手部状态，禁止迁移参考图站姿。
镜头节奏：weak_reference — 仅借压迫感，不复制机位与切点。

detailed_description:
[Shot 1｜中近景｜侧面低机位｜进攻方胸口始终朝右，承重脚为后脚；防守方胸口始终朝左]
Beat 1 · 蓄力
<Subject 2> 后脚蹬入地面，髋部先于肩膀旋转，右肩随髋向后拉开，右拳停在防守位后方，衣物肩胛处绷紧。
Beat 2 · 接触
右拳抵达 <Subject 1> 腹部中央偏左，拳面将衣物和皮肉向内压出凹陷，躯干在接触点周围开始向内折叠。画面过曝纯白2帧。
Beat 3 · 打击停顿
接触点保持压入状态，拳面与躯干未分开。躯干在受力方向弯折但尚未整体位移。后脚溅起的水滴灰尘悬停空中，双方身体轮廓保持连接。
Beat 4 · 释放
<Subject 2> 后脚碾地，地面承重脚下方出现细微裂纹。<Subject 1> 躯干沿出拳方向被推开，衣物冲击点周围向外翻卷。仅一个力场高潮。
Beat 5 · 反应
<Subject 1> 躯干先向后弓，头部滞后于躯干甩向一侧，肩部不自主旋转。膝盖弯曲卸力，后脚拖地，踉跄半步。震颤在三分之一秒内衰减。
Beat 6 · 恢复
<Subject 1> 落回防守架势，重心重新沉入前脚，呼吸可见。<Subject 2> 右拳收回下颌附近，后脚保持在原始位置。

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

#### 4.3 刀剑兵器对决模板（中线控制+交剑杠杆）

##### T2VA 基础版

```
integrated_multimodal_description: [Shot 1] Chinese historical drama realistic, wide shot, low angle, two swordsmen clash blades, slash, thrust and parry, bright sparks at contact point, misty bamboo grove, soft dawn volumetric fog, Arc Shot orbiting the fighters slowly, preserve identity of both fighters, no facial morph, no deformed limbs, stable lighting, bamboo background consistent
overall_soundscape: metallic clang of blades, blade whoosh, bamboo rustle, heavy breathing, gravel footsteps
non_diegetic_music: epic ethnic strings, rhythmic heavy drum beats
```

##### 交剑进阶版核心要点

1. 接触帧为**刃对刃中段接触**，不是砍中身体
2. 交剑必须写明杠杆关系：谁施压、方向、脚下姿态
3. 每拍持续标注剑尖与中线的关系，锁定空间轴线
4. 明确写“五指包握护手下方剑柄”“剑身保持笔直”，避免橡胶剑、抓刃错误

#### 4.4 现代近身格斗模板

```
integrated_multimodal_description: [Shot 1] gritty live-action, handheld slight shake, medium shot, two fighters in casual wear close combat, grapple and dodge, quick elbow strike, rainy alley, neon reflection, camera follows action, avoid extra limbs and distorted anatomy, preserve both fighters identity
overall_soundscape: body thud, wet pavement footsteps, cloth tearing, heavy panting
non_diegetic_music: N/A
```

#### 4.5 单人武术套路模板

```
integrated_multimodal_description: [Shot 1] Chinese historical drama realistic, full shot, eye level, lone martial artist performs continuous spinning kick and palm strike, fluid weight transfer, stable grounded stance, ancient stone temple courtyard, golden hour warm side light, Static Shot, preserve character identity
overall_soundscape: sharp controlled breath, foot strike on stone, soft wind
non_diegetic_music: gentle guzheng, steady slow rhythm
```

#### 4.6 群战混战模板

```
integrated_multimodal_description: [Shot 1] live-action cinematic, extreme wide shot, high angle, a group of ancient soldiers fight in melee, spears and swords clash, bodies dodge and strike, dust kicked up, ruined battlefield at sunset, Push In slowly toward the center of combat, each combatant keeps stable proportion, no duplicated characters
overall_soundscape: overlapping metal clangs, shouts, footsteps, dust wind rumble
non_diegetic_music: large epic orchestral score, rising tension
```

#### 4.7 Boss战模板（体型差+阶段转换）

核心逻辑：体型感来自**惯性制动**与**尺度参照物**，不是单纯的“几米高”。

- 每一击后 Boss 必须踏出一脚刹车，制造硬直窗口
- 阶段转换必须是**可验证的物理事件**（护甲开裂、武器折断、场地塌陷），不是“情绪愤怒”
- 阶段转换点用硬切，不在一镜内渐变
- 场地参考设为 `weak_reference` 或 `partially_preserved`，允许被破坏

#### 4.8 打斗类通用约束与排坑

1. 蓄力时长必须 ≥ 接触时长的5倍，否则冲击无重量感
2. 单镜头运镜≤2条，避免画面扭曲
3. 轴线必须用可见标识持续标注，禁止仅写“不要换边”
4. 力场通道优先 air/matter，light/particles 仅作辅助
5. 高速打斗追加 `impact slows down for a beat`，提升可读性
6. 兵器场景追加 `weapon stays in hand consistently`，防止消失

---

### 第5章 法术与特效类模板

#### 5.1 核心方法论：能量因果链

法术必须写清**来源→路径→反作用**三层结构，禁止凭空出现光效。

1. **来源**：掌心、法器、地面法阵、天空
2. **路径**：可追踪的运动轨迹、传导方向
3. **反作用**：施法者自身受力、环境被推动、粒子有边界约束

#### 5.2 灵力汇聚迸发模板

##### T2VA 基础版

```
integrated_multimodal_description: [Shot 1] 3D CG xianxia style, medium shot, eye level, robed cultivator raises one palm, spiritual particles swirl inward and condense above the palm, then energy pulse bursts outward, soft light bloom, volumetric glow, mist drifts around, Push In slowly toward the palm, magic effect localized only around the hand, preserve cultivator identity
overall_soundscape: low resonant energy hum, crackling particle sound, soft shockwave whoosh, quiet wind
non_diegetic_music: ambient synth pad, volume rises at the moment of burst
```

#### 5.3 火系 / 雷系单体法术模板

##### 火球术

```
integrated_multimodal_description: [Shot 1] fantasy cinematic, medium shot, eye level, sorcerer gathers blazing flame between hands, a fire orb forms, then launches forward with a trailing streak of embers, heat haze distortion along the path, sparks scatter, dark cavern background, Tracking Shot follows the flying fireball
overall_soundscape: fire roar, sizzle, pop of embers, cave echo
non_diegetic_music: deep orchestral bass swell, peak when fireball launches
```

##### 雷法闪电

```
integrated_multimodal_description: [Shot 1] dark fantasy CG, medium full shot, low angle, caster channels lightning along the forearm, jagged electric branches crackle outward, brief flash strobing at discharge point, fine static sparks, stormy rainy cliff background, Arc Shot with small amplitude, lightning effect limited to arm and discharge path
overall_soundscape: sharp thunder crack, static hiss, steady rain patter
non_diegetic_music: tense low strings, sharp accents on each lightning strike
```

#### 5.4 双方法术对轰模板（碰撞轴线+径向冲击波）

核心规则：

1. 第一时间建立**碰撞轴线**，中点位置明确可验证
2. 两侧蓄力态**外观可区分**（颜色、几何、运动方式至少两项不同）
3. 僵持阶段优先写 matter 通道环境反馈（地面龟裂、碎石上浮）
4. 冲击波沿**垂直于轴线的方向径向释放**，有环形波前边界
5. 双方均有可见反作用链，施法者不僵直站立

#### 5.5 结界护盾防御模板

```
integrated_multimodal_description: [Shot 1] stylized fantasy CG, medium shot, eye level, character unfolds translucent hexagonal energy barrier in front of body, an impact strikes the shield, concentric ripple shockwaves spread across the surface, particles disperse at impact point, Static Shot, barrier stays centered in front of character
overall_soundscape: sustained low energy hum, resonant thrum on impact, glass-like faint resonance
non_diegetic_music: N/A
```

#### 5.6 法阵结印模板（激活顺序+传导路径）

核心规则：

1. 符文**按顺序点亮**（内环→外环 / 顺时针推进），不同时全亮
2. 能量传导路径可追踪（指尖→手臂→躯干→地面）
3. 法阵激活后留下**持续标记**，不会立刻消失
4. 结印手势几何关系明确，不写“复杂手印”

#### 5.7 召唤与变身过渡模板

核心规则：

1. 新旧形态之间有**连续过渡帧**，不直接跳变
2. 变化从局部开始，沿可读方向推进，不同时全身变化
3. 旧形态开场仅展示一次，变化链条中不反复回归
4. 身份核心特征（脸、发型、体型）全程保持可读

#### 5.8 法术类通用约束与排坑

1. 所有特效必须加 `localized` 范围限定，防止光效乱飞
2. 追加 `no rapid flickering`，抑制频闪
3. 明确 `the character remains clearly visible behind the effect`，防止特效吞人
4. 粒子必须至少一种约束（边界/路径/触发/密度梯度），禁止均匀噪点
5. 多段法术拆分为多镜头，单镜头仅承载一个阶段

---

### 第6章 场景空镜类模板

#### 6.1 核心方法论：空间锚定与连续性

场景一致性不靠“不要变”，靠**可验证的空间关系锚定**：

- 至少3个屏幕位置关系（门窗、家具、标志物）
- 1个明确光照方向
- 1种以上材质描述
- 深度分层明确：前景遮挡物、中景主体、背景远景

#### 6.2 古风建筑空镜模板

##### 古殿晨雾

```
integrated_multimodal_description: [Shot 1] Chinese historical realistic, wide shot, low angle, ancient wooden temple with upturned eaves, thin morning mist drifts slowly between pillars, smoke curls upward from incense burner, soft golden dawn volumetric light, Pedestal Up slowly, architectural details remain consistent
overall_soundscape: soft wind through wooden beams, faint distant bird chirp, quiet incense hum
non_diegetic_music: slow guzheng ambient, gentle and quiet
```

##### 江南雨夜长街

```
integrated_multimodal_description: [Shot 1] Chinese historical realistic, medium wide shot, eye level, stone flagstone alley, grey tile roof, continuous fine rain falls, puddles ripple when raindrops land, dim paper lantern glow reflects on wet ground, Truck Right slowly, building layout consistent
overall_soundscape: continuous light rain patter, distant dripping water, soft wind
non_diegetic_music: N/A
```

#### 6.3 玄幻秘境空镜模板

##### 云海山巅

```
integrated_multimodal_description: [Shot 1] Xianxia 3D CG, extreme wide shot, high angle, towering mountain peak above endless sea of clouds, cloud layers flow and roll slowly, pale blue backlight, faint scattered glowing spirit motes drift in air, Push In slowly toward the cliff edge
overall_soundscape: deep wind roar across mountain, faint low resonant ambient hum
non_diegetic_music: spacious ethereal orchestral ambient, slow build
```

#### 6.4 赛博都市空镜模板

```
integrated_multimodal_description: [Shot 1] Live-action cyberpunk cinematic, wide shot, high angle, narrow city alley, tall dense buildings, colorful neon signs glow, heavy rain falls, wet pavement distorts neon reflections, steam rises from ground vents, Truck Left slowly
overall_soundscape: rain splashing, distant city traffic hum, steam hiss
non_diegetic_music: low slow synth ambient
```

#### 6.5 自然山水空镜模板

```
integrated_multimodal_description: [Shot 1] Photorealistic landscape, wide shot, eye level, quiet lake surrounded by green hills, calm water surface, soft golden morning light, gentle ripples spread outward when breeze passes, water mist hovers low above water, Static Shot
overall_soundscape: soft wind, water lapping shore, bird chirps
non_diegetic_music: light acoustic piano
```

#### 6.6 古战场废墟空镜模板

```
integrated_multimodal_description: [Shot 1] Historical cinematic, extreme wide shot, high angle, ruined ancient battlefield, broken spears and scattered stone debris on dry earth, thin dust drifts slowly, warm orange sunset side light, Push In slowly toward the wreckage distribution center
overall_soundscape: dry wind whistling, faint distant stone scrape
non_diegetic_music: solemn low strings, melancholy tone
```

#### 6.7 动态追逐场景模板

核心逻辑：速度感来自**背景视差**与**拖尾碎屑**，不是“极速”这类形容词。

- 相机链：俯冲接近→锁定主体→弹射前方→甩回后方→贴近尾部
- 主体在画面中相对位置固定，环境运动模糊但主体可读
- 主体通过拖拽碎屑、气流体现速度

#### 6.8 场景类通用约束与排坑

1. 必须写明至少3个空间锚点，禁止仅用氛围形容词
2. 光照方向必须是精确空间位置，禁止“从上方来”这类模糊描述
3. 会变化的场景维度（天气、灯光）必须降级保留强度
4. 切镜后开口方向、屏幕侧锚点必须保持连续
5. 空镜运镜平滑，单镜头主运镜≤1条

---

### 第7章 人物角色类模板

#### 7.1 核心方法论：身份逐项锚定原则

`fully_preserved` 后必须点名**至少3项具体特征**（脸/发型/肤色/体型/服装层次/配饰），仅写“完整保留角色”无效。
跨镜头一致性靠**逐字复用锚点短语**实现，不用“她/他”这类模糊指代。

#### 7.2 仙侠角色模板

##### T2VA 基础版

```
integrated_multimodal_description: [Shot 1] 3D CG xianxia style, medium close-up, eye level, young cultivator in pale flowing silk robe, long hair tied with jade hairpin, calm expression, slight robe edge flutters in breeze, soft volumetric rim light, mountain mist in background, Static Shot, preserve facial features, hairstyle and robe, identity consistent
overall_soundscape: soft wind rustling fabric, quiet ambient mountain breeze
non_diegetic_music: faint ethereal xiao melody, slow and tranquil
```

#### 7.3 真人影视剧角色模板

```
integrated_multimodal_description: [Shot 1] live-action cinematic, medium shot, eye level, adult character in simple linen outfit, natural relaxed facial expression, slight shoulder movement, subtle head turn, soft indoor window side light, shallow depth of field, Static Shot, preserve facial features, hairstyle and clothing
overall_soundscape: quiet room tone, soft fabric rustle
non_diegetic_music: N/A
```

#### 7.4 二次元动漫角色模板

```
integrated_multimodal_description: [Shot 1] cel-shaded 2D anime, medium shot, eye level, anime character with consistent hair and eye color, gentle smile, slow blink, slight head tilt, soft diffuse lighting, clean cel shading, Static Shot, preserve facial features, hairstyle and costume
overall_soundscape: quiet soft ambient breeze
non_diegetic_music: light warm piano melody
```

#### 7.5 数字人口播模板

```
integrated_multimodal_description: [Shot 1] live-action realistic, medium close-up, eye level, digital human (S1) speaks naturally: <d>[Chinese] 各位朋友，欢迎来到这里。</d>, natural lip sync, slight head sway, subtle hand gesture, soft studio fill light, plain neutral background, Static Shot, preserve facial features, hairstyle and clothing
overall_soundscape: clean clear human voice, quiet studio background tone
non_diegetic_music: N/A
```

#### 7.6 双人对话对手戏模板

```
integrated_multimodal_description: [Shot 1] live-action cinematic, medium two-shot, eye level, (S1) turns toward (S2), speaks: <d>[Chinese] 此事你确定要这么做？</d>, then (S2) replies: <d>[Chinese] 我心意已决。</d>, natural eye contact, subtle body movement, soft warm indoor lighting, Static Shot, preserve both characters' facial features, hairstyles and outfits
overall_soundscape: clear dialogue voice, quiet indoor room tone
non_diegetic_music: low subtle string pad, understated
```

#### 7.7 变身/觉醒/黑化过渡模板

核心规则：

1. 开场0-1秒仅展示一次旧形态
2. 变化从局部起始，沿可读顺序推进
3. 脸部、发型等身份核心特征全程保持可读
4. 减特征方向（老人变青年）优先用首尾帧模式，不用单镜头 morph

#### 7.8 多角色同框身份区分模板

核心策略：至少制造**两项硬差异**防止身份混合

- 服装颜色冷暖对立
- 发型轮廓差异明显
- 屏幕左右侧固定
- 道具归属明确

#### 7.9 人物类通用约束与排坑

1. 所有带人物镜头必须追加身份锁定约束
2. 特写锚定脸和发型，中景锚定服装层次和手部状态
3. 远景不要求肖像级细节，锚定体型比例与轮廓
4. 参考图排除必须写成正向职责声明，不写“不要复制姿势”
5. 跨镜头必须逐字复用锚点短语，不用代词指代

---

## 第三部分：分镜制作工业化规范

### 第8章 分镜语法基础规则

#### 8.1 切镜原则：无新信息不切镜

只有出现以下变化时才切镜：

- 新主体、新场景、新时间
- 机位视角重大变化（全景切特写、正反打）
- 角色状态重大转折
轻微拉近、小幅角度变化一律用运镜实现，不切镜。

#### 8.2 Shot编号与时间戳语法铁则

1. `[Shot 1]` 不加时间戳，从0.000秒开始
2. 后续镜头格式：`[Shot N] At 00:SS.sss, the camera cuts to ...`
3. 时间严格递增，不重叠、不倒退，不超出总时长
4. 编号连续不跳号；单镜头时长≥2.5秒，避免碎镜崩坏
5. 转场显式写明：硬切默认；柔化写 `cross-dissolve` / `fade to black`

#### 8.3 分镜内容字段归属规范

- 所有分镜时序、动作、台词、运镜、光影，全部写入视觉描述字段
- 音效按镜头时序匹配，写入 `overall_soundscape`
- 配乐全程统一描述，不按镜头拆分
- 切镜指令只写在视觉字段内，不写入音效、配乐字段

#### 8.4 各模式分镜特殊限制

| 模式 | 分镜限制 |
| --- | --- |
| T2VA | 自由度最高，角色一致性最弱 |
| I2VA | Shot1首帧锁死，后续可切镜但漂移风险上升 |
| FL2VA | 优先单连续镜头，大量切镜易破坏首尾平滑过渡 |
| L2VA | 所有镜头向末帧收敛，避免最后一镜突变 |
| Ref2VA | 长连续对话首选，可绑定多参考保证一致性 |

---

### 第9章 跨镜头状态继承机制

#### 9.1 全局上下文前置区写法

在所有 Shot 之前单独书写全局持久状态，适用于整场不变的场景、天气、角色基础状态、核心道具。

```
Global scene context for all shots:
Location: forest clearing at dusk, soft warm sunset light, lighting stays consistent in every shot.
S1: male cultivator, black robe, long hair, riding a white horse, remains mounted on horseback in all following shots;
S2: female, blue dress, standing on the ground beside the horse.
No change to location, costumes, horse, basic layout unless explicitly stated.
```

#### 9.2 单镜头继承锁标准短句

每个新镜头末尾追加一行轻量重申，仅写最易丢失的核心资产：

```
Consistency lock: S1 remains mounted on the white horse, scene, lighting, costumes unchanged.
```

#### 9.3 状态变更的显式声明规则

当状态发生改变时，必须在对应镜头显式改写继承语句，禁止隐性变化。

- 状态变更示例：`Consistency lock: S1 dismounts from the white horse now, scene and lighting unchanged.`

#### 9.4 坐骑/载具/关键道具防丢失方案

1. 全局上下文声明该资产全程存在
2. 每个后续镜头用继承锁短句重申
3. 资产消失/变更必须显式声明
4. 高稳定场次使用 Ref2VA 绑定对应参考图

---

### 第10章 资产分级管理规范

#### 10.1 资产三级分类

| 类型 | 定义 | 管理策略 |
| --- | --- | --- |
| 永久主体 | 主角、核心标志性道具、固定场景大结构 | 注册 Subject，`fully_preserved`，跨镜头持续引用 |
| 临时一次性资产 | 本场群演、路人、临时道具、一次性特效 | 不注册全局 Subject，仅在单镜头内描述，标注“仅本镜头存在” |
| 场景基底 | 建筑大结构、地形、整体光照 | 单注册环境 Subject，注明“小道具、路人不强制保留” |

#### 10.2 Subject 定义规范与优先级声明

每个 Subject 定义必须附带：身份描述、保留强度、职责边界、优先级。

```
<Subject 1>: S1 protagonist, primary speaking character, highest priority. Preserve face, hairstyle, outfit, identity across all shots.
<Subject 2>: S2 secondary character, lower priority than S1. Preserve identity when present.
```

#### 10.3 临时资产的标注与退出机制

##### 单镜头内临时资产标注

```
several anonymous crowd extras stand in the background, these background extras only exist in this shot and do not need to appear in subsequent cuts, non-speaking, untracked.
```

##### 资产退出显式声明

```
The temporary wooden box from previous shot no longer exists in this frame.
```

#### 10.4 资产锚定错误的根因与修复

| 错误现象 | 根因 | 修复方案 |
| --- | --- | --- |
| 群演抢主角锚点 | 临时人物注册为全局 Subject | 移除 Subject 绑定，标注 untracked 背景 |
| 临时道具错误继承 | 未标注一次性属性 | 注明仅本镜头存在，下一镜显式移除 |
| 角色身份互换 | 多角色无优先级、无差异标识 | 增加 primary/secondary 优先级，强化外观差异 |

---

### 第11章 人物锚定防错规范

#### 11.1 锚定错误的四大核心成因

1. 参考图质量差：多人同框、遮挡严重、光线反差过大
2. 优先级缺失：多角色未区分主次，模型随机匹配
3. 时序跳变：突然切大广角多人，模型丢失主体
4. 引用混乱：本镜不存在的角色仍写 Subject 引用

#### 11.2 参考图制作标准

1. 单张参考图仅含一个目标人物，干净正脸，无多余杂物
2. 光线、角度尽量与成片基调接近
3. 清晰露出关键锚定特征（发型、服装、配饰）
4. 同角色多张参考图打包给同一个 Subject，不拆分为多个

#### 11.3 提示词内匹配强化写法

1. 出镜即绑定 Subject 编号 + 优先级声明
2. 特写镜头明确归属：`this close-up belongs to <Subject 1> only`
3. 广角场景将主角置于画面中心前景，空间辅助匹配
4. 追加防互换约束：`Do not swap the identity of S1 and S2`

#### 11.4 分镜时序编排防错策略

1. 连续对手戏优先中近景正反打，避免突然跳超大广角
2. 角色不在当前镜头时，绝不写对应 Subject 引用
3. 角色进场、退场显式声明
4. 长场次拆分为多段 Ref2VA 任务，分段渲染后期拼接

#### 11.5 音画双绑定辅助锁定方案

说话人 ID 与 Subject 一一对应，音频参考也绑定同一 ID，音画双重锚定降低身份错配概率。

- `<Subject 1>` ↔ `(S1)` ↔ `<Audio 1>` 三者一一绑定
- 台词归属明确：`Dialogue belongs only to S1, the speaking character <Subject 1>.`

---

## 第四部分：台词与音频全规范

### 第12章 台词基础语法规范

#### 12.1 `<d>` 标签铁则

1. **标签内仅存：语言标记 + 逐字台词**，禁止混入角色名、动作、情绪、语气描述
2. 台词逐字原文保留，不改写、不翻译、不概括，标点原样保留
3. 中文统一使用 `[Chinese]` 语言标记
4. 禁止用双引号包裹台词替代 `<d>` 标签，会导致画面烧字

✅ 标准写法

```
(S1) says calmly: <d>[Chinese] 此事我心意已决。</d>
```

#### 12.2 说话人 ID 分配与复用规则

1. 每个发声主体分配唯一固定 ID：`(S1)`、`(S2)`，多人齐言用 `(S1,S2)`
2. 同角色全片复用同一 ID，不中途更换
3. 不发声的角色不分配 ID
4. ID 旁附带音色、语速描述，全部写在标签外

#### 12.3 字段边界隔离要求

- 台词、说话动作、口型约束 → 视觉描述字段
- 环境音、物理声、呼吸声 → 音效字段
- 观众侧配乐 → 配乐字段
严禁将台词写入音效或配乐字段。

#### 12.4 画外音 / 旁白专项规范

必须同时标注 `off-screen voiceover` 与 `嘴唇闭合`：

```
(S3) says in an off-screen voiceover: <d>[Chinese] 那天之后，他再也没有回来。</d> while the on-screen character's lips remain completely closed.
```

旁白使用独立 ID，不与画面角色混用。

#### 12.5 跨镜台词与截断标记

- 跨切镜连续台词：两端加 `<scenetrans>`，声明 `continues seamlessly across the cut`
- 视频末尾有意截断：台词末尾加 `<cutoff>`
- 不可辨认语音：标注 `[unclear]`，不猜测补全

---

### 第13章 音色一致性控制

#### 13.1 音色描述标准范式

结构：年龄 + 性别 + 音高 + 质感 + 语速 + 韵律

```
middle-aged male, low pitch, steady warm timbre, moderate speed, calm delivery
```

禁止使用“好听、霸气、有氛围感”等空泛形容词。

#### 13.2 Ref2VA 音频参考绑定方法

1. 在 `subject_definitions` 声明音频参考及其用途
2. `retention_analysis` 中标注保留强度为 `reference`，写明“仅参考音色，不复制原信号”
3. `detailed_description` 中通过同一说话人 ID 完成绑定

标准写法：

```
retention_analysis:
<Audio 1>: reference — the target speaker follows <Audio 1>'s voice timbre and measured delivery without copying the original signal.
```

#### 13.3 跨镜头音色统一策略

1. 同角色每镜重复统一音色描述
2. 追加一致性约束：`S1 maintains consistent timbre, pitch, speaking speed across shots`
3. 高稳定性需求全程复用同一条音频参考
4. 超出单次生成时长的片段，分段上传相同音频参考

#### 13.4 音频保留强度枚举对照表

| 强度 | 含义 | 适用场景 |
| --- | --- | --- |
| `fully_copy` | 整段音频1:1作为最终音轨 | 完全保留原声，不生成新台词 |
| `partially_copy` | 复制部分音层，部分替换 | 部分保留原声的场景 |
| `reference` | 参考音色、节奏、质感，生成新内容 | 音色克隆+新台词（最常用） |
| `weak_reference` | 仅宽泛类别相似 | 仅需性别年龄大致匹配 |

---

### 第14章 语速控制与字数预算

#### 14.1 核心机制：词数驱动语速

H3 语速由台词字数决定，不是片段时长。塞过多字会导致吞字、赶读、截断，不会自然匀速加快。
说话窗口约占片段时长的 57%，剩余为气口、环境声、动作留白。

#### 14.2 中文语速档位与系数

| 档位 | 字/秒系数 | 适用场景 |
| --- | --- | --- |
| 保守档 | 2.5–3.0 | 金句、遗言、威慑性台词 |
| 自然档（默认） | 3.5–4.1 | 绝大多数日常对话、文戏 |
| 快念档 | 5.0–6.0 | 逼问、争吵、抢话，仅限短句 |

> 
> 标点不计入字数但占用时间，标点密集的台词需降一档估算。

#### 14.3 中文台词长度速查表

| 片段时长 | 保守档 | 自然档（默认） | 快念档（慎用） |
| --- | --- | --- | --- |
| 4秒 | 10–12字 | 14–16字 | 20–24字 |
| 5秒 | 12–15字 | 18–20字 | 25–30字 |
| 6秒 | 15–18字 | 21–24字 | 30–36字 |
| 7秒 | 17–21字 | 25–28字 | 35–42字 |
| 8秒 | 20–24字 | 28–32字 | 40–48字 |
| 10秒 | 25–30字 | 35–41字 | 50–60字 |

#### 14.4 气口与节奏控制写法

1. 用句号、逗号制造自然停顿，句号停顿长于逗号
2. 台词内部可用 `<pause>` / `<inhale>` 标记停顿与吸气
3. 台词结束后预留气口，写 `嘴唇闭合、呼吸、视线微移` 等动作，避免被截断

#### 14.5 超限时处置流程（优先级从高到低）

1. **拆镜**：长台词拆分到多个镜头，逐字保留
2. **加长片段**：延长视频时长，匹配台词所需说话窗口
3. **删减冗余**：仅删信息冗余，保留情绪核心
禁止用“说快一点”替代以上操作。

---

### 第15章 乱语抑制与故障排查

#### 15.1 常见台词故障对照表

| 现象 | 根因 | 修复方案 |
| --- | --- | --- |
| 台词含糊、听不清字 | 未放入 `<d>` 标签，或写为描述句 | 严格使用 `<d>[Chinese] 逐字原文</d>` |
| AI 自创台词、乱加内容 | 标签外写台词，或标签内混描述 | 纯台词入标签，追加“禁止增删改写”约束 |
| 台词安错角色 | 说话人 ID 混乱，归属不明确 | 固定 S 编号，台词紧邻对应说话人 |
| 结尾被截断 | 台词太靠近片段末尾，无气口 | 缩短台词或延长时长，预留收尾气口 |
| 说完还在念杂音 | 时长远超台词所需，模型填充空轨 | 缩短时长或增加内容匹配时长 |
| 画外音角色张嘴 | 未标注嘴唇闭合 | 追加 `lips remain completely closed` |
| 画面烧出乱码字幕 | 标签外中文元指令过多 | 元指令移到标签外且精简，增加“画面无字”约束 |

#### 15.2 乱语抑制兜底方案

1. 所有台词严格入 `<d>` 标签，标签内绝对纯净
2. 追加约束：`speak exactly the text inside <d>, no addition, omission, paraphrase, no ad-lib`
3. 画面无字正向约束：`no subtitles, no watermarks, no readable text in the frame`
4. 本地工作流可在末尾追加人声抑制权重短语，不影响正常标签台词

---

## 第五部分：质量管控体系

### 第16章 分镜提交前终极检查卡

#### 16.1 模式终审

- T2VA 无任何 Picture 锚定、无参考锚定
- I2VA 仅有0.00首帧锚定，无多余锚定
- FL2VA 首尾双锚定时间正确，不过度切镜
- Ref2VA 所有参考资产先定义后调用，无空引用
- 无模式混用（首帧与reference不互斥混用）

#### 16.2 语法与镜头逻辑检查

- Shot1 无时间戳，后续时间严格递增
- 单镜头时长≥2.5秒，总时长在4–15秒范围内
- 每次切镜均带来新信息，无用运镜替代切镜
- 单镜头运镜≤2条，无冲突运镜叠加
- 转场写法标准，无自定义转场词

#### 16.3 人物稳定性检查

- 每镜头带身份锁定约束
- 五官、发型、服饰全程一致约束齐全
- 多人场景 S 编号唯一，身份不串
- 跨镜头人物朝向、道具、姿态逻辑连续
- 无肢体畸形、多手指约束齐全

#### 16.4 台词与音频检查

- 所有台词100%包裹在 `<d>[Chinese]</d>` 内
- 标签内只有纯台词，无修饰词
- 说话人 ID 全程固定，不串号
- 画外音已标注 off-screen + 嘴唇闭合
- 字数匹配时长，符合自然档语速
- 同角色音色描述统一，已加一致性约束
- 音效、配乐字段无台词混入

#### 16.5 特效光影与场景检查

- 法术特效已加范围锁定，防止乱飞
- 无频闪约束齐全
- 场景锚点≥3个，布局锁定
- 光影跨镜头统一，不忽明忽暗
- 状态继承锁已加，核心道具不丢失

#### 16.6 高风险镜头专项强检

- 高速打斗：已加打击滞缓，动作不堆叠
- 法术爆发：已锁范围，无全屏乱炸
- 多人混战：广角高机位，无特写混战
- 口播镜头：静态机位，无晃动
- 夜景镜头：无噪点、无频闪

#### 16.7 终审黄金铁律

1. 不乱切镜、不乱运镜
2. 不改台词、不加台词、不串台词
3. 不变脸、不变衣、不变身材
4. 不跳音色、不跳语速
5. 不乱光、不乱特效、不频闪
6. 字段绝对隔离、语法绝对标准

---

### 第17章 全分类总检查清单

#### 17.1 全局通用检查项

| # | 检查项 | 合格标准 | 严重程度 |
| --- | --- | --- | --- |
| A1 | 结构完整 | 三段式/六段式字段齐全，顺序正确 | 致命 |
| A2 | 保留强度合规 | 使用官方固定枚举，无自由措辞 | 致命 |
| A3 | fully_preserved 达标 | 后接至少3项具体特征 | 致命 |
| A4 | weak_reference 存在 | 至少一处弱参考并写明用途 | 重要 |
| A5 | 正向约束 | 所有禁用项均改写为正向状态 | 致命 |
| A6 | 锚点短语复用 | 跨镜头逐字引用身份，不用代词 | 重要 |
| A7 | 参考职责明确 | 写明负责什么、不迁移什么 | 致命 |
| A8 | 子类型不冲突 | 单条提示仅完成一个核心目标 | 致命 |

#### 17.2 – 17.5 分类专项检查

对应打斗、法术、场景、人物四大类的专项检查项，详见前文各篇章末尾的锚定禁入清单。

#### 17.6 跨分类组合检查项

- 打斗+法术：同时满足打斗接触帧与法术能量因果链
- 场景+人物：空间锚点与身份锚点同时齐全，光影反射逻辑一致
- 人物+打斗：变身过渡与打斗六拍不冲突，必要时拆分两条
- Boss战+法术：保留惯性制动逻辑，不因施法抹除体型感

#### 17.7 致命项快速对照

1. 保留关系使用自由措辞而非固定枚举
2. `fully_preserved` 后仅写“完整保留角色”
3. 仅用否定词做约束，无正向状态
4. 参考图职责不明确，越界迁移
5. 打斗蓄力未达到接触5倍时长
6. 法术无来源路径，凭空出现光效
7. 场景仅用氛围形容词，无空间锚点
8. 变身无过渡帧，直接跳变
9. 台词未放入 `<d>` 标签
10. 多角色无差异标识，身份易混合

---

### 第18章 常见故障排坑总表

#### 18.1 画面类故障

| 现象 | 根因 | 修复方案 |
| --- | --- | --- |
| 画面闪烁、光影跳变 | 无稳定光照约束，特效频闪 | 加 `stable lighting, no flickering`，限制特效亮度变化 |
| 建筑漂移、地形变形 | 无空间布局锁 | 追加3个以上位置锚点，写 `background consistent` |
| 特效乱飘、溢出主体 | 无限定范围 | 加 `magic effect localized only on xxx` |
| 肢体扭曲、多手指 | 动作堆叠过多，高速无滞缓 | 减少单镜动作，加 `impact slows down for a beat` |

#### 18.2 人物类故障

| 现象 | 根因 | 修复方案 |
| --- | --- | --- |
| 跨镜头变脸 | 无逐项身份锚定，参考不足 | 追加3项以上特征锚定，上 Ref2VA 人物参考 |
| 角色互换 | 无优先级，外观差异小 | 增加 primary 声明，强化服装、发型、位置差异 |
| 服装道具消失 | 无继承锁，状态未重申 | 全局上下文+单镜继承锁双重锁定 |
| 参考图姿势被带入 | 未声明姿势不迁移 | 明确参考图仅锚身份，姿势由分镜定义 |

#### 18.3 台词音频类故障

| 现象 | 根因 | 修复方案 |
| --- | --- | --- |
| 乱编台词、增删内容 | 台词未入 `<d>` 标签 | 严格标签包裹，追加逐字约束 |
| 音色每镜不同 | 纯文本描述，无音频锚定 | 上 Ref2VA 音频参考，绑定固定 ID |
| 吞字、赶读 | 字数超时长承载 | 拆镜或加长时长，降回自然档 |
| 画面烧字幕 | 标签外中文元指令过多 | 精简元指令，加画面无字约束 |

#### 18.4 分镜与连续性故障

| 现象 | 根因 | 修复方案 |
| --- | --- | --- |
| 自动乱切镜 | 机位视角变化过多 | 非必要变化改用运镜，加 `no unnecessary cuts` |
| 切镜后状态丢失 | 无继承机制 | 全局上下文 + 单镜继承锁 |
| 临时资产错误残留 | 未标注一次性，无退出声明 | 标注仅本镜存在，下一镜显式移除 |
| FL2VA 首尾衔接断裂 | 过度切镜破坏过渡 | 减少切镜，优先单连续镜头 |

---

## 第六部分：短剧工厂工程化落地

### 第19章 标准生产流水线

#### 19.1 剧本 → 分镜 → 提示词全流程

1. **剧本拆解**：拆分场次，提取场景、角色、动作、台词
2. **资产分级**：标记永久主体、临时资产、场景基底
3. **分镜拆分**：按4–15秒切片，分配时长，计算台词字数预算
4. **模板匹配**：从分类库调取对应基础模板
5. **变量填充**：替换角色、台词、场景、运镜变量
6. **继承补全**：添加全局上下文与单镜继承锁
7. **质量体检**：通过检查卡逐项核对
8. **提交生成**：按模式调用对应接口
9. **归档迭代**：优质结果回收入库，优化模板

#### 19.2 分镜表标准字段设计

| 字段名 | 说明 |
| --- | --- |
| shot_id | 镜头编号 |
| start_time | 起始时间 |
| duration | 镜头时长 |
| mode | 生成模式（T2VA/I2VA/FL2VA/Ref2VA） |
| framing | 景别 |
| camera_move | 运镜 |
| action | 动作描述 |
| speaker | 说话人ID |
| dialogue | 纯台词文本 |
| inherit_state | 继承状态（永久资产列表） |
| asset_scope | 资产作用范围（persist/one_shot/background） |
| lighting | 光影描述 |
| sound_effect | 音效 |
| music | 配乐 |
| constraints | 专项约束 |

#### 19.3 提示词自动编译规则

1. 按模式选择三段式/六段式骨架
2. 注入全局风格、时代锁前缀
3. 拼接参考资产定义与保留强度
4. 按时间轴组装 Shot 序列
5. 台词自动包裹 `<d>[Chinese]…</d>` 标签
6. 自动追加继承锁与一致性约束
7. 自动填充音效、配乐字段
8. 统一注入“画面无字”正向约束

---

### 第20章 模板库结构化索引

#### 20.1 JSON 分类索引结构

```
[
  {
    "category": "fight",
    "subcategories": ["unarmed", "sword", "modern_melee", "solo_form", "group_battle", "boss_fight"],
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

#### 20.2 模板调用规则

1. 基础模板仅含固定结构与通用约束，变量位用占位符标记
2. 业务层按分类、子分类、模式三级检索模板
3. 填充变量后自动补全继承锁、一致性约束
4. 组合镜头支持多模板拼接，自动处理切镜语法

---

### 第21章 API 对接与批量生成建议

#### 21.1 字段映射规则

| 提示词字段 | API 参数字段 |
| --- | --- |
| 视觉描述 | `prompt` / `integrated_multimodal_description` |
| 音效描述 | `sound_effect_prompt` / `overall_soundscape` |
| 配乐描述 | `bgm_prompt` / `non_diegetic_music` |
| 参考素材 | 单独上传资源，获取资源ID后拼接对齐文本 |

#### 21.2 批量渲染最佳实践

1. 同一场次的连续镜头复用同一组参考素材，减少重复上传
2. 按场次分组提交，保证角色、场景风格统一
3. 关键镜头先生成测试，参数稳定后批量提交剩余镜头
4. 生成结果按场次、镜号归档，配套提示词版本号

#### 21.3 版本管理与迭代机制

1. 模板库设立版本号，重大结构变更升主版本
2. 每条生成记录关联所用模板版本与参数
3. 定期回收优质与失败案例，迭代优化模板约束
4. 新增分类、子分类按现有目录结构扩展，不打乱原有层级

---

## 第七部分：附录

### 附录A 官方保留强度枚举对照表

#### 视觉参考保留强度

| 枚举值 | 含义 | 典型用途 |
| --- | --- | --- |
| `fully_preserved` | 完整保留指定特征 | 主角脸、发型、核心服装 |
| `partially_preserved` | 保留部分特征，允许指定变化 | 阶段状态改变、服装局部破损 |
| `attribute_transfer` | 属性迁移，不保留整体 | 风格、色调迁移 |
| `weak_reference` | 仅宽泛参考，不强制一致 | 氛围、构图、节奏参考 |

#### 音频参考保留强度

| 枚举值 | 含义 | 典型用途 |
| --- | --- | --- |
| `fully_copy` | 完整复制原音频 | 原声复用 |
| `partially_copy` | 部分复制音层 | 局部保留原声 |
| `reference` | 参考音色节奏，生成新内容 | 音色克隆+新台词 |
| `weak_reference` | 仅类别参考 | 性别年龄大致匹配 |

### 附录B 失效词与正确写法对照表

| 失效写法 | 正确写法 |
| --- | --- |
| 不要换边 | 冷色刃光始终在画面左侧，暖色始终在右侧 |
| 不要发光爆炸 | 风压压平衣料，瓦片震松弹起，无火光 |
| 完整保留角色 | 保留椭圆脸、赤褐色左分缝长发、灰色毛衣领口与金链 |
| 不要复制参考图姿势 | 参考图仅提供身份锚定，姿势由分镜定义 |
| 电影感光影 | 左上方硬直射阳光，阴影边缘清晰，湿地面拉长反射 |
| 极速飞驰 | 背景强视差，碎屑被主体通过向后拖拽 |
| 说得慢一点 | 以从容语速念出，句间有充足停顿 |
| 保持场景一致 | 绿色窗户在左、黑色烤箱居中、橡木长凳在右前，位置不变 |

### 附录C 参考来源与资料索引

1. MiniMax 官方 H3 提示词写作指南与 API 文档
2. `ayase0307/h3-combat-impact` 打斗六拍冲击体系
3. `kangarooking/ai-short-drama-resources` 短剧法术与人物指南
4. `SkyNotSilent/awesome-MiniMax-H3-cases` 案例库
5. `benny108/minimax-h3-prompt-engineering-cn` 中文提示词工程手册
6. 短剧工厂项目实测踩坑记录与生产规范
7. ComfyUI H3 社区工作流与最佳实践