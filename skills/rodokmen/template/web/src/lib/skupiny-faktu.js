// Druhá část stránky osoby: fakta seskupená pod nadpisy (narození, svatba, rodina, práce a dům, smrt…).
// Nic se nevynechává ani nepřepisuje, jen řadí. Bez dat webu, aby šlo zkoušet samostatně (tests/osoba).

export const SKUPINY = [
  ['narozeni', 'Narození a křest'],
  ['svatba', 'Svatba'],
  ['rodina', 'Rodiče, děti a příbuzní'],
  ['prace', 'Práce, bydliště a majetek'],
  ['smrt', 'Smrt a pohřeb'],
  ['jmeno', 'Jak je psáno jméno'],
  ['ostatni', 'Další podrobnosti ze zápisů'],
];

const L = '(?<![\\p{L}])';   // začátek slova (\b neumí českou diakritiku)
const rx = (s) => new RegExp(L + '(?:' + s + ')', 'iu');
const SVATBA = rx('sňat|svatb|svatební|ohlášk|oddac|oddán|oddal|oddával|ženich|nevěst|(?:se |po)?oženil|(?:se |pro)?vdala|provd|souhlas(?:il|ila)? (?:se|k) sňatk');
const SMRT = rx('zemřel|úmrt|pohřb|pohřeb|zpopeln|urna|uložen[aý]?\\s+\\d|zaopatř|hrob');
const KREST = rx('křest|křti|křtěn|pokřt|naroz|narodil|kmotř|kmotr[ay]? \\d|porodní b[áa]b');
const PRIBUZNI = rx('syn|dcer|dět|dítě|vnuk|vnuč|vnouč|rodiče|otec|otce|matk|bratr|bratř|sest[rř]|sourozen|dvojč|manžel|vdov|ovdov|legitim|poručn|babičk|děd|příbuzn|švagr|neteř|synov');
const PRACE = rx('povolání|koupil|prodal|převzal|předal|zdědil|hospodař|grunt|sedl|chalup|domkář|podruh|výměn|výmin|mistr|bydl|žil[a]?|dům|domek|usedlost|sloužil|voják|úředník|v domácnosti|poddan|vyznání|sčítání|přihlášen|vystoupil|vyučen|úřední[ck]|rolník|rychtář|konšel|měšťan|soused|mlynář|kovář|švec|krejčí|zedník|tesař|truhlář|tkadlec|řezník|hostinsk|šenkýř|obchodník|kloboučník|kolář|bednář|zámečník|hudebník|učitel|kantor|pastýř|slouha|cestář|myslivec|nádeník|dělník|železničář|tovaryš|voj[ií]n|granátník|desátník|odveden|domov|selka|pomocník|rolnice|v penzi');
const KMOTR = /^(?:čast[ýá]\s+)?(?:kmotr|svěd(?:ek|kyně)|družb|družič)/iu;   // osoba sama byla kmotrem nebo svědkem u jiných

/** Skupina jednoho faktu (klíč ze SKUPINY). */
export function skupinaFaktu(fakt) {
  const f = String(fakt ?? '').trim();
  const zn = f.replace(/^(?:\d\.?\s*|(?:nejspíš|pravděpodobně|snad|asi)\s+)(?=[*×⚭†])/u, '')[0];
  if (zn === '*') return 'narozeni';
  if (zn === '×' || zn === '⚭') return 'svatba';
  if (zn === '†') return 'smrt';
  if (/^(?:(?:okolnosti zápisu|\d{4}):?\s*)?(?:v (?:zápis|křt|rejstřík|deník|matri)[\p{L}]*[^„]{0,45}\s+)?(?:psán|zapsán|uveden)[aoiy]?\s[^,;]{0,25}„/iu.test(f) || /^(?:příjmení |celým jménem |v zápisech „)/iu.test(f)) return 'jmeno';
  // úvod faktu (po první dvojtečku nebo prvních pár slov) řekne, o čem je; „1849 křest: …“, „okolnosti zápisu: 1870 svatba …“
  const t = f.replace(/^okolnosti zápisu:\s*/iu, '').replace(/^(?:u|při)\s+(křt|úmrt|svatb)/iu, '$1').replace(/^(?:\d{1,2}\.(?:[–-]\d{1,2}\.)?\s*)?(?:\d{1,2}\.\s*)?\d{4}\s*/u, '');
  if (/^(povolání|vyznání)/iu.test(t)) return 'prace';
  if (/^(křt(y|ů|u|ech) (dětí|dcer|syn|vnu)|děti|dítě|rodiče|syn|dcer|vnuk|vnuč|otec|matka|bratr|bratř|sest[rř]|sourozen|manžel|legitim)/iu.test(t)) return 'rodina';
  if (/^(?:kmotr[ay]?|kmotři)\s*(?:\d{4}\s*)?(?::|„|(?<=\s)\p{Lu})/u.test(t)) return 'narozeni';   // kmotři osoby („kmotři 1824: …“, „kmotr Jan Urban“)
  if (KMOTR.test(t)) return 'ostatni';
  if (/^zemřela?\s+(?:jako|ve?|na|po|\d)/iu.test(t)) return 'smrt';
  if (/^(?:odjezd|odjel|odešel|odešla|zpět|přistěhov|návrat|vrátil)/iu.test(t)) return 'prace';
  if (/^(?:pokřtěn|narozen|narodil)[aoyi]?\s+(?:se\s+)?(?:\S+\s+)?(?:syn|dcer|dvojč)/iu.test(t)) return 'rodina';
  if (/^(?:rodem |původem |od roku \d{4} |od \d[\d. ]+ )?(?:z|ze|ve?)?\s*\p{Lu}/u.test(t) && /^(?:rodem |původem |od |z |ze )/u.test(t)) return 'prace';
  const uvod = t.slice(0, 48);
  const kde = [['svatba', SVATBA], ['smrt', SMRT], ['narozeni', KREST], ['rodina', PRIBUZNI], ['prace', PRACE]]
    .map(([k, r]) => [k, uvod.search(r)]).filter(([, i]) => i >= 0).sort((a, b) => a[1] - b[1]);
  if (kde.length) {
    const [k] = kde[0];
    // „křtil syna“, „svatba dcery“, „zemřel syn“ nejsou události osoby samé, patří k rodině
    if (k !== 'prace' && k !== 'rodina' && PRIBUZNI.test(uvod) && !/^(sňat|svatba?:|svatba \d|křest)/iu.test(t)) return 'rodina';
    return k;
  }
  return PRACE.test(t) ? 'prace' : 'ostatni';
}

/** Fakta osoby po skupinách: [{ klic, nadpis, fakta: [text], cisla: [n] }], pořadí uvnitř skupiny zůstává. Čísla jdou po stránce od 1. */
export function skupinyFaktu(facts = []) {
  const m = new Map(SKUPINY.map(([k]) => [k, []]));
  for (const f of facts) m.get(skupinaFaktu(f)).push(textFaktu(f));
  let n = 0;
  return SKUPINY.map(([klic, nadpis]) => ({ klic, nadpis, fakta: m.get(klic), cisla: m.get(klic).map(() => ++n) })).filter((s) => s.fakta.length);
}

/** Čísla faktů na stránce v pořadí, v jakém jsou v datech: cislaFaktu(facts)[i] = číslo faktu facts[i]. */
export function cislaFaktu(facts = []) {
  const skup = facts.map(skupinaFaktu), cisla = [];
  let n = 0;
  for (const [k] of SKUPINY) skup.forEach((s, i) => { if (s === k) cisla[i] = ++n; });
  return cisla;
}

/** Text faktu do odrážky: bez technického „okolnosti zápisu:“ a s velkým písmenem na začátku. */
export function textFaktu(f) {
  const t = String(f).trim().replace(/^okolnosti zápisu:\s*/iu, '');
  return t.charAt(0).toLocaleUpperCase('cs') + t.slice(1);
}
