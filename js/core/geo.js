// World coordinates: metres in the active region's local projection (x east, y up MSL, z south).
// Every airport region has its own accurate local scale; everything else is placed through lat/lon.
// over: continental overview it lies in; wind: usual wind direction; sea: fly the pattern over the water; centre: has a detailed city centre of its own; entry: side from which a skipped flight arrives
export const D2R = Math.PI / 180, R2D = 180 / Math.PI, FT = 0.3048, KT = 0.514444, NM = 1852;
/** in the order of the menu; the first one is where a new game starts */
export const AIRPORTS = {
  EYVI: { icao: 'EYVI', name: 'Vilnius International', city: 'Vilnius', country: 'Lithuania', lat: 54.6342, lon: 25.2858, elev: 597 * FT, magvar: 9, over: 'EUR' },
  EGLL: { icao: 'EGLL', name: 'London Heathrow', city: 'London', country: 'United Kingdom', lat: 51.4712, lon: -0.461, elev: 83 * FT, magvar: 1, over: 'EUR', centre: 1 },
  KJFK: { icao: 'KJFK', name: 'New York JFK', city: 'New York', country: 'United States', lat: 40.638, lon: -73.779, elev: 13 * FT, magvar: -13, over: 'USE', centre: 1 },
  LFPG: { icao: 'LFPG', name: 'Paris Charles de Gaulle', city: 'Paris', country: 'France', lat: 49.009, lon: 2.561, elev: 392 * FT, magvar: 2, over: 'EUR', centre: 1 },
  LEBL: { icao: 'LEBL', name: 'Barcelona El Prat', city: 'Barcelona', country: 'Spain', lat: 41.297, lon: 2.084, elev: 14 * FT, magvar: 2, over: 'EUR', entry: 150, sea: 1, centre: 1 },
  LFMN: { icao: 'LFMN', name: 'Nice Côte d’Azur', city: 'Nice', country: 'France', lat: 43.6603, lon: 7.2158, elev: 12 * FT, magvar: 3.5, over: 'EUR', wind: 45, entry: 190, sea: 1 },
  LIRF: { icao: 'LIRF', name: 'Rome Fiumicino', city: 'Rome', country: 'Italy', lat: 41.804, lon: 12.251, elev: 14 * FT, magvar: 4, over: 'EUR', centre: 1 },
  LSZH: { icao: 'LSZH', name: 'Zurich', city: 'Zurich', country: 'Switzerland', lat: 47.464, lon: 8.55, elev: 1416 * FT, magvar: 3.5, over: 'EUR', centre: 1 },
  EHAM: { icao: 'EHAM', name: 'Amsterdam Schiphol', city: 'Amsterdam', country: 'Netherlands', lat: 52.3125, lon: 4.758, elev: -11 * FT, magvar: 2.3, over: 'EUR', centre: 1 },
  EKCH: { icao: 'EKCH', name: 'Copenhagen Kastrup', city: 'Copenhagen', country: 'Denmark', lat: 55.613, lon: 12.648, elev: 17 * FT, magvar: 4.9, over: 'EUR' },
  EVRA: { icao: 'EVRA', name: 'Riga International', city: 'Riga', country: 'Latvia', lat: 56.9236, lon: 23.9711, elev: 34 * FT, magvar: 9, over: 'EUR', centre: 1 },
  OMDB: { icao: 'OMDB', name: 'Dubai International', city: 'Dubai', country: 'United Arab Emirates', lat: 25.2528, lon: 55.3644, elev: 62 * FT, magvar: 2, over: 'ARA', centre: 1 },
  KLAX: { icao: 'KLAX', name: 'Los Angeles International', city: 'Los Angeles', country: 'United States', lat: 33.9425, lon: -118.4081, elev: 125 * FT, magvar: 11.5, over: 'USW', wind: 250, centre: 1 },
  KSFO: { icao: 'KSFO', name: 'San Francisco International', city: 'San Francisco', country: 'United States', lat: 37.6189, lon: -122.375, elev: 13 * FT, magvar: 13, over: 'USW', wind: 285, entry: 60, sea: 1, centre: 1 },
  RJTT: { icao: 'RJTT', name: 'Tokyo Haneda', city: 'Tokyo', country: 'Japan', lat: 35.5523, lon: 139.7797, elev: 35 * FT, magvar: -8, over: 'JPN', entry: 130, sea: 1, centre: 1 },
  YSSY: { icao: 'YSSY', name: 'Sydney Kingsford Smith', city: 'Sydney', country: 'Australia', lat: -33.9461, lon: 151.1772, elev: 20 * FT, magvar: 12.6, over: 'AUS', entry: 110, sea: 1, centre: 1 },
  WSSS: { icao: 'WSSS', name: 'Singapore Changi', city: 'Singapore', country: 'Singapore', lat: 1.3592, lon: 103.9894, elev: 20 * FT, magvar: 0, over: 'SEA', centre: 1 },
  TNCM: { icao: 'TNCM', name: 'Princess Juliana', city: 'St. Maarten', country: 'Caribbean', lat: 18.041, lon: -63.1089, elev: 14 * FT, magvar: -14.5, over: 'CAR', wind: 100, entry: 250, sea: 1 },
  // the Swiss Alps: only missions go there, it is in no menu. snowY: height above which snow lies all year
  LSGS: { icao: 'LSGS', name: 'Swiss Alps', city: 'Swiss Alps', country: 'Switzerland', lat: 46.2196, lon: 7.3268, elev: 1581 * FT, magvar: 3, over: 'EUR', hidden: 1, snowY: 1150 },
};
/** the cities a player can choose */
export const CITIES = Object.keys(AIRPORTS).filter(k => !AIRPORTS[k].hidden);
export function scaleAt(lat) {
  const r = lat * D2R;
  return { ky: 111132.954 - 559.822 * Math.cos(2 * r) + 1.175 * Math.cos(4 * r), kx: 111412.84 * Math.cos(r) - 93.5 * Math.cos(3 * r) };
}
for (const a of Object.values(AIRPORTS)) Object.assign(a, scaleAt(a.lat), { lon0: a.lon, sh: 0 });
/** the short way over the Pacific: for such a trip America is counted from the other side (longitude + 360) */
export function frame(dep, arr) { for (const a of Object.values(AIRPORTS)) { a.lon = a.lon0; a.sh = 0; } const A = AIRPORTS[dep], B = AIRPORTS[arr]; if (Math.abs(A.lon - B.lon) <= 180) return; const o = (A.lon < B.lon ? A : B).over; for (const a of Object.values(AIRPORTS)) if (a.over === o) { a.sh = 360; a.lon = a.lon0 + 360; } }
/** the shift of a whole continent map */
export const shiftOf = k => Object.values(AIRPORTS).find(a => a.over === k)?.sh || 0;
export class Projection {
  constructor(icao) { this.set(icao); }
  set(icao) { this.icao = icao; this.a = AIRPORTS[icao]; }
  toLL(x, z) { return { lat: this.a.lat - z / this.a.ky, lon: this.a.lon + x / this.a.kx }; }
  toXZ(lat, lon) { return { x: (lon - this.a.lon) * this.a.kx, z: -(lat - this.a.lat) * this.a.ky }; }
}
export function gcDist(a, b) { // metres
  const p1 = a.lat * D2R, p2 = b.lat * D2R, dp = p2 - p1, dl = (b.lon - a.lon) * D2R;
  const h = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
  return 2 * 6371008 * Math.asin(Math.min(1, Math.sqrt(h)));
}
export function gcBearing(a, b) {
  const p1 = a.lat * D2R, p2 = b.lat * D2R, dl = (b.lon - a.lon) * D2R;
  return (Math.atan2(Math.sin(dl) * Math.cos(p2), Math.cos(p1) * Math.sin(p2) - Math.sin(p1) * Math.cos(p2) * Math.cos(dl)) * R2D + 360) % 360;
}
export function gcInterp(a, b, t) { return { lat: a.lat + (b.lat - a.lat) * t, lon: a.lon + (b.lon - a.lon) * t }; }
export const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, v) => { v = clamp((v - a) / (b - a), 0, 1); return v * v * (3 - 2 * v); };
export const norm360 = d => ((d % 360) + 360) % 360;
export const angDiff = (a, b) => ((a - b + 540) % 360 + 360) % 360 - 180; // a-b in (-180,180]
export const damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));
export const pad3 = h => String(Math.round(norm360(h)) || 360).padStart(3, '0');
