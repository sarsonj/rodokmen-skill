# Sčítání lidu (sčítací operáty 1857–1921)

Sčítací arch zachycuje **celou domácnost v jednom domě k jednomu dni**: jména, vztah k hlavě domácnosti, data a místa
narození, náboženství, povolání, domovskou obec. Slovensko 1930: `portaly.md` → Slovakiana.

## Kdy sčítání použít
- **Narození, která ještě nejsou v archivu** (po ~1910, `matriky.md` → Lhůty): sčítání **1921** a 1910 je ukáže
  s datem a místem. Pak teprve žádost na matriční úřad s přesným datem (`archivni_dotazy.md`).
- **Složení rodiny:** sourozenci narození jinde, tchyně, výměnkáři, podruzi a čeledíni v domě.
- **Odkud kdo přišel:** od 1869 rodiště u každé osoby, 1921 i „od kdy bydlí v obci“; domovská obec vede k matrikám jinde.

Arch se psal z paměti, data bývají o rok i víc vedle. **Matrika má přednost**: rozdíl zapiš do poznámky osoby, narození
ze sčítání není `doc`. Příbuzenství ověř matrikou (tchyně mohla být podruhé vdaná).

## Ročníky
| rok | rozhodný den | co v něm je |
|---|---|---|
| 1857 | 31. 10. | německé formuláře, **jen rok narození** |
| 1869 | 31. 12. | rok narození (na Moravě i datum), náboženství, stav, povolání, **rodiště**, domovská příslušnost |
| 1880, 1890, 1900, 1910 | 31. 12. | jako 1869, i datum narození; formuláře česky nebo německy |
| 1921 | 15. 2. | 20 sloupců (vzor přepisu níže), i povolání k 16. 7. 1914 |
| 1930 | 1. 12. | jen Národní archiv na žádost, online ne |

U obce bývá dochovaný jen některý rok.

## Jak je sada uspořádaná
**Sada = obec × rok** (osada mívá vlastní, velká obec víc sad podle čísel popisných). Porta fontium ji dělí po domech,
jinde je to jedna řada snímků po domech. **Začni soupisem obce s rozpisem čísel** (bývá na prvním snímku), pak odhadni
snímek podle čísla domu – neprocházej celou obec. U každého domu je **sběrný arch domovní** (čp., majitel, byty)
a za ním **sčítací arch** pro každý byt, často na dvoustraně, na konci s podpisem hlavy domácnosti.

Červená čísla tužkou jsou statistické kódy, nepřepisuj je. Datum narození bývá psané svisle (výřez otoč o 90°). „Od kdy
bydlí v obci“ komisaři často vyplnili datem narození i u přistěhovalých.

## Kde jsou online
Hledej podle **soudního okresu**, ne politického (uvádí ho matriční zápis po 1870 nebo Wikipedie obce). Pro prohlížeč,
tempo, limity a ukládání snímků platí postup daného archivu v `portaly.md`; tady je jen to, co je u sčítání jinak.
Ověřeno 11/2026. Nevyzkoušený portál ověř a postup zapiš do `poznamky_pro_skill.md`.

| archiv | kde | jak |
|---|---|---|
| SOA Plzeň, SOkA západních Čech | Porta fontium | `portafontium.py scitani` |
| MZA Brno (Morava) | `www.mza.cz/scitacioperaty/digisada/search` | prohlížeč |
| SOA Třeboň (jižní Čechy) | `digi.ceskearchivy.cz` | prohlížeč; **jmenné rejstříky napříč archivem** |
| SOA Litoměřice (severní Čechy) | `digi.soalitomerice.cz` → **Operáty** | prohlížeč + `soal_zoomify.py` |
| ZA Opava (severní Morava, Slezsko) | `digi.archives.cz/da/` → **Sčítání** | prohlížeč |
| SOA Praha (střední Čechy) | eBadatelna → Archiválie, typ **Sčítací operáty** | prohlížeč; jen část obcí, hlavně 1869 |
| SOA Zámrsk (východní Čechy) | ARON má jen katalog **bez snímků** | FamilySearch, jinak dotaz na SOkA |
| AHMP (Praha) | ve starém katalogu nejsou, v `digi.ahmp.cz` neověřeno | místo nich `policie_prihlasky.py` (1850–1914) |

### Porta fontium – `tools/portafontium.py`
1. `scitani` vypíše soudní okresy a roky, `scitani "Neprochovy" "Plánice"` roky obce s počtem domů a id sady (najde
   i osadu vedenou pod jinou obcí a německý název). Bez okresu prochází všechny, asi 6 minut.
2. `domy <id sady>` – čísla popisná a id domu („1a“, „8_0001_1“ = další arch téhož čísla), na konci **tentýž dům v jiných letech**.
3. Dům se čte jako kniha: `info`, `snimek`, `link`, `svazek <id>`. Snímek 1 = sběrný arch, další = sčítací archy.

### SOA Třeboň
- **Začni jménem:** HLEDÁNÍ → Typ **Jmenné rejstříky** → Příjmení a **Typ materiálu: Sčítání lidu**. Prohledá celý archiv
  i bez obce a dá rok, lokalitu, **čp. a snímek**. Rejstřík nemají všechny sady – „nenalezeno“ nic nedokazuje.
- Podle obce: `https://digi.ceskearchivy.cz/<Obec>` → **SČÍTÁNÍ LIDU** → lupa u roku. Trvalý odkaz `…/<sada>/<snímek>`,
  rejstřík sady v záložce REJSTŘÍKY.
- Svazek: klíč `trebon_<sada>`, archiv (SOkA), soudní okres a inv. č. jsou v hlavičce okna.

### SOA Litoměřice
- Obec do pole **Místo / Lokalita** a **Enter v tom poli** (lupa nahoře filtry vymaže). Permalink `…/permalink?xid=<id>`.
- Snímek 1 je štítek sady. Adresy snímků zjisti úryvkem z `portaly.md`; mají cestu `…/ximage/operaty/zoomify/…` a stáhneš je
  `soal_zoomify.py "<celá adresa>" 2 pracovni/x.jpg` (2 na orientaci, 0 na čtení).

### ZA Opava
**Nejdřív si přečti `portaly.md` (ZA Opava) a drž se ho celého**, včetně podmínek archivu, o kterých rozhoduje uživatel.
- Obec do pole **Místo / Lokalita** a Enter v tom poli; po prvním hledání se formulář posune, zkontroluj, že obec není
  v poli „Číslo / Název arch. souboru“. Operáty bývají ve fondech okresních úřadů (NAD 158 Okresní úřad Hlučín).
- Ukládání celého snímku z mezipaměti Chromu u sad sčítání neověřeno.

### SOA Praha
`https://ebadatelna.soapraha.cz/pages/SearchArchivaliePage` → typ **Sčítací operáty** + obec. Snímky
`…/a/<archivalieId>/<snímek>` ukládej postupem pro archiválie, svazek klíč `ebad_a_<id>`.

### MZA Brno
Hledej v poli „Město/obec nebo část obce/osada“. Výsledek uvádí rok, **rozpis čísel popisných** (podle něj vyber sadu),
SOkA a kód sady. Detail `…/digisada/detail/<id>` má stejný prohlížeč i **denní limit snímků** jako matriky; snímek 1 je soupis.

### FamilySearch – kolekce 1930345
„Czech Republic Censuses and Inhabitant Registers, 1800–1990“, `https://www.familysearch.org/search/collection/1930345`:
4,9 milionu snímků, jména skoro neindexovaná. **Procházet všechny snímky** → okres → obec → rok → archivní číslo.
Chybějící roky zkus v Katalogu pod obcí („census, 1869–1921“). Přihlášení a ukládání: `portaly.md` → FamilySearch.

## Pasti
- **Osada pod jinou obcí nebo jiným soudním okresem** v různých letech – hledej i tam.
- **Přečíslování domů** (zvlášť po 1900): tentýž rod může být v jiném roce pod jiným čp.
- **Více bytů v domě** – rodina může být na dalším archu téhož čísla.
- **Chybějící rok nebo dům** zapiš do deníku jako negativní výsledek s rozsahem.

## Přepis, citace a zápis do dat
Jako u matriky (`SKILL.md`, Fáze 2, krok 5), rozdíly:
- **Jeden zápis na sčítací arch (byt)**, druh `S`, klíč `<obec>_scitani_<hlava domácnosti>_<rok>`, `datum` = rozhodný den,
  výřez celé strany, rámeček kolem všech řádků osob.
- **Klíč archu patří do `r` všech zapsaných osob z rodokmenu** (`zapis.py odkaz`), údaje do `f` („tkadlec v Horní Lhotě
  čp. 12 (1921)“). Ostatní členy domácnosti jen do přepisu, případně do `SIDE`.
- Svazek ručně (kromě Porta fontium): `archiv` = archiv a fond, `svazek` = „Sčítání lidu 1921, soudní okres Holice, Horní
  Lhota čp. 12“ (i inv. č. nebo karton), `url` = stránka sady.
- `cs`: souvislý text pro rodinu; vysvětli staré pojmy (domkář, výměnkář, podruh, domovská obec).

`orig` v `prepisy.json`: jedna osoba = jeden řádek, sloupce v pořadí archu oddělené „|“ (sčítání 1921, údaje smyšlené):
```
[Arch] Sčítací arch pro bytovou stranu: Novák Jan, tkadlec. Země: Čechy, soudní okres: Holice, obec: Horní Lhota, čp. 12, byt 1
[Sloupce] pořadí | příjmení | jméno | poměr k majiteli bytu | pohlaví | rodinný stav | narozen | rodiště a) obec,
  b) soudní okres, c) země | od kdy bydlí v obci | domovská příslušnost | národnost | náboženství | čtení a psaní |
  povolání: druh, postavení, závod | 16. 7. 1914: činný?, druh, postavení | poznámka
[1] Novák | Jan | majitel bytu | mužské | ženatý | 3. března 1885 | a) Horní Lhota, b) Holice, c) Čechy | od narození | …
[Podpis] V Horní Lhotě dne 17. února 1921, Novák Jan; sčítací komisař […]
```
Starší ročníky stejně, podle hlavičky jejich archu.
