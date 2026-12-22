// Test stránky osoby: skupiny faktů (skupiny-faktu.js) a odkazy ve vyprávění (odkazy-pribehu.js).
// Z kořene repozitáře: node tests/osoba/test_osoba.mjs
import { cislaFaktu, skupinaFaktu, skupinyFaktu, textFaktu } from '../../skills/rodokmen/template/web/src/lib/skupiny-faktu.js';
import { faktaVet, pribuzniOsoby, sOdkazy } from '../../skills/rodokmen/template/web/src/lib/odkazy-pribehu.js';

let chyby = 0;
const ma = (nazev, ok, detail) => { if (!ok) chyby++; console.log((ok ? 'OK   ' : 'CHYBA ') + nazev + (ok || detail === undefined ? '' : `\n    ${JSON.stringify(detail)}`)); };

// 1. fakta po skupinách (druhá část stránky osoby)
for (const [cekam, f] of [
  ['narozeni', '* 1. 2. 1801 Lhota č. 5'], ['narozeni', 'nejspíš křest 3. 4. 1750 Lhota'], ['narozeni', '1801 křest: otec Jan Nový, sedlák; kmotr Petr Malý'],
  ['narozeni', 'kmotři 1801: Petr Malý, sedlák'], ['svatba', '1. × 5. 6. 1825 Lhota, Anna Malá'], ['svatba', 'okolnosti zápisu: 1825 svatba ve Lhotě; svědci Jan a Petr'],
  ['rodina', 'děti: Jan 1826, Marie 1828'], ['rodina', '1826 syn Jan pokřtěn 7. 8. ve Lhotě'], ['rodina', 'dcera Marie se provdala za Petra Malého'],
  ['rodina', '1830 pokřtěna dcera Anna; kmotra Eva'], ['prace', 'povolání: mlynář (1830)'], ['prace', 'sedlák ve Lhotě č. 5'], ['prace', 'z Horní Lhoty'],
  ['prace', '1830 koupil chalupu č. 5'], ['smrt', '† 1870 Lhota'], ['smrt', 'pohřben 3. 4. 1870'], ['jmeno', 'v zápisech psán „Johann Nowy“ (1801)'],
  ['smrt', 'zemřel jako vdovec po Anně Malé (zápis 1870)'], ['prace', '1. 11. 1900 odjezd ze Lhoty do Vídně'], ['ostatni', 'častý kmotr ve Lhotě'], ['ostatni', 'něco docela jiného'],
]) ma(`skupina: ${f}`, skupinaFaktu(f) === cekam, skupinaFaktu(f));
const vse = ['† 1870 Lhota', '* 1801 Lhota', 'okolnosti zápisu: 1870 pohřbil farář', 'xyz'];
ma('skupiny: žádný fakt se neztratí a jdou od narození', JSON.stringify(skupinyFaktu(vse).map((s) => [s.klic, s.fakta])) ===
  JSON.stringify([['narozeni', ['* 1801 Lhota']], ['smrt', ['† 1870 Lhota', '1870 pohřbil farář']], ['ostatni', ['Xyz']]]), skupinyFaktu(vse));

// 2. odkazy ve vyprávění: jména na osoby, čísla na fakta
const f1 = ['× 5. 6. 1825 Lhota, Anna Malá', '* 1. 2. 1801 Lhota č. 5', '† 3. 4. 1870 Lhota', '1840 koupil mlýn v Dolní Lhotě', 'sedlák ve Lhotě č. 5'];
const cis = cislaFaktu(f1);
ma('čísla faktů odpovídají pořadí na stránce', skupinyFaktu(f1).every((s) => s.fakta.every((t, i) => s.cisla[i] === cis[f1.findIndex((x) => textFaktu(x) === t)])), cis);
const rodina = {
  jan: { slug: 'jan', name: 'Jan Nový', father: 'otec', mother: null, spouse: 'anna', children: ['karel'], side: [{ name: 'Marie Nová (1803–1880)', text: 'Sestra Jana.' }] },
  otec: { slug: 'otec', name: 'Jan Nový', children: ['jan'] }, anna: { slug: 'anna', name: 'Anna Malá', children: ['karel'] },
  karel: { slug: 'karel', name: 'Karel Nový', children: [], spouse: null },
};
const odkaz = (t) => sOdkazy(t, pribuzniOsoby(rodina.jan, rodina), f1, (i) => cis[i]).text;
const bez = (t) => odkaz(t).replace(/⟦\d+⟧/g, '');
ma('jméno ve 7. pádě', bez('Vzal si ji. Žil s Annou Malou ve vsi.').includes('s [Annou Malou](/osoba/anna/) ve'), bez('Žil s Annou Malou ve vsi.'));
ma('křestní jméno po slově „syn“', bez('Pomáhal mu syn Karel.') === 'Pomáhal mu syn [Karel](/osoba/karel/).', bez('Pomáhal mu syn Karel.'));
ma('samotné křestní jméno bez příbuzenství se neodkáže', bez('Karel byl císař.') === 'Karel byl císař.');
ma('stejnojmenný otec: jen se slovem „otec“', bez('Jan Nový byl sedlák.') === 'Jan Nový byl sedlák.' && bez('Byl to syn, otec Jan Nový mu dal dům.').includes('otec [Jan Nový](/osoba/otec/)'), bez('Byl to syn, otec Jan Nový mu dal dům.'));
ma('sourozenec se neodkazuje', bez('Starala se o něj sestra Marie.') === 'Starala se o něj sestra Marie.');
ma('každý fakt má číslo jen jednou', (odkaz('Zemřel na jaře 1870. Zemřel doma.').match(/⟦/g) || []).length === 1, odkaz('Zemřel na jaře 1870. Zemřel doma.'));
ma('povolání bez data číslo nemá', !odkaz('Byl to sedlák ve Lhotě č. 5.').includes('⟦'), odkaz('Byl to sedlák ve Lhotě č. 5.'));
ma('ruční odkaz zůstane', bez('Vzal si [Annu Malou](/osoba/anna/).') === 'Vzal si [Annu Malou](/osoba/anna/).', bez('Vzal si [Annu Malou](/osoba/anna/).'));
const kam = (veta) => [...odkaz(veta).matchAll(/⟦(\d+)⟧/g)].map((m) => f1[cis.indexOf(+m[1])]);
ma('narození, svatba, smrt vedou na svůj fakt', kam('Jan se narodil v zimě 1801.')[0] === f1[1] && kam('Ve čtyřiadvaceti se oženil s Annou Malou.')[0] === f1[0] && kam('Zemřel na jaře 1870.')[0] === f1[2]);
ma('koupě mlýna vede na svůj fakt', kam('V roce 1840 koupil mlýn.').join() === f1[3], kam('V roce 1840 koupil mlýn.'));
ma('smrt někoho jiného nevede na jeho úmrtí', kam('Jeho otec zemřel mladý.').length === 0, kam('Jeho otec zemřel mladý.'));
const kam2 = (veta, fakta) => faktaVet([veta], fakta)[0].map((i) => fakta[i]);
const f2 = ['× 4. 4. 1903 Lhota, Anna Malá', '1903 sňatek 4. 4. ve Lhotě: ženich 27 let, svobodný', '12. 11. 1903 se mu ve Lhotě narodila dcera Eva', '1925 uveden jako zemřelý otec nevěsty Evy a jeho žena Anna Malá z Lhoty'];
ma('svatba i narození dítěte v jedné větě', kam2('Na jaře 1903 se vzali a na podzim se jim narodila dcera Eva.', f2).join() === [f2[0], f2[2]].join(), kam2('Na jaře 1903 se vzali a na podzim se jim narodila dcera Eva.', f2));
ma('společná jen jména nestačí', kam2('Později za ním přijela Anna Malá ze Lhoty.', f2).length === 0, kam2('Později za ním přijela Anna Malá ze Lhoty.', f2));
ma('věta bez opory nemá číslo', kam('Víc o tom nevíme.').length === 0);

console.log(chyby ? `${chyby} chyb` : 'Všechno prošlo.');
process.exit(chyby ? 1 : 0);
