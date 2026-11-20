#!/usr/bin/env node
// 零依赖 docx 文本提取：node read-docx.mjs <file.docx> [--json]
import { readFileSync } from "node:fs";
import { inflateRawSync } from "node:zlib";

const path = process.argv[2];
if (!path) { console.error("用法: node read-docx.mjs <file.docx> [--json]"); process.exit(2); }
const asJson = process.argv.includes("--json");
const buf = readFileSync(path);

let eocd = -1;
for (let i = buf.length - 22; i >= Math.max(0, buf.length - 70000); i--) {
  if (buf.readUInt32LE(i) === 0x06054b50) { eocd = i; break; }
}
if (eocd < 0) { console.error("不是有效的 zip/docx"); process.exit(1); }
const entries = buf.readUInt16LE(eocd + 10);
let cd = buf.readUInt32LE(eocd + 16);
const files = new Map();
for (let n = 0; n < entries; n++) {
  if (buf.readUInt32LE(cd) !== 0x02014b50) break;
  const method = buf.readUInt16LE(cd + 10);
  const csize = buf.readUInt32LE(cd + 20);
  const nlen = buf.readUInt16LE(cd + 28);
  const elen = buf.readUInt16LE(cd + 30);
  const clen = buf.readUInt16LE(cd + 32);
  const lo = buf.readUInt32LE(cd + 42);
  const name = buf.toString("utf8", cd + 46, cd + 46 + nlen);
  const lnl = buf.readUInt16LE(lo + 26);
  const lel = buf.readUInt16LE(lo + 28);
  const start = lo + 30 + lnl + lel;
  const raw = buf.subarray(start, start + csize);
  try { files.set(name, method === 0 ? raw : inflateRawSync(raw)); } catch {}
  cd += 46 + nlen + elen + clen;
}

const xml = files.get("word/document.xml");
if (!xml) { console.error("docx 里没有 word/document.xml"); process.exit(1); }
const text = xml.toString("utf8");
const dec = (s) => s.replace(/&lt;/g,"<").replace(/&gt;/g,">").replace(/&quot;/g,'"')
  .replace(/&#x([0-9a-fA-F]+);/g,(_,h)=>String.fromCodePoint(parseInt(h,16)))
  .replace(/&#(\d+);/g,(_,d)=>String.fromCodePoint(parseInt(d,10)))
  .replace(/&amp;/g,"&");

const paras = [];
for (const chunk of text.split("</w:p>")) {
  const ts = [...chunk.matchAll(/<w:t[^>]*>([\s\S]*?)<\/w:t>/g)].map(m => dec(m[1]));
  const st = /<w:pStyle w:val="([^"]+)"/.exec(chunk);
  const t = ts.join("").trim();
  if (t) paras.push({ style: st ? st[1] : "", text: t });
}
if (asJson) console.log(JSON.stringify(paras, null, 2));
else for (const p of paras) console.log((p.style ? "["+p.style+"] " : "") + p.text);
