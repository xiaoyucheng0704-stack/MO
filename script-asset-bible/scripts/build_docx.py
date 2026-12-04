#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""由 bible.json 生成《人物设定与关键帧》Word。

用法：
    python build_docx.py --data bible.json --out 输出.docx [--units units.json] [--validation validation.json]
"""
import argparse
import json
import re
from pathlib import Path

from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml

BODY_FONT = "宋体"
HEAD_FONT = "黑体"
HEAD_FILL = "DCE3F0"
ZEBRA_FILL = "F3F6FB"


def set_run(run, size=10.5, bold=False, font=BODY_FONT, color=None):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = font
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = parse_xml(r'<w:rFonts %s/>' % nsdecls("w"))
        rPr.append(rFonts)
    rFonts.set(qn("w:eastAsia"), font)
    rFonts.set(qn("w:ascii"), font)
    rFonts.set(qn("w:hAnsi"), font)
    if color:
        run.font.color.rgb = RGBColor(*color)


def para(doc, text="", size=10.5, bold=False, font=BODY_FONT, align=None,
         space_before=0, space_after=4, indent=None, line=1.4):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line
    if indent is not None:
        pf.first_line_indent = Cm(indent)
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "right":
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if text:
        r = p.add_run(text)
        set_run(r, size, bold, font)
    return p


def heading(doc, text, level=1):
    size = {1: 17, 2: 13.5, 3: 11.5}[level]
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(16 if level == 1 else (10 if level == 2 else 8))
    pf.space_after = Pt(8 if level == 1 else 6)
    pf.keep_with_next = True
    if level == 1:
        pf.page_break_before = True
    r = p.add_run(text)
    set_run(r, size, True, HEAD_FONT)
    return p


def shade(cell, fill):
    cell._tc.get_or_add_tcPr().append(parse_xml(r'<w:shd %s w:val="clear" w:fill="%s"/>' % (nsdecls("w"), fill)))


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(parse_xml(r'<w:tblHeader %s/>' % nsdecls("w")))


def table(doc, headers, rows, widths=None, size=8.5, head_size=8.5, zebra=True):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    hdr = t.rows[0]
    repeat_header(hdr)
    trPr = hdr._tr.get_or_add_trPr()
    trPr.append(parse_xml(r'<w:cantSplit %s/>' % nsdecls("w")))
    for i, h in enumerate(headers):
        c = hdr.cells[i]
        c.text = ""
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(h)
        set_run(r, head_size, True, HEAD_FONT)
        shade(c, HEAD_FILL)
    for ri, row in enumerate(rows):
        tr = t.add_row()
        trPr = tr._tr.get_or_add_trPr()
        trPr.append(parse_xml(r'<w:cantSplit %s/>' % nsdecls("w")))
        cells = tr.cells
        for i, v in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            r = p.add_run("" if v is None else str(v))
            set_run(r, size, False)
            if zebra and ri % 2 == 1:
                shade(cells[i], ZEBRA_FILL)
    if widths:
        total = sum(widths)
        limit = 16.4
        if total > limit:
            widths = [w * limit / total for w in widths]
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Cm(w)
            t.columns[i].width = Cm(w)
    return t


def kv_table(doc, pairs, size=9.5):
    t = doc.add_table(rows=0, cols=2)
    t.style = "Table Grid"
    t.autofit = False
    for k, v in pairs:
        cells = t.add_row().cells
        cells[0].text = ""
        cells[1].text = ""
        p0 = cells[0].paragraphs[0]
        p0.paragraph_format.space_after = Pt(0)
        r = p0.add_run(k)
        set_run(r, size, True, HEAD_FONT)
        shade(cells[0], HEAD_FILL)
        p1 = cells[1].paragraphs[0]
        p1.paragraph_format.space_after = Pt(0)
        r1 = p1.add_run("" if v is None else str(v))
        set_run(r1, size)
        cells[0].width = Cm(3.4)
        cells[1].width = Cm(12.6)
    return t


def epi_of(code):
    try:
        return int(str(code).split("-")[0])
    except Exception:
        return 0


def range_eps(rng):
    parts = str(rng).replace("～", "~").split("~")
    a = epi_of(parts[0])
    b = epi_of(parts[-1]) if len(parts) > 1 else a
    return a, b


def ev_cell(t):
    """集段 + 段落号，紧凑进 Word 的「依据」列。"""
    ev = t.get("evidence") or []
    segs = "、".join(ev) if isinstance(ev, (list, tuple)) else str(ev)
    ps = []
    for p in re.findall(r"P\d+", str(t.get("evidence_text", ""))):
        if p not in ps:
            ps.append(p)
    return f"{segs}（{'、'.join(ps)}）" if ps else segs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--units")
    ap.add_argument("--validation")
    ap.add_argument("--part", default="full", choices=["full", "chars", "kf"],
                    help="full=合订；chars=只出《人物设定》；kf=只出《关键帧》")
    args = ap.parse_args()

    data = json.loads(Path(args.data).read_text(encoding="utf-8"))
    pj = data.get("project", {})
    chars = data.get("characters", [])
    scenarios = data.get("scenarios", [])
    props = data.get("props", [])
    alloc = data.get("allocation", [])
    units = json.loads(Path(args.units).read_text(encoding="utf-8")) if args.units and Path(args.units).exists() else None
    val = json.loads(Path(args.validation).read_text(encoding="utf-8")) if args.validation and Path(args.validation).exists() else None

    part = args.part
    NUM = {
        "full": {"intro": 1, "overview": 2, "relation": 3, "dossier": 4, "cross": 5, "kf": 6, "appendix": 7},
        "chars": {"intro": 1, "overview": 2, "relation": 3, "dossier": 4, "cross": 5, "appendix": 6},
        "kf": {"intro": 1, "kftable": 2, "kfgap": 3, "appendix": 4},
    }[part]
    CN_NUM = "一二三四五六七八九十"

    def ch(key):
        return "第" + CN_NUM[NUM[key] - 1] + "章"

    with_chars = part in ("full", "chars")
    with_kf = part in ("full", "kf")

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.top_margin = sec.bottom_margin = Cm(2.2)
    sec.left_margin = sec.right_margin = Cm(2.2)

    st = doc.styles["Normal"]
    st.font.name = BODY_FONT
    st.font.size = Pt(10.5)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)

    # 封面
    for _ in range(5):
        para(doc, "", space_after=0)
    para(doc, pj.get("title", ""), 22, True, HEAD_FONT, "center", space_after=10, line=1.3)
    cover = {"full": ("人物设定与关键帧", "CHARACTER BIBLE & KEY FRAMES"),
             "chars": ("人物设定", "CHARACTER BIBLE"),
             "kf": ("关键帧", "KEY FRAMES")}[part]
    para(doc, cover[0], 26, True, HEAD_FONT, "center", space_after=6)
    para(doc, cover[1], 11, False, HEAD_FONT, "center", space_after=30)
    para(doc, f"版本 {pj.get('version','v1.0')}　｜　{pj.get('date','')}", 10.5, False, BODY_FONT, "center", space_after=30)

    kv_rows = [
        ("项目", pj.get("title", "")),
        ("集数 / 场次", f"{pj.get('episodes', '')} 集 / {pj.get('sections', '')} 场"),
        ("语言", pj.get("language", "")),
        ("制作人数", f"{pj.get('staff', '')} 人（甲 / 乙 / 丙）"),
        ("画风锚点", pj.get("style_anchor", "")),
        ("剧本来源", pj.get("source", "")),
    ]
    if part == "kf":
        kfs0 = data.get("keyframes", [])
        cov = sorted({str(k.get("segment", "")).split("-")[0] for k in kfs0 if k.get("segment")},
                     key=lambda x: int(x) if str(x).isdigit() else 0)
        kv_rows.append(("关键帧 / 覆盖", f"{len(kfs0)} 帧，覆盖第 {'、'.join(cov)} 集"))
    kv_table(doc, kv_rows, size=9)

    para(doc, "", space_after=6)
    note = {"full": "本文档为生产用资产基准：人物形象、造型、性格演变与关键帧均以此为唯一口径。",
            "chars": "本文档为人物设定基准：人物骨架、造型资产与分时期性格演变以本文档为唯一口径。",
            "kf": "本文档为关键帧排产基准：帧按剧本集段锚定，不按人物分配，人物形象一致性见《人物设定》。"}[part]
    para(doc, note + "修改任何一条，须同步回写结构化数据并重跑生成脚本。", 9, False, BODY_FONT, indent=0, line=1.5)

    # 第一章
    heading(doc, f"{ch('intro')}　项目说明与阅读方式", 1)
    para(doc, "一、口径", 11, True, HEAD_FONT, space_before=4)
    bullets = []
    if with_chars:
        bullets += [
            "证据锚定：每条设定与每格性格演变都标注集段（如 1-1）与段落号（如 P13），可直接回查剧本。",
            f"集段口径：写作「集号-节号」，节 = 剧本中的一个场。全集共 {pj.get('sections', '—')} 个集段。",
            "变化分级：延续 = 同基调加重；微调 = 情绪波动但不改行为逻辑；转折 = 由明确事件改写的立场或底线。"
            "只有「转折」才可称性格转变，本文档不把微调写成转变。",
            "数值规则：年龄、身份等只有剧本写明才填，未写明写「原文未设定」，不做推测。",
            "敏感处理：原文的成人向与暴力描写不入表、不引用，只保留可拍摄的非敏感情节标签。",
        ]
    if with_kf:
        bullets += [
            "锚定口径：关键帧属于剧本与集段，一帧 = 某集某节的一个决定性瞬间，不按人物分配。",
            f"编号：KF-<集号>-<节号>-<两位序号>；本片共 {len(data.get('keyframes', []))} 帧。",
            "数量：只取叙事支点（转折 / 形态变化 / 关系定调 / 核心道具 / 群像场面），"
            "一集最多 1~2 帧，过渡集不出帧，全集 10~15 帧为常态。",
            "形象：人物一致性由《人物设定》里的造型资产（定妆 / 三视图 / 表情基准）承担，不占帧号。",
            "安全：不生成性行为、裸露、血腥特写；敏感情节取事件前 / 事件后的安全帧。",
        ]
    for t in bullets:
        para(doc, "· " + t, 10, False, BODY_FONT, space_after=3, line=1.45)

    para(doc, "二、资产总量", 11, True, HEAD_FONT, space_before=10)
    tr_total = sum(len(c.get("traits", [])) for c in chars)
    kf_total = len(data.get("keyframes", []))
    rows_total = []
    if with_chars:
        rows_total += [
            ["人物", len(chars), "含主角、主要配角与功能配角；合称不单独立项"],
            ["场景", len(scenarios), "按地点归并，不按场次重复计数"],
            ["道具", len(props), "剧情道具与特效资产"],
            ["性格演变条目", tr_total, "人物 × 时期的矩阵条目"],
        ]
    if with_kf:
        cov_eps = sorted({str(k.get("segment", "")).split("-")[0] for k in data.get("keyframes", []) if k.get("segment")},
                         key=lambda x: int(x) if str(x).isdigit() else 0)
        rows_total += [["关键帧", kf_total,
                        f"按剧本集段锚定，只取剧情支点；落在第 {'、'.join(cov_eps)} 集"]]
    rows_total.append(["集段", pj.get("sections", ""), "可分配的最小制作单位"])
    table(doc, ["资产类型", "数量", "说明"], rows_total, widths=[4.0, 2.4, 9.6], size=9)

    if with_chars and data.get("allocation_summary"):
        para(doc, "三、制作分工概览", 11, True, HEAD_FONT, space_before=10)
        table(doc, ["负责人", "集数", "集段区间", "分段数", "加权负荷", "负荷占比"],
              [[s.get("owner", ""), s.get("episodes", ""), s.get("range", ""),
                str(s.get("segment_count", "")), str(s.get("load", "")), f"{s.get('share', '')}%"]
               for s in data["allocation_summary"]],
              widths=[2.4, 2.6, 3.6, 2.0, 2.4, 2.2], size=9)
        top = max(data["allocation_summary"], key=lambda s: float(s.get("share", 0) or 0))
        para(doc, "注：按动作段与台词量加权分配，不以场次数均分；切点落在叙事弧边界，"
                  "同一集首末段与同一场不跨人。"
                  f"{top.get('owner', '')}块（{top.get('range', '')}）负荷占比最高（{top.get('share', '')}%），"
                  "若含密集动作戏，建议配特效支援。",
             9, False, BODY_FONT, space_before=4, line=1.4)

    if with_chars:
        # 第二章
        heading(doc, f"{ch('overview')}　人物总览", 1)
        rows = []
        for c in chars:
            rows.append([c.get("id", ""), c.get("name", ""), c.get("category") or c.get("role", ""), c.get("gender", ""),
                         c.get("age", ""), c.get("species", ""), c.get("first_appear", ""),
                         c.get("coverage", ""), str(len(c.get("traits", [])))])
        table(doc, ["编号", "人物", "角色分类", "性别", "年龄", "族属", "首次出场", "覆盖集段", "演变期"],
              rows, widths=[1.1, 3.2, 2.2, 1.4, 2.2, 2.0, 1.8, 2.4, 0.9], size=8)
        para(doc, "说明：年龄按原文照抄，含「外表 X 岁」的双层设定；覆盖集段用「起始~结束」表示，"
                  "分号分隔不连续区间；角色分类为「主角 / 配角 / NPC」，表内以父记录层级展示（主角/配角/NPC 为父记录，人物为子记录）。", 9, False, BODY_FONT, space_before=4, line=1.4)

        # 第三章 关系矩阵
        heading(doc, f"{ch('relation')}　人物关系", 1)
        main = [c for c in chars if c.get("role") in ("主角", "主要配角")][:8]
        para(doc, "一、关系矩阵（行 = 主体，列 = 对象；格内为「关系 / 当前态度」）", 11, True, HEAD_FONT)
        short = {c["name"]: c.get("short_name") or c["name"].split("·")[0][:6] for c in main}
        mx_rows = []
        for a in main:
            row = [short[a["name"]]]
            for b in main:
                if a["id"] == b["id"]:
                    row.append("—")
                    continue
                cell = ""
                for r in a.get("relations", []):
                    if r.get("target_id") == b["id"] or r.get("target") == b["name"]:
                        cell = f"{r.get('relation','')} / {r.get('attitude','')}"
                        break
                row.append(cell or "无直接关系")
            mx_rows.append(row)
        table(doc, [""] + [short[c["name"]] for c in main], mx_rows,
              widths=[2.2] + [2.35] * len(main), size=7.5)
        para(doc, "二、关系明细", 11, True, HEAD_FONT, space_before=10)
        rel_rows = []
        for a in chars:
            for r in a.get("relations", []):
                rel_rows.append([a.get("name", ""), r.get("target", ""), r.get("relation", ""),
                                 r.get("attitude", ""), r.get("evidence", "")])
        table(doc, ["主体", "对象", "关系", "态度", "依据集段"], rel_rows, widths=[3.2, 3.2, 4.6, 3.8, 2.2], size=8)

        # 第四章 人物详档
        heading(doc, f"{ch('dossier')}　人物详档", 1)
        for idx, c in enumerate(chars, 1):
            heading(doc, f"4-{idx}　{c.get('name','')}　{c.get('name_en','')}　（{c.get('role','')}）", 2)
            kv_table(doc, [
                ("编号", c.get("id", "")),
                ("角色分类", c.get("category") or c.get("role", "")),
                ("别名 / 称谓", "、".join(c.get("aliases", [])) or "—"),
                ("性别 / 年龄", f"{c.get('gender','')} / {c.get('age','')}"),
                ("族属", c.get("species", "")),
                ("身份", c.get("identity", "")),
                ("首次出场", c.get("first_appear", "")),
                ("覆盖集段", c.get("coverage", "")),
                ("音色", c.get("voice", "")),
                ("音色文件", c.get("voice_file", "待生成")),
                ("形象图", c.get("image_file", "待生成")),
            ], size=9)

            heading(doc, "外貌与造型", 3)
            para(doc, c.get("appearance", ""), 9.5, False, BODY_FONT, space_after=4, line=1.45)
            if c.get("costume_sets"):
                table(doc, ["造型", "集段", "要点"], c["costume_sets"], widths=[5.2, 3.2, 7.6], size=8)
            if c.get("state_sets"):
                para(doc, "状态/服饰资产（人物状态子记录的唯一来源）：", 8.5, True, BODY_FONT, space_after=3, line=1.4)
                table(doc, ["状态", "类型", "集段", "依据"],
                      [[st.get("name", ""), st.get("type", ""), st.get("range", ""), st.get("desc", "")]
                       for st in c.get("state_sets", [])],
                      widths=[3.2, 1.8, 2.6, 8.4], size=7.5)

            heading(doc, "性格基线与语言特征", 3)
            para(doc, "基线：" + c.get("personality_base", ""), 9.5, False, BODY_FONT, space_after=3, line=1.45)
            para(doc, "语言：" + c.get("speech_style", ""), 9.5, False, BODY_FONT, space_after=3, line=1.45)
            if c.get("constants"):
                para(doc, "不可变项（跨帧一致性锚点）：" + c["constants"], 9.5, False, BODY_FONT, space_after=3, line=1.45)

            heading(doc, "性格演变（分时期）", 3)
            table(doc, ["集段区间", "阶段", "情绪基调", "行为表现", "语言特征", "关系态度", "触发事件", "幅度", "变化轴", "依据"],
                  [[t.get("range", ""), t.get("stage", ""), t.get("emotion", ""), t.get("behavior", ""),
                    t.get("language", ""), t.get("attitude", ""), t.get("trigger", ""), t.get("delta", ""),
                    t.get("axis", ""), ev_cell(t)] for t in c.get("traits", [])],
                  widths=[1.8, 1.6, 1.8, 2.5, 2.1, 1.9, 2.1, 0.7, 1.2, 2.7], size=7.2, head_size=7.2)

            qs = [t for t in c.get("traits", []) if t.get("quote")]
            if qs:
                para(doc, "台词锚点：" + "；".join(f"{t.get('stage','')}·{t.get('quote','')}" for t in qs),
                     9, False, BODY_FONT, space_before=3, space_after=4, line=1.4)

            heading(doc, "造型资产", 3)
            para(doc, "定妆正面 / 三视图 / 表情基准用于形象一致性，不占关键帧编号；关键帧统一见第六章，按集段编排。",
                 9, False, BODY_FONT, space_after=3, line=1.4)

        # 第五章 同段对照
        heading(doc, f"{ch('cross')}　跨人物同段对照", 1)
        mains = [c for c in chars if c.get("role") == "主角"][:1] + [c for c in chars if c.get("role") == "主要配角"][:5]
        para(doc, f"按集汇总 {len(mains)} 位主要人物在当集的状态落点，用于校验同一场戏里多人的情绪是否互相打架。", 9.5,
              False, BODY_FONT, space_after=6, line=1.4)
        eps = sorted({epi_of((a.get("segments") or [""])[0]) for a in alloc}) or list(range(1, int(pj.get("episodes", 10)) + 1))
        rows5 = []
        for e in eps:
            row = [f"第{e}集"]
            for c in mains:
                hit = ""
                for t in c.get("traits", []):
                    a, b = range_eps(t.get("range", ""))
                    if a <= e <= b:
                        hit = t.get("emotion", "")
                        break
                row.append(hit or "未出场")
            ev = ""
            for a in alloc:
                if epi_of((a.get("segments") or [""])[0]) == e:
                    ev = a.get("scene_digest", "").split("｜")[-1]
            row.append(ev)
            rows5.append(row)
        table(doc, ["集"] + [c.get("short_name") or c["name"].split("·")[0] for c in mains] + ["本集主事件"],
              rows5, widths=[1.4] + [2.2] * len(mains) + [4.4], size=7.5)

    if with_kf:
        # 第六章 关键帧（按集段）
        heading(doc, f"{ch('kf' if part == 'full' else 'kftable')}　关键帧（按剧本集段）", 1)
        para(doc, "关键帧锚定剧本与集段，不按人物分配；只取叙事支点（转折、形态变化、关系定调、道具亮相、群像场面），"
                  "过渡集不出帧，故并非每集都有。需要完整提示词时按提示词要点展开即可。", 9.5,
              False, BODY_FONT, space_after=6, line=1.4)
        kfs = data.get("keyframes", [])
        kfs = sorted(kfs, key=lambda k: (epi_of(k.get("segment", "")), str(k.get("segment", "")), str(k.get("id", ""))))
        rows6 = [[k.get("id", ""), k.get("segment", ""), k.get("desc", ""), k.get("shot", ""),
                  k.get("beats", ""), k.get("purpose", ""), k.get("priority", ""), k.get("status", "待生成")]
                 for k in kfs]
        table(doc, ["编号", "集段", "画面说明", "景别 / 机位", "提示词要点", "用途", "优先级", "状态"],
              rows6, widths=[2.2, 1.1, 5.2, 2.1, 4.4, 2.0, 1.1, 1.2], size=7.5)
        covered = sorted({epi_of(k.get("segment", "")) for k in kfs})
        ep_txt = "、".join(f"第{e}集" for e in covered)
        para(doc, f"共 {len(kfs)} 帧，落在 {ep_txt}；未列出的集按「无支点」处理，不补帧、不用过场凑数。", 9,
              False, BODY_FONT, space_before=4, line=1.4)

        # 未出帧的集（仅关键帧文档）
        gap_title = f"{ch('kfgap')}　未出帧的集与理由" if part == "kf" else "未出帧的集与理由"
        heading(doc, gap_title, 1 if part == "kf" else 2)
        seg_by_ep = {}
        if units:
            for s in units.get("sections", []):
                seg_by_ep.setdefault(str(s["code"]).split("-")[0], []).append(s["code"])
        else:
            for a in alloc:
                for c in (a.get("segments") or []):
                    seg_by_ep.setdefault(str(c).split("-")[0], []).append(c)
        hit_eps = {str(k.get("segment", "")).split("-")[0] for k in kfs}
        miss = [e for e in sorted(seg_by_ep.keys(), key=lambda x: int(x) if str(x).isdigit() else 0)
                if e not in hit_eps]
        if miss:
            para(doc, f"第 {'、'.join(miss)} 集未设关键帧：这些集以过渡或对话为主，没有值得单独出图的支点。"
                      "按口径不补帧、不用过场凑数；若导演另行指定，再按 KF 编号补录并回写数据。", 9.5,
                  False, BODY_FONT, space_after=4, line=1.45)
            table(doc, ["集", "集段", "未出帧理由"],
                  [[f"第{e}集", "、".join(seg_by_ep.get(e, [])), "无支点（过渡 / 纯对话）"] for e in miss],
                  widths=[2.2, 6.4, 7.4], size=8)
        else:
            para(doc, "全部集都至少有一帧支点，无需说明。", 9.5, False, BODY_FONT, line=1.45)

    # 附录
    heading(doc, f"{ch('appendix')}　附录", 1)
    if with_chars:
        heading(doc, "附录 A　别名与称谓映射", 2)
        alias_rows = []
        for c in chars:
            for a in c.get("aliases", []):
                kind = "规范名" if a == c.get("name") else c.get("alias_note", "称谓 / 简称")
                alias_rows.append([a, c.get("name", ""), c.get("id", ""), kind])
        table(doc, ["别名 / 称谓", "规范名", "编号", "类型"], alias_rows, widths=[5.0, 5.0, 1.6, 4.4], size=8)

    if units:
        heading(doc, "附录 B　集段出场索引", 2)
        rowsb = []
        for s in units.get("sections", []):
            rowsb.append([s["code"], s["location"], f"{s['interior']}·{s['time']}",
                          "、".join(s.get("cast", [])) or "—",
                          "是" if s.get("flashback") else "",
                          str(s.get("metrics", {}).get("action", "")),
                          str(s.get("metrics", {}).get("dialogue", "")),
                          str(s.get("load", ""))])
        table(doc, ["集段", "地点", "内外·时间", "出场人物", "闪回", "动作", "台词", "负荷"],
              rowsb, widths=[1.3, 3.8, 1.7, 4.2, 1.0, 1.1, 1.1, 1.2], size=7.5)

    heading(doc, "附录 C　自检报告", 2)
    if val:
        para(doc, f"总体结论：{'通过' if val.get('passed') else '存在问题'}", 10, True, HEAD_FONT, space_after=4)
        table(doc, ["检查项", "结果", "说明"],
              [[i.get("name", ""), "通过" if i.get("ok") else "未通过", i.get("detail", "")]
               for i in val.get("items", [])], widths=[4.6, 2.4, 9.0], size=8)
    else:
        para(doc, "未提供校验结果。", 9.5)

    heading(doc, "附录 D　素材缺口清单", 2)
    gaps = []

    def lack(v):
        return (not str(v or "").strip()) or str(v).strip() in ("待生成", "缺基准图", "缺音色")

    for c in chars:
        for label, key in (("形象图", "image_file"), ("音色", "voice_file")):
            if lack(c.get(key)):
                gaps.append(["人物", c.get("id", ""), c.get("name", ""), label, "待生成"])
        for label, key in (("年龄", "age"), ("性别", "gender"), ("族属", "species")):
            if "原文未设定" in str(c.get(key, "")):
                gaps.append(["人物", c.get("id", ""), c.get("name", ""), label, "原文未设定，不推测"])
    for s in scenarios:
        if lack(s.get("image_file")):
            gaps.append(["场景", s.get("id", ""), s.get("name", ""), "场景基准图", "待生成"])
    for p in props:
        if lack(p.get("image_file")):
            gaps.append(["道具", p.get("id", ""), p.get("name", ""), "道具设定图", "待生成"])
    for k in data.get("keyframes", []):
        if str(k.get("status", "待生成")) == "待生成":
            gaps.append(["关键帧", k.get("id", ""), k.get("segment", ""), "画面", "待生成"])

    if gaps:
        para(doc, f"共 {len(gaps)} 项缺口。缺口只表示素材尚未到位，不代表条目作废：人物、场景、道具一律保留，"
                  f"补齐后回落对应表，不用占位图或示例素材顶替。", 9.5, False, BODY_FONT, space_after=4, line=1.4)
        table(doc, ["类型", "编号", "名称 / 集段", "缺项", "处理"],
              gaps, widths=[1.6, 1.8, 6.0, 2.8, 4.0], size=7.8)
    else:
        para(doc, "本批无缺口：人物形象、音色、场景与道具基准图均已到位。", 9.5, False, BODY_FONT, line=1.4)

    para(doc, "", space_after=6)
    para(doc, "— 文档完 —", 9, False, HEAD_FONT, "center")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out))
    print(f"已生成：{out}")


if __name__ == "__main__":
    main()
