# live-action-director

海外仿真人短剧导演台。一份 skill，四个分支，按任务类型分流。

## 分支路由

| 你说 | 分支 | 做什么 |
|---|---|---|
| 资产提示词 / 人物形象 / 四视图 / 定妆 | **A 资产** | 出形象图、横向四格、派生状态提示词 |
| 分镜 / 视频提示词 / Seedance / 这个镜头 | **B 分镜** | 16 模式路由 + 提示词契约 + 校验 |
| 从剧本做成片 / 整集 | **C 全流程** | 剧本 → 资产 → 分镜 → 生成 → 剪辑 |
| 剪辑 / 拼接 / 成片验收 | **D 剪辑** | ffmpeg 真渲染 + 响度归一 + 验收 |

## 来源合并

| 来源 | 贡献 |
|---|---|
| seedance-director | 平台规则、16 模式路由、提示词契约、分镜 schema、validate_prompt.py、29 份知识库 |
| promo-drama-director | 资产规范（横向四格）、剧本层、节奏规则、剪辑、sbd-check 新版 |

## 关键裁决（合并时，历史记录）

> 本节记录两个来源 skill 合并时的取舍，部分阈值在后续横屏档叠加层引入后已被覆盖。当前交付口径一律以 `SKILL.md` 及 `references/landscape-film.md` 为准。

| 冲突 | 裁决 |
|---|---|
| 分镜 schema 两份 | 保留 seedance 的 short-drama-storyboarding.md 为权威 |
| sbd-check 两版 | 用 promo 新版（支持引号台词/单镜上限/P90相对规则/中文口型） |
| 节奏规则冲突 | 合并期取短剧 ≤5s 单镜；现行口径为竖屏 `<3s`、横屏 `≤12s`（见 SKILL.md 与 landscape-film.md），长篇叙事规则仅用于非短剧题材 |
| 表演方法详略 | micro-expressions.md（15KB 全库）为权威，performance.md 为速写 |
| 15 秒上限 | 废弃（Seedance 2.5 是 4–30s） |

## 目录

```
SKILL.md                    分支路由 + 各分支工作流
references/                 36 份（共用 + 各分支专用）
scripts/
  validate_prompt.py        提示词校验（平台硬限/时间戳/字段）
  sbd-check.mjs             剧本保真/口型/节奏/单镜上限
  check.mjs                 统一入口（自动找 DSH Python）
  to-script-txt.mjs         docx → 检查器格式
  read-docx.mjs             零依赖 docx 提取
  edit_tool.py              剪辑 check/render/verify
templates/
  character-image.md        形象图
  turnaround.md             横向四格（左特写+正+90°侧+背）
  storyboard.md             分镜
```

## 依赖

- node ≥ 18
- python ≥ 3.9（check.mjs 会自动找 DSH 自带 python）
- ffmpeg / ffprobe 在 PATH（仅剪辑渲染）

## 实测

| 测试 | 结果 |
|---|---|
| validate_prompt 16 个生成单元 | 16/16 PASS |
| sbd-check EP1 25 镜分镜 | PASS |
| to-script-txt 51 集剧本 | 51集/1014句 |
| edit_tool 渲染测试片 | -16.0 LUFS |
| 两集拼接（EP21+EP22） | 160.83s，无黑场无静音 |

## 边界

- 只出提示词/分镜/剪辑单/结构化数据，不代生成视频、不耗积分、不绑定出图后端
- 剧本默认只读，只有明确要求才改