#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""剧本切分：集 / 节 / 场 / 行 → units.json + index.md

用法：
    python split_script.py <剧本.txt|.md|.docx> -o <输出目录>

输出：
    units.json  结构化的集段索引（含段落号、出场人物、负荷）
    index.md    人读的集段索引表
"""
import argparse
import json
import re
import sys
from pathlib import Path
from collections import Counter

CN_NUM = {"零": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
          "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}

RE_EP = re.compile(r"^(?:第\s*([0-9]+|[一二三四五六七八九十]+)\s*集"
                   r"|【\s*EPISODE\s*([0-9]+)\s*】"
                   r"|EP(?:ISODE)?\s*0*([0-9]+)\s*[:：]?"
                   r"|E\s*0*([0-9]+)\s*[:：]?)\s*$", re.I)
RE_SEC = re.compile(r"^([0-9]+)\s*[-－—–]\s*([0-9]+)\s*([^\n]+)$")
RE_CAST = re.compile(r"【\s*人物\s*】\s*(.*)")
RE_CAST_ZH = re.compile(r"^人物\s*[:：]\s*(.*)$")
RE_CAST_EN = re.compile(r"^CHARACTERS\s*[:：]\s*(.*)$", re.I)
RE_SCENE_MARK = re.compile(r"(内/外|内外|内|外|INT\.?/EXT\.?|INT\.?|EXT\.?)", re.I)
RE_INTERIOR = re.compile(r"(内/外|内外|内|外|INT\.?/EXT\.?|INT\.?|EXT\.?)", re.I)
RE_SCENE = re.compile(r"【\s*场景\s*】\s*(.*)")
RE_PARA = re.compile(r"^\s*[\[［]\s*[Pp]?\s*([0-9]+)\s*[\]］]?\s*")
RE_ZH_DLG = re.compile(r"^(?P<name>[^：:△○▲【\s][^：:△○▲【]{0,39})"
                       r"(?:（[^）]*）)?：+(?P<text>.+)$")
RE_EN_DLG = re.compile(r"^(?P<name>[A-Z][A-Z0-9 .,'\-]{1,40})\s*[:：]\s*(?P<text>.+)$")
RE_TIME = re.compile(r"(清晨|黎明前|黎明|凌晨|黄昏|傍晚|正午|白天|晚上|深夜|雨后|雨|夜|日|晨|午后|pre-dawn|dawn|dusk|night|day|morning|evening|afternoon|noon)", re.I)
NAME_OK = re.compile(r"[\u4e00-\u9fa5A-Za-z·,，、 ]{1,40}")
VFX_WORDS = ("变身", "化为", "魔力", "黑魔法", "光", "剑", "鹰", "巨浪", "咒", "爆炸", "血")
STOP_EN = {"INT", "EXT", "DAY", "NIGHT", "DUSK", "DAWN", "THE", "AND", "VO", "OS",
           "FLASHBACK", "MONTAGE", "EPISODE", "CASTLE", "FOREST", "CLIFF", "SEA"}


def cn2int(s: str) -> int:
    s = s.strip()
    if s.isdigit():
        return int(s)
    if s == "十":
        return 10
    if s.startswith("十"):
        return 10 + CN_NUM.get(s[1:], 0)
    if "十" in s:
        a, _, b = s.partition("十")
        return CN_NUM.get(a, 0) * 10 + (CN_NUM.get(b, 0) if b else 0)
    return CN_NUM.get(s, 0)


def read_text(path: Path) -> str:
    if path.suffix.lower() == ".docx":
        try:
            from docx import Document
        except ImportError:
            sys.exit("读取 .docx 需要 python-docx：python -m pip install python-docx")
        doc = Document(str(path))
        lines = []
        for i, p in enumerate(doc.paragraphs, 1):
            t = p.text.strip()
            if t:
                lines.append(f"[P{i}] {t}")
        return "\n".join(lines)
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return path.read_text(encoding=enc)
        except UnicodeDecodeError:
            continue
    sys.exit(f"无法解码：{path}")


def norm_name(raw: str) -> str:
    return RE_PARA.sub("", raw).strip().strip("　")


def parse_cast_list(raw: str):
    out = []
    raw = re.sub(r"（[^）]*）|\([^)]*\)", "", raw)
    for item in re.split(r"[、,，;；]|及|\s+", raw):
        item = item.strip()
        if not item:
            continue
        item = re.sub(r"[*×xX]\s*\d+.*$", "", item).strip()
        if item and item not in out:
            out.append(item)
    return out


def classify(line: str):
    if line.startswith(("△", "▲", "○", "●")):
        return "action"
    if line.startswith(("【", "字幕", "蒙太奇", "（", "(", "[", "［")):
        return "note"
    if re.match(r"^(INT|EXT)\s*\.", line, re.I):
        return "heading_en"
    m = RE_ZH_DLG.match(line)
    if m and NAME_OK.fullmatch(m.group("name")):
        return "dialogue"
    if RE_EN_DLG.match(line):
        return "dialogue"
    return "note"


def parse(text: str) -> dict:
    warnings = []
    episodes, sections = [], []
    cur_ep, cur_sec = None, None
    title_hint = ""

    for raw in text.splitlines():
        line = norm_name(raw)
        if not line:
            continue
        para = ""
        pm = RE_PARA.match(raw.strip())
        if pm:
            para = "P" + pm.group(1)

        em = RE_EP.match(line)
        if em:
            raw_no = next((g for g in em.groups() if g), "0")
            try:
                no = int(raw_no)
            except ValueError:
                no = cn2int(raw_no)
            if episodes and episodes[-1]["no"] == no and not episodes[-1]["sections"]:
                episodes[-1]["label"] += " / " + line
                continue
            cur_ep = {"no": no, "label": line, "cast": [], "declared_scenes": [], "sections": []}
            episodes.append(cur_ep)
            cur_sec = None
            continue

        cm_en = RE_CAST_EN.match(line)
        if cm_en:
            continue
        cm_zh = RE_CAST_ZH.match(line)
        cm = RE_CAST.search(line)
        if cm or cm_zh:
            names = parse_cast_list((cm or cm_zh).group(1))
            if cur_sec is not None:
                cur_sec["declared_cast"] = names
            elif cur_ep is not None:
                cur_ep["cast"] = names
            continue
        sm = RE_SCENE.search(line)
        if sm and cur_ep is not None:
            cur_ep["declared_scenes"] = re.findall(r"([0-9]+\s*[-－—–]\s*[0-9]+)", sm.group(1))
            continue

        m = RE_SEC.match(line)
        if m and RE_SCENE_MARK.search(m.group(3)):
            code = f"{int(m.group(1))}-{int(m.group(2))}"
            if cur_sec is not None and code == cur_sec["code"] and not cur_sec["lines"]:
                en = m.group(3).strip()
                if re.match(r"^(INT|EXT)\b", en, re.I):
                    cur_sec["location_en"] = en
                continue
            if cur_ep is None:
                warnings.append(f"节 {m.group(1)}-{m.group(2)} 出现在任何集标题之前，已归入第 1 集")
                cur_ep = {"no": 1, "label": "第1集（推定）", "cast": [], "declared_scenes": [], "sections": []}
                episodes.append(cur_ep)
            rest = m.group(3).strip()
            flashback = "闪回" in rest
            time = ""
            tm = RE_TIME.search(rest)
            if tm:
                time = tm.group(1)
            interior = ""
            im = RE_INTERIOR.search(rest)
            if im:
                interior = im.group(1)
                if interior.upper().startswith("INT"):
                    interior = "内"
                elif interior.upper().startswith("EXT"):
                    interior = "外"
            location = rest
            if tm:
                location = location.replace(tm.group(0), " ")
            if im:
                location = location.replace(im.group(0), " ")
            location = re.sub(r"\s+", " ", location).strip(" -－—,，")
            cur_sec = {
                "code": code,
                "location": location, "time": time, "interior": interior,
                "flashback": flashback, "cast": [], "declared_cast": [], "lines": [], "montage": False,
            }
            cur_ep["sections"].append(cur_sec)
            sections.append(cur_sec)
            continue

        if cur_sec is None:
            if not episodes and not title_hint and not RE_EP.match(line) and not RE_SEC.match(line):
                title_hint = line
                continue
            if line.startswith("第") and ("集" in line):
                continue
            warnings.append(f"无归属行，已跳过：{line[:30]}")
            continue

        kind = classify(line)
        entry = {"para": para, "type": kind, "text": line}
        if kind == "dialogue":
            zm = RE_ZH_DLG.match(line)
            if zm and NAME_OK.fullmatch(zm.group("name")):
                entry["speaker"] = re.split(r",|，|、", zm.group("name"))[0].strip()
                entry["text"] = zm.group("text").strip()
            else:
                em2 = RE_EN_DLG.match(line)
                if em2:
                    entry["speaker"] = em2.group("name").strip()
                    entry["text"] = em2.group("text").strip()
        if kind == "note" and ("蒙太奇" in line):
            cur_sec["montage"] = True
        cur_sec["lines"].append(entry)
        if "speaker" in entry:
            cur_sec["cast"].append(entry["speaker"])

    # 规范名归并
    variants = Counter()
    for s in sections:
        for line in s["lines"]:
            if line.get("speaker"):
                variants[line["speaker"].strip()] += 1
    canon = {}
    for v, _ in variants.most_common():
        key = v.lower().replace(" ", "")
        if key not in canon:
            canon[key] = v
        elif canon[key].isupper() and not v.isupper():
            canon[key] = v
    for s in sections:
        for line in s["lines"]:
            if line.get("speaker"):
                line["speaker"] = canon[line["speaker"].strip().lower().replace(" ", "")]

    # 动作行里出现的人物名
    name_pool = [c for c in canon.values() if c.upper() not in STOP_EN]
    action_tokens = set()
    for s in sections:
        blob = " ".join(l["text"] for l in s["lines"] if l["type"] == "action")
        for t in re.findall(r"[A-Z][a-zA-Z]{2,}", blob):
            action_tokens.add(t)
    known = set()
    for t in action_tokens:
        for c in name_pool:
            if t.lower() == c.lower().replace(" ", "") or t.lower().startswith(c.lower().replace(" ", "")[:4]):
                known.add(c)
    for s in sections:
        seen = list(s.get("declared_cast", []))
        for l in s["lines"]:
            sp = l.get("speaker")
            if sp and sp not in seen:
                seen.append(sp)
        blob = " ".join(l["text"] for l in s["lines"] if l["type"] == "action")
        for c in name_pool:
            if re.search(rf"\b{re.escape(c.split()[0])}", blob, re.I) and c not in seen:
                seen.append(c)
        s["cast"] = seen

    for ep in episodes:
        seen = []
        for s in ep.get("sections", []):
            for n in s.get("cast", []):
                if n and n not in seen:
                    seen.append(n)
        ep["cast"] = seen

    # 负荷
    for s in sections:
        act = sum(1 for l in s["lines"] if l["type"] == "action")
        dlg = sum(1 for l in s["lines"] if l["type"] == "dialogue")
        vfx = sum(1 for l in s["lines"] if l["type"] == "action" and any(w in l["text"] for w in VFX_WORDS))
        s["metrics"] = {"action": act, "dialogue": dlg, "vfx": vfx,
                        "chars": sum(len(l["text"]) for l in s["lines"])}
        s["load"] = round(act * 1.0 + dlg * 0.5 + vfx * 1.5, 1)

    return {
        "project": {"title": title_hint,
                    "episodes": len(episodes), "sections": len(sections)},
        "episodes": episodes, "sections": sections, "warnings": warnings,
    }


def to_markdown(data: dict) -> str:
    lines = ["# 集段索引", "",
             f"- 集数：{data['project']['episodes']}　场次：{data['project']['sections']}", "",
             "| 集段 | 地点 | 内外·时间 | 闪回 | 出场人物 | 动作 | 台词 | 负荷 |",
             "|---|---|---|---|---|---|---|---|"]
    for s in data["sections"]:
        fb = "是" if s["flashback"] else ""
        cast = "、".join(s["cast"]) or "—"
        lines.append(f"| {s['code']} | {s['location']} | {s['interior']}·{s['time']} | {fb} | "
                     f"{cast} | {s['metrics']['action']} | {s['metrics']['dialogue']} | {s['load']} |")
    if data["warnings"]:
        lines += ["", "## 警告", ""] + [f"- {w}" for w in data["warnings"]]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("-o", "--out", default=".")
    args = ap.parse_args()
    src = Path(args.script)
    if not src.exists():
        sys.exit(f"找不到剧本：{src}")
    data = parse(read_text(src))
    if not data["project"].get("title"):
        data["project"]["title"] = src.stem
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "units.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "index.md").write_text(to_markdown(data), encoding="utf-8")
    print(f"集数 {data['project']['episodes']}　场次 {data['project']['sections']}　"
          f"警告 {len(data['warnings'])}")
    print(f"输出：{out / 'units.json'} / {out / 'index.md'}")
    for w in data["warnings"][:5]:
        print("  !", w)


if __name__ == "__main__":
    main()
