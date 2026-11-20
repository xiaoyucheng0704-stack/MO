#!/usr/bin/env node
// aspect-check.mjs — 画幅一致性闸门（第 0.5 步的机器校验）
//
// 查三件事：
//   A1 交付物顶部必须声明 【画幅】：16:9 横屏 / 9:16 竖屏 / 21:9 宽幕 / 1:1
//   A2 体内每个 aspect_ratio= 必须等于声明值，且彼此不冲突
//   A3 构图语汇不得越界：横屏稿禁竖屏词，竖屏稿禁横屏词
//
// 用法:
//   node scripts/aspect-check.mjs <稿.md> [更多稿...]
//   node scripts/aspect-check.mjs --expect 16:9 --strict <稿.md>   # 只接受该画幅
//
// 退出码: 0 = 通过, 1 = 有 FAIL, 2 = 用法/读取错误
//
// 权威口径: references/landscape-film.md

import { existsSync, readFileSync } from 'node:fs';

const argv = process.argv.slice(2);
const get = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };

const expect = get('--expect', null);
const strict = argv.includes('--strict');
const files = argv.filter((a) => !a.startsWith('--') && a !== expect);

if (files.length === 0) {
  console.error('usage: node scripts/aspect-check.mjs <稿.md> [更多稿...] [--expect 16:9] [--strict]');
  process.exit(2);
}

const RATIOS = ['21:9', '16:9', '9:16', '4:3', '1:1', '3:4'];

// 构图语汇黑名单（来源: landscape-film.md §2 / rhythm.md）
const VERT_WORDS = ['垂直安全区', '上下叠压', '上下对峙', '冲镜特写', '纵向落差', '垂直拉升', '冲镜'];
const LAND_WORDS = ['三分线左右站位', '对角线动势', '横向位移', '左右对峙', '横向推进', '环形冲击波'];

let fail = 0;
let warn = 0;

for (const file of files) {
  if (!existsSync(file)) { console.error(`[aspect-check] not found: ${file}`); process.exit(2); }
  const text = readFileSync(file, 'utf8');

  // ---- A1 声明 ----
  const decl = /【画幅】\s*[：:]\s*([0-9]{1,2}:[0-9]{1,2})/.exec(text);
  const declared = decl ? decl[1] : null;

  if (!declared) {
    console.log(`[X] ${file}  A1 缺【画幅】声明——不交付、不进生成（SKILL.md 第 0.5 步）`);
    fail++;
  } else if (!RATIOS.includes(declared)) {
    console.log(`[X] ${file}  A1 【画幅】${declared} 不在支持档位 ${RATIOS.join(' / ')}`);
    fail++;
  } else {
    console.log(`[OK] ${file}  A1 【画幅】= ${declared}`);
    if (expect && declared !== expect) {
      console.log(`[X] ${file}  A1b 声明 ${declared} ≠ 任务锁 --expect ${expect}`);
      fail++;
    }
  }

  // ---- A2 体内回填 ----
  const inline = [...text.matchAll(/aspect_ratio\s*=\s*([0-9]{1,2}:[0-9]{1,2})/g)].map((m) => m[1]);
  const uniq = [...new Set(inline)];
  if (inline.length === 0) {
    console.log(`[WARN] ${file}  A2 体内无 aspect_ratio= 回填（若本稿不投喂生成可忽略）`);
    warn++;
  } else if (uniq.length > 1) {
    console.log(`[X] ${file}  A2 体内 aspect_ratio 自相矛盾: ${uniq.join(' / ')}`);
    fail++;
  } else if (declared && uniq[0] !== declared) {
    console.log(`[X] ${file}  A2 体内 aspect_ratio=${uniq[0]} ≠ 声明 ${declared}（静默回落）`);
    fail++;
  } else {
    console.log(`[OK] ${file}  A2 aspect_ratio=${uniq[0]} ×${inline.length} 处，与声明一致`);
  }

  // ---- A3 构图语汇越界 ----
  const lock = declared || expect;
  const hitV = VERT_WORDS.filter((w) => text.includes(w));
  const hitL = LAND_WORDS.filter((w) => text.includes(w));

  if (lock && lock !== '9:16') {
    if (hitV.length) {
      console.log(`[X] ${file}  A3 横屏稿(=${lock}) 出现竖屏构图词: ${hitV.join(', ')}`);
      fail++;
    } else {
      console.log(`[OK] ${file}  A3 无竖屏构图词越界`);
    }
  } else if (lock === '9:16') {
    if (hitL.length) {
      console.log(`[${strict ? 'X' : 'WARN'}] ${file}  A3 竖屏稿出现横屏构图词: ${hitL.join(', ')}`);
      if (strict) fail++; else warn++;
    } else {
      console.log(`[OK] ${file}  A3 无横屏构图词越界`);
    }
  }
}

console.log('');
if (fail === 0) {
  console.log(`PASS - 画幅一致${warn ? `（${warn} 条 WARN）` : ''}，可进生成层`);
  process.exit(0);
}
console.log(`FAIL - ${fail} 项画幅问题，交付阻断。`);
process.exit(1);
