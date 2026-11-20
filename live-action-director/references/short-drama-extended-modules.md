# Short-drama extended modules (optional add-back library, 14 modules)

> **本文是「可选加回模块库」，不是另一份并行契约。** 写实海外短剧（仿真人）新生成 4–30 秒的正文契约是 [short-drama-prompt-contract.md](short-drama-prompt-contract.md)（10 模块紧凑结构）。需要本文的模块时按需加回，**不改变 10 模块主干**，一个任务仍然只有一份正文契约。
>
> **什么时候加回哪个模块：**
>
> | 情形 | 加回哪个模块 | 加在哪里 |
> |---|---|---|
> | 有 2 项以上上传素材本次不激活 | `【未采用素材】` | `【参考素材】` 之后 |
> | 双人以上、或有跨镜搬动／走位 | `【场景环境与空间锁定】` 里的物理坐标与屏幕坐标分离 | `【场景环境】` 内 |
> | 分段之间有道具／服装状态交接 | `【道具与状态连续性】` | `【场景环境】` 之后 |
> | 需要逐镜显式约束景别与剪辑节奏 | `【景别与剪辑节奏】` | `【声音要求】` 之前 |
> | 跨段承接同一场戏，需要显式连续性条款 | `【连续性要求】` | 末镜之后 |
> | 需要把尾帧交接给下一段 | `【最终画面与承接】` | `【禁止内容】` 之前 |
>
> `【未采用素材】` 的算法是**全部可用资产 − 本次已引用资产**，写之前先做减法（台账 A03）。[../SKILL.md](../SKILL.md) 的硬性不变量、[../scripts/sbd-check.mjs](../scripts/sbd-check.mjs) 的分镜门禁与 [../scripts/validate_prompt.py](../scripts/validate_prompt.py) 的平台硬限检查照常适用。

## Output contract

Deliver one self-contained, copy-ready Chinese prompt. Do not begin with methodology or a summary. Use Chinese full-width brackets for every module heading, such as `【参考素材】` and `【主要人物】`.

Insert the approved storyboard in full. Restart shot numbers and the time line at 0 for each independently generated video. Describe only the story beats that can appear in this generation; do not preview later actions or dialogue.

When identities, assets, dialogue, positions, or props are already known, write them explicitly instead of leaving generic placeholders.

## Required module order

1. `【任务目标】`
2. `【参考素材】`
3. `【主要人物】`
4. `【场景环境与空间锁定】`
5. `【道具与状态连续性】`
6. `【情绪与表演】`
7. `【视觉风格】`
8. `【第一帧】`
9. `【分段镜头脚本】`
10. `【声音要求】`
11. `【景别与剪辑节奏】`
12. `【连续性要求】`
13. `【最终画面与承接】`
14. `【禁止内容】`

## Reference assets

Every independently generated group must repeat its complete reference roster and one-to-one bindings. Never assume Seedance or another generator remembers a previous group.

Bind, when relevant:

- each principal character's clean face, age, hairstyle, body, and current costume;
- current-state assets such as wet hair, crown, sash, changed clothing, injury, or held prop;
- master scene, reverse angle, detail angle, overhead view, and approved position map;
- prior video or last-frame still for pose, eyeline, lighting, geography, action phase, and prop state only;
- extras, graduates, band, dean, named students, or other supporting roles;
- projected photographs, phone-screen content, big-screen content, and important props.

Count the references accurately. State that references correspond one-to-one and that facial traits must not be mixed.

If a previous video has a blurry or distorted face, write explicitly: “上一段视频仅用于承接动作、站位、光线、服装与道具状态，不作为人物五官身份参考；人物面部必须重新严格锚定清晰四视图资产。”

If the user says not to reference the previous video, omit it completely and use a non-face bridge or a newly supplied still instead.

## Principal characters

For every named character state:

- adult status, name, age range, identity, and relationship;
- face, hair, body, and exact wardrobe source;
- current physical position and orientation;
- current emotional state, known information, and prop state.

Keep speaker and listener reactions distinct. A person without dialogue keeps the mouth closed and performs only listening or emotional reactions.

## Scene and spatial lock

Separate permanent physical geography from temporary screen placement.

State:

- fixed landmarks and their physical relationships;
- current master-camera direction and resulting screen-left/screen-right placement;
- character marks, distance, facing direction, eyelines, and 180-degree axis;
- exact entrance, exit, stage, pool, shoreline, tent, or aisle routes;
- occluders and when a character becomes visible;
- forbidden zones, such as the pool surface, fire pit, crowd bodies, light strings, railings, or blocked pathways.

Do not let a character teleport, cross through scenery, stand on water, pass through another person, or reverse direction without a motivated reorientation shot.

## Props and state continuity

Lock all visible state carried in from the previous beat: clothing, wetness, hair, crown, sash, jacket, drink, phone, diploma, hand placement, body position, and background crowd density.

Do not replay the preceding action. Begin from the exact action phase after it. Any change in a prop or costume must be shown causally on screen.

## Emotion and performance

Write a clear emotional chain for each principal character. Use restrained live-action performance through eyes, breath, swallow, blink, jaw, mouth corner, fingers, shoulders, and pauses.

Place every decisive emotional reversal on a face or eye close-up before the next large action. Do not rely only on a push-away, turn, run, or other body movement to communicate realization.

For long dialogue, preserve commas and thought pauses. Shift to the listener near the decisive clause so the reaction develops while the speaker's voice continues off screen.

## Visual style

Default to premium realistic overseas short drama, 9:16 vertical framing, natural skin texture, stable anatomy, readable night or daylight exposure, and purposeful depth of field.

Keep faces, hands, and decisive actions inside the vertical safe area. Use restrained handheld motion for intimacy and motivated FPV movement for spectacle. Avoid random camera drift, excessive blur, plastic skin, glamour filters, and an obvious AI-generated look.

## First frame

Describe the exact first-frame state: camera position, height, direction, shot size, character marks, pose, eyeline, props, background, lighting, and sound bridge.

When the prior frame cannot be copied cleanly, open on a hand, prop, back, side profile, POV, wider spatial shot, or environmental action that preserves state without inheriting a bad face.

## Timed storyboard

Use this exact structure for every shot:

`镜号01`

`时长：0—【】秒`

`镜头：【运动方式、机位、方向】`

`景别：【景别及必要变化】`

`画面：【摄影机位置、人物位置、动作因果、眼神与情绪转折】`

`台词：【人物、语气、准确台词或无】`

`嘴部状态：【现场台词／画外音／无台词有面部（必须闭唇）／无面部】`

`音效：【有来源的环境声、动作声、呼吸声】`

`末帧：【位置、姿势、视线、道具、摄影机和下一镜承接】`

`嘴部状态` 每镜必填、四选一，位置在 `台词：` 之后、`音效：` 之前；无台词镜若写了 `嘴部状态：无面部`，`末帧` 里就不得出现张嘴措辞（笑、喘、呼气、呼吸除外），否则 [../scripts/sbd-check.mjs](../scripts/sbd-check.mjs) 的 C5 会判为「仍然在说话」。`末帧` 同样是每镜必有，不只最后一镜。

Time must run continuously from 0. Give dialogue enough room for natural delivery and pauses. Use O.S. or V.O. correctly and do not repeat a line across a cut.

## Sound requirements

Require accurate lip sync, stable voice identity, natural pauses, distinct speakers, and closed mouths for non-speakers. Preserve sourced environmental and action sounds.

No narration unless scripted. No added background score unless it is diegetic and visible or otherwise established, such as a live band or portable speaker. When scripted music stops, describe the exact visual and audio cue.

## Shot-size and edit rhythm

Each cut must add information, reaction, action clarity, spatial orientation, emotional escalation, or transition. Avoid adjacent shots that repeat the same subject, size, angle, foreground, and motion. Change at least two dimensions when neighboring shots feel similar.

After an over-the-shoulder shot, do not cut to an ordinary close-up of the same subject. Use an eye/face close-up, the other character's reaction, an insert, or a two-shot with a new function.

Show the listener's reaction near the end of an important sentence. Treat 15 seconds as substantial screen time; use 15–30 seconds when the beat needs it, but let performance determine the duration.

## Continuity requirements

The latest approved position map is authoritative. Clean character assets override a degraded prior face. Prior video controls only state, action phase, geography, light, and props unless its face is explicitly approved.

For stage, ceremony, pool, or crowd transitions, show a plausible route or use a clear re-establishing bridge. Maintain the 180-degree axis, eyelines, physical left/right relationships, costume state, prop state, and background density.

## Final frame and handoff

Describe only the final state needed by the immediate next segment. Include camera position, shot size, character placement, pose, eyeline, emotion, prop state, background action, and continuing sound.

Do not include later plot information merely to prepare for a distant scene.

## Prohibitions

Include task-specific prohibitions plus:

- no face drift, age change, body change, wardrobe change, or identity mixing;
- no extra fingers, fused bodies, unnatural touch, teleportation, or action restart;
- no axis flip, unexplained direction change, prop duplication, or background geography change;
- no characters standing on water, walking through fire, railings, people, light strings, or scenery;
- no wrong speaker, lip movement from silent characters, repeated dialogue, or missing pauses;
- no random zooms, spins, shakes, excessive shallow focus, or purposeless coverage;
- no future dialogue, revelations, props, or actions outside the generation boundary.

## Final quality check

Before delivery, confirm that the prompt is self-contained, immediately copyable, dense enough to direct the generator, and not overloaded with mutually competing actions. If the requested beat is too dense for one clip, split it at a natural dramatic handoff rather than compressing performance.
