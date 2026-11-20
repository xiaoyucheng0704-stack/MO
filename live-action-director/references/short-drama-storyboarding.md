# Timed storyboard standard

> **Token 与字段约定**（写任何短剧稿前先确认这两条）：
> - 素材 token 用**用户界面原样**的写法——中文界面 `@图片N`/`@视频N`/`@音频N`，Dreamina 国际界面 `@Image N`/`@Video N`/`@Audio N`。不要改写用户已贴出的 token。素材绑定写在 `【参考素材】` 模块里（见 [short-drama-prompt-contract.md](short-drama-prompt-contract.md)），本文件只规定**逐镜字段**。
> - 字段前缀必须行首独占一行，验证器按行首前缀识别；挤在 `画面：` 那一行尾巴上等于没写。

## Required shot schema

Use full text, not a table. Unless the user supplies another schema, write:

镜号01

时长：0—【】秒
镜头：【机位、运动、方向、速度、稳定度】
景别：【大特写／特写／近景／中近景／中景／小全景／全景／大远景】
画面：【physical position, screen composition, causal action, eyeline, performance, and camera route】
反应：【only when the user requests this field】
台词：【speaker, delivery, exact dialogue, O.S. or V.O. when appropriate】
嘴部状态：【现场台词／画外音／无台词有面部（必须闭唇）／无面部】
音效：【only motivated production and environmental sound】
末帧：【pose, position, eyeline, prop state, and handoff to the next shot】

Every field prefix must start at the beginning of its own line — the checks read the `时长：镜头：景别：画面：台词：嘴部状态：音效：末帧：` prefixes, so a field squeezed onto the tail of the `画面：` line is invisible to them.

`嘴部状态` and `末帧` are both **required on every shot**, not only on the last one. Pick exactly one mouth state: on-camera dialogue, off-screen voice, no dialogue with a visible face (lips must stay closed), or no face in frame. The **full** 景别 vocabulary is defined once in [cinematography.md](cinematography.md) § 一 and is repeated identically here and in [short-drama-prompt-contract.md](short-drama-prompt-contract.md); a storyboard written from one file and checked by the other's rules was the original source of the C5 failure, so keep the field sets in step when editing any of the three.

Start each independently generated clip at 0 seconds.

## Timing and dialogue

- Time the performance, not merely the word count. Include punctuation pauses, breathing, listening, and physical action.
- AI-human speech may need slightly more room than live-action speech.
- A long line may continue across several shots. Keep the voice continuous, and label off-screen portions as O.S.
- Place the listener reaction on the decisive clause or final words, not several seconds after the line ends.
- A comma, ellipsis, or dramatic hesitation should have visible timing when it changes meaning.
- Never force a segment to exactly 15 or 30 seconds. Prefer 15–30 seconds when practical, then split overloaded material at a stable handoff.

## Shot-size and cut rhythm

Every cut must change dramatic function. Avoid adjacent shots that repeat the same subject, size, angle, foreground, movement, and depth.

When two neighboring shots feel similar, change at least two of these:

- shot size;
- camera angle or side of the subject;
- foreground layer;
- primary subject;
- depth relationship;
- movement pattern;
- dramatic purpose.

Do not solve repetition by renaming a near-identical composition from “近景” to “中近景.”

After an over-the-shoulder shot, do not cut to an ordinary close-up of the same subject with almost the same angle. Use a tighter face/eye close-up, the listener's reaction, a meaningful two-shot, an insert, or a new angle with a different function.

## Emotional coverage

Map the exact pivot before selecting the shot. A meaningful reversal such as panic → relief → suspicion → realization → withdrawal → performed anger must receive a readable facial or eye close-up at the decisive instant.

Do not let a physical separation replace the missing realization beat. Show what the character understands before or during the action.

Use restrained actor behavior: breath change, blink delay, pupil focus, swallow, jaw tension, lip pressure, finger contraction, shoulder release, and a short stillness. Avoid constant exaggerated expressions.

## Action coverage

Break difficult movement into causal phases but keep momentum continuous. Make hand placement, weight support, distance, direction, and inertia explicit.

If the full action is visually important, retain the complete action in one readable wide or side shot and use inserts only around it. If the model repeatedly fails, reduce simultaneous actions, simplify the camera, and move reaction coverage to separate shots without changing the story.

## Camera movement

Use restrained handheld motion for human proximity and urgency. Every push, pull, pan, track, orbit, tilt, or rack focus needs a target and a story purpose.

Avoid random rotation, gratuitous shake, camera-body intersections, or movement that reverses direction without motivation.

## Sound and speech

- No background music or narration unless the scene itself contains a visible or established music source.
- Keep voices distinct and lip sync accurate.
- Only the speaking character moves their lips; listeners keep mouths closed and react naturally. State which one applies in `嘴部状态`, and never leave a wordless shot's `末帧` with the lips open.
- Carry continuous ambience and dialogue across cuts as sound bridges.
- Name concrete sounds: footsteps, fabric, breath, fire, water, crowd murmur, phone vibration, glass, wood, or wind.

## First and last frames

The opening shot should inherit the preceding state without simply replaying the previous last frame. Prefer an action-match detail, prop insert, back/side view, POV, reaction, or wider re-establishing shot.

The last frame must state:

- exact character pose and location;
- current eyeline;
- prop and costume state;
- camera location and size when relevant;
- the unfinished action or stable state that the next segment can inherit.
