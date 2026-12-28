// Position relative to a runway: localiser / glideslope geometry used by the autopilot, the instruments, ATC and landing scoring.
import { D2R, R2D, clamp } from '../core/geo.js';
export const AIM = 286; // a 3 degree path crossing the threshold at 50 ft meets the runway here
export function ilsFor(e, x, y, z, elev, agl) { // e: runway end {tx,tz,ux,uz,hdg,...}; y MSL
  const dx = x - e.tx, dz = z - e.tz, al = dx * e.ux + dz * e.uz, xtk = -dx * e.uz + dz * e.ux; // xtk > 0: right of the centreline
  const d = AIM - al; const h = y - (e.elev ?? elev); return { along: al, dist: d, xtk, crs: e.hdg, h, gsErr: h - Math.max(d, 0) * Math.tan(3 * D2R), agl, loc: clamp(-Math.atan2(xtk, Math.max(e.lda + 300 - al, 200)) * R2D / 2.5, -1, 1), gs: d > 0 ? clamp((3 - Math.atan2(h, d) * R2D) / .7, -1, 1) : 0 };
}
