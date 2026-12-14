// Vejár predkov ako SVG – rovnaké kreslenie beží pri stavbe webu (Astro) aj v prehliadači.
// Prepis webovej časti tools/fan_chart.py (sektory, texty po oblúku pre generácie 1–4, radiálne pre vonkajšie)
// rozšírený o: vejár od ľubovoľnej osoby (root), počet generácií (gens) a polkruh (half).
// Údaje: web/src/generated/fan_data.json z fan_chart.py --web: p = {číslo: [meno, roky, stav, farba, slug]},
// lines = {číslo 8–15: NÁZOV RODU}. Farby sa počítajú od osoby v strede (rovnaká škála ako vejár od osoby 1,
// ako fill() vo fan_chart.py); farba v dátach sa nepoužíva.

export const CX = 2260, CY = 2260;
export const RINGS = [[0, 240], [240, 440], [440, 650], [650, 880], [880, 1100], [1100, 1380],
  [1380, 1640], [1640, 1870], [1870, 2010], [2010, 2130], [2130, 2240]];
export const MIN_GENS = 2, MAX_GENS = 10, DEFAULT_GENS = 7;
const EMPTY = '#ECE8E0', CENTER = '#5B4A3A';
const SIDE_COL = ['#E9DFCF', '#D6E2EC'];          // otcova / matkina polovica, generácie 1–2
const BASE = { 8: '#EFB45F', 9: '#F09A78', 10: '#E58AA6', 11: '#B99AE0', 12: '#86B8E8', 13: '#6FCBB9', 14: '#9CD17A', 15: '#D3D46A' };
/** Farba rodu na poli j = 8–15 (prastarí rodičia osoby v strede). */
export const lineColor = (j) => BASE[j];
const LIGHT = { 3: 0.0, 4: 0.18, 5: 0.32, 6: 0.44, 7: 0.55, 8: 0.64, 9: 0.72, 10: 0.78 };
const mix = (hex, t) => '#' + [1, 3, 5].map((i) => {
  const c = parseInt(hex.slice(i, i + 2), 16), v = c + (255 - c) * t;
  const r = Math.abs(v % 1) === 0.5 ? 2 * Math.round(v / 2) : Math.round(v);   // polovica na párne ako round() v Pythone
  return r.toString(16).toUpperCase().padStart(2, '0');
}).join('');
/** Farba poľa j (číslo vo vejári od osoby v strede) so stavom st – rovnako ako fill() vo fan_chart.py. */
function fill(j, st) {
  const g = gen(j);
  if (st == null || st === 'unk') return EMPTY;
  if (g === 0) return CENTER;
  if (g <= 2) return SIDE_COL[(j >> (g - 1)) & 1];
  const c = mix(BASE[j >> (g - 3)], LIGHT[g] ?? 0.82);
  return st === 'prob' || st === 'mh' ? mix(c, 0.45) : c;
}
const MINF = { 5: 15, 6: 13, 7: 11, 8: 9.5, 9: 8.5, 10: 7.5 };
const MAXF = { 5: 26, 6: 22, 7: 18, 8: 14, 9: 11, 10: 9 };

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const f1 = (x) => x.toFixed(1);
export const gen = (k) => Math.floor(Math.log2(k));
const rad = (a) => (a * Math.PI) / 180;
const pt = (r, a) => [CX + r * Math.sin(rad(a)), CY - r * Math.cos(rad(a))];
const fit = (text, avail, fmax, fmin) => Math.max(fmin, Math.min(fmax, avail / (0.56 * Math.max(text.length, 1))));

function sector(r0, r1, a0, a1) {
  const large = a1 - a0 > 180 ? 1 : 0;
  const [x0, y0] = pt(r1, a0), [x1, y1] = pt(r1, a1), [x2, y2] = pt(r0, a1), [x3, y3] = pt(r0, a0);
  if (r0 === 0) return `M${CX},${CY} L${f1(x0)},${f1(y0)} A${r1},${r1} 0 ${large} 1 ${f1(x1)},${f1(y1)} Z`;
  return `M${f1(x0)},${f1(y0)} A${r1},${r1} 0 ${large} 1 ${f1(x1)},${f1(y1)} `
    + `L${f1(x2)},${f1(y2)} A${r0},${r0} 0 ${large} 0 ${f1(x3)},${f1(y3)} Z`;
}

/** Koľko generácií nad osobou root poznáme (0 = nikoho), z kľúčov dát. */
export function depthOf(data, root) {
  const gr = gen(root);
  let max = 0;
  for (const key of Object.keys(data.p)) {
    const k = Number(key), d = gen(k) - gr;
    if (d > max && k >> d === root) max = d;
  }
  return max;
}

/** Najväčší zmysluplný počet generácií pre vejár od root: poznaní predkovia + jeden prstenec neznámych, 2–10. */
export const maxGensFor = (data, root) => Math.max(MIN_GENS, Math.min(MAX_GENS, depthOf(data, root) + 2));

/**
 * SVG vejára. root = číslo osoby v strede, gens = počet prstencov vrátane stredu (2–10), half = polkruh.
 * Vracia { svg, viewBox } – svg je celý element <svg class="fan">, odkazy sú v <g class="fan-links">.
 */
export function renderFan(data, { root = 1, gens = DEFAULT_GENS, half = false, personHref = (s) => `/osoba/${s}/` } = {}) {
  const G = Math.max(1, Math.min(gens, RINGS.length));
  const span0 = half ? 180 : 360, start = half ? 270 : 180;
  const P = data.p;
  const paths = [], defs = [], texts = [], links = [];
  for (let g = 0; g < G; g++) {
    const n = 2 ** g, [r0, r1] = RINGS[g];
    for (let i = 0; i < n; i++) {
      const j = n + i;                       // číslo vo vejári od root
      const k = root * n + i;                // pôvodné číslo v rodokmeni
      const p = P[k];
      if (!p && !(g > 0 && P[k >> 1])) continue;   // prázdne pole len nad poznaným predkom
      const a0 = start + (i * span0) / n, a1 = start + ((i + 1) * span0) / n;
      const full = g === 0 && !half;
      const shape = full ? `<circle cx="${CX}" cy="${CY}" r="${r1}"/>` : `<path d="${sector(r0, r1, a0, a1)}"/>`;
      const color = g === 0 ? CENTER : fill(j, p ? p[2] : null);
      paths.push(full
        ? `<circle cx="${CX}" cy="${CY}" r="${r1}" fill="${color}" stroke="#fff" stroke-width="3"/>`
        : `<path d="${sector(r0, r1, a0, a1)}" fill="${color}" stroke="#FBF8F2" stroke-width="${g === 0 ? 3 : g < 6 ? 3 : 1.6}"/>`);
      if (!p) continue;
      const [name, yrs, st, , slug] = p;
      if (slug) links.push(`<a href="${personHref(slug)}" data-k="${k}"><title>${esc(name)} ${esc(yrs)}</title>${shape}</a>`);
      const style = st === 'unk' ? 'font-style="italic" fill="#8A8278"'
        : (st === 'prob' || st === 'mh') ? 'font-style="italic" fill="#2B2620"' : 'fill="#1F1A15"';
      if (g === 0) {
        const fs = Math.min(44, (half ? 400 : 440) / (0.56 * Math.max(name.length, 1)));
        const yn = half ? CY - 120 : CY - 8, yy = half ? CY - 62 : CY + 46;
        texts.push(`<text x="${CX}" y="${yn}" text-anchor="middle" font-size="${f1(fs)}" font-weight="700" fill="#FFF8EE">${esc(name)}</text>`);
        if (yrs) texts.push(`<text x="${CX}" y="${yy}" text-anchor="middle" font-size="34" fill="#F1E3CF">${esc(yrs)}</text>`);
        continue;
      }
      const am = (a0 + a1) / 2;
      const rm = (r0 + r1) / 2;
      if (g <= 4) {   // text po oblúku
        const lines = [];
        if (data.lines[k] && g <= 4) lines.push([data.lines[k], 21, 'font-weight="700" letter-spacing="4" fill="#5A4632"']);
        lines.push([name, { 1: 40, 2: 34, 3: 30, 4: 27 }[g], `font-weight="600" ${style}`]);
        if (yrs) lines.push([yrs, { 1: 30, 2: 27, 3: 24, 4: 22 }[g], style]);
        const gap = lines.map(([, s]) => s * 1.25);
        const total = gap.reduce((a, b) => a + b, 0);
        const bottom = (am % 360) > 90 && (am % 360) < 270;
        let cur = rm + total / 2;
        let order = lines.map(([t, s, a], idx) => { cur -= gap[idx]; return [t, s, a, cur + gap[idx] * 0.28]; });
        if (bottom) {
          const radii = order.map((o) => o[3]).reverse();
          order = order.map(([t, s, a], idx) => [t, s, a, radii[idx] + s * 0.55]);
        }
        order.forEach(([t, s0, a, r], jj) => {
          const pid = `p${j}_${jj}`;
          const pad = Math.min(3.0, (a1 - a0) * 0.04);
          const b0 = a0 + pad, b1 = a1 - pad;
          const arcLen = rad(b1 - b0) * r;
          const s = Math.min(s0, arcLen / (0.56 * Math.max(t.length, 1)));
          const big = b1 - b0 > 180 ? 1 : 0;
          let d;
          if (bottom) { const [xa, ya] = pt(r, b1), [xb, yb] = pt(r, b0); d = `M${f1(xa)},${f1(ya)} A${f1(r)},${f1(r)} 0 ${big} 0 ${f1(xb)},${f1(yb)}`; }
          else { const [xa, ya] = pt(r, b0), [xb, yb] = pt(r, b1); d = `M${f1(xa)},${f1(ya)} A${f1(r)},${f1(r)} 0 ${big} 1 ${f1(xb)},${f1(yb)}`; }
          defs.push(`<path id="${pid}" d="${d}" fill="none"/>`);
          texts.push(`<text font-size="${f1(s)}" ${a}><textPath href="#${pid}" startOffset="50%" text-anchor="middle">${esc(t)}</textPath></text>`);
        });
      } else {        // radiálny text
        const depth = (r1 - r0) - 22;
        const arc = rad(a1 - a0) * rm;
        let fa = fit(name, depth, MAXF[g], MINF[g]);
        const fb = yrs ? fit(yrs, depth, MAXF[g] * 0.85, MINF[g] * 0.9) : 0;
        const two = yrs && arc >= (fa + fb) * 1.15;
        if (!two) fa = Math.min(fa, arc / 1.25);
        const rot = (am % 360) < 180 ? am - 90 : am + 90;
        const [x, y] = pt(rm, am);
        const tw = `transform="translate(${f1(x)},${f1(y)}) rotate(${rot.toFixed(2)})"`;
        if (two) {
          const h = (fa + fb) * 1.08;
          texts.push(`<g ${tw}><text y="${f1(-h / 2 + fa * 0.85)}" text-anchor="middle" font-size="${f1(fa)}" font-weight="600" ${style}>${esc(name)}</text>`
            + `<text y="${f1(h / 2 - fb * 0.15)}" text-anchor="middle" font-size="${f1(fb)}" ${style}>${esc(yrs)}</text></g>`);
        } else {
          texts.push(`<g ${tw}><text y="${f1(fa * 0.35)}" text-anchor="middle" font-size="${f1(fa)}" font-weight="600" ${style}>${esc(name)}</text></g>`);
        }
      }
    }
  }
  const R = RINGS[G - 1][1], pad = 24;
  const vb = half ? [CX - R - pad, CY - R - pad, 2 * (R + pad), R + 2 * pad] : [CX - R - pad, CY - R - pad, 2 * (R + pad), 2 * (R + pad)];
  const viewBox = vb.map((v) => Math.round(v)).join(' ');
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${viewBox}" font-family="Helvetica Neue, Helvetica, Arial, sans-serif" class="fan${half ? ' fan-half' : ''}">`
    + `<defs>${defs.join('')}</defs>${paths.join('')}${texts.join('')}<g class="fan-links">${links.join('')}</g></svg>`;
  return { svg, viewBox };
}
