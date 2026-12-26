// Souhrnná čísla pro stránku Statistiky. Počítají se při sestavení webu z údajů osob, nic se sem nepíše ručně.
import { people } from './data.js';

const MESICE = ['leden', 'únor', 'březen', 'duben', 'květen', 'červen', 'červenec', 'srpen', 'září', 'říjen', 'listopad', 'prosinec'];
// různé zápisy téhož jména
const STEJNA = { Rosalie: 'Rozálie', Rosina: 'Rozina', Rozína: 'Rozina', Mariana: 'Marianna', Karolina: 'Karolína', Johanna: 'Johana', Apolonie: 'Apolena', Kristýna: 'Kristina' };
/** Křestní jméno bez titulu; '' když ho neznáme („N. Nováková“). */
const krestni = (p) => { const j = p.name.split(/\s+/).find((x) => !x.endsWith('.')) ?? ''; return p.name.startsWith('N.') || !/^\p{Lu}\p{Ll}/u.test(j) ? '' : STEJNA[j] ?? j; };
// jen předci se jménem („otec neuveden“ začíná malým písmenem)
const list = Object.values(people).filter((p) => p.gen > 0 && /^\p{Lu}/u.test(p.name));
const NAR = /^(?:\*|pokřtěna?|nar\.|narozena?) ?(\d{1,2})\. ?(\d{1,2})\. ?(\d{4})/;
const SVA = /^× ?(\d{1,2})\. ?(\d{1,2})\. ?(\d{4})/;
const UMR = /^† ?(\d{1,2})\. ?(\d{1,2})\. ?(\d{4})/;
const kdy = (p, re) => { for (const f of p?.facts ?? []) { const m = f.match(re); if (m) return { d: +m[1], m: +m[2], r: +m[3] }; } return null; };
const datum = (x) => x.r + (x.m - 1) / 12 + (x.d - 1) / 365;
const prumer = (a) => (a.length ? a.reduce((s, x) => s + x, 0) / a.length : null);
const median = (a) => { if (!a.length) return null; const s = [...a].sort((x, y) => x - y), i = s.length >> 1; return s.length % 2 ? s[i] : (s[i - 1] + s[i]) / 2; };

// ---- křestní jména
function jmena(sex) {
  const l = list.filter((p) => p.sex === sex && krestni(p));
  const gens = [...new Set(l.map((p) => p.gen))].sort((a, b) => a - b);
  const celkem = Object.fromEntries(gens.map((g) => [g, l.filter((p) => p.gen === g).length]));
  const c = {};
  for (const p of l) {
    const x = (c[krestni(p)] ??= { jmeno: krestni(p), n: 0, g: {} });
    x.n++;
    x.g[p.gen] = (x.g[p.gen] ?? 0) + 1;
  }
  return { osob: l.length, gens, celkem, poradi: Object.values(c).sort((a, b) => b.n - a.n || a.jmeno.localeCompare(b.jmeno, 'cs')) };
}
export const zeny = jmena('F');
export const muzi = jmena('M');
const poRodici = (rodic, sex) => {
  const l = list.filter((p) => p.sex === sex && krestni(p) && people[p[rodic]] && krestni(people[p[rodic]]));
  return { n: l.filter((p) => krestni(p) === krestni(people[p[rodic]])).length, z: l.length };
};
export const poOtci = poRodici('father', 'M');
export const poMatce = poRodici('mother', 'F');

// ---- věk (jen z přesných dat)
export const dozili = list.map((p) => ({ p, n: kdy(p, NAR), u: kdy(p, UMR) })).filter((x) => x.n && x.u)
  .map((x) => ({ p: x.p, vek: Math.floor(datum(x.u) - datum(x.n) + 0.001) })).sort((a, b) => b.vek - a.vek);
export const dozitiMedian = median(dozili.map((x) => x.vek));
const vekSvatby = (sex) => {
  const a = list.filter((p) => p.sex === sex).map((p) => [kdy(p, NAR), kdy(p, SVA)]).filter(([n, s]) => n && s)
    .map(([n, s]) => datum(s) - datum(n)).filter((v) => v > 14);
  return { n: a.length, vek: a.length ? Math.floor(median(a)) : null };
};
export const svatbaMuzi = vekSvatby('M');
export const svatbaZeny = vekSvatby('F');
const vekRodice = (rodic) => {
  const a = Object.values(people).map((p) => [kdy(p, NAR), kdy(people[p[rodic]], NAR)]).filter(([d, r]) => d && r).map(([d, r]) => datum(d) - datum(r));
  return { n: a.length, vek: prumer(a) };
};
export const otcove = vekRodice('father');
export const matky = vekRodice('mother');

// ---- měsíce
const mesice = (dny) => ({ celkem: dny.length, data: MESICE.map((jmeno, i) => ({ jmeno, n: dny.filter((x) => x.m === i + 1).length })) });
export const narozeni = mesice(list.map((p) => kdy(p, NAR)).filter(Boolean));
// svatbu mají v údajích oba manželé – počítat jednou
export const svatby = mesice([...new Map(list.map((p) => [p, kdy(p, SVA)]).filter(([, d]) => d)
  .map(([p, d]) => [[p.slug, p.spouse ?? ''].sort().join('|') + `${d.r}-${d.m}-${d.d}`, d])).values()]);

// ---- úplnost generací
export const uplnost = [...new Set(list.map((p) => p.gen))].sort((a, b) => a - b).map((g) => ({ g, n: list.filter((p) => p.gen === g).length, z: 2 ** g }));
export const osob = list.length;
/** Přibližné období generace: prostřední rok narození těch, u koho ho známe. */
const rokNar = (p) => kdy(p, NAR)?.r ?? (/^(\* ?)?(asi )?\d{4}/.test(p.y) ? +p.y.match(/\d{4}/)[0] : null);
export const obdobi = Object.fromEntries(uplnost.map(({ g }) => {
  const r = list.filter((p) => p.gen === g).map(rokNar).filter(Boolean);
  return [g, r.length >= 2 ? Math.round(median(r) / 10) * 10 : null];
}));
