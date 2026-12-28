// Small DOM helpers.
export function el(tag, cls, ...kids) { const e = document.createElement(tag); if (typeof cls === 'string') e.className = cls; else if (cls) for (const k in cls) { if (k.startsWith('on')) e.addEventListener(k.slice(2), cls[k]); else if (k === 'style') e.style.cssText = cls[k]; else if (k in e && k !== 'list') e[k] = cls[k]; else e.setAttribute(k, cls[k]); } add(e, kids); return e; }
export function add(e, kids) { for (const k of kids.flat(9)) if (k !== null && k !== undefined && k !== false) e.append(k.nodeType ? k : document.createTextNode(k)); return e; }
export const btn = (txt, fn, cls = '') => el('button', { className: 'btn ' + cls, type: 'button', onclick: fn }, txt);
export const clear = e => { while (e.firstChild) e.firstChild.remove(); return e; };
export const time = h => { h = ((h % 24) + 24) % 24; const m = Math.round(h * 60) % 1440; return String(m / 60 | 0).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0'); };
export const dur = s => { s = Math.max(0, Math.round(s)); const h = s / 3600 | 0, m = (s % 3600) / 60 | 0; return h ? `${h} h ${String(m).padStart(2, '0')} min` : m ? `${m} min ${String(s % 60).padStart(2, '0')} s` : `${s} s`; };
