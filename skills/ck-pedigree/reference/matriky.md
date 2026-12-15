# Ako čítať matriky – praktický návod

## Druhy kníh
| Skratka | Kniha | Čo v nej je | Prečo je cenná |
|---|---|---|---|
| **N** | narodení (krsty), *Liber natorum / baptisatorum*, *Geburtsbuch* | dátum narodenia a krstu, dom (čp.), dieťa, rodičia (od ~1784 aj ich rodičia a bydlisko), krstní rodičia, pôrodná baba | pohlavie, legitimita, rodičia matky → ďalšia generácia |
| **O** | sobášení (sobáše), *Liber copulatorum*, *Trauungsbuch* | dátum, dom, ženích a nevesta (vek, stav, náboženstvo), ich rodičia, svedkovia | **najlepší prvý cieľ** – otvára dve rodiny naraz |
| **Z** | zomrelí, *Liber defunctorum*, *Sterbebuch* | dátum úmrtia a pohrebu, dom, meno, vek, príčina | vek → odhad roku narodenia, stav (vdova po…) |
| **I** | index (register) k N/O/Z | meno → dátum / strana | rýchle hľadanie; **index býva neúplný**, negatívny výsledok v indexe nič nedokazuje – a „v registri nie je“ over čítaním po stĺpcoch (Čítanie písma) |

Ďalšie pramene: sčítanie ľudu (1857–1921; domácnosti s dátumami narodenia; operáty 1930 má len Národní archiv,
bežne sú neprístupné a online nie sú), súpis poddaných 1651 (celé rodiny s vekom),
berní rula 1654 (len hospodári), gruntovné/pozemkové knihy (kto vlastnil ktorý dom – prepoja generácie cez dom),
vojenské záznamy, domovské listy, parte. Pozri `portaly.md` a `metodika.md` (pramene mimo ČR).

## Lehoty (zákon 301/2000 Sb.)
Do archívu (a teda online) ide zväzok, až keď od jeho **posledného** zápisu uplynie: narodenia **100 rokov**, sobáše **75**, úmrtia **30**.
Mladšie knihy sú na matričnom úrade obce s rozšírenou pôsobnosťou / poverenom úrade. **Matričný úrad však počíta lehotu
pri každom zápise osobitne** (§ 25b zákona 301/2000 Sb.): zápis starší ako 100 / 75 / 30 rokov (narodenie / sobáš / úmrtie) vydá
**komukoľvek** aj zo zväzku, ktorý je ešte na úrade, a dovolí do knihy nahliadnuť. Mladší zápis dostane len osoba, ktorej
sa týka, alebo člen rodiny (manžel, partner, rodičia, deti, súrodenci, starí rodičia, vnuci, pravnuci) s doložením
príbuzenstva. Žiadaj o **doslovný výpis** – na rozdiel od rodného či sobášneho listu obsahuje aj okrajové poznámky
(neskorší sobáš, úmrtie, legitimáciu). Rovnaké lehoty platia pre zbierku listín a druhopisy do roku 1958. Slovensko má iné
pravidlá (`metodika.md` → Pramene mimo ČR, Slovensko). Zapíš do `archivni_dotazy.md`.
Katalógy archívov uvádzajú **aj zväzky, ktoré sú ešte na úrade**: v detaile „Technická poznámka: MATRIKA JE DOSUD
ULOŽENA NA MATRIČNÍM ÚŘADĚ“, „Místo uložení: Obecní úřad X“ a 0 príloh (snímok). Túto poznámku prečítaj skôr, než hľadáš
snímky; zväzok rovno zapíš do `archivni_dotazy.md` aj s miestom uloženia (tam sa píše o výpis). Skús **samostatný register**
(I-N, I-O, I-Z) za tie isté roky alebo **druhopis** (môže končiť skôr ako originál, a byť tak už v archíve) – býva online a dá aspoň dátum a číslo domu. Používateľovi povedz vopred, že narodenia
zhruba po roku 1910 často nebudú online (kniha pokračuje za rok 1926, lehota beží od posledného zápisu).

## Ako vyzerá hľadanie v praxi
1. **Obec → farnosť.** Malé dediny patrili k fare v susednej obci; popis zväzku vymenúva všetky obce farnosti.
   Hľadaj obec v popise zväzku (`aron_search.py "Obec"`), nie len v názve – a hľadaj aj podľa obce, nie len podľa fary
   z neskoršieho zápisu: obec mohla mať vlastnú matriku (filiálny kostol, lokália), aj keď list vydala materská fara.
   Obec rozdelená medzi dve fary má dva rady kníh, každý len pre „svoje“ čísla domov.
2. **Zväzok podľa roku a druhu.** Pozor na prekryvy: jedna kniha pre viac obcí, osobitné knihy pre jednotlivé obce.
   **Druhopisy** (duplikáty pre dekanát alebo úrad, napr. „T“ zväzky v ZA Opava) mávajú N, O a Z jedného roku pri sebe –
   hodia sa, keď originál chýba, je nečitateľný alebo veľký.
3. **Index, potom kniha.** Index zoradený podľa písmen a rokov dá stranu/folio; snímku odhadni (snímka ≈ folio × 1 až 2) a dolaď.
   Keď posun medzi foliom a snímkou v knihe kolíše (knihy po dedinách, vlepené listy), zapíš si z 2–3 otvorených snímok
   dvojice snímka=folio a `python3 -I tools/folio.py 14=5r 31=13v 52=24r 20r` dopočíta snímku (`--pagina` pre strany).
   Staršie registre (18. stor.) občas ukazujú o 1–4 strany vedľa – keď zápis na udanej strane nie je, listuj okolo.
   Posun „snímka – strana“ sa v knihe mení (vložené listy, chýbajúce strany) – prečítaj číslo strany na náhľade a dopočítaj.
   **Posun nikdy nedomýšľaj:** prečítaj „Pag./fol.“ na 2–3 snímkach, spočítaj ho a až potom skoč (býva +1, +2, ale aj −19).
   Pri knihách **dodatočne prefoliovaných** odkazuje register na pôvodné ručné číslo listu (vpravo hore), nie na archívnu
   foliáciu. Farský register býva spoločný pre viac obcí (stĺpec obec) a folio potom platí v knihe tej obce.
   Pri starých farách sa oplatí najprv nájsť **súhrnný index** za viac desaťročí (napr. N/O/Z 1636–1746) – dovedie
   rýchlo až do 17. storočia. Registre bývajú podľa **nemeckého pravopisu**: české mená na O a V hľadaj aj pod W
   (Otava = Wotawa, Vávra = Wawra). Knihy pre viac obcí bývajú zoradené po obciach, register na konci (pozri nižšie).
   Veľké fary majú registre aj ako **samostatné zväzky** (napr. register sobášených za viac ako 300 rokov) – hľadaj ich najprv.
   **Keď matrika chýba** (nie je online alebo sa nezachovala), skús register – býva vedený osobitne a prežil aj tam, kde kniha
   nie. Zápis v registri dokladá dátum, miesto a otca; zapíš ho ako `prob` (odpis, nie originál) a matriku skús neskôr.
4. **Bez indexu: listuj chronologicky** – ale najprv over, že kniha nie je zoradená po dedinách (nižšie). Odhadni pozíciu podľa rokov na prvých a posledných snímkach zväzku (polenie intervalu).
   Staré knihy zviazané z **ročných výťahov** (Extractus, Consignatio, 18. stor.) nemusia ísť po sebe a ročníky chýbajú;
   rok býva len v nadpise výťahu. Kým napíšeš „zápis tam nie je“, over hlavičky ročníkov.
   **Neistý dátum** (číslice z neskoršej poznámky): najprv prejdi všetky možné roky v domovskej farnosti, až potom
   okolité fary. (Skutočná chyba: „9?“ prečítané ako 97, prešlo sa päť okolitých fár; sobáš bol doma o päť rokov skôr.)
5. **Prečítaj celý zápis**, potom sa pozri aj na okolie (dvojčatá, ďalšie deti tých istých rodičov).
6. **Sobáš sa obvykle konal vo farnosti nevesty** (v jej bydlisku) – hľadaj ho najprv tam, potom vo fare ženícha.
   Nedarí sa? V krste dieťaťa býva (Praha ~1880–1890) pripísaný dátum a miesto sobáša rodičov – over ho v sobášených.
7. **Rodina v katolíckej matrike chýba? Skús evanjelickú alebo židovskú.** Po tolerancii (1781) viedli vlastné matriky
   evanjelické zbory (a. v. aj h. v.), jeden zbor pokrýval desiatky obcí; v ARONe majú signatúry „R …“ a `aron_search.py`
   ich nájde podľa obce. Vo východných Čechách časté (Rychnovsko, Dobrušsko, Opočensko). Židovské matriky pozri `portaly.md`.
   V 20. storočí (1920–1945) skús aj **civilné matriky** ľudí bez vyznania pri okresných úradoch (vyskúšané v SOA Třeboň, pozri `portaly.md`).
   **Zmiešané manželstvá:** od roku 1868 išli synovia po otcovi a dcéry po matke, ak sa rodičia nedohodli inak.
   Pred rokom 1868 boli pri katolíckom otcovi katolícke všetky deti. Dcéru evanjelika a katolíčky preto hľadaj
   najprv v katolíckej matrike, syna v evanjelickej.

## Knihy zoradené po dedinách (časté 1784–1900, všetky archívy)
Vidiecke fary viedli knihu často **po dedinách**: každá dedina má vlastný oddiel s vlastným stránkovaním (foliáciou) a roky bežia
len vnútri oddielu. Oddiely nejdú podľa rokov, pokračujú vzadu („ad pag. 70“, „vide reliquos pag.“) a oddiel jednej dediny býva
až na konci knihy. Odhad snímky podľa roku potom zlyhá a „zápis tam nie je“ býva omyl (skutočné chyby: prešiel sa len oddiel
dediny a sobáš bol v oddiele mestečka; dedina mala oddiel až na snímkach 380–405).
1. **Popis knihy ako prvý:** eBadatelna „Obecný popis“ (rozvrhnutie strán po dedinách), MZA „Části matriky“, ARON „územní
   rozsah“, Porta fontium `info`. Prechody dedín medzi farami mávajú medzery – zápis z medzery hľadaj v oboch farách.
   Popis býva **neúplný**: eBadatelna rozvrhnutie oreže asi na 250 znakov (koniec chýba aj na webe archívu), pri iných knihách
   chýba úplne, aj keď je kniha po dedinách zoradená, a názov dediny býva skomolený („Onšovec“ = Vonšovec). Úplný zoznam dedín
   knihy je v poli **Lokality**; zvyšné oddiely nájdi mapou knihy (bod 3) podľa čísel strán „Pag.“ a nadpisu dediny
   (býva len na prvej strane oddielu).
2. **Register fary:** uvádza dedinu (písmenom alebo „tom“ = kniha dediny, nie poradie zväzku) a **stranu vnútri oddielu**, nie celej
   knihy. Snímka ≈ začiatok oddielu + strana/2 (folio/2), dolaď podľa čísla na snímke. Vnútri písmena ide register podľa rokov.
   Staré registre odkazujú často na **prečiarknuté staré čísla** listov a rok s listom býva posunutý o riadok oproti menu –
   čítaj aj susedné položky a over na snímke. Na konci kníh býva aj ručne písaný **register po obciach** (prezri posledné
   snímky). Dobrovoľnícke registre nie sú úplné – pri neúspechu čítaj oddiel dediny priamo.
   Kľúč písmeno/tom → dedina zistíš zo záhlaví strán; zostav si tabuľku do denníka.
3. **Mapa knihy:** z každej 5.–30. snímky len horný pruh (názov dediny, rok) v malom rozlíšení, zlepiť pod seba s číslom
   snímky → stavba celej knihy na jednom obrázku: `python3 -I tools/mapa_knihy.py aron|pf <kniha> <od> <do> [krok]`
   (pri archívoch len v prehliadači – aj AHMP – z uložených snímok obrazovky: `mapa_knihy.py soubory pracovni/x_*.png`). Potom v plnom
   rozlíšení len oddiel hľadanej dediny. Mapu oddielov zapíš do denníka.
4. **Montáž stĺpcov:** vnútri oddielu vyrež stĺpec s menami (ženích/nevesta, dieťa, dedina na okraji – aspoň 35 % šírky
   strany, užší odsekne mená) zo 4–8 snímok a zlep vedľa seba (`mapa_knihy.py … <od> <do> 1 --vedle --ostre --vyrez
   x0,y0,x1,y1`); celý zápis čítaj len pri kandidátoch. Pri vyblednutých knihách sa
   zápisy ľahko prehliadnu – tam radšej celé strany.
5. **Pasce:** sobáš býva v oddiele dediny nevesty, ale niektoré fary radili podľa ženícha (Držkov); staršie knihy majú
   narodených, sobášených a zomrelých premiešaných a bez obsahu; čísla strán v samostatnom registri nemusia sedieť so stránkovaním
   knihy. Kým napíšeš „nenájdené“, zmapuj **všetky** oddiely.
6. **Samostatné knihy dedín:** veľké fary viedli pre niektoré dediny vlastné knihy (Nové Strašecí × Pecínov). Hľadaj knihy
   aj podľa obce bydliska, nie len podľa fary, a pri každej skontroluj Lokality. **„Nenájdené“ platí len pre knihu, ktorá dedinu
   pokrýva** (skutočná chyba: sobáš „nenájdený“ v dvoch farách, pritom bol v dedinskej knihe správnej fary).

**Doplnky (ck-pedigree):**
- **Rok oddielu určuj z najbližšieho „Anno“ na snímke**, nie z poradia snímok (jeden starší odhad sa posunul o ~6 rokov).
  Rozsah „prečítané roky X–Y“ zapíš až po nájdení nadpisu roka alebo dátumu na okraji, inak sa „nenájdené“ pripíše zlým rokom.
- **Obec nad zápisom:** v niektorých knihách je riadok s obcou napísaný nad zápisom, nie pod ním. Over podľa prvého
  riadka strany (strana začína obcou pred prvým zápisom), inak zápis pripíšeš susednej obci.
- **Dvojstrany nasnímané dvakrát** (susedné snímky zhodné, časté na mikrofilmoch): porovnaj 2–3 susedné snímky a čítaj
  jednu sériu; celistvosť sleduj podľa poradových čísel zápisov v roku (1, 2, 3 …). Duplikáty zapíš do poznámky k rozsahu.
- **Register nestačí ani ako „negatív“:** v malých obciach alebo oddieloch (huta, osada) nebolo nemanželské dieťa
  v registri vôbec – našlo sa čítaním knihy. Pri malej obci čítaj knihu priamo, register len orientačne.
- **Nemanželské deti a nepokrstené úmrtia** bývajú v prílohe na konci knihy („Proles sine baptismo mortua“ a pod.) –
  pri hľadaní úmrtia dieťaťa ju prezri.

## Čítanie písma
- **Register čítaj po stĺpcoch, nie celú dvojstranu naraz.** Pri rýchlom čítaní stĺpca priezvisk sa meno ľahko prehliadne
  (skutočná chyba: „v registri sobášených 1686–1739 nie je“, a bolo tam trikrát – rod sa potom dohľadal o tri generácie ďalej).
  Snímku v plnom rozlíšení rozrež na zvislé pruhy a každý prečítaj osobitne, riadok po riadku:
  `python3 -I tools/mapa_knihy.py aron <apu> <snímka> <snímka> --sloupce 4` (alebo `soubory <obrázek>`; hranice podľa
  stĺpcov registra, napr. rodič – meno – rok – folio: `--sloupce 0.3,0.55,0.8`; jednu stranu dvojstrany vyberie
  `--vyrez 0,0,0.5,1`). **Negatívny výsledok z registra zapíš až po takom čítaní.**
- Ozdobné veľké písmená v registroch 17. a 18. storočia radia mená inam, než čakáš: **Š písané ako „St“ / „Sſt“**
  (Sſtiepanek = Štěpánek), W namiesto V a O (Wawra, Wotawa), C/K a G/K zamenené. Kým napíšeš „pod písmenom nie je“, prejdi
  aj písmená, pod ktoré mohol pisár meno zaradiť.
- Kurentový register: to isté, plné rozlíšenie a pruhy (`--sloupce`). **Dopisované riadky** sa ľahko prečítajú zle
  (Franziska × Heinrich, strana 131 × 151) – údaj z registra vždy over v matrike.
- **Vyblednuté písmo** (mikrofilm, guľôčkové pero alebo ceruzka 1945–1949, celé knihy hlavne v eBadatelni): ak je písmo zápisu
  svetlé alebo strana vyzerá skoro prázdna, čítaj z výrezu s `--kontrast` (`vyrez.py … --kontrast`,
  `overit.py … --kontrast`; inak `magick x.jpg -colorspace Gray -contrast-stretch 2%x35% x_k.jpg`). Stranu
  **nevyhlasuj za prázdnu a zápis za nenájdený**, kým ju neskúsiš s kontrastom. Do webu potom daj kontrastný výrez
  a poznamenaj to v prepise. Zelený tón snímky: `magick x.jpg -channel G -separate -normalize x_k.jpg`.
- Do ~1780 latinčina alebo čeština, potom veľa nemčiny (kurent), od ~1860 často čeština, v 20. storočí čeština.
- České mená v nemčine/latinčine: Johann/Joannes = Jan, Wenzel/Wenceslaus = Václav, Joseph = Josef, Franz/Franciscus = František,
  Maria = Marie, Anna, Katharina = Kateřina, Barbara = Barbora, Magdalena = Majdalena/Magdaléna, Theresia = Terezie,
  Ludmilla = Lidmila, Dorothea = Dorota, Apollonia = Apolena, Georg/Georgius = Jiří, Matthias = Matěj, Adalbert = Vojtěch.
- Priezvisko sa píše foneticky a mení sa (Šaršon/Scharschon/Šaršoun, Kroupa/Kraupa). Hľadaj všetky varianty.
- Ženské priezviská v nemčine bez „-ová“ (Maria Novak = Marie Nováková).
- Názvy obcí mávajú staré tvary, napríklad s predsunutým „V“ („Volešnice“ = Olešnice); pri hľadaní obce skús aj tie.
- Kurent: dlhé „ſ“ vyzerá ako „f“, „e“ ako „n“, „h“ so slučkou dole. Pri neistote porovnaj s tým istým písmenom
  inde na strane tej istej ruky – aj pri „čudnom“ priezvisku (koncové „k“ písané skoro ako „r“: „-ek“ vyzerá ako „-er“).
  Slovo rozdelené cez koniec riadka („Urlau-“ / „ber“) dočítaj na začiatku ďalšieho riadka.
- Dátumy bývajú sviatky (*Dominica*, *festum S. Joannis*) – v nejasných prípadoch dopočítaj: *feria* = deň v týždni
  (*feria 2da* = pondelok), nedele sa volajú podľa introitu (*Dominica Laetare* = 4. pôstna nedeľa), takže
  „feria 2da post Dominicam Laetare“ = pondelok po 4. pôstnej nedeli; presný dátum dá večný (liturgický) kalendár pre
  daný rok (Veľká noc sa mení).

**Doplnky (ck-pedigree):**
- **Vek a rok v ručne písaných kolónkach** zväčši na 4–8× a skontroluj proti roku narodenia (chyba: „37 / 1819“ čítané ako
  „27 / 1829“).
- **Zameniteľné písmená v kurente:** G × J (aj G × Z, E × K, H × Z, koncové r × s). Pri spornom mene porovnaj písmená
  **toho istého pisára v tom istom zápise** (dátum „Georgij“, „Jacob“, „July“) a nájdi všetky výskyty mena vrátane
  dodatkov a splátok. **Pred založením novej osoby z jediného čítania** toto porovnanie urob (chyba: „Georg“ čítané
  ako „Jorg“ dalo „inú osobu“).
- **Pf / Pl / Bl:** pri 150 % porovnaj tvar písmen s istým výskytom toho istého pisára (dlhé „f“ so spodnou slučkou × vysoké
  „l“ bez slučky); pri 50–100 % sa „Plasser“ ľahko prečíta ako „Pfasser“ a vzniknú falošné hypotézy. Dlhé „ſ“ vyzerá ako
  „p“ („Rosa“ × „Ropa“, aj v registri) – kandidáta over v knihe (vek, rodičia).
- **Rozdelené priezvisko** na konci riadka („Müh=/ler“ čítané ako iné meno + stav): pozri, čím začína ďalší riadok.
- **Rod a pád susedných slov** rozhodnú aj pri nečitateľnom mene („dcéra Kat-riny … domkárky“ × „… Vavrinca … domkára“).
- **Obyčajné slovo čítané ako miesto:** „iezt neyling“ (= neulich, nedávno) nie je obec – pri neznámom „mieste“ uprostred vety
  skús aj bežné slovo. Skomolené názvy obcí z kurentu over WebSearchom podobne znejúcej obce v okolí.
- **Pozemkové (trhové) knihy miest nie sú chronologické** a majú viac registrov podľa foliá v rámci skenu – najprv prejdi
  registre (dajú foliá s hľadaným priezviskom), potom čítaj celé. Dvojstrany stačí na hľadanie mien 50 %, na čítanie 100–150 %.
- **Kúpne zmluvy:** rolu overiť podľa „Abkhauffer“ / „Verkhauffer“ (často nadpísané) a „von ihme erkhaufft“ × „ihme
  verkhaufft“ pri 200 %; že kvitanciu predložil N., neznamená, že N. predával.
- **Úmrtia 18. stor.:** stĺpec „provisus“ (zaopatrený) má iný dátum než úmrtie/pohreb – zaopatrenie nezamieňaj za úmrtie.
- **Rok na prelome rokov:** pisár v januári často napíše starý rok. Pri takom zápise uveď obe možnosti a rozhodnutie nechaj
  na používateľovi.
- **Register (index) písaný neskoršou rukou** môže mená čítať zle. Ak register k strane uvádza iné krstné meno alebo vzťah
  než zápis, ktorý si priradil, nejde o ten zápis. Dopisované riadky a pozdné registre vždy over v knihe.
- **Poznámka dobrovoľníka** pri snímke (panel „Index | Poznámky uživatelů“) môže opraviť tvoje čítanie – pred zápisom nálezu
  ju pozri na tej istej snímke.
- **Druhé čítanie a opačná chyba:** keď nové čítanie odporuje viacerým nezávislým starším, daj všetky výskyty vedľa seba
  do jedného obrázka (výrezy pod sebou), kým niečo prepíšeš. Pri druhom čítaní celej knihy v plnom rozlíšení čítaj výrez
  stĺpcov ženích + nevesta (bez svedkov), hornú a dolnú polovicu strany; ráta sa rodičia a stav „vdovec“, ktoré polovičné
  čítanie prehliadalo. Pri registri stačí úzky výrez stĺpca mien v plnom rozlíšení. Postup kontroly jednotlivých
  zápisov: pozri **Druhé čítanie naslepo** nižšie.
- **Rozlíšenie čítania** uveď pri každom „čítané mnou“; „nenájdené“ z polovičných či štvrtinových náhľadov je nespoľahlivé.
- **Pomocník (subagent):** „nenájdené“ vracia často len preto, že obrázok nezobrazil – slabý negatív, kľúčové snímky prečítaj
  sám. Mená rodičov číta zle častejšie než dátumy (Johann × Thomas) – over v ďalšom zápise rodiny (krsty detí uvádzajú
  otca otca).
- **Strojové čítanie kurentu (TrOCR a pod.)** vymýšľa mená s vysokou „istotou“ aj pri nezmysloch; ako náhradu čítania ho
  nepoužívaj.

### Slovníček (lat. / nem. → slovensky)
| výraz | význam |
|---|---|
| *natus / geboren*, *baptisatus / getauft* | narodený, pokrstený |
| *copulati / getraut*, *sponsus / Bräutigam*, *sponsa / Braut* | zosobášení, ženích, nevesta |
| *mortuus, sepultus / gestorben, begraben* | zomrel, pochovaný |
| *legitimus / ehelich*, *illegitimus / unehelich* | manželský, nemanželský |
| *viduus, vidua / Witwer, Witwe* | vdovec, vdova |
| *filius, filia / Sohn, Tochter* | syn, dcéra |
| *patrini / Pathen*, *testes / Zeugen*, *obstetrix / Hebamme* | krstní rodičia, svedkovia, pôrodná baba |
| *agricola, rusticus / Bauer* | sedliak, roľník |
| *Häusler*, *domunculus* | domkár |
| *Inwohner / inquilinus*, *podruh* | podruh (býval v cudzom dome) |
| *Gärtner* (na dedine) | záhradník = malý usadlík, nie nutne pestovateľ |
| *Inleute*, *Taglöhner* | podruhovia, nádenníci |
| *Bürger*, *civis* | mešťan |
| *Schneider / sartor*, *Schuhmacher / sutor*, *Weber / textor*, *Schmied / faber*, *Müller / molitor* | krajčír, obuvník, tkáč, kováč, mlynár |
| *N.* / *No.* / *Haus Nr.* | číslo domu (čp.) |
| *ex*, *aus*, *von* | z (obce) |
| *Lungensucht*, *Abzehrung* | suchoty (TBC) |
| *Cholera*, *Blattern* | cholera, kiahne |
| *Fraisen* | kŕče (časté u dojčiat) |
| *avus, avia / Großvater, Großmutter* | starý otec, stará matka |
| *nepos / Enkel, Neffe* | vnuk aj synovec (podľa súvislosti) |
| *maritus, uxor / Ehemann, Ehefrau* | manžel, manželka |
| *gener / Schwiegersohn*, *nurus / Schwiegertochter* | zať, nevesta (synova manželka) |
| *socer / Schwiegervater* | svokor |
| *vitricus / Stiefvater*, *noverca / Stiefmutter*, *privignus / Stiefsohn* | otčim, macocha, nevlastný syn |
| *tutor, curator / Vormund*, *orphanus / Waise* | poručník, sirota |
| *gemelli / Zwillinge* | dvojčatá |
| *posthumus / nachgeboren* | pohrobok (narodený po otcovej smrti) |
| *expositus, inventus / Findelkind* | nájdenec |
| *spurius* | nemanželský (hanlivo) |
| *legitimatus per subsequens matrimonium / legitimiert durch nachfolgende Ehe* | legitimovaný následným sobášom rodičov |
| *parvulus*, *infans / Kind* | nemluvňa, dieťa |
| *in periculo mortis baptizatus / nottgetauft*, *mortuus natus / totgeboren* | pokrstený z núdze, mŕtvo narodený |
| *proclamationes, banna / Aufgebot* | ohlášky |
| *consanguinitas*, *dispensatio / Dispens*, *Konsens* | pokrvné príbuzenstvo, dišpenz (od prekážky sobáša), povolenie na sobáš |
| *provisus sacramentis / versehen* | zaopatrený (sviatosťami pred smrťou) |
| *Ausgedinger, Auszügler* | výmenkár (odovzdal grunt, žije na výmenku) |
| *colonus* | sedliak |
| *casarius / Chalupner* | chalupník (menšia usadlosť s poľom) |
| *servus, famulus / Knecht*, *ancilla / Magd* | paholok, slúžka |
| *subditus / Untertan*, *dominium / Herrschaft*, *judex / Richter* | poddaný, panstvo, richtár |
| *miles / Soldat*, *miles emeritus / Invalide* | vojak, vyslúžilec |
| *ludimagister / Schullehrer*, *aedituus / Mesner* | učiteľ, kostolník |
| *Grund*, *Kaufbrief*, *Waisenbuch*, *Heiratsvertrag*, *Verlassenschaft* | grunt (usadlosť), kúpna zmluva, sirotská kniha, svadobná zmluva, pozostalosť |
| *Heimatrecht, Heimatschein*, *Entlassungsschein* | domovské právo, domovský list; výhostný list (prepustenie z poddanstva) |
| *vulgo / genannt*, *olim / ehemals* | rečený (meno podľa chalupy), predtým |
| *quondam (q.) / weiland, verstorben*, *hujas / hiesig* | nebohý (zosnulý), tunajší |
| *annorum 40 / alt 40 J.*, *eodem*, *ut supra (u. s.)*, *anno currente* | 40 rokov, v ten istý deň, ako vyššie, tohto roku |
| *7bris, 8bris, 9bris, Xbris* | september, október, november, december (nie 7.–10. mesiac!) |
| *febris*, *hydrops / Wassersucht*, *apoplexia / Schlagfluss*, *marasmus senilis / Altersschwäche* | horúčka, vodnatieľka, mŕtvica, starecká slabosť |
| *dysenteria / Ruhr*, *typhus / Nervenfieber*, *angina, diphtheria / Halsbräune* | úplavica, týfus, záškrt |
| *morbilli / Masern*, *pertussis / Keuchhusten*, *partus / Kindbett*, *submersus / ertrunken* | osýpky, čierny kašeľ, šestonedelie, utopil sa |
| *obiit, denatus* | zomrel |
| *phthisis, tabes*, *variolae*, *convulsiones* | suchoty, kiahne, kŕče (u detí „psotník“) |
| *confirmatus* | birmovaný |
| *A.C. / Augsburger*, *H.C. / Helvetisch*, *acatholicus*, *Judaeus*, *conversus* | luterán, kalvinista (evanjelik a. v. / h. v.), nekatolík, Žid, konvertita |
| *lanio*, *pistor*, *braxator*, *caupo* | mäsiar, pekár, sládok, hostinský |
| *figulus*, *faber lignarius*, *murarius* | hrnčiar, tesár, murár |
| *opilio*, *pastor*, *venator* | ovčiar, **pastier** (nie farár!), poľovník |
| *mendicus*, *testamentum*, *mane / vespere* | žobrák, závet, ráno / večer |

## Druhé čítanie naslepo

Prvé čítanie zápisu má chyby, ktoré sám neuvidíš – čítaš to, čo už vieš. V jednom projekte malo 124 z 599 zápisov
vecný rozdiel medzi prvým a nezávislým druhým čítaním; pri kontrole na obrázku sa opravilo 97 kľúčových údajov
(povolanie, vek, kto žije, rodné priezvisko, mesiac). Mýlilo sa však aj druhé čítanie – preto rozhoduje obrázok,
nie počet čitateľov.

**Kedy – povinné** (jediné miesto, kde je to určené):
- **priamy predok** (osoba s číslom v `P`): skôr než v `istota` dostane `doc` údaj, na ktorom stojí totožnosť alebo väzba –
  meno a rodné priezvisko, rodičia, dátum, vek, kto žije / zomrel;
- **rozpor s iným zápisom**, ktorý chceš vysvetliť chybou pisára – pri hocikom.

**Nepovinné:** bočné osoby (`SIDE`), kmotri, svedkovia, povolanie, dom, príčina smrti. Tam stačí tvoje čítanie na snímke
a „(?)“ pri neistom mieste.

**Kým druhé čítanie nie je** (chýba výrez, pomocníka nemáš komu dať, používateľ nechce míňať kredity), daj údaju `istota` `prob`
a do `note` „druhé čítanie chýba“. Staršie údaje `doc` preto hromadne neznižuj – druhé čítanie dopĺňaj, keď sa k zápisu
vrátiš alebo keď na ňom stojí ďalší krok.

**Kto číta druhý.** Zápis, ktorý si čítal ty: pomocník naslepo. Zápis, ktorý našiel pomocník: ty, ale naslepo je to len vtedy, keď si
ho prečítal a zapísal skôr, než si videl jeho prepis; inak je to overenie, nie druhé čítanie. Výrezy zbieraj a daj jednému
čitateľovi viac naraz, nie pomocníka na každý zápis.

**Postup.**
1. **Výrez:** jeden celý zápis v plnom rozlíšení (nie náhľad), rámček len okolo neho. Ak rok, mesiac alebo hlavička
   stĺpcov nie sú pri zápise, pridaj ich ako ďalšiu časť výrezu (`vyrez_davka.py` – viac častí).
2. **Čítanie naslepo:** čitateľ (pomocník na rovnako silnom modeli ako hlavný – pozri SKILL.md → Pomocníci) dostane
   **len** výrez, druh zápisu a jazyk – nie prepis, nie dáta ani priečinok projektu, nie hypotézu, ktorú overuješ.
   Číta pole po poli – pri matrikách dátum, dom, osoba, otec, matka, rodičia nevesty, vek, stav a povolanie, kto žije /
   zomrel, vzťahová fráza, kmotri, okraj; pri iných listinách podľa druhu (strany, predmet, suma, dátum). Ku každému
   poľu istotu istá / pravdepodobná / neistá; čo nevie, píše „(?)“ alebo „[…]“ a nedomýšľa. Ak výrez prečítať nevie,
   povie to – je to výsledok „neprečítané“, nie zhoda. Viac čitateľov: každý zvlášť, čítania sa neslučujú a nehlasuje sa.
3. **Porovnanie:** polož obe čítania vedľa seba. **Rozdiel je** aj údaj, ktorý má jedno čítanie s „(?)“ a druhé iným
   znením. **Nie je rozdielom** len pravopis toho istého mena (Mathias / Matěj), skratka a údaj, ktorý jedno čítanie
   vôbec neuvádza alebo ktorý na výreze nie je. Zapíš zvlášť počet zápisov (zhoda / rozpor / neprečítané) a počet
   rozdielov.
4. **Rozhodnutie na obrázku:** pri každom rozdiele zväčši miesto 2–3× a porovnaj tvar písmen s tou istou rukou na
   strane. Čítania označ A a B bez toho, ktoré je pôvodné, a na obe použi rovnakú prísnosť. Výsledok: *A* / *B* /
   *iné* (napíš čo) / *nerozhodnuté* – nerozhodnuté vždy, keď nie je jasné ani jedno. **Nehlasuj** a nedávaj prednosť
   prvému ani druhému čítaniu.
5. **Nerozhodnuté:** pozri väčšiu snímku alebo originál v archíve v plnom rozlíšení. Ak ani to nerozhodne, nechaj
   v prepise obe čítania s „(?)“ a otázku daj do `ISSUES`. Ak bol údaj v dátach už ako `doc`, navrhni zníženie istoty.
6. **Zhoda nie je overenie:** zhoda dvoch čítaní (najmä toho istého modelu z toho istého výrezu – chyby ako 3/5 či 1/7
   môžu byť rovnaké) sama osebe istotu na `doc` nezvyšuje. Rozhodujú neistoty zapísané v čítaniach a kontrola na
   obrázku. Nové meno alebo údaj, ktorý má len jeden čitateľ, je stopa, nie údaj.
7. **Zápis:** opravu predlož používateľovi ako návrh – čo sa v zápise mení a čo to znamená pre osoby a hypotézy
   (aj keď sa výsledok nemení, ale mení sa vysvetlenie, napr. „chyba pisára“ → „chyba prepisu“). Zapíš až po súhlase.
   V zhrnutí zápisu nechaj stopu („PRVÉ ČÍTANIE: … DRUHÉ ČÍTANIE NASLEPO <dátum>: …“) a do denníka zapíš, kto čítal
   (model alebo človek), z akého výrezu a počty zhoda / oprava / nerozhodnuté.

**Pasce.**
- Výrez s viacerými zápismi alebo zo zlej strany: čitateľ prečíta iný zápis. Pred porovnaním over na výreze meno
  a dátum; pri inom zápise nič neporovnávaj, len oprav výrez.
- Výrez bez roku, hlavičky alebo s odrezaným okrajom: chýbajúci údaj nie je rozdiel; odrezaná číslica je
  *nerozhodnuté*. Malý výrez sa nedá znova prečítať – urob nový z plnej snímky.
- Archív, ktorý zakazuje sťahovanie nástrojmi AI, alebo denný limit (pozri `reference/portaly.md`): čítaj originál
  v prehliadači a do denníka napíš, že druhé čítanie **nebolo slepé** (čitateľ poznal prepis).

## Odhad rokov
- Vek pri úmrtí/sobáši je často zaokrúhlený o ±2–5 rokov. Uvádzaj „asi 1756“ a hľadaj krst v širšom okne.
  Aj presný dátum narodenia v sobášnom zápise máva zlý mesiac: keď krst v ňom nie je, prejdi celý rok ±1 a farnosť
  matky (dieťa sa často narodilo u jej rodičov).
- Nevesta mávala 18–28, ženích 22–32; deti po 1,5–3 rokoch.
- „Vdovec“ pri ženíchovi = hľadaj prvé manželstvo a deti z neho.

## Stavy údajov v dátach
| stav | kedy |
|---|---|
| `doc` | prečítané priamo na snímke zápisu, ktorý osobu jednoznačne identifikuje |
| `prob` | silná zhoda (meno, doba, miesto, dom, remeslo), ale bez priameho zápisu; vždy `note` prečo |
| `fam` | od rodiny / z rodinného dokumentu |
| `mh` | len z cudzieho stromu na internete |
| `unk` | poznáme len miesto v rodokmeni |

## Typické pasce (zo skutočného výskumu)
- Pisár poplietol meno starého otca (Josef namiesto Václava) – rozhodne viac zápisov tej istej rodiny.
- Dieťa zapísané pod iným krstným menom, než akým ho volala rodina (Františka → v rodine Anna).
- Predok v dospelosti „Jan“ bol pokrstený ako Václav: starší Václav zomrel a mladšie dieťa dostalo jeho meno, v dospelosti
  ho volali inak. V registri preto hľadaj **všetky deti rodičov** (podľa priezviska a domu), nie len hľadané meno.
- Register ukazuje „zlé“ krstné meno v správnej rodine alebo dome? Otvor zápis – pisár mohol meno v matrike
  opraviť (prečiarknuté Jan → František) a do registra sa odpísalo to pôvodné.
- Sobáš pár mesiacov pred pôrodom alebo po ňom – nie je to chyba, len „svadba na poslednú chvíľu“; zaujímavosť pre web.
- Nemanželské dieťa nesie priezvisko matky; otec chýba alebo je dopísaný neskôr (legitimácia na okraji).
- Ten istý predok dvakrát v rodokmeni (vzdialení príbuzní sa zobrali) – v dátach `SAME`.
- Index nenašiel ≠ zápis neexistuje. Zapíš, čo presne si prešiel.
- Sobášny zápis uvádza „narozen dle mat. IV f. 149“ – podľa folia nájdeš krst jedným stiahnutím (folio ≈ snímka − posun knihy).
- Čítanie pomocníkov (subagentov) aj iných nástrojov na čítanie písma vždy over sám na snímke (princíp štyroch očí, SKILL.md → Pomocníci).

**Doplnky (ck-pedigree):**
- **Priženený muž preberá meno domu:** v 18. stor. sa ženích priženený do domu vdovy alebo dedičky v ďalších zápisoch
  volá priezviskom domu. Pri hľadaní krstu a úmrtia skús všetky mená a sobáš „cum vidua post defunctum…“.
- **Vdova často zomrie mimo svojej farnosti**, u dcéry alebo syna. Skús farnosti, kde jej deti v tom čase žili (podľa krstov
  vnúčat a úmrtí detí), skôr než pridáš ďalšie roky doma.
- **Sobáš vo fare nevesty, aj mimo susedných far:** domáca matrika môže mať poznámku o nezapísaných sobášoch. Latinský
  genitív otca bez „filius“ („Matthias Adami Novák“) je bežný a je to výslovné príbuzenstvo.
- **Sekundárne zdroje** (regionálne weby, miestopisy) sú vodidlo pre staršie generácie. Do dát ich daj s citáciou (autor,
  názov, URL); stav osoby nemeň bez overenia v matrike alebo pozemkovej knihe.
- **Domicil nie je pôvod:** pri robotníckych rodinách (cukrovar, huta) hľadaj pôvod v zápise o úmrtí. Zápisy o úmrtí
  z formulárov po ~1895 často uvádzajú aj dátum narodenia a sobáša – čítaj všetky knihy zomrelých po 1895 na hľadané priezvisko.

## Technické pasce (macOS, zsh) – napíš ich aj pomocníkom do zadania
- Shell je zsh: `for a in "x y z"; do set -- $a` slová nerozdelí (v zsh `${=a}`); `ls F*` bez zhody = chyba
  „no matches found“; `echo ====` je chyba (`=` na začiatku slova). Zložitejšie slučky spúšťaj cez `bash -c '…'`.
- ImageMagick: zoznam súborov odovzdávaj ako jednotlivé argumenty, nie jednou premennou s medzerami.
  `-annotate` potrebuje písmo: `-font /System/Library/Fonts/Supplemental/Arial.ttf` (bez neho spadne na „unable to read
  font“; to isté `montage` s popiskami) – poradie výrezov radšej vypíš osobitne.
- Overenie čítania: `python3 -I tools/overit.py <snímka> x0,y0,x1,y1 pracovni/over [v]` (zlomky 0–1, nie pixely) – zápis rozdelený na dve polovice
  zmenšené na 1900 px (dvojstrana je inak nečitateľná).
- Výrez pre web (`vyrez.py`) rob len na **čítaný zápis** (prípadne s hlavičkou stĺpcov), nie na celú dvojstranu –
  na webe by bol nečitateľne malý. Celá strana je v `zdroje/` a na portáli cez odkaz.

**Doplnky (ck-pedigree):**
- Bez ImageMagicku aj Pillow (macOS): `sips -c V Š --cropOffset Y X in.jpg --out out.jpg` (výrez), `sips -Z 1600` (zmenšenie),
  `sips -s format jpeg -s formatOptions 90 in.png --out out.jpg` (PNG → JPEG). Text z PDF bez závislostí: PDFKit
  (`page.string`) cez krátky Swift skript.
- Riadok v zsh iba s presmerovaním (prázdna premenná + `2>/dev/null`) spustí `cat` a čaká na vstup – úloha na pozadí visí.
  Nástrojom dávaj `< /dev/null`.

## Technické pasce (Windows) – napíš ich aj pomocníkom do zadania
(Nahrádzajú prvé dva body sekcie macOS; body o `overit.py` a výreze platia aj tu.)
- Python: `python -I -X utf8 tools/<nástroj>.py` (nie `python3` – býva to nefunkčný alias z Microsoft Store). Bez `-X utf8`
  je výstup do rúry v cp1250: diakritika sa rozbije a skripty spadnú na „≈“ a „→“ (nástroje skillu si výstup prepnú
  do UTF-8 samy, vlastné jednorazové skripty nie – `-X utf8` preto používaj vždy). To isté platí pri
  presmerovaní do súboru (súbor z `… --osoby > x.py` by inak vznikol v cp1250; vo Windows PowerShelli 5.1 `>` dokonca
  zapisuje UTF-16 – presmerúvaj v Git Bash). Premenná `PYTHONUTF8` s `-I` nefunguje.
- ImageMagick je `magick`, nikdy `convert` (`convert` je vo Windows systémový nástroj na prevod disku z FAT na NTFS).
  Po inštalácii cez winget je `magick` v PATH až po reštarte Claude Code. Písmo pre `-annotate`: `-font C:/Windows/Fonts/arial.ttf`.
- Limit dĺžky príkazového riadka je 32 767 znakov – stovky súborov (dlaždíc) v jednom príkaze `magick` neprejdú
  (WinError 206); skladaj po riadkoch.
- Skripty `.sh` cez Git Bash (`bash tools/…`). Markdown a JSON nikdy neupravuj `sed -i` (escapy v Git Bash rozbijú
  súbor) – dáta zapisuj podľa pravidla „Zápis do dát“ v SKILL.md.
- Windows nerozlišuje veľkosť písmen v názvoch (`o_29.jpg` = `O_29.jpg`) – náhľad a plné rozlíšenie odlíš predponou
  (`nahled_`, `plne_`), inak sa prepíšu.
- Dátové súbory zapisuj v UTF-8 **bez BOM** (Windows PowerShell 5.1 s `-Encoding UTF8` pridá BOM a `osoby.py` potom nejde načítať).

