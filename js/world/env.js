// Shared environment state: sun, sky colours, haze, wetness, snow, clouds. Every world material is patched to use it.
import * as THREE from 'three';
import { clamp, lerp, smooth, D2R } from '../core/geo.js';
const C = h => new THREE.Color(h);
// sun elevation -> [zenith, horizon, sun colour, sun intensity, ambient]
const KEYS = [
  [-18, 0x070d22, 0x18243f, 0xa9bcff, 0.3, 0.16], [-9, 0x0a1430, 0x223252, 0xa9bcff, 0.26, 0.2], [-4, 0x122855, 0x8a5a58, 0xff8a5a, 0.03, 0.3], [0, 0x24457f, 0xd88a5c, 0xff7a3c, 0.6, 0.42],
  [5, 0x2f62a8, 0xe0b48c, 0xffb070, 2.0, 0.68], [12, 0x3a6db2, 0xc2cfd8, 0xffd9ae, 3.1, 0.85], [28, 0x356cb4, 0xafcae0, 0xfff0dc, 3.9, 1.0], [70, 0x2d64ae, 0xa6c6e2, 0xfff8ee, 4.3, 1.1]];
export const SKY_GLSL = /* glsl */`
uniform vec3 uSunDir,uSunCol,uZenith,uHorizon,uGroundCol; uniform float uHaze,uOvercast,uFlash,uSunVis;
vec3 skyColor(vec3 d){
  float y=max(d.y,0.0); float g=pow(1.0-y,mix(4.2,2.0,uHaze));
  vec3 c=mix(uZenith,uHorizon,g);
  float s=max(dot(d,uSunDir),0.0);
  float warm=smoothstep(0.35,-0.05,uSunDir.y);
  c+=uSunCol*uSunVis*(pow(s,6.0)*0.035*(1.0+warm*1.6)+pow(s,64.0)*0.16+pow(s,900.0)*0.6)*(1.0-uOvercast*0.9);
  return c+uFlash*vec3(0.55,0.6,0.8);
}`;
export const FOG_GLSL = /* glsl */`
uniform float uFogB,uFogH,uMistB,uMistTop,uCamY; uniform vec3 uCamPos;
float fogOD(float y0,float y1,float d){
  float dy=y1-y0; float a=exp(-max(y0,0.0)/uFogH), b=exp(-max(y1,0.0)/uFogH);
  float od=uFogB*d*(abs(dy)<1.0?a:uFogH*(a-b)/dy);
  // ground mist slab
  float lo=min(y0,y1),hi=max(y0,y1); float f=hi-lo<0.5?step(lo,uMistTop):clamp((uMistTop-lo)/(hi-lo),0.0,1.0);
  return max(od,0.0)+uMistB*d*f;
}
vec3 applyHaze(vec3 col,vec3 wp){ // wp: camera-relative world vector
  float d=length(wp); vec3 v=wp/max(d,1e-3); float f=1.0-exp(-fogOD(uCamY,uCamY+wp.y,d));
  vec3 fc=skyColor(normalize(vec3(v.x,max(v.y,0.0)*0.6+0.015,v.z)));
  return mix(col,fc,f);
}`;
export const CLOUD_SHADE_GLSL = /* glsl */`
uniform highp sampler3D uNoise; uniform vec4 uCloud; uniform vec4 uCloud2; uniform vec2 uCloudOff; // uCloud: base,top,cover,density
float cloudCov(vec2 xz){ vec2 q=(xz+uCloudOff); 
  float a=textureLod(uNoise,vec3(q/21000.0,0.37),0.0).r, b=textureLod(uNoise,vec3(q/6100.0,0.71),0.0).g; 
  float n=a*0.62+b*0.38; float th=mix(0.80,0.18,uCloud.z); return smoothstep(th,th+mix(0.16,0.34,uCloud.z),n); }
float cloudShadow(vec3 wp){ if(uCloud.w<0.01||uSunDir.y<0.03) return 1.0; float t=(uCloud.x+300.0-wp.y)/uSunDir.y; if(t<0.0) return 1.0; vec2 q=wp.xz+uSunDir.xz*t; return 1.0-0.72*cloudCov(q)*min(uCloud.w,1.0)*(1.0-uOvercast*0.5); }`;
export class Env {
  constructor() {
    const v = (x) => ({ value: x });
    this.u = { uSunDir: v(new THREE.Vector3(0, 1, 0)), uSunCol: v(C(0xffffff)), uZenith: v(C(0)), uHorizon: v(C(0)), uGroundCol: v(C(0x445544)), uHaze: v(0), uOvercast: v(0), uFlash: v(0), uSunVis: v(1),
      uFogB: v(1e-5), uFogH: v(1400), uMistB: v(0), uMistTop: v(300), uCamY: v(0), uCamPos: v(new THREE.Vector3()), uTime: v(0), uWet: v(0), uSnow: v(0), uSnowY: v(1e5), uNight: v(0), uRain: v(0), uWindV: v(new THREE.Vector2(3, 1)),
      uNoise: v(null), uCloud: v(new THREE.Vector4(1200, 2600, .4, 1)), uCloud2: v(new THREE.Vector4(0, 0, 0, 0)), uCloudOff: v(new THREE.Vector2()), uOrigin: v(new THREE.Vector3()) };
    this.sunLight = new THREE.DirectionalLight(0xffffff, 3); this.hemi = new THREE.HemisphereLight(0xffffff, 0x556655, .4); this.hour = 14; this.sunEl = 40; this.sunAz = 220; this.day = 150;
    this.w = { cover: .3, dark: 0, vis: 40000, mist: 0 };
  }
  /** wrap a built-in material: haze + optional extra shader code */
  apply(mat, o = {}) {
    const E = this; const key = (o.key || '') + (o.shade ? 's' : '');
    mat.onBeforeCompile = s => {
      Object.assign(s.uniforms, E.u, o.uniforms || {});
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vRel; varying vec3 vWp; uniform vec3 uCamPos,uOrigin;' + (o.vhead || ''))
        .replace('#include <project_vertex>', '#include <project_vertex>\n{ vec4 w_=vec4(transformed,1.0);\n#ifdef USE_INSTANCING\n w_=instanceMatrix*w_;\n#endif\n w_=modelMatrix*w_; vRel=w_.xyz-uCamPos; vWp=w_.xyz+uOrigin; }' + (o.vmain || ''));
      if (o.vbegin) s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n' + o.vbegin);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vRel; varying vec3 vWp; uniform float uTime,uWet,uSnow,uSnowY,uNight,uRain; uniform vec2 uWindV; float sn0_(){ return uSnow; }\n#define uSnow max(sn0_(),0.95*smoothstep(uSnowY-170.0,uSnowY+260.0,vWp.y))\n' + SKY_GLSL + FOG_GLSL + CLOUD_SHADE_GLSL + (o.fhead || ''))
        .replace('#include <opaque_fragment>', (o.fout || '') + '\n#include <opaque_fragment>\n gl_FragColor.rgb=applyHaze(gl_FragColor.rgb,vRel);');
      if (o.fmap) s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', o.fmap);
      if (o.frough) s.fragmentShader = s.fragmentShader.replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\n' + o.frough);
      if (o.fnormal) s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + o.fnormal);
      if (o.femis) s.fragmentShader = s.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' + o.femis);
      if (o.shade) s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_begin>', 'float cs_=cloudShadow(vWp);\n#include <lights_fragment_begin>\n reflectedLight.directDiffuse*=cs_; reflectedLight.directSpecular*=cs_;');
    };
    mat.customProgramCacheKey = () => 'env' + key; return mat;
  }
  setTime(hour, day = this.day, lat = 54) { // solar position
    this.hour = hour; const dec = -23.44 * Math.cos(2 * Math.PI * (day + 10) / 365) * D2R, H = (hour - 13.3) * 15 * D2R, la = lat * D2R;
    const el = Math.asin(Math.sin(la) * Math.sin(dec) + Math.cos(la) * Math.cos(dec) * Math.cos(H));
    const az = Math.atan2(-Math.cos(dec) * Math.sin(H), Math.sin(dec) * Math.cos(la) - Math.cos(dec) * Math.sin(la) * Math.cos(H));
    this.sunEl = el / D2R; this.sunAz = az;
  }
  update(dt, w) { // w: blended weather
    const u = this.u; u.uTime.value = (u.uTime.value + dt) % 3600; const e = this.sunEl; let i = 0; while (i < KEYS.length - 2 && e > KEYS[i + 1][0]) i++;
    const a = KEYS[i], b = KEYS[i + 1], t = clamp((e - a[0]) / (b[0] - a[0]), 0, 1); const mix = k => C(a[k]).lerp(C(b[k]), t);
    let zen = mix(1), hor = mix(2), sc = mix(3), si = lerp(a[4], b[4], t), amb = lerp(a[5], b[5], t);
    const oc = smooth(.62, .97, w.cover) * Math.min(1, w.dens + .1), dark = w.dark; const lum = amb; u.uOvercast.value = oc; this.oc = oc;
    const grey = C(0xaab4be).multiplyScalar(lum * 1.22 * (1 - dark * .6)); const greyZ = C(0x7f8b98).multiplyScalar(lum * 1.02 * (1 - dark * .6));
    if (e < 2) { const n = smooth(4, -6, e); grey.lerp(C(0x141b2b), n); greyZ.lerp(C(0x0c1220), n); }
    zen.lerp(greyZ, oc * .95); hor.lerp(grey, oc * .92); const hz = smooth(30000, 3000, w.vis) * .85; hor.lerp(grey, hz * (e > 2 ? .6 : .3)); zen.lerp(hor, hz * .7);
    this.moon = e < -5; const el = this.moon ? 38 * D2R : Math.max(e, -1.5) * D2R, az = this.moon ? this.sunAz + Math.PI : this.sunAz;
    u.uSunDir.value.set(Math.cos(el) * Math.sin(az), Math.sin(el), -Math.cos(el) * Math.cos(az)).normalize();
    this.direct = si * (1 - oc * .8) * (this.moon ? 4.5 : 1) * (1 - hz * .5); u.uSunCol.value.copy(sc).multiplyScalar(this.moon ? .5 : Math.max(si, .4)); u.uSunVis.value = this.moon ? .12 : smooth(-3, 1, e);
    u.uZenith.value.copy(zen); u.uHorizon.value.copy(hor); u.uHaze.value = hz; u.uNight.value = clamp(smooth(3, -5, e) + dark * oc * .35, 0, 1); this.night = u.uNight.value;
    u.uFogB.value = 3.0 / Math.max(w.vis, 60) * lerp(1, .035, clamp(w.mist * 1.5, 0, 1)); u.uFogH.value = lerp(1500, 700, clamp(w.mist, 0, 1)) * (oc > .5 ? 1.6 : 1); u.uMistB.value = w.mist * 3.0 / Math.max(w.vis, 60) * .8; u.uMistTop.value = w.mistTop || 260;
    u.uWet.value = w.wet; u.uSnow.value = w.snowCover; u.uRain.value = w.rain;
    this.sunLight.color.copy(sc); this.sunLight.intensity = this.direct; this.hemi.color.copy(zen).lerp(hor, .55); { const c = this.hemi.color, l = c.r * .3 + c.g * .55 + c.b * .15; c.lerp(C(0).setRGB(l * 1.03, l, l * .96), .74); } const m = Math.max(this.hemi.color.r, this.hemi.color.g, this.hemi.color.b, .001); 
    this.hemi.intensity = .74 + oc * .45 * (1 - dark * .5) + this.night * (4.2 + 2.4 * oc) * smooth(2, -9, e) + u.uFlash.value * 1.5; this.hemi.groundColor.copy(hor).multiply(C(0x59634a)); this.ambient = amb;
    u.uGroundCol.value.copy(hor).multiply(C(0x7a8370)).multiplyScalar(.6);
  }
}
/** tiling Perlin-Worley 3D noise used by clouds */
export function makeNoise3D(N = 64) {
  const d = new Uint8Array(N * N * N * 4); let seed = 1337; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const worley = (cells) => { const P = new Float32Array(cells ** 3 * 3).map(rnd); const out = new Float32Array(N ** 3);
    for (let z = 0, i = 0; z < N; z++) for (let y = 0; y < N; y++) for (let x = 0; x < N; x++, i++) { const fx = x / N * cells, fy = y / N * cells, fz = z / N * cells, ix = fx | 0, iy = fy | 0, iz = fz | 0; let m = 9;
      for (let c = -1; c < 2; c++) for (let b = -1; b < 2; b++) for (let a = -1; a < 2; a++) { const px = (ix + a + cells) % cells, py = (iy + b + cells) % cells, pz = (iz + c + cells) % cells, k = (pz * cells * cells + py * cells + px) * 3; const dx = ix + a + P[k] - fx, dy = iy + b + P[k + 1] - fy, dz = iz + c + P[k + 2] - fz, q = dx * dx + dy * dy + dz * dz; if (q < m) m = q; }
      out[i] = 1 - Math.min(1, Math.sqrt(m)); } return out; };
  const value = (cells) => { const P = new Float32Array(cells ** 3).map(rnd); const out = new Float32Array(N ** 3); const s = t => t * t * (3 - 2 * t), g = (x, y, z) => P[((z % cells) * cells + (y % cells)) * cells + (x % cells)];
    for (let z = 0, i = 0; z < N; z++) for (let y = 0; y < N; y++) for (let x = 0; x < N; x++, i++) { const fx = x / N * cells, fy = y / N * cells, fz = z / N * cells, ix = fx | 0, iy = fy | 0, iz = fz | 0, a = s(fx - ix), b = s(fy - iy), c = s(fz - iz); const l = (p, q, t) => p + (q - p) * t;
      out[i] = l(l(l(g(ix, iy, iz), g(ix + 1, iy, iz), a), l(g(ix, iy + 1, iz), g(ix + 1, iy + 1, iz), a), b), l(l(g(ix, iy, iz + 1), g(ix + 1, iy, iz + 1), a), l(g(ix, iy + 1, iz + 1), g(ix + 1, iy + 1, iz + 1), a), b), c); } return out; };
  const v1 = value(4), v2 = value(8), v3 = value(16), w1 = worley(4), w2 = worley(8), w3 = worley(16);
  for (let i = 0; i < N ** 3; i++) { const pf = v1[i] * .55 + v2[i] * .3 + v3[i] * .15, wf = w1[i] * .6 + w2[i] * .28 + w3[i] * .12;
    d[i * 4] = 255 * clamp((pf - .22) * 1.75, 0, 1); d[i * 4 + 1] = 255 * clamp((w1[i] * .45 + v2[i] * .55 - .2) * 1.6, 0, 1); d[i * 4 + 2] = 255 * clamp((wf * .75 + pf * .45 - .25) * 1.35, 0, 1); d[i * 4 + 3] = 255 * clamp(w2[i] * .6 + w3[i] * .4, 0, 1); }
  const t = new THREE.Data3DTexture(d, N, N, N); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.minFilter = THREE.LinearFilter; t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping; t.needsUpdate = true; return t;
}
