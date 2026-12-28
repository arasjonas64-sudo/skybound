// Blades of grass around the camera. They stand on a small map (height, colour, where grass grows) that rolls along with the camera.
import * as THREE from 'three';
const S = 160, wrap = v => ((v % S) + S) % S;
const hsh = (a, b) => { const s = Math.sin(a * 12.9898 + b * 78.233) * 43758.5453; return s - Math.floor(s); };
/** one tuft: blades that lean out and taper; seg = joints per blade */
function tuft(blades, seg) {
  const P = [], B = [], I = []; for (let b = 0; b < blades; b++) { const a = hsh(b, 1.7) * 6.283, r = Math.sqrt(hsh(b, 4.1)) * .5, f = hsh(b, 9.3) * 6.283, k = P.length / 3, h = .55 + .45 * hsh(b, 2.9); for (let s = 0; s <= seg; s++) for (const e of s === seg ? [0] : [-1, 1]) { P.push(Math.cos(a) * r, s / seg, Math.sin(a) * r); B.push(f, e, h, hsh(b, 6.1)); } for (let s = 0; s < seg; s++) { const o = k + s * 2; if (s === seg - 1) I.push(o, o + 1, o + 2); else I.push(o, o + 1, o + 2, o + 1, o + 3, o + 2); } }
  return { P, B, I };
}
export class Grass {
  constructor(env) {
    this.env = env; this.group = new THREE.Group(); this.col = new Uint8Array(S * S * 4); this.hgt = new Float32Array(S * S); const t = (d, f, ty) => { const q = new THREE.DataTexture(d, S, S, f, ty); q.wrapS = q.wrapT = THREE.RepeatWrapping; q.minFilter = q.magFilter = THREE.NearestFilter; q.generateMipmaps = false; return q; };
    this.tc = t(this.col, THREE.RGBAFormat, THREE.UnsignedByteType); this.tc.minFilter = this.tc.magFilter = THREE.LinearFilter; this.th = t(this.hgt, THREE.RedFormat, THREE.FloatType); this.rings = []; this.group.visible = false; this.n = 0;
  }
  setQuality(q) {
    const n = q.grass || 0; if (n === this.n) return; this.n = n; for (const m of this.rings) { this.group.remove(m); m.geometry.dispose(); m.material.dispose(); } this.rings = []; if (!n) return;
    for (const [i, [R, cnt, bl, seg, sz, wd]] of [[19, 26000 * n, 15, 2, 1, .0048], [70, 52000 * n, 9, 1, 1.25, .013]].entries()) {
      const g = tuft(bl, seg), G = new THREE.InstancedBufferGeometry(); G.setAttribute('position', new THREE.Float32BufferAttribute(g.P, 3)); G.setAttribute('normal', new THREE.Float32BufferAttribute(new Float32Array(g.P.length).fill(0).map((_, k) => k % 3 === 1 ? 1 : 0), 3)); G.setAttribute('bl', new THREE.Float32BufferAttribute(g.B, 4)); G.setIndex(g.I); const c = Math.round(cnt), A = new Float32Array(c * 4); for (let k = 0; k < c; k++) { A[k * 4] = (k * .7548776662) % 1; A[k * 4 + 1] = (k * .5698402909) % 1; A[k * 4 + 2] = hsh(k, 3.7); A[k * 4 + 3] = hsh(k, 8.9); } G.setAttribute('ia', new THREE.InstancedBufferAttribute(A, 4)); G.instanceCount = c;
      const m = this.env.apply(new THREE.MeshStandardMaterial({ roughness: .78, side: THREE.DoubleSide }), { key: 'grass3d', shade: true, uniforms: { uGc: { value: this.tc }, uGh: { value: this.th }, uR: { value: R }, uIn: { value: i ? 16 : 0 }, uSz: { value: sz }, uWd: { value: wd } },
        vhead: 'attribute vec4 bl; attribute vec4 ia; uniform sampler2D uGc; uniform highp sampler2D uGh; uniform float uR,uIn,uSz,uWd,uTime; uniform vec2 uWindV; varying vec3 vCo; varying float vH;',
        vbegin: /* glsl */`vec2 cam=uCamPos.xz+uOrigin.xz; vec2 w=cam+mod(ia.xy*2.0*uR-cam,2.0*uR)-uR; float d=length(w-cam); vec4 gc=textureLod(uGc,w/${S}.0,0.0); vec2 gp=w-0.5; ivec2 g0=ivec2(floor(gp)); vec2 gf=fract(gp); ivec2 M=ivec2(${S}); 
          #define GH(o) texelFetch(uGh,((g0+o)%M+M)%M,0).r
          float gy=mix(mix(GH(ivec2(0,0)),GH(ivec2(1,0)),gf.x),mix(GH(ivec2(0,1)),GH(ivec2(1,1)),gf.x),gf.y);
          float sc=smoothstep(uR,uR*0.72,d)*smoothstep(uIn*0.7,uIn+0.01,d+0.01)*step(ia.z*0.9+0.08,gc.a); float hh=(0.075+0.10*ia.w)*bl.z*uSz*(0.75+0.5*gc.a)*sc; float y=position.y; float an=bl.x+ia.z*40.0; vec2 dir=vec2(cos(an),sin(an)); vec2 sd=vec2(-dir.y,dir.x);
          float ln=(0.25+0.75*bl.w)*hh; vec2 ro=vec2(position.x*cos(ia.w*9.0)-position.z*sin(ia.w*9.0),position.x*sin(ia.w*9.0)+position.z*cos(ia.w*9.0)); vec2 bs=ro*(uSz>1.2?0.75:0.26); 
          float gu=sin(uTime*2.1+w.x*0.35+w.y*0.21)+0.5*sin(uTime*5.3+w.x*1.1-w.y*0.9+bl.x); vec2 q=bs+dir*ln*y*y+uWindV*0.006*y*y*hh*8.0*(1.0+0.5*gu)+sd*bl.y*uWd*(0.7+0.6*ia.z)*(1.0-y*0.75)*sc*(1.0+d*0.022);
          transformed=vec3(w.x-uOrigin.x+q.x,gy+y*hh,w.y-uOrigin.z+q.y); if(sc<0.12) transformed=vec3(0.0,-1e5,0.0); vH=y; vCo=gc.rgb*gc.rgb*(0.66+0.5*bl.w*ia.w+0.35*ia.z)*mix(vec3(1.0),vec3(1.35,1.08,0.72),step(0.90,fract(bl.w*7.0+ia.z*3.0)));`,
        fhead: 'varying vec3 vCo; varying float vH;', fmap: 'diffuseColor.rgb=vCo*mix(0.60,1.45,vH); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(0.78,0.81,0.86),uSnow*smoothstep(0.1,0.7,vH)); diffuseColor.rgb*=1.0-0.35*uWet;', fnormal: 'normal=normalize((viewMatrix*vec4(0.0,1.0,0.0,0.0)).xyz);' });
      const me = new THREE.Mesh(G, m); me.frustumCulled = false; me.receiveShadow = true; this.rings.push(me); this.group.add(me);
    }
  }
  /** f(x, z, out) fills out = [height, r, g, b (0-1, linear), how much grass] */
  update(p, agl, f, key) {
    this.group.visible = this.n > 0 && agl < 42; if (!this.group.visible) { return; } const H = S / 2, ci = Math.floor(p.x), cj = Math.floor(p.z), fresh = this.key !== key || this.ci === undefined || Math.abs(ci - this.ci) >= S || Math.abs(cj - this.cj) >= S; let ch = false; const o = this.o ||= [0, 0, 0, 0, 0];
    const put = (i, j) => { f(i + .5, j + .5, o); const k = wrap(j) * S + wrap(i); this.hgt[k] = o[0]; for (let c = 0; c < 3; c++) this.col[k * 4 + c] = Math.min(255, Math.sqrt(o[c + 1]) * 255); this.col[k * 4 + 3] = o[4] * 255; };
    if (fresh) { for (let j = cj - H; j < cj + H; j++) for (let i = ci - H; i < ci + H; i++) put(i, j); this.ci = ci; this.cj = cj; this.key = key; ch = true; }
    else { while (this.ci !== ci) { const s = Math.sign(ci - this.ci), i = s > 0 ? this.ci + H : this.ci - H - 1; this.ci += s; for (let j = this.cj - H; j < this.cj + H; j++) put(i, j); ch = true; } while (this.cj !== cj) { const s = Math.sign(cj - this.cj), j = s > 0 ? this.cj + H : this.cj - H - 1; this.cj += s; for (let i = this.ci - H; i < this.ci + H; i++) put(i, j); ch = true; } }
    if (ch) this.tc.needsUpdate = this.th.needsUpdate = true;
  }
}
