// Real byte-accurate progress: every file's size is listed in assets/manifest.json, and progress is bytes received
// plus weighted "build" steps that report as they actually finish.
import * as THREE from 'three';
export class Loader {
  constructor(manifest) { this.man = manifest; this.total = 0; this.got = 0; this.label = ''; this.cb = null; this.cache = new Map(); }
  begin(files, buildWeight = 0) { this.total = files.reduce((s, f) => s + (this.cache.has(f) ? 0 : (this.man[f] || 1000)), 0) + buildWeight; this.got = 0; this.emit(); }
  emit() { this.cb && this.cb(Math.min(1, this.got / Math.max(1, this.total)), this.label, this.got, this.total); }
  step(label, weight) { this.label = label; this.got += weight; this.emit(); return new Promise(r => setTimeout(r, 0)); }
  async bytes(path) {
    if (this.cache.has(path)) return this.cache.get(path);
    const p = (async () => {
      let err;
      for (let k = 0; k < 3; k++) {
        try {
          const r = await fetch('assets/' + path); if (!r.ok) throw new Error(path + ' HTTP ' + r.status);
          const exp = this.man[path] || 1000; let n = 0; const parts = [];
          if (r.body && r.body.getReader) {
            const rd = r.body.getReader();
            for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); const add = Math.min(value.length, exp - n); n += value.length; if (add > 0) { this.got += add; this.label = path; this.emit(); } }
          } else { parts.push(new Uint8Array(await r.arrayBuffer())); this.got += exp; this.emit(); }
          let len = 0; parts.forEach(q => len += q.length); const out = new Uint8Array(len); let o = 0; parts.forEach(q => { out.set(q, o); o += q.length; });
          return out;
        } catch (e) { err = e; await new Promise(r => setTimeout(r, 400 * (k + 1))); }
      }
      throw err;
    })();
    this.cache.set(path, p); return p;
  }
  async json(path) { return JSON.parse(new TextDecoder().decode(await this.bytes(path))); }
  async buffer(path) { return (await this.bytes(path)).buffer; }
  free(prefix) { for (const k of [...this.cache.keys()]) if (k.startsWith(prefix)) this.cache.delete(k); }
  async bitmap(path, opt = {}) {
    const type = path.endsWith('.png') ? 'image/png' : path.endsWith('.webp') ? 'image/webp' : 'image/jpeg';
    const o = { imageOrientation: opt.flipY === false ? 'none' : 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' };
    let b = await createImageBitmap(new Blob([await this.bytes(path)], { type }), o);
    if (opt.max && b.width > opt.max) { const s = opt.max / b.width; const c = await createImageBitmap(b, { resizeWidth: opt.max, resizeHeight: Math.max(1, Math.round(b.height * s)), resizeQuality: 'high' }); b.close(); b = c; }
    return b;
  }
  async texture(path, opt = {}) {
    const t = new THREE.Texture(await this.bitmap(path, opt)); t.flipY = false; // bitmap already flipped
    t.colorSpace = opt.linear ? THREE.NoColorSpace : THREE.SRGBColorSpace; t.anisotropy = opt.aniso ?? 8;
    if (opt.repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
    if (opt.mips === false) { t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; }
    t.needsUpdate = true; return t;
  }
}
