#!/usr/bin/env node
/**
 * to-script-txt.mjs — docx/剧本文本 → sbd-check.mjs 可读的脚本格式
 *
 * 输入：docx / txt / md
 * 输出：EPISODE N 抬头 + 说话人: 台词 的纯文本
 *
 * 用法：
 *   node to-script-txt.mjs <剧本文件> [--out script.txt] [--ep 1] [--lang en]
 *
 * 识别规则：
 *   - 「第N集」「第N集」「【EPISODE N】」「EPISODE N」→ 集抬头
 *   - 「角色名：台词」「角色名: 台词」→ 对白行
 *   - 「角色名（语气）：台词」→ 去掉语气，保留台词
 *   - 其余（△ 动作行、场景标题）→ 丢弃
 *   - 中英并列时，默认只取英文行（--lang en），或只取中文（--lang zh）
 */
import { readFileSync, writeFileSync, existsSync } from "node:fs";

const argv = process.argv.slice(2);
const input = argv[0];
if (!input) { console.error("用法: node to-script-txt.mjs <剧本文件> [--out <path>] [--ep N] [--lang en|zh]"); process.exit(2); }
const get = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };
const outPath = get("--out", input.replace(/\.[^.]+$/, "") + ".script.txt");
const onlyEp = get("--ep", null);
const lang = get("--lang", "en");

// ---------- 读文件 ----------
let lines = [];
if (input.toLowerCase().endsWith(".docx")) {
  const { inflateRawSync } = await import("node:zlib");
  const buf = readFileSync(input);
  let eocd = -1;
  for (let i = buf.length - 22; i >= Math.max(0, buf.length - 70000); i--) {
    if (buf.readUInt32LE(i) === 0x06054b50) { eocd = i; break; }
  }
  if (eocd < 0) { console.error("不是有效的 docx"); process.exit(1); }
  const entries = buf.readUInt16LE(eocd + 10);
  let cd = buf.readUInt32LE(eocd + 16);
  let xml = null;
  for (let n = 0; n < entries; n++) {
    if (buf.readUInt32LE(cd) !== 0x02014b50) break;
    const method = buf.readUInt16LE(cd + 10);
    const csize = buf.readUInt32LE(cd + 20);
    const nlen = buf.readUInt16LE(cd + 28);
    const elen = buf.readUInt16LE(cd + 30);
    const clen = buf.readUInt16LE(cd + 32);
    const lo = buf.readUInt32LE(cd + 42);
    const name = buf.toString("utf8", cd + 46, cd + 46 + nlen);
    if (name === "word/document.xml") {
      const lnl = buf.readUInt16LE(lo + 26);
      const lel = buf.readUInt16LE(lo + 28);
      const start = lo + 30 + lnl + lel;
      const raw = buf.subarray(start, start + csize);
      xml = method === 0 ? raw : inflateRawSync(raw);
    }
    cd += 46 + nlen + elen + clen;
  }
  if (!xml) { console.error("docx 里没有 document.xml"); process.exit(1); }
  const text = xml.toString("utf8");
  const dec = (s) => s.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"')
    .replace(/&#x([0-9a-fA-F]+);/g, (_, h) => String.fromCodePoint(parseInt(h, 16)))
    .replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(parseInt(d, 10)))
    .replace(/&amp;/g, "&");
  for (const chunk of text.split("</w:p>")) {
    const ts = [...chunk.matchAll(/<w:t[^>]*>([\s\S]*?)<\/w:t>/g)].map(m => dec(m[1]));
    const t = ts.join("").trim();
    if (t) lines.push(t);
  }
} else {
  lines = readFileSync(input, "utf8").split(/\r?\n/).map(s => s.trim()).filter(Boolean);
}

// ---------- 解析 ----------
const CN_NUM = { 一:1, 二:2, 三:3, 四:4, 五:5, 六:6, 七:7, 八:8, 九:9, 十:10 };
function cnToInt(s) {
  if (/^\d+$/.test(s)) return Number(s);
  if (s.length === 1) return CN_NUM[s] ?? null;
  if (s.startsWith("十")) return 10 + (CN_NUM[s[1]] ?? 0);
  if (s.endsWith("十")) return (CN_NUM[s[0]] ?? 0) * 10;
  if (s.includes("十")) {
    const [a, b] = s.split("十");
    return (CN_NUM[a] ?? 0) * 10 + (CN_NUM[b] ?? 0);
  }
  return null;
}

const EP_PATTERNS = [
  /^第\s*(.+?)\s*集\s*$/,
  /^【\s*EPISODE\s*(\d+)\s*】$/i,
  /^EPISODE\s*(\d+)$/i,
];
const DIALOG_RE = /^([A-Z][A-Za-z0-9 .'\-]{0,40}?)\s*(?:（[^）]*）|\([^)]*\))?\s*[：:]\s*(.+)$/;
const isEnglish = (s) => /[A-Za-z]{3,}/.test(s) && !/[\u4e00-\u9fa5]{4,}/.test(s);
const isChinese = (s) => /[\u4e00-\u9fa5]{3,}/.test(s);

let curEp = 0;
const outLines = [];
const stats = { episodes: 0, dialogues: 0, skipped: 0 };

for (const raw of lines) {
  // 集抬头
  let epNum = null;
  for (const re of EP_PATTERNS) {
    const m = re.exec(raw);
    if (m) { epNum = cnToInt(m[1]); break; }
  }
  if (epNum !== null) {
    if (epNum === curEp) continue;   // 同一集的第二个抬头（中文集号 + 【EPISODE N】）跳过
    curEp = epNum;
    stats.episodes++;
    outLines.push("", "EPISODE " + epNum, "");
    continue;
  }
  if (onlyEp && String(curEp) !== String(onlyEp)) continue;

  // 对白
  const dm = DIALOG_RE.exec(raw);
  if (dm) {
    const speaker = dm[1].trim().replace(/\s+/g, " ").toUpperCase();
    let text = dm[2].trim();
    // 去掉中文潜台词括号
    text = text.replace(/（中文潜台词[：:][^）]*）/g, "").trim();
    if (!text) { stats.skipped++; continue; }
    // 语言过滤
    if (lang === "en" && !isEnglish(text)) { continue; }
    if (lang === "zh" && !isChinese(text)) { continue; }
    outLines.push(speaker + ": " + text);
    stats.dialogues++;
    continue;
  }
  stats.skipped++;
}

// 清理连续空行
const finalText = outLines.join("\n").replace(/\n{3,}/g, "\n\n").trim() + "\n";
writeFileSync(outPath, finalText, "utf8");

console.log(JSON.stringify({
  ok: true, input, output: outPath,
  episodes: stats.episodes, dialogues: stats.dialogues,
  skippedLines: stats.skipped, lang, bytes: finalText.length
}, null, 2));
