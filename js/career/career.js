// Saved state: money, aircraft you own, statistics and settings.
import { SPECS } from '../aircraft/specs.js'; import { AIRPORTS } from '../core/geo.js';
const KEY = 'skybound.save.v1', SKEY = 'skybound.settings.v1';
const store = { get(k) { try { return localStorage.getItem(k); } catch { return this.m?.[k] ?? null; } }, set(k, v) { try { localStorage.setItem(k, v); return true; } catch { (this.m ||= {})[k] = v; return false; } }, del(k) { try { localStorage.removeItem(k); } catch { } if (this.m) delete this.m[k]; } };
export const DEFAULTS = { quality: 'high', scale: 1, autoRes: true, master: .8, engine: .8, ambience: .7, voice: 1, warn: .7, mouse: 1, invert: false, fov: 1, shake: .6, headMove: 1, assist: true, guide: true, hints: true, callouts: true, fps: false, traffic: 1, fastDay: true, turb: 2, fail: 1, res: 'auto', mode: 'pass', admin: false, keys: {}, dep: 'EYVI', arr: 'EYVI', v: 4, start: 'gate', wx: 'random', tod: 'random' };
export class Career {
  constructor() { this.persist = true; this.load(); }
  fresh() { return { v: 2, money: 2500, owned: { c172: {} }, sel: 'c172', stats: { flights: 0, landings: 0, hours: 0, nm: 0, best: null, crashes: 0, earned: 0 }, started: false }; }
  load() { try { const s = store.get(KEY); this.d = s ? { ...this.fresh(), ...JSON.parse(s) } : this.fresh(); this.d.stats = { ...this.fresh().stats, ...this.d.stats }; for (const id in this.d.owned) if (!SPECS[id]) delete this.d.owned[id];  } catch { this.d = this.fresh(); } try { const o = JSON.parse(store.get(SKEY) || '{}'); if (!o.v) { delete o.dep; delete o.arr; } /* saved before Vilnius became the home airport */ if (o.v === 2) { o.v = 3; delete o.start; } if (o.v === 3) { o.v = 4; delete o.res; delete o.dyn; } /* 4K is a choice now, not the start: it was too heavy for many computers */ this.newSet = !o.v; this.set = { ...DEFAULTS, ...o }; if (!AIRPORTS[this.set.dep] || !AIRPORTS[this.set.arr]) { this.set.dep = this.set.arr = DEFAULTS.dep; } } catch { this.set = { ...DEFAULTS }; } if (!SPECS[this.d.sel] || !this.own(this.d.sel)) this.d.sel = 'c172'; }
  save() { this.persist = store.set(KEY, JSON.stringify(this.d)); return this.persist; }
  saveSet() { store.set(SKEY, JSON.stringify(this.set)); }
  reset() { store.del(KEY); this.d = this.fresh(); this.save(); }
  get money() { return this.d.money; }
  unlockAll() { for (const id in SPECS) this.d.owned[id] ||= {}; this.save(); }
  own(id) { return !!this.d.owned[id] || !!(this.set && this.set.admin); } mine(id) { return !!this.d.owned[id]; } spec(id = this.d.sel) { return SPECS[id]; }
  /** the airline whose paint this aircraft wears */
  liv(id) { return (this.d.owned[id] || {}).liv || (this.d.livs || {})[id] || ''; }
  setLiv(id, k) { if (!this.own(id)) return; const o = this.d.owned[id]; if (!o) (this.d.livs ||= {})[id] = k; else if (k) o.liv = k; else { delete o.liv; if (this.d.livs) delete this.d.livs[id]; } this.save(); }
  buy(id, liv) { const s = SPECS[id]; if (this.own(id) || this.money < s.price) return false; this.d.money -= s.price; this.d.owned[id] = liv ? { liv } : {}; this.d.sel = id; this.save(); return true; }
}
const clampS = v => Math.max(0, Math.min(100, Math.round(v)));
export function landScore(L, s) { const big = s.cat === 'airliner' || s.cat === 'jet'; let p = 100; p -= Math.max(0, L.fpm - (big ? 260 : 160)) * (L.fpm > 450 ? .2 : .14); p -= Math.max(0, Math.abs(L.xtk) - 2.5) * 2.2; const a = L.along, i0 = 120, i1 = Math.max(620, L.lda * .27); p -= a < i0 ? Math.min(25, (i0 - a) * .15) : a > i1 ? Math.min(35, (a - i1) * .05) : 0; p -= Math.max(0, L.bounces) * 9; p -= Math.max(0, Math.abs(L.roll) - 4) * 2; p -= Math.max(0, Math.abs(L.crab) - 6) * 1.5; p -= Math.max(0, L.kt - s.v.app * 1.12) * .8; if (!L.rwy) p = Math.min(p, 25); return clampS(p); }
export const grade = p => p === null ? '' : p >= 92 ? 'Excellent' : p >= 78 ? 'Good' : p >= 58 ? 'Fair' : p >= 35 ? 'Rough' : 'Poor';
export const eur = v => (v < 0 ? '−' : '') + '€' + Math.abs(Math.round(v)).toLocaleString('en');
