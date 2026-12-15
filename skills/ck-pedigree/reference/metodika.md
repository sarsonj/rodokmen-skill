# Metodika – spájanie záznamov, stotožnenie, mŕtve body, pramene mimo ČR

Čítaj podľa potreby: keď nevieš, či ide o tú istú osobu, keď sa hľadanie zasekne (mŕtvy bod), alebo keď stopa vedie
mimo ČR (Slovensko, Rakúsko, Poľsko, Nemecko, Maďarsko). Čítanie matrík a slovníček: `matriky.md`, portály a ako
z nich brať snímky: `portaly.md`, formát dát: `data.md`.

## Spájanie záznamov – čím prepojiť generácie
- **Číslo domu.** Jan Novák v čp. 12 v úmrtí 1820 (70 rokov) a Jan Novák v čp. 12 v sobášnom zápise 1788 = najskôr
  tá istá usadlosť. **Prečíslovanie** (po požiari, novou výstavbou, v mestách a predmestiach) rozdelí dedinu; jeden dom máva
  v čase dve čísla. Pochybnosť over na indikačnej skici stabilného katastra 1824–43 (`portaly.md` → Staršie pramene).
- **Meno podľa chalupy (vulgo).** „Wenzel Schmid vulgo Bauer“ – meno gruntu prežije výmenu držiteľa a prejde aj na
  zaťa, ktorý sa priženil. **Nie je to priezvisko:** keď sa „priezvisko“ pri prevzatí gazdovstva zmení, vysvetlí to gruntovná kniha.
- **Kmotri a svedkovia (okruh rodiny a susedov).** Rovnaké tri kmotrovské páry pri ôsmich krstoch 1790–1810 = jedna rodina;
  zmena kmotrov môže znamenať nové manželstvo. Pozor: kmotri často pochádzali z ustálených „kmotrovských“ rodín, nie sú
  to nutne príbuzní.
- **Stav v zápise.** Sedliak → výmenkár v tom istom dome = starý hospodár odovzdal grunt. **Výmenkár nie je automaticky
  otec** nového hospodára (môže byť svokor, nevlastný otec, cudzí predávajúci) – vzťah uvádza gruntovná kniha.
  Domkár ≠ sedliak rovnakého mena; stav sa však môže zdvihnúť sobášom na grunt.
- **Gruntovná kniha ako doklad pôvodu.** „Václav prodává synu Janovi … dědické díly bratru Matějovi, sestře Anně“ –
  jeden zápis menuje rodičov, dieťa aj súrodencov. Gruntovné knihy bývajú dôkladnejšie než matriky („išlo o peniaze“).
  Výplaty podielov sa pripisovali aj o desiatky rokov neskôr – datuj každú osobitne.
- **Sirotské knihy** uvádzajú vek sirôt → okno pre krsty (veky zaokrúhlené).
- **Svadobné zmluvy:** veno nevesty „od otce Jiřího, sedláka v X“ ukáže farnosť jej pôvodu. Bývajú
  v mestských knihách, nie len v knihách panstva.
- **Pozostalosti (po 1850 pri súdnom okrese)** menujú dedičov aj v iných okresoch a vo Viedni. Fondy bývajú
  výberové alebo skartované.
- **Pomenovanie:** prvý syn často po starom otcovi. Samo osebe slabý doklad.
- **Pomaďarčenie a ponemčenie mien osôb aj miest:** Kováč → Kovács, Šimek → Schimek, Bytča = Nagybiccse; v maďarských
  prameňoch priezvisko pred krstným menom, v poľských -owa namiesto -ová. Hľadaj všetky jazykové tvary.
- **Miestopisné slovníky:** Retrospektivní lexikon obcí, Historický lexikon obcí (ČR), Helységnévtár 1877/1913
  (Uhorsko, teda aj Slovensko), Słownik geograficzny (Poľsko), miestopisný slovník GenTeam / oefr (asi 72 000 obcí
  Predlitavska s farskou príslušnosťou). Farskú príslušnosť ber podľa roku udalosti.
- **Legitimácia na okraji** („legitimiert durch nachfolgende Ehe am …“) určí otca – poznámka môže byť aj v inej knihe
  (v sobášnom zápise rodičov, v neskoršom odpise).
- **Domovské právo (Heimatrecht).** Viedenská policajná prihláška, kmeňový list vojaka aj domovský list uvádzajú
  domovskú obec → domovská farnosť. **Domovská obec ≠ miesto narodenia** (domovské právo sa získavalo aj pobytom alebo
  sobášom).

## Stotožnenie – kedy je to tá istá osoba
- **Východiskové pravidlo:** dve osoby rovnakého mena spoj len podľa **dvoch nezávislých znakov** – číslo domu, obaja rodičia,
  manžel(ka), rovnaký okruh kmotrov, presný dátum narodenia. Každý znak z iného zápisu (iný pisár/oznamovateľ).
  Jeden znak alebo len meno a doba = `prob` s `note` prečo; rozpor do `ISSUES`.
- **Bratranci rovnakého mena v jednej dedine:** dom sám nestačí (bývali vedľa seba aj v jednom dome) – žiadaj rodičov **a** manželku.
- **Vdova znovu vydatá** vystupuje pod dvoma priezviskami po mužoch: spájaj podľa **rodného priezviska a mena otca**
  v oboch sobášnych zápisoch.
- **Rozpor medzi prameňmi:** originál má prednosť pred odpisom; váž, kto údaj oznámil a ako dlho po udalosti
  (dátum narodenia, ktorý v zápise o úmrtí hlásil sused, je slabší než krstný zápis). Rozpor zapíš do `ISSUES`.
- **Nevlastné rodiny:** výmenkár môže byť nevlastný rodič; vzťah uvádza gruntovná kniha.
- **Nájdenci:** bez rodičov – spoj cez číslo nájdenca (viedenský nálezinec, Findelhaus) a obec dojky.
- **Vojaci:** dva znaky sú **pluk a domovská obec** (z kmeňového listu), nie len miesto narodenia.
- Pred zápisom „tá istá osoba“ vymenuj **ostatných kandidátov** rovnakého mena vo farnosti a pri každom, prečo nesedí
  (do `note` alebo do denníka). A napíš, aký nový doklad by záver vyvrátil.

## Chyby, na ktoré si dať pozor
(Doplnok k „Typickým pasciam“ v `matriky.md`.)
- **Dvaja muži rovnakého mena zliati do jedného** – spoznáš podľa detí „toho istého“ páru narodených 10 mesiacov po sebe. Rozhodnú sobášne zápisy oboch a čísla domov.
- **Otec nemanželského dieťaťa domyslený** bez legitimačnej poznámky – hľadaj poznámku, neskorší sobáš matky, kmotrov.
- **Zlá fara kvôli reorganizácii fár po 1784** (nové lokálie a fary) – dedina v očakávanej knihe chýba; over rok
  založenia fary a staršie zápisy hľadaj v materskej fare.
- **Prečíslovaný dom** – tá istá rodina, iné čp.
- **Vek pri úmrtí bez tolerancie** – „krst nenájdený“; rozšír okno, starým ľuďom vek skôr pribúda. Vek v rokoch,
  mesiacoch a dňoch býva presnejší.
- **Miesto sobáša = pôvod nevesty** sa nepredpokladá napevno – ohlášky (poznámka o ohláškach v inej fare) a
  gruntovná kniha ukážu, odkiaľ bola.
- **Latinské meno zle prevedené** (Joannes ≠ Joachim).
- **Maďarský názov obce nespárovaný** – dedina „na Slovensku neexistuje“; nájdi ju v Helységnévtári.
- **Kmotor považovaný za príbuzného, výmenkár za otca** – pozri vyššie.
- **Miesto narodenia vojaka zamenené za domovskú obec.**
- **Židovské priezviská:** povinné od 1787, predtým len otcovské mená (patronymiká). Familiantské knihy.
- **Konvertita:** predchádzajúca totožnosť zmizne; krst dospelého máva poznámku o konverzii → hľadaj v židovskej matrike.
- **Evanjelik hľadaný len v evanjelickej matrike:** aj po tolerancii zapisoval narodenia, sobáše a úmrtia nekatolíkov
  zhruba do roku 1849 aj katolícky farár – skús obe.
- **Starokatolíci** (štátom uznaní 1877) – po tomto roku môžu v katolíckej knihe chýbať; vo Viedni sú druhopisy
  starokatolíckych matrík v mestskom archíve (WStLA).
- **Úmrtie vo Viedni hľadané v domovskej fare** – zápis je vo viedenskej farnosti (alebo v protokoloch o obhliadke mŕtvol).
- **Meno poangličtené v USA** – v českých knihách „neexistuje“; pôvodný tvar dajú lodné zoznamy a naturalizácie.
- **Dieťa vojaka „chýba“** – mohlo byť zapísané vo vojenskej matrike pluku, nie vo farskej.
- **Dvojité započítanie:** druhopis a originál nie sú dva nezávislé pramene – jeden je odpis druhého.

**Doplnky (ck-pedigree):**
- **Registre/indexy bývajú neúplné** (index sobášených neobsahoval sobáš, ktorý sa našiel čítaním knihy; u sklárov a tovarišov
  sú sobáše po obciach v knihe). „Nie je v indexe“ zapíš ako „v indexe nenájdené (index neúplný)“, nie ako vylúčenie.
- **Vek v zápise o úmrtí a sobáši** býva spoľahlivejší než rok narodenia z rodinných údajov: pri neúspešnom hľadaní krstu
  najprv dopočítaj rok z veku a hľadaj ±2 roky (pozri `matriky.md`, Odhad rokov).
- **Pri dlhom pátraní** ukladaj prečítané po každom kroku (denník, `rozsah.py`), nech sa po páde dá pokračovať presne.

## Evidencia pátrania (ck-pedigree)
Pri dlhom pátraní sa ľahko zabudne, čo je naozaj prečítané – a chybné „už sme to prešli, nie je tam“ schová predka
natrvalo. Preto štyri pomôcky a tri pravidlá.

**Tri kategórie rozsahu** – pri každom hľadaní (v denníku, v hlásení používateľovi) rozlišuj zvlášť:
1. **Prečítané celé** – každý zápis v rozsahu prečítaný v čitateľnom zväčšení (ak len niektoré stĺpce, napíš ktoré).
   Len toto je „prejdené“.
2. **Len náhľad** – bez zväčšenia, len nadpisy, roky, čísla strán, alebo prelistované kvôli jednému menu. Nie je prejdené.
3. **Nie v indexe** – negatívny výsledok len z registra alebo indexu (dobového, FamilySearch, dobrovoľníckeho). Nie je
   dôkaz. Medzery v rozsahu uveď ako **neprečítané**; čítanie pomocníka označ „(pomocník)“; do kategórie 1 nepatrí, kým
   rozhodujúci stĺpec neprečítaš sám (nižšie). Vetva je vyčerpaná, až keď je celý relevantný rozsah v kategórii 1.

**Záporný výsledok pomocníka** („sn. 20–60, nie je tam“) má tri stupne:
| Čo máš | Zápis do evidencie | Čo to znamená |
|---|---|---|
| bez dokladu, alebo čítané na zmenšenej strane | `kto=pomocnik typ=nahlad` | orientačné, akoby neprečítané |
| s dokladom: pri každej snímke prvé a posledné meno a rozsah dátumov, čítané vo zväčšení | `kto=pomocnik typ=mena` (alebo `cele`) | „len pomocník (neoverené)“ – ďalšieho pomocníka tam neposielaj, ale **nie je to prejdené** |
| rozhodujúci stĺpec (mená, pri kmotroch `stlpce=kmotri`) si prečítal sám | ďalší záznam `kto=ja typ=mena` | stĺpec je prečítaný; celé zápisy len pri `typ=cele` |

Doklad najprv skús na vzorke: prvá, posledná a aspoň jedna stredná snímka, všetky miesta s „(?)“ a podobné mená. Keď vzorka
nesedí, celý úsek zapíš ako `nahlad`. Vzorka, ktorá sedí, hovorí len, že pomocník čítal správnu knihu – úsek ňou prejdený nie je;
záznam `kto=ja` urob len pre snímky, ktoré si naozaj čítal. Vetvu neoznač za vyčerpanú, kým má rozhodujúci úsek len pomocník.

**`tools/rozsah.py` – čo je prečítané.** Po každom čítaní (aj neúspešnom) jeden záznam do `data/rozsahy.jsonl`:
`python3 -I tools/rozsah.py pridaj svazok=… snimky=140-152 roky="I/1777–XII/1779" typ=cele rozlisenie=plne kto=ja
hladane="krst Jána Nováka (8)" vysledok=nenajdene dennik=40` (čítal pomocník = `kto=pomocnik`). Typy: `cele` (celé zápisy), `mena` (len stĺpec mien,
alebo s `stlpce=kmotri` vybrané stĺpce), `index`, `nahlad`, `neuplne` (nečitateľná strana); `cast="ľavá strana"` pri
čiastočnej snímke. Pred ďalším hľadaním v tej istej knihe: `rozsah.py zostava ZVÄZOK OD DO` ukáže po snímkach najlepšie
pokrytie a **NEPREČÍTANÉ** medzery (celé čítanie pomocníka, v polovičnom alebo nižšom rozlíšení – „50%“, „25%“,
„1/2“, „náhľad“ – alebo len časti snímky nepočíta ako „cele“; `kto` iné než „ja“ je pomocník). Neznámy kľúč
(`stlpec=` namiesto `stlpce=`) `pridaj` odmietne. Poznámka v zátvorke pri snímke smie byť len strana alebo fólio
(„19 (pag. 28)“); čokoľvek iné („17 (s. 33, len ľavá strana)“) dá snímku medzi neurčené, nie prečítané. Pri hľadaní kmotra alebo svedka `… --stlpec kmotri`. Číslo osoby v zátvorke v `hladane` prepojí záznam s osobou.
Snímky zapisuj číslami z prehliadača; ak sa líšia od adresy URL, `snimky="URL 26-99 (Snímek 27-100)"` – nástroj berie
čísla prehliadača („Snímek“, „Snímka“, „Image“). Čo sa nedá strojovo prečítať (len čísla z URL, „146 (pravá)“, „20-36 (párne)“,
voľný text), zostava vypíše ako **NEURČENÉ** – nepočíta sa ako prečítané; časť snímky patrí do `cast`, nie do `snimky`.

**`tools/uloha.py` – je to ešte otvorené?** Pred každým hľadaním a pred návrhom ďalšej práce:
`python3 -I tools/uloha.py 8 krst` (`krst | sobas | umrtie | rodicia`). Vypíše fakty, zápisy, istotu, karty kandidátov,
prečítané rozsahy, posledné zmienky v denníku a farnosti a navrhne stav OTVORENÁ / ČIASTOČNE HOTOVÁ / OVERIŤ /
VYRIEŠENÁ. VYRIEŠENÁ len pri istote `doc` s dokladom (pri rodičoch osobitne otec aj matka, a zápis, ktorý väzbu
dokladá: vlastný krst, sobáš či úmrtie osoby v `r`, alebo zápis citovaný osobou aj rodičom – inak OVERIŤ); zhoda mena
bez istoty dá najviac OVERIŤ (pozrieť zápis, nie navrhovať ako hotové). Kartu kandidátov berie ako uzavretú, len keď
jej Stav **začína** „VYRIEŠENÉ“ alebo „doc“ – „nevyriešené“, „čiastočne vyriešené“ či „doc?“ je otvorená karta. Vyriešené úlohy používateľovi nenavrhuj.

**`tools/hladaj.py` – je to v dátach už zapísané?** Pred ohlásením nálezu (SKILL.md → Povinný krok pred každým
ohlásením nálezu): `python3 -I tools/hladaj.py "andre mayer|meyer"`. Slová dotazu sú korene (začiatok slova, aspoň
3 znaky; kratšie slovo, napr. `sn.`, len popri dlhšom), alternatívy cez `|`; interpunkcia na okraji slova sa ignoruje
a čísla sa hľadajú celé (266 nenájde 2661). Pri viacerých slovách musia byť všetky v okne ±220 znakov (`--okno N`)
v ľubovoľnom poradí a v jednej položke – riadku denníka, poli osoby alebo zápisu, odseku. Slová v rôznych poliach
tej istej osoby, bočnej osoby alebo zápisu (meno v `n`, rok vo faktoch – dotaz „priezvisko rok“) vypíše druhá časť
výsledku „Slová v rôznych poliach tej istej položky“. Text aj dotaz sa porovnávajú
bez diakritiky (aj samostatné ˇ ´) a veľkosti písmen, æ = ae, œ = oe, ø = o, ł = l, azbukové písmená podobné
latinským ako latinské, a so zjednoteným pravopisom: ß = ss, y = i, w = v, th = t, ph = f, ei/ej = i, zdvojené
písmená ako jedno (Meyer = Meier = Mejer, Seyffert = Seifert, Wolf = Volf, Matthias = Mathias; koreň končiaci na e/p
hľadá aj zjednotený tvar – meye → Meyer, josep → Joseph; `--presne` vypne zjednotenie pravopisu). Slovo rozdelené
spojovníkom na konci riadku sa hľadá spojené aj ako dve slová (Sei-⏎fert, Horná-⏎Lhota); súbor, ktorý nie je v UTF-8,
sa číta ako Windows-1250 s upozornením. Iné zmeny – a/e (Mayer/Meyer), c/k/z, latinské a nemecké tvary,
Andreas/Ondřej, skratky – treba zadať ako alternatívy. Prehľadá `data/` a `pracovni/` (`--len-data` len dáta, `--aj
<cesta>` ďalší súbor alebo priečinok, aj súbor iného typu ako text – binárny nie; kópie projektu v `pracovni/`
s vlastným `data/osoby.py` preskočí a vypíše). Výstup: súbor,
pôvod (`#N (dátum)` denníka, `osoba N · note`, `SIDE[i] k=…`, kľúč zápisu a pole, `(kľúč)` pri dátovom kľúči,
`komentár r. N`, `r. N [nadpis]`) a úryvok so zvýrazneným «slovom»; predvolene 40 položiek, ostatné aspoň menovkou
(`--vsetko` všetky). Kód ukončenia 0 = našiel, 1 = nenašiel, 2 = chyba (`osoby.py` sa nedá načítať – výsledok by bol
neúplný, preto nič nevypíše). Nástroj nič nezapisuje a o totožnosti nerozhoduje: ukáže, kde je meno už zapísané;
nulový výsledok neznamená, že osoba v dátach ani v prameňoch nie je.

**Pole `istota`** pri osobe (`reference/data.md`) – istota jednotlivých údajov a väzieb na rodičov, zapisuje sa pri každom
náleze (SKILL.md → krok 5.6); doložený údaj sa
neprenáša na celú vetvu (`tools/kontrola_plus.py` ukáže doložené osoby za neistým spojením).

**Karty kandidátov – `data/kandidati.md`.** Každá sporná totožnosť má kartu (Otázka · Kandidáti · Za · Proti ·
Zamietnuté · Rozhodne · Stav · Denník; vzor je v hlavičke súboru). Zamietnuté hypotézy sa do plánov nevracajú bez
nového dokladu.

**Prípady kandidátov – `tools/pripad.py`.** Keď kartu rozhoduje viac zápisov (menovci, dve rodiny jedného priezviska
v jednej knihe, kmotri, domy), veď k nej prípad – riadok `- **Prípad:** <id>` na karte a súbor `data/pripady/<id>.json`
(schéma a príklad: `reference/data.md` → Účastníci zápisov a prípady kandidátov):
1. pri zápisoch, ktoré otázku rozhodujú, zapíš účastníkov a roly – `pripad.py ucastnici <kľúč> pracovni/x.json`; meno
   tak, ako je v zdroji, s neistotou čítania; výskyt, ktorý ešte nie je zápisom, ulož v prípade ako pracovný;
2. v súbore prípadu priraď výskyty kandidátom: `potvrdeny` len s dokladom (zápis, číslo denníka), inak `mozny` alebo
   `nepriradeny`; priraďuješ ty, nástroj nič nevyvodzuje;
3. pred rozhodnutím a pri návrhu ďalšieho hľadania `pripad.py prehlad <id>`; meno vo všetkých tvaroch
   `pripad.py hladaj <id> <meno> [--rola kmotor] [--obec …]`; po úprave `pripad.py kontrola`.

Pravidlá: **istota čítania a istota totožnosti sú dve rôzne veci** – čitateľné meno môže patriť menovcovi. Rodičov
a manželov prehľad berie len z rolí a výslovných vzťahov v tom istom zápise a len z potvrdených výskytov; vzťah sa
viaže k osobe v `vztah.k` (matka kmotra nie je matka dieťaťa ani kandidáta) a záznam o otcovi nedokladá matku.
Rovnaké meno, priezvisko či dom sú v prehľade len pozorovanie – nič nezlučujú. Pracovné poznámky často nesú číslo
z URL – do prípadu patrí číslo snímky v prehliadači (`snimek`), URL do `odkaz`. „bez zhody v evidovaných výskytoch“
hovorí len o zápisoch s účastníkmi, nie o knihe – o tom rozhoduje pokrytie z `rozsah.py`. Nástroj nemení osoby
(`st`, `istota`, `SIDE`, `RODINY`, `SAME`), karty ani web – zmenu v rodokmeni zapíšeš ty, po súhlase používateľa.
`uloha.py` pri karte s prípadom ukáže príkaz na prehľad. Staré zápisy sa automaticky neprevádzajú – účastníkov dopĺňaj
len pri zápisoch, ktoré prípad potrebuje.

**Historické farnosti – `data/farnosti.json`.** Pred otvorením knihy over obec, jej historický názov a **farskú
príslušnosť v roku udalosti** (fary sa delili a spájali; obec mohla patriť inam než dnes) a ulož so zdrojom:
`{"obec": "Roveň (Rowen)", "obdobie": "do 1786", "fara": "Holice", "knihy": "SOA Zámrsk, Holice 2",
"zdroj": "zápisy „Rowen“ v knihe Holice 2 čítané mnou (#55)", "overene": true}` (zoznam takých objektov; zápis
`python3 -I tools/zapis.py farnosti <obec> pracovni/x.json` – položku pozná podľa obce a obdobia). Neoverenú farnosť (podobné mená obcí) neotváraj naslepo. `uloha.py` ukáže farnosti
obcí, ktoré sú vo faktoch osoby, a neoverené označí.

## Mŕtve body – čo skúsiť, v tomto poradí
- **Pred 1784 (staré matriky chýbajú alebo nestačia):** 1. staršie spoločné knihy N/O/Z prečítať celé (nie len register)
  → 2. gruntovné knihy panstva → 3. sirotské knihy, svadobné zmluvy → 4. tereziánsky kataster (1713–57) → 5. súpis
  poddaných 1651, berní rula 1654 (Morava: lánové registre 1669–79). Spája **grunt/dom a postupnosť držiteľov**.
  Pri sedliakoch so zachovanými gruntovnými knihami je reálne dno **okolo roku 1650**.
- **Kniha sa nezachovala:** druhopisy a samostatné registre, gruntovné knihy, súpisy (konskripcie), pri mužoch
  vojenské odvodové listiny (Musterlisten). Spája číslo domu.
- **Nemanželské dieťa:** legitimácia na okraji → neskorší sobáš matky → kmotri → súdny spis o otcovstve →
  gruntovná kniha. Spája matka a dom dieťaťa.
- **Odišiel do Viedne:** viedenská farnosť → policajné prihlášky: pre narodených pred 1897 zbierka „Austria, Vienna,
  Population Cards, 1850–1910“ na FamilySearch (Meldezettel, čiastočne indexovaná – meno, narodenie, príchod
  a odchod), mladšie asi 1904–1975 len písomnou žiadosťou vo WStLA (platené aj pri negatívnom výsledku) → pozostalosť →
  domovská obec.
- **Vysťahoval sa do USA:** lodné zoznamy → naturalizácia → cirkevné a krajanské spolky → poznámky na okraji
  v domovskej fare. Spája **názov obce v pôvodnom pravopise**.
- **Vojak:** najprv **pluk** (podľa domovskej obce; doplňovacie okresy plukov uvádza Wredeho prehľad) → do 1820
  odvodové listiny (Musterlisten, po plukoch a rokoch) / od 1820 kmeňové listy (Grundbuchblätter) → vojenské matriky
  pluku (vo Viedni, uzavreté 100 rokov) → zoznamy strát 1914–18 (`portaly.md` → Noviny) a kartotéka strát vo Viedni.
  Kmeňové listy mužov s domovskou obcou v Čechách, na Morave a v Sliezsku: ročníky asi 1865–1886 vo VÚA–VHA Praha
  (Kriegsarchiv uvádza to isté), staršie ročníky vo Viedni (Kriegsarchiv, asi 1820–1864 aj na mikrofilmoch FamilySearch),
  **ročníky 1887–1898 z veľkej časti skartované** – tam hľadaj v zoznamoch strát a matrikách.
- **Nájdenec:** záznamy nálezinca → fara dojky. Spája číslo nájdenca.
- **Zápis 20. storočia ešte neverejný:** matričný úrad (ČR: zápisy staršie než lehota ktokoľvek, mladšie rodina; SK: len
  rodina), Standesamt (DE, AT),
  kartotéka HOK (sudetskí Nemci), policajné prihlášky. Do `archivni_dotazy.md`.
- **Sudetonemecká rodina po 1945:** Heimatortskartei (HOK) → spisy Lastenausgleich → obecné zoznamy obyvateľov a
  nezvestných (všetko Bundesarchiv Bayreuth, nižšie). Spája bydlisko k 1. 9. 1939.
- **Zmena mena, jazykové tvary:** všetky tvary osoby aj miesta (vyššie).

## Pramene mimo ČR
Portály, ktoré skill pozná (Matricula, Geneteka, FamilySearch), a ako z nich brať snímky: `portaly.md`.
Ostatné archívy sú väčšinou len na písomnú žiadosť – zapíš do `archivni_dotazy.md`.

**Slovensko**
- **Cirkevné matriky** (rkt., evanjelické, reformované, židovské) od 1592, dnes v štátnych archívoch
  (Zbierka cirkevných matrík). Snímky a neúplný index (hlavne krsty) na FamilySearch, spravidla do ~1895. Zápisy
  po roku 1895 v cirkevných knihách (niektoré siahajú do 1935) sú v archíve prístupné po 90 rokoch.
- **Civilné (štátne) matriky** od 1. 10. 1895 (uhorský zákon), na matričnom úrade; do archívu až po 100 rokoch.
- **Sčítanie 1869** na FamilySearch („Slovakia, Census, 1869“): celé domácnosti s rokmi a miestami narodenia, náboženstvom
  a povolaním; len snímky bez menného registra a len z archívov Bytča, Banská Bystrica a Nitra. Dobrá náhrada za
  neindexované matriky.
- **Matričný úrad:** kým je kniha na úrade (100 rokov od posledného zápisu), výpis dostane len osoba, ktorej sa zápis
  týka, alebo člen rodiny (manžel, rodičia, deti, vnuci, pravnuci, prapravnuci, súrodenci a ich deti) – bez ohľadu
  na vek zápisu (zákon 154/1994 Z. z., § 18). Doslovný výpis len pre úrady; súkromná osoba môže v prítomnosti
  matrikára nahliadnuť do knihy a urobiť si výpis.
- Do 1918 Uhorsko – obce hľadaj aj pod maďarským názvom (Helységnévtár).

- **Online zdroje pre Uhorsko a Slovensko** (MNL súpisy 1715, 1720, 1828, Hungaricana, kataster ÚGKK, Slovakiana
  sčítanie 1930–1940, reformované fary, maďarská civilná matrika od 1895): `portaly.md` → „Uhorsko a Slovensko“.

**Rakúsko (aj Viedeň, Burgenland)**
- **Katolícke matriky do 1938** v diecéznych archívoch, snímky na Matricule (Viedeň, Linz, St. Pölten, Graz,
  Tirolsko, Korutánsko, Salzburg, Vorarlbersko). Burgenland (Eisenstadt) má vlastný portál matriken.at
  (zatiaľ neúplný). Matricula nemá hľadanie podľa mien.
- **Evanjelické matriky** (a. v., h. v.) od 1783, časť tiež na Matricule.
- **Od 1. 1. 1939 civilné matriky** (Standesamt); cirkevné knihy po 1938 sú len cirkevné, bez práva nahliadať.
- **Kriegsarchiv (Viedeň), všetko offline:** vojenské matriky 1633–1938 (podľa pluku, 100 rokov uzavreté), kmeňové listy
  1820–1918 (ročníky asi 1790–1900; ročníky do ~1864 sú aj na mikrofilmoch FamilySearch), odvodové listiny
  1740–1820 (podľa pluku a roku), kartotéky strát 1914–18 (asi 40 miliónov kariet vrátane zajatcov a padlých, písomná žiadosť).
  Viac než 90 % písomností je po nemecky – čítanie kurentu je nutnosť.
- **Wiener Stadt- und Landesarchiv (WStLA):** policajné prihlášky asi 1904–1975 (len žiadosťou, originály nepožičiava;
  staršie pre narodených pred 1897 na FamilySearch, pozri Mŕtve body → Viedeň),
  protokoly o obhliadke mŕtvol (Totenbeschauprotokolle), pozostalosti (Verlassenschaften), druhopisy starokatolíckych matrík.

**Poľsko (Tešínsko, Horné Sliezsko, Halič)**
- **Farské matriky (metryki)** v diecéznych a štátnych archívoch (AP), časť snímok na Matricule a FamilySearch,
  index Geneteka.
- **Civilné matriky (USC):** v pruskom zábore od 1874, jednotne od dekrétu 25. 9. 1945; do štátneho archívu (AP)
  po uplynutí lehoty. Katalóg štátnych archívov: szukajwarchiwach.gov.pl (so skillom nevyskúšané).

**Nemecko (sudetskí Nemci, pohraničie)**
- **Standesamt** (civilné matriky) od 1. 1. 1876 (Prusko 1874) – pre rodiny, ktoré prešli do Saska alebo Bavorska.
- **Heimatortskartei Sudetendeutsche (HOK)** – kartotéka podľa bydliska k 1. 9. 1939 s povojnovou adresou;
  dnes Bundesarchiv Bayreuth (fond B 530), len písomnou žiadosťou. Tamtiež **spisy Lastenausgleich** (odškodnenie
  vysídlených, od 1949) a **Gemeindeseelenlisten / Gemeindevermisstenlisten** (zoznamy obyvateľov a nezvestných z obcí,
  50. roky, aj Sudety a Protektorát). Kirchlicher Suchdienst (Pasov, Regensburg) skončil 2015 – staršie návody,
  ktoré tam posielajú, neplatia.

**Maďarsko (viedlo matriky aj pre Slovensko do 1918)**
- **Štátne civilné matriky** od 1. 10. 1895; druhopisy do 31. 12. 1980 v župných archívoch MNL, inak matričný úrad
  (anyakönyvi hivatal).
- **Cirkevné matriky** v cirkevných archívoch – každý má vlastné lehoty (napr. 90 rokov od založenia knihy).

## Lehoty prístupu mimo ČR
(ČR pozri `matriky.md`.) Počty rokov narodenia / sobáše / úmrtia:
| krajina | lehota | počíta sa od | poznámka |
|---|---|---|---|
| **Slovensko** | štátne matriky (od 1895): 100 / 100 / 100 | posledného zápisu | dovtedy na matričnom úrade, len pre rodinu; **cirkevné knihy v štátnom archíve** sú archiválie – osobné údaje prístupné 90 rokov od zápisu, skôr so súhlasom alebo na historický výskum s čestným vyhlásením (zákon 395/2002 Z. z., § 13) |
| **Rakúsko** | 100 / 75 / 30 | zápisu (zákon) – diecézny archív Viedeň počíta od uzavretia knihy | 100 a 75 rokov len ak sa zápis netýka žijúcej osoby; po 1938 Standesamt |
| **Nemecko** | 110 / 80 / 30 | roku registra | úmrtia Sonderstandesamt Bad Arolsen 80 rokov; predtým len priami príbuzní alebo právny záujem |
| **Poľsko** | 100 / 80 / 80 | uzavretia knihy | do štátneho archívu do 2 rokov po lehote – online dostupnosť sa oneskoruje |
| **Maďarsko** | 110 / 86 / 30 | roku po založení registra | staršie stránky archívov MNL uvádzajú neplatné lehoty z 2014; osobitné údaje (náboženstvo, nemanželský pôvod, príčina smrti) až 60 rokov po smrti |

Lehoty počítané od roku registra alebo uzavretia knihy (DE, PL) sa posúvajú raz ročne. Citlivé údaje (náboženstvo,
nemanželský pôvod, príčina smrti) pri nedávno zomrelých nezverejňuj – pozri `soukromi.md`.

## Míľniky vedenia záznamov
| rok | čo sa zmenilo | čo to znamená pre hľadanie |
|---|---|---|
| 1651 | soupis poddaných podle víry (Čechy) | celé rodiny s vekom; neúplný, bez registra mien |
| 1654 | berní rula (Čechy) | len hospodári s pôdou; kotva postupnosti na grunte |
| 1740–1820 | vojenské odvodové listiny (Musterlisten) | vek, pôvod, rodina vojaka – potrebuješ pluk |
| 1770/71 | konskripcia a číslovanie domov (Čechy, Morava) | čp. sa stáva kľúčom k prepojeniu; pozor na neskoršie prečíslovanie |
| 1781 | tolerančný patent | vznikajú evanjelické zbory, nekatolíkov však ďalej zapisuje aj katolícky farár |
| 1784 | jozefínsky patent: oddelené knihy N/O/Z s predpísanými stĺpcami | jednotné stĺpce; ďalej pozri `matriky.md` (Druhy kníh) |
| 1785–89 | jozefínsky kataster | majitelia pozemkov po obciach (nie po domoch) – Národní archiv (Čechy), MZA (Morava), len bádateľňa |
| 1820 | kmeňové listy vojakov (Grundbuchblätter) | osobný list s civilným povolaním, sobášom a deťmi |
| 1850 | koniec panstiev, vznik okresných hajtmanstiev a súdnych okresov | pozemkové a sirotské záznamy prechádzajú z fondov veľkostatkov do súdnych fondov |
| 1871 | nové pozemkové knihy pri súdoch | do 1950/64 pri katastrálnych úradoch, len bádateľňa |
| 1895 | civilné matriky v Uhorsku (aj Slovensko) | súbežný štátny rad, cirkevné knihy pokračujú |
| 1914–18 | zoznamy strát, kartotéky strát | hlavná náhrada za stratené kmeňové listy |
| 1919 | kmeňové listy ročníkov 1865–1900 s domovom v nástupníckych štátoch zostali tam | listy Čechov vo VHA Praha, mladšie ročníky z veľkej časti zničené |
| 1939 | Rakúsko: civilné matriky | cirkevné knihy po 1938 bez práva nahliadať |
| 1950 | Československo: štátne matriky | farské knihy prestávajú byť úradnými záznamami |
