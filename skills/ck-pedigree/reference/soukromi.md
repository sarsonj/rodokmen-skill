# Súkromie, etika a cudzie služby

## Žijúci ľudia
- Žijúcu osobu označ poznámkou začínajúcou „Žijúci“ / „Žijúca“ (`note="Žijúci."`; staršie „Žijící – údaje jen
  základní.“ platí tiež), bočnú osobu textom začínajúcim „Žijúci…“. Čo z nej web ukáže, určuje nastavenie ochrany
  (nižšie). Žiadne adresy, telefóny, rodné čísla, zdravotné údaje, rozvody, nemanželské deti u žijúcich či nedávno
  zomrelých bez súhlasu rodiny.
- **GEDCOM** (`ged_export.py` bez `--zijici`): žijúci len ako „Žijúca osoba“, zomrelí do 30 rokov ako „Chránená osoba“.
  Chránený je aj bočný príbuzný s rokom za „*“ v texte („dcéra (2), * 1990“), osoba s „† ?“ narodená v posledných
  100 rokoch a osoba s dátumom, ktorý nástroj nevie previesť („* 14. februára 1955“); „1920-2005“ so spojovníkom je
  úmrtie. Zápis chránenej osoby sa cituje len ako „zápis s chránenou osobou“ (bez názvu, dátumu a odkazu).
- Citlivé veci z nedávnej minulosti (samovraždy, väznenie, choroby) – opýtaj sa používateľa, či a ako ich spomenúť.
- Matričné údaje staršie ako lehoty sú verejné, ale ohľaduplnosť platí aj pre ne (zbytočne nezosmiešňovať).

## Ochrana žijúcich na webe
Rozhoduje majiteľ projektu, nastavenie je v `data/web.json` → `ochrana_zijucich`. **Nový projekt má `"plna"`**; staršiemu
projektu, kde nastavenie chýba, platí `"vypnuta"` ako doteraz – opýtaj sa ho. Miernejší režim nastav len na jeho výslovné
želanie a pripomeň mu, nech sa žijúcich opýta, či s tým súhlasia.
**Web otvorený komukoľvek** (`prihlaseni.otevreny`) sa dá nasadiť len s `"plna"`: `npm run data -- --nasazeni` (teda každé
nasadenie) aj `nasadit_ftp.py` inak skončia chybou a `kontrola.py` na to upozorní. Podrobnosti o žijúcom tam smú byť len
s jeho vlastným súhlasom (výnimka nižšie). Ochrana neprepisuje voľný text – pred otvorením prejdi `kontrola.py --zijuci`.
- `"vypnuta"` – web ukáže všetko, čo je v dátach.
- `"plna"` – chránená je osoba so značkou „Žijúci…“ a osoba narodená pred menej ako 100 rokmi bez známeho úmrtia.
  Výnimka so súhlasom: poznámka (text bočnej osoby) začína „Celé údaje – súhlas <kto, dátum>“.
- `"vyberova"` – chránené len osoby so značkou „Žijúci…“.
- **Deti do 18 rokov** (rok narodenia, bez úmrtia) sú chránené v každom režime, aj s výnimkou. Porovnáva sa len rok:
  lehoty (18, 100, pri GEDCOM aj 30 rokov) platia do konca roku, v ktorom sa dovŕšia.

Chránená osoba má na webe len meno, rok narodenia a väzby v strome; bočná len „Meno (* rok)“. Skryjú sa fakty,
zhrnutie, poznámka, text a zápisy; zápis, ktorý cituje len chránená osoba, a fotka len s chránenými osobami na web nejdú.
Zápis, ktorý cituje chránená osoba spolu s inými, na web nejde, keď je z posledných 100 rokov alebo nemá rok
(napr. sobáš 1946, ktorý cituje žijúce dieťa aj zomretí rodičia); starší spoločný zápis ostáva. `npm run data` pri
každom behu zmaže z `web/public/img` a `web/public/zdroje` obrázky, ktoré už na web nepatria.
Rok narodenia sa berie za „*“, z rozpätia „1920–2005“ alebo zo začiatku poľa `y`. Úmrtie platí len vlastné: „†“
pri inej osobe vo fakte („otec † 1980“) osobu neodkryje. **Keď nástroj nevie, či osoba žije, v režime `"plna"`
ju skryje:** osoba bez roku narodenia a bez úmrtia je chránená, ak ju neodkryje výpočet z potomkov a sobáša
(najneskorší možný rok narodenia je viac ako 100 rokov späť) – predkovia zo 17.–19. storočia bez dátumov tak
ostávajú viditeľní. Rovnako bočná osoba bez roku a úmrtia pri človeku, ktorého príbuzní ešte môžu žiť. Tieto
**nejasné** osoby vypíše `kontrola.py --zijuci`; kto má byť na webe celý, dostane rok, úmrtie alebo výnimku
„Celé údaje – súhlas …“. **Voľný text sa neprepisuje** – denník, archívne dotazy, príbeh, zaujímavosti,
„Čo hľadáme“, hypotézy a texty pri iných osobách; `kontrola.py --zijuci` ukáže, kde sa v nich meno chránenej osoby
objavuje, a upraví ich Claude s používateľom. GEDCOM sa týmto nastavením neriadi (nižšie).

## Pred zverejnením webu prejdi s používateľom
`python3 -I tools/kontrola.py` hlási `CITLIVÉ` pri textoch z posledných ~100 rokov (samovražda, choroba, rozvod, dlhy,
nemanželské dieťa…), ktoré idú na web – v poznámkach osôb, v „Čo hľadáme“ (`ISSUES`), pri bočných príbuzných,
v zaujímavostiach, v príbehu, v archívnych dotazoch a v denníku (`research_log.md` ide na web celý; hlási sa súhrnne
číslami záznamov, dátumy práce z rokov 2020–2039 sa pri tom za „posledných 100 rokov“ nerátajú).
Čo používateľ na webe schváli, zapíš úryvkom do `web.json` → `citlive_schvaleno` (`web.md`).
Údaje z rodinného stromu (GEDCOM) a od rodiny bývajú práve takéto – pre výskum áno, na web len so súhlasom.
1. Ochrana žijúcich (`ochrana_zijucich`) – ktorý režim chce, a zoznam žijúcich na webe a čo o nich web hovorí
   (`kontrola.py --zijuci`).
2. Rodinné fotky a dokumenty – súhlasia tí, ktorí sú na nich (alebo ich rodina)?
3. Prihlasovacia otázka a odpoveď (`web.json`) – nastavená a dosť ťažká?
4. Kontakt na webe – chce tam používateľ svoj e-mail?
Až potom zverejni (`npm run nasadit-cloudflare`, kto má web na Netlify, `npm run nasadit` – pozri `web.md`).

## Platené a cudzie služby (MyHeritage, Ancestry, Geni)
- Prihlásenie, platby a predplatné rieši **len používateľ**. Skúšobná verzia sa po skončení automaticky platí – pripomeň,
  kedy končí a kde ju zrušiť.
- **Žiadne hromadné prechádzanie ani sťahovanie.** Skutočná skúsenosť: automatické stiahnutie ~180 záznamov z MyHeritage
  viedlo k zablokovaniu účtu „kvůli možnému zneužití“ – uprostred platenej skúšobnej doby. Čítaj len jednotlivé záznamy,
  ktoré sú potrebné, tempom človeka; radšej požiadaj používateľa o export (GEDCOM) alebo o konkrétne stránky.
- Údaje odtiaľto majú stav `mh` a vždy sa overujú v matrikách. To platí aj pre rodinné stromy na FamilySearch.
- **FamilySearch** je inak archív s vlastným tempom (účet je zadarmo, prihlasuje sa len používateľ): tempo aj postup určuje
  `portaly.md` → FamilySearch.

## Archívne portály
Sú zadarmo a verejné, ale servery majú obmedzené sily: sťahuj len snímky, ktoré naozaj čítaš, žiadne celé zväzky.
V prehliadači nikdy súbežné dopyty, tempo podľa SKILL.md → Šetrne k archívom; nástrojom ho stráži brzda. Citácia vždy až na úroveň snímky (aby sa to dalo skontrolovať).

## Dáta v gite a zdieľanie
Projekt obsahuje osobné údaje rodiny. Keď ho používateľ chce mať na GitHube, tak **len ako súkromné (private) repo**.
V `data/web.json` je aj odpoveď na prihlasovaciu otázku v čitateľnej podobe a zostáva v histórii gitu: kto vidí projekt,
dostane sa na web. Keď sa projekt dostal k niekomu, kto na web nemá, zmeň otázku aj odpoveď a web nasaď znova.
