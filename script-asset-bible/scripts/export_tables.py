#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""导出 5 张资产表：CSV（Excel 可直开） + records JSON（多维表格批量写入）

用法：
    python export_tables.py --data <bible.json> -o <输出目录>
"""
import argparse
import csv
import json
import re
from pathlib import Path

TABLES = {
    "人物资产": ["人物", "出现集数", "角色分类", "音色", "图片", "原文描述", "备注信息", "状态名称", "状态类型"],
    "场景资产": ["场景名称", "场景分类", "场景图片", "视觉特征", "场景描述", "备注"],
    "道具资产": ["道具名称", "道具分类", "图片", "备注", "视觉特征"],
    "集数分配": ["集数", "分段", "负责人", "场景梳理", "修改情况", "制作情况", "后期剪辑", "字幕核对"],
    "人物性格演变": ["人物", "集段区间", "情绪基调", "行为表现", "语言特征", "关系态度", "触发事件", "变化幅度", "原文依据"],
}


def pname(c):
    return f"{c.get('name','')} {c.get('name_en','')}".strip()


def episodes_of(c):
    """由 coverage 集段归并出出现集数：两位补零，连续集合并为 41-44。"""
    nums = set()
    raw = c.get("episodes")
    if isinstance(raw, (list, tuple)) and raw:
        for x in raw:
            try:
                nums.add(int(x))
            except (TypeError, ValueError):
                pass
    if not nums:
        for m in re.finditer(r"(\d+)-\d+(?:\s*[~～]\s*(\d+)-\d+)?", str(c.get("coverage", ""))):
            a = int(m.group(1))
            b = int(m.group(2) or a)
            nums.update(range(min(a, b), max(a, b) + 1))
    if not nums:
        return "原文未设定"
    nums = sorted(nums)
    runs, start, prev = [], nums[0], nums[0]
    for n in nums[1:]:
        if n == prev + 1:
            prev = n
            continue
        runs.append((start, prev))
        start = prev = n
    runs.append((start, prev))
    return "、".join(f"{a:02d}" if a == b else f"{a:02d}-{b:02d}" for a, b in runs)


def raw_desc(c):
    """原文描述：只拼设定项（性别/年龄/族属/外貌/造型），带首现集段锚点。"""
    if c.get("quote"):
        return c["quote"]
    parts = [str(c.get(k) or "").strip() for k in ("gender", "age", "species", "appearance")]
    parts = [p for p in parts if p]
    body = "；".join(parts)
    anchor = c.get("first_appear") or ""
    return f"{body}（{anchor}）" if anchor else body


def note_info(c):
    """备注信息：编号/定位/族属/身份/首现/别名/素材缺口，不含情节。"""
    if c.get("note_card"):
        return c["note_card"]
    bits = [
        str(c.get("id") or ""),
        str(c.get("role") or ""),
        str(c.get("species") or ""),
        str(c.get("identity") or ""),
        f"首次出场 {c.get('first_appear')}" if c.get("first_appear") else "",
    ]
    aliases = [a for a in (c.get("aliases") or []) if a and a != c.get("name")]
    if aliases:
        bits.append("别名：" + "、".join(aliases[:8]))
    if not c.get("voice_file"):
        bits.append("音色待生成")
    if not c.get("image_file"):
        bits.append("图片待生成")
    return "｜".join(b for b in bits if b)


def category(item, default="未分类"):
    """辅助分类标签：用于筛选；人物/道具按分类挂父记录，场景按空间/剧情关联另行分组。"""
    return item.get("category") or default


def char_category(c):
    """人物分类：主角 / 配角 / NPC；未显式设置时按 role 推定。"""
    v = category(c)
    if v != "未分类":
        return v
    role = str(c.get("role") or "")
    if role == "主角":
        return "主角"
    if role in ("主要配角", "功能配角"):
        return "配角"
    return "NPC"


def asset_note(item, missing_label):
    """缺图时在备注里补「待生成」，不生成占位附件。"""
    note = str(item.get("note") or "").strip()
    if not item.get("image_file") and "待生成" not in note:
        return f"{note}｜{missing_label}" if note else missing_label
    return note


def episodes_of_range(value):
    """把集段区间 1-2~2-1 归并成出现集数 01-02；只保留集号，不写节号。"""
    m = re.search(r"(\d+)-\d+(?:\s*[~～]\s*(\d+)-\d+)?", str(value or ""))
    if not m:
        return "原文未设定"
    a = int(m.group(1))
    b = int(m.group(2) or a)
    return f"{a:02d}" if a == b else f"{a:02d}-{b:02d}"


def states_of(c):
    """状态/服饰资产：优先 state_sets，旧数据回退到 costume_sets。"""
    raw = c.get("state_sets")
    if raw:
        return raw
    return [
        {"name": x[2], "type": "服饰", "range": x[1], "desc": x[0]}
        for x in (c.get("costume_sets") or [])
    ]


def state_note(c, st):
    base = f"{c.get('id','')}｜状态资产｜所属人物：{pname(c)}｜{st.get('type','服饰')}｜{st.get('name','')}"
    if "时间字幕" in pname(c) or "SUPER" in pname(c):
        base += "｜音色不涉及"
    elif not st.get("voice_file"):
        base += "｜音色待生成"
    if not st.get("image_file"):
        base += "｜图片待生成"
    return base


def rows_of(data):
    rows = {k: [] for k in TABLES}
    for c in data.get("characters", []):
        rows["人物资产"].append([
            pname(c),
            episodes_of(c),
            char_category(c),
            c.get("voice_file") or "",
            "|".join(filter(None, [c.get("image_file", "")] + c.get("extra_images", []))),
            raw_desc(c),
            note_info(c),
            "",
            "",
        ])
        for st in states_of(c):
            rows["人物资产"].append([
                f"{pname(c)}｜{st.get('name','')}",
                episodes_of_range(st.get("range")),
                "",
                st.get("voice_file") or "",
                "|".join(filter(None, [st.get("image_file", "")] + st.get("extra_images", []))),
                f"{st.get('desc','')}（{st.get('range','')}）",
                state_note(c, st),
                st.get("name", ""),
                st.get("type", "服饰"),
            ])
        for t in c.get("traits", []):
            rows["人物性格演变"].append([
                pname(c), t.get("range", ""), t.get("emotion", ""), t.get("behavior", ""),
                t.get("language", ""), t.get("attitude", ""),
                t.get("trigger", ""), t.get("delta", ""), t.get("evidence_text", ""),
            ])
    for s in data.get("scenarios", []):
        rows["场景资产"].append([
            s.get("name", ""), category(s),
            "|".join(filter(None, [s.get("image_file", "")] + s.get("extra_images", []))),
            s.get("visual", ""), s.get("desc", ""), asset_note(s, "场景图片待生成"),
        ])
    for p in data.get("props", []):
        rows["道具资产"].append([
            p.get("name", ""), category(p), p.get("image_file", ""), asset_note(p, "图片待生成"), p.get("visual", ""),
        ])
    for a in data.get("allocation", []):
        seg = a.get("segment_text") or "、".join(a.get("segments") or []) or a.get("segment", "")
        rows["集数分配"].append([
            a.get("episode", ""), seg, a.get("owner", ""), a.get("scene_digest", ""),
            a.get("edit", "无改动"), a.get("produce", "未开始"), a.get("post", "未开始"),
            a.get("subtitle", "未开始"),
        ])
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("-o", "--out", default=".")
    args = ap.parse_args()
    data = json.loads(Path(args.data).read_text(encoding="utf-8"))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = rows_of(data)
    for name, header in TABLES.items():
        f = out / f"表_{name}.csv"
        with f.open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(header)
            for r in rows[name]:
                w.writerow([("" if v is None else str(v)).replace("\n", "；") for v in r])
        (out / f"records_{name}.json").write_text(
            json.dumps({"fields": header, "rows": rows[name]}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{name}: {len(rows[name])} 行 → {f.name}")


if __name__ == "__main__":
    main()
