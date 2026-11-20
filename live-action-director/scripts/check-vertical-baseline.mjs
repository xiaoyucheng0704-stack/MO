#!/usr/bin/env node
// check-vertical-baseline.mjs — 竖屏路径污染检测器
//
// 作用：把 live-action-director 的竖屏关键文件与 references/vertical-baseline.sha256 逐字节比对。
// 任何一处改动都会被抓出来，不需要信任任何人（包括改 skill 的那个 agent）。
//
// 用法:
//   node scripts/check-vertical-baseline.mjs            # 比对，有漂移则 exit 1
//   node scripts/check-vertical-baseline.mjs --update   # 刻意改动后重建基线（需人工确认）
//   node scripts/check-vertical-baseline.mjs --json     # 机器可读
//
// 退出码: 0 = 零漂移, 1 = 有漂移, 2 = 用法/读取错误
//
// 设计取舍：sbd-check.mjs 不在保护清单里——它是被**刻意**改过的文件（判据参数化），
// 保护它靠的是行为回归（不传参必须等价于旧默认），不是字节比对。

import { createHash } from 'node:crypto';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, '..');
const MANIFEST = join(ROOT, 'references', 'vertical-baseline.sha256');

const argv = process.argv.slice(2);
const wantUpdate = argv.includes('--update');
const asJson = argv.includes('--json');

if (!existsSync(MANIFEST)) {
  console.error(`[baseline] 找不到基线文件: ${MANIFEST}`);
  process.exit(2);
}

const raw = readFileSync(MANIFEST, 'utf8').split(/\r?\n/);
const entries = [];
for (const line of raw) {
  const t = line.trim();
  if (!t || t.startsWith('#')) continue;
  const m = /^([0-9a-f]{64})\s{2}(.+)$/.exec(t);
  if (m) entries.push({ hash: m[1], file: m[2] });
}

if (entries.length === 0) {
  console.error('[baseline] 基线文件里没有有效条目');
  process.exit(2);
}

const rows = [];
let drift = 0;

for (const e of entries) {
  const abs = join(ROOT, e.file);
  if (!existsSync(abs)) {
    rows.push({ file: e.file, state: 'MISSING', expected: e.hash, actual: null });
    drift++;
    continue;
  }
  const actual = createHash('sha256').update(readFileSync(abs)).digest('hex');
  const ok = actual === e.hash;
  if (!ok) drift++;
  rows.push({ file: e.file, state: ok ? 'OK' : 'CHANGED', expected: e.hash, actual });
}

if (wantUpdate) {
  const stamp = new Date().toISOString().slice(0, 16).replace('T', ' ');
  const body = rows
    .map((r) => `${(r.actual ?? r.expected)}  ${r.file}`)
    .join('\n');
  writeFileSync(
    MANIFEST,
    `# 竖屏路径字节基线 —— 这些文件必须保持不变。改动即违约。\n# 生成时间：${stamp}（--update 重建）\n# 校验：node scripts/check-vertical-baseline.mjs\n${body}\n`,
    'utf8',
  );
  console.log(`[baseline] 已重建基线，${rows.length} 个文件`);
  process.exit(0);
}

if (asJson) {
  console.log(JSON.stringify({ checked: rows.length, drift, rows }, null, 2));
} else {
  console.log(`===== 竖屏基线比对 (${rows.length} 个受保护文件) =====`);
  for (const r of rows) {
    if (r.state === 'OK') {
      console.log(`[OK]      ${r.file}`);
    } else if (r.state === 'CHANGED') {
      console.log(`[DRIFT]   ${r.file}`);
      console.log(`            期望 ${r.expected}`);
      console.log(`            实际 ${r.actual}`);
    } else {
      console.log(`[MISSING] ${r.file}  —— 文件被删除或改名`);
    }
  }
  console.log('');
}

if (drift === 0) {
  console.log('PASS - 竖屏路径零漂移，可交付');
  process.exit(0);
}
console.log(`FAIL - ${drift} 个竖屏关键文件被改动，违反"不污染"约束。`);
process.exit(1);
