#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""资产包自检：覆盖率、证据锚定、字段完整、分配一致、命名合规。

用法：
    python validate.py --data <数据目录（含 bible.json / units.json）>
输出：
    validation.json 与终端报告
"""
import argparse
import json
import re
from pathlib import Path

RE_ID = {"P": re.compile(r"^P\d{2}$"), "S": re.compile(r"^S\d{2}$"),
         "D": re.compile(r"^D\d{2}$"), "K": re.compile(r"^KF-\d+-\d+-\d{2}$")}


def has_evidence(t):
    return bool(t.get("evidence")) and bool(str(t.get("evidence")).strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    args = ap.parse_args()
    d = Path(args.data)
    bible = json.loads((d / "bible.json").read_text(encoding="utf-8"))
    units = json.loads((d / "units.json").read_text(encoding="utf-8")) if (d / "units.json").exists() else None

    items = []

    def add(name, ok, detail):
        items.append({"name": name, "ok": bool(ok), "detail": detail})

    chars = bible.get("characters", [])
    scenarios = bible.get("scenarios", [])
    props = bible.get("props", [])
    alloc = bible.get("allocation", [])

    # 1 数量
    add("人物数量 ≥ 1", len(chars) >= 1, f"{len(chars)} 位")
    add("场景数量 ≥ 1", len(scenarios) >= 1, f"{len(scenarios)} 个")
    add("道具数量 ≥ 1", len(props) >= 1, f"{len(props)} 个")

    # 2 命名
    bad = [c.get("id") for c in chars if not RE_ID["P"].match(str(c.get("id", "")))]
    bad += [s.get("id") for s in scenarios if not RE_ID["S"].match(str(s.get("id", "")))]
    bad += [p.get("id") for p in props if not RE_ID["D"].match(str(p.get("id", "")))]
    add("编号合规（P/S/D 两位序号）", not bad, "；".join(map(str, bad[:6])) or "全部合规")

    kfs = bible.get("keyframes", [])
    kf_ids = [k.get("id") for k in kfs]
    dup = {i for i in kf_ids if kf_ids.count(i) > 1}
    badkf = [i for i in kf_ids if not RE_ID["K"].match(str(i))]
    add("关键帧编号唯一且合规（KF-集-节-序号）", not dup and not badkf,
        f"重复 {len(dup)} / 不合规 {len(badkf)} / 共 {len(kf_ids)} 帧")
    badseg = [k.get("id") for k in kfs if not k.get("segment") or not k.get("desc")]
    add("关键帧按集段锚定", bool(kfs) and not badseg,
        "；".join(map(str, badseg[:6])) or f"{len(kf_ids)} 帧均挂集段且有画面说明")
    c_kf = [c.get("id") for c in chars if c.get("keyframes")]
    add("关键帧不挂人物", not c_kf, "；".join(map(str, c_kf[:6])) or "关键帧只用剧本口径")

    # 3 证据锚定
    trait_total = sum(len(c.get("traits", [])) for c in chars)
    trait_bad = [f"{c.get('id')}:{t.get('range')}" for c in chars for t in c.get("traits", []) if not has_evidence(t)]
    add("性格演变证据锚定率", not trait_bad,
        f"{trait_total - len(trait_bad)}/{trait_total} = {round((trait_total - len(trait_bad)) / max(trait_total,1) * 100)}%")

    # 4 时期数
    main_bad = []
    for c in chars:
        if c.get("role") in ("主角", "主要配角") and len(c.get("traits", [])) < 3:
            main_bad.append(c.get("name", ""))
    add("主要人物时期数 ≥ 3", not main_bad, "；".join(main_bad) or "全部达标")

    # 5 字段完整
    need = ("name", "role", "first_appear", "coverage", "appearance", "personality_base")
    miss = [f"{c.get('id')}:{k}" for c in chars for k in need if not str(c.get(k, "")).strip()]
    add("人物必填字段完整", not miss, "；".join(miss[:6]) or "全部完整")

    # 5.2 人物状态资产（人物主行之外必须有可落表的状态子记录）
    state_missing = [str(c.get("id")) for c in chars if not c.get("state_sets")]
    state_bad = []
    state_types = {"服饰", "形态", "阶段", "其他"}
    state_total = 0
    for c in chars:
        for st in c.get("state_sets") or []:
            state_total += 1
            for k in ("name", "type", "range", "desc"):
                if not str(st.get(k, "")).strip():
                    state_bad.append(f"{c.get('id')}:{st.get('name') or '?'}:缺{k}")
            if str(st.get("type", "")) not in state_types:
                state_bad.append(f"{c.get('id')}:{st.get('name') or '?'}:type非法")
    problems = state_missing + state_bad
    add("人物状态资产覆盖", not problems,
        f"{len(chars) - len(state_missing)}/{len(chars)} 人有 state_sets / 共 {state_total} 条状态；" +
        ("；".join(problems[:8]) or "全部完整"))

    # 5.3 素材缺口标注（场景/道具未生成图时备注必须写待生成）
    bad_asset = []
    for s in scenarios:
        if not s.get("image_file") and "待生成" not in str(s.get("note", "")):
            bad_asset.append(f"{s.get('id')}:场景缺图未标注")
    for p in props:
        if not p.get("image_file") and "待生成" not in str(p.get("note", "")):
            bad_asset.append(f"{p.get('id')}:道具缺图未标注")
    add("缺图资产已标注待生成", not bad_asset,
        "；".join(bad_asset[:8]) or f"{len(scenarios)} 场景 / {len(props)} 道具均标注")

    # 6 分配覆盖
    if units:
        sec_codes = [s["code"] for s in units.get("sections", [])]
        alloc_codes = []
        for a in alloc:
            alloc_codes += list(a.get("segments") or ([a.get("segment")] if a.get("segment") else []))
        not_covered = [c for c in sec_codes if c not in alloc_codes]
        extra = [c for c in alloc_codes if c not in sec_codes]
        add("集段分配覆盖率 100%", not not_covered and not extra,
            f"未覆盖 {len(not_covered)} / 多余 {len(extra)} / 共 {len(sec_codes)} 段")
        # 7 出场人物覆盖
        cast_union = set()
        for s in units.get("sections", []):
            for n in s.get("cast", []):
                cast_union.add(n.strip())
        known = set()
        for c in chars:
            for v in [c.get("name", ""), c.get("name_en", ""), c.get("short_name", "")] + c.get("aliases", []):
                if v:
                    known.add(v.lower().replace(" ", ""))
        unknown = []
        for n in cast_union:
            key = n.lower().replace(" ", "")
            if any(key in k or k in key for k in known):
                continue
            unknown.append(n)
        add("出场人物已全部建档", not unknown, "；".join(sorted(unknown)[:8]) or "全部覆盖")
        # 8 集内不拆分 + 一集一行
        ep_owner = {}
        for a in alloc:
            ep_owner.setdefault(a.get("episode"), set()).add(a.get("owner"))
        breaks = [ep for ep, os_ in ep_owner.items() if len(os_) > 1]
        add("同一集未被拆分给多人", not breaks, "；".join(map(str, breaks[:6])) or "无集内拆分")
        eps = [a.get("episode") for a in alloc]
        dup_ep = {e for e in eps if eps.count(e) > 1}
        unit_by_ep = {}
        for s in units.get("sections", []):
            unit_by_ep.setdefault(s["code"].split("-")[0], []).append(s["code"])
        mism = []
        for a in alloc:
            codes = list(a.get("segments") or [])
            if not codes:
                mism.append(f"{a.get('episode')}:缺 segments")
                continue
            ep_no = str(codes[0]).split("-")[0]
            if set(codes) != set(unit_by_ep.get(ep_no, [])):
                mism.append(f"{a.get('episode')}:段号不符")
        add("集数分配一集一行（分段并列）", not dup_ep and not mism,
            "；".join(sorted(dup_ep) + mism)[:80] or f"{len(eps)} 集 / 分段全部并列")
    else:
        add("集段分配覆盖率 100%", bool(alloc), "缺少 units.json，仅检查是否为空")

    passed = all(i["ok"] for i in items)
    result = {"passed": passed, "items": items}
    (d / "validation.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{'通过' if passed else '未通过'}　共 {len(items)} 项")
    for i in items:
        print(f"  [{'OK' if i['ok'] else '!!'}] {i['name']}：{i['detail']}")


if __name__ == "__main__":
    main()
