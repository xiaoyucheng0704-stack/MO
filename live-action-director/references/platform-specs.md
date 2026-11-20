# Seedance 2.5 官方平台规范

> **本文件是平台限制的唯一权威。** 全技能只有这一处定义平台硬限；其它文件只引用、不重述（重述过的两份已在合并时归并到此处）。
>
> 两个官方来源，**按分辨率优先级使用**：
> 1. `【即梦】Seedance 2.5 使用手册.md`（reviewed 2026-08-02）—— 中文界面（即梦）。
> 2. `【Dreamina】Seedance 2.5 User Guide` rev 419（snapshot 2026-08-16）—— 国际界面（Dreamina）；`## 与 Dreamina 手册的差异` 一节保留它独有的内容。
>
> 两者在时长、分辨率、素材数量上的结论**一致**；差异只在细节颗粒度。**界面与本文冲突时，以当前界面为准**，并如实说明差异，不要静默发明新限制。

## Contents

- Hard platform limits
- Input file requirements
- Stability guidance
- Supported modes and language behavior
- Prompt and timestamp behavior
- 与 Dreamina 手册的差异
- Preflight 行为
- Unverified or ambiguous items

## Hard platform limits

### Output duration

| Mode | Duration | Notes |
|---|---:|---|
| Standard generation | 4–30s | `duration=-1` may represent platform auto duration; do not assume it when the user requests an exact length |
| Ultra-long video | ~~30–180s~~（单次） | **单次生成不存在 30–180 秒**：一次生成 4–30s；成片 30–180s 由多个 20–30s 组分别生成后拼接 |
| Video extension source | ≤30s | Only a source/current result no longer than 30s can be extended |
| Added extension | 4–30s | UI duration means the added interval, not the final total |
| Extension result | ≤60s | Maximum example: 30s source + 30s extension |

**时长策略（本技能规则，非平台限制）**：时长**服务剧情**，没有固定默认值。用户没给时长时，按剧情功能、台词容量（中文约 3–5 字/秒，英文约 2.8 词/秒）与动作因果推导，并把结果标注为推算值；不要套用 15 秒。精确计时、视频延长这两类必须拿到准确时长，因为它决定结构。

### 模型版本选择（强制）

- **默认：Seedance 2.5。** 每份交付稿首屏写 `【模型】：Seedance 2.5`；校验时传 `--model 2.5`。
- **4–30 秒：一律 2.5。** 15 秒以上没有其它可选版本，也不得为了迁就低版本而拆段。
- **超过 30 秒：分段。** 成片可以 30–180 秒，但必须拆成多个 20–30 秒的组逐一生成，再拼接；**不存在「一次生成 30–180 秒」的模式**，提示词里不得写单次 180 秒。
- **2.0 只在用户明确要求时使用**：单段上限 15 秒（外部口径，生成前必须与当前界面核对）。`--model 2.0` 且时长超过 15 秒会直接报 `MODEL_DURATION_INCOMPATIBLE`，不允许只靠人记。
- **本文件是唯一权威**：其它 reference 里若把 30–180 秒写成「单次生成」，一律按本节纠正为「成片总长、分段生成后拼接」；其方法论可保留。

Standard generation uses 97–721 frames for 4–30 seconds. The official examples use 24fps frame anchors, e.g. 720 frames for 30 seconds.

### Output resolution

- Supported API/manual values: **480p** and **720p**.
- Do not claim official 1080p support from this manual.
- The UI walkthrough mentions a `720P+` label. Treat it as a UI label, not a documented 1080p parameter.

### Images

- Maximum per request: **30 images**.
- Supported formats listed in the manual's unchanged input specification: jpeg, png, webp, bmp, tiff, gif, heic, heif.
- Single image: under 30MB.
- Width/height ratio: 0.4–2.5.
- Width and height: 300–6000px.
- Prefer images within 4K for the 30-image workflow.

### Videos

- Maximum per request: **10 videos**.
- Single reference duration: nominally 2–30s; accepted tolerance shown as 1.8–30.2s.
- Total duration of all reference videos: nominally ≤30s; accepted tolerance shown as ≤30.2s.
- Formats: mp4, mov.
- Resolution: 480p–4K.
- Aspect ratio: 0.4–2.5.
- Width and height: 300–6000px.
- Total pixel range: 409,600–8,295,044.
- Single video size: ≤200MB.
- Frame rate: 24–60fps.

### Audio

- Maximum per request: **10 audio clips**.
- Single reference duration: ≤30s.
- Total duration of all reference audio: ≤30s.
- Formats: wav, mp3.
- Single audio size: ≤15MB.
- Audio-only multimodal generation is supported; an image or video is no longer mandatory.

### Mixed inputs

The Seedance 2.5 manual does **not** state a combined 12-file cap. Validate the documented per-type limits rather than reusing the Seedance 2.0 mixed-total rule.

## Stability guidance

These are quality recommendations, not upload rejection limits.

| Scenario | Stable range | Higher-risk range |
|---|---|---|
| Distinct subjects from video/audio | 1–5 | 6–10 may require more attempts |
| Subject video/audio duration | 5–10s | Longer references may reduce stability |
| Distinct subjects from images | 1–8 | 9–12 may require more attempts |
| Video used for editing | ≤20s | Longer clips may reduce edit preservation |
| Reference images for video editing | 1–5 | 6–8 may reduce stability |

For more than five subjects, separate multi-angle views into multiple images. Multiple images containing one view each are more stable than one collage containing many views.

## Supported modes

> 这一节是**手册原样列出的支持项**，不是本技能的模式清单。手册把「主模式」和「专家能力」混在一张表里；本技能按 `SKILL.md` 第一步的两层结构使用：**主模式**必须从下面标了 `[模式]` 的项里选一个，**专家能力**可以叠加到任意主模式上。`--mode` 取值只对主模式有意义。

**主模式（对应 SKILL.md 路由表）**

- 全能参考 `[模式]` / `standard`
- 首尾帧 `[模式]` / `standard`
- 超长视频 `[模式]` / `ultra_long`
- 视频延长 `[模式]` / `extension`
- 智能编辑 `[模式]` / `smart_edit` — for an already generated result
- 高级编辑 `[模式]` / `advanced_edit` — for locally uploaded video
- 视频编辑 `[模式]` / `advanced_edit` — equivalent local edit on an uploaded clip
- Spatial viewpoint modification `[模式]` / `viewpoint`
- BGM separation/removal `[模式]` / `bgm`
- Creative transfer `[模式]` / `creative_transfer`
- Green-screen editing `[模式]` / `green_screen`
- Rough/fine white-model control `[模式]` / `rough_white_model` / `fine_white_model`
- Seamless transition between two source clips `[模式]` / `seamless_transition`
- Multi-panel storyboard input `[模式]` / `storyboard`

**专家能力（不是模式，不给 `--mode` 取值）**

- Multi-character reference
- Voice-timbre reference

## Prompt structure

Official common formula:

```text
Material description
+ one-sentence overview
+ detailed story/timestamp description
+ global supplement at the end
```

Within a segment, include positive instructions for image, camera, action, dialogue, and sound, plus contextual negative instructions for unwanted content. Repeat only global constraints that genuinely need persistence.

For a complex 30s video, use:

```text
Multimodal reference layer
+ global world/visual/camera/character/performance setup
+ timestamped script with physical action and optional directing subtext
+ global continuity and negative constraints
```

For a film assembled from several segments, restating the total duration and aspect ratio at the top keeps cross-group continuity. Do not write it as a single-generation request.

## Timestamp behavior

- Native second-level interval control is supported.
- Use ordered ranges such as `[00.0-05.0s]`, `0-5秒`, or `0:30-0:45`.
- Frame anchors are supported in official examples. Assume 24fps only when the prompt or production brief establishes it.
- Attach actions, dialogue, sound effects, transitions, or edit windows to explicit time ranges when timing matters.

## Language behavior

- Priority optimization: Chinese, English, Spanish, Indonesian, Malay.
- Supported coverage: Thai, Arabic, Portuguese, Vietnamese, Japanese, Korean.
- Native-language directing prompts are supported.
- Exact target-language dialogue and subtitles should be written explicitly, with speaker binding and pronunciation/delivery intent.

## Asset tokens

Use the exact token inserted by the platform UI. Typical Chinese-interface tokens are:

```text
@图片1   @视频1   @音频1
```

Do not infer that token numbering must stop at the old 9/3/3 limits.

## Content and identity safety

The provided capability manual demonstrates photorealistic human generation but does not define every identity-binding or moderation rule. Distinguish generated fictional humans from real-person likeness use. Require authorization for recognizable real people and follow current platform policy for public figures, copyrighted characters, brands, violence, sexual content, and other sensitive material.

## 与 Dreamina 手册的差异

来源：`【Dreamina】Seedance 2.5 User Guide` rev 419（snapshot 2026-08-16）。下列内容只在该手册里出现，即梦手册未提或提得更粗；已并入本文件作为同一份权威的一部分。

**它独有的输入细节**

- 请求体上限 **64 MB**；大文件**避免用 Base64** 提交。
- 单图上限 30 MB、单视频上限 200 MB、单音频上限 15 MB（与上面的 Input file requirements 一致，此处只是并列给出）。
- 音频单段时长**标称 2–30 秒**，实现容差 1.8–30.2 秒；多段合计标称 ≤30 秒、容差 30.2 秒。
  > 上面 Images/Videos/Audio 一节把音频写成「≤30s」是同一限制的简写，两者**不矛盾**；需要精确值时用这里的标称加容差。
- 仅音频参考输入（audio-only）在 2.5 受支持。

**它独有的稳定性口径**

- 当角色的身份**全部**由静帧提供时，适用静帧口径（1–8 为佳）；**不要**因为角色数超过 5 就报稳定性告警——5 这个数是给「由参考视频/音频驱动的角色」用的。
- 稳定性排序：多张单视图图片 > 一张含多视图的拼图。

**它独有的模式备注**

- 无缝转场需要**两段有序**源视频，两段原片都不改，只生成中间的桥接。
- 粗颗粒白模目前被描述为比细颗粒更稳的生成路径。

## Preflight 行为

资产预检按以下顺序执行（来自 Dreamina 手册的校验口径，两个界面通用）：

1. 只统计**实际存在或被明确声明**的素材，绝不统计假设中的占位素材。
2. 元数据可得时，逐项检查格式、单段时长、合计时长、体积、宽高比与数量。
3. **硬限超标时停止写提示词**，改而给出具体的缩减、拆分、裁剪、转码或换模式方案。
4. 元数据不可得时**不得编造**；只有在缺失项可能阻塞提交时，才补一句简短的预检提醒。
5. 在硬限内但超出稳定性建议时，**继续**，并标注风险与一个可操作的简化选项。
6. 绝不声称提示词可以绕过上传或界面限制。

## Unverified or ambiguous items

- No official prompt character/word ceiling is stated in this manual. Do not enforce the legacy 500-character/1000-word limit.
- `720P+` appears in a UI example, while the parameter table states 480p/720p. Use the parameter table until separately verified.
- The manual links a Maya/Blender white-model plugin guide but does not document CLI commands or model channel names. Do not publish old CLI commands as 2.5 facts without current official verification.
- Per-file image/audio requirements appear in the unchanged specification column. Treat them as current operational limits while marking future changes through a source update rather than silently guessing.
