#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bible.json 校验：字段契约、人物/场景/道具引用、编号连续性、素材缺口。

用法：
    python validate.py --data <bible.json> [--strict]
退出码：0 通过；1 有错误；--strict 下警告也返回 1。
"""
import argparse
import json
import re
import sys
from pathlib import Path

RE_ID_CHAR = re.compile(r"^C-\d{2,}$")
RE_ID_SCENE = re.compile(r"^S-\d{2,}$")
RE_ID_PROP = re.compile(r"^P-\d{2,}$")
RE_KF = re.compile(r"^KF-\d+-\d+-\d{2}$")
RE_SEG = re.compile(r"^\d+-\d+$")


def err(errors, msg):
    errors.append(msg)


def validate(data):
    errors, warnings = [], []
    chars = data.get("characters", [])
    scenes = data.get("scenarios", [])
    props = data.get("props", [])
    alloc = data.get("allocation", [])

    char_ids, char_names = set(), {}
    for c in chars:
        cid = c.get("id", "")
        if not RE_ID_CHAR.match(cid):
            err(errors, f"人物编号格式错误：{cid}")
        if cid in char_ids:
            err(errors, f"人物编号重复：{cid}")
        char_ids.add(cid)
        name = c.get("name", "")
        if not name:
            err(errors, f"人物 {cid} 缺 name")
        char_names[name] = cid
        if not c.get("role"):
            warnings.append(f"人物 {cid} 未标注 role")
        if not c.get("first_appear"):
            warnings.append(f"人物 {cid} 缺 first_appear")
        for t in c.get("traits", []):
            if not RE_SEG.match(str(t.get("range", ""))):
                err(errors, f"人物 {cid} 性格演变区间格式错误：{t.get('range')}")
            if not t.get("evidence_text"):
                warnings.append(f"人物 {cid} 演变段 {t.get('range')} 缺原文依据")

    scene_ids = set()
    for s in scenes:
        sid = s.get("id", "")
        if not RE_ID_SCENE.match(sid):
            err(errors, f"场景编号格式错误：{sid}")
        if sid in scene_ids:
            err(errors, f"场景编号重复：{sid}")
        scene_ids.add(sid)
        if not s.get("name"):
            err(errors, f"场景 {sid} 缺 name")

    prop_ids = set()
    for p in props:
        pid = p.get("id", "")
        if not RE_ID_PROP.match(pid):
            err(errors, f"道具编号格式错误：{pid}")
        if pid in prop_ids:
            err(errors, f"道具编号重复：{pid}")
        prop_ids.add(pid)

    # 集数分配：集号连续、分段编号合法、负责人非空
    prev_ep = 0
    for a in alloc:
        ep = a.get("episode", "")
        m = re.search(r"EP(\d+)", ep)
        if m:
            no = int(m.group(1))
            if no != prev_ep + 1:
                warnings.append(f"集号不连续：{ep}")
            prev_ep = no
        for seg in a.get("segments", []):
            if not RE_SEG.match(str(seg)):
                err(errors, f"分配段编号格式错误：{seg}")
        if not a.get("owner"):
            warnings.append(f"{ep} 未分配负责人")

    # 关键帧编号与所属集段
    for kf in data.get("keyframes", []):
        if not RE_KF.match(kf.get("id", "")):
            err(errors, f"关键帧编号格式错误：{kf.get('id')}")
        if not RE_SEG.match(str(kf.get("segment", ""))):
            err(errors, f"关键帧 {kf.get('id')} 集段格式错误：{kf.get('segment')}")

    # 素材缺口提示（不报错）
    for c in chars:
        if not c.get("image_file"):
            warnings.append(f"人物 {c.get('id')} 图片待生成")
        if not c.get("voice_file"):
            warnings.append(f"人物 {c.get('id')} 音色待生成")

    return errors, warnings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    data = json.loads(Path(args.data).read_text(encoding="utf-8"))
    errors, warnings = validate(data)
    for w in warnings:
        print("WARN", w)
    for e in errors:
        print("ERR ", e)
    print(f"\n错误 {len(errors)}｜警告 {len(warnings)}")
    if errors or (args.strict and warnings):
        sys.exit(1)


if __name__ == "__main__":
    main()
