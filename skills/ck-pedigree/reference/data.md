# Formát dát projektu

Všetky dáta sú v `data/`. Web sa z nich generuje (`npm run data`), nikdy needituj `web/src/data/site.json` ručne.
Po zmenách spusti `python3 -I tools/kontrola.py` a `python3 -I tools/kontrola_plus.py` (pozri Kontroly dát na konci).
Ukážku vyplnených dát má `SKILL_DIR/template/ukazka/`.
Položky do JSON súborov pridávaj a meň cez `python3 -I tools/zapis.py` (zachová formát súboru, pozri SKILL.md).

## `osoby.py` – predkovia
Kekulého čísla: 1 = východisková osoba, otec osoby n = 2n, matka = 2n+1.
| číslo | kto |
|---|---|
| 1 | východisková osoba (pri žene `sex="F"`) |
| 2, 3 | otec, matka |
| 4–7 | starí rodičia (4, 5 otcovi rodičia; 6, 7 matkini) |
| 8–15 | pradedovia a prababky = **8 rodov** (`LINES`) |
| 16–31, 32–63 … | každá ďalšia generácia dvojnásobok |

Otec predka 22 je 44, matka 45; dieťa predka 45 je 22 (45 // 2). Muži majú párne čísla.

```python
P = {
 8: dict(n="Jan Novák", y="1890–1944", st="doc",
         f=["* 14. 2. 1890 Holice čp. 112", "kováč", "× 20. 6. 1919 Holice Josefa Pokorná", "† 1944 Holice"],
         r=["holice_krest_jan_novak_1890", "holice_snatek_jan_novak_josefa_pokorna_1919"],
         note="Prečo neistota / rozpor / odkiaľ údaj"),
 9: dict(n="Josefa Pokorná", y="* 1895", st="doc", f=[...], r=[...]),
 33: dict(n="otec neuvedený", st="unk", f=[], note="Nemanželský syn; otec v matrike nie je uvedený."),
}
```
- `n` meno (ženy rodným priezviskom), `y` roky pre prehľady (`"* 1895"`, `"1890–1944"`, `"asi 1720–1785"`, `"1680 – pred 1740"`,
  `"† 1940"` keď poznáme len úmrtie; nič nevieme → `""`).
- `f` fakty: začínajú `*` (narodenie), `×` (sobáš), `†` (úmrtie) alebo sú voľný text (remeslo, bydlisko).
  Názvy obcí vo faktoch používa mapa (`mista.json` → `re`).
  Sobáš menuje partnera (`× 1919 Holice Josefa Pokorná`); `kontrola.py` hlási, keď žiadny sobáš nemenuje osobu
  na susednom čísle (manžel 2k, manželka 2k+1, aj cez `SAME`). Pri `doc` hlási `čp.`, ktoré nie je v žiadnom citovanom
  zápise (`shrnuti`, prepis) ako číslo domu (`čp. 23`, `No 23`, `N. 23`, `[Dom] 23` (staršie `[Dům] 23`), `č. d. 23`, `z Ostřetína 23`; dátum, vek ani
  číslo zápisu, strany či snímky neplatí); číslo prevzaté odinakiaľ označ vo fakte zdrojom: `* 1862 Ostřetín čp. 23 (podľa stromu)` (staršie „podle stromu“).
- `ged`, `uid` – ID osoby v pôvodnom strome (GEDCOM z MyHeritage…) a jeho `_UID`; dopĺňa `ged_import.py`
  (`--osoby`, `--ged-id`) alebo `zapis.py ged`, ručne ich nemeň.
- `r` kľúče zápisov zo `zaznamy.json`; pridávaj ich `python3 -I tools/zapis.py odkaz <číslo> <kľúč> [<kľúč> …]` (pri `SIDE`
  namiesto čísla časť mena) – nástroj zachová zvyšok súboru a overí, že zápis existuje. `st` pozri `matriky.md`: `doc` prečítané v matrike, `prob` pravdepodobné,
  `fam` od rodiny (aj strom, ktorý si rodina vedie sama, napr. GEDCOM z jej MyHeritage), `mh` cudzí strom z internetu, `unk`.
- **Pre web (ck-pedigree):** `souhrn="…"` – krátky text pre rodinu (2–5 viet: kto to bol, kde žil, čo je zaujímavé);
  na stránke osoby je hore namiesto poznámky, poznámka ide do „Podrobnosti zo zápisov“. Pri nových zisteniach ho aktualizuj.
  `cz="…"` – česká podoba mena, keď je `n` v tvare zo zápisu (latinsky, nemecky: `n="Matthaeus Novack"`, `cz="Matouš
  Novák"`); `varianty=[…]` – ďalšie tvary mena v zápisoch (web ich ukáže, hľadanie a kontroly ich poznajú).
  `hore=["* 1850 Holice", "† 1900 Holice"]` – ručná oprava hornej časti stránky (inak ju vyberie `tools/vitalne.py`).
  `note` môže byť aj zoznam oddielov `[("Pôvod", "text"), ("Otvorené otázky", ["odrážka", "odrážka"])]`.
- `istota=dict(krest=…, narozeni=…, snatek=…, umrti=…, otec=…, matka=…)` – (ck-pedigree) píš pri každom náleze; iné kľúče
  nie sú (`kontrola_plus.py` ich hlási ako chybu – pozor, `uloha.py` má úlohy `krst`, `sobas`, `umrtie`): istota **jednotlivých**
  údajov tými istými hodnotami ako `st`. `st` hovorí o osobe ako celku, `istota` o tom, čo presne je doložené – napr.
  krst doc, ale otec len prob. `otec`/`matka` = istota väzby dieťa → rodič (číta ju `kontrola_plus.py` a `uloha.py`).
  Doložený údaj neprenášaj na celú vetvu: doložený praprarodič za neistým spojením je stále neistý predok.
- `LINES = {8: ("Novákovci", "Kováči z Holíc…"), …}` – len čísla 8–15; názov rodu = priezvisko v množnom čísle. Vyplň hneď, ako poznáš pradeda alebo prababku – bez LINES web neukáže rody a nepríde rada k príbehu.
- `SIDE` – súrodenci a ďalší príbuzní: `dict(k=<číslo predka>, n="Josef Novák (1865–1920)", t="text", r=[kľúče])`.
  Nepovinne `id="s_marta"` (odkaz z `RODINY`), `sex="M"` alebo `"F"` (pohlavie v GEDCOM; inak sa odhadne z textu „syn/dcera/bratr/sestra“, alebo `U`),
  `cz`, `varianty` ako pri osobe (alternatívne mená v GEDCOM). Na webe sa `id` a `sex` neukazujú.
- `RODINY` – (nepovinné, ck-pedigree) rodiny, ktoré z čísel osôb nevyplynú; len pre export do GEDCOM:
  `RODINY = [dict(husb=2, wife="s_marta", deti=["s_lida", "s_hana"]), dict(husb=1, wife="s_vera", deti=[], rozvod=True, misto="Holice")]`.
  `husb`, `wife` a `deti` sú čísla osôb z `P` alebo `id` zo `SIDE`; `rozvod=True` pridá rozvod (`DIV`), `misto` je miesto sobáša.
  Rodina s dvojicou, ktorá už rodinu má (napr. 2 × 3), sa nezdvojí, len sa do nej doplnia deti. `kontrola.py` hlási chybou
  neznáme číslo osoby, neznáme `id` a duplicitné `id` v `SIDE`, `sex` mimo M/F upozorní.
- `ISSUES` – dvojice `("Otázka", "Vyriešené: … / Hypotéza: … / Otvorené: …")` → stránka „Čo hľadáme“ (vyriešené sa skryjú;
  staršie české „Vyřešeno:“ tiež). Odpoveď „Priorita 1: …“ (2, 3) dá otázku aj na úvodnú stránku.
  Ide na web – nepíš sem citlivé veci (príčiny úmrtia, rodinné spory) bez súhlasu.
- `HYPOTEZY` – `dict(rod=8, nadpis="…", text="…", polozky=[("meno", "text")], zaznamy=[kľúče])` → stránka rodu.
- `SAME = {350: 140}` – predok, ktorý je v rodokmeni dvakrát (alias → hlavné číslo; alias v `P` môže mať `f=["TÁ ISTÁ OSOBA ako 140"]` (staršie `"TÁŽ OSOBA jako 140"`)).

## `zaznamy.json` – zápisy
```json
[{"klic": "holice_krest_jan_novak_1890", "svazek": "1a0b2337", "snimek": 57, "druh": "N",
  "datum": "14. 2. 1890", "nazev": "Krst Jana Nováka",
  "shrnuti": "Jan, syn Václava Nováka, kováča v Holiciach čp. 112, a Barbory rod. Malej z Ostřetína.",
  "odkaz": "https://aron.vychodoceskearchivy.cz/apu/…/dao/…/file/…"}]
```
- `klic`: malé písmená bez diakritiky, `obec_druh_kdo_rok` (druh: krest, snatek, umrti, index, scitani…). Je to aj názov obrázka.
- `druh`: N, O, Z, I (index/register), S (sčítanie), J (iný prameň).
- `datum` v bežnom zápise („14. 2. 1890“, „3/1867“, „1797“) – web podľa neho radí.
- nepovinné (ck-pedigree) `strana` (strana / fólio, napr. „s. 52“) a `ucastnici` (osoby a roly v zápise) – pozri
  „Účastníci zápisov a prípady kandidátov“ na konci; na web ani do GEDCOM-u nejdú.

## `svazky.json`
`{"1a0b2337": {"archiv": "SOA Zámrsk – Sbírka matrik…", "portal": "ARON", "svazek": "N Holice 1880–1900, sign. …",
"popis": "obce", "url": "odkaz na svazek"}}` – pri ARON zapisuje `aron_img.py <apu> svazek`.

## `prepisy.json`
`{"<klic>": {"orig": "[Dátum] 14. februára 1890\n[Dom] 112\n[Otec] …", "cs": "Slovenský preklad celou vetou…"}}`
- `orig` verný prepis po stĺpcoch, `[Názov stĺpca]` v hranatých zátvorkách, neisté „(?)“, nečitateľné „[…]“, skratky ponechať.
- `cs` zrozumiteľný preklad pre rodinu, po slovensky (staršie zápisy majú preklad český; názov poľa ostáva `cs`); vysvetli staré pojmy (domkár, podruh).

## `zvyrazneni.json`
`{"<klic>": {"boxes": [[x0, y0, x1, y1]], "status": "ok", "note": ""}}` – zlomky šírky/výšky obrázka `vyrezy/<klic>.jpg`.
Zapisuje `ramecek.py`. Rámček má obopnúť celý čítaný zápis (nie len meno).

## `mista.json`
`{"Holice": {"re": "Holic", "dotaz": "Holice, Česko", "lat": 50.066, "lon": 15.986}}` – `re` je regulárny výraz hľadaný
vo faktoch osôb (kmeň slova, aby sedelo skloňovanie: „Holic“ nájde Holice aj v Holicích). Spravuje `mista.py`.
Pozor na kolízie (Hradec Králové × Nový Hradec Králové – použi `(?<!Nový )Hradec`; krátke mená ako `\bBuku?\b`).
Hypotéza: `"hypoteza": true, "rod": 8`. Keď OpenStreetMap obec nenájde („Žár“, malé osady), skús tretí parameter – dotaz: `mista.py pridej "Žár" "Žár" "Žár, Zdíkov, okres Prachatice"`
alebo dotaz s väčšou obcou či okresom. Pri **viacznačných názvoch** (Podolí, Dub, Lhota) vezme OpenStreetMap ktorúkoľvek dedinu
(„Podolí, Česko“ = Podolí u Brna) – v poslednom stĺpci výpisu skontroluj okres a daj dotaz so susednou obcou
(`mista.py pridej "Podolí" "Podol" "Podolí, Odlochovice"`). Miestopis najlepšie pozná rodina – keď si nie si istý, opýtaj sa.
`mista.py` hľadá len sídla a pod zoznamom upozorní, keď našiel niečo iné než obec (bar, ulicu) alebo keď je nový bod
viac než 50 km od všetkých ostatných miest projektu (pravdepodobne iná obec rovnakého mena). Kontrola mapy (`kontrola.py`) pri
predkoch bez obce vypíše v hranatých zátvorkách slová z faktov, ktoré vyzerajú ako obec. Keď je obec v `mista.json`,
len ju výraz `re` nechytí v skloňovanom tvare („v Přesece“ × `Přesek`) – uprav výraz (`Přese?[kc]`).

## `dokumenty.json` – rodinné fotky a dokumenty na webe
`[{"img": "foto_svatba_1919", "popis": "Svatba Jana a Josefy, Holice 1919.", "osoby": [8, 9]}]` – `popis` je na webe
vidieť ako popisok, vyplň ho (rovnako ako `t` pri bočných príbuzných).
Obrázok ulož cez `vyrez.py dokumenty/<sken>.jpg foto_svatba_1919` (vznikne `vyrezy/` aj `zdroje/`).

## `web.json` – nastavenie webu
Pozri `web.md`.

## Markdown poznámky
- `research_log.md` – tabuľka `| # | dátum | zdroj | rozsah | hľadané | výsledok | citácia |`, nové riadky na koniec, aj negatívne.
  Web ju zobrazuje ako „Výskumný denník“.
- `zajimavosti.md` – `## Nadpis` + text, odkazy `[Meno](/osoba/<slug>/)`.
- `pribeh.md` – „Príbeh <hlavného rodu>“: frontmatter `title`, `lead` + kapitoly `##`; keď súbor neexistuje,
  položka menu sa skryje. Ako písať: `pribehy.md`.
- Poznámky pre Clauda v markdowne píš ako `<!-- … -->` – na web nejdú.
- `archivni_dotazy.md`, `udaje_od_rodiny.md` – voľný text.

## Odkazy na osoby (slug)
Slug = meno bez diakritiky + rok, napr. `jan-novak-1890`; pri kolízii pridá číslo osoby. Presné slugy po `npm run data`
v `web/src/data/site.json` (`people`). Pri premenovaní osoby sa slug zmení – oprav odkazy v textoch.

## Import rodinného stromu (Fáza 1)
- **GEDCOM** (`.ged`, export z MyHeritage/Geni/FamilySearch): `python3 -I tools/ged_import.py dokumenty/strom.ged "Meno Priezvisko"`
  vypíše predkov s číslami, všetky udalosti a poznámky a **poradovník zápisov** (najmladšia známa udalosť pri každom predkovi,
  a či už je v archíve). `--osoby` dá kostru pre `osoby.py`. Poznámky v strome bývajú plné rodinných historiek –
  prečítaj ich a vyťaž do `udaje_od_rodiny.md`.
- **Väzba na pôvodný strom** (pre neskoršie zlúčenie s MyHeritage): kostra z `--osoby` má pri každej osobe `ged="@I…@"`
  (ID v strome) a `uid` (`_UID`) – **nemaž ich**, ani pri úpravách osoby. Pôvodný `.ged` nechaj v `dokumenty/` a do
  `data/STAV.md` zapíš jeho názov a dátum stiahnutia. Projekt, ktorý strom importoval skôr (bez `ged`):
  `python3 -I tools/ged_import.py dokumenty/strom.ged "Východisková osoba" --ged-id` – rovnaké číslo = rovnaká osoba, nástroj
  overí meno (aj priezvisko po sobáši z „vyd.“ alebo staršieho „provd.“) a rok narodenia (±1). Zhody zapíš pridaním `--zapsat`; nezhody ukáž
  používateľovi (iná osoba v strome, alebo len iný pravopis?) a potvrdené zapíš `python3 -I tools/zapis.py ged <číslo> <@I…@> [<uid>]`.
  Novo zistení predkovia `ged` nemajú – to je v poriadku, pri zlúčení budú nové osoby (`kontrola.py` ich vypíše ako informáciu).
- Starší strom z **Brother's Keeper** (kódovanie ANSI a české a slovenské dátumy „SRPEN 1945“, „AUGUST 1945“ nástroj prevedie sám): miesta tam bývajú
  v 6. páde („Táboře“) – do `osoby.py` ich prepíš do 1. pádu. Koreňom takého stromu často nie je používateľ, ale jeho
  deti (oba rody) – východiskovú osobu preto vyber menom.
- **Záloha stromu z MyHeritage** (ZIP so súborom `<strom>.ftb` a priečinkom `Photos/` – databáza, nie GEDCOM): rozbaľ do
  vlastného priečinka v `dokumenty/` (býva veľký – daj ho do `.gitignore`), potom
  `python3 -I tools/ftb_export.py <strom.ftb> dokumenty/strom.ged "Meno Priezvisko" <rok narodenia> pracovni/prima_linie.md [priečinok s Photos]`.
  Vznikne GEDCOM pre `ged_import.py` (bez adries, e-mailov a telefónov) a prehľad priamej línie s **pôvodom údajov** – pri každej
  osobe, z ktorých cudzích stromov (Smart Match) či zdrojov jej údaje prišli. Osoba bez cudzej citácie = `fam`, doložená len
  cudzími stromami = `mh`. V prehľade sú aj pripojené skeny (odpisy matrík, parte, domovské listy) – prečítaj ich, bývajú to
  najcennejšie rodinné doklady.
- Údaje zo stromov (aj Smart Match) sú len vodidlo k zápisu – dátum a číslo domu ťa dovedú na stránku, ale **mená vždy
  over v zápise** (skutočná chyba: „sobáš“ zo Smart Match bol iný pár z rovnakého domu).

## Export do GEDCOM
`python3 -I tools/ged_export.py` → `pracovni/rodokmen.zip`: `rodokmen.ged` (GEDCOM 5.5.1, UTF-8) a priečinok `media/`
s výrezmi zápisov, rodinnými fotkami a portrétmi (dokument s „portrét“ v názve a jednou osobou je jej hlavná fotka). ZIP sa **rozbalí** (`rodokmen.ged` a `media/` vedľa seba) a importuje
sa `.ged` – obrázky si program načíta podľa relatívnych ciest (Gramps áno, **Family Tree Builder nie**). **Na import
rovno použi `--slozka`**: nástroj zapíše rozbalený priečinok `pracovni/rodokmen/` (s `--koren 3`
`pracovni/rodokmen_koren3/`), ZIP nevznikne a cesty k obrázkom sú **absolútne** – Family Tree Builder ich načíta.
Priečinok pred importom nepresúvaj (po presune export zopakuj). Výrez zápisu je v citácii pri udalosti a so `--slozka`
aj priamo pri osobe (FTB obrázky z citácií zahodí – formulár citácie pole pre obrázok nemá). So `--slozka` je navyše
zdrojom jeden zápis (titul „zápis, zväzok, snímka“, archív zväzku) s výrezom – FTB ho ukáže v „Zdrojích fotografií“;
bez `--slozka` je zdrojom zväzok. Súbor v priečinku je UTF-8 s BOM a CRLF – bez BOM FTB zle prečíta cestu
s diakritikou a obrázky nenačíta. Obrázky v priečinku sú v plnom rozlíšení zo `zdroje/` (inak `vyrezy/`),
`--plne-rozliseni` je pri `--slozka` zbytočné. Portrét je v priečinku aj osobnou fotkou FTB (okienko osoby v strome):
dvojice `OBJE` s `_PRIM_CUTOUT`/`_CUTOUT`/`_PARENTRIN`, čísla fotiek `MH:P500001…` a `RIN MH:I<číslo>` pri osobách; `_PHOTO_RIN` a `_FILESIZE` má každý obrázok (inak ich
FTB nenačíta).
- **MyHeritage s obrázkami:** len cez desktopový **Family Tree Builder** (zadarmo): export s `--slozka`, File → Import GEDCOM →
  `rodokmen.ged` z toho priečinka (z ručne rozbaleného ZIPu FTB obrázky nenačíta – „Failed to Load Image“) → nový projekt (alebo „Merge into project“), **FTB reštartovať** (obrázky vidno až po reštarte), skontrolovať fotky pri osobách, potom **Sync** – strom aj obrázky
  sa nahrajú na web. Web MyHeritage prijíma len `.ged` (ZIP odmietne) a obrázky z GEDCOM nenačíta nikdy (súbor
  obsahuje len odkazy na ne); nahratie len `.ged` na web = strom bez obrázkov, fotky potom len ručne.
  Pre MyHeritage exportuj s **`--cp-v-miste`**: číslo domu ide aj do miesta udalosti („Holice čp. 112, okres …“),
  lebo adresu (`ADDR`) pri narodení, sobáši a úmrtí MyHeritage nezobrazí (jeho vlastné stromy majú číslo domu
  v mieste, napr. „Obora č.21“). Každý dom je potom pre MyHeritage samostatné miesto (rozpoznanie miesta a mapa ho
  môžu vynechať) – preto to nie je predvolené; bez voľby je čp. len v adrese (Gramps ju zobrazí).
- **Gramps:** importovať rozbalený `.ged`.
Voľby: `--url`, `--ciste` (pozri nižšie), `--bez-obrazku` (len `pracovni/rodokmen.ged`), `--plne-rozliseni` (aj výrezy zo `zdroje/`), `--vystup <súbor>`,
`--koren <číslo>` (len táto osoba a jej predkovia, napr. `--koren 3` = mamina strana ako samostatný strom; čísla osôb
ostanú, aliasy `SAME` z inej vetvy sa priberú aj s predkami; predvolený súbor `pracovni/rodokmen_koren3.zip`).
Existujúci súbor nástroj neprepíše (len s `--prepsat`), do `web/` nezapíše a stráži príponu (`.zip`, s `--bez-obrazku` `.ged`).
Pri `--slozka` nahradí `--prepsat` len `rodokmen.ged` a `media/`; priečinok s inými súbormi neprepíše nikdy.
- Rodiny sa odvodzujú z čísel (otec 2k, matka 2k+1), aliasy `SAME` sú jedna osoba, zástupní rodičia („otec neuvedený“, „matka neuvedená“, staršie „otec neuveden“)
  sa neexportujú. Fakty sa prevádzajú na udalosti: `*`, `×` (sobáš v rodine), `†`; dátum do tvaru GEDCOM (`asi`/`okolo` → ABT,
  `pred`/`před` → BEF, `po` → AFT, `medzi`/`mezi … a …` → BET), obec podľa `mista.json` (názov z OpenStreetMap a súradnice),
  `čp.` do adresy, zátvorky do poznámky. Ostatné fakty sú povolanie alebo poznámka. `SIDE` → poznámka pri osobe,
  stav `st` → kvalita citácií a poznámka „Pôvod údajov“. `LINES`, `ISSUES` a `HYPOTEZY` sa neexportujú.
- **Boční príbuzní v rodinách:** `SIDE` sa z textu zaradí do rodiny („syn/dcéra/dieťa … (N)“, aj české „dcera/dítě“ = dieťa osoby N, pri predkovi v rodine
  s partnerom N^1; „brat/sestra/súrodenec … (N)“, aj české „bratr/sourozenec“ = súrodenec osoby N) a v súbore je ako osoba; neistý vzťah („možno“, „snáď“, „kandidát“,
  „nevlastný“, „?“ a české „možná“, „snad“, „nevlastní“) sa nepripojí a ostane poznámkou pri osobe. Výslovne cez `RODINY` (pozri vyššie). Žijúci a nedávno zomretí
  sú chránení aj tu; s `--koren` idú rodiny z `RODINY` len tie, v ktorých je niekto z vybranej vetvy. S `--rozdil` sa
  boční príbuzní do rodín nezaraďujú.
- **`--url`:** každý zápis z matriky je samostatný zdroj s odkazom na snímku: citácia má `PAGE` = adresa snímky (pole `odkaz`
  zápisu, inak `url` zväzku) a zdroj sa volá „<názov zápisu> — <adresa>“ – MyHeritage ukáže odkaz priamo v profile osoby.
  Bez voľby sa nič nemení.
- **`--ciste`:** čistý export – bez poznámok (`NOTE`), udalosti len s dátumom a miestom (a len keď ich poznáme), bez bočných
  príbuzných s neistým vzťahom (do súboru len tí, čo sú zaradení do rodiny). Ochrana žijúcich ostáva.
- **Alternatívne mená a poznámka:** `cz` a `varianty` (pri osobe aj v `SIDE`) → ďalší `NAME` s `TYPE aka`; prívlastok „starší / st. /
  mladší / ml.“ ide do `NSFX`, nie do priezviska. `note` po oddieloch sa do `NOTE` zapíše ako prostý text „Nadpis: text …“.
- **`ged_potomci.py`:** z hotového `.ged` vyberie osobu a všetkých jej potomkov (aj s manželmi a manželkami):
  `python3 -I tools/ged_potomci.py pracovni/rodokmen.ged 16 pracovni/potomci.ged` (číslo osoby alebo `@I16@`; `--bez-partnerov` = len
  pokrvní potomkovia). Vstup je `.ged` (export s `--bez-obrazku`, alebo `rodokmen.ged` z priečinka po `--slozka`); z rodín ostanú len tie,
  v ktorých je rodičom potomok, zdroje len tie, na ktoré sa vybrané osoby odvolávajú.
- Pramene: zväzok = `SOUR` (archív ako `REPO`), zápis = citácia so snímkou, zhrnutím, prepisom a výrezom. Zápis sa cituje
  pri udalosti len pri zhode druhu a roku – krst syna v `r` otca nie je otcovo narodenie, ten sa cituje pri osobe.
- **Súkromie:** žijúci (poznámka „Žijúci…“/„Žijúca…“, staršie „Žijící…“, bez úmrtia a narodení v posledných 100 rokoch) a zomrelí pred menej ako 30 rokmi
  ostanú len ako „Žijúca osoba“, resp. „Chránená osoba“ pri zomrelých (väzby bez údajov, fotiek a zápisov). Pri ľuďoch z posledných ~100 rokov sa vynechá poznámka
  a príčina úmrtia, boční príbuzní z toho obdobia a dokumenty s chránenou osobou tiež. Zápis, v ktorom je aj chránená osoba,
  ide bez obrázka a prepisu – súhrn ho vypíše na kontrolu. `udaje_od_rodiny.md` sa neexportuje.
- **Pred exportom sa vždy opýtaj, či má export obsahovať aj žijúce osoby** (a kam súbor pôjde). Vysvetli rozdiel:
  bez nich sú žijúci a nedávno zomrelí len „Žijúca / Chránená osoba“ (údaje si používateľ doplní ručne); s nimi (`--zijici`) sú
  v súbore ich mená, dátumy, miesta, poznámky aj fotky. Nahratím do cudzej služby (MyHeritage, Ancestry…) ich dostane
  aj tá služba – pri vlastnom strome ich MyHeritage ostatným skrýva, ale dáta u nej budú. Predvolená odpoveď je „nie“;
  `--zijici` použi len na výslovné „áno“ a pripomeň súhlas dotknutých (`soukromi.md`). Na web taký súbor nepatrí.
  Keď projekt leží v priečinku synchronizovanom do cloudu (Google Disk, OneDrive, Dropbox), povedz, že súbor so žijúcimi
  dostane aj ten cloud, a ponúkni jeho zmazanie po nahratí.
- Prejdi s používateľom súhrn na konci (chránení, vynechaní, chýbajúce obrázky, dátumy, ktoré nešlo previesť) skôr, než
  súbor nahrá. Nahratie GEDCOM na web MyHeritage vytvorí **nový samostatný strom** (s existujúcim sa nezlúči).

### Zlúčenie so stromom na MyHeritage (rozdielový export)
Keď má používateľ vlastný strom na MyHeritage (stiahnutý `dokumenty/strom.ged`) a chce doň dostať, čo skill zistil,
**neposielaj celý export** – vznikol by druhý strom alebo stovky duplicít. Postup:
Celé zlúčenie ide cez **Family Tree Builder** (FTB) synchronizovaný so stromom na MyHeritage – web MyHeritage
GEDCOM do existujúceho stromu nezlúči a obrázky nenačíta.
1. **Čerstvý GEDCOM z FTB:** používateľ vo FTB otvorí synchronizovaný projekt (predtým Sync) → Soubor → Export GEDCOM
   → uloží do `dokumenty/` ako `strom_<datum>.ged` (ID a `_UID` sú rovnaké ako v exporte z webu). Starší strom
   nepozná osoby pridané medzitým (Smart Match) a vznikli by duplicity; nástroj na strom starší ako týždeň upozorní.
   Väzba osôb na strom (`ged` pri osobách, pozri Import rodinného stromu): `ged_import.py dokumenty/strom.ged "Východisková osoba"
   --ged-id --zapsat`; nezhody prejdi s používateľom.
2. `python3 -I tools/ged_export.py --rozdil dokumenty/strom.ged --slozka --cp-v-miste` → `pracovni/rozdil/`
   (`rodokmen.ged` + `media/`) a **prehľad `pracovni/rozdil_zmeny.md`**. V súbore sú **nové osoby** (bez `ged`)
   a **kotvy** – osoby zo stromu, ku ktorým sa nové pripájajú (rodičia, dieťa, partner); kotva má meno (aj `_MARNM`) a dátumy
   prevzaté zo stromu, aby ju FTB v Kontrole duplicit našiel. Osoby zo stromu s novými zápismi a obrázkami sú len
   v prehľade; so **`--se-zmenenymi`** idú aj do súboru (každá = jedno spojenie navyše – ponúkni podľa počtu).
   Kotva má meno a dátumy zo stromu aj pri chránenej osobe – vracia len to, čo strom už má; z projektu pri nej nič nie je.
3. **Prejdi s používateľom prehľad pred importom**, hlavne „POZOR“: nová osoba na mieste, kde strom už niekoho má
   (výskum našiel iného predka → po importe rozhodnúť vo FTB; tá istá osoba inak zapísaná → `zapis.py ged <číslo> <@I…@>`
   a export zopakovať), a rozpory dátumov (strom × doložený zápis).
4. Používateľ vo FTB (vopred Soubor → Záloha): Import GEDCOM → **Merge into project** do synchronizovaného projektu →
   reštart FTB → spojiť kotvy podľa prehľadu: prehľad uvádza **dvojice ID** (importovaná osoba dostane vo FTB ID podľa
   poradia v súbore 1, 2, 3…, originál má ID zo stromu 500…). Nástroje → Kontrola duplicit so zníženou citlivosťou
   (~40 %) nájde väčšinu kotiev (overené 8 z 10) – spájať len dvojice z prehľadu, ostatné nálezy nie (pri nových osobách
   s upozornením „nespájajte“). Kotvy, ktoré kontrola nenájde, spoj ručne (importovanú kotvu spoznáš podľa nových
   rodičov alebo detí z prehľadu, originál ich nemá) → Sync.
   FTB pri importe nič sám nespojí (overené: ani podľa `_UID`), spojenie kotiev je vždy ručné.
5. Po Sync znova Export GEDCOM z FTB do `dokumenty/` (`strom_<datum>.ged`), znova `--ged-id --zapsat` (nové osoby dostanú `ged`)
   a do `data/STAV.md` zapísať, ktorý strom platí. Bez toho by sa nabudúce tvárili ako nové.

## Kontroly dát (ck-pedigree)
Po každej zmene dát dva nástroje, oba len čítajú:

**`tools/kontrola.py`** – formát a väzby (chýbajúce polia, zväzky, prepisy, prepisy a rámčeky bez zápisu, odkazy na zápisy aj z hypotéz, čísla domov, mapa,
citlivé údaje na webe…). Chýbajúce **výrezy** vypíše súhrnne podľa archívu s radou, ako výrez urobiť (MZA,
FamilySearch, ZA Opava – zo snímky obrazovky v prehliadači; SOA Třeboň – len zo snímky, ktorú stiahol používateľ,
`tools/trebon_rucne.py`, `portaly.md` → SOA Třeboň; eBadatelna – `tools/ebadatelna.py`); zápisy,
pri ktorých výrez ide urobiť hneď nástrojom (ARON, Porta fontium, Matricula, iné), vypíše menami. Chýbajúce rámčeky
počtom. `--obrazky` vypíše všetko po zápisoch. Poznámka osoby môže byť text alebo zoznam oddielov
`[(nadpis, text | [odrážky]), …]` – kontrola číta oboje.

**`tools/kontrola_plus.py`** – obsahová kontrola; chyby (kód 1) oprav, upozornenia preveď:
| Čo hlási | Prečo |
|---|---|
| **CHYBA** osoba N je v `osoby.py` dvakrát | Python druhý záznam ticho prepíše – prvý by sa stratil |
| text „otec/matka X (N)“, ale N nie je v strome rodič ani dieťa osoby; „otec“ s nepárnym číslom | preklep v čísle, alebo osoba na zlom mieste vo vetve |
| rodič mal pri narodení dieťaťa menej ako ~14 r., matka viac ako ~52, otec viac ako ~75; rodič mŕtvy pred narodením; vek nad 105; **CHYBA** úmrtie pred narodením | zlé stotožnenie alebo preklep v roku (pri „asi“ a „?“ väčšia tolerancia) |
| „sňatek nenalezen / sobáš nenájdený“, hoci osoba aj manžel(ka) citujú zápis sobáša | zastaraná poznámka – opraviť text |
| súhrn „N doložených osôb je oddelených neistým spojením“ (`--vsetko` = zoznam) | doložená osoba za neistým spojením rodič – dieťa: istota vetvy je len taká, ako jej najslabší článok |

Sila spojenia dieťa → rodič: pole `istota` dieťaťa – `istota=dict(otec="doc", matka="prob")` (hodnoty `doc`, `prob`,
`fam`, `mh`, `unk`; kľúče `narozeni`, `krest`, `snatek`, `umrti` hovoria o istote jednotlivých údajov a číta ich `uloha.py`;
iný kľúč alebo hodnota = **CHYBA**).
Bez poľa `istota` sa berie stav `st` rodiča; údaj rodiny (`fam`) pri rodičoch a starých rodičoch (čísla do 15) platí
ako spoľahlivý. Odpojené vetvy (chýbajúce dieťa) hlási `kontrola.py`.

## Účastníci zápisov a prípady kandidátov (ck-pedigree)
Pre spornú totožnosť, ktorú rozhoduje viac zápisov (menovci, dve rodiny jedného priezviska, kmotri a domy). Nič z toho
nie je povinné – projekt bez prípadov a účastníkov funguje ako doteraz. Na web ani do GEDCOM-u nejde nič z toho.
Pravidlá použitia: `reference/metodika.md` → Prípady kandidátov.

**Účastníci zápisu** – nepovinné pole `ucastnici` v `zaznamy.json`, jedna položka = jedna osoba v jednej roli:
```json
"ucastnici": [
 {"id": "u1", "rola": "dieta", "meno": "Joannes", "citanie": "iste"},
 {"id": "u2", "rola": "otec", "meno": "Wenceslaus Nowak", "citanie": "iste", "obec": "Holice", "dom": "12",
  "povolanie": "faber", "citacia": "pater Wenceslaus Nowak faber"},
 {"id": "u3", "rola": "matka", "meno": "Anna", "citanie": "iste"},
 {"id": "u4", "rola": "kmotor", "meno": "Josephus Nowak (?)", "citanie": "neiste"},
 {"id": "u5", "rola": "kmotra", "meno": "Ursula", "citanie": "iste",
  "vztah": {"k": "u4", "opis": "matka", "citacia": "cum matre sua Ursula"}}],
"strana": "s. 52"
```
- `rola`: `dieta`, `otec`, `matka`, `zenich`, `nevesta`, `otec_zenicha`, `matka_zenicha`, `otec_nevesty`,
  `matka_nevesty`, `kmotor`, `kmotra`, `svedok`, `zomrely`, `manzel`, `manzelka`, `ina` (pri `ina` povinný `opis`,
  napr. kupujúci, predávajúci, dedič – zmluvy, testamenty, pozemkové knihy).
- `meno` v tvare zo zdroja (aj s pádom, napr. „Adami“ = Adamov), neisté čítanie „(?)“, nečitateľné „[nečitateľné]“ –
  nič nedopĺňaj. `citanie` je istota **čítania** (`iste` / `neiste`), nie istota totožnosti.
- `vztah` – príbuzenstvo, ktoré rola nevystihuje; `k` je ID účastníka, **ku ktorému** sa viaže („so svojou matkou
  Uršulou“ = matka kmotra u4, nie dieťaťa ani jeho rodičov). Nepovinné `obec`, `dom`, `povolanie`, `citacia`.
- `strana` – strana alebo fólio zvlášť od `snimek` (číslo v prehliadači) a `odkaz` (číslo v URL sa môže líšiť).
- Zápis: `python3 -I tools/pripad.py ucastnici <kľúč> pracovni/x.json` (zoznam účastníkov, alebo
  `{"ucastnici": […], "strana": "…"}`). ID už zapísaných účastníkov ostávajú; pri inom obsahu toho istého ID nástroj nič
  nezmení a vypíše rozdiel (`--prepis` = prepísať). `zapis.py --sloucit` na to nepoužívaj – nahradí zoznam celý.

**Prípad** – `data/pripady/<id>.json` ku karte v `data/kandidati.md`, ktorá má riadok `- **Prípad:** <id>`:
```json
{"id": "holice-novak-8", "karta": "K1", "osoba": 8,
 "varianty": [["Novák", "Nowak", "Nowack"], ["Josef", "Joseph", "Josephus"]],
 "kandidati": [
  {"id": "josef-1820", "nazov": "Josef Novák * 1820, kováč v Holiciach č. 12", "osoba": 16},
  {"id": "josef-1818", "nazov": "Josef Novák * 1818 Ostřetín", "vylucene": "#31 – zomrel ako dieťa"},
  {"id": "vaclav", "nazov": "Václav Novák, kováč v Holiciach č. 12", "typ": "suvisiaca"}],
 "vyskyty": [
  {"zapis": "holice_snatek_josef_novak_1849", "ucastnik": "u1", "stav": "potvrdeny", "kandidati": ["josef-1820"],
   "dovod": "ženích z č. 12, kováč", "doklad": "#12"},
  {"zapis": "holice_krest_jan_novak_1890", "ucastnik": "u4", "stav": "mozny", "kandidati": ["josef-1820"],
   "dovod": "kmotor – len meno, čítanie neisté"},
  {"zapis": "holice_krest_jan_novak_1890", "ucastnik": "u2", "stav": "potvrdeny", "kandidati": ["vaclav"],
   "dovod": "otec dieťaťa, kováč z č. 12", "doklad": "#40"},
  {"pracovny": "w1", "ucastnik": "p1", "stav": "nepriradeny", "dovod": "iný dom – overiť"}],
 "pracovne": [
  {"id": "w1", "druh": "N", "datum": "3. 5. 1852", "svazek": "1a0b2337", "snimek": 61, "strana": "s. 120",
   "odkaz": "https://…/file/…", "obec": "Holice", "zdroj": "poznámky z čítania, #40",
   "ucastnici": [{"id": "p1", "rola": "otec", "meno": "Josephus Nowak", "citanie": "neiste", "dom": "45"}]}],
 "pokrytie": [
  {"svazek": "1a0b2337", "snimky": "40-80", "stlpce": ["kmotri"], "popis": "krsty 1845–1855", "dennik": [40]},
  {"svazek": "4c5d6e7f", "popis": "register sobášov (rozsah snímok neznámy)"}]}
```
- `kandidati` – kandidáti otázky (`typ` `kandidat`, predvolené) a súvisiace osoby (`suvisiaca` – súrodenec, rodič,
  ktorých výskyty pomáhajú rozlíšiť). Vylúčený kandidát ostáva s odkazom na dôvod (`vylucene`); záver a argumenty sú
  v karte. `osoba` (číslo z `P`) slúži len na zobrazenie – nič neprepája.
- `vyskyty` – priradenie jedného účastníka (zápis alebo pracovný výskyt + ID účastníka): `nepriradeny` (bez kandidáta),
  `mozny` (jeden alebo viac kandidátov – nie je doklad), `potvrdeny` (práve jeden kandidát + `dovod` + `doklad`).
- `pracovne` – výskyt, ktorý ešte nie je v `zaznamy.json` (napr. z poznámok dlhého behu): vlastné `id`, `druh`, `datum`,
  `svazek`, `snimek` (**číslo v prehliadači**, číslo z URL patrí do `odkaz`), `strana` alebo `poradie` na snímke (dva
  zápisy na jednej snímke sa inak nerozlíšia). Po zápise do `zaznamy.json` doplň `"zapis": "<kľúč>"` – prehľad ukáže
  výskyt raz, pod trvalým kľúčom.
- `pokrytie` – cieľové úseky kníh (`snimky`, nepovinne `stlpce`, `dennik` = len tieto čítania). Čo je prečítané, berie
  nástroj z `rozsahy.jsonl` (`tools/rozsah.py`); bez `snimky` je pokrytie „neurčené“.
- `varianty` – skupiny rovnocenných tvarov mena pre `pripad.py hladaj` (+ ženské prípony -in, -ová); totožnosť nedokazujú.

Prípad ukladá len kľúče a ID – odkaz, snímku a stranu berie vždy zo `zaznamy.json` a `svazky.json`, takže oprava
odkazu sa prejaví bez prepisovania prípadu. Kontrola schémy a prepojení: `python3 -I tools/pripad.py kontrola [<id>]`.
