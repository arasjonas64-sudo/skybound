// Web build: same game, model and map data grouped in a few pack files; pictures and sounds stay separate files.   node tools/pack_web.mjs <outdir>
import fs from 'fs'; import path from 'path';
const out = process.argv[2], man = JSON.parse(fs.readFileSync('assets/manifest.json')), packs = {}, index = {};
fs.rmSync(out, { recursive: true, force: true }); fs.mkdirSync(out + '/assets/packs', { recursive: true });
for (const d of ['css', 'js', 'vendor', 'assets/fonts']) fs.cpSync(d, out + '/' + d, { recursive: true });
for (const f of ['index.html', 'CREDITS.md', 'LICENSE.txt']) fs.copyFileSync(f, out + '/' + f);
for (const f of Object.keys(man).sort()) { if (f.startsWith('fonts/')) continue; if (/\.(webp|jpg|png|mp3|wav)$/.test(f)) { fs.mkdirSync(path.dirname(out + '/assets/' + f), { recursive: true }); fs.copyFileSync('assets/' + f, out + '/assets/' + f); continue; } const p = f.split('/'); let k = p[0] === 'aircraft' ? p[1] : p.length > 2 ? p[0] + '-' + p[1] : p[0]; (packs[k] ||= []).push(f); }
const LIM = 24e6; for (const [k, fl] of Object.entries(packs)) { let n = 0, off = 0, buf = []; const flush = () => { if (buf.length) fs.writeFileSync(`${out}/assets/packs/${k}${n ? '-' + n : ''}.bin`, Buffer.concat(buf)); n++; off = 0; buf = []; };
  for (const f of fl) { const b = fs.readFileSync('assets/' + f); if (off && off + b.length > LIM) flush(); index[f] = [`${k}${n ? '-' + n : ''}`, off, b.length]; buf.push(b); off += b.length; } flush(); }
fs.writeFileSync(out + '/assets/manifest.json', JSON.stringify(man)); fs.writeFileSync(out + '/js/core/packs.js', `// written by tools/pack_web.mjs: file -> [pack, offset, length]
const I = ${JSON.stringify(index)};
const P = new Map();
function pack(name) {
  let p = P.get(name); if (p) return p;
  p = { parts: null, n: 0, wait: [], err: null, done: false }; P.set(name, p);
  const size = Object.values(I).reduce((m, e) => e[0] === name ? Math.max(m, e[1] + e[2]) : m, 0); p.buf = new Uint8Array(size);
  const wake = () => { p.wait = p.wait.filter(w => { if (p.err) { w.no(p.err); return false; } if (p.n >= w.end) { w.ok(); return false; } return true; }); };
  (async () => { const r = await fetch('assets/packs/' + name + '.bin'); if (!r.ok) throw new Error(name + ' HTTP ' + r.status); const rd = r.body.getReader(); for (;;) { const { done, value } = await rd.read(); if (done) break; p.buf.set(value, p.n); p.n += value.length; wake(); } if (p.n < size) throw new Error(name + ' incomplete'); })().catch(e => { p.err = e; P.delete(name); wake(); });
  return p;
}
// The bytes of one file, as soon as its pack has downloaded that far.
export async function packed(path) { const e = I[path]; if (!e) { const r = await fetch('assets/' + path); if (!r.ok) throw new Error(path + ' HTTP ' + r.status); return r; } const p = pack(e[0]), end = e[1] + e[2]; if (p.n < end) await new Promise((ok, no) => p.wait.push({ end, ok, no })); return new Response(p.buf.slice(e[1], end)); }
`);
let l = fs.readFileSync(out + '/js/core/loader.js', 'utf8'); const a = "const r = await fetch('assets/' + path);"; if (!l.includes(a)) throw new Error('loader changed');
l = l.replace(a, 'const r = await packed(path);').replace("import * as THREE from 'three';", "import * as THREE from 'three'; import { packed } from './packs.js';"); fs.writeFileSync(out + '/js/core/loader.js', l);
const all = []; (function w(d) { for (const f of fs.readdirSync(d)) { const p = d + '/' + f; fs.statSync(p).isDirectory() ? w(p) : all.push(p); } })(out); console.log(all.length, 'files'); for (const p of all.filter(p => p.includes('/packs/'))) console.log(path.relative(out, p), (fs.statSync(p).size / 1e6).toFixed(1));
