// Odkazy ve vyprávění o osobě: jména příbuzných vedou na jejich stránky, malé číslo za větou posune stránku dolů
// na fakt, o který se věta opírá. Vše se počítá při sestavení webu; kde shoda není jasná, odkaz raději není.
// Odkazuje se jen podstatné: nejbližší rodina a hlavní události života, ne každé jméno a věta.
// Bez dat webu, aby šlo zkoušet samostatně (tests/osoba).

import { skupinaFaktu } from './skupiny-faktu.js';

const P = '\\p{L}';
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const PADY = '(?:a|e|ě|i|í|y|u|ou|o|em|ovi|é|ého|ému|ém|ým|ům|ů)?';

/** Regulární výraz pro jedno jméno ve všech pádech („Karel“ → Karla, „Nováková“ → Novákovou, „Hájek“ → Hájka). */
export function rxJmena(jmeno) {
  const j = jmeno.trim();
  if (/ová$/u.test(j)) return esc(j.slice(0, -1)) + '(?:á|é|ou)';
  if (/[ýá]$/u.test(j)) return esc(j.slice(0, -1)) + '(?:ý|á|é|ého|ému|ém|ým|ou)';
  if (/[aeě]$/u.test(j)) {
    const k = j.slice(0, -1), z = k.at(-1);
    const kmen = { r: '[rř]', k: '[kc]', h: '[hz]' }[z] ? esc(k.slice(0, -1)) + { r: '[rř]', k: '[kc]', h: '[hz]' }[z] : esc(k);
    return kmen + '(?:a|e|ě|i|í|y|u|ou|o|ovi' + (/[eě]$/u.test(j) ? '|eho|emu|em' : '') + ')';
  }
  const m = j.match(/^(.{2,})e([klc])$/u);   // pohyblivé e
  if (m) return `(?:${esc(j)}|${esc(m[1] + m[2])}${PADY})`;
  if (/[ňťď]$/u.test(j)) return `${esc(j.slice(0, -1))}[${j.at(-1)}${{ ň: 'n', ť: 't', ď: 'd' }[j.at(-1)]}]${PADY}`;   // Křemeň → Křemeně
  return esc(j) + PADY;
}

const cista = (n) => n.replace(/\([^)]*\)/g, ' ').replace(/[*†?].*$/u, ' ').replace(/\b(?:st|ml)\./g, ' ').replace(/\s+/g, ' ').trim();
// slova před křestním jménem, [u mužského jména, u ženského]
const VZTAHY = {
  otec: ['[Oo]t(?:ec|ce|ci|cem)', null],
  matka: [null, '[Mm]at(?:ka|ky|ce|ku|kou)'],
  dite: ['[Ss]yn(?:a|ovi|em)?', '[Dd]cer(?:a|y|ce|ře|u|ou|kou|ka|ku)'],
  partner: ['[Mm]anžel(?:a|ovi|em)?|[Mm]už(?:e|i|em)?|vdala za|provdala za|vdávala za|si vzala', '[Mm]anžel(?:ka|ky|ce|ku|kou)|[Žž]en(?:a|y|ě|u|ou)|si vzal|vzal si|oženil se?|[Vv]dov(?:a|y|ě|u|ou)'],
  sourozenec: ['[Bb]rat(?:r|ra|ru|rovi|rem)', '[Ss]est(?:ra|ry|ře|ru|rou)'],
  vnouce: ['[Vv]nuk(?:a|ovi|em)?', '[Vv]nučk(?:a|y|u|ou)|[Vv]nučce'],
};
// „Dcera Anna …“, „Ten zemřel …“ – celá věta je o někom jiném
const O_RODINE = /^(?:(?:(?:Jeho|Její|Jejich|Nejstarší|Nejmladší|Naše|Náš) )?(?:[Ss]yn|[Dd]cer|[Bb]ratr|[Ss]est|[Oo]tec|[Mm]atka|[Vv]nu)\p{L}*|Ten|Ta)\s/u;
const MNOZNE = /(?<!\p{L})(?:syn(?:y|ové|ů)|dcer(?:y|ami)|dět(?:i|mi)|měli|měla|měl|porodila)(?!\p{L})/iu;

/** Příbuzní, jejichž jméno se ve vyprávění odkáže: jen rodiče, manžel/ka a děti v linii. Ostatní blízcí i osoba sama
 *  jsou v seznamu bez odkazu, aby se s nimi nejbližší nespletli (stejnojmenný otec, syn, bratr). */
export function pribuzniOsoby(p, people) {
  const out = [{ name: p.name, href: null }];
  const pridej = (slug, vztah) => { if (slug && slug !== p.slug && people[slug]) out.push({ name: people[slug].name, href: ['otec', 'matka', 'partner', 'dite'].includes(vztah) ? `/osoba/${slug}/` : null, vztah }); };
  pridej(p.father, 'otec');
  pridej(p.mother, 'matka');
  pridej(p.spouse, 'partner');
  for (const c of p.children || []) {
    pridej(c, 'dite');
    pridej(people[c]?.spouse);
    for (const v of people[c]?.children || []) pridej(v, 'vnouce');
  }
  for (const r of [p.father, p.mother, p.spouse]) { pridej(people[r]?.father); pridej(people[r]?.mother); }
  (p.side || []).forEach((s) => {
    const t = s.text.slice(0, 60);
    out.push({ name: s.name, href: null, vztah: /^(?:syn|dcera|dítě)/iu.test(t) ? 'dite' : /^(?:\S+ )?(?:bratr|sestra|sourozen)/iu.test(t) ? 'sourozenec' : undefined });
  });
  return out;
}

/** Najde ve větách jména příbuzných. pribuzni: [{ name, href, vztah }] → [{ od, do, href }], každý příbuzný jen jednou.
 *  Celé jméno stačí, samotné křestní jen za slovem příbuzenství („syn Josef“). Dva kandidáti = žádný odkaz. */
export function najdiJmena(text, pribuzni) {
  const zakazano = [...text.matchAll(/\[[^\]]+\]\([^)]+\)/g)].map((m) => [m.index, m.index + m[0].length]);
  const mista = new Map();   // „od-do“ → { od, do, hrefs }
  const pridej = (od, do_, href, jiste) => {
    if (zakazano.some(([a, b]) => od < b && do_ > a)) return;
    const k = `${od}-${do_}`;
    if (!mista.has(k)) mista.set(k, { od, do: do_, hrefs: new Set(), jiste: new Set() });
    mista.get(k).hrefs.add(href);
    if (jiste) mista.get(k).jiste.add(href);
  };
  for (const p of pribuzni) {
    const casti = cista(p.name).split(' ').filter(Boolean);
    if (!casti.length || !/^\p{Lu}/u.test(casti[0])) continue;
    const krestni = rxJmena(casti[0]);
    if (casti.length > 1) {
      const rx = new RegExp(`(?<!${P})${casti.map(rxJmena).join('\\s+')}(?!${P})`, 'gu');
      for (const m of text.matchAll(rx)) pridej(m.index, m.index + m[0].length, p.href);
    }
    const slovo = VZTAHY[p.vztah]?.[/[aeě]$/u.test(casti[0]) ? 1 : 0];
    if (!slovo) continue;
    if (casti.length > 1) {   // „provdala se za podruha Jana Nového“ rozhodne mezi mužem a synem stejného jména
      const rx = new RegExp(`(?<!${P})((?:${slovo})\\s+(?:(?:s|se|za)\\s+)?(?:[\\p{Ll}]+\\s+){0,2})(${casti.map(rxJmena).join('\\s+')})(?!${P})`, 'gu');
      for (const m of text.matchAll(rx)) {
        const v = vety(text).find((x) => m.index >= x.od && m.index < x.do);
        if (p.vztah !== 'partner' || !v || !O_RODINE.test(v.text)) pridej(m.index + m[1].length, m.index + m[0].length, p.href, true);
      }
    }
    const dalsi = `(?!\\s+\\p{Lu})(?!${P})`;   // za křestním jménem nesmí být příjmení někoho jiného
    const rx = new RegExp(`(?<!${P})((?:${slovo})\\s+)(${krestni})${dalsi}`, 'gu');
    for (const m of text.matchAll(rx)) pridej(m.index + m[1].length, m.index + m[0].length, p.href);
    if (p.vztah !== 'dite') continue;
    for (const v of vety(text)) {   // „měli syny Václava a Matěje“
      const u = v.text.match(MNOZNE);
      if (!u) continue;
      const zbytek = v.text.slice(u.index + u[0].length);
      const vycet = zbytek.match(new RegExp(`^[^.;]*?(?<!${P})(${krestni})(?=\\s*(?:,|\\.|$|a\\s+\\p{L}|i\\s+\\p{Lu}))`, 'u'));
      if (vycet && !/(?<!\p{L})(?:s|se|jménem)\s+$|(?:manžel|žen|muž)\p{L}*\s+$/iu.test(vycet[0].slice(0, -vycet[1].length))) {
        const od = v.od + u.index + u[0].length + vycet[0].length - vycet[1].length;
        pridej(od, od + vycet[1].length, p.href);
      }
    }
  }
  const out = [], uz = new Set();
  for (const m of [...mista.values()].sort((a, b) => a.od - b.od || b.do - a.do)) {
    const kandidati = m.jiste.size ? m.jiste : m.hrefs;
    if (kandidati.size !== 1) continue;
    const href = [...kandidati][0];
    if (!href) continue;   // je to osoba sama
    if (uz.has(href) || (out.length && m.od < out.at(-1).do)) continue;
    uz.add(href);
    out.push({ od: m.od, do: m.do, href });
  }
  return out;
}

/** Věty textu: [{ od, do, text }]. Tečka za číslem nebo zkratkou větu nekončí. */
export function vety(text) {
  const out = [];
  let od = 0;
  for (const m of text.matchAll(/(?<!(?<!\p{L})(?:č|sv|roz|st|ml|tzv|např|Ing|Dr))[.!?][“)]?(?=\s+[\p{Lu}„[]|\s*$|\s*\n)|\n\s*\n/gu)) {
    const konec = m.index + (m[0].trim() ? m[0].length : 0);
    if (text.slice(od, konec).trim()) out.push({ od: od + text.slice(od).search(/\S/), do: konec, text: text.slice(od, konec).trim() });
    od = m.index + m[0].length;
  }
  if (text.slice(od).trim()) out.push({ od: od + text.slice(od).search(/\S/), do: text.trimEnd().length, text: text.slice(od).trim() });
  return out;
}

const bezZn = (s) => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
const BEZNA = new Set(('narodil narodila zemrel zemrela dcera dcery syn syna syny svatba svatbe snatek manzel manzelka zapis zapisu zapisech krest krtu krtil roku roce letech predek predkyne nase rodne prijmeni ' +
  'jeste potom kdyz pozdeji nejspis podle zustal zustala mesic mesicu dalsi druhy druha prvni ktery ktera ktere jejich jeho byla bylo byli mela meli panstvi uveden uvedena psan psana svedci kmotr kmotri okolnosti').split(' ').map((x) => x.slice(0, 5)));
const kmeny = (t) => new Set((bezZn(t).match(/[a-z]{4,}/g) || []).map((w) => w.slice(0, 5)).filter((w) => !BEZNA.has(w)));
const obecna = (t) => kmeny((t.match(/(?<!\p{L})\p{Ll}\p{L}+/gu) || []).join(' '));   // kmeny bez vlastních jmen
const roky = (t) => new Set(t.match(/(?<!\d)1[4-9]\d\d(?!\d)|(?<!\d)20\d\d(?!\d)/g) || []);
const domy = (t) => new Set([...t.matchAll(/č(?:p)?\.\s*(\d+)/gu)].map((m) => m[1]));
const spolecne = (a, b) => [...a].filter((x) => b.has(x));

const O_JINEM = /(?<!\p{L})(?:syn|dcer|dět|dítě|vnuk|vnuč|otec|otce|matk|rodič|bratr|sest[rř]|manžel|žen[aouyě](?!\p{L})|muž|mu |jí |jim |jeho |její )/iu;
const DEJE = [
  ['*', /(?<!\p{L})(?:se narodila?(?!\p{L})|narodila? se|narozen|pokřt|křtil|ke křtu|přišel na svět|přišla na svět)|(?<!\p{L})se (?:\S+ ){1,3}narodila?(?!\p{L})/iu],
  ['×', /(?<!\p{L})(?:oženil|vdala|provdal|vdával|ženil|svatb|vzal[ai]? (?:si|se)|si (?:\S+ ){0,3}vzal|se (?:\S+ ){0,3}vzali|brali)/iu],
  ['†', /(?<!\p{L})(?:zemřela?(?!\p{L})|(?<!dospělosti (?:se )?(?:\S+ ){0,6})dožila?(?!\p{L})|pohřb|pochov)/iu],
];

/** Ke každé větě fakta, o která se opírá: vrací pole polí pořadí faktů (nejvýš dvě na větu). */
export function faktaVet(vetyTextu, fakta) {
  const f = fakta.map((t) => ({
    znak: t.replace(/^(?:\d\.?\s*|(?:nejspíš|pravděpodobně|snad|asi)\s+)(?=[*×⚭†])/u, '')[0].replace('⚭', '×'),
    kmeny: kmeny(t), roky: roky(t), domy: domy(t), jmeno: /(?<!\p{L})psán[aoiy]?\s[^,;]{0,25}„/u.test(t.slice(0, 60)), text: t,
    obecna: obecna(t), datovany: /^(?:\d{1,2}\. ?)?(?:\d{1,2}\. ?)?\d{4}/.test(t.replace(/^okolnosti zápisu:\s*/u, '')),
    narozeni: /^[^;]{0,90}(?:naroz|narodil|pokřt|porodil|křest)/iu.test(t),
    rodina: /(?:svatb|oddán|oddal|provdal|oženil|naroz|narodil|pokřt|porodil).{0,60}(?<!\p{L})(?:dcer|syn)|(?<!\p{L})(?:dcer|syn)\p{L}*.{0,40}(?:naroz|pokřt|provdal|oženil)/iu.test(t.slice(0, 110)),
  }));
  const df = new Map();
  for (const x of f) for (const k of [...x.kmeny]) df.set(k, (df.get(k) || 0) + 1);
  const vaha = (k) => 1 + 1 / df.get(k);
  return vetyTextu.map((v) => {
    const vRodina = /(?<!\p{L})(?:syn|dcer|dět|dítě|dvojč|vnu[kč]|vnouč|porod|měl[ai]? )/iu.test(v);
    const vk = kmeny(v), vr = roky(v), vd = domy(v);
    const oRodine = O_RODINE.test(v);
    const casti = v.replace(/(?:po|před|od) svatb\p{L}+/gu, ' ').replace(/(?:jako|byl[ay]?|to byla?|i) (?:nejmladší |nejstarší |první )?(?:syn|dcera)(?!\p{L})/gu, ' ').split(/[,;:]|(?<!\p{L})(?:a|ale|když)(?!\p{L})/u);
    const vlastni = new Set(), cizi = new Set();
    for (const c of casti) for (const [znak, rx] of DEJE) {
      if (!rx.test(c)) continue;
      const oJinem = oRodine || (znak === '×' ? /(?<!\p{L})vdával(?!\p{L})/u.test(c) || /(?:vdával|ženil|svatb|provdal|oddával)\p{L}*\s+(?:\S+\s+){0,3}(?:syn|dcer|vnu|bratr|sest)/iu.test(c) || /(?<!\p{L})(?:syn|dcer|bratr|sest[rř]|vnu[kč])/iu.test(c.split(rx)[0]) : O_JINEM.test(c.replace(/(?:po|za) (?:své|svém|svého) \S+/u, '')));
      (oJinem ? cizi : vlastni).add(znak);
    }
    const vo = obecna(v);
    const dite = v.match(/(?:narodil|porodil|pokřtil|pokřtít|přišl)\p{L}*\s+(?:\S+\s+){0,4}?(?:syn|dcer)\p{L}*\s+(\p{Lu}\p{L}+)|(?:syn|dcer)\p{L}*\s+(\p{Lu}\p{L}+)\s+(?:\S+\s+){0,3}?(?:narodil|přišl)/u);   // „narodila se dcera Barbora“
    const jmeno = dite && (dite[1] || dite[2]);
    const jmenoDitete = jmeno ? new RegExp(`(?<!${P})${esc(jmeno.slice(0, Math.max(2, jmeno.length - 1)))}`, 'u') : null;
    const oDiteti = (x) => !!jmenoDitete && x.narozeni && x.rodina && jmenoDitete.test(x.text);
    const body = f.map((x) => {
      let b = spolecne(vk, x.kmeny).reduce((s, k) => s + vaha(k), 0);
      const r = spolecne(vr, x.roky).length;
      if (b) b += 1.5 * spolecne(vk, x.kmeny).length / x.kmeny.size;   // krátký fakt přesně o tomhle má přednost před dlouhým
      if (x.rodina && !vRodina) b -= 2;
      b += 2.5 * r + 2 * spolecne(vd, x.domy).length;
      const znakovy = '*×†'.includes(x.znak);
      if (znakovy) {
        if (vlastni.has(x.znak)) b += r || !vr.size || !x.roky.size || vlastni.size > 1 ? 4 : 0;
        else b = b >= 4 ? b - 2 : 0;
      } else if (vr.size && x.roky.size && !r) b = 0;   // jiný rok = jiná událost
      // datovaný fakt, se kterým má věta společná jen jména lidí a obcí, je nejspíš o něčem jiném
      const vzacna = spolecne(vk, x.kmeny).filter((k) => df.get(k) === 1).length;
      if (!znakovy && x.datovany && !r && !spolecne(vo, x.obecna).length && vzacna < 2 && !(x.rodina && (cizi.size || oDiteti(x)))) b = 0;
      if (oDiteti(x) && b > 0) b += 2;
      if (x.jmeno) b = /psa[ln]|psán|podepis|jmén|příjmen|říkal/iu.test(v) ? b + 1 : 0;
      return b;
    });
    const poradi = body.map((b, i) => [b, i]).filter(([b]) => b >= 4).sort((a, b) => b[0] - a[0] || a[1] - b[1]);
    const vyber = poradi.filter(([b], n) => n < 2 && (n === 0 || b >= poradi[0][0] * 0.85)).map(([, i]) => i);
    const oDitetiFakt = poradi.find(([, i]) => oDiteti(f[i]))?.[1];
    if (oDitetiFakt !== undefined && !vyber.includes(oDitetiFakt)) vyber.splice(vlastni.size ? 1 : 0, 1, oDitetiFakt);
    return vyber.sort((a, b) => a - b);
  });
}

/** Které z nalezených faktů stojí za číslo: narození, svatba a smrt osoby a k tomu nejvýš jedna datovaná událost z jejího
 *  života (koupě, stěhování, služba). Na větu jedno číslo, každý fakt jednou. */
export function podstatne(nalezene, fakta) {
  const skup = fakta.map(skupinaFaktu);
  const znak = fakta.map((t) => /^(?:\d\.?\s*|(?:nejspíš|pravděpodobně|snad|asi)\s+)?[*×⚭†]/u.test(t));
  const hlavni = (i) => ['narozeni', 'svatba', 'smrt'].includes(skup[i]) && (znak[i] || !skup.some((s, j) => s === skup[i] && znak[j]));
  const udalost = (i) => skup[i] === 'prace' && /^(?:\d{1,2}\. ?)?(?:\d{1,2}\. ?)?\d{4}/.test(fakta[i]);
  const uz = new Set(), skupinyUz = new Set();
  let jina = false;
  return nalezene.map((v) => {
    let i = v.find((x) => hlavni(x) && !uz.has(x) && (znak[x] || !skupinyUz.has(skup[x])));
    if (i === undefined && !jina) { i = v.find((x) => udalost(x) && !uz.has(x)); jina = i !== undefined; }
    if (i === undefined) return [];
    uz.add(i);
    skupinyUz.add(skup[i]);
    return [i];
  });
}

/** Text vyprávění s odkazy v markdownu; čísla faktů jako značka ⟦3⟧ (na HTML ji převede osoba.js). cislo(i) = číslo faktu na stránce. */
export function sOdkazy(text, pribuzni, fakta, cislo = (i) => i + 1) {
  const v = vety(text);
  const vloz = najdiJmena(text, pribuzni).flatMap((o) => [[o.od, '['], [o.do, `](${o.href})`]]);
  const f = podstatne(faktaVet(v.map((x) => x.text), fakta), fakta);
  const pouzite = new Set();
  v.forEach((x, i) => { for (const n of f[i].map(cislo).sort((a, b) => a - b)) { pouzite.add(n); vloz.push([x.do, `⟦${n}⟧`]); } });
  let out = '', od = 0;
  for (const [kde, co] of vloz.map((x, i) => [...x, i]).sort((a, b) => a[0] - b[0] || a[2] - b[2])) { out += text.slice(od, kde) + co; od = kde; }
  return { text: out + text.slice(od), pouzite };
}
