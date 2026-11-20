---
name: live-action-director
version: 1.1.0
description: |
  海外仿真人短剧导演台：按任务类型自动分流。
  ① 要「资产提示词」（形象图/横向四格/派生状态）→ 走资产分支。
  ② 要「分镜 + 视频提示词」→ 走分镜分支（16 模式路由 + 提示词契约 + 校验器）。
  ③ 要「完整成片」（剧本→资产→分镜→生成→剪辑）→ 走全流程分支。
  也做剪辑（ffmpeg 真渲染）、剧本拆解、节奏推导。附校验器。
  EN aliases: live-action / photoreal human / AI live-action short drama / photoreal AI film
  (photorealistic human generation — not animation, not motion comic, not digital-avatar content).
  Use when asked to 短剧、海外短剧、推文、横屏电影、宽银幕、TVC、资产提示词、人物形象、四视图、分镜、
  Seedance 提示词、即梦、剪辑、出片、剧本拆解、storyboard、character sheet。
metadata:
  version: 1.1.0
  triggers:
    - 短剧
    - 海外短剧
    - 横屏电影
    - 宽银幕
    - TVC
    - 推文
    - 资产提示词
    - 人物形象
    - 四视图
    - 定妆
    - 分镜
    - Seedance
    - 即梦
    - 剪辑
    - 出片
  requires:
    bins:
      - node
---

# 海外仿真人短剧 · 导演台

> **本 skill 原名 `drama-director`，2026-10-23 更名为 `live-action-director`**。理由：`drama` 只说了"剧"、没说介质，与 `manju-director`（漫剧）语义重叠；新名同时覆盖竖屏短剧与横屏电影两种画幅。调用方式：`/live-action-director`。

一份 skill，四个分支。**先判断任务类型，再进对应分支，不混用。**

## 第 0 步：判断任务类型（每次必做）

| 你说的话 | 走哪个分支 | 读哪些文件 |
|---|---|---|
| 「出资产提示词」「人物形象」「四视图」「定妆」「角色资产」 | **分支 A：资产** | references/asset-standard.md + templates/ |
| 「出分镜」「视频提示词」「Seedance」「这个镜头怎么拍」 | **分支 B：分镜/生成** | references/prompt-contracts.md + short-drama-storyboarding.md |
| 「从剧本做成片」「整集」「全流程」 | **分支 C：全流程** | A → B → 剪辑 |
| 「剪辑」「拼接」「成片验收」 | **分支 D：剪辑** | references/edit-standard.md |

**判断规则**：
- 明确说「资产/形象/四视图」→ 只走 A，**不要出分镜**
- 明确说「分镜/提示词」→ 只走 B，**不要出资产**
- 说「整部剧/全集/从剧本开始」→ 走 C
- 没说清楚 → 问一句「你要资产提示词、分镜提示词，还是完整成片？」

**跨分支不调用**：走 A 时不要顺手出分镜；走 B 时不要顺手写资产。用户要什么给什么。

---

## 第 0.5 步：画幅锁（每次必做，防止横竖搞混）

**先锁画幅，再进分支。** 画幅决定节奏判据、构图语汇、剪辑画布，锁错全稿作废。

| 用户说的话 | 锁定 | 节奏档 |
|---|---|---|
| 「横屏」「电影」「宽银幕」「16:9」「21:9」「TVC」「长片」 | **横屏档** | 读 `references/landscape-film.md` §1 |
| 「短剧」「竖屏」「抖音」「红果」「9:16」「投流」 | **竖屏档**（默认） | 读 `references/rhythm.md` |
| 两者都没说 | **停下问一句**：「横屏电影还是竖屏短剧？」 | — |

**锁定后强制**：
1. 每个交付物（提示词组 / 分镜表 / 剪辑单）**顶部第一行**写 `【画幅】：16:9 横屏` ／ `【画幅】：9:16 竖屏` ／ `【画幅】：21:9 宽幕`
2. 每条提示词体内回填 `aspect_ratio=` 对应值
3. 缺 `【画幅】` 行的稿子 **不交付、不进生成**
4. 横屏档的 6 处覆盖见 `references/landscape-film.md` §0；未列出的文件一律按原文执行

**同一剧本切档**：只改顶部 `【画幅】` 行 + 校验参数，稿子结构不变。

**与第 0 步合并成一条消息**：分支没定 + 画幅没定**同时成立**时，**只发一条问询，不要分两轮**。顺序：先报剧本体检（集数/场数/角色数/原语言/剧本内有无画幅线索，只读不改）→ 再列两个待定项 → 末尾给最省事的回法示例（如「B，横屏」）。

---

## 第 0.6 步：选交付外壳（output mode）

分支与画幅定好后，再定「返回什么形态」。交付外壳与分支正交：任何分支都可以只给某一个产物。用户没说时按默认外壳走；一旦指定，非 `full-direction` 一律 artifact-only——不附加素材映射、导演说明、方法论或稳定性提示。

### 输出的默认外壳

未指定交付物时给完整方案：推荐模式 / 平台设置 / 素材映射 / 导演说明 / 连续性与禁止项 / 可直接复制的提示词 / 稳定性提示（空节省略）。

| 外壳 | 用户说法 | 返回 |
|---|---|---|
| `full-direction`（默认） | 不指定 | 完整方案 + 提示词 + 稳定性提示 |
| `prompt-only` | 只要提示词 / 只给提示词 | 一个围栏代码块，正文自包含，不写块外说明 |
| `script-only` | 只要脚本 | 可拍摄脚本，不含素材表与平台外壳 |
| `diagnosis-only` | 只诊断 | 成因、矛盾点、薄弱控制项；不交改好的全稿 |
| `revision` | 按这个结构改写 | 保留结构 + 逐条说明改动 + 改后产物 |
| `artifact-only` | 只要分镜 / 只要这一镜 / 只要站位图 / 只要摘要 | 只给该产物，不加方法论 |
| `keyframe-two-stage` | 关键帧两段式 | 先 T2I 定帧提示词，再 I2V 运动提示词 |

逐模式的可执行检查清单与硬约束见 [delivery-modes.md](references/delivery-modes.md)；与本节冲突时以本节为准。

---

## 分支 A：资产提示词

### 适用场景
- 快速产出全剧所有角色的资产提示词（3 天一部剧的节奏）
- 用户给剧本 + 人物设定，需要形象图/四视图的提示词


### 工作流
1. 读剧本（**只读，不改**）
2. 抽视觉事实：角色外观、年龄节点、服装、不可变特征
3. 出 L1 形象图提示词（每角色 1 张）
4. 出 L2 横向四格提示词（每角色每套服装 1 张）
5. 出 L3 派生状态提示词（伤/血/年龄/服装变化）
6. 存成可复制的文本文件

### 三级资产
| 级别 | 内容 | 用途 |
|---|---|---|
| L1 形象图 | 头肩/半身定妆，带场景虚化 | 导演确认"像不像" |
| L2 横向四格 | 左特写 + 正 + 90°侧 + 背 | 身份锚点 |
| L3 派生状态 | 伤/血/年龄/服装变化 | 特定场次 |

### 横向四格版式（**不是田字格**）
```
┌──────────┬──────────┬──────────┬──────────┐
│  头部    │  正面    │  90°侧   │  背面    │
│  特写    │  全身    │  全身    │  全身    │
│ (到胸口) │          │ (朝左)   │          │
└──────────┴──────────┴──────────┴──────────┘
```
- 16:9，白色无缝棚拍，带淡灰渐变
- 左格特写约占 1/4 宽，脸部是全身头部的 2.5–3 倍
- 三具全身等高等距，脚底同一水平线
- **无分割线、无文字、无编号、无箭头**
- 柔和正面光，淡接触阴影
- 配饰必须可辨（胸针/腰带/臂环/鞋带）

### 命名
`角色_编号服装名_v版本`，编号沿用用户既有习惯（如 `ENNIUS_03马场看比赛装_v1`）

### 关键约束
- 只出提示词，**不绑定任何出图后端**（即梦/Agnes/GPT Image 都可）
- 一个角色一套服装一张四格
- 剧本里的外观事实必须逐条落实到提示词，不能漏（如"左脸鳞片、左眼小"）

### 模板
- templates/character-image.md（形象图）
- templates/turnaround.md（横向四格）

---

## 分支 B：分镜 + 视频提示词

### 适用场景
- 只要分镜，不需要资产
- 只要某个镜头的 Seedance 提示词
- 补拍单镜、改一镜

### 工作流
1. 锁定请求：主模式、时长、画幅、语言、**模型（默认 Seedance 2.5）**
2. 素材清点：保留用户界面原样 token（`@图片N` / `@Image N`）
3. 素材锁表：每个素材一行，写明保留什么、不继承什么
4. 填空间事实表：按 `references/spatial-fact-sheet.md` 的模板写世界坐标、轴线、光源、距离、道具；**两人以上/正反打/跨切位移/方向性光源命中即必填**
5. 设计时间：按剧情功能 + 台词容量推导，不平摊
6. 写分镜（schema 见下；画面里的屏幕方位由事实表换算，不凭感觉写）
7. 逐拍复核：按事实表 6 项逐镜打勾（剧本对位／方位轴线／光位／跨切距离／表情可读性／末帧与嘴部），未过不得进提示词
8. 写提示词（按模式契约）
9. 跑校验（自动闸门只查格式与节奏，不能替代第 7 步）

### 16 模式路由（选一个主模式）

| 要做什么 | 模式 | 校验器 mode |
|---|---|---|
| 新建 4–30s 单镜 | 全能参考 | standard |
| 有首帧/尾帧 | 首尾帧 | standard |
| 恰好 30s 逐秒控 | 时间戳 30 秒 | standard |
| 30–180s 成片 | ~~超长视频（单次）~~ | **单次生成无此模式：拆成 20–30s 组生成后拼接** |
| 延长已有视频 | 视频延长 | extension |
| 局部改已生成 | 智能编辑 | smart_edit |
| 本地视频标注改 | 高级编辑 | advanced_edit |
| 只改机位/POV | 空间视角修改 | viewpoint |
| 去 BGM | 音轨编辑 | bgm |
| 迁移运镜/节奏 | 迁移创意 | creative_transfer |
| 绿幕合成 | 绿幕编辑 | green_screen |
| 粗/细白模 | 白模 | rough_white_model / fine_white_model |
| 两段加桥接 | 无缝转场 | seamless_transition |
| 多格图动起来 | 多宫格分镜 | storyboard |

完整契约见 `references/prompt-contracts.md`；装配顺序见 `references/prompt-blueprints.md`。

### 分镜 schema（每镜必填）
```
镜号NN
时长：X—Y秒
镜头：【机位、运动、方向、速度、稳定度】
景别：【大特写／特写／近景／中近景／中景／小全景／全景／大远景】
画面：【物理位置、屏幕构图、动作因果、视线、表演、镜头路线】
台词：【说话人、语气、准确台词；画外音标 V.O.】
嘴部状态：【现场台词／画外音／无台词有面部（必须闭唇）／无面部】
音效：【有动机的现场声与环境声】
末帧：【姿态、位置、视线、道具状态、下一镜交接】
```
字段前缀必须行首独占一行，校验器靠这个识别。

### 节奏硬约束（竖屏档 · 横屏改读 `references/landscape-film.md` §1）

> ⚠️ **下表是竖屏档专属。** 交付物顶部写的是 `【画幅】：16:9 横屏` 或 `21:9 宽幕` 时，整表由 `landscape-film.md` §1 覆盖（单镜 ≤12s、P10 ≤3s、CONTRAST ≥2.0x、长镜合法），本节不适用。

| 镜头类型 | 时长 |
|---|---|
| 反应镜 | 0.5–1.5s |
| 信息镜 | 1–2s |
| 对白镜 | 2–4s |
| 情绪镜 | 2–3s（不是长镜） |
| 动作镜 | 1–2s |
| **常规上限** | **< 3s（硬约束）** |
| 例外 | 10–30s，仅一镜到底/穿越机/FPV，必须显式声明 |

**时长三步推导**：功能占比（建立/发展/转折/高潮/收束）→ 台词容量（英文 2.8 词/秒）→ 动作因果。绝不平摊。
校验标准：CONTRAST ≥2.5x、P10 ≤1.2s、**单镜 ≤3s**（一镜到底/穿越机除外）。

**长台词必须拆散**：单段超过 6 词（英文）/12 字（中文）必须拆成 2 段以上，中间至少插 1 个反应镜。禁止一个人连说 3 秒以上。

### 提示词写法
顺序：全局意图 → 素材绑定 → 时间顺序执行 → 声音 → 连续性 → 禁止项

- 素材绑定要精确：「@图片1 用于 MARCIA 的身份/鳞片/罩袍」，不写"完全参考 @图片1"
- 台词逐字保留原语言，不翻译不改写
- 禁止项保护本任务，不套固定模板
- 少用技术炫词，多用物理光/质感/运动/材质

### 校验
```bash
# 闸门 1：画幅一致性（每份稿必跑，先于其他）
node scripts/aspect-check.mjs <稿.md> [--expect 16:9|9:16|21:9]

# 闸门 2：提示词与节奏
python scripts/validate_prompt.py --mode <mode> --duration <秒> --prompt-file <file> [--image-count N] [--resolution 480p|720p]
# 竖屏档（默认，判据 3s / 1.2s / 2.5x）
node scripts/sbd-check.mjs <script.txt> --episode N --draft <分镜.md>
# 横屏档（判据 12s / 3s / 2x）
node scripts/sbd-check.mjs <script.txt> --episode N --draft <分镜.md> --shot-max 12 --p10-max 3 --min-contrast 2
```

**闸门只覆盖格式与节奏**：越轴、光位反、跨切跳距离、剧本漏拍、背光表情由 `references/spatial-fact-sheet.md` 的逐拍复核负责；闸门 PASS 不等于分镜合格。

---

## 分支 C：全流程

剧本 → 资产 → 分镜 → 生成 → 剪辑。

1. **剧本层**：docx 解析、拆集拆场拆角、抽视觉事实
   ```bash
   node scripts/to-script-txt.mjs <剧本.docx> --out script.txt --lang en
   ```
2. **资产层**：走分支 A
3. **分镜层**：走分支 B
4. **生成层**：拆生成单元（默认 20–30 秒/组，≥4 秒为下限），写提示词，跑校验
5. **剪辑层**：走分支 D

**顺序强制**：资产未确认不出分镜；分镜未复核、未校验不出提示词。

---

## 分支 D：剪辑

### 剪辑单
```markdown
# EP001 剪辑单
- 成片目标时长：63.50 秒
- 画幅与帧率：【按第 0.5 步的画幅锁填】竖屏 9:16 · 720×1280 ／ 横屏 16:9 → 1920×1080 ／ 21:9 → 2560×1080 · 24fps
- 交付响度：-16 LUFS
- 字幕：硬字幕 / 无

## CUT-EP001-001 · 场次名
- 来源：MOTION-001 · videos/SHOT-001.mp4
- 入点：0.00
- 出点：3.00
- 时长：3.00
- 取舍：入点理由 / 出点理由
- 声音：保留原声 / 配音 / 环境声
- 字幕：台词原文
```

### 命令
```bash
python scripts/edit_tool.py --project-root <项目根> check <EP目录>
python scripts/edit_tool.py --project-root <项目根> --no-subtitles render <EP目录>
python scripts/edit_tool.py --project-root <项目根> verify <EP目录>
```

### 验收
| 项 | 标准 |
|---|---|
| 时长差 | ≤0.1s |
| 画幅/帧率 | 等于交付规格 |
| 响度 | -16 LUFS |
| 真峰 | ≤-1 dBTP |
| 坏帧/亮度跳变 | 无 |

### 集间拼接（两集连播）
1. 先 probe 两集规格（分辨率/帧率/音频），不一致先统一
2. 检测接缝黑场（`blackdetect`）
3. 截掉黑场 + 交叉淡化（`xfade` + `acrossfade`）
4. 拼接后复检：无黑场、无静音断点、响度达标

---

## 通用规则

### 只读原则
剧本是**输入**，不是输出。拆解、分镜、生成、剪辑全程只读。发现剧本问题**报告**，不擅自改。
只有用户明确说「写剧本/改剧本」才动笔。

### 边界
- 只产出提示词、分镜、剪辑单、结构化数据
- 不代生成视频、不耗积分、不绑定出图后端
- 不编造素材编号、台词、视觉细节（除非标注「补充创意」）

### 版本与成组时长（强制）

- 模型默认 **Seedance 2.5**，每份稿首屏写 `【模型】：Seedance 2.5`；15 秒以上只能用 2.5。
- **30–180 秒指成片总长**：由多个 20–30 秒的组分别生成后拼接，不存在「一次生成 180 秒」。
- 成组时长：一个完整叙事单元按 **20–30 秒**设计，**不默认 15 秒**；短于 20 秒只用于单点钩子，并在交付时说明理由。
- 一组只承载一个叙事单元（一个转折或一条动作链）；超过 30 秒必须拆，不靠拉长镜头凑时长。

### 语言
- 台词逐字保留原文语言，不翻译
- 导演指令用用户工作语言

---

## 参考文件索引

### 共用（四个分支都用）
| 主题 | 文件 |
|---|---|
| 平台硬限（唯一权威） | references/platform-specs.md |
| **画幅锁档位（横屏电影 / 竖屏短剧）** | **references/landscape-film.md** |
| **意图·表演·物理事实（写法纪律）** | **references/performance-and-intent.md** |
| 各模式提示词契约 | references/prompt-contracts.md |
| 装配顺序 | references/prompt-blueprints.md |
| 分镜 schema | references/short-drama-storyboarding.md |
| 失败诊断 | references/failure-diagnosis.md |
| 错误台账 | references/process-error-ledger.md |
| 素材绑定与多模态 | references/multimodal-patterns.md |

### 分支 A 专用（资产）
| 主题 | 文件 |
|---|---|
| 资产规范（仿真人） | references/asset-standard.md |
| 横向四格模板（仿真人） | templates/turnaround.md |
| 形象图模板（仿真人） | templates/character-image.md |


### 分支 B 专用（分镜/生成）
| 主题 | 文件 |
|---|---|
| 节奏规则 | references/rhythm.md |
| 单镜时长真实分布 | references/shot-duration-reality.md |
| **空间事实表与逐拍复核（分镜必填）** | **references/spatial-fact-sheet.md** |
| 景别运镜 | references/cinematography.md |
| 光线材质 | references/quality-anchors.md |
| 微表情 | references/micro-expressions.md |
| 声音与多语种 | references/audio-tags.md |
| 长篇叙事 30–180s | references/long-form-storytelling.md |
| 白模/绿幕/转场 | references/industrial-workflows.md |

### 分支 C 专用（流程）
| 主题 | 文件 |
|---|---|
| 剧本层（四步转译/原子微节拍） | references/script-layer.md |
| 表演写法 | references/performance.md |
| 走位与站位 | references/short-drama-blocking.md |
| FPV/群像/仪式走位 | references/short-drama-sequences.md |

### 分支 D 专用（剪辑）
| 主题 | 文件 |
|---|---|
| 剪辑施工与验收 | references/edit-standard.md |
| 视频编辑 | references/video-editing.md |

### 按需参考（不进主流程，被点到才读）
| 主题 | 文件 |
|---|---|
| 交付外壳逐模式边界 | references/delivery-modes.md |
| 模式决策路由表 | references/workflow-router.md |
| 官方提示词结构范例 | references/official-prompt-structure.md |
| 各模式精选示例 | references/mode-examples.md |
| 交付前连续性复核 | references/continuity-review.md |
| 定时分镜标准（旧版，权威以 short-drama-storyboarding.md 为准） | references/storyboard-schema.md |

### 脚本
| 脚本 | 用途 |
|---|---|
| scripts/validate_prompt.py | 提示词校验（平台硬限/时间戳/字段） |
| scripts/aspect-check.mjs | **画幅一致性闸门**（A1 声明 / A2 回填 / A3 构图语汇越界） |
| scripts/check-vertical-baseline.mjs | **竖屏污染检测**（18 个受保护文件的字节基线比对） |
| scripts/sbd-check.mjs | 剧本逐字保真/口型/节奏/单镜上限 |
| scripts/check.mjs | 统一入口 |
| scripts/to-script-txt.mjs | docx → 检查器格式 |
| scripts/read-docx.mjs | 零依赖 docx 提取 |
| scripts/edit_tool.py | 剪辑 check/render/verify |
