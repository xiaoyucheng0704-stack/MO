#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""集数分配：按集加权负荷切连续块 → allocation（一集一行）+ detail + summary

用法：
    python allocate.py --units <units.json> [--bible <bible.json>] --people 3 \
        [--names 甲,乙,丙] [--out alloc.json | --inplace]

规则（与 references/episode-allocation.md 一致）：
- 一集是一行，不拆集、不拆场；分段只在该行内顿号并列。
- 块必须由连续集组成，切点落在集边界（叙事弧边界由人复核）。
- 负荷均衡：以 Σ(块负荷 - 目标)^2 最小为目标做动态规划，不按场次数均分。
- 已有 bible 的 allocation 时复用其 scene_digest 与状态列，避免覆盖人工补写的事件标签。
"""
import argparse
import json
from pathlib import Path


def ep_of(code):
    return str(code).split("-")[0]


def load_units(units):
    groups = {}
    order = []
    for s in units.get("sections", []):
        e = ep_of(s["code"])
        if e not in groups:
            groups[e] = {"no": int(e), "codes": [], "load": 0.0, "locs": [], "cast": [],
                         "dialogue": 0, "times": []}
            order.append(e)
        g = groups[e]
        g["codes"].append(s["code"])
        g["load"] += float(s.get("load", 0) or 0)
        loc = s.get("location", "")
        if loc and loc not in g["locs"]:
            g["locs"].append(loc)
        for n in s.get("cast", []):
            n = n.strip()
            if n and n != "｜" and not n.startswith("配角：") and n not in g["cast"]:
                g["cast"].append(n)
        m = s.get("metrics") or {}
        g["dialogue"] += int(m.get("dialogue", 0) or 0)
        t = f"{s.get('interior', '')}·{s.get('time', '')}"
        if t and t not in g["times"]:
            g["times"].append(t)
    return [groups[e] for e in order]


def partition(eps, k):
    """把 eps 顺序切成 k 段连续块，最小化 Σ(块负荷-target)^2。返回切点列表。"""
    n = len(eps)
    k = max(1, min(k, n))
    pre = [0.0]
    for e in eps:
        pre.append(pre[-1] + e["load"])
    total = pre[-1]
    target = total / k
    INF = float("inf")
    dp = [[INF] * (n + 1) for _ in range(k + 1)]
    cut = [[0] * (n + 1) for _ in range(k + 1)]
    dp[0][0] = 0.0
    for b in range(1, k + 1):
        for j in range(1, n + 1):
            for i in range(b - 1, j):
                if dp[b - 1][i] == INF:
                    continue
                w = pre[j] - pre[i]
                c = dp[b - 1][i] + (w - target) ** 2
                if c < dp[b][j]:
                    dp[b][j] = c
                    cut[b][j] = i
    bounds = []
    j = n
    for b in range(k, 0, -1):
        i = cut[b][j]
        bounds.append((i, j))
        j = i
    bounds.reverse()
    return bounds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--units", required=True)
    ap.add_argument("--bible")
    ap.add_argument("--people", type=int, default=3)
    ap.add_argument("--names", default="甲,乙,丙,丁,戊,己")
    ap.add_argument("--out")
    ap.add_argument("--inplace", action="store_true")
    args = ap.parse_args()

    units = json.loads(Path(args.units).read_text(encoding="utf-8"))
    bible = json.loads(Path(args.bible).read_text(encoding="utf-8")) if args.bible else {}
    eps = load_units(units)
    if not eps:
        raise SystemExit("units.json 没有 sections，先跑 split_script.py")

    names = [n.strip() for n in args.names.split(",") if n.strip()]
    bounds = partition(eps, args.people)

    old = {a.get("episode"): a for a in bible.get("allocation", [])}
    allocation, detail, summary = [], [], []

    for bi, (i, j) in enumerate(bounds):
        owner = names[bi] if bi < len(names) else f"人员{bi + 1}"
        block_eps = eps[i:j]
        block_load = sum(e["load"] for e in block_eps)
        seg_count = sum(len(e["codes"]) for e in block_eps)
        for e in block_eps:
            label = f"第{e['no']}集（EP{e['no']:02d}）"
            segs = e["codes"]
            prev = old.get(label, {})
            if prev.get("scene_digest"):
                digest = prev["scene_digest"]
            else:
                digest = (f"场景：{'、'.join(e['locs'][:3])}｜人物：{'、'.join(e['cast'][:6])}"
                          f"｜流程：{' → '.join(segs[:3])}{' …' if len(segs) > 3 else ''}（事件待补）")
            allocation.append({
                "episode": label,
                "segments": segs,
                "segment_text": "、".join(segs),
                "owner": owner,
                "scene_digest": digest,
                "load": round(e["load"], 1),
                "edit": prev.get("edit", "无改动"),
                "produce": prev.get("produce", "未开始"),
                "post": prev.get("post", "未开始"),
                "subtitle": prev.get("subtitle", "不涉及" if e["dialogue"] == 0 else "未开始"),
            })
            for code in segs:
                sec = next((x for x in units["sections"] if x["code"] == code), {})
                detail.append({"segment": code, "episode": label, "owner": owner,
                               "location": sec.get("location", ""),
                               "interior": sec.get("interior", ""), "time": sec.get("time", ""),
                               "cast": sec.get("cast", []), "load": sec.get("load", 0)})
        summary.append({
            "owner": owner,
            "episodes": f"EP{block_eps[0]['no']:02d}–EP{block_eps[-1]['no']:02d}",
            "range": f"{block_eps[0]['codes'][0]}~{block_eps[-1]['codes'][-1]}",
            "segment_count": seg_count,
            "load": round(block_load, 1),
            "share": round(block_load / max(sum(e["load"] for e in eps), 1e-9) * 100, 1),
        })

    total = sum(e["load"] for e in eps)
    out = {"allocation": allocation, "allocation_detail": detail, "allocation_summary": summary}
    if args.bible and args.inplace:
        bible.update(out)
        Path(args.bible).write_text(json.dumps(bible, ensure_ascii=False, indent=2), encoding="utf-8")
        tgt = args.bible
    else:
        tgt = args.out or str(Path(args.units).with_name("allocation.json"))
        Path(tgt).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"总负荷 {total}｜{len(eps)} 集 → {len(bounds)} 块｜写入 {tgt}")
    for s in summary:
        print(f"  {s['owner']}: {s['episodes']} {s['range']}  {s['segment_count']} 段  "
              f"负荷 {s['load']} ({s['share']}%)")
    t = total / len(bounds)
    bad = [s for s in summary if abs(s["load"] - t) / t > 0.25]
    if bad:
        print("  负荷差 > 25%：" + "、".join(s["owner"] for s in bad) + "，需在文档写明并建议支援")
    miss = [a["episode"] for a in allocation if "事件待补" in a["scene_digest"]]
    if miss:
        print("  待补事件标签的集：" + "、".join(miss))


if __name__ == "__main__":
    main()
