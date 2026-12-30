// Společná logika pro časovou osu a „Co zažil/a“: životní rozpětí, oblast osoby a dějinné události, které ji potkaly.
// Bez DOM – používá ji stránka Strom v prohlížeči i stránka osoby při sestavení webu.

export type D = { y: number; m?: number; d?: number; q?: string; y2?: number };
export type Ev = D & { k: 'b' | 'm' | 'd' | 'r' | 'f'; t: string; r?: string; rk?: string; pl?: string; pre?: 1; pm?: 1 };
export type Item = { ev: Ev[]; b?: D; d?: D; att?: [number, number]; live?: 1 };
export type Dej = {
  id: string; od: number; do?: number; datum?: string; nazev: string; popis?: string; druh: string; oblast: string;
  mista?: string[]; zdroj?: string;
};
export type CasData = { osoby: Record<string, Item>; dejiny: Dej[]; mista: Record<string, string> };

export const NOW = new Date().getFullYear() + new Date().getMonth() / 12;
export const at = (x: D) => x.y + (x.m ? (x.m - 1 + (x.d ? (x.d - 1) / 31 : 0.5)) / 12 : 0.5);
export const DRUH: Record<string, string> = {
  valka: 'válka', epidemie: 'epidemie', hlad: 'hlad a neúroda', reforma: 'reforma', stat: 'stát a politika', povstani: 'povstání',
};

export type Span = { s0: number; s1: number; lead?: [number, number]; tail?: [number, number]; open: boolean };
// Životní rozpětí: plně jen to, co víme; nejisté začátky a konce čárkovaně. Nic se nedomýšlí nad míru dat.
export function span(c: Item | undefined): Span | null {
  if (!c) return null;
  const { b, d, att } = c;
  let s0: number | null = null, s1: number | null = null, lead: [number, number] | undefined, tail: [number, number] | undefined, open = false;
  if (b && b.q !== 'před' && b.q !== 'po') {
    s0 = at(b);
    if (b.q === 'asi' || b.q === 'mezi') lead = [s0 - 3, s0];
  } else if (b?.q === 'před') {
    s0 = att ? Math.min(att[0], b.y) : b.y; lead = [s0 - 15, s0];
  } else if (att) { s0 = att[0] + 0.5; lead = [s0 - 15, s0]; }
  if (c.live) { s1 = NOW; open = true; }
  else if (d && (!d.q || d.q === 'snad')) s1 = at(d);
  else if (d?.q === 'asi') { s1 = at(d); tail = [s1, s1 + 3]; }
  else if (d?.q === 'mezi') { s1 = d.y; tail = [d.y, (d.y2 ?? d.y) + 1]; }
  else if (d?.q === 'před') {
    s1 = Math.min(d.y, Math.max(att ? att[1] + 0.5 : -Infinity, s0 ?? -Infinity));
    if (!isFinite(s1)) s1 = d.y - 10;
    tail = [s1, d.y];
  } else if (d?.q === 'po') { s1 = d.y + 0.5; tail = [s1, s1 + 12]; }
  else if (att || s0 != null) { s1 = att ? att[1] + 0.5 : s0!; tail = [s1, s1 + 12]; }
  if (s0 == null && s1 == null) return null;
  if (s0 == null) { s0 = s1!; lead = [s0 - 15, s0]; }
  if (s1 == null || s1 < s0) s1 = s0;
  if (tail && s0 != null && tail[1] - s0 > 95) tail[1] = Math.max(tail[0], s0 + 95);
  return { s0, s1, lead, tail, open };
}

export const placesOf = (c: Item | undefined) => new Set((c?.ev ?? []).map((e) => e.pl).filter(Boolean) as string[]);

// oblast osoby (cechy / morava / sk): z jejích míst, jinak od nejbližších příbuzných (nejvýš 3 kroky)
export function regionsOf(data: CasData, neighbors: (id: string) => string[]) {
  const cache = new Map<string, Set<string>>();
  const own = (id: string) => new Set([...placesOf(data.osoby[id])].map((p) => data.mista[p] ?? 'cechy'));
  return (id: string) => {
    const hit = cache.get(id);
    if (hit) return hit;
    let r = own(id);
    const seen = new Set([id]);
    let ring = [id];
    for (let step = 0; step < 3 && !r.size; step++) {
      const next: string[] = [];
      for (const x of ring) for (const y of neighbors(x)) if (!seen.has(y)) { seen.add(y); next.push(y); }
      for (const y of next) own(y).forEach((v) => r.add(v));
      ring = next;
    }
    if (!r.size) r = new Set(['cechy', 'morava']);
    cache.set(id, r);
    return r;
  };
}

export function applies(e: Dej, id: string, data: CasData, regionOf: (id: string) => Set<string>) {
  if (e.mista?.length) { const p = placesOf(data.osoby[id]); return e.mista.some((m) => p.has(m)); }
  const r = regionOf(id);
  if (e.oblast === 'cs') return true;
  if (e.oblast === 'sk') return r.has('sk');
  if (e.oblast === 'cz') return r.has('cechy') || r.has('morava');
  return r.has(e.oblast);
}

// žil v době události? Počítá se jen doložené rozpětí (čárkované nejisté konce ne)
export function lived(c: Item | undefined, e: Dej) {
  const s = span(c);
  if (!s) return false;
  const a = s.lead ? s.lead[1] : s.s0, b = s.tail ? s.tail[0] : s.s1;
  return a <= (e.do ?? e.od) + 1 && b >= e.od;
}

const plural = (a: number) => (a === 1 ? 'rok' : a >= 2 && a <= 4 ? 'roky' : 'let');
// věk v době události (nebo „narodil se během ní“); prázdné, když rok narození neznáme
export function ageAt(c: Item | undefined, e: Dej, sex: 'M' | 'F') {
  const b = c?.b;
  if (!b || b.q === 'před' || b.q === 'po') return '';
  const a = e.od - b.y;
  if (a < 0) return `narodil${sex === 'F' ? 'a' : ''} se během ní`;
  if (a === 0) return `${b.q === 'asi' || b.q === 'mezi' ? 'asi ' : ''}v roce narození`;
  return `${b.q === 'asi' || b.q === 'mezi' ? 'asi ' : ''}${a} ${plural(a)}`;
}

export type Zazil = { e: Dej; age: string; died: boolean };
// dějinné události za života osoby (s věkem); úmrtí v jejich době jen označí – příčinu nedomýšlí
export function zazil(id: string, sex: 'M' | 'F', data: CasData, regionOf: (id: string) => Set<string>): Zazil[] {
  const c = data.osoby[id];
  if (!c) return [];
  const dy = c.d && !c.d.q ? c.d.y : null;
  return data.dejiny
    .filter((e) => applies(e, id, data, regionOf) && lived(c, e))
    .sort((a, b) => a.od - b.od || (a.do ?? a.od) - (b.do ?? b.od))
    .map((e) => ({ e, age: ageAt(c, e, sex),
      // jen u válek, epidemií a hladu; příčinu smrti z toho nevyvozujeme (např. v roce cholery zemřel na tyfus)
      died: ['valka', 'epidemie', 'hlad'].includes(e.druh) && dy != null && dy >= e.od && dy <= (e.do ?? e.od) }));
}
export const when = (e: Dej) => e.datum ?? (e.do ? `${e.od}–${e.do}` : String(e.od));
