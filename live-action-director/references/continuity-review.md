# Continuity and generation review

> 修复话术的分工：按症状定位生成失败原因读 [failure-diagnosis.md](failure-diagnosis.md)；导演模式层面的判断与冲突审计读 [realistic-direction-patterns.md](realistic-direction-patterns.md)。本文只做交付前的连续性复核顺序与最终清单，不重复那两份的内容。

Review a draft in this order. Fix errors before polishing language.

## Review order

1. Generation boundary: exact start, end, duration, and excluded future beats.
2. Asset roster: every visible principal, supporting role, crowd group, scene, state, and screen insert is bound in this group.
3. Identity hierarchy: clean assets control faces; degraded prior video does not.
4. Physical geography: landmarks, marks, routes, occluders, and forbidden zones are consistent.
5. Axis and eyelines: physical left/right and current screen placement are not confused.
6. Chronology: each shot begins at the correct action phase without replay or teleportation.
7. Dialogue timing: line ownership, pauses, O.S./V.O., lip sync, and listener reactions are correct.
8. Shot rhythm: adjacent shots perform different functions and do not duplicate composition.
9. Emotion progression: every major pivot is visible before the next action.
10. Action mechanics: hands, feet, body weight, support, distance, inertia, and obstacles are plausible.
11. Costume, props, and state: wetness, hair, jacket, drink, phone, crown, sash, and other items remain stable.
12. Crowd and background: density, zones, timing, and reactions support rather than obscure the story.
13. First and final frames: each gives a precise bridge into and out of the segment.
14. Safety wording: preserve required dialogue and plot while removing unnecessary risky phrasing.

## Reference source priority

Use this order when sources conflict:

1. latest explicit user correction;
2. latest approved position map or state still;
3. clean character four-view assets for identity;
4. approved scene and reverse-angle references;
5. approved previous video for pose, light, costume/prop state, and geography only;
6. script action and dialogue;
7. earlier drafts or generated frames.

Never let a blurry prior face override a clean character asset.

> 本条是复核顺序第 3 条的展开，也是它唯一的权威展开处：第 3 条只覆盖「干净素材压过降质前序视频」，3–7 级的完整次序以本表为准。与 [short-drama-blocking.md](short-drama-blocking.md) 的站位图优先规则冲突时，以用户最新的明确更正为最高权威。

## Map information and emotion

For every beat, identify:

- who has the information;
- who speaks and who reacts;
- the decisive word or clause;
- the exact facial pivot;
- the action that changes distance, power, or direction.

Put major emotional reversals on a face or eye close-up rather than hiding them inside a wide action shot.

## Common repairs

### A reaction seems late

Use a reaction cut while the triggering sound continues as a sound bridge. This presents simultaneous events from two viewpoints. Do not replay the scream, fall, notification, or impact.

### A dialogue shot feels static

Split the line by dramatic function, not by equal word count. Preserve the speaker's continuous audio, show the listener during the decisive clause, and allow comma or thought pauses.

### Neighboring shots feel identical

Change at least two of: subject, shot size, angle, foreground, movement, or dramatic function. A small push-in alone does not create a new shot.

After an over-the-shoulder shot, do not cut to the same subject's ordinary close-up. Use their eye/face close-up, the other person's reaction, an insert, or a two-shot with new spatial information.

### A new segment jumps at the seam

Use an action-match, eyeline, sound, prop, environmental, or occlusion bridge. Begin after the previous action phase rather than restaging it.

### The prior face is blurry or changed

Treat the previous clip as state-only reference. Open on a hand, prop, back, side profile, POV, or wider map, then reveal a clean face re-anchored to the four-view asset.

### Later groups lose secondary characters or scene detail

Repeat the complete reference roster and one-to-one bindings in every independently generated group. Model capacity or seed consistency is not a replacement for explicit references.

### A short clip contains later plot

Delete every future dialogue, revelation, prop, entrance, or action outside the requested generation boundary. The final frame prepares only the immediate next beat.

### An emotional turn is unclear

Add a face or eye close-up before the physical response. Build a readable chain, for example: relief → attraction → uncertainty → realization → deliberate withdrawal → defensive anger with residual care.

### A line is too long for one angle

Split it at a comma, accusation, reveal, or decision. Keep the audio continuous and use the listener reaction or a meaningful insert during the second clause.

### A ceremony transition teleports a character

Show a short route, step onto the stage, stair approach, or re-establishing wide shot. Lock the pool, stage, lectern, screen, and aisle. Never place people on the pool surface.

### A crowd reveal looks mechanical

If the script says phones vibrate together, synchronize the vibration but stagger looking down, lifting phones, reading, whispering, and turning toward the screen. Use close insert, medium reaction, and wide spread.

### FPV movement feels random

Name the route event causing every bank, roll, yaw, pitch, acceleration, and recovery. Strong bank belongs to a tight turn; small roll to a gentle bend; nose-down to descent; pitch-up to rise; straight flight returns toward level.

### A complex movement fails generation

Reduce simultaneous actions, keep one dominant movement per beat, clarify contact points and body support, and preserve causal order. Do not hide the key mechanics behind vague words such as “suddenly” or “naturally.”

### Safety moderation blocks the prompt

Keep all named characters explicitly adult. Preserve required dialogue. Replace unnecessary sensual, coercive, or medical-risk emphasis with neutral cinematic language that describes plot, reaction, consent, and safe body support.

## Final checklist

- The newest correction and newest approved map win; conflicting sources were resolved by the reference source priority ladder above, not case by case.
- Every beat's information owner, speaker, reactor, decisive clause, facial pivot, and distance/power change are identified.
- Every referenced image or video has one purpose.
- Clean face assets outrank prior-video faces.
- Physical geography and screen composition are both explicit.
- No action is repeated at a segment boundary.
- No two adjacent shots are functionally redundant.
- Listener reactions occur at meaningful words.
- Every major realization receives a readable facial beat.
- Hand placement, body support, and movement route are physically possible.
- Props, wardrobe, wetness, crown, sash, and crowd density remain continuous.
- Dialogue is complete, correctly assigned, and naturally timed.
- The final frame hands off only to the immediate next beat.
- The prompt contains no unnecessary moderation triggers.
