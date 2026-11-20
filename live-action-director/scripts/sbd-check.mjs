// sbd-check.mjs - storyboard gate, rebuilt after the skill directory was overwritten.
//
// Covers the checks that mattered most in practice:
//   C0   every quoted line is English
//   C0b  every dialogue segment declares its lip-sync state (live / O.S. / V.O.)
//   C1   draft words appear in script order
//   C1b  a line split across shots must be MARKED on both halves
//   C2   no script line only partially quoted (unless declared a marked split)
//   C4   dialogue time budget: words / 2.8 wps must fit the screen time it is given
//   C5   every shot declares a mouth state; no wordless shot leaves lips open in its last frame
//   PACING  contrast model with a runtime-scaled P90 floor
//
// Usage: node sbd-check.mjs <script.txt> --episode N --draft <file> [--part X]

import { existsSync, readFileSync } from 'node:fs';

const argv = process.argv.slice(2);
const get = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };

const scriptPath = argv[0];
const episode = Number(get('--episode', '0'));
const draftPath = get('--draft');
const part = get('--part', 'A');

if (!scriptPath || !draftPath) { console.error('usage: node sbd-check.mjs <script.txt> --episode N --draft <file> [--part X]'); process.exit(2); }

const WPS = 2.8;              // words per second, measured

// 节奏判据按画幅档位可配：--flag 优先 → 环境变量 → 默认值。
// 三者都不设 = 竖屏短剧默认（2.5 / 1.2 / 3.0），行为与改前逐字节一致。
// 横屏档：node sbd-check.mjs ... --shot-max 12 --p10-max 3 --min-contrast 2
//         权威说明见 references/landscape-film.md
const numOr = (flag, envName, fallback) => {
  const v = get(flag, process.env[envName]);
  const n = Number(v);
  return Number.isFinite(n) ? n : fallback;
};
const MIN_CONTRAST = numOr('--min-contrast', 'SBD_MIN_CONTRAST', 2.5);  // P90/P10, measured 2.9-9.0x
const P10_MAX = numOr('--p10-max', 'SBD_P10_MAX', 1.2);
const P90_SCALE = 0.08;       // P90 floor as a fraction of runtime
const P90_FLOOR = 0.8;
const SHOT_MAX = numOr('--shot-max', 'SBD_SHOT_MAX', 3.0);  // 竖屏短剧默认 3.0；横屏档 12
const LONG_SHOT_MARKERS = ['一镜到底', '穿越机', 'FPV', '长镜头', '跟拍长镜', '环绕长镜'];

// ---------- episode scope ----------
const scriptLines = readFileSync(scriptPath, 'utf8').split(/\r?\n/);
const epStarts = [];
scriptLines.forEach((l, i) => { const m = /^EPISODE\s+(\d+)/.exec(l.trim()); if (m) epStarts.push({ ep: Number(m[1]), line: i }); });
const cur = epStarts.find((e) => e.ep === episode);
if (!cur) { console.error(`episode ${episode} not found in script`); process.exit(2); }
const next = epStarts.find((e) => e.line > cur.line);
const epEnd = next ? next.line - 1 : scriptLines.length - 1;
const epLines = scriptLines.slice(cur.line, epEnd + 1);

// English dialogue lines look like  SPEAKER (stage direction): English text
// The stage direction may use ASCII parentheses or full-width ones - the script mixes both,
// e.g. `TESSA（V.O.） (crinkles her nose): Back to being the cold hard ass.`
const englishLines = [];
for (const l of epLines) {
  const m = /^([A-Z][A-Z0-9 .'\-]*?)\s*(?:[（(][^）)]*[）)])?\s*(?:[（(][^）)]*[）)])?\s*[：:]\s*(.+)$/.exec(l.trim());
  if (!m) continue;
  const text = m[2].trim();
  if (!/[A-Za-z]/.test(text)) continue;
  if (/[\u4e00-\u9fff]/.test(text) && !/^[A-Za-z]/.test(text)) continue;
  englishLines.push({ speaker: m[1].trim(), text });
}

console.log(`[scope]   EPISODE ${episode} = script lines ${cur.line + 1}..${epEnd + 1}`);
console.log(`[script]  ${englishLines.length} English dialogue lines`);

// ---------- parse the draft ----------
const SHOT = /^镜号(\d{2})$/;
const F = {
  dur: '时长：', cam: '镜头：', size: '景别：', visual: '画面：',
  line: '台词：', mouth: '嘴部状态：', sfx: '音效：', last: '末帧：', final: '最终画面：',
};
// A missing or unreadable draft used to escape as a raw Node stack trace (exit 1), which is
// indistinguishable from a real gate failure at the call site. Report it as a usage problem.
if (!existsSync(draftPath)) {
  console.error(`[sbd-check] draft file not found: ${draftPath}`);
  process.exit(2);
}
let draftLines;
try {
  draftLines = readFileSync(draftPath, 'utf8').split(/\r?\n/);
} catch (err) {
  console.error(`[sbd-check] cannot read draft file ${draftPath}: ${err.message}`);
  process.exit(2);
}

const shots = [];
let s = null;
for (const raw of draftLines) {
  const t = raw.trim();
  const m = SHOT.exec(t);
  if (m) { if (s) shots.push(s); s = { n: Number(m[1]), f: {} }; continue; }
  if (!s) continue;
  for (const [k, p] of Object.entries(F)) if (t.startsWith(p)) { s.f[k] = t.slice(p.length).trim(); break; }
}
if (s) shots.push(s);

// ---------- shared field vocabulary ----------
const MARK_CONT = '本句未完';
const MARK_PREV = '承接上镜';
const NONE = '无';

// Speaker extraction. The first version only accepted a Latin-letter name followed by a
// space before "（", so every Chinese speaker name (which the short-drama contract's own
// template writes, e.g. 人物A（现场）) fell through to null. Two different speakers' lines
// then merged into one C4 run and the budget check reported a comfortable pass on a draft
// that was actually over budget. Accept any short name in any script, with or without the
// space, and stop at the bracketed state marker.
function speakerOf(line) {
  const text = (line || '').trim();
  if (!text) return '?';
  const bracketed = /^([^（(：:]{1,24}?)\s*(?:的内心独白)?\s*[（(]/.exec(text);
  if (bracketed && bracketed[1].trim()) return bracketed[1].trim();
  const colon = /^([^：:]{1,24}?)\s*[：:]/.exec(text);
  if (colon && colon[1].trim()) return colon[1].trim();
  return '?';
}

// ---------- guard: no shot markers ----------
// A draft without `镜号NN` markers is NOT a storyboard. Reporting green here was a false
// signal: C0-C5 vacuously "passed" (0 segments) and PACING crashed on undefined. Exit 2 so
// the caller can tell "wrong gate" apart from "real failure".
if (shots.length === 0) {
  console.error('[sbd-check] no shot marker found (expected lines formatted exactly as 镜号NN, e.g. 镜号01).');
  console.error('[sbd-check] this draft is not a short-drama storyboard, so the C0/C0b/C1/C1b/C2/C4/C5/PACING gate does not apply.');
  console.error('[sbd-check] run scripts/validate_prompt.py for platform-mode prompts, or check the field schema in references/short-drama-storyboarding.md.');
  process.exit(2);
}

// ---------- guard: dialogue lines without {} braces ----------
// The whole dialogue chain (C0/C0b/C1/C1b/C2/C4) reads `{...}` only. A draft that writes
// dialogue the way the compact template shows it — `台词：ALICE 说 "Where have you been?"` —
// produced zero segments, so every one of those checks reported green on no data. The
// contract's own "common errors" table already warns that this silently disables C0/C4;
// this guard turns that into a hard stop instead of a false pass.
const unbraced = shots.filter((sh) => {
  const line = (sh.f.line || '').trim();
  // 兼容两种写法：{exact line} 或 "exact line"
  return line && !line.startsWith(NONE) && !/\{[^}]*\}/.test(line) && !/["“][^"”]+["”]/.test(line);
});
if (unbraced.length > 0) {
  console.error(`[sbd-check] ${unbraced.length} shot(s) carry a 台词 line with no {...} dialogue segment: ` +
    unbraced.map((sh) => String(sh.n).padStart(2, '0')).join(', '));
  console.error('[sbd-check] dialogue must be written as 台词：角色："exact line" or 台词：角色（现场）说道：{exact line}');
  console.error('[sbd-check] C0/C0b/C1/C1b/C2/C4 read nothing and would report a false pass.');
  console.error('[sbd-check] field schema: references/short-drama-storyboarding.md');
  process.exit(2);
}
if (shots.some((sh) => /\{[^}]*\}/.test(sh.f.line || '')) && englishLines.length === 0) {
  console.error('[sbd-check] the draft quotes {...} dialogue but the episode script yielded 0 dialogue lines.');
  console.error('[sbd-check] the script section is probably in the wrong format; expected one line per');
  console.error('[sbd-check] utterance as `SPEAKER: exact line`, e.g. `ALICE: Where have you been?`.');
  process.exit(2);
}

// ---------- C0 / C0b / C1 / C1b / C2 / C4 ----------
const segs = [];   // { speaker, text, raw, shot }
for (const sh of shots) {
  const line = sh.f.line || '';
  if (!line || line.startsWith(NONE)) continue;
  for (const m of line.matchAll(/\{([^}]*)\}|["“]([^"”]+)["”]/g)) {
    const text = (m[1] ?? m[2] ?? '').trim();
    if (!text) continue;
    segs.push({ speaker: speakerOf(line), text, raw: line, shot: sh.n });
  }
}

const norm = (x) => x.toLowerCase().replace(/[’']/g, "'").replace(/[^a-z0-9' ]+/g, ' ').replace(/\s+/g, ' ').trim();
const toks = (x) => norm(x).split(' ').filter(Boolean);

let fail = 0;
console.log('\n===== RESULT =====');

// C0
const nonEnglish = segs.filter((x) => /[\u4e00-\u9fff]/.test(x.text));
if (nonEnglish.length === 0) console.log(`[OK] C0  English-only: all ${segs.length} quoted segment(s) are English`);
else { console.log(`[X]  C0  ${nonEnglish.length} segment(s) contain Chinese:`); nonEnglish.slice(0, 5).forEach((x) => console.log(`        ${x.text}`)); fail++; }

// C0b - the state marker is the bracketed tag right after the speaker name
const noState = [];
for (const x of segs) {
  const braceAt = x.raw.indexOf('{');
  const head = braceAt >= 0 ? x.raw.slice(0, braceAt) : x.raw;
  // 兼容中英两套口型状态写法
  // 现场台词 / 画外音 / 内心独白 / 无台词有面部（后者不进 segs，因为没引号内容）
  const LIP_STATES = ['现场', '画外音', '内心独白', '旁白', 'O.S.', 'V.O.', 'V.O', 'O.S'];
  if (LIP_STATES.some((k) => head.includes(k))) continue;
  noState.push(`${x.speaker}: ${x.text.slice(0, 40)}`);
}
if (noState.length === 0) console.log(`[OK] C0b lip-sync state: all ${segs.length} segment(s) declare a state`);
else { console.log(`[X]  C0b ${noState.length} segment(s) declare no lip-sync state:`); noState.slice(0, 5).forEach((x) => console.log(`        ${x}`)); fail++; }

// C1 - ordered subsequence against the episode's script tokens
const scriptToks = englishLines.flatMap((l) => toks(l.text));
const draftToks = segs.flatMap((x) => toks(x.text));
let si = 0, missing = [];
for (const dt of draftToks) {
  let found = false;
  while (si < scriptToks.length) { if (scriptToks[si] === dt) { found = true; si++; break; } si++; }
  if (!found) missing.push(dt);
}
if (missing.length === 0) console.log('[OK] C1  order/wording: every draft word found in script order');
else { console.log(`[X]  C1  ${missing.length} word(s) not found in episode order:`); console.log(`        ${missing.slice(0, 8).join(', ')}`); fail++; }

// C1b - a script line carried across shots must be MARKED on every piece that carries it.
//
// The first version of this check only compared PAIRS of segments, so it caught a line cut in
// two but missed one cut in four - and a long line is usually cut in three or four pieces. It
// also treated any matching pair as an error, ignoring the markers it was supposed to inspect.
// This version walks every run length: for each start index it accumulates consecutive
// same-speaker segments and flags the run as soon as the accumulated text equals a script
// line, unless every segment in that run carries a continuation marker.
const unmarked = [];
for (let i = 0; i < segs.length; i++) {
  const speaker = segs[i].speaker;
  let acc = '';
  for (let j = i; j < segs.length && segs[j].speaker === speaker; j++) {
    acc = (acc + ' ' + norm(segs[j].text)).trim();
    const hit = englishLines.find((l) => norm(l.text) === acc);
    if (!hit) continue;
    const run = segs.slice(i, j + 1);
    if (run.length < 2) break;   // a line that fits in ONE shot is not a split and needs no marker
    const allMarked = run.every((x) => x.raw.includes(MARK_CONT) || x.raw.includes(MARK_PREV));
    if (!allMarked) unmarked.push(`${speaker}: ${acc}  (cut across ${run.length} shot(s): ${run.map((x) => String(x.shot).padStart(2, '0')).join('/')})`);
    break;
  }
}
if (unmarked.length === 0) console.log('[OK] C1b no unmarked cross-shot split');
else {
  console.log(`[X]  C1b ${unmarked.length} script line(s) carried across shots without a marker on every piece:`);
  unmarked.forEach((x) => console.log(`        ${x}`));
  console.log('        Every piece needs (本句未完) or (承接上镜); the last piece needs (本句结束).');
  fail++;
}

// C2 - every script line used must be quoted in full, unless declared a marked split.
//
// "Used" cannot be decided by the first token: common words collide across lines (the word
// "can" in "you can stay here" is also the first word of an unrelated later line). A line
// counts as used only when a run of at least four tokens from its head appears contiguously
// in the draft, or when its whole normalized text does.
const draftAll = norm(segs.map((x) => x.text).join(' '));
const draftTokArr = toks(segs.map((x) => x.text).join(' '));
const hasRun = (seq, len) => {
  if (seq.length < len) return draftAll.includes(seq.join(' '));
  for (let i = 0; i + len <= draftTokArr.length; i++) {
    if (seq.slice(0, len).every((w, j) => draftTokArr[i + j] === w)) return true;
  }
  return false;
};
const partial = [];
for (const l of englishLines) {
  const t = toks(l.text);
  if (!hasRun(t, 4)) continue;                 // not used in this draft
  if (draftAll.includes(norm(l.text))) continue; // quoted in full
  const shNums = segs.filter((x) => toks(x.text)[0] === t[0]).map((x) => x.shot);
  const declared = segs.some((x) => shNums.includes(x.shot) && (x.raw.includes(MARK_CONT) || x.raw.includes(MARK_PREV)));
  if (!declared) partial.push(`[${l.speaker}] ${l.text.slice(0, 60)}`);
}
if (partial.length === 0) console.log('[OK] C2  sentence integrity: no script line is partially quoted');
else { console.log(`[X]  C2  ${partial.length} line(s) partially quoted without a declared split:`); partial.forEach((x) => console.log(`        ${x}`)); fail++; }

// C4 - dialogue time budget per continuous speech run
const runs = [];
for (const sh of shots) {
  const line = sh.f.line || '';
  const spoken = line && !line.startsWith(NONE);
  const durM = /([\d.]+)\s*[—\-]\s*([\d.]+)/.exec(sh.f.dur || '');
  const dur = durM ? Number(durM[2]) - Number(durM[1]) : 0;
  const words = spoken
    ? [...line.matchAll(/\{([^}]*)\}|["“]([^"”]+)["”]/g)].reduce((a, m) => a + toks(m[1] ?? m[2] ?? '').length, 0)
    : 0;
  const speakerM = spoken ? speakerOf(line) : null;
  const spk = speakerM || null;
  const last = runs[runs.length - 1];
  if (spoken && last && last.spk === spk && sh.n === last.lastShot + 1) { last.sec += dur; last.words += words; last.lastShot = sh.n; }
  else if (spoken) runs.push({ first: sh.n, lastShot: sh.n, spk, sec: dur, words });
}
let budgetFail = 0;
for (const r of runs) {
  const need = r.words / WPS;
  const margin = r.sec - need;
  if (margin < -0.2) { console.log(`[X]  C4  shots ${String(r.first).padStart(2, '0')}-${String(r.lastShot).padStart(2, '0')} [${r.spk}] screen ${r.sec.toFixed(1)}s but needs ${need.toFixed(1)}s for ${r.words} words - SHORT by ${(-margin).toFixed(2)}s`); budgetFail++; }
  else console.log(`      [ok] shots ${String(r.first).padStart(2, '0')}-${String(r.lastShot).padStart(2, '0')} [${r.spk}] screen ${r.sec.toFixed(1)}s / needs ${need.toFixed(1)}s (+${margin.toFixed(2)}s)`);
}
if (budgetFail === 0) console.log('[OK] C4  dialogue time budget: every run fits its screen time');
fail += budgetFail;

// ---------- C5 ----------
const OPEN = ['微张', '仍张着', '张开', '张着', '嘴张', '唇张', '半张'];
const OPEN_OK = ['笑', '喘', '呼气', '呼吸'];   // an open mouth is fine when the line explains it
// `张开` is ambiguous on its own: 张开双臂 / 张开手掌 / 张开的门 are not mouth states, and a
// bare word list flagged them, which forced the writer to alter correct content just to pass
// (exactly what delivery-modes.md forbids). Terms that name a mouth part are accepted as-is;
// a generic 张开/张着 additionally needs real mouth or face context nearby.
const MOUTH_CTX = /[嘴唇吻]|牙齿/;
const FACE_CTX = /[脸面]|五官|表情|下巴|舌头|嘴角/;
// 口 is only mouth context when it belongs to the mouth: 门口 / 入口 / 出口 / 路口 / 窗口 are
// places, and "在门口张开双臂" was still being read as an open mouth through that 口.
const LOCATION_WITH_KOU = /((门|入|出|路|窗|巷|洞|关|隘|港|街|村|河|渡|隘)口)+/g;
const GENERIC_OPEN = new Set(['张开', '张着']);
function hasMouthContext(text) {
  const stripped = text.replace(LOCATION_WITH_KOU, '');
  return (MOUTH_CTX.test(stripped) || /口/.test(stripped)) || FACE_CTX.test(text);
}
function mouthOpensIn(text) {
  for (const term of OPEN) {
    let from = 0;
    for (;;) {
      const at = text.indexOf(term, from);
      if (at === -1) break;
      if (!GENERIC_OPEN.has(term)) return true;      // 微张 / 半张 / 嘴张 / 唇张 are mouth-specific
      const before = text.slice(Math.max(0, at - 12), at);
      const after = text.slice(at + term.length, at + term.length + 12);
      if (hasMouthContext(before) || hasMouthContext(after)) return true;
      from = at + term.length;
    }
  }
  return false;
}
const mouthMissing = [], lastMissing = [], openOnWordless = [];
for (const sh of shots) {
  const mouth = sh.f.mouth;
  if (!mouth || mouth === '') mouthMissing.push(sh.n);
  const last = sh.f.last || sh.f.final || '';
  // 末帧 is a required field on every shot: it is the handoff point for the next shot.
  // Three contract files state this, so the gate has to enforce it too.
  if (!last.trim()) lastMissing.push(sh.n);
  const line = sh.f.line || '';
  const wordless = !line || line.startsWith(NONE);
  if (wordless && last && !OPEN_OK.some((k) => last.includes(k)) && mouthOpensIn(last)) {
    openOnWordless.push(`shot ${String(sh.n).padStart(2, '0')}`);
  }
}
if (mouthMissing.length > 0) { console.log(`[X]  C5  ${mouthMissing.length} shot(s) missing/empty mouth state: ${mouthMissing.map((n) => String(n).padStart(2, '0')).join(', ')}`); fail++; }
if (lastMissing.length > 0) { console.log(`[X]  C5  ${lastMissing.length} shot(s) missing the required 末帧 field: ${lastMissing.map((n) => String(n).padStart(2, '0')).join(', ')}`); console.log('             末帧 is required on EVERY shot - it is the handoff state for the next shot'); fail++; }
if (openOnWordless.length > 0) { console.log(`[X]  C5  wordless shot(s) whose last frame leaves the mouth open: ${openOnWordless.join('; ')}`); console.log('             a wordless shot must end with lips CLOSED - an open mouth reads as "still speaking"'); fail++; }
if (mouthMissing.length === 0 && lastMissing.length === 0 && openOnWordless.length === 0) console.log(`[OK] C5  mouth state and 末帧: all ${shots.length} shot(s) declare both, no wordless shot leaves lips open`);

// ---------- PACING ----------
const durs = [];
for (const sh of shots) { const m = /([\d.]+)\s*[—\-]\s*([\d.]+)/.exec(sh.f.dur || ''); if (m) durs.push(Number(m[2]) - Number(m[1])); }
const sorted = [...durs].sort((a, b) => a - b);
const n = sorted.length;

// ---------- guard: no interval-style duration ----------
// The schema requires `时长：A—B秒`. A draft written as `时长：3秒` yields zero measurable
// intervals; computing P10/P90 on that used to crash (undefined.toFixed) instead of reporting.
if (n === 0) {
  console.error(`[sbd-check] no interval-style duration found on any of the ${shots.length} shot(s).`);
  console.error('[sbd-check] the schema requires 时长：A—B秒 (en dash or hyphen), e.g. 时长：0.0—3.0秒.');
  console.error('[sbd-check] PACING cannot be computed without measurable per-shot intervals.');
  process.exit(2);
}
if (n < shots.length) {
  console.log(`[warn]   PACING uses ${n} of ${shots.length} shot(s); the rest declare no interval-style 时长：A—B秒`);
}

const total = durs.reduce((a, b) => a + b, 0);
const p10 = sorted[Math.floor(n * 0.1)];
const p90 = sorted[Math.min(n - 1, Math.floor(n * 0.9))];
const contrast = p90 / Math.max(0.01, p10);
// 短剧的"停顿"不是单镜变长，而是"相对长镜 + 前后快切"。
// 因此 P90 下限改为相对值：至少是 P50 的 1.5 倍，且不超过单镜上限。
const p50 = sorted[Math.floor(n * 0.5)];
const p90Min = Math.min(SHOT_MAX, Math.max(P90_FLOOR, p50 * 1.5));
console.log('\n===== PACING =====');
console.log(`  shots        = ${n}   coverage = ${total.toFixed(1)}s`);
console.log(`  P10 / P90    = ${p10.toFixed(2)}s / ${p90.toFixed(2)}s`);
console.log(`  CONTRAST     = ${contrast.toFixed(1)}x   (references: 2.9x - 9.0x)`);
console.log(`  min / max    = ${sorted[0].toFixed(2)}s / ${sorted[n - 1].toFixed(2)}s`);
console.log(`  P50          = ${p50.toFixed(2)}s`);
console.log(`  P90 floor    = ${p90Min.toFixed(2)}s  (P50 x 1.5, capped at ${SHOT_MAX}s)`);
if (n < 6) { console.log(`[X]  only ${n} shots; too few to have any rhythm`); fail++; } else console.log(`[OK] ${n} shots is enough to carry a rhythm`);
if (contrast < MIN_CONTRAST) { console.log(`[X]  contrast ${contrast.toFixed(1)}x is below ${MIN_CONTRAST}x - the group is too uniform`); fail++; } else console.log(`[OK] contrast ${contrast.toFixed(1)}x >= ${MIN_CONTRAST}x - long/short are clearly separated`);
if (p10 > P10_MAX) { console.log(`[X]  P10 ${p10.toFixed(2)}s exceeds ${P10_MAX}s - nothing reads as fast`); fail++; } else console.log(`[OK] P10 ${p10.toFixed(2)}s <= ${P10_MAX}s - there is a genuinely fast register`);
if (p90 < p90Min) { console.log(`[X]  P90 ${p90.toFixed(2)}s is below ${p90Min.toFixed(2)}s (P50 x 1.5) - no shot stands out as the pause`); fail++; } else console.log(`[OK] P90 ${p90.toFixed(2)}s >= ${p90Min.toFixed(2)}s (P50 x 1.5) - there is a relatively longer shot for the pause`);

// 单镜时长上限：按档位判定（竖屏默认 3.0s；横屏档 12s）；超限须在一镜到底/穿越机/长镜等类型中声明
const overlong = [];
for (const sh of shots) {
  const m = /([\d.]+)\s*[—\-]\s*([\d.]+)/.exec(sh.f.dur || '');
  if (!m) continue;
  const len = Number(m[2]) - Number(m[1]);
  if (len <= SHOT_MAX) continue;
  const raw = JSON.stringify(sh.f);
  const declared = LONG_SHOT_MARKERS.some((k) => raw.includes(k));
  if (!declared) overlong.push(`shot ${String(sh.n).padStart(2,'0')} = ${len.toFixed(1)}s`);
}
if (overlong.length > 0) {
  console.log(`[X]  SHOT-LENGTH ${overlong.length} shot(s) exceed ${SHOT_MAX}s without declaring a long-take type:`);
  console.log('        ' + overlong.join('; '));
  console.log('        当前档位常规单镜必须 <= ' + SHOT_MAX + 's；一镜到底 / 穿越机 / FPV / 长镜须在 镜头： 字段写明');
  fail++;
} else {
  console.log(`[OK] SHOT-LENGTH every shot is <= ${SHOT_MAX}s, or declares a long-take type`);
}

console.log('');
if (fail === 0) { console.log('PASS - safe to deliver'); process.exit(0); }
console.log('FAIL - DELIVERY BLOCKED.'); process.exit(1);
