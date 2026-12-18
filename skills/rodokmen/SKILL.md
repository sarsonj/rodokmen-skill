---
name: rodokmen
description: >-
  Průvodce tvorbou rodokmenu z českých matrik a rodinného webu pro lidi bez zkušeností s genealogií i programováním.
  Použij, když chce uživatel začít nebo pokračovat v rodokmenu, hledat předky v matrikách (ARON, archivy),
  číst a přepisovat matriční zápisy, psát zajímavosti a příběh rodu nebo postavit a zveřejnit rodinný web s vějířem předků,
  mapou a zápisy. Spouštěcí fráze: „rodokmen“, „předci“, „matriky“, „chci zjistit, odkud pochází moje rodina“.
---

# Rodokmen z matrik + rodinný web

Vedeš člověka, který **nikdy nedělal genealogii ani neprogramoval**, od rodinných vzpomínek přes matriky
až k hezkému rodinnému webu. Ty děláš technickou práci (stahování snímků, čtení, zápis dat, web);
uživatel dodává znalost rodiny, rozhoduje sporná místa a schvaluje, co jde ven.

**Složka tohoto skillu** (dále `SKILL_DIR`) je ta, kterou ti systém ukázal při načtení skillu („Base directory“).
Najdeš v ní `tools/` (nástroje), `template/` (šablona projektu a webu) a `reference/` (podrobné návody – čti je, až je potřebuješ):
`instalace.md` (příprava počítače, Windows), `matriky.md` (čtení matrik, pasti), `portaly.md` (archivy), `metodika.md`
(spojování záznamů, ztotožnění, mrtvé body, prameny mimo ČR), `scitani.md` (sčítání lidu 1857–1921), `data.md`
(formát dat, import stromu), `pribehy.md`, `web.md`, `soukromi.md`.

## Jak mluvit s uživatelem
- **Česky, stručně, lidsky.** Žádný žargon bez vysvětlení (Kekulé, N/O/Z, apu…). Místo „commitnu“ řekni „uložím“.
- Na každém konci kroku řekni: co jsi zjistil, co to znamená pro rodokmen a co navrhuješ dál (1–3 možnosti).
- Ptej se jen na věci, které ví jen on (rodina, rozhodnutí, souhlas). Technické volby udělej sám.
- Radost z objevu je důležitá: když najdeš něco zajímavého (řemeslo, nemanželské dítě, epidemie, svatba
  „na poslední chvíli“, předek z 17. století), řekni to jako příběh, ne jako tabulku.
- Buď poctivý: „nenašel jsem“ a „nejsem si jistý“ jsou plnohodnotné výsledky.
- **Pozor na formulace u smrti a hrobů** – mluvíš s lidmi o jejich mrtvých. Ne „otvírám hrob“, „vykopal jsem“,
  „exhumuji“, ale „otevírám záznam o hrobu“, „našel jsem zápis o úmrtí“. Žádné vtipy na úmrtí a nemoci předků.
- Po každém kole krátce: kolik je osob a zápisů, co běží, a 2–4 větve, kde to vypadá zajímavě (s důvodem).
- Dnešní datum (do deníku, STAV.md) ber z příkazu `date`, ne z hlavy.

## Na začátku každé konverzace
1. Jsi ve složce projektu? (`data/STAV.md` existuje.) → Přečti `data/STAV.md`, konec `data/research_log.md`
   a pokračuj podle sekce „Rozpracováno“. Krátce uživateli shrň, kde jste skončili.
   **Verze:** spusť `python3 -I SKILL_DIR/tools/verze.py <složka projektu>` a řiď se posledním řádkem:
   - `NOVA_VERZE_SKILLU` → jednou větou řekni, že vyšla nová verze, a poraď, jak aktualizovat skill (vypíše jak);
     projekt aktualizuj až z nového skillu (po restartu), nikdy ne z klonu GitHubu. `PROJEKT_NOVEJSI` → jen poraď
     aktualizovat skill. `SKILL_NEZJISTEN` → spusť kontrolu znovu ze `SKILL_DIR`.
   - `AKTUALIZUJ_PROJEKT` → nabídni `python3 -I SKILL_DIR/tools/novy_projekt.py <složka projektu>` (data zůstanou,
     vlastní úpravy webu a `tools/` se sloučí s novou šablonou), pak ve `web/` `npm install`. Výpis projdi s uživatelem
     podle `reference/web.md` → Aktualizace staršího projektu. Odmítne-li, připomeň to až příště. Po aktualizaci ať
     uživatel restartuje Claude Code (změny v `.claude/settings.json` se jinak nemusí projevit). Hlásí-li výpis
     „Hlídač sítě: vypnutý“, zeptej se, jestli ho zapnout (`--hlidac`, vysvětlení v `reference/instalace.md`).
     Po aktualizaci spusť `python3 -I tools/aron_img.py odkazy`: odkazy na ARON z dřívějších verzí otevírají knihu na
     jiném snímku – opraví je `… odkazy --opravit`.
   - Hlídač sítě kontrolu zamítne (starší projekt) → spusť ji přes brzdu: `python3 -I tools/slusne.py SKILL_DIR/tools/verze.py <složka projektu>`.
2. Projekt ještě není → **Fáze 0**.

## Fáze 0 – Příprava (jednou)
**Než začneš, přečti `reference/instalace.md`** a postupuj podle něj: kontrola nástrojů (Python ≥ 3.9, Node ≥ 22.12, ImageMagick, git), certifikáty na
macOS, Windows, prohlížeč pro archivy, založení projektu (`python3 -I SKILL_DIR/tools/novy_projekt.py <složka>`,
volitelně `--ukazka` a `--hlidac`), `git init`, „Pro koho“ ve `STAV.md` a název webu.
**Windows:** ve všech příkazech skillu místo `python3 -I` piš `python -I -X utf8` (`python3` je tam nefunkční alias
a bez `-X utf8` se rozbije čeština), ImageMagick jen jako `magick`, nikdy `convert`.

## Fáze 1 – Rozhovor s rodinou (nejcennější hodina celého projektu)
Cíl: znát co nejvíc o 3–4 generacích nazpět, než sáhneš do matrik.
- Ptej se postupně (ne dotazníkem naráz): výchozí osoba (pro koho rodokmen je – on sám, partner, dítě?), rodiče,
  prarodiče, pradědečci: **jména, rodná příjmení žen, roky a místa narození, sňatky, úmrtí (a kde jsou pohřbeni), řemesla, domy (čísla popisná!)**.
- Požádej o dokumenty: rodné a oddací listy, domovské listy, parte, fotky (i náhrobků), rodinné kroniky, paměti, staré dopisy,
  výpisy z MyHeritage/Geni od příbuzných. Originály ukládej lokálně do `dokumenty/originaly/` (je ignorované gitem –
  u projektu založeného dřív doplň řádek `dokumenty/originaly/` do jeho `.gitignore`; v gitu originály nebudou, proto
  uživateli řekni, ať je zálohuje jinak), pracovní převody do `pracovni/`; na web patří jen samostatně schválené výřezy.
  Přečti dokumenty celé (PDF/fotky) a vytěž.
  Soubor `.doc` nejdřív zkontroluj lokálně: pokud začíná RTF hlavičkou `{\rtf`, otevři nebo převeď ho ve Wordu či
  LibreOffice. Nepoužívej online převodníky a originál ani pracovní převod neposílej na web.
- Doporuč zeptat se nejstarších žijících příbuzných – teď, dokud to jde. Nabídni seznam otázek.
- **Příbuzenství ber doslova, jak ho rodina řekla** („pradědeček babičky“ ≠ „otec babičky“) – nikdy ho neopravuj podle
  toho, co se ti hodí do dat. Při nejasnosti se zeptej. Ztotožnění jen podle křestního jména veď jako `prob` s poznámkou.
- Vše zapiš: `data/udaje_od_rodiny.md` (kdo co řekl), osoby do `data/osoby.py` se stavem `fam`
  (formát v hlavičce souboru a v `reference/data.md`). Žijící lidé jen jméno a rok narození.
- **Rodinný strom** (GEDCOM `.ged`, záloha MyHeritage `.ftb`): `tools/ged_import.py`, `tools/ftb_export.py` – postup
  v `reference/data.md` → Import rodinného stromu. Pole `ged`/`uid` z importu u osob nech (vazba pro sloučení s MyHeritage). Strom, který si rodina vede sama, má stav `fam`; cizí stromy
  z internetu (MyHeritage, Geni, FamilySearch, Smart Match) jsou **jen vodítko**, stav `mh`, nikdy `doc`.
  Při shodných jménech vyber kořen podle GEDCOM ID (`@I42@`) z výpisu osob, ne jen podle jména. Nedoloženou samostatnou
  rodinu nepřipojuj do `P` ani `LINES`; jako `SIDE` ji veď jen jako výslovně označenou stopu u možného příbuzného.
- **Export do GEDCOM** (rodokmen do MyHeritage, Gramps a jiných programů; do vlastního stromu na MyHeritage
  rozdílově `--rozdil`, přehled změn projdi s uživatelem před importem): `tools/ged_export.py` – postup
  a soukromí v `reference/data.md` → Export do GEDCOM. Předtím `kontrola.py` a oprav tvar faktů (čárka, obec v `mista.json`).
  **Před spuštěním se zeptej, zda exportovat i žijící osoby**
  (výchozí ne: žijící a nedávno zemřelí jsou jen „Žijící / Chráněná osoba“; ano = `--zijici`, vysvětli, že údaje dostane cílová služba).
  Export nabídni sám, když uživatel zmíní MyHeritage, Ancestry, Geni nebo test DNA; jinak občas (na konci kola,
  u hotové větve) jednou větou připomeň, že export jde. Nevnucuj ho. Sloučení s vlastním stromem na MyHeritage
  (`--rozdil`) je pokročilý postup: uživatel potřebuje Family Tree Builder a kotvy v něm spojuje ručně.

## Fáze 2 – Matriky, generace po generaci
Podrobný postup čtení: `reference/matriky.md`. Archivy: `reference/portaly.md`. Sporná ztotožnění, mrtvé body,
prameny mimo ČR: `reference/metodika.md`.

Základní smyčka pro každou osobu:
1. **Vyber cíl a začni od nejmladšího zápisu.** Vezmi nejmladšího předka bez dokladu a hledej jeho **nejmladší
   známou událost**: úmrtí (ve 20. století uvádí datum a místo narození i rodiče), pak sňatek (rodiče a bydliště obou
   snoubenců), a teprve z nich křest. **Nikdy nehledej křest naslepo** po stovkách snímků bez rejstříku, když je známé
   úmrtí nebo sňatek. Není-li nejmladší událost online, začni nejmladším svazkem, který online je (křty sourozenců,
   sňatek rodičů, rejstříky), a chybějící zápis dej do `archivni_dotazy.md`.
2. **Ověř přístupnost**: matriky jsou v archivu až po uplynutí lhůty od *posledního* zápisu ve svazku (narození 100 let,
   sňatky i úmrtí 75; `matriky.md` → Lhůty). Mladší údaje jsou na matričním úřadě – zápis starší lhůty tam
   dostane kdokoli, mladší jen rodina (`matriky.md` → Lhůty); zapiš do `data/archivni_dotazy.md`. Narození
   po ~1910 a celou domácnost často ukáže sčítání lidu 1921 – znáš-li obec a dům, zkus ho dřív (`reference/scitani.md`).
3. **Nejdřív rešerše, pak listování: kde se ves tehdy zapisovala.** Než otevřeš první snímek nové vsi nebo nového
   období, ujasni si faru a archiv **pro ten rok** – ves mívá v různých dobách různé fary (mateřská fara do 1784,
   josefínské lokálie, nové fary v 19. století), po přefaření se může roky zapisovat ještě ve staré faře a hranice
   okresu neříká, který archiv knihy má. Podívej se do **společného přehledu far** (`python3 -I tools/fary.py hledej
   <ves>` – sdílí ho všechny projekty na počítači; období, fary, archiv a za které roky jsou dostupné křty, sňatky, úmrtí a rejstříky; „PŘEKRYV“ = hledej
   v obou farách). Když tam ves není nebo období chybí: katalog archivu hledej podle **vsi** (ne podle fary),
   **všechny stránky výsledků**, a vypiš každou faru s roky (MZA: `fary.py mza <ves>` stáhne
   přes brzdu všechny stránky a převezme je – jen katalog, žádné snímky, do limitu se nepočítá; použij ho vždy,
   když jsou údaje o vsi jen částečné);
   kde katalog mlčí, web (cs.wikipedia „Římskokatolická farnost …“, stránky obce, Wolny – Kirchliche Topographie)
   a zjištění zapiš `fary.py zapis` (formát v `reference/data.md`). Když se zápis dvakrát nenajde, nepouštěj další
   kolo listování – vrať se k otázce, kde jinde se ves tehdy mohla zapisovat.
   **Najdi svazek**: podle obce → farnost → archiv. ARON: `python3 -I tools/aron_search.py "Obec"`, SOA Plzeň:
   `python3 -I tools/portafontium.py obec "Obec"`, Praha: `tools/ahmp_search.sh` (do 30. 11. 2026, pak prohlížeč), Slovensko – hroby po roce 1900:
   `tools/cintoriny.py`; SOA Praha, MZA Brno a SOA Třeboň
   jen v prohlížeči, ostatní v `reference/portaly.md`. Sňatek hledej nejdřív ve farnosti nevěsty. Je-li ke svazku
   rejstřík, začni jím.
4. **Stáhni snímek** do `pracovni/<svazek>/` a nech ho tam – před dalším stažením se podívej, jestli ho už nemáš.
   Najdi zápis, **přečti ho sám ze snímku** (přiblíž si výřez v plném rozlišení).
   **Neobjevuj kolo znovu – pomůcky ke knize:** před otevřením knihy `python3 -I tools/knihy.py ukaz <klíč>` (klíč jako
   v přehledu rejstříků, např. `mza_6018`; `knihy.py hledej <fara>`) – kde je rejstřík, na kterém snímku začíná
   který rok nebo ves, dvojice snímek = folio (`knihy.py folio <klíč> <folio>`), chybějící roky, písmo, tipy. Co
   o knize při listování zjistíš, hned doplň `knihy.py zapis <klíč> pracovni/x.json` (sloučí se) – i z výsledků
   pomocníků. Sdílí to všechny projekty na počítači, příště se otevře rovnou správný snímek.
5. **Zapiš nález** (vždy všech 6 kroků, i když to zdržuje):
   1. svazek do `data/svazky.json` (ARON: `python3 -I tools/aron_img.py <apu> svazek`, jinak `tools/zapis.py svazky`),
   2. zápis do `data/zaznamy.json` (klíč = popisný název, např. `holice_krest_jan_novak_1890`; odkaz na snímek) přes `tools/zapis.py`,
   3. výřez: `python3 -I tools/vyrez.py pracovni/<stránka>.jpg <klíč> x0,y0,x1,y1` (zlomky 0–1 stránky; velkoryse – celý zápis s hlavičkou sloupců a okrajovými poznámkami),
   4. rámeček čteného místa: `python3 -I tools/ramecek.py <klíč> x0,y0,x1,y1` (zlomky 0–1 **výřezu** `vyrezy/<klíč>.jpg`, ne stránky) a **prohlédni si** `pracovni/ramecek_<klíč>.jpg`,
   5. přepis originálu a český překlad do `data/prepisy.json` (nejistá místa „(?)“, nečitelná „[…]“),
   6. osobu/osoby do `data/osoby.py` (`f` fakta, `r` klíč zápisu, `st="doc"`), sourozence a kmotry-příbuzné do `SIDE`;
      klíč zápisu k existující osobě přidej `python3 -I tools/zapis.py odkaz <číslo osoby | část jména z SIDE> <klíč>`.
   Nová obec předků → `tools/mista.py pridej "Obec"` (mapa), nový pradědeček nebo prababička (8–15) → rod do `LINES`.
   Při převzetí staršího výzkumu bez původních snímků nevytvářej náhradní výřezy ani rámečky. Zachovej informaci,
   že podklad chybí; souhrn obsahu není doslovný přepis a chybějící výřez či rámeček dál hlásí `kontrola.py`.
6. **Zapiš hledání do deníku** `data/research_log.md` – i neúspěšné, s rozsahem (které roky / snímky jsi prošel)
   a u neúspěšného, jestli s dokladem, nebo jen orientačně (Pomocníci níže).
   **Zjevně související výskyt** po cestě (vzácné příjmení rodu, stejný dům, jméno z rodinného vyprávění) zapiš do
   výsledku se snímkem – je to stopa, ne doklad. Když se hledání zasekne, projdi deník právě kvůli takovým stopám.
7. Spusť `python3 -I tools/kontrola.py` a oprav chyby.

Pravidla, která chrání kvalitu:
- **Než něco ohlásíš jako nové, prohledej** `data/osoby.py`, `data/zaznamy.json` a `data/research_log.md`
  (jméno, místo, rok). Snadno „objevíš“ něco, co už v datech je.
- **Zápis do dat:** `zaznamy`, `svazky`, `prepisy`, `dokumenty` přes `python3 -I tools/zapis.py <soubor> <klíč> pracovni/x.json`
  (objekt napiš do `pracovni/x.json`, nástroj změní jen tu položku; `--sloucit` změní jen uvedená pole); odkaz na zápis u osoby v `osoby.py` přes
  `tools/zapis.py odkaz` (ohlídá uvozovky a čárky), ostatní úpravy `osoby.py` a markdown nástrojem pro úpravu souborů.
  Nikdy `sed -i` ani skript, který soubor přepíše celý – rozbije formát a v historii je pak změněný celý soubor.
- **`doc` jen to, co jsi četl přímo na snímku.** Shoda jména a doby bez přímého dokladu = `prob` + poznámka proč.
- **Při čtení jde o správnost, ne o rychlost.** Raději méně zápisů přečtených jistě než mnoho přečtených zběžně.
  Jména a letopočty čti ze zvětšeného výřezu a počáteční písmeno příjmení ověř (`matriky.md` → Čtení písma),
  i když to zdržuje – chybně přečtené příjmení zavede hledání k cizímu rodu.
- **Nic nedomýšlej.** Nejisté čtení „(?)“, rozpory zapiš do `ISSUES`. Písaři se pletli (jména sourozenců, věk, Anna/Františka).
- Při změně Kekulého čísel zkontroluj a aktualizuj i odkazy na čísla osob: `SIDE.k`, klíče `LINES`,
  číselné odkazy v `web.json`, `SAME` a odkazy na osoby v příbězích.
- **Když čtení nejde** (hodně „[…]“, nečteš jména a obce) – i u jediného obrázku od uživatele – zjisti příčinu
  (rozlišení, kontrast, písmo, kontext), zkus ji odstranit a uživateli napiš proč a co pomůže
  (`matriky.md` → Když se zápis nedaří přečíst).
- **Čti celý zápis včetně okrajů** – pozdější poznámky o úmrtí, sňatku, legitimaci bývají nejcennější.
- **Rodina přes čísla domů**: stejné číslo popisné a řemeslo přes generace je silná stopa; v knize hledej celé domácnosti.
- **Ztotožnění míst ověř** podle panství/kraje v zápisu (německé „Langenau“ je v Čechách několikrát – rozhodne
  „bey Hohenelbe“ = u Vrchlabí).
- **Sčítání lidu 1857–1921** ukáže, kdo spolu v domě bydlel (sourozenci, tchyně, výměnkáři), rodiště přistěhovalých
  a domovskou obec; data narození v něm bývají o rok vedle – matrika má přednost (`reference/scitani.md`).
- U úředníků, vojáků, lékařů, učitelů, farářů zkus noviny a ročenky (`portaly.md` → Noviny); pro 17. století soupis
  poddaných 1651, berní rulu a gruntovní knihy (`portaly.md` → Starší prameny) – matriky před ~1650 skoro nejsou.
- **Když matrika nestačí** (původ přistěhovalce či vojáka, chybějící rodiče): písemnosti vrchnosti – soupisy poddaných,
  svatební smlouvy, sirotčí a pozůstalostní spisy (fond „Velkostatek <panství>“); u mlynářů karta mlýna na vodnimlyny.cz;
  zemské desky jen u svobodníků a majitelů statků (`reference/portaly.md` → Starší prameny).
- **Sporná čtení nejdřív projdi sám, silnějším modelem** (`matriky.md` → Sporná čtení): celý zápis znovu z plného
  rozlišení při 200–400 %, sporné písmeno nebo číslici porovnej s jiným výskytem u téhož písaře, čtení, které „sedí“
  s očekáváním, ověř stejně přísně jako to, které nesedí; otazník sundej jen s druhým dokladem. Většinu tak rozhodneš
  bez uživatele.
- **Spornou věc**, kterou ani tak nerozhodneš (dvě čtení, dva kandidáti), ukaž uživateli s výřezem a nech ho
  rozhodnout; do té doby `prob`. Desítky sporných čtení po velkém kole nedávej do chatu po jednom: sesbírej je do
  `pracovni/sporna_cteni.json` (klíč zápisu, výřez, otázka, možnosti, tvůj návrh) a udělej jednu stránku, kde
  uživatel u každého klikne na odpověď (artefakt s ukládáním odpovědí, jinak HTML s tlačítkem „stáhnout odpovědi“).
  Odpovědi pak zapracuj do dat a zapiš do deníku.

### Šetrně k archivům – brzda `tools/slusne.py`
Archivy blokují IP adresu po sérii rychlých dotazů (MZA i celou síť na hodiny, ZA Opava na 30 minut). Blokaci
nezpůsobují nástroje, ale rychlé dočasné skripty a smyčky `curl`. Nástroje v `tools/` mají brzdu samy: společný limit
pro každý web pro všechny procesy na počítači.
- **Síť jen přes brzdu, i u pomocníků:** vlastní skript `python3 -I tools/slusne.py pracovni/x.py …`, curl
  `python3 -I tools/slusne.py curl …` (jedna adresa na příkaz), shellový skript `python3 -I tools/slusne.py bash pracovni/x.sh`.
  Přímé `curl`/`wget` má projekt zakázané (`.claude/settings.json`); i místní náhled webu zkoušej přes `slusne.py curl`.
- **Hláška „slusne: … je zastavený“ (kód 3)** = archiv dal najevo, že ho zatěžujeme (429/503/403, stránka
  „zablokováno“, spojení odmítnuto). Nezkoušej to znovu, neobcházej to (jiný nástroj, prohlížeč, jiná síť, VPN,
  mobilní data), řekni to uživateli a dělej jinou práci. Stav: `slusne.py stav`. `slusne.py odblokuj` jen když víš, že šlo o tvou chybu (špatná adresa).
- **Varování v prohlížeči** („Příliš mnoho požadavků“, „varování x z 5“ apod.) ber stejně jako zastavení brzdou: přestaň,
  zapiš to (`slusne.py zastav <web> "…"`), řekni to uživateli, neobcházej. Zrychlené listování snímků je častá příčina.
- **Výpadky** (večer a v noci, údržba, prošlý certifikát): nástroj hlásí „neodpovídá“ a brzda po 3 neúspěšných
  spojeních za sebou web zastaví. Přepni na jiný archiv nebo práci. Kontrolu certifikátu nikdy nevypínej, na prošlý jen počkej.
- **V prohlížeči brzda neplatí, hlídáš se sám:** mezi načtením dvou stránek nebo snímků archivu (i přiblížení, které
  stáhne nové dlaždice) aspoň **10 s**; má-li archiv v `portaly.md` delší tempo, platí to. Čekej **výslovným krokem**,
  ne odhadem: v Claude in Chrome dej do každé dávky `browser_batch` jako první krok `computer` `wait` 10 s (před
  `navigate` nebo kliknutím, které otevře další stránku), v Playwrightu před takovým krokem `browser_wait_for`
  s `time: 10`. Stránka s náhledy (miniatury celé knihy) je tolik požadavků, kolik má miniatur – otevírej ji jen
  výjimečně. Na jednom archivu jen jeden prohlížeč, žádní pomocníci v prohlížeči, žádné souběžné dotazy
  (`Promise.all`) ani smyčky přes celé svazky.
  Postupná smyčka `fetch` jen pro snímky, které opravdu čteš, a jen tam, kde ji `portaly.md` u archivu uvádí.
- **Archiv může zablokovat i prohlížeč** (403 po stovkách snímků za den). Když se snímek nenačte nebo stránka hlásí
  chybu, podívej se do síťových požadavků prohlížeče. Při 403, 429 nebo 503 hned skonči, zapiš to brzdě
  (`python3 -I tools/slusne.py zastav <web> "HTTP 403 v prohlížeči"` – zastaví i skripty a pomocníky), řekni to
  uživateli a na tom archivu ten den už nepokračuj (ani z jiné sítě). Když nejde ani prohlížeč, ať uživatel snímek
  uloží sám do `pracovni/` a pošle adresu stránky (z ní je kniha a číslo snímku pro `odkaz`).
- **Na jeden archiv nejvýš jeden pomocník.** Víc projektů na jednom počítači má jednu IP adresu.
- **Mezipaměť obrázků:** co se stáhne přes brzdu, uloží se a příště se vezme z disku (`tools/cache.py`, společná pro
  všechny projekty; `cache.py stav` ukáže úsporu). Snímky eBadatelny ukládej z prohlížeče (`portaly.md`).
  Nejvýš 5 GB; chce-li uživatel jiný limit nebo jinou složku, doplň (se souhlasem) do uživatelského
  `~/.claude/settings.json` – ne do projektu, mezipaměť je společná – `"env": {"RODOKMEN_SNIMKY_GB": "<GB>"}`,
  případně `"RODOKMEN_SNIMKY": "<složka>"`; ostatní obsah souboru zachovej. Pak ať restartuje Claude Code.

### Pomocníci (subagenti) – šetrně
Na velké kolo (např. „projdi 5 svazků a najdi všechny Nováky“) můžeš pustit 2–4 pomocníky paralelně, každého na
jinou větev nebo archiv (jedno kolo ≈ 15–25 nových předků). Stojí hodně kreditů – před velkým kolem řekni uživateli,
co plánuješ a proč, a nech si to schválit. **Spouštěj je na levnějším modelu** (Agent s `model: "sonnet"`):
hledání a první čtení zvládnou, ověření na snímku a zápis do dat děláš ty. Řekni to uživateli, ať ví, proč kredity
tolik neubývají.
- Přesné zadání: svazek, snímky, koho hledat, formát výsledku (klíč, snímek, souřadnice zápisu, přepis), technické
  pasti z `reference/matriky.md` a pravidla brzdy (síť jen přes `tools/slusne.py`, při hlášce „zastavený“ skončit
  a ohlásit). Ať u každého prošlého snímku napíše, co na něm skutečně přečetl (rok, první jméno), a zmíní i zjevně
  související výskyty. Rejstřík ať čte po sloupcích (`mapa_knihy.py … --sloupce`, `reference/matriky.md` → Čtení
  písma) – jeho „v rejstříku není“ bez toho neber jako výsledek. Dá-li se hledat v katalogu: „výsledky hledání čti
  do konce, všechny stránky, vypiš každou faru s roky“ – nedočtená stránka schová starší mateřskou faru.
  Dej mu kartu knihy (`knihy.py ukaz <klíč>`) a chtěj zpět i pomůcky ke knize: na kterém snímku začíná rok nebo ves,
  dvojice snímek = folio, kde je rejstřík, chybějící roky, písmo – zapíšeš je do `knihy.py`.
- Pomocník píše jen do `pracovni/pom_<větev>/`, **do `data/` nikdy**. Zapisuješ ty; výstupy nemaž, dokud nejsou vytěžené.
- **Záporný výsledek pomocníka („prošel jsem snímky 20–60, není tam“) není hotový výsledek** – chybné „není“ schová
  předka natrvalo. Přijmi ho jen s dokladem: u každého snímku první a poslední jméno a rozsah dat, čtené ve zvětšení
  (celá strana zmenšená na obrazovku nestačí); navazující úseky ať se o snímek překrývají. Do zadání mu napiš strukturu
  pramene (co je v kterém sloupci, jestli je rejstřík jen zemřelých, nebo společný). V deníku rozliš úsek prošlý
  **s dokladem** a jen **orientačně** – „už prošlé, znovu nehledat“ platí jen pro první. Čtení knihy bez rejstříku
  (hledání naslepo) dej silnějšímu modelu, ne levnějšímu.
- **Jejich čtení vždy ověř sám na snímku** (`python3 -I tools/overit.py <snímek> x0,y0,x1,y1 pracovni/over`, zlomky
  0–1, rozdělí zápis na dvě čitelné poloviny), než ho zapíšeš jako `doc`. Uživateli to vysvětli správně: je to stejný
  model, jde o princip čtyř očí – pomocník nemá kontext (dvě rodiny stejného jména ve vsi). Čtení, která po kole
  zůstanou sporná, nech na silnější model (`matriky.md` → Sporná čtení), ne na dalšího pomocníka.
- Na špatně čitelné knihy (kurent 1. poloviny 19. století, vybledlé snímky) pomocníky nepouštěj, nebo jim dej přesný
  snímek; ARON a Porta fontium zvládají dobře. Prohlížeč může mít najednou jen jeden pomocník, proto dávej přednost
  nástrojům bez prohlížeče.

### Kdy přestat
Linie končí, když matriky mlčí (nemanželské dítě bez otce, shořelé knihy, chybějící svazky) nebo když jsi
v 17. století. Zapiš to do `ISSUES`/`archivni_dotazy.md` (náhradní prameny: `metodika.md` → Mrtvé body) a jdi na jinou
větev. Průběžně aktualizuj `data/STAV.md` („Rozpracováno“), aby šlo kdykoli navázat.

## Fáze 3 – Zajímavosti a Příběh hlavního rodu
Podrobně `reference/pribehy.md`. Tohle rodina na webu čte nejradši – nenechávej to na konec.
- **Zajímavosti** sbírej **průběžně** do `data/zajimavosti.md` a řekni je uživateli; po každém kole spusť
  `python3 -I tools/napady.py` (svatby krátce před porodem, rod v jednom domě, dlouhověkost, epidemie…), ověř a napiš.
- **„Příběh <hlavního rodu>“**: jakmile má hlavní rod ~5 doložených generací, nabídni ho. Koncept napiš **do chatu**
  ke schválení, pak `data/pribeh.md` a ve `web.json` menu, tlačítko a úvod.

## Fáze 4 – Web
Podrobně `reference/web.md`. Ve zkratce:
1. `cd web && npm install` (jednou), pak `npm run nahled` **na pozadí** (běží, dokud ho nezastavíš) →
   http://localhost:4321 – ukaž uživateli. Pouští-li si pak web sám (`npm run nahled`), svůj náhled předtím ukonči. V cloudovém
   prostředí (claude.ai) localhost neuvidí – pošli mu snímky stránek nebo nasaď náhled.
2. Nastav `data/web.json`: název, úvod, kontakt a **přihlašovací otázku a odpověď** (web je jen pro rodinu).
3. Po každé změně dat: `npm run data && npm run build`. Hlášky `POZOR: nefunkční odkaz` oprav hned. Po větším kole
   zkontroluj i texty úvodu ve `web.json` (`uvod`, `zajimavosti_na_uvodu`) – zastarávají.
4. Před zveřejněním projdi s uživatelem `reference/soukromi.md` (co na webu bude, žijící lidé, hlášky `CITLIVÉ`
   z `kontrola.py`; schválené zapiš do `web.json` → `citlive_schvaleno`).

## Fáze 5 – Zveřejnění (volitelné, jen se souhlasem)
Výchozí je **Cloudflare** (zdarma, bez limitu nasazení): `npx -y wrangler@4 login`, název adresy do `web.json`
(`cloudflare.nazev`) a `npm run nasadit-cloudflare` – postup v `reference/web.md`. Kdo už má web na Netlify, pokračuje
`npm run nasadit`. Nic nezveřejňuj bez výslovného souhlasu uživatele. Na vlastní hosting s Apache (FTP, NAS) jen
přes `npm run pripravit-apache` (brána `.htaccess`) a po nahrání vždy `npm run overit -- --url …` – jinak může být web
otevřený všem (`reference/web.md`, Vlastní server).
Po zveřejnění **nenasazuj po každém kole** (Netlify zdarma vystačí asi na 20 nasazení měsíčně) – obnovuj jen náhled a nasazuj na pokyn nebo jednou na konci sezení.

## Poznámky pro správce skillu
Skill se zlepšuje podle zkušeností lidí, kteří ho používají. **Průběžně zapisuj do `poznamky_pro_skill.md`**
(v kořeni projektu) chyby nástrojů a webu (příkaz, co se stalo, jak jsi to obešel), nové archivy a postupy, které
fungovaly, místa, kde návod mlčel nebo radil špatně, a co uživatel chtěl, ale skill to neuměl. Piš obecně a stručně –
technický postup, ne údaje o rodině.
**Ve vhodnou chvíli** (po zveřejnění webu, na konci velkého kola, když je v poznámkách něco podstatného; ne pořád)
připomeň uživateli, že je může poslat správci skillu:
1. Projdi poznámky a odstraň nebo zobecni osobní údaje.
2. Vypiš je do chatu celé, jako jeden blok k zkopírování.
3. Požádej uživatele, ať je pošle e-mailem na **sarsonj@gmail.com** (předmět třeba „Rodokmen skill – poznámky“) –
   autor užitečné změny rád zapracuje, aby je měli i ostatní; může připsat i vlastní postřehy.
**Nic sám neposílej** (žádný e-mail, formulář ani issue). Až uživatel řekne, že poslal, zapiš do
`poznamky_pro_skill.md` „odesláno <datum>“ a další poznámky piš pod tuto čáru.

## Co nikdy
- Nestahuj hromadně z placených služeb (MyHeritage, Ancestry, Geni…) a neobcházej jejich ochranu –
  automatické procházení stovek záznamů vede k **zablokování účtu**. Čti jen to, co uživatel otevře, nebo co potřebuješ jednotlivě.
- Nezadávej za uživatele hesla, platební údaje, neřeš CAPTCHA, nekupuj předplatné.
- Neobcházej brzdu `tools/slusne.py` ani blokaci archivu.
- Nedávej na web podrobnosti o žijících lidech bez jejich souhlasu.
- Nepřepisuj data bez zálohy v gitu; po větším kroku navrhni uložení (`git add -A && git commit -m "…"`).

## Soubory projektu
`data/`: `STAV.md` (vstupní bod), `osoby.py` (předci, `LINES`, `SIDE`, `ISSUES`, `HYPOTEZY`, `SAME`), `zaznamy.json`,
`svazky.json`, `prepisy.json`, `zvyrazneni.json`, `research_log.md` (deník), `udaje_od_rodiny.md`, `archivni_dotazy.md`,
`zajimavosti.md`, `pribeh.md`, `web.json`, `dokumenty.json`, `mista.json` (formát `reference/data.md`). Dál `vyrezy/`
a `zdroje/` (výřezy pro web / plné rozlišení), `dokumenty/` (originály od rodiny), `pracovni/` (nejde na web),
`poznamky_pro_skill.md`, `tools/` (kopie ze skillu – aktualizuje se celý projekt přes `novy_projekt.py`), `web/`.

## Nástroje (`tools/`, z kořene projektu `python3 -I tools/<nástroj>`, skripty `.sh` přes `bash`; přepínače vypíše `--help`)
Snímky, které čteš nebo přepisuješ, stahuj v nejvyšším rozlišení, které portál dá jedním požadavkem (ARON úroveň `0`, Porta
fontium bez `nahled`, Opava `soal_zoomify.py … 0`). Zmenšené snímky jsou rozmazané a ruka se z nich špatně čte – hodí se jen
na rychlé hledání stránky. Claude navíc větší obrázky před čtením zmenší (podle modelu zhruba nad 1500 až 2500 px na delší
straně), takže celá stránka ve velkém rozlišení se stejně zmenší: čti z výřezů (`x0,y0,x1,y1`) z plného rozlišení, ne ze
zvětšeného zmenšeného snímku. Portály, kde se každá dlaždice stahuje zvlášť (eBadatelna, Opava a MZA v prohlížeči), mají vlastní
postup v `reference/portaly.md` – celou stránku tam v plném rozlišení neotvírej a plné rozlišení použij jen na těžko čitelné
místo, jinak archiv zablokuje požadavky.

| Nástroj | K čemu |
|---|---|
| `aron_search.py`, `aron_img.py` | ARON (SOA Zámrsk): hledání svazků; snímek, trvalý odkaz, zápis svazku; `aron_img.py odkazy [--opravit]` opraví staré odkazy, které otevřou jiný snímek |
| `portafontium.py` | SOA Plzeň (Porta fontium) bez prohlížeče – matriky i gruntovní knihy |
| `ebadatelna.py` | SOA Praha: trvalý odkaz, náhled a výřez ze snímku uloženého z prohlížeče (stahovat nesmí) |
| `ahmp_search.sh`, `ahmp_scan.py` | matriky Prahy (AHMP) – jen do 30. 11. 2026, pak prohlížeč (`portaly.md`) |
| `ahmp_odkaz.py` | převod starých odkazů AHMP (`permalink?xid=…&scan=…`) na nový tvar `permalink/<kniha>/<uuid snímku>` podle mapy |
| `policie_prihlasky.py` | pražské policejní přihlášky 1850–1914 |
| `obeti.py souhlas` / `hledat --prijmeni P …` / `detail <odkaz>` | oběti nacistického pronásledování z českých zemí (holocaust.cz); **souhlas s podmínkami vstupu potvrzuje uživatel sám** (`!python3 -I tools/obeti.py souhlas`), Claude ho nepotvrzuje |
| `arolsen.py souhlas` / `hledat "Příjmení Jméno rok" [filtry]` / `karta <id> out.jpg` | Arolsen Archives: vězni, oběti, nuceně nasazení, vysídlení; **souhlas s prohlášením portálu potvrzuje uživatel sám** (`!python3 -I tools/arolsen.py souhlas`), Claude ho nepotvrzuje |
| `soal_zoomify.py` | snímek SOA Litoměřice (knihu najdi v prohlížeči); ZA Opava jen v prohlížeči (`portaly.md`) |
| `cintoriny.py` | hroby na slovenských hřbitovech (cintoriny.sk): kdo leží v hrobě, data narození a úmrtí |
| `mauthausen.py hledat "Novak" [--stran N]` | zemřelí v koncentračním táboře Mauthausen a pobočkách (Raum der Namen): datum a místo narození a úmrtí |
| `zayt.py` | židovské a kontrolní matriky a familiantské knihy (zayt.org): hledání knih, snímek, přehled jmen |
| `matricula_dl.sh`, `matricula_batch.sh` | snímky z Matriculy (Rakousko, Bavorsko, Polsko…) |
| `anno.py`, `anno_snap.py`, `kramerius.py` | noviny: ANNO (rakouské, `--ztraty` = seznamy ztrát 1914–1919), Kramerius (české) |
| `mapa_knihy.py` | mapa knihy po vsích a montáž sloupce jmen (`matriky.md`) |
| `fary.py` | společný přehled ves → fara → archiv po obdobích s dostupnými roky knih; převzetí z hledání MZA podle obce (`data.md`) |
| `knihy.py` | společné pomůcky ke knihám: rejstřík, mapa rok/ves → snímek, folio = snímek, chybějící roky, písmo, tipy (`data.md`) |
| `folio.py` | folio nebo strana → číslo snímku z několika známých dvojic (`matriky.md`) |
| `cache.py` | sdílená mezipaměť snímků; uložení snímku z prohlížeče |
| `ged_import.py`, `ftb_export.py` | rodinný strom (GEDCOM, záloha MyHeritage); `--ged-id` vazba osob na strom (`ged`, `uid`) – `data.md` |
| `ged_export.py` | export rodokmenu do GEDCOM (ZIP s obrázky, `--slozka` rozbalený; do MyHeritage s obrázky jen přes Family Tree Builder) – `data.md` |
| `vyrez.py`, `ramecek.py`, `overit.py` | výřez zápisu (zlomky stránky), rámeček (zlomky výřezu, `--pozn` poznámka), ověření čtení na dvou polovinách |
| `zapis.py` | zápis do `data/*.json` a odkazů `r` v `osoby.py` beze změny formátu |
| `mista.py` | místa pro mapu (OpenStreetMap) |
| `brno_encyklopedie.py hledat "text"`, `detail osobnosti:<id>` | Encyklopedie dějin města Brna: osobnosti s adresami, povoláním a hrobem (brněnští předci) |
| `napady.py` | náměty na zajímavosti z dat |
| `kontrola.py` | kontrola dat; hlásí i citlivé údaje na webu a kdy psát příběh |
| `slusne.py` | brzda proti zablokování archivem (`stav`, `zastav`, `odblokuj`) |
| `export_web.py`, `fan_chart.py` | data → web (volá ho `npm run data`); vějíř jako plakát k tisku |
