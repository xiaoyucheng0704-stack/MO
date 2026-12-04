# MO

个人 AI Agent Skill 仓库。Skill 遵循通用 `SKILL.md` 规范：每个目录一个技能，附 `references/`、`scripts/`、`templates/` 等资产。

## 技能索引

| 技能 | 作用 | 入口 |
| --- | --- | --- |
| `live-action-director` | 海外仿真人短剧导演台：资产提示词（形象图 / 横向四格 / 派生状态）与分镜 + 视频提示词两条分支，含模式路由、提示词契约与校验器 | [live-action-director/SKILL.md](live-action-director/SKILL.md) |
| `script-asset-bible` | 从剧本生成可开工的资产 Bible：按集-节切分全篇，抽取人物设定与分时期性格演变，梳理场景 / 道具资产，产出关键帧与集数分配，交付人物设定 / 关键帧 Word 与资产汇总表 | [script-asset-bible/SKILL.md](script-asset-bible/SKILL.md) |

## 安装

把技能目录复制到本机 Agent 的 skills 目录即可：

```bash
cp -r live-action-director <skills-root>/live-action-director
cp -r script-asset-bible <skills-root>/script-asset-bible
```
