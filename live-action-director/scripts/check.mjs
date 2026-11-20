#!/usr/bin/env node
// Unified validation entry point for the DSH skill `live-action-director`.
//
// It always runs the mode-aware prompt validator (scripts/validate_prompt.py)
// and, when the deliverable is a realistic short-drama storyboard draft, the
// storyboard gate (scripts/sbd-check.mjs) as well. Both child exit codes are
// aggregated into one verdict so a caller never has to remember which validator
// applies to which mode.
//
// Usage:
//   node scripts/check.mjs --mode <mode> --duration <seconds> --prompt-file <file>
//        [--script <script.txt> --episode N] [--draft <file>]
//
// The storyboard gate runs when --script and --draft are both given, or when
// --prompt-file is itself a 镜号NN draft and --script is supplied.
//
// Exit codes:
//   0  every check passed
//   1  at least one check failed (the failing check is named; its own report is above)
//   2  usage problem: bad or missing arguments, missing file, or no Python interpreter
//
// The children are spawned with stdio 'inherit' on purpose: some sandboxes reject
// piped stdio (EPERM on named pipes), and inheriting also preserves the UTF-8
// report the validators force onto their own streams.

import { spawnSync } from 'node:child_process';
import os from 'node:os';
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const SKILL_ROOT = resolve(HERE, '..');
const PROMPT_VALIDATOR = join(HERE, 'validate_prompt.py');
const STORYBOARD_GATE = join(HERE, 'sbd-check.mjs');

const USAGE = `usage: node scripts/check.mjs --mode <mode> --duration <seconds> --prompt-file <file>
                             [--script <script.txt> --episode N] [--draft <file>]
                             [--source-duration S] [--resolution R] [--image-count N]
                             [--video-durations A,B] [--audio-durations A,B] [--fps F]
                             [--lang L] [--json]

  --mode        Seedance route/mode (standard, ultra_long, extension, smart_edit,
                advanced_edit, viewpoint, bgm, creative_transfer, green_screen,
                rough_white_model, fine_white_model, seamless_transition, storyboard)
  --duration    output duration in seconds (for extension: the added duration)
  --prompt-file UTF-8 file holding the finished prompt (required)
  --script      episode script .txt; enables the storyboard gate
  --episode     episode number inside --script (default 1)
  --draft       storyboard draft .md; defaults to --prompt-file when it contains 镜号NN
  --source-duration  source-video seconds; REQUIRED to check the extension ≤60s final limit
  --resolution  requested output resolution; 1080p here is an error, not a warning
  --image-count / --video-durations / --audio-durations / --fps / --lang
                forwarded to validate_prompt.py when asset metadata is not in the prompt
  --json        forward JSON output from validate_prompt.py

Every flag above is passed straight through to validate_prompt.py. Dropping them used to
make this entry point report ALL CHECKS PASSED for a prompt the validator itself rejects.

Runs scripts/validate_prompt.py always, and scripts/sbd-check.mjs for a 镜号NN draft.
Set LIVE_ACTION_PYTHON (or the legacy SEEDANCE_PYTHON) to choose the interpreter (default: python3, then python).`;

// Flags this wrapper forwards to validate_prompt.py. Anything not listed here is a
// usage error rather than a silent no-op: a dropped --resolution once turned the
// validator's "FAIL - 1 errors" into "ALL CHECKS PASSED" at this layer.
const FORWARD_VALUE_FLAGS = [
  'source-duration', 'resolution', 'image-count',
  'video-durations', 'audio-durations', 'fps', 'lang',
];
const FORWARD_BOOL_FLAGS = ['json'];
const OWN_VALUE_FLAGS = ['mode', 'duration', 'prompt-file', 'script', 'draft', 'episode'];
const OWN_BOOL_FLAGS = ['help'];
const KNOWN_FLAGS = new Set(
  [...FORWARD_VALUE_FLAGS, ...FORWARD_BOOL_FLAGS, ...OWN_VALUE_FLAGS, ...OWN_BOOL_FLAGS]
    .map((name) => `--${name}`)
);

const argv = process.argv.slice(2);

function usageError(message) {
  console.error(`[check] ERROR: ${message}`);
  console.error(USAGE);
  process.exit(2);
}

function option(name) {
  const index = argv.indexOf(`--${name}`);
  if (index !== -1) {
    const value = argv[index + 1];
    if (value === undefined || value.startsWith('--')) usageError(`--${name} needs a value`);
    return value;
  }
  const prefixed = argv.find((value) => value.startsWith(`--${name}=`));
  return prefixed === undefined ? undefined : prefixed.slice(name.length + 3);
}

// Reject anything we do not understand instead of ignoring it. Silently dropping an
// argument is how a hard-limit check goes missing while the wrapper still reports success.
const consumed = new Set();
for (let i = 0; i < argv.length; i += 1) {
  const token = argv[i];
  if (!token.startsWith('--')) continue;
  const name = token.includes('=') ? token.slice(0, token.indexOf('=')) : token;
  if (!KNOWN_FLAGS.has(name)) {
    usageError(
      `unknown option ${name}; refusing to ignore it because a dropped flag can hide a real failure. ` +
      'Known flags are listed in --help.'
    );
  }
  consumed.add(name);
}

if (argv.includes('-h') || argv.includes('--help')) {
  console.log(USAGE);
  process.exit(0);
}

const mode = option('mode');
const duration = option('duration');
const promptFile = option('prompt-file');
const scriptFile = option('script');
const draftOption = option('draft');
const episodeOption = option('episode');

if (!mode || !duration || !promptFile) {
  usageError('--mode, --duration and --prompt-file are all required');
}
if (!Number.isFinite(Number(duration)) || Number(duration) <= 0) {
  usageError(`--duration must be a positive number of seconds (got '${duration}')`);
}
if (!existsSync(promptFile)) usageError(`--prompt-file not found: ${promptFile}`);
if (!existsSync(PROMPT_VALIDATOR)) usageError(`missing validator: ${PROMPT_VALIDATOR}`);

const episode = episodeOption === undefined ? '1' : episodeOption;
if (!/^\d+$/.test(episode)) usageError(`--episode must be a number (got '${episode}')`);

function hasCommand(command) {
  const probe = spawnSync(command, ['--version'], { stdio: 'ignore' });
  return !probe.error && probe.status === 0;
}

function findPython() {
  // 1) 显式环境变量
  // 2) DSH 自带运行时：优先 os.homedir()，环境变量可能被沙箱清空
  // 3) PATH 上的 python3/python
  let home = process.env.USERPROFILE || process.env.HOME || '';
  if (!home) {
    try { home = os.homedir(); } catch { home = ''; }
  }
  const candidates = [
    process.env.LIVE_ACTION_PYTHON,
    process.env.SEEDANCE_PYTHON,  // legacy alias, kept for compatibility
    home && home + '\\.dsh\\dsh-runtimes\\dsh-primary-runtime\\dependencies\\python\\python.exe',
    home && home + '/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/python.exe',
    'python3',
    'python',
  ].filter(Boolean);
  for (const candidate of candidates) {
    if (candidate.endsWith('.exe') ? existsSync(candidate) : hasCommand(candidate)) return candidate;
  }
  return null;
}

// A 镜号NN file is a storyboard draft: the storyboard gate is the check that applies.
let promptIsDraft = false;
try {
  promptIsDraft = /镜号\s*\d/.test(readFileSync(promptFile, 'utf8'));
} catch (error) {
  usageError(`--prompt-file is unreadable: ${error.message}`);
}

let draftFile = draftOption;
if (scriptFile && !draftFile && promptIsDraft) draftFile = promptFile;
if (scriptFile && !existsSync(scriptFile)) usageError(`--script not found: ${scriptFile}`);
if (draftFile && !existsSync(draftFile)) usageError(`--draft not found: ${draftFile}`);
if (draftFile && !scriptFile) usageError('--draft needs --script to scope the episode');
if (scriptFile && !draftFile) {
  usageError(
    `--script needs --draft, or a --prompt-file draft containing 镜号NN (${promptFile} has none)`
  );
}
if (!scriptFile && promptIsDraft) {
  usageError('--prompt-file contains 镜号NN, so the storyboard gate applies; add --script <script.txt>');
}

const python = findPython();
if (!python) {
  usageError('no Python interpreter found (tried python3, python); install Python 3 or set LIVE_ACTION_PYTHON');
}
const runStoryboard = Boolean(scriptFile && draftFile);
if (runStoryboard && !existsSync(STORYBOARD_GATE)) usageError(`missing storyboard gate: ${STORYBOARD_GATE}`);

// Hard-limit inputs the prompt text cannot carry. Forwarding these is what lets the
// wrapper enforce the extension ≤60s rule and the 480p/720p resolution rule at all.
const forwardedValueArgs = [];
for (const name of FORWARD_VALUE_FLAGS) {
  const value = option(name);
  if (value !== undefined) forwardedValueArgs.push(`--${name}`, value);
}
if (forwardedValueArgs.length > 0) {
  console.log(`[check] forwarding to validate_prompt.py: ${forwardedValueArgs.join(' ')}`);
}

const steps = [
  {
    name: 'validate_prompt.py',
    command: python,
    args: [
      PROMPT_VALIDATOR, '--mode', mode, '--duration', duration, '--prompt-file', promptFile,
      ...forwardedValueArgs,
      ...(argv.includes('--json') ? ['--json'] : []),
    ],
    required: true,
  },
];
if (runStoryboard) {
  steps.push({
    name: 'sbd-check.mjs',
    command: process.execPath,
    args: [STORYBOARD_GATE, scriptFile, '--episode', episode, '--draft', draftFile],
    required: true,
  });
}

console.log(`[check] skill ${SKILL_ROOT}`);
console.log(`[check] python ${python}`);
if (!runStoryboard) {
  console.log('[check] sbd-check.mjs SKIPPED (pass --script + --draft, or a 镜号NN --prompt-file, to enable)');
}

const failures = [];
let fatal = null;
let warningTotal = 0;

for (const [index, step] of steps.entries()) {
  console.log(`[check] ${index + 1}/${steps.length} ${step.name}`);
  // Captured rather than inherited so the child's own summary line can be read: "PASS"
  // means zero errors, and warnings (an undirected timeline gap, a bare ambiguous camera
  // term) still need to be visible in this wrapper's verdict instead of being flattened
  // into a bare "ALL CHECKS PASSED".
  const result = spawnSync(step.command, step.args, { encoding: 'utf8' });
  if (result.error) {
    fatal = `${step.name} could not start: ${result.error.message}`;
    break;
  }
  const stdout = result.stdout || '';
  const stderr = result.stderr || '';
  if (stdout) process.stdout.write(stdout.endsWith('\n') ? stdout : `${stdout}\n`);
  // The tally line is machine-readable; everything else on stderr is a real diagnostic.
  for (const line of stderr.split(/\r?\n/)) {
    if (!line) continue;
    const tally = /^\[validate-prompt-summary\]\s+errors=(\d+)\s+warnings=(\d+)/.exec(line);
    if (tally) {
      warningTotal += Number(tally[2]);
      continue;
    }
    process.stderr.write(`${line}\n`);
  }
  const code = result.status === null ? 1 : result.status;
  console.log(`[check] ${step.name} exit ${code} — ${code === 0 ? 'PASS' : 'FAIL'}`);
  if (code !== 0) failures.push({ name: step.name, code });
}

if (fatal) {
  console.error(`[check] ERROR: ${fatal}`);
  console.error(USAGE);
  process.exit(2);
}

if (failures.length) {
  const named = failures.map(({ name, code }) => `${name} (exit ${code})`).join(', ');
  console.error(`CHECKS FAILED: ${named}`);
  // Both children exit 2 for an argument problem of their own (an unknown --mode,
  // an --episode missing from the script); that is a usage error, not a verdict.
  const usage = failures.find(({ code }) => code === 2);
  if (usage) {
    console.error(`[check] ERROR: ${usage.name} rejected its arguments; see the report above`);
    console.error(USAGE);
    process.exit(2);
  }
  process.exit(1);
}

if (warningTotal > 0) {
  console.log(
    `ALL CHECKS PASSED WITH ${warningTotal} WARNING${warningTotal === 1 ? '' : 'S'} ` +
    `(${steps.length} check${steps.length === 1 ? '' : 's'}) — read the report above; warnings do not block but they are not passes`
  );
  process.exit(0);
}
console.log(`ALL CHECKS PASSED (${steps.length} check${steps.length === 1 ? '' : 's'})`);
process.exit(0);
