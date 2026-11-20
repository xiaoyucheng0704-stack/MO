# 模板与指令冲突审计 / Template and instruction conflict audit

> **`scripts/validate_prompt.py` 测不出这一层冲突。** 它的冲突检查只覆盖**直接的**时间轴、光学与音频矛盾：只要没有两条时间戳／镜头参数／音频要求字面上打架，它就报 `NO_CONFLICT`。它读不出「同一份提示词里两条风格指令在语义上互斥」。
> **已实测**：把 `一镜到底，固定机位，同时频繁切换正反打；人物始终距离镜头两米，但最后脸部填满画面` 交给校验器，结果是
> `✅ [NO_CONFLICT] No direct timing, optical, or audio contradiction detected.` 与总判 `PASS — 0 errors, 0 warnings`（exit 0）。
> **PASS 不等于「没有冲突」**——这份稿子里的每一条判据都自相矛盾。
> 因此：**出稿前必须用下面的清单逐条人工过一遍。** 判据来自 [realistic-direction-patterns.md](realistic-direction-patterns.md) 的 Conflict/Contradiction audit 一节，本文是它的独立可执行版本，逐条照录、不改写；修复话术不在这里重复，按症状去 [failure-diagnosis.md](failure-diagnosis.md)，按导演模式去 [realistic-direction-patterns.md](realistic-direction-patterns.md)。

## Conflict checklist

Do not rewrite the criteria below: the English lines are the judgment criteria verbatim, the Chinese lines under them are only reading aids. [realistic-direction-patterns.md](realistic-direction-patterns.md) remains the authority if the two ever disagree.

Resolve these before drafting:

- casual phone video versus extreme shallow depth of field or impossible stabilized motion;
  中文：随手拍的手机视频 ↔ 极端浅景深或不可能稳定的运镜。
- fixed social distance versus face-filling close-up;
  中文：固定的社交距离 ↔ 脸填满画面的特写。
- one take versus cut, reverse-shot, or instant viewpoint change;
  中文：一镜到底 ↔ 切镜、正反打或瞬间换视角。
- third person versus camera owned by a character;
  中文：第三人称 ↔ 摄影机属于某个角色的主观视角。
- no two-shot versus shoulders, reflections, or silhouettes of both characters;
  中文：不许两人同框 ↔ 画面里出现两人的肩膀、倒影或剪影。
- full-character reference versus redesigned wardrobe or accessories;
  中文：完整人物参考 ↔ 重新设计的服装或配饰。
- exact duration versus dialogue and actions that cannot fit;
  中文：精确时长 ↔ 塞不进去的台词与动作。
- natural acting versus muscle-by-muscle expression checklists;
  中文：自然表演 ↔ 逐块肌肉的表情清单。
- no BGM versus requested score;
  中文：不要背景音乐 ↔ 要求配乐。
- protected source footage versus a global restyle or edit;
  中文：受保护的源片段 ↔ 整体换风格或整体改动。
- changed story outcome versus stale physics, sound, camera, or final constraints from the old outcome.
  中文：改了剧情结局 ↔ 旧结局遗留的物理、声音、机位或结尾约束。

When a lower-priority style wish conflicts with an explicit camera, identity, duration, or edit lock, preserve the lock.

## 怎么用这份清单

1. **成稿前**扫一遍：这份提示词里是否同时出现了上面任意一条的两侧？
2. 逐条标注三种状态：无冲突 / 已消解 / 待用户裁决。标「已消解」的必须能指出消解它的那句话。
3. 与显式锁冲突时**改风格愿望，不改锁**：机位、身份、时长、编辑目标、受保护的源片段都是锁（清单最后一行）。
4. 用户只要诊断时，把这份标注清单直接作为交付物的一部分；用户只要成稿时，标注留在内部，不写进回答。
5. 两份提示词契约的机械检查仍然要跑：分镜跑 [../scripts/sbd-check.mjs](../scripts/sbd-check.mjs)，成稿跑 [../scripts/validate_prompt.py](../scripts/validate_prompt.py)。这两项都不替代本清单。
