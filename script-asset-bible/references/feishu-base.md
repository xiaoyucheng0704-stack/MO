# 飞书多维表格（用户明确指定飞书时）

默认载体仍是钉钉（见 `dingtalk-base.md`）。只有用户明确说「用飞书 / 飞书多维表格 / Lark Base」时走本路径，不改默认口径。

## 1. 前置

1. 读 `lark-base` Skill 的 `SKILL.md`、`references/shared-cli-invocation.md`，以及 `scenes/build-system.md`、`scenes/table.md`、`scenes/field.md`、`scenes/mock-data.md`、`scenes/dashboard.md`。
2. 所有命令用当前用户身份 `--as user`，先用 `lark-cli contact +get-user` 确认登录人。
3. 新 Base 至少 3 类页面级产物：数据表、非表格视图（kanban）、仪表盘各算一类。

## 2. 五张表

表名、字段名、顺序与 `asset-schema.md` 完全一致，不增删列：

| 表 | 主字段 | 其余字段 |
|---|---|---|
| 人物资产 | 人物（text） | 出现集数 text、角色分类 select、音色 attachment、图片 attachment、原文描述 text、备注信息 text、状态名称 text（扩展列）、状态类型 select（扩展列）、父记录 link（本表） |
| 场景资产 | 场景名称（text） | 场景分类 select、场景图片 attachment、视觉特征 text、场景描述 text、备注 text、父记录 link（本表） |
| 道具资产 | 道具名称（text） | 道具分类 select、图片 attachment、备注 text、视觉特征 text、父记录 link（本表） |
| 集数分配 | 集数（text） | 分段 text、负责人 text、场景梳理 text、修改情况 text、制作情况 select、后期剪辑 select、字幕核对 select |
| 人物性格演变 | 人物（text） | 集段区间 text、情绪基调 text、行为表现 text、语言特征 text、关系态度 text、触发事件 text、变化幅度 select、原文依据 text |

单选选项：

- 制作情况 / 后期剪辑：`未开始`、`进行中`、`已完成`、`待返修`
- 字幕核对：同上 + `不涉及`
- 变化幅度：`延续`、`微调`、`转折`
- 角色分类：`主角`、`配角`、`NPC`
- 状态类型：`服饰`、`形态`、`阶段`、`其他`
- 场景分类：`主场景`、`次要场景`、`过场场景`
- 道具分类：`核心道具`、`剧情道具`、`氛围道具`

## 3. 建库顺序

```bash
# 1) 建 Base，同时建第一张表（--fields 传字段 JSON 数组）
lark-cli base +base-create --as user \
  --name "<项目代号> 资产表" --table-name "人物资产" \
  --fields '[{"name":"人物","type":"text"}, ...]' --time-zone Asia/Shanghai

# 2) 其余四表逐张建
lark-cli base +table-create --as user --base-token "<base_token>" \
  --name "场景资产" --fields '[{"name":"场景名称","type":"text"}, ...]'
```

`+table-create` 只有 `--name` 与 `--fields`；`--fields` 每项只允许 name / type / style / options / link_table，select 的 options 写成 `[{"name":"未开始"}]`。

## 4. 写记录

`export_tables.py` 的 `records_*.json` 是 `{fields, rows}`。写库前转成批量请求体：

```json
{"create_records":[{"人物":"玛西娅 Marcia","出现集数":"01-26、28-33","角色分类":["主角"],"原文描述":"……","备注信息":"……"}]}
```

- 一行记录对应一个对象，字段名逐字照抄。
- 单选写数组，如 `"制作情况":["未开始"]`。
- 附件列不写值，留空即可，后续在界面补传。
- 单批 ≤ 200 条，超了拆批；任一条非法整批不写，先 `+field-list` 核对字段名与选项。

```bash
lark-cli base +record-batch-create --as user --base-token "<base_token>" \
  --table-id "<table_id>" --json "$(cat records_人物资产.json)"
```

> Windows PowerShell：续行用反引号，JSON 用 `--json (Get-Content -Raw -LiteralPath '<文件>')`，不要用 `$(cat ...)`。

## 5. 视图（父子记录 + 看板）

### 5.1 父子记录层级（真实父记录 + 子记录）

人物、场景、道具三张表都用**同表父记录 + 单向关联**实现层级，不用分类分组代替。CSV/records 只带分类标签，父记录与挂接必须在建表后补。人物表比场景/道具多一层：角色父记录 → 人物记录 → 状态/服饰记录；场景/道具各是父记录 → 子记录两层。

**第一步：建「父记录」单向关联字段（关联本表、不允许多选）**

```bash
lark-cli base +field-create --as user --base-token "<base_token>" \
  --table-id "<table_id>" \
  --json '[{"name":"父记录","type":"link","link_table":"<table_id>","bidirectional":false}]'
```

**第一步之二：人物表建状态扩展列（只有人物表需要）**

```bash
lark-cli base +field-create --as user --base-token "<base_token>" \
  --table-id "<人物资产 table_id>" \
  --json '[{"name":"状态名称","type":"text"},{"name":"状态类型","type":"select","multiple":false,"options":[{"name":"服饰"},{"name":"形态"},{"name":"阶段"},{"name":"其他"}]}]'
```

**第二步：建父记录行（只填主字段，分类与素材列留空）**

```bash
lark-cli base +record-batch-create --as user --base-token "<base_token>" \
  --table-id "<人物资产 table_id>" \
  --json '{"create_records":[{"人物":"主角","备注信息":"父级记录：分组容器"},{"人物":"配角","备注信息":"父级记录：分组容器"},{"人物":"NPC","备注信息":"父级记录：分组容器"}]}'
```

场景按**场景空间/剧情关联**建父记录，例如「银蛇城堡」下挂「银蛇城堡-会议室/走廊」「银蛇城堡-寝殿/卧室」「银蛇城堡-地牢」「银蛇城堡-万蛇坑」；「雨林」「乡村」「边境小镇」「黑蛇势力」等各成一组。不得用 `主场景 / 次要场景 / 过场场景` 当父记录，场景分类只作辅助筛选。道具建 `核心道具 / 剧情道具 / 氛围道具`；父记录的主字段用 `场景名称` / `道具名称`。场景组数量随剧本，不固定 3 条。

人物记录先按普通子记录建好（挂角色父记录），再从 `records_人物资产.json` 里筛出 `状态名称` 非空的行，作为**人物状态子记录**批量建到同一张表。状态行只填主字段、出现集数、原文描述、备注信息、状态名称、状态类型和父记录，不填角色分类：

```json
{"create_records":[
  {"人物":"BELLA DAVIS｜圣坛婚礼","出现集数":"03","原文描述":"洁白婚纱＋头纱＋捧花（3-1）","备注信息":"状态资产｜所属人物：BELLA DAVIS｜服饰｜圣坛婚礼｜图片待生成","状态名称":"圣坛婚礼","状态类型":["服饰"],"父记录":[{"id":"<BELLA person record_id>"}]}
]}
```

**第三步：把每条资产子记录挂到父记录**

```json
{"update_records":{"recChild":{"父记录":[{"id":"recParent"}]}}}
```

按 `角色分类` 把人物记录挂到角色父记录，再按状态行的 `父记录` 把它们挂到对应人物记录；场景按名称所属的场景组、道具按 `道具分类` 挂到各自父记录。一条子记录只挂一个父记录。不要更新父记录行本身。状态行绝不能挂到「主角 / 配角 / NPC」角色父记录，否则会在视图里被误读成新人物。

**第四步：在表格视图启用父记录层级**

`+view-set-group` 管的是分组，这里不能用；层级是视图属性 `property.hierarchy_config.field_id`，没有类型化命令时用 raw API：

```bash
lark-cli api PATCH /open-apis/bitable/v1/apps/<base_token>/tables/<table_id>/views/<view_id> \
  --data '{"property":{"hierarchy_config":{"field_id":"<父记录 field_id>"}}}' --as user
```

**第五步：整理列显示**

隐藏 `父记录` 与分类列；`状态名称 / 状态类型` 必须保留为可见列，`音色 / 图片 / 场景图片` 也必须保留为可见列，没有文件就空着，不得因为空值隐藏这一列。人物首列 `人物`、第二列 `出现集数`，第三列放 `状态名称`，第四列放 `状态类型`；场景保留 `场景名称`、`场景图片`；道具保留 `道具名称`、`图片`。父记录行显示名称与折叠箭头，人物子记录缩进在角色父记录下，状态子记录再缩进在人物记录下，效果即「主角 → BELLA DAVIS → BELLA DAVIS｜圣坛婚礼」。如果视图只显示两层，先检查状态行的 `父记录` 是否指向人物记录，以及 `hierarchy_config` 是否仍指向同一个 `父记录` 字段。

### 5.2 制作进度看板

集数分配建一个 kanban，按 `制作情况` 分组：

```bash
lark-cli base +view-create --as user --base-token "<base_token>" \
  --table-id "<集数分配 table_id>" --json '{"name":"制作进度看板","type":"kanban"}'
lark-cli base +view-set-group --as user --base-token "<base_token>" \
  --table-id "<集数分配 table_id>" --view-id "<view_id>" \
  --json '{"group_config":[{"field":"制作情况","desc":false}]}'
```

## 6. 仪表盘

先读 `references/dashboard-visual-standards.md`，按 48 列画布定坐标，再用 `+dashboard-layout` 收尾（必须包含盘上全部组件）。

推荐最小盘：

| 组件 | 类型 | data_config | 坐标 |
|---|---|---|---|
| 人物总数 | statistics | `table_name=人物资产, count_all=true`，并加筛选 `状态名称 为空` | `(0,0,16,6)` |
| 场景总数 | statistics | `table_name=场景资产, count_all=true` | `(0,6,16,6)` |
| 变化幅度分布 | pie | `table_name=人物性格演变, count_all=true, group_by=[变化幅度]` | `(0,12,16,12)` |
| 各负责人集数 | column | `table_name=集数分配, count_all=true, group_by=[负责人]` | `(16,0,32,24)` |

人物资产包含人物主行与状态行，**人物总数不能直接 count_all**，否则会把状态行也算成人物；必须筛选 `状态名称` 为空，只统计人物主行。场景/道具表没有这一层，仍可直接计数。

主题用 `SimpleBlue`。创建后逐块 `+dashboard-block-get-data` 核对数值与记录数一致。

## 7. 验收

- 5 张表齐全，字段名、类型、顺序与契约一致；select 未被导成 text。
- 人物/场景/道具都建了同表父记录：人物 3 条角色父记录、道具 3 条功能父记录；场景按实际场景群组建父记录（如 银蛇城堡、雨林、人族乡村、人族边境小镇、黑蛇势力，数量随剧本），不是主/次/过场分类。每条子记录都有 `父记录` 关联，且只挂一个父记录。
- 人物表是三层：3 条角色父记录 → 人物记录 → 每个人物至少 1 条状态/服饰子记录；状态行的 `父记录` 指向人物记录，不是角色父记录；`状态名称`、`状态类型` 非空。
- 三张表各有一个分类单选列作辅助标签，但父子层级来自 `父记录` 字段与视图 `hierarchy_config`，不是分类分组；场景分类不参与父记录分组；表格首列显示父记录 + 缩进子记录。
- 子记录数与 `export_tables.py` 输出一致；人物/道具各另加 3 条父记录，场景表另加场景组父记录（本项目 8 条），父记录不计入资产数。`人物资产` 的资产数 = 人物主行 + 状态行，状态行不计为独立人物。
- 集数分配行数 = 剧本集数，一集一行；`分段` 是 `1-1、1-2、1-3` 并列，不是一集多行。
- 人物资产有「出现集数」且格式为 `01、02、41-44`；附件列空但备注写 `音色待生成` / `图片待生成`；场景缺图标 `场景图片待生成`，道具缺图标 `图片待生成`。
- 至少一个 kanban、一个 dashboard；仪表盘资产指标卡按子记录计数，不含父级容器行，数值与子记录数一致。

## 8. 降级

飞书未登录、无权限或 CLI 不可用时，交付 5 份 CSV + `records_*.json` 并写明降级原因；不重试同一写入，也不改用钉钉或本地文件冒充。
