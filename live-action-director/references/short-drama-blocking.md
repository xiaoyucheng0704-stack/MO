# Scene blocking and position maps

> 配套模板：`references/spatial-fact-sheet.md`。本文给站位规程与轴线原则；落成一张可对照的表、并在交付前逐镜复核，用那份模板。

> 本技能只产出站位规程、物理坐标与屏幕坐标的分离规则、以及站位图／参考图的验收标准，**不生成图片**。要真正产出一张站位图或参考图，需要在图像工具里按本文的规程与验收标准执行；技能本身不调用图像生成。

## Build a global spatial lock

Before drafting coverage, define the scene in **physical coordinates（物理坐标）** that do not change with camera angle:

- fixed landmarks and their relationships;
- principal-character positions and facing directions;
- distances and clear movement routes;
- the primary 180-degree axis;
- permitted performance zones;
- forbidden zones where nobody or nothing may appear;
- prop locations and state.

Then describe the same geography in **screen coordinates（屏幕坐标）** from the selected master angle. Do not confuse physical left/right with screen-left/screen-right.

The latest approved position map overrides earlier generated videos and earlier drafts.

## Position-map checklist

For every principal character, specify:

- exact zone or landmark;
- facing direction and eyeline target;
- nearest character and approximate distance;
- current pose;
- entry and exit route;
- objects that may occlude them;
- objects or zones they must never overlap.

For crowds, define clusters and circulation lanes rather than placing every extra in a rigid grid.

## Axis and reverse shots

- Establish the axis between the characters or between a character and a fixed target such as a stage.
- Keep over-the-shoulder directions consistent across cuts.
- A reverse shot must show the geography that truly lies behind the subject. Elements behind the camera must not reappear in the background.
- If the camera crosses the axis, motivate it with a visible move, neutral shot, or spatial reset.

## Movement routes

Write action as a causal route: start landmark → intermediate clearance → destination. Confirm the route has enough width and no accidental obstacle.

For difficult actions, state body mechanics in phases. Examples include standing, lifting, dragging, climbing, stepping over a rail, falling, or embracing. Do not ask the model to infer a full complex action from one vague verb.

## Ceremony and state changes

Do not teleport a character from the crowd to a stage. Show at least one transition beat: turn toward the stage, release a companion, enter the aisle, climb the step, or arrive at the mark.

Likewise, show the causal action that adds or removes a sash, crown, jacket, phone, drink, or other visible state.

## Creating a position image

When editing a supplied scene image:

- preserve the base scene, camera height, lens perspective, architecture, pool, stage, paths, railings, trees, and lighting unless the user explicitly authorizes a change;
- insert only the requested characters and props;
- match perspective scale, foot contact, shadows, and occlusion;
- keep key faces and actions legible without making people too large;
- respect forbidden zones, for example no person standing on the water surface;
- use clean character assets for identity and wardrobe.

If one image cannot prove the layout, create distinct overhead, master, side, and reverse views as needed. Name and validate each file independently.

## Visual validation

Before claiming delivery, inspect the actual output and confirm:

- requested view and aspect ratio;
- unchanged base-scene structure;
- correct character count and identities;
- scale, perspective, floor contact, and shadows;
- correct physical positions and facing directions;
- no merged bodies, malformed hands, duplicated people, floating props, or forbidden-zone violations.

Report partial completion plainly if any requested view is missing or unverified.
