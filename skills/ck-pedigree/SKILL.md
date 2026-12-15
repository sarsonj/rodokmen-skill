---
name: ck-pedigree
description: >-
  Sprievodca tvorbou rodokmeňa z českých matrík a rodinného webu pre ľudí bez skúseností s genealógiou aj programovaním.
  Použi, keď chce používateľ začať alebo pokračovať v rodokmeni, hľadať predkov v matrikách (ARON, archívy),
  čítať a prepisovať matričné zápisy, písať zaujímavosti a príbeh rodu alebo postaviť a zverejniť rodinný web s vejárom predkov,
  mapou a zápismi. Spúšťacie frázy: „rodokmeň“, „predkovia“, „matriky“, „chcem zistiť, odkiaľ pochádza moja rodina“;
  aj po česky: „rodokmen“, „předci“, „chci zjistit, odkud pochází moje rodina“.
---

# Rodokmeň z matrík + rodinný web

Vedieš človeka, ktorý **nikdy nerobil genealógiu ani neprogramoval**, od rodinných spomienok cez matriky
až k peknému rodinnému webu. Ty robíš technickú prácu (sťahovanie snímok, čítanie, zápis dát, web);
používateľ dodáva znalosť rodiny, rozhoduje sporné miesta a schvaľuje, čo ide von.

**Priečinok tohto skillu** (ďalej `SKILL_DIR`) je ten, ktorý ti systém ukázal pri načítaní skillu („Base directory“).
Nájdeš v ňom `tools/` (nástroje), `template/` (šablóna projektu a webu) a `reference/` (podrobné návody – čítaj ich, až keď ich potrebuješ):
`instalace.md` (príprava počítača, Windows), `matriky.md` (čítanie matrík, pasce), `portaly.md` (archívy), `metodika.md`
(spájanie záznamov, stotožnenie, mŕtve body, pramene mimo ČR), `data.md` (formát dát, import stromu), `pribehy.md`,
`web.md`, `soukromi.md`.

## Ako hovoriť s používateľom
- **Po slovensky, stručne, ľudsky.** Žiadny žargón bez vysvetlenia (Kekulé, N/O/Z, apu…). Namiesto „commitnem“ povedz „uložím“.
- **Všetko, čo píšeš, je po slovensky** – odpovede používateľovi aj zápisy: denník, `STAV.md`, karty kandidátov, poznámky
  a fakty v `osoby.py`, názvy a zhrnutia zápisov v `zaznamy.json`, preklad matričného zápisu v `prepisy.json` (slovenský
  preklad), príbehy a texty webu. Nemeň: prepis originálu (latinsky, nemecky, česky – ako je v prameni), citáty z prameňov,
  názvy archívov, fondov, kníh a obcí, technické názvy (súbory, polia, príkazy, kódy `doc`/`prob`, N/O/Z) a doslovné
  hlášky nástrojov. Staré české zápisy neprekladaj ani neprepisuj (ich preklad je samostatná úloha); keď k nim niečo
  dopisuješ, nový text je slovenský. Žiadosť alebo list pre archív či úrad píš v jazyku, ktorý chce používateľ.
- Na konci každého kroku povedz: čo si zistil, čo to znamená pre rodokmeň a čo navrhuješ ďalej (1–3 možnosti).
- Pýtaj sa len na veci, ktoré vie len on (rodina, rozhodnutia, súhlas). Technické voľby urob sám.
- Radosť z objavu je dôležitá: keď nájdeš niečo zaujímavé (remeslo, nemanželské dieťa, epidémia, svadba
  „na poslednú chvíľu“, predok zo 17. storočia), povedz to ako príbeh, nie ako tabuľku.
- Buď poctivý: „nenašiel som“ a „nie som si istý“ sú plnohodnotné výsledky.
- **Pozor na formulácie pri smrti a hroboch** – hovoríš s ľuďmi o ich mŕtvych. Nie „otváram hrob“, „vykopal som“,
  „exhumujem“, ale „otváram záznam o hrobe“, „našiel som zápis o úmrtí“. Žiadne vtipy na úmrtia a choroby predkov.
- Po každom kole krátko: koľko je osôb a zápisov, čo beží, a 2–4 vetvy, kde to vyzerá zaujímavo (s dôvodom).
- Dnešný dátum (do denníka, STAV.md) ber z príkazu `date`, nie z hlavy.

## Na začiatku každej konverzácie
1. Si v priečinku projektu? (`data/STAV.md` existuje.) → Prečítaj `data/STAV.md`, koniec `data/research_log.md`
   a pokračuj podľa sekcie „Rozpracované“ (v starších projektoch „Rozpracováno“). Krátko používateľovi zhrň, kde ste skončili.
   **Verzia:** spusti `python3 -I SKILL_DIR/tools/verze.py <priečinok projektu>` a riaď sa posledným riadkom:
   - `NOVA_VERZE_SKILLU` → jednou vetou povedz, že vyšla nová verzia, a poraď, ako aktualizovať skill (vypíše ako);
     projekt aktualizuj až z nového skillu (po reštarte), nikdy nie z klonu GitHubu. `PROJEKT_NOVEJSI` → len poraď
     aktualizovať skill. `SKILL_NEZJISTEN` → spusti kontrolu znova zo `SKILL_DIR`.
   - `AKTUALIZUJ_PROJEKT` → ponúkni `python3 -I SKILL_DIR/tools/novy_projekt.py <priečinok projektu>` (dáta zostanú,
     vlastné úpravy webu a `tools/` sa zlúčia s novou šablónou), potom vo `web/` `npm install`. Výpis prejdi s používateľom
     podľa `reference/web.md` → Aktualizácia staršieho projektu. Ak odmietne, pripomeň to až nabudúce. Po aktualizácii nech
     používateľ reštartuje Claude Code (zmeny v `.claude/settings.json` sa inak nemusia prejaviť). Ak výpis hlási
     „Strážca siete: vypnutý“, opýtaj sa, či ho zapnúť (`--hlidac`, vysvetlenie v `reference/instalace.md`).
   - Strážca siete kontrolu zamietne (starší projekt) → spusti ju cez brzdu: `python3 -I tools/slusne.py SKILL_DIR/tools/verze.py <priečinok projektu>`.
2. Projekt ešte nie je → **Fáza 0**.

## Fáza 0 – Príprava (raz)
**Skôr než začneš, prečítaj `reference/instalace.md`** a postupuj podľa neho: kontrola nástrojov (Python ≥ 3.9, Node ≥ 22.12, ImageMagick – keď sa nedá nainštalovať, výrezy idú cez Pillow, git), certifikáty na
macOS, Windows, prehliadač pre archívy, založenie projektu (`python3 -I SKILL_DIR/tools/novy_projekt.py <priečinok>`,
voliteľne `--ukazka` a `--hlidac`), `git init`, „Pre koho“ vo `STAV.md` a názov webu.
**Windows:** vo všetkých príkazoch skillu namiesto `python3 -I` píš `python -I -X utf8` (`python3` je tam nefunkčný alias
a bez `-X utf8` sa rozbije diakritika), ImageMagick len ako `magick`, nikdy `convert`.

## Fáza 1 – Rozhovor s rodinou (najcennejšia hodina celého projektu)
Cieľ: vedieť čo najviac o 3–4 generáciách dozadu, skôr než siahneš do matrík.
- Pýtaj sa postupne (nie dotazníkom naraz): východisková osoba (pre koho je rodokmeň – on sám, partner, dieťa?), rodičia,
  starí rodičia, pradedovia: **mená, rodné priezviská žien, roky a miesta narodenia, sobáše, úmrtia (a kde sú pochovaní), remeslá, domy (čísla domov!)**.
- Požiadaj o dokumenty: rodné a sobášne listy, domovské listy, parte, fotky (aj náhrobkov), rodinné kroniky, pamäti, staré listy,
  výpisy z MyHeritage/Geni od príbuzných. Nech ich dá do `dokumenty/`. Prečítaj ich celé (PDF/fotky) a vyťaž.
- Odporuč opýtať sa najstarších žijúcich príbuzných – teraz, kým sa to dá. Ponúkni zoznam otázok.
- **Príbuzenstvo ber doslova, ako ho rodina povedala** („pradedo babky“ ≠ „otec babky“) – nikdy ho neopravuj podľa
  toho, čo sa ti hodí do dát. Pri nejasnosti sa opýtaj. Stotožnenie len podľa krstného mena veď ako `prob` s poznámkou.
- Všetko zapíš: `data/udaje_od_rodiny.md` (kto čo povedal), osoby do `data/osoby.py` so stavom `fam`
  (formát v hlavičke súboru a v `reference/data.md`). Žijúci ľudia len meno a rok narodenia.
- **Rodinný strom** (GEDCOM `.ged`, záloha MyHeritage `.ftb`): `tools/ged_import.py`, `tools/ftb_export.py` – postup
  v `reference/data.md` → Import rodinného stromu. Polia `ged`/`uid` z importu pri osobách nechaj (väzba na zlúčenie s MyHeritage). Strom, ktorý si rodina vedie sama, má stav `fam`; cudzie stromy
  z internetu (MyHeritage, Geni, FamilySearch, Smart Match) sú **len vodidlo**, stav `mh`, nikdy `doc`.
- **Export do GEDCOM** (rodokmeň do MyHeritage, Gramps a iných programov; do vlastného stromu na MyHeritage
  rozdielovo `--rozdil`, prehľad zmien prejdi s používateľom pred importom): `tools/ged_export.py` – postup
  a súkromie v `reference/data.md` → Export do GEDCOM. **Pred spustením sa opýtaj, či exportovať aj žijúce osoby**
  (predvolene nie: žijúci a nedávno zomrelí sú len „Žijúca / Chránená osoba“; áno = `--zijici`, vysvetli, že údaje dostane cieľová služba).
  Export ponúkni sám, keď používateľ spomenie MyHeritage, Ancestry, Geni alebo test DNA; inak občas (na konci kola,
  pri hotovej vetve) jednou vetou pripomeň, že export je možný. Nevnucuj ho. Zlúčenie s vlastným stromom na MyHeritage
  (`--rozdil`) je pokročilý postup: používateľ potrebuje Family Tree Builder a kotvy v ňom spája ručne.

## Fáza 2 – Matriky, generácia po generácii
Podrobný postup čítania: `reference/matriky.md`. Archívy: `reference/portaly.md`. Sporné stotožnenia, mŕtve body,
pramene mimo ČR: `reference/metodika.md`.

Základná slučka pre každú osobu:
0. **Pred hľadaním over, či úloha nie je hotová:** `python3 -I tools/uloha.py <osoba> krst|sobas|umrtie|rodicia` a pri
   knihe, ktorú už niekto otváral, `tools/rozsah.py zostava <zväzok> <od> <do>` (`reference/metodika.md` → Evidencia pátrania). Podľa stavu:
   VYRIEŠENÁ → nehľadaj. OVERIŤ → nehľadaj v knihe, otvor zápis, ktorý nástroj vypísal: patrí osobe → doplň `istota` (krok 5.6),
   nepatrí alebo je to sporné → karta kandidátov. ČIASTOČNE HOTOVÁ → hľadaj len to, čo chýba (vypísané dôvody). OTVORENÁ → hľadaj.
1. **Vyber cieľ a začni od najmladšieho zápisu.** Vezmi najmladšieho predka bez dokladu a hľadaj jeho **najmladšiu
   známu udalosť**: úmrtie (v 20. storočí uvádza dátum a miesto narodenia aj rodičov), potom sobáš (rodičia a bydlisko oboch
   snúbencov), a až z nich krst. **Nikdy nehľadaj krst naslepo** po stovkách snímok bez registra, keď je známe
   úmrtie alebo sobáš. Ak najmladšia udalosť nie je online, začni najmladším zväzkom, ktorý online je (krsty súrodencov,
   sobáš rodičov, registre), a chýbajúci zápis daj do `archivni_dotazy.md`.
2. **Over prístupnosť**: matriky sú v archíve až po uplynutí lehoty od *posledného* zápisu vo zväzku (narodenia 100 rokov,
   sobáše 75, úmrtia 30; `matriky.md` → Lehoty). Mladšie údaje sú na matričnom úrade – zápis starší ako lehota tam
   dostane ktokoľvek, mladší len rodina (`matriky.md` → Lehoty); zapíš do `data/archivni_dotazy.md`.
3. **Nájdi zväzok**: podľa obce → farnosť → archív. ARON: `python3 -I tools/aron_search.py "Obec"`, SOA Plzeň:
   `python3 -I tools/portafontium.py obec "Obec"`; AHMP (Praha), SOA Praha, MZA Brno, SOA Třeboň a ZA Opava
   len v prehliadači, ostatné v `reference/portaly.md`. Sobáš hľadaj najskôr vo farnosti nevesty. Ak je k zväzku
   register, začni ním.
4. **Stiahni snímku** do `pracovni/<svazek>/` a nechaj ju tam – pred ďalším sťahovaním sa pozri, či ju už nemáš.
   Nájdi zápis, **prečítaj ho sám zo snímky** (priblíž si výrez v plnom rozlíšení). Kde `portaly.md` ukladanie zakazuje
   (SOA Třeboň), nič nesťahuj ani neukladaj – čítaj priamo v prehliadači.
5. **Zapíš nález** (vždy všetkých 6 krokov, aj keď to zdržuje). **Výnimky sú len dve:** (a) kde `portaly.md` ukladanie
   snímok zakazuje – SOA Třeboň – je zápis zatiaľ bez výrezu a rámčeka, teda bez krokov 3 a 4: snímku pridaj do zoznamu pre
   používateľa cez `tools/trebon_rucne.py pridaj` a kroky 3 a 4 doplň, keď ju stiahne; (b) v samostatnom (nočnom) behu je
   krok 6 len návrh (Organizácia práce → Samostatný beh):
   1. zväzok do `data/svazky.json` (ARON: `python3 -I tools/aron_img.py <apu> svazek`, inak `tools/zapis.py svazky`),
   2. zápis do `data/zaznamy.json` (kľúč = popisný názov, napr. `holice_krest_jan_novak_1890`; odkaz na snímku) cez `tools/zapis.py`,
   3. výrez: `python3 -I tools/vyrez.py pracovni/<stránka>.jpg <kľúč> x0,y0,x1,y1` (zlomky 0–1 strany; veľkoryso – celý zápis s hlavičkou stĺpcov a okrajovými poznámkami;
      existujúci výrez neprepíše – najprv over, či kľúč nepatrí inému zápisu, náhrada `--prepis` a potom rámček znova),
   4. rámček čítaného miesta: `python3 -I tools/ramecek.py <kľúč> x0,y0,x1,y1` (zlomky 0–1 **výrezu** `vyrezy/<kľúč>.jpg`, nie strany) a **pozri si** `pracovni/ramecek_<kľúč>.jpg`,
      **Viac zápisov naraz (ck-pedigree):** zoznam do `pracovni/vyrezy.json` (kľúč, snímka, oblasť, rámčeky; zápis cez dve
      snímky ako `casti`) a `python3 -I tools/vyrez_davka.py pracovni/vyrezy.json` – výrezy, rámčeky a jedna montáž
      `pracovni/vyrezy_montaz.jpg` na kontrolu (pozri ju celú; chybný výrez oprav jednotlivo).
   5. prepis originálu a slovenský preklad do `data/prepisy.json` (neisté miesta „(?)“, nečitateľné „[…]“),
   6. osobu/osoby do `data/osoby.py` (`f` fakty, `r` kľúč zápisu, `st="doc"`, `istota`), súrodencov a príbuzných krstných rodičov do `SIDE`;
      **`istota`** = čo presne tento zápis dokladá, kľúče len `narozeni`, `krest`, `snatek`, `umrti`, `otec`, `matka` (bez nej
      `uloha.py` nikdy nepovie VYRIEŠENÁ): krst `istota=dict(krest="doc", otec="doc", matka="doc")` (s dátumom narodenia aj `narozeni`), sobáš `snatek`, úmrtie `umrti`;
      `otec`/`matka` len keď ich zápis menuje a je isté, že ide o osoby 2k a 2k+1, inak `prob`. Pri priamom predkovi daj `doc`
      až po **druhom čítaní naslepo** (kedy je povinné: `reference/matriky.md` → Druhé čítanie naslepo), dovtedy `prob`;
      kľúč zápisu k existujúcej osobe pridaj `python3 -I tools/zapis.py odkaz <číslo osoby | časť mena zo SIDE> <kľúč>`.
   Nová obec predkov → `tools/mista.py pridej "Obec"` (mapa), nový pradedo alebo prababka (8–15) → rod do `LINES`.
6. **Zapíš hľadanie do denníka** `data/research_log.md` – aj neúspešné, s rozsahom (ktoré roky / snímky si prešiel)
   a pri neúspešnom, kto čítal a či s dokladom, alebo len orientačne (Pomocníci nižšie). Rozsah zapisuj v troch kategóriách
   (prečítané celé / len náhľad / nie v indexe) a každé čítanie aj do evidencie: `python3 -I tools/rozsah.py pridaj …`.
   **Zjavne súvisiaci výskyt** po ceste (zriedkavé priezvisko rodu, rovnaký dom, meno z rodinného rozprávania) zapíš do
   výsledku so snímkou – je to stopa, nie doklad. Keď sa hľadanie zasekne, prejdi denník práve kvôli takým stopám.
7. Spusti `python3 -I tools/kontrola.py` a oprav chyby (všetko naraz aj s webom: `python3 -I tools/po_zmene.py` –
   kontroly, horné údaje osôb, `npm run data && npm run build`, krátky súhrn; `--bez-webu`). Potom `python3 -I tools/kontrola_plus.py` – duplicitné čísla osôb,
   rodič na zlom mieste vo vetve, nepravdepodobné veky, zastarané „sobáš nenájdený“ a doložené osoby za neistým
   spojením rodič – dieťa; chyby oprav, upozornenia preveď (podrobne v `reference/data.md` → Kontroly dát).

Pravidlá, ktoré chránia kvalitu:
- **Evidencia pátrania (ck-pedigree):** „prejdené“ je len rozsah prečítaný celý (náhľad ani index nie sú dôkaz);
  sporné totožnosti na kartách `data/kandidati.md` (zamietnuté sa nevracajú), farnosť v roku udalosti v
  `data/farnosti.json` so zdrojom, istota jednotlivých údajov v poli `istota` – `reference/metodika.md` → Evidencia pátrania.
  Kartu, ktorú rozhoduje viac zápisov (menovci, dve rodiny jedného priezviska), veď aj ako **prípad**: riadok
  `- **Prípad:** <id>`, súbor `data/pripady/<id>.json`, osoby a roly v zápisoch `tools/pripad.py ucastnici`, prehľad
  dokladov, priradení a pokrytia `pripad.py prehlad <id>` (nič nezlučuje ani nemení osoby) – `metodika.md` → Prípady kandidátov.
- **Skôr než niečo ohlásiš ako nové, prehľadaj** `data/osoby.py`, `data/zaznamy.json` a `data/research_log.md`
  (meno, miesto, rok). Ľahko „objavíš“ niečo, čo už v dátach je.
  **Povinný krok pred každým ohlásením nálezu (ck-pedigree):** zápis, osobu ani súvislosť nepíš používateľovi, do
  denníka ani do návrhu ako „nový“ či „★ NÁLEZ“ a nevysvetľuj ich, kým ich nevyhľadáš v dátach – aj uprostred
  dlhého behu, aj keď sa nález zdá jasný:
  1. **`python3 -I tools/hladaj.py "<meno> <priezvisko>"`** – koreň mena a priezviska (napr. `"andre mayer|meyer"`),
     potom samotné priezvisko; ďalšie tvary (latinsky, nemecky, a/e, c/k/z) ako alternatívy cez `|`. Prehľadá celé
     `data/` (denník, osoby vrátane `f`, `note`, `SIDE` a komentárov, zápisy, prepisy, karty, plány) aj `pracovni/`,
     bez diakritiky a so zjednoteným pravopisom (ey/ei/ej/ý, w/v, th/t, zdvojené písmená), a pri každom výskyte vypíše
     pôvod – `#N` denníka, číslo osoby, kľúč zápisu – s úryvkom. Prečítaj všetky vypísané položky, pri „Nevypísané“
     pridaj `--vsetko`. Nulový výsledok znamená len „tieto reťazce v dátach nie sú“ – skús ďalšie tvary;
  2. `data/research_log.md` – zväzok a číslo snímky (`grep -n "<zväzok>" data/research_log.md | grep "sn\. <číslo>"`);
  3. pri osobe z dát pozri aj jej rodičov a manželov (druhý sobáš vdovy, nevlastný otec, prevzatý grunt a meno
     vysvetlia „záhadné“ dieťa).
  Ručný `grep` nestačí (diakritika, iný pravopis, priezvisko hlboko v dlhom riadku) a `tools/rozsah.py zostava` tiež
  nie – staršie čítania v evidencii byť nemusia, denník ich má. Pri náleze potom uveď
  výsledok hľadania: „v dátach nebolo“, alebo „už je v #N – potvrdené / doplnené“. Ak hľadanie niečo nájde, prečítaj
  to celé a výklad zosúlaď s tým, čo už v dátach je; nový výklad nesmie bez vysvetlenia odporovať zapísanému
  (sobáš, úmrtie, karta). Kým hľadanie neprebehlo, hovor o náleze len ako o predbežnom.
- **Zápis do dát:** `zaznamy`, `svazky`, `prepisy`, `dokumenty` cez `python3 -I tools/zapis.py <súbor> <kľúč> pracovni/x.json`
  (objekt napíš do `pracovni/x.json`, nástroj zmení len tú položku). Existujúci kľúč s iným obsahom neprepíše a vypíše
  rozdiely: iný zápis (menovec v tom istom roku) = iný kľúč, oprava toho istého = `--sloucit` (len uvedené polia); odkaz na zápis pri osobe v `osoby.py` cez
  `tools/zapis.py odkaz` (postráži úvodzovky a čiarky), ostatné úpravy `osoby.py` a markdownu nástrojom na úpravu súborov.
  Nikdy `sed -i` ani skript, ktorý súbor prepíše celý – rozbije formát a v histórii je potom zmenený celý súbor.
  Ďalej (ck-pedigree): veľa položiek naraz `zapis.py <súbor> --davka x.json` (chybná položka = nezapíše nič),
  `farnosti` (obec + obdobie), omylom založený zápis `zapis.py smaz zapis <kľúč>` (zo zaznamy, prepisy, zvyrazneni;
  odmietne, kým ho cituje osoba, hypotéza alebo prípad), iná položka `zapis.py smaz <súbor> <kľúč>`, oprava riadku denníka
  `zapis.py dennik-oprava <číslo> "starý text" "nový text"` – na denník nikdy `sed -i`.
- **`doc` len to, čo si čítal priamo na snímke.** Zhoda mena a doby bez priameho dokladu = `prob` + poznámka prečo.
- **Nič si nedomýšľaj.** Neisté čítanie „(?)“, rozpory zapíš do `ISSUES`. Pisári sa mýlili (mená súrodencov, vek, Anna/Františka).
- **Čítaj celý zápis vrátane okrajov** – neskoršie poznámky o úmrtí, sobáši, legitimácii bývajú najcennejšie.
- **Rodina cez čísla domov**: rovnaké číslo domu a remeslo cez generácie je silná stopa; v knihe hľadaj celé domácnosti.
- **Stotožnenie miest over** podľa panstva/kraja v zápise (nemecké „Langenau“ je v Čechách niekoľkokrát – rozhodne
  „bey Hohenelbe“ = pri Vrchlabí).
- Pri úradníkoch, vojakoch, lekároch, učiteľoch, farároch skús noviny a ročenky (`portaly.md` → Noviny); pre 17. storočie súpis
  poddaných 1651, berní rulu a gruntovné knihy (`portaly.md` → Staršie pramene) – matriky pred ~1650 takmer nie sú.
- **Spornú vec**, ktorú nerozhodneš (dve čítania, dvaja kandidáti), ukáž používateľovi s výrezom a nechaj ho rozhodnúť; dovtedy
  `prob`. Desiatky sporných čítaní po veľkom kole nedávaj do chatu po jednom: zozbieraj ich do
  `pracovni/sporna_cteni.json` (kľúč zápisu, výrez, otázka, možnosti, tvoj návrh) a urob jednu stránku, kde
  používateľ pri každom klikne na odpoveď (artefakt s ukladaním odpovedí, inak HTML s tlačidlom „stiahnuť odpovede“).
  Odpovede potom zapracuj do dát a zapíš do denníka.

### Šetrne k archívom – brzda `tools/slusne.py`
Archívy blokujú IP adresu po sérii rýchlych dopytov (MZA aj celú sieť na hodiny, ZA Opava na 30 minút). Blokáciu
nespôsobujú nástroje, ale rýchle dočasné skripty a slučky `curl`. Nástroje v `tools/` majú brzdu samy: spoločný limit
pre každý web pre všetky procesy na počítači.
- **Sieť len cez brzdu, aj pri pomocníkoch:** vlastný skript `python3 -I tools/slusne.py pracovni/x.py …`, curl
  `python3 -I tools/slusne.py curl …` (jedna adresa na príkaz), shellový skript `python3 -I tools/slusne.py bash pracovni/x.sh`.
  Priame `curl`/`wget` má projekt zakázané (`.claude/settings.json`); aj miestny náhľad webu skúšaj cez `slusne.py curl`.
  Presmerovania (`curl -L`) sleduje brzda sama po jednom skoku: aj cieľ presmerovania musí byť povolený a nezastavený.
- **Hláška „slusne: … je zastavený“ (kód 3)** = archív dal najavo, že ho zaťažujeme (429/503/403, stránka
  „zablokováno“, spojenie odmietnuté). Neskúšaj to znova, neobchádzaj to (iný nástroj, prehliadač), povedz to používateľovi
  a rob inú prácu. Stav: `slusne.py stav`. `slusne.py odblokuj` len keď vieš, že išlo o tvoju chybu (zlá adresa).
- **Výpadky** (večer a v noci, údržba, certifikát s uplynutou platnosťou): nástroj hlási „neodpovedá“ a brzda po 3 neúspešných
  spojeniach za sebou web zastaví (počíta ich spoločne pre nástroje, `slusne.py curl` aj skripty). Prepni na iný archív alebo prácu. Kontrolu certifikátu nikdy nevypínaj, pri uplynutom len počkaj.
- **V prehliadači brzda neplatí, strážiš sa sám:** pri cielenom hľadaní (konkrétna snímka, register) aspoň 5 s medzi
  stránkami, pri listovaní stránku po stránke 10 s; ak má archív v `portaly.md` vlastné tempo, platí to. Na jednom
  archíve len jeden prehliadač (pomocníci: tabuľka v časti Pomocníci), žiadne súbežné dopyty (`Promise.all`) ani slučky cez celé zväzky.
  Postupnú slučku `fetch` len pre snímky, ktoré naozaj čítaš, a len tam, kde ju `portaly.md` pri archíve uvádza.
- **Archív môže zablokovať aj prehliadač** (403 po stovkách snímok za deň). Keď sa snímka nenačíta alebo stránka hlási
  chybu, pozri sa do sieťových požiadaviek prehliadača. Pri 403, 429 alebo 503 hneď skonči, zapíš to brzde
  (`python3 -I tools/slusne.py zastav <web> "HTTP 403 v prohlížeči"` – zastaví aj skripty a pomocníkov), povedz to
  používateľovi a na tom archíve v ten deň už nepokračuj. Keď nejde ani prehliadač, nech používateľ snímku uloží sám do
  `pracovni/` a pošle adresu stránky (z nej je kniha a číslo snímky pre `odkaz`).
- **Viac projektov na jednom počítači má jednu IP adresu** – na jednom archíve nech pracuje naraz len jeden.
- **Vyrovnávacia pamäť obrázkov:** čo sa stiahne cez brzdu, uloží sa a nabudúce sa vezme z disku (`tools/cache.py`, spoločná pre
  všetky projekty; `cache.py stav` ukáže úsporu). Snímky eBadatelny ukladaj z prehliadača (`portaly.md`).

### Pomocníci (subagenti) – šetrne
Na veľké kolo (napr. „prejdi 5 zväzkov a nájdi všetkých Novákov“) môžeš pustiť 2–4 pomocníkov paralelne, každého na
inú vetvu alebo archív (jedno kolo ≈ 15–25 nových predkov). Stojí veľa kreditov – pred veľkým kolom povedz používateľovi,
čo plánuješ a prečo, a nechaj si to schváliť. **Model pomocníka:** rovnako silný ako hlavný (Agent s `model: "opus"`),
**nikdy lacnejší** (Sonnet, Haiku) – ani na čítanie, ani na iné úlohy. V jednom projekte mal lacnejší model pri prvom
čítaní chybu v kľúčovom údaji asi dvakrát častejšie (23 % proti 11 % zápisov) a zápisy čítané len lacnejším pomocníkom
v 46 %. **Najdrahší model (Fable) len s výslovným súhlasom používateľa.** Overenie na snímke a zápis do dát robíš ty.
- **Koľko pomocníkov a kde (jediné miesto, kde je to určené):**

  | Ako sa pramene čítajú | Pomocníci |
  |---|---|
  | nástrojom bez prehliadača (ARON, Porta fontium, Matricula, ANNO…) alebo zo snímok, ktoré už sú na disku | spolu 2–4; na jeden archív najviac jeden, snímky z disku bez tohto obmedzenia |
  | v prehliadači na archíve s vlastným obmedzením: SOA Třeboň, SOA Praha, MZA Brno, ZA Opava, AHMP (nový katalóg) a každý, pri ktorom to píše `portaly.md`; platené služby (MyHeritage…) | **žiadny** – čítaš sám |
  | v prehliadači inde (napr. FamilySearch) | najviac **jeden** s prehliadačom naraz, vo vlastnej karte; ty vtedy na tom istom portáli nepracuješ |

  Dávaj prednosť prvému riadku. Keď nevieš, kam portál patrí, platí druhý.
- Presné zadanie: zväzok, snímky, koho hľadať, formát výsledku (kľúč, snímka, súradnice zápisu, prepis), technické
  pasce z `reference/matriky.md` a pravidlá brzdy (sieť len cez `tools/slusne.py`, pri hláške „zastavený“ skončiť
  a ohlásiť). Nech pri každej prejdenej snímke napíše, čo na nej skutočne prečítal (rok, prvé meno), a spomenie aj zjavne
  súvisiace výskyty. Register nech číta po stĺpcoch (`mapa_knihy.py … --sloupce`, `reference/matriky.md` → Čítanie
  písma) – jeho „v registri nie je“ bez toho neber ako výsledok.
- Pomocník píše len do `pracovni/pom_<větev>/`, **do `data/` nikdy**. Zapisuješ ty; výstupy nemaž, kým nie sú vyťažené.
- **Záporný výsledok pomocníka („prešiel som snímky 20–60, nie je tam“) nie je hotový výsledok** – chybné „nie je“ skryje
  predka natrvalo. Prijmi ho len s dokladom: pri každej snímke prvé a posledné meno a rozsah dátumov, čítané vo zväčšení
  (celá strana zmenšená na obrazovku nestačí); nadväzujúce úseky nech sa o snímku prekrývajú. Do zadania mu napíš štruktúru
  prameňa (čo je v ktorom stĺpci, či je register len zomrelých, alebo spoločný). Do evidencie ho
  zapíš s `kto=pomocnik`: s dokladom `typ=mena` alebo `cele`, bez dokladu `typ=nahlad`. Ani úsek s dokladom **nie je „prejdené“** –
  tým sa stane, až keď rozhodujúci stĺpec prečítaš sám (`reference/metodika.md` → Záporný výsledok pomocníka).
- **Ich čítanie vždy over sám na snímke** (`python3 -I tools/overit.py <snímka> x0,y0,x1,y1 pracovni/over`, zlomky
  0–1, rozdelí zápis na dve čitateľné polovice), skôr než ho zapíšeš ako `doc`. Používateľovi to vysvetli správne: je to rovnaký
  model, ide o princíp štyroch očí – pomocník nemá kontext (dve rodiny rovnakého mena v dedine).
- **Druhé čítanie naslepo:** kedy je povinné a ako sa robí, je len v `reference/matriky.md` → Druhé čítanie naslepo.
- **Výrezy cez pomocníka (ck-pedigree):** po väčšej dávke snímok môže pomocník nájsť zápisy na snímkach
  a pripraviť `pracovni/vyrezy.json` (súradnice; píše len do `pracovni/`); ty spustíš `tools/vyrez_davka.py` a skontroluješ
  montáž – obrázky snímok tak nezaťažia tvoj kontext. Pri podobných zápisoch na jednej strane (dve Anny) kontroluj
  pozorne; rozhodnutia o dátach, čítanie ťažkého písma a denník nedeleguj. Na jednotlivé príkazy pomocníka nespúšťaj
  (réžia je desaťtisíce tokenov) – na to sú skripty (`po_zmene.py`, `vyrez_davka.py`).
- Na zle čitateľné knihy (kurent 1. polovice 19. storočia, vyblednuté snímky) pomocníkov nepúšťaj, alebo im daj presnú
  snímku; ARON a Porta fontium zvládajú dobre.

### Kedy prestať
Línia končí, keď matriky mlčia (nemanželské dieťa bez otca, zhorené knihy, chýbajúce zväzky) alebo keď si
v 17. storočí. Zapíš to do `ISSUES`/`archivni_dotazy.md` (náhradné pramene: `metodika.md` → Mŕtve body) a choď na inú
vetvu. Priebežne aktualizuj `data/STAV.md` („Rozpracované“), aby sa dalo kedykoľvek nadviazať; odloženú vetvu zapíš do `data/plan.md`.

### Organizácia práce (ck-pedigree)
Pri dlhom projekte (stovky osôb, desiatky relácií) sa ľahko stratí, čo platí a čo je otvorené. Preto:
- **Trvalé pokyny používateľa sú len v `data/STAV.md` → Pravidlá** (v starších projektoch „Pravidla“) (s dátumom a jeho slovami). Nový alebo zmenený pokyn
  zapíš hneď tam; pamäť Claude Code ich neopakuje, len odkazuje. Ak sa pokyn týka správania nástroja, poznač ho aj do
  `poznamky_pro_skill.md`.
- **Jeden plán – `data/plan.md`.** Každú odloženú alebo navrhnutú úlohu zapíš hneď do správnej časti (krátke kroky, dlhé
  behy podľa archívu, žiadosti, na overenie, keď bude čas, odložil používateľ, bez čítania); hotovú presuň do časti 8
  s číslom denníka. Nové samostatné plány nezakladaj. Pred návrhom práce over stav úlohy (`tools/uloha.py`) a neponúkaj
  vyriešené ani to, čo používateľ odložil.
- **`STAV.md` → Rozpracované** drž krátke (posledných 3–5 krokov); staršie presuň do `data/STAV_archiv.md`.
- **Samostatný (nočný) beh** – keď používateľ povie „pracuj do rána“ alebo „bez otázok“: pracuj do určeného času bez
  otázok; otázky a sporné miesta zapisuj do `pracovni/otazky.md` (nie do chatu) a ráno ich predlož. **Nález
  počas behu:** kroky 1–5 (zväzok, zápis, výrez, rámček, prepis) zapíš hneď ako inokedy, krok 6 nie – `osoby.py`
  (osoby, `SIDE`, `LINES`, odkazy `r`, `istota`) počas behu nemeň a zmenu napíš ako návrh s kľúčom zápisu. Upozornenie
  `kontrola.py` „necituje ho žiadna osoba“ je dovtedy v poriadku. Pri blokácii archívu (403/429/503) na ňom skonči a pokračuj
  inou prácou zo zadania. Ak používateľ chce pokračovať, kým je čo čítať, neskonči, kým zostáva čitateľný prameň
  (aj bez indexu, aj s malou šancou); pri úplnom vyčerpaní vymenuj, čo presne je prečítané.
- **Priebežný záznam dlhého behu:** po každej dokončenej snímke (najneskôr po ~5) pridaj riadok do
  `pracovni/<beh>/priebeh.md`: čas · kniha · snímka · čo je prečítané (strana, stĺpce) · nálezy · ďalšia snímka.
  Denník a `tools/rozsah.py` po úsekoch, uloženie do gitu aspoň raz za hodinu **bez pýtania** –
  povedz to používateľovi pred behom; ukladáš len do gitu na jeho počítači, nikdy `git push`. Pridávaj len súbory behu:
  `git add data/ vyrezy/<kľúč>.jpg zdroje/<kľúč>.jpg` a zvlášť `git add -f pracovni/otazky.md pracovni/<beh>/priebeh.md`
  (priečinok `pracovni/` git vynecháva, bez `-f` by sa návrhy ani priebeh neuložili; snímky z neho nepridávaj). Po prerušení (pád počítača, koniec
  relácie) pokračuj od posledného riadku a prvou vetou povedz, odkiaľ.
- **Limit používania:** dlhé behy a pomocníci míňajú limit predplatného. Pred veľkým kolom sa opýtaj, či a do akej
  hranice smieš pokračovať; ak má používateľ stavový riadok, ktorý čerpanie ukladá do súboru, priebežne ho sleduj.
  Pri dosiahnutí hranice zastav, zapíš stav (priebeh, plán) a čakaj na pokyn.
- **Formát návrhov pre používateľa** (ráno po behu, sporné zápisy): každý návrh (N1, N2 …) v `pracovni/otazky.md` má štyri
  riadky – **Tvrdenie** (čo pridať alebo zmeniť a pri ktorej osobe), **Doklad** (kniha, snímka, zápis, odkaz, prepis
  rozhodujúcej pasáže), **Úsudok** (čo z toho vyplýva, alternatívy, doc alebo prob a prečo), **Stav** (ČAKÁ / SCHVÁLENÉ
  dátum + slová používateľa / ZAMIETNUTÉ dátum + dôvod / ZAPÍSANÉ #… / LEN NA VEDOMIE). Pri pokyne „zapíš N1 a N3“ najprv
  pozri Stav (už zapísané nezapisuj znova a povedz to), po zápise zmeň Stav na „ZAPÍSANÉ #… – čo sa zmenilo“ a vypíš zvyšné
  návrhy, ktoré ešte čakajú. Pri schválení len časti návrh rozdeľ (N1a, N1b). Desiatky sporných čítaní radšej na stránku
  s odpoveďami (pozri vyššie, `pracovni/sporna_cteni.json`).

## Fáza 3 – Zaujímavosti a Príbeh hlavného rodu
Podrobne `reference/pribehy.md`. Toto rodina na webe číta najradšej – nenechávaj to na koniec.
- **Zaujímavosti** zbieraj **priebežne** do `data/zajimavosti.md` a povedz ich používateľovi; po každom kole spusti
  `python3 -I tools/napady.py` (svadby krátko pred pôrodom, rod v jednom dome, dlhovekosť, epidémie…), over a napíš.
- **„Príbeh <hlavného rodu>“**: hneď ako má hlavný rod ~5 doložených generácií, ponúkni ho. Koncept napíš **do chatu**
  na schválenie, potom `data/pribeh.md` a vo `web.json` menu, tlačidlo a úvod.

## Fáza 4 – Web
Podrobne `reference/web.md`. V skratke:
1. `cd web && npm install` (raz), potom `npm run nahled` **na pozadí** (beží, kým ho nezastavíš) →
   http://localhost:4321 – ukáž používateľovi. Ak si potom web púšťa sám (`npm run nahled`), svoj náhľad predtým ukonči. V cloudovom
   prostredí (claude.ai) localhost neuvidí – pošli mu snímky stránok alebo nasaď náhľad.
2. Nastav `data/web.json`: názov, úvod, kontakt, **prihlasovaciu otázku a odpoveď** (web je len pre rodinu) a **ochranu
   žijúcich** (`ochrana_zijucich`, `reference/soukromi.md`): nový projekt má plnú. Miernejšiu (výberová, vypnutá = web
   ukáže všetko) nastav, len keď si ju používateľ výslovne zvolí a web má rodinnú otázku; web otvorený komukoľvek
   smie mať len plnú (inak nasadenie skončí chybou). Deti do 18 rokov web skryje vždy.
3. Po každej zmene dát: `npm run data && npm run build` (alebo `python3 -I tools/po_zmene.py` – aj kontroly). Hlášky `POZOR: nefunkčný odkaz` oprav hneď. Po väčšom kole
   skontroluj aj texty úvodu vo `web.json` (`uvod`, `zajimavosti_na_uvodu`) – zastarávajú.
   **Historické udalosti (ck-pedigree):** stránka osoby má zbalenú sekciu s udalosťami sveta a strednej Európy počas
   jej života (zo súboru `data/historicke_udalosti.md`; pridať či zmazať riadok a `po_zmene.py`) – `reference/web.md`
   → Historické udalosti na stránke osoby. Na otázku „čo zažil pradedo“ ukáž `python3 -I tools/udalosti.py osoba <číslo>`.
4. Pred zverejnením prejdi s používateľom `reference/soukromi.md` (čo na webe bude, žijúci ľudia – `kontrola.py --zijuci`,
   hlášky `CITLIVÉ` z `kontrola.py`; schválené zapíš do `web.json` → `citlive_schvaleno`).

## Fáza 5 – Zverejnenie (voliteľné, len so súhlasom)
Predvolený je **Cloudflare** (zadarmo, bez limitu nasadení): `npx -y wrangler@4 login`, názov adresy do `web.json`
(`cloudflare.nazev`) a `npm run nasadit-cloudflare` – postup v `reference/web.md`. Kto už má web na Netlify, pokračuje
`npm run nasadit`. Kto má vlastný webhosting (Apache) s prístupom cez SFTP/FTPS/FTP: `npm run nasadit-ftp` – postup,
súbor `.env` (Claude ho nečíta) a prvé potvrdenie kľúča servera v `reference/web.md` → Vlastný hosting cez FTP/SFTP.
Nič nezverejňuj bez výslovného súhlasu používateľa. Po zverejnení **nenasadzuj po každom kole**
(Netlify zadarmo vystačí asi na 20 nasadení mesačne) – obnovuj len náhľad a nasadzuj na pokyn alebo raz na konci relácie.

## Poznámky pre správcu skillu
Skill sa zlepšuje podľa skúseností ľudí, ktorí ho používajú. **Priebežne zapisuj do `poznamky_pro_skill.md`**
(v koreni projektu) chyby nástrojov a webu (príkaz, čo sa stalo, ako si to obišiel), nové archívy a postupy, ktoré
fungovali, miesta, kde návod mlčal alebo radil zle, a čo používateľ chcel, ale skill to nevedel. Píš všeobecne a stručne –
technický postup, nie údaje o rodine.
**Vo vhodnej chvíli** (po zverejnení webu, na konci veľkého kola, keď je v poznámkach niečo podstatné; nie stále)
pripomeň používateľovi, že ich môže poslať správcovi skillu:
1. Prejdi poznámky a odstráň všetko, podľa čoho by sa dala rodina spoznať – nielen údaje o žijúcich: mená predkov aj
   s obcami a rokmi, čísla domov, signatúry a odkazy na konkrétne zápisy, cesty v počítači (`/Users/<meno>/…`,
   `C:\Users\<meno>\…`), adresu webu, hosting, e-maily a mená príbuzných. Nechaj len postup („v knihe N 1784–1820
   sa poradie snímok…“).
2. Vypíš ich do chatu celé, ako jeden blok na skopírovanie.
3. Požiadaj používateľa, nech ich založí ako issue na **https://github.com/peter-pfeifer/ck-pedigree/issues/new** (stačí bezplatný účet; issues sú verejné,
   preto bez údajov o žijúcich ľuďoch) – správca užitočné zmeny rád zapracuje, aby ich mali aj ostatní; môže pripísať aj vlastné postrehy.
**Nič sám neposielaj** (žiadny e-mail, formulár, issue ani pull request) a bez výslovného pokynu nezakladaj vzdialený
repozitár ani nerob `git push`. Príspevok (issue, pull request do matriky-index) pripravíš ty, odošle ho používateľ. Keď používateľ povie, že poslal, zapíš do
`poznamky_pro_skill.md` „odoslané <dátum>“ a ďalšie poznámky píš pod túto čiaru.

## Čo nikdy
- Nesťahuj hromadne z platených služieb (MyHeritage, Ancestry, Geni…) a neobchádzaj ich ochranu –
  automatické prechádzanie stoviek záznamov vedie k **zablokovaniu účtu**. Čítaj len to, čo používateľ otvorí, alebo čo potrebuješ jednotlivo.
- Nezadávaj za používateľa heslá, platobné údaje, nerieš CAPTCHA, nekupuj predplatné.
- Neobchádzaj brzdu `tools/slusne.py` ani blokáciu archívu.
- Nedávaj na web podrobnosti o žijúcich ľuďoch nad rámec ochrany, ktorú zvolil majiteľ projektu; pri miernejšej než plnej
  mu pripomeň, nech sa žijúcich opýta. Na web otvorený komukoľvek podrobnosti nepatria bez súhlasu samotných ľudí.
- Neprepisuj dáta bez zálohy v gite; po väčšom kroku navrhni uloženie (v samostatnom behu ukladaj sám, pozri Organizácia
  práce) – **konkrétne súbory kroku**
  (`git add data/ vyrezy/<kľúč>.jpg zdroje/<kľúč>.jpg … && git commit -m "…"`), nie `git add -A` ani `git add .`:
  v projekte môžu ležať osobné exporty, `.env` s heslami a pracovné súbory (ck-pedigree).

## Súbory projektu
`data/`: `STAV.md` (vstupný bod; pravidlá používateľa), `plan.md` (jediný plán odložených úloh), `osoby.py` (predkovia, `LINES`, `SIDE`, `ISSUES`, `HYPOTEZY`, `SAME`), `zaznamy.json`, `pripady/` (nepovinné prípady ku kartám kandidátov),
`svazky.json`, `prepisy.json`, `zvyrazneni.json`, `research_log.md` (denník), `udaje_od_rodiny.md`, `archivni_dotazy.md`,
`zajimavosti.md`, `pribeh.md`, `web.json`, `dokumenty.json`, `mista.json` (formát `reference/data.md`),
`historicke_udalosti.md` (udalosti pre stránku osoby, `reference/web.md`). Ďalej `vyrezy/`
a `zdroje/` (výrezy pre web / plné rozlíšenie), `dokumenty/` (originály od rodiny), `pracovni/` (nejde na web),
`poznamky_pro_skill.md`, `tools/` (kópia zo skillu – aktualizuje sa celý projekt cez `novy_projekt.py`), `web/`.

## Nástroje (`tools/`, z koreňa projektu `python3 -I tools/<nástroj>`, skripty `.sh` cez `bash`; prepínače vypíše `--help`)
| Nástroj | Na čo |
|---|---|
| `aron_search.py`, `aron_img.py` | ARON (SOA Zámrsk): hľadanie zväzkov; snímka, trvalý odkaz, zápis zväzku |
| `portafontium.py` | SOA Plzeň (Porta fontium) bez prehliadača |
| `ebadatelna.py` | SOA Praha: trvalý odkaz, náhľad a výrez zo snímky uloženej z prehliadača (sťahovať nesmie) |
| `policie_prihlasky.py` | pražské policajné prihlášky 1850–1914 |
| `soal_zoomify.py` | snímka SOA Litoměřice (knihu nájdi v prehliadači); ZA Opava len v prehliadači (`portaly.md`) |
| `matricula_dl.sh`, `matricula_batch.sh` | snímky z Matriculy (Rakúsko, Bavorsko, Poľsko…) |
| `anno.py`, `anno_snap.py`, `kramerius.py` | noviny: ANNO (rakúske, `--ztraty` = zoznamy strát 1914–1919), Kramerius (české) |
| `mapa_knihy.py` | mapa knihy po dedinách a montáž stĺpca mien (`matriky.md`) |
| `folio.py` | fólio alebo strana → číslo snímky z niekoľkých známych dvojíc (`matriky.md`) |
| `cache.py` | zdieľaná vyrovnávacia pamäť snímok; uloženie snímky z prehliadača |
| `ged_import.py`, `ftb_export.py` | rodinný strom (GEDCOM, záloha MyHeritage); `--ged-id` väzba osôb na strom (`ged`, `uid`) – `data.md` |
| `ged_export.py` | export rodokmeňa do GEDCOM (ZIP s obrázkami, `--slozka` rozbalený; do MyHeritage s obrázkami len cez Family Tree Builder) – `data.md` |
| `ged_potomci.py` | z hotového `.ged` vyberie osobu a jej potomkov (aj s partnermi) – `data.md` |
| `vyrez.py`, `ramecek.py`, `overit.py` | výrez zápisu (zlomky strany), rámček (zlomky výrezu, `--pozn` poznámka), overenie čítania na dvoch polovinách; bez ImageMagicku cez Pillow (`obrazky.py`, `RODOKMEN_OBRAZKY=pillow` vynúti) |
| `zapis.py` | zápis do `data/*.json` a odkazov `r` v `osoby.py` bez zmeny formátu |
| `mista.py` | miesta pre mapu (OpenStreetMap) |
| `napady.py` | námety na zaujímavosti z dát |
| `trebon_rucne.py` | SOA Třeboň: zoznam snímok na stiahnutie pre používateľa (`pridaj`), stránka „Snímky z DigiArchivu na stiahnutie“ (`zoznam --otvor`), prevzatie exportov a denník (`prevezmi`, `stav`); nič nesťahuje – `portaly.md` |
| `kontrola.py` | kontrola dát; hlási aj citlivé údaje na webe, ochranu žijúcich (`--zijuci` podrobne) a kedy písať príbeh; chýbajúce výrezy súhrnne podľa archívu (`--obrazky` po zápisoch) |
| `rozsah.py` | evidencia prečítaných rozsahov (`pridaj`, `vypis`, `zostava ZVÄZOK OD DO [--stlpec kmotri]`) – `metodika.md` |
| `uloha.py` | pred hľadaním: je úloha otvorená, čiastočne hotová, na overenie, alebo vyriešená? – `metodika.md` |
| `hladaj.py` | pred ohlásením nálezu: meno naprieč `data/` a `pracovni/` bez diakritiky, so zjednoteným pravopisom, s pôvodom každého výskytu – `metodika.md` |
| `pripad.py` | prípady sporných totožností: `prehlad`, `hladaj` (aj varianty mena), `kontrola`, `ucastnici` (osoby a roly v zápise) – `data.md`, `metodika.md` |
| `kontrola_plus.py` | rozšírená kontrola: duplicitné čísla, rodič na zlom mieste, veky, zastarané „nenájdený“, istota spojení (`--vsetko`) |
| `slusne.py` | brzda proti zablokovaniu archívom (`stav`, `zastav`, `odblokuj`) |
| `export_web.py`, `fan_chart.py` | dáta → web (volá ho `npm run data`; `--ochrana=plna` skúška ochrany žijúcich); vejár ako plagát na tlač |
| `zijuci.py` | ochrana žijúcich na webe: kto je chránený, nejasný, dieťa do 18 rokov (volajú ho `kontrola.py` a `export_web.py`) – `soukromi.md` |
| `po_zmene.py` | po zmene dát naraz: kontrola, kontrola_plus, prípady kandidátov, horné údaje osôb, historické udalosti, `npm run data && npm run build`; súhrn + `pracovni/po_zmene.log` |
| `udalosti.py` | historické udalosti na stránke osoby: `osoba <číslo>` (čo uvidí, odhad rokov), `kontrola`, `id --zapis`; `web` volá `npm run data` – `web.md` |
| `vyrez_davka.py` | výrezy a rámčeky zo zoznamu (aj zápis cez dve snímky) + kontrolná montáž `pracovni/vyrezy_montaz.jpg` |
| `vitalne.py`, `cisty_text.py` | stránka osoby: hore len narodenie, sobáše, úmrtie (`hore=[…]` oprava); web bez pracovných stôp (čítané mnou, denník #…) – `web.md` |
| `nasadit_ftp.py` | nahratie webu na vlastný hosting cez SFTP/FTPS/FTP (`npm run nasadit-ftp`, len zmenené súbory, kontrola ochrany) – `web.md` |
