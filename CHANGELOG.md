# Čo je nové

Zmeny v skille ck-pedigree (vychádza zo skillu rodokmen od Jindřicha Šaršona), najnovšia verzia hore. Každá verzia má na GitHube aj
[vydanie (Releases)](https://github.com/peter-pfeifer/ck-pedigree/releases) – kto chce dostávať upozornenia,
dá v repozitári **Watch → Custom → Releases**.

Projekt založený staršou verziou Claude sám ponúkne aktualizovať (pozná to podľa súboru `VERZE`).

## 0.18.7 – 15. 12. 2026

Opravy z auditu: bezpečnejšie založenie a aktualizácia projektu.

- **Cudzie hooky ostanú:** aktualizácia a `--bez-hlidace` menia v `.claude/settings.json` len strážcu siete. Doteraz zmazali celú
  položku, v ktorej sa `hlidac_site.py` spomínal, aj s vlastnými hookmi používateľa.
- **`.gitignore` a `.gitattributes` sa dopĺňajú:** staršie projekty dostanú riadky, ktoré v šablóne pribudli (napr. `.env`, `export/`);
  vlastné riadky majú prednosť a zmazaný riadok sa nevráti. Zmenu šablóny `CLAUDE.md` a `.claude/launch.json` skript raz ohlási.
- **`--ukazka` len do nového priečinka:** v existujúcom projekte by vymyslená rodina prepísala alebo doplnila skutočné dáta.
- **Kontrola cieľa a prepínačov:** preklep v prepínači skončí chybou; projekt sa nezaloží v priečinku skillu ani v cudzom neprázdnom
  priečinku (ak tam má byť, `--do-existujuceho`).
- Nový test `tests/aktualizace/test_zalozenie.py`.

## 0.18.6 – 15. 12. 2026

Opravy z auditu: AHMP len v prehliadači, preklepy v príkazoch sa už neignorujú potichu, presnejší zápis pri menovcoch a farnostiach.

- **AHMP (Praha) len v prehliadači:** starý katalóg skončil 30. 11. 2026, návody už nástroje `ahmp_*` neponúkajú (zostávajú
  len s hláškou). `mapa_knihy.py ahmp` hneď povie, že mapu treba zložiť zo snímok obrazovky (`soubory`). Doplnený tvar odkazu
  na snímku v novom katalógu a postup pri starých odkazoch v dátach (nemazať, prepísať až po overení presmerovania).
- **Preklepy sa už neignorujú potichu:** `kontrola.py` odmietne neznámy prepínač (`--zijici` berie ako `--zijuci`),
  `mista.py` prijme aj `pridaj` a neznámy príkaz odmietne, `rozsah.py zostava` odmietne obrátený alebo nečíselný rozsah
  (doteraz „NEPREČÍTANÉ –“, teda ako by bolo všetko prečítané).
- **`zapis.py odkaz` pri menovcoch v `SIDE`:** presná zhoda mena (aj bez diakritiky) má prednosť; menovcov zacieliš
  tvarom `<k>:<meno>` alebo `id:<id>`, hláška vypíše `k` a `id` kandidátov.
- **`zapis.py farnosti` a `smaz farnosti`:** pri obci s viacerými obdobiami bez zadaného obdobia odmietnu a obdobia vypíšu
  (doteraz zmenili či zmazali prvú položku).
- **`ged_import.py --osoby`:** východisková žena dostane `sex="F"`; žena zapísaná v strome ako manžel (`HUSB`) sa stane
  matkou a nástroj na to upozorní.
- **Poznámky pre správcu a príspevky:** presnejšie, čo odstrániť (mená a obce predkov, cesty v počítači, adresa webu…);
  issue ani pull request Claude neodosiela sám, bez pokynu nezakladá vzdialený repozitár ani nerobí `git push`.

## 0.18.5 – 15. 12. 2026

Opravy z auditu: otvorený web len s plnou ochranou žijúcich, jasné pravidlá pre nočný beh, pomocníkov a FamilySearch.

- **Samostatný (nočný) beh:** kroky 1–5 zápisu nálezu sa robia hneď, krok 6 (`osoby.py`) je len návrh. Do gitu sa v behu
  ukladá bez pýtania, len na počítači používateľa; návrhy a priebeh cez `git add -f`, lebo `pracovni/` git vynecháva.
- **Pomocníci:** jedna tabuľka v SKILL.md, koľko ich smie byť a kde. Na archívoch s vlastným obmedzením v prehliadači žiadny,
  inde najviac jeden s prehliadačom naraz.
- **FamilySearch:** jedno tempo (`portaly.md`): snímky po jednej, aspoň 5 s (pri listovaní 10 s), hľadanie v indexe aspoň 2 s,
  nič súbežne. Doteraz tam bolo aj „pár za sekundu“.
- **Ochrana žijúcich – otvorený web:** web bez rodinnej otázky (`prihlaseni.otevreny`) sa dá nasadiť len s
  `"ochrana_zijucich": "plna"`. Inak `npm run data -- --nasazeni` aj `nasadit_ftp.py` skončia chybou a `kontrola.py` upozorní;
  `nasadit_ftp.py` pri otvorenom webe odmietne aj build starší než údaje.
- **Ochrana žijúcich – nový projekt** má v `web.json` `"plna"`. Existujúcim projektom sa nič nemení (chýbajúce nastavenie =
  `vypnuta`). Návody hovoria jednotne, kto o miernejšej ochrane rozhoduje, a upozorňujú, že prihlasovacia odpoveď je v gite.

## 0.18.4 – 15. 12. 2026

Opravy z auditu: ochrana žijúcich v roku výročia, bezpečnejšie SFTP, jasné pravidlá, čo je doložené a prečítané.

- **Ochrana žijúcich – hranice rokov:** porovnáva sa len rok, preto lehoty (dieťa do 18, narodený pred menej než 100 rokmi,
  v GEDCOM-e aj 30 rokov od úmrtia) platia do konca roku, v ktorom sa dovŕšia. Doteraz bol 17-ročný pred narodeninami
  na webe ako dospelý.
- **Nahratie cez SFTP:** `--prijmi-kluc` potrebuje odtlačok od hostingu (`--prijmi-kluc SHA256:…`) a kľúč uloží len pri presnej
  zhode. Doteraz prijal akýkoľvek kľúč, ktorý server pri druhom spustení predložil. Samotné `--prijmi-kluc` skončí chybou.
- **Istota údajov (`istota`):** zapisuje sa pri každom náleze (SKILL.md, krok 5.6) – bez nej `uloha.py` nikdy nepovedala
  VYRIEŠENÁ a doložený údaj ponúkala hľadať znova. `kontrola_plus.py` hlási neznámy kľúč (`krst` namiesto `krest`) ako chybu,
  krok 0 hovorí, čo robiť pri každom stave úlohy.
- **Záporný výsledok pomocníka:** jedno pravidlo – ani úsek s dokladom nie je „prejdený“, kým rozhodujúci stĺpec neprečíta
  hlavný model. Zapisuje sa s `kto=pomocnik`, `rozsah.py zostava` také snímky vypíše v osobitnom riadku.
- **Druhé čítanie naslepo:** jediné miesto určuje, kedy je povinné (`matriky.md`): priamy predok pred `istota` `doc` a rozpor
  vysvetľovaný chybou pisára; pri bočných osobách nie. Kým chýba, údaj je `prob`; staršie `doc` sa hromadne neznižujú.

## 0.18.3 – 15. 12. 2026

Ďalšie opravy z auditu: dáta sa potichu neprepíšu, presnejšia ochrana žijúcich.

- **SOA Třeboň – návody si už neprotirečia:** snímky z DigiArchivu sa neukladajú nikde, ani ako snímka okna. Zápis je bez
  výrezu a rámčeka, kým snímku nestiahne používateľ (zoznam `trebon_rucne.py pridaj`); ostatné kroky zápisu sa robia hneď.
  Zjednotené v `SKILL.md`, `portaly.md`, `data.md` a v pravidlách nového projektu (`STAV.md`).
- **Zápis do dát (`zapis.py`):** existujúci kľúč s iným obsahom už potichu neprepíše – vypíše rozdiely a nič nezmení
  (iný zápis = iný kľúč, oprava = `--sloucit` alebo `--prepsat`). Platí aj pre `--davka`; rovnaký obsah ohlási „bez zmeny“.
- **Výrezy (`vyrez.py`, `vyrez_davka.py`):** existujúci výrez sa prepíše len s `--prepis` (v dávke aj `"prepis": true` pri
  položke) a nástroj pripomenie, že starý rámček treba urobiť znova. Dávka pri náhrade zachová poznámku k rámčeku.
- **Mazanie (`zapis.py smaz`):** odmietne aj zápis alebo zväzok, na ktorý odkazuje prípad (`data/pripady/`), a zväzok
  z evidencie čítaní. Nový prepis alebo rámček prijme len pre existujúci zápis (ochrana pred preklepom v kľúči).
- **Kontroly:** `kontrola.py` hlási neexistujúci zápis v hypotéze (chyba) a prepisy a rámčeky bez zápisu (upozornenie);
  `po_zmene.py` spúšťa aj kontrolu prípadov.
- **Ochrana žijúcich:** „1955 – po 2000“ už neznamená úmrtie (osoba je na webe chránená). Export do GEDCOM pozná rok aj
  v úmrtí s dátumom slovom („† 14. februára 2011“) a nedávno zomrelého chráni; „† manžel …“ nie je úmrtie danej osoby.

## 0.18.2 – 15. 12. 2026

Opravy z auditu skillu: čo mohlo vyniesť údaje o žijúcich alebo natrvalo skryť predka.

- **Ochrana žijúcich (režim „plná“):** osoba bez roku narodenia a bez úmrtia je chránená, ak ju neodkryje výpočet
  z potomkov a sobáša (doteraz bola na webe celá); rovnako bočná osoba bez roku pri človeku, ktorého príbuzní môžu žiť.
  „†“ inej osoby vo fakte („otec † 1980“) už osobu neodkryje, rok na začiatku poľa `y` sa berie ako rok narodenia.
  Zápis citovaný chránenou osobou spolu s inými nejde na web, keď je z posledných 100 rokov alebo nemá rok.
  `npm run data` maže z webu obrázky, ktoré naň už nepatria. `--ochrana plna` (bez „=“) skončí chybou namiesto toho,
  aby prepínač potichu ignoroval.
- **GEDCOM:** osoba bez roku a bez úmrtia sa bez `--zijici` exportuje ako chránená, ak ju neodkryjú potomkovia.
- **Nahratie cez FTP/SFTP:** `--help` už nenahráva (vypíše návod), neznámy prepínač nástroj odmietne. `WEB_URL` je pri
  webe s rodinnou otázkou povinné; ochrana sa overí zvonka hneď po nahratí `.htaccess`, pred prvou stránkou s údajmi,
  a keď nedrží, zvyšok sa nenahrá. Zmena servera alebo priečinka v `.env` = nahrá sa všetko, nič sa nemaže.
  `--help` majú aj `po_zmene.py`, `kontrola_plus.py`, `vitalne.py` a `cisty_text.py`.
- **Citlivé údaje:** `kontrola.py` číta aj denník a archívne dotazy (idú na web celé).
- **Evidencia čítaní (`rozsah.py`):** neznámy kľúč (`stlpec=`) odmietne s radou; „25%“, „1/2“ a „náhľad“ nie sú čítanie
  celých zápisov; poznámka pri snímke okrem strany či fólia ju dá medzi neurčené; starý záznam so `stlpec` sa neráta
  ako celé čítanie.
- **Stav úlohy (`uloha.py`):** karta kandidátov so stavom „NEVYRIEŠENÉ“ alebo „čiastočne vyriešené“ už nie je uzavretá;
  rodičia sú VYRIEŠENÁ len so zápisom, ktorý väzbu dokladá.
- **Hľadanie (`hladaj.py`):** nájde aj slová v rôznych poliach tej istej osoby či zápisu („priezvisko rok“).
- **Brzda (`slusne.py`):** presmerovania pri `curl -L` idú po skokoch cez zákaz, stopku a tempo cieľového webu;
  stopka platí aj pre proces, ktorý nemôže písať do priečinka stavu (sandbox), s upozornením; tri neúspešné spojenia
  sa rátajú naprieč procesmi (aj chyby certifikátu a prerušené spojenia).
- **SOA Třeboň (`trebon_rucne.py`):** `pridaj` v staršom projekte už neskryje zoznam vedený v pláne (### 3b.).
- **Texty webu (`cisty_text.py`):** dátum udalosti z rokov 2020–2039 („† 12. 3. 2021“) ostáva; maže sa len dátum práce.
  „vo veku (72) rokov“ ostáva.

Po aktualizácii pozri `kontrola.py --zijuci`: osoby, ktoré web novo skrýva, sú tam vypísané ako nejasné.

## 0.18.1 – 14. 12. 2026

- **Vejár od inej osoby má rovnakú farebnú škálu** ako vejár od osoby 1 (otcova a matkina strana, osem farieb
  prastarých rodičov) – doteraz preberal farby rodov z pôvodného vejára.
- Zoznam vľavo pri vejári od inej osoby ukazuje **jej prastarých rodičov** v týchto farbách (namiesto rodov osoby 1).

## 0.18.0 – 14. 12. 2026

Interaktívny vejár predkov na webe.

- **Kruh alebo polkruh** – prepínač nad vejárom; pri polkruhu je osoba dole v strede a predkovia nad ňou.
- **Počet generácií** – tlačidlá − a +, predvolene 7, najviac 10; s menej generáciami sú mená väčšie a čitateľnejšie.
- **Vejár od ľubovoľnej osoby** – v paneli vybraného predka tlačidlo „Vejár od tejto osoby“; farby rodov ostanú
  pôvodné (od 0.18.1 rovnaká farebná škála ako vejár od osoby 1), nad vejárom „← Späť na môj vejár“ a klikacia cesta. Panel sa dá zavrieť (✕ alebo Esc).
- **Odkaz si pamätá nastavenie** (`/vejir/?od=…&tvar=pol&gen=8`) – dá sa poslať rodine.
- **Hľadanie** nájde aj predka mimo zobrazeného vejára.
- Technicky: vejár kreslí `web/src/lib/fan.js` (pri stavbe aj v prehliadači) z `web/src/generated/fan_data.json`, ktorý
  zapíše `tools/fan_chart.py --web`; plagát a malý vejár na úvode ostávajú z `fan_chart.py`. Návod v `reference/web.md`
  → Interaktívny vejár, test `tests/web/test_vejar.py`. Projekt treba aktualizovať (`novy_projekt.py`), aby dostal novú stránku vejára.

## 0.17.0 – 8. 12. 2026

Ochrana žijúcich na webe podľa voľby majiteľa projektu, opravené úniky v GEDCOM-e, druhé čítanie naslepo,
pomocníci na rovnako silnom modeli a úpravy pre Windows.

- **Druhé čítanie naslepo** (`reference/matriky.md`): kedy ho robiť (priami predkovia, pred zápisom `doc`), ako
  pripraviť výrez, čitateľ nevidí prepis ani dáta projektu, rozdiel rozhoduje obrázok (čítania A/B bez označenia
  pôvodu, rovnaká prísnosť), zhoda nie je overenie, nerozhodnuté miesto ostáva s „(?)“. Vychádza z auditu 599 zápisov
  jedného projektu (124 rozporov, 97 opravených kľúčových údajov).
- **Model pomocníkov** (`SKILL.md` → Pomocníci): rovnako silný ako hlavný (`model: "opus"`), nie lacnejší (Sonnet,
  Haiku) – v audite mal lacnejší model chybu v kľúčovom údaji asi dvakrát častejšie. Najdrahší model (Fable) len
  s výslovným súhlasom používateľa.
- **Windows:** všetky nástroje píšu výstup v UTF-8 aj bez `-X utf8` (doteraz napr. `kontrola_plus.py` a `hladaj.py`
  padali na diakritike, lebo `-I` ignoruje `PYTHONUTF8`). `kontrola.py` upozorní, keď strážca siete nemá na tomto
  počítači funkčný Python (projekt prenesený z macOS – hook sa potichu nespúšťal). Návod `instalace.md`: prenos projektu
  na iný počítač (smeti `._*` z macOS, prostredia `.venv-*`, `npm ci`, aktualizácia projektu); `.gitignore` ignoruje `._*`.
  `hladaj.py` vypisuje cesty s „/“ aj na Windows (doteraz `data
esearch_log.md`).
- **Ochrana žijúcich na webe** (`tools/zijuci.py`, `reference/soukromi.md`): nastavenie `web.json` →
  `ochrana_zijucich` = `vypnuta` (predvolené, aj keď chýba – web ukáže všetko ako doteraz), `plna` (žijúci podľa
  značky „Žijúci…“ a narodení pred menej ako 100 rokmi bez úmrtia) alebo `vyberova` (len so značkou). Chránená osoba
  má na webe len meno, rok narodenia a väzby; zápisy a fotky len chránených osôb na web nejdú. **Deti do 18 rokov web
  skryje v každom režime** – aj pri vypnutej ochrane (zmena oproti doterajšiemu stavu). Výnimka v plnom režime:
  poznámka „Celé údaje – súhlas …“. Preklep v nastavení zastaví export. `kontrola.py` píše riadok o ochrane,
  `--zijuci` vypíše chránených, nejasných (bez roku, rok bez „*“) a výskyty mien chránených osôb vo voľnom texte
  (denník, príbeh, dotazy…), ktorý nástroj neprepisuje. Na skúšku: `export_web.py --ochrana=plna`. Kontrola upozorní,
  keď poznámka sľubuje „len základné údaje“, ale ochrana je vypnutá; odporúčaná značka je teraz `note="Žijúci."`.
- **GEDCOM – opravené úniky údajov žijúcich** (`ged_export.py` bez `--zijici`): bočný príbuzný s rokom narodenia len
  v texte („dcéra (2), * 1990, býva v Bratislave“) – zaradený aj nezaradený do rodiny – je chránený; „† ?“ bez roku už
  nezruší ochranu osoby narodenej v posledných 100 rokoch; rok z dátumu, ktorý export nevie previesť („* 14. februára
  1955“), sa berie do úvahy; „1920-2005“ so spojovníkom je úmrtie; citácia zápisu chránenej osoby pri inej osobe už
  nenesie názov, dátum ani odkaz („zápis s chránenou osobou“). Pôvodné pravidlá ostávajú – oprava ochranu len pridáva.

## 0.16.0 – 6. 12. 2026

Celý skill je po slovensky a rodinný web dostal nový vzhľad. Claude komunikuje a píše zápisy (denník, STAV, poznámky,
zhrnutia a preklady zápisov) len po slovensky; staré české zápisy v projekte ostávajú a nástroje im rozumejú.

- **Návody a nástroje po slovensky:** SKILL.md, všetky návody v `reference/` a výpisy všetkých nástrojov (aj GEDCOM
  „Žijúca/Chránená osoba“, výpis aktualizácie projektu). Nástroje čítajú české aj slovenské značky v dátach
  („před/pred“, „Žijící/Žijúci“, „sňatek nenalezen/sobáš nenájdený“, „Vyřešeno/Vyriešené“, citlivé slová…).
- **Nový vzhľad webu** (návrh z Claude Design): nová úvodná stránka (nadtitul a slogan, vejár, karty rodov, kapitoly
  histórie, zaujímavosti, otvorené otázky s prioritou), stránka osoby so životnou osou, pole hľadania v hlavičke,
  písma Cormorant Garamond a Source Sans 3 priamo na webe (`@fontsource`, licencia OFL, žiadne Google Fonts),
  Astro 7.4, Pagefind 1.6. Nové nepovinné kľúče v `data/web.json`: `uvod.nadtitul`, `pribeh.nadpis_na_uvodu`,
  `pribeh.perex`, `rody.<8–15>.remeslo/miesto`, `zajimavosti_na_uvodu[].rod` – bez nich sa texty vezmú z dát
  (`reference/web.md`). Odpoveď „Priorita 1:“ (2, 3) v `ISSUES` dá otázku na úvodnú stránku. Slovo „ck-pedigree“
  v pätičke je odkaz na skill. Odstránené komponenty `Pedigree.astro` a `MobileTree.astro`.
- **Web rozumie slovenským faktom:** „pokrstený/pochovaný“ (popri „pokřtěn/pohřben“) a slovenské mesiace v rozpätí dátumov;
  „Vyriešené:“ skryje otázku na stránke „Čo hľadáme“.
- **Šablóna projektu po slovensky:** `STAV.md` (sekcie „Pre koho“ a „Rozpracované“; staršie projekty majú české názvy
  a fungujú ďalej), `osoby.py`, denník, `web.json` (predvolená pätička), skripty nasadenia a ich výpisy.
- **Ukážková rodina Novákovcov** (`novy_projekt.py --ukazka`) po slovensky: zhrnutia, preklady zápisov, príbeh,
  zaujímavosti, úvod webu; prepisy originálov ostali. Miesta v `mista.json` nájde mapa aj v slovenských tvaroch
  („v Holiciach“, „v Dolnej Rovni“).
- **README po slovensky** (časť „Inštalácia“), nová snímka ukážkového webu a nový banner (`docs/banner.jpg`,
  `docs/facebook.jpg`) v novom vzhľade: vejár predkov, životná os a historické udalosti vymyslenej rodiny Novákovcov.
- **Aktualizácia staršieho projektu:** dáta ostávajú. Po aktualizácii spustite vo `web/` `npm install` (nové písma,
  Astro 7.4). Výpis v skupine „Šablóna už nemá“ ukáže `Pedigree.astro` a `MobileTree.astro` – nový web ich
  nepoužíva, Claude ich zmaže (`reference/web.md` → Aktualizácia staršieho projektu).

## 0.15.0 – 3. 12. 2026

Snímky z ARONu aj bez ImageMagicku, stránka na ručné sťahovanie z DigiArchivu sa už nezastará a export GEDCOM
správne spája predka, ktorý je v rodokmeni dvakrát.

- **`aron_img.py` bez ImageMagicku:** plné rozlíšenie bez výrezu uloží sken presne tak, ako prišiel z archívu, a nepotrebuje
  žiadny program na obrázky (rozmery číta z hlavičky JPEG). Zmenšenie, výrez a skladanie dlaždíc urobí knižnica Pillow
  (`tools/obrazky.py`, ako pri výrezoch – v prípade potreby sa sama nainštaluje do `.venv-obrazky`). Keď nejde ImageMagick
  ani Pillow, nástroj to ohlási skôr, než na archív pošle prvý dotaz na obrázok.
- **Výrezy zo skenov v mezipamäti (`cache.py`) bez ImageMagicku** – cez Pillow; pomôže aj Portafontiu.
  `RODOKMEN_OBRAZKY=pillow` vynúti Pillow aj tam, kde ImageMagick je.
- **DigiArchiv (SOA Třeboň) – stránka na ručné sťahovanie:** `tools/po_zmene.py` ju po každej zmene obnoví sám
  (`trebon_rucne.py zoznam --ak-je`; bez zoznamu nerobí nič), takže novo pridaná snímka na nej nechýba. Čísla snímok berie
  len za „Snímek/Image“ alebo z bunky, v ktorej sú len čísla („206 a 207“, „34 (a 35)“, „316–317“, rozsah najviac
  20 snímok); číslo z adresy, „pag.“, „fol.“ či „sn.“ nehádže a riadok, ktorému nerozumie, ohlási – predtým
  „URL 165 (pag. 203)“ viedlo k stiahnutiu zlých snímok.
- **Export GEDCOM a aliasy `SAME` bez vlastného riadku v `P`** (`reference/data.md` ich dovoľuje): export už nepadá
  (`KeyError`), dieťa rodiča zapísaného len ako alias sa pripojí k rodine hlavnej osoby (príbuzenský sobáš sa
  nestratí) a `--koren` vezme aj predkov cez taký alias. Export dát, kde má alias vlastný riadok, je nezmenený.
- **`reference/instalace.md`:** čo už ide bez ImageMagicku (mapa knihy, eBadatelna, AHMP a SOA Litoměřice ho zatiaľ potrebujú).
- Overené: nové testy `tests/aron/test_aron_img.py` (18, bez siete; zámerne pokazené skladanie dlaždíc zachytia),
  `tests/gedcom/test_ged_export.py` (122, z toho 8 nových pre alias bez riadku), `tests/trebon/test_trebon_rucne.py` (47);
  naživo jeden sken z ARONu na počítači bez ImageMagicku (plné rozlíšenie bajtovo zhodné so skenom).

## 0.14.5 – 3. 12. 2026

Opravy nástroja `tools/hladaj.py` po dvoch kolách testovania na skutočnom projekte a na hraničných prípadoch.

- **Nič sa neskryje pre iný zápis písmen:** koreň končiaci uprostred zjednotenej dvojice hľadá aj zjednotený tvar
  (`meye` → Meyer, `josep` → Joseph – predtým nenašiel nič alebo zlomok); latinské æ/œ (Mariæ = Mariae), ø, ł
  a ďalšie písmená bez rozkladu; azbukové písmená, ktoré vyzerajú ako latinské (vložené omylom do latinského slova);
  samostatná mäkčeň a dĺžeň (ˇ ´) a neviditeľné medzery.
- **Slovo rozdelené spojovníkom na konci riadku** sa hľadá spojené aj ako dve slová – zložené názvy obcí
  (Horná-⏎Lhota) sa predtým spojili do jedného slova a druhá časť sa nenašla; aj s koncom riadku z Windows.
- **Dotaz:** interpunkcia na okraji slova sa ignoruje („Mayer“, #1816); čísla sa hľadajú celé (266 nenájde 2661);
  kratšie slovo (napr. `sn.`) je možné popri dlhšom.
- **Súbory:** súbor mimo UTF-8 sa číta ako Windows-1250 s upozornením; `--aj` aj voči aktuálnemu priečinku a aj súbor
  iného typu ako text (binárny s upozornením); ten istý súbor pod inou cestou (odkaz) sa vypíše raz; `osoby.py`,
  ktoré skončí `sys.exit` alebo niečo vypíše, nepokazí výsledok.
- **Výstup a rýchlosť:** zoznam nevypísaných položiek nanajvýš 30 súborov (široký dotaz z 649 na 126 riadkov);
  dlhé položky sa spracúvajú po prekrývajúcich sa častiach – rovnaký výsledok, približne dvakrát rýchlejšie.
- Overené: nový test hraničných prípadov `tests/hladaj/test_hranicne.py` (56), základný test (32), na skutočnom
  projekte porovnanie s nezávislým jednoduchým hľadaním na 160 náhodných priezviskách bez jediného chýbajúceho výskytu.

## 0.14.4 – 3. 12. 2026

Nový nástroj: hľadanie naprieč projektom pred ohlásením nálezu.

- **`tools/hladaj.py`** – meno alebo priezvisko naprieč celým `data/` (denník, osoby vrátane faktov, poznámok, `SIDE`
  a komentárov, zápisy, prepisy, karty kandidátov, plány, evidencia čítaní) aj `pracovni/` (návrhy, priebehy behov,
  výstupy pomocníkov). Pri každom výskyte vypíše pôvod – riadok denníka `#N`, číslo osoby a pole, kľúč zápisu – a úryvok
  so zvýrazneným slovom. Porovnáva bez diakritiky a so zjednoteným pravopisom (ey/ei/ej/ý, w/v, th/t, ß, zdvojené
  písmená, slovo rozdelené na konci riadku); viac slov musí byť blízko seba v jednej položke, v ľubovoľnom poradí.
  Nič nezapisuje a o totožnosti nerozhoduje; nulový výsledok výslovne neznamená, že osoba v dátach ani v prameňoch nie je.
  Keď sa `osoby.py` nedá načítať, skončí chybou namiesto neúplného výsledku.
- **Povinný krok pred ohlásením nálezu** (SKILL.md) teraz začína týmto nástrojom; ručný `grep` nestačí.
  Podnet: pri dlhom behu bola osoba ohlásená ako „v dátach nebola“, hoci ju mal denník (dva riadky), poznámka osoby,
  boční príbuzní aj zápis – ručné hľadanie ju minulo pre iný pravopis priezviska a výskyt hlboko v dlhom riadku.
  Na stave dát pred tým ohlásením nástroj nájde všetkých päť miest. Zadanie a hraničné prípady pred programovaním
  nezávisle posúdené; test `tests/hladaj/`.

## 0.14.3 – 3. 12. 2026

Návod: staršie uhorské súpisy a štátne archívy na Slovensku (`reference/portaly.md` → Uhorsko a Slovensko).

- **Desiatkové, dikálne a turecké súpisy v MNL AdatbázisokOnline** (E 159, E 158, Oszmán összeírások): čo v nich je
  a čo nie – len katalóg so signatúrou, bez snímok a mien; turecké súpisy po obciach len s počtom domácností.
- **Turecké súpisy s menami vydané knižne** na Hungaricane (príklad Sečiansky sandžak 1554) a hľadanie v zväzku
  parametrom `&query=`; Hungaricana sa otvára v prehliadači (automatické sťahovanie odmieta).
- **Stoličné súpisy a súpisy obyvateľov kráľovských miest** sú len v štátnych archívoch.
- **Štátne archívy SR písomné genealogické rešerše nerobia** – študovňa; žiadosť o zápis radšej na matričný úrad alebo faru.
- Podnet: prehľad geni.sk „Ďalšie druhy súpisov“; každý zdroj overený v prehliadači.

## 0.14.2 – 3. 12. 2026

Návod: overenie v dátach pred ohlásením nálezu.

- **Povinný krok pred ohlásením nálezu:** pôvodné pravidlo „Než něco ohlásíš jako nové, prohledej…“ (SKILL.md →
  Pravidla, která chrání kvalitu) je teraz konkrétny postup. Zápis, osoba ani súvislosť sa neohlási ako nová a nevysvetlí,
  kým Claude neprehľadá denník (zväzok a snímka, priezvisko s rokom vo všetkých tvaroch), osoby (aj fakty, poznámky,
  boční príbuzní, rodičia a manželia – druhý sobáš vdovy či nevlastný otec), zápisy a karty kandidátov. Pri náleze uvedie,
  či v dátach bol, a nový výklad zosúladí s tým, čo je už zapísané; dovtedy hovorí o náleze len ako o predbežnom.
  Podnet: dieťa ohlásené ako nový nález a vysvetlené ako omyl farára, hoci ho denník mal a sobáš vdovy v osobách ho
  vysvetľoval.

## 0.14.1 – 2. 12. 2026

Opravy historických udalostí na stránke osoby.

- **Odhad roku narodenia podľa dieťaťa:** keď rok narodenia nepoznáme, odhadne sa podľa najstaršieho dieťaťa v línii –
  matka 20, otec 30 rokov pred jeho narodením. Doteraz vyhral odhad z úmrtia (80 rokov života), takže rodič, ktorý
  zomrel pár rokov po narodení dieťaťa, vychádzal pri ňom aj 70-ročný. Sobáš a najstaršia zmienka ostávajú hranicou
  (odhad nevyjde neskôr), bez dieťaťa platí ako doteraz úmrtie − 80.
- **Vek pri udalostiach osoby:** pri narodení dieťaťa, sobáši, úmrtí a pohrebe je v sekcii vek osoby (pri jej narodení
  a krste nie); s celými dátumami presne, inak podľa rokov. Ukáže ho aj `udalosti.py osoba <číslo>`.

## 0.14.0 – 29. 11. 2026

Historické udalosti na stránke osoby: pod textom o predkovi sa dá rozbaliť, čo sa dialo vo svete a v Európe počas jeho
života a koľko mal vtedy rokov. Projekt po aktualizácii dostane hotový zoznam udalostí; kto ho nechce, súbor zmaže.

- **Historické udalosti – nový `tools/udalosti.py` a sekcia na stránke osoby:** zbalená sekcia s udalosťami počas
  života osoby, vekom pri každej a s jej narodením, sobášmi, úmrtím a narodením dieťaťa v línii (odkaz na jeho stránku).
  Hneď vidno hlavné udalosti, políčko „zobraziť aj podrobnejšie“ pridá ostatné. Chýbajúci rok narodenia alebo úmrtia
  sa odhadne (život 80 rokov, inak podľa dieťaťa v línii, sobáša či najstaršej zmienky) a stránka to povie.
- **Zoznam udalostí `data/historicke_udalosti.md`:** ≈ 230 udalostí sveta a strednej Európy 1500–2026 (po slovensky)
  v jednej tabuľke s dôležitosťou (1 hlavná, 2 podrobnejšia) a krajinami – udalosť s kódmi krajín uvidí len predok,
  ktorý v niektorej z nich žil (krajina podľa `mista.json`). Pridať či zmazať udalosť = riadok v tabuľke a
  `po_zmene.py`; `udalosti.py kontrola` nájde chybné riadky, opakované ID a možné duplicity, `udalosti.py osoba <číslo>`
  ukáže, čo osoba uvidí. Návod v `reference/web.md` → Historické udalosti na stránke osoby.
- „Podrobnosti ze zápisů“ na stránke osoby sú zbalená sekcia s nadpisom a počtom údajov, rovnako ako historické udalosti.
- `po_zmene.py` kontroluje aj zoznam historických udalostí.

## 0.13.0 – 29. 11. 2026

Prípady sporných totožností: keď o otázke na karte kandidátov rozhoduje viac zápisov (menovci, dve rodiny jedného
priezviska, kmotri a domy), Claude vedie k nej prehľad výskytov, dokladov a prečítaných úsekov kníh. Projekt bez
prípadov funguje ako doteraz – nič netreba prevádzať.

- **Prípady sporných totožností – nový `tools/pripad.py`:** ku karte kandidátov (riadok `- **Prípad:** <id>`) súbor
  `data/pripady/<id>.json` s výskytmi osôb v zápisoch a ich priradením kandidátom (`nepriradeny` / `mozny` /
  `potvrdeny` s dokladom). `prehlad` ukáže doklady pri kandidátoch, rodičov a manželov len z rolí a výslovných vzťahov
  v tom istom zápise, vylúčených kandidátov, opakujúce sa mená a domácnosti (len pozorovanie) a pokrytie kníh
  z `rozsahy.jsonl`; `hladaj` nájde meno aj vo variantoch; `kontrola` overí schému a prepojenia; `ucastnici` zapíše
  osoby a roly k zápisu (nové nepovinné polia `ucastnici` a `strana` v `zaznamy.json`, ID ostávajú, pri spore zastaví).
  Nič nezlučuje, nemení osoby ani web a GEDCOM. Inšpirácia: forky VPrazak, srameko (kmotri.py), vmi43 (indexy.py).
- `rozsah.py`: snímky „URL 26-99 (Snímek 27-100)“ a „Image …“ sa čítajú číslami prehliadača; čo sa nedá strojovo
  prečítať (len URL, „146 (pravá)“, „20-36 (párne)“), zostava ukáže ako **NEURČENÉ** – predtým to ticho vypadlo
  a úsek vyzeral ako neprečítaný.
- `uloha.py`: pri karte s prípadom ukáže príkaz na prehľad; chýbajúci alebo pokazený súbor prípadu ohlási.
- Šablóna `data/kandidati.md`: vzor karty s riadkom **Prípad:**.
- Oprava: kontrola novej verzie (`verze.py`) si pamätá aj adresu repozitára – po prechode z pôvodného skillu
  už nehlási 24 hodín verziu zo starého repozitára.

## 0.12.0 – 29. 11. 2026

Prvé vydanie **ck-pedigree** – upravenej verzie skillu rodokmen 0.11.1 (Jindřich Šaršon). Projekt založený pôvodným
skillom sa dá prepnúť: odinštalovať rodokmen, nainštalovať ck-pedigree a pri ďalšej práci Claude ponúkne aktualizáciu
projektu (vlastné úpravy nástrojov a webu zostanú).

- Fork skillu rodokmen 0.11.1 premenovaný na **ck-pedigree**: priečinok `skills/ck-pedigree`, plugin `ck-pedigree@ck-pedigree`,
  kontrola novej verzie z `peter-pfeifer/ck-pedigree`, poznámky pre správcu cez GitHub Issues.
- Ostáva bez zmeny: cookie prihlásenia `rodokmen`, názvy súborov GEDCOM `rodokmen.ged`, predvolený názov webu `rodokmen`
  (existujúce projekty a weby fungujú ďalej).
- **Výrezy bez ImageMagicku:** `vyrez.py`, `ramecek.py` a `overit.py` použijú knižnicu Pillow, keď ImageMagick na počítači
  nie je (nový `tools/obrazky.py`); Pillow si pri prvom použití samy nainštalujú do `.venv-obrazky` v projekte.
  ImageMagick zostáva predvolený; `RODOKMEN_OBRAZKY=pillow` / `=magick` výber vynúti. Test `tests/vyrez/test_pillow.py`.
- Oprava: `vyrez.py` odmietne prepísať vlastný vstup aj pri ceste cez symbolický odkaz (macOS `/var` = `/private/var`).
- **Nasadenie na vlastný hosting cez SFTP/FTPS/FTP:** `npm run nasadit-ftp` (nový `tools/nasadit_ftp.py`,
  `web/scripts/nasadit_ftp.mjs`). Prístupové údaje v `.env` (v .gitignore; nástroj ich nevypisuje, Claude ich nečíta),
  nahrá len zmenené súbory a zmaže len vlastné, ochranu (`.htaccess`, prihlasovaciu stránku) nahrá ako prvú, pri SFTP
  overuje kľúč servera (prvé spojenie potvrdzuje používateľ cez `--prijmi-kluc`), knižnicu paramiko si nainštaluje sám,
  po nahratí overí, že web chráni rodinná otázka (inak varovanie „web je VEREJNÝ“). Návod `reference/web.md` →
  Vlastný hosting cez FTP/SFTP. Test `tests/nasadenie/test_ftp.py` (miestne FTP, SFTP a web servery).
- **Kontroly dát:** nový `tools/kontrola_plus.py` – duplicitné čísla osôb (Python by druhú ticho prepísal), rodič
  na zlom mieste vo vetve podľa textu „otec X (N)“, nepravdepodobné veky a časové rozpory, zastarané „sobáš
  nenájdený“, doložené osoby za neistým spojením rodič – dieťa (pole `istota`). `kontrola.py` hlási chýbajúce výrezy
  súhrnne podľa archívu s radou, ako výrez urobiť (`--obrazky` = po zápisoch), a číta aj poznámku rozdelenú na oddiely.
  Návod `reference/data.md` → Kontroly dát, SKILL.md krok 7. Testy `tests/kontrola/test_plus.py`, `test_vyrezy.py`.
- **Evidencia pátrania:** `tools/rozsah.py` (čo je prečítané – `data/rozsahy.jsonl`, typy cele/mena/index/nahlad/neuplne,
  vybrané stĺpce, zostava s medzerami NEPREČÍTANÉ, pokrytie jedného stĺpca), `tools/uloha.py` (pred hľadaním: OTVORENÁ /
  ČIASTOČNE HOTOVÁ / OVERIŤ / VYRIEŠENÁ podľa istoty, zápisov, kariet, rozsahov, denníka a farností), pole `istota` pri
  osobe, karty kandidátov `data/kandidati.md` a historické farnosti `data/farnosti.json` (nové v šablóne; staršie projekty
  ich dostanú pri aktualizácii), pravidlo troch kategórií rozsahu. Návod `reference/metodika.md` → Evidencia pátrania,
  `reference/data.md` (istota), SKILL.md (krok 0 a 6, pravidlá kvality). Testy `tests/evidencia/`.
- **SOA Třeboň po novom (podmienky DigiArchivu 11/2026):** snímky len čítať v prehliadači, nič neukladať (ani snímky
  obrazovky), výrez len zo snímky, ktorú exportuje používateľ. Nový `tools/trebon_rucne.py`: zoznam snímok na stiahnutie
  `data/digiarchiv_na_stiahnutie.md` (`pridaj`), pomocná stránka **„Snímky z DigiArchivu na stiahnutie“** s odkazmi
  a postupom (`zoznam --otvor`), prevzatie exportov s premenovaním a denníkom `data/digiarchiv_stiahnute.md` (`prevezmi`,
  `--sleduj`, `stav` s denným limitom); sám nič nesťahuje. `kontrola.py` pri výrezoch zo SOA Třeboň rozlíši: čaká na
  snímku / stiahnutá bez výrezu / mimo zoznamu. Návod `reference/portaly.md` → SOA Třeboň (aj číslo „Snímek“ vs. adresa,
  zákaz automatického sťahovania, výrezy na rodinnom webe, koniec písomných rešerší od 24. 11. 2026); hláška brzdy
  `slusne.py` už neradí ukladať snímky obrazovky. Test `tests/trebon/test_trebon_rucne.py`.
- **Rutinná práca:** nový `tools/po_zmene.py` (po zmene dát jedným príkazom kontrola.py, kontrola_plus.py, vitalne.py
  a `npm run data && npm run build`; krátky súhrn, celý výstup do `pracovni/po_zmene.log`, kód 1 pri chybe; `--bez-webu`)
  a `tools/vyrez_davka.py` (výrezy a rámčeky zo zoznamu JSON, aj zápis cez viac snímok pod seba, jedna kontrolná montáž;
  najprv overí celý zoznam). SKILL.md – krok 5 a 7, Fáza 4, pomocník na výrezy (pripraví zoznam, hlavný model skontroluje
  montáž). Test `tests/rutina/test_rutina.py`.
- **`zapis.py`:** `--davka` (veľa položiek naraz; keď je jedna chybná, nezapíše nič), `farnosti` (data/farnosti.json,
  položka podľa obce a obdobia), `smaz <soubor> <klíč>` a `smaz zapis <klíč>` (omylom založený zápis zo zaznamy, prepisy
  a zvyrazneni naraz; odmietne, kým ho cituje osoba, bočný príbuzný alebo hypotéza, a zväzok, kým ho používa zápis;
  `--i-s-odkazy`), `dennik-oprava <číslo> <starý> <nový>` (oprava jedného riadku denníka bez `sed -i`). Súbor sa mení
  len v dotknutej položke. Test `tests/zapis/test_zapis.py`.
- **GEDCOM:** `ged_export.py` – `--url` (zápis z matriky = zdroj s odkazom na snímku: `PAGE` je adresa, názov zdroja
  „zápis — adresa“), `--ciste` (bez poznámok, udalosti len s dátumom a miestom, bez bočných príbuzných s neistým
  vzťahom), alternatívne mená (`cz`, `varianty` → `NAME`/`TYPE aka`; „starší/ml.“ do `NSFX`), poznámka po oddieloch,
  bočných príbuzných z `SIDE` zaradí do rodín (dieťa, súrodenec) a nový zoznam `RODINY` v `osoby.py` (`id`/`sex` pri `SIDE`,
  rozvod, miesto sobáša); ochrana žijúcich platí aj tam. Nový `tools/ged_potomci.py` (osoba a jej potomkovia z hotového
  `.ged`), `kontrola.py` overí `RODINY`. Test `tests/gedcom/test_ck_gedcom.py`.
- **Drobnosti:** Cloudflare brána prijíma tiež zoznam odpovedí (staršie šablóny s jednou odpoveďou fungujú ďalej);
  `aron_search.py` upozorní, že index môže obsahovať zrušené zväzky (overiť `aron_img.py … info`); šablóna `.gitignore`
  s `export/` (osobné exporty); SKILL.md radí ukladať do gitu konkrétne súbory, nie `git add -A`; `reference/web.md` –
  kontrola nasadeného webu na akomkoľvek hostingu (`npm run overit -- --url …`) a náhľad z iného počítača
  (zakomentovaný `allowedHosts` v `astro.config.mjs`).
- **Web:** stránka osoby – hore len narodenie, sobáše a úmrtie (nový `tools/vitalne.py`, ručná oprava `hore=[…]`), krátky
  `souhrn` pre rodinu, ostatné fakty v rozbaľovacích „Podrobnostech ze zápisů“, `cz` a `varianty` pod menom, poznámka aj
  ako oddiely s nadpismi; texty na webe bez pracovných stôp (nový `tools/cisty_text.py`: čteno mnou, deník #…, OPRAVA …,
  čísla osôb, žargón prob/doc); popis rodu vo viacerých odsekoch; v tabuľke rodu hlavné údaje. Rodinná otázka môže mať
  **viac prijatých odpovedí** (zoznam). **Oprava k nasadeniu cez FTP:** export teraz vyrába `web/public/.htaccess`
  (šablóna `web/htaccess.sablona`) – bez neho `nasadit-ftp` web odmietol. Návod `reference/web.md` → Stránka osoby,
  `reference/data.md` (souhrn, cz, varianty, hore, note s oddielmi). Test `tests/web/test_ck_web.py`.
- **Organizácia práce:** nová šablóna `data/plan.md` – jediný plán odložených a navrhnutých úloh (časti podľa druhu
  úlohy, hotové do časti 8); `STAV.md` – oddiel Pravidla ako jediné miesto trvalých pokynov používateľa, krátke
  „Rozpracováno“ (staršie do `STAV_archiv.md`), v prehľade súborov nové súbory evidencie a SOA Třeboň. SKILL.md → Fáze 2 →
  Organizácia práce: samostatný (nočný) beh bez otázok, priebežný záznam `priebeh.md` a pokračovanie po páde, limit
  používania, formát návrhov Tvrdenie – Doklad – Úsudok – Stav.
- **Návody:** praktické postrehy z dlhodobého pátrania. `reference/portaly.md`: nové sekcie Uhorsko a Slovensko (MNL súpisy,
  Hungaricana, kataster, Slovakiana), matriky-index a FONTES; bloky Doplnky pre SOA Třeboň, eBadatelna, ZA Opava, MZA,
  FamilySearch (Image Index, JSON API, registre) a všeobecné tipy pre prehliadač. `reference/matriky.md`: pasce čítania
  písma a hľadania; `reference/metodika.md`: neúplné indexy a odkaz na zdroje pre Uhorsko.

## 0.11.1 – 25. 11. 2026

Opravná verze: drobné opravy nástrojů a nový pomocník pro skok na folio v knize.

**Nové**
- `folio.py` – ze 2–3 dvojic snímek=folio, které už v knize znáš, odhadne snímek pro hledané folio nebo stranu
  (`--pagina`); zvládne i knihy, kde se posun mezi foliem a snímkem mění oddíl od oddílu (knihy po vsích, vlepené listy).

**Opravy**
- `vyrez.py` odmítne vstup, který je zároveň jeho výstupem (`zdroje/<klíč>.jpg`) – dřív ho přepsal výřezem a další
  oprava ořezávala už oříznutý obrázek.
- `mista.py` při chybě geokodéru (HTTP 5xx, 629, výpadek sítě) jednou počká a zkusí to znovu; když to nepomůže, uloží
  místa dohledaná do té doby a skončí jednou srozumitelnou větou místo výpisu chyby. Malou osadu, kterou OpenStreetMap
  nenajde, přidá `mista.py pridej "Název" --souradnice 49.6512,15.2031`.

**Návody**
- Upřesňující úpravy v `portaly.md` a `matriky.md`.

## 0.11.0 – 24. 11. 2026

Hlavní změny: **export rodokmenu do GEDCOM** (i do vlastního stromu na MyHeritage) a nový postup pro **ZA Opava
a AHMP Praha**, které nástroje ani Playwright nepouštějí – čtení v Claude in Chrome, celý snímek z mezipaměti
prohlížeče.

**Nové**
- Export do GEDCOM 5.5.1 (`tools/ged_export.py`) – osoby, zápisy s citacemi a výřezy, svazky, místa i dokumenty;
  ZIP s obrázky, nebo rozbalená složka pro Family Tree Builder (cesta do MyHeritage i s obrázky). Žijící a nedávno
  zemřelí jsou jen „Žijící / Chráněná osoba“, pokud uživatel výslovně nechce jinak. Claude export nabídne sám,
  když zmíníte MyHeritage, Ancestry, Geni nebo test DNA (#246, #33; díky Tomáši Krausovi).
- Sloučení s vlastním stromem na MyHeritage: osoby si pamatují ID z importovaného stromu a `ged_export.py --rozdil`
  vyveze jen nové předky a místa napojení, s přehledem ke kontrole před importem do Family Tree Builderu (#247).
- `cache.py z-chromu` složí celý snímek ZA Opava nebo AHMP z dlaždic, které si prohlížeč snímků sám načetl do
  mezipaměti Chromu – archiv nedostane žádný dotaz navíc.

**Opravy**
- Brzda už nezastaví Českou digitální knihovnu (`api.ceskadigitalniknihovna.cz`) kvůli 403 u neveřejného díla.
- `ahmp_scan.py` a `ahmp_search.sh` po sobě mažou dočasné složky – v `/tmp` jich dřív zůstávaly tisíce (#220).
- `napady.py` už nebere datum zdroje v závorce za datum události („dožil se 131 let“).
- Hlídač sítě pozná i `python3.11` a podobné.
- `policie_prihlasky.py` najde i karty s příponou `.JPG`.

**Návody**
- **ZA Opava:** jen v Claude in Chrome (Playwright od listopadu ochrana proti robotům nepustí). Čtení ze snímku
  obrazovky přiblíženého zápisu, celý snímek volitelně z mezipaměti prohlížeče. Tlačítko „Uložit obrázek“
  v badatelně nefunguje (chyba na straně archivu).
- **AHMP Praha:** starý katalog katalog.ahmp.cz archiv 30. 11. 2026 ukončuje – do té doby fungují nástroje, pak nový
  Archivní katalog digi.ahmp.cz jen v Claude in Chrome (stejný postup jako ZA Opava).

## 0.10.2 – 16. 11. 2026

Opravná verze: bezpečnější založení a aktualizace projektu, správný požadavek na Node a pravidla, aby chybné „není
tam“ od pomocníka neschovalo předka.

**Opravy**
- Založení a aktualizace projektu už nemůžou zapsat mimo projekt, když je `.claude/` nebo `.skill_verze` symbolický
  odkaz jinam (#193). Komentář v hlídači sítě, který skener Hermes Agent mylně bral jako nebezpečný kód, je
  přeformulovaný.
- Web potřebuje Node 22.12 nebo novější (Astro 7) – návod chtěl jen Node 20 a s ním web nešel sestavit. `npm run data`
  teď starší Node hned srozumitelně ohlásí.
- `kontrola.py` upozorní na hypotézu (`HYPOTEZY`) zapsanou jinak než `dict(…)` – export webu na ní padal.
- Brzda už nezastaví celý Kramerius na hodiny kvůli HTTP 403 u neveřejného díla (OCR, stránky, obrázky) – to není
  blokace, dílo jen není volně dostupné.

**Návody**
- Záporný výsledek pomocníka („prošel jsem snímky 20–60, není tam“) Claude přijme jen s dokladem – první a poslední
  jméno a data z každého snímku, čtené ve zvětšení – a v deníku rozliší úsek prošlý s dokladem a jen orientačně.
  Chybné „není“ dřív mohlo předka schovat natrvalo.

## 0.10.1 – 13. 11. 2026

Hlavní změna: **ZA Opava a SOA Praha omezily automatizovaný přístup.** ZA Opava od listopadu nepouští nástroje ani
k obrázkům a na úvodní stránce upozorňuje na limity provozu. SOA Praha oznámila „automatizovaná bezpečnostní opatření
a limity“ v eBadatelně. Obě badatelny dál fungují v prohlížeči tempem člověka – ověřil jsem to 13. 11. – a návody
podle toho upravil. U Opavy je nově doporučený prohlížeč Playwright, protože jen v něm jde uložit celý snímek.

**Nové**
- ZA Opava: celý snímek přes Playwright. Prohlížeč snímků stránku sám přiblíží a projde, úryvek z dlaždic, které
  přitom načetl, složí celý snímek – archiv nedostane žádný dotaz navíc a snímek se dál čte z disku. Uloží se do
  sdílené mezipaměti, takže se stejný snímek podruhé neotvírá (#191).
- `zapis.py --prepsat` nahradí položku celou, i když náhrada některá pole nemá.

**Opravy**
- ZA Opava: `soal_zoomify.py` pro Opavu skončí srozumitelnou hláškou s náhradním postupem a brzda skripty na archiv
  zastaví – dřív končil výpisem chyby na HTTP 404 a návod ho pořád doporučoval (#191). Pro SOA Litoměřice nástroj
  funguje dál.
- Lokální web: `npm run nahled` už nehlásí „Another astro preview server is already running“, když běží náhled, který
  pustil Claude (#186).
- `zapis.py` už tiše nepřepíše existující položku kratší verzí – když by se ztratila pole (třeba podrobný seznam obcí
  svazku), nic nezmění a vypíše je.
- `kontrola.py` nově upozorní na překlad uložený pod jiným klíčem než `cs` (na webu se nezobrazil), na rodinný
  dokument bez výřezu (na webu chyběl) a na chybně zapsanou položku `ISSUES`, na které spadl export webu.
- `napady.py` nebere „† před 6/1919“ jako úmrtí v roce 1919 – už nevymýšlí španělskou chřipku ani dlouhověkost.
- `ramecek.py` bez výřezu nespadne a nic nezapíše; `anno_snap.py` srozumitelně ohlásí, že dotaz v čísle novin nemá shodu.
- Kontrola nové verze najde skill nainstalovaný k účtu v aplikaci Claude desktop i z kopie v projektu.

**Návody**
- SOA Praha: co dělat, když eBadatelna omezí i prohlížeč – skončit a čtení předat uživateli (#190).
- ZA Opava: denní limit asi 50 snímků (po prvním odmítnutí ten den skončit), „Server Exception“ hned po CAPTCHA
  limit není, žádné `fetch` na stránce. Matriky ZA Opava a pozemkové knihy Opavy a Olomouce jsou i na FamilySearch
  v plném rozlišení – jak svazky spárovat a proč nikdy nepočítat s odhadnutým posunem snímků.

## 0.10.0 – 10. 11. 2026

Hlavní novinka: **přepracované návody.** SKILL.md, který Claude čte v každém sezení, je o třetinu kratší – podrobnosti
k instalaci a importu stromu jsou v samostatných návodech, které čte, až je potřebuje. Anglickou metodickou příručku
nahradila česká `metodika.md`: spojování záznamů, ztotožnění osob, co dělat, když se hledání zasekne, a prameny
na Slovensku, v Rakousku, Polsku, Německu a Maďarsku. Pravidla, na kterých stojí kvalita, zůstala beze změny.

**Nové**
- Dva rodokmeny na jednom účtu Cloudflare: název webu jde nastavit v `web.json` (`cloudflare.web`, výchozí zůstává
  „rodokmen“). Nasazení nově nepřepíše web jiného projektu – když na účtu web stejného jména už je, zastaví se a poradí.
- Úvodní stránka webu na mobilu ukazuje jen vějíř (dřív vějíř i rodokmen pod sebou).
- Vějíř: přibližování kolečkem je úměrné posunu, takže na touchpadu notebooku už neskáče (#165).
- `zapis.py odkaz` přidá k osobě v `osoby.py` odkaz na zápis bez rizika rozbitých uvozovek.
- Staré mapy z archivu ČÚZK: návod na ostrý výřez vsi z indikační skici ve vysokém rozlišení.

**Opravy**
- Windows: zápis dat přes vstup (`zapis.py … -`) už tiše nerozbíjí češtinu; nasazení na Cloudflare funguje i ze složky
  s mezerou v cestě a kontrola soukromí webu na Netlify konečně proběhne. Prosím o zpětnou vazbu, na Windows jsem to
  zkoušel jen nepřímo.
- Brzda proti zablokování archivem chytí i adresu bez `https://`, víc adres nebo rozsah `[1-200]` v jednom `curl`
  a vlastní výpis stavového kódu – dřív tudy mohly odejít dávky dotazů a odmítnutí archivu nezastavilo další.
- ZA Opava: snímky se stahují pomaleji a při odmítnutí se nástroj zastaví místo opakování – po několika snímcích
  rychle za sebou archiv blokoval.
- Hlídač sítě nezamítá nevinné příkazy (text v uvozovkách v commitu nebo poznámce, `grep` vedle Pythonu).
- Export webu nespadne na zástupné osobě bez jména, na opakovaném předkovi odkazujícím na neznámou osobu, na dokumentu
  bez popisu ani na číselné odpovědi na přihlašovací otázku; dva rody stejného jména se na webu objeví oba.
- Import rodinného stromu (GEDCOM) zvládne soubory v UTF-16 a sdílené poznámky a nezasekne se na chybě ve stromu.
- `mista.py pridej` s novým dotazem obec znovu vyhledá – oprava stejnojmenné obce na mapě (#167).
- Matricula: prošlý odkaz už neuloží chybovou stránku jako snímek.
- Soubory dat s neviditelnou značkou BOM z Windows (Poznámkový blok, PowerShell) už nástroje neshodí.
- Nástroje na `--help` a bez argumentů vypíšou nápovědu místo pádu (#157).

**Návody**
- Matriční úřad: zápis starší 100 / 75 / 30 let vydá komukoli i ze svazku, který je ještě na úřadě; mladší jen rodina
  (§ 25b zákona o matrikách). Na Slovensku platí jiná pravidla (#150).
- Pozemkové knihy jsou online i u SOA Třeboň a ZA Opava; doplněný slovníček latinských a německých výrazů.
- Starší projekt se zapnutým hlídačem sítě se o nové verzi dozví i tehdy, když hlídač kontrolu zamítne.

Děkuji všem za podrobné poznámky z praxe a za hotové návrhy oprav.

## 0.9.2 – 7. 11. 2026

**Opravy**
- Kontrola nové verze z 0.9.1 u některých lidí neproběhla: hlídač sítě ji zablokoval (teď pustí skript, který se ptá
  jen GitHubu) a kopie nástroje v projektu nenašla nainstalovaný skill (teď ho najde, a když ne, netvrdí „aktuální“).
  U ručně nakopírovaného skillu radí stáhnout novou verzi z GitHubu místo příkazů pro plugin (#136).
- Windows: hlídač sítě se po aktualizaci projektu nemusel spustit – v nastavení byl jen příkaz `python`, který
  v prostředí Claude Code může vést na nefunkční zástupce z Microsoft Store. Teď je tam vždy plná cesta k Pythonu.
- `npm install` ve `web/` už nehlásí závažnou zranitelnost (knihovna `undici`, používá ji jen sestavení webu).

**Návody**
- MZA Brno: snímky přes Playwright, ne vestavěný prohlížeč Claude desktop (dostává 403 i po pauze). Bílý snímek
  s chybou 403 je blokace, ne pomalé načítání – Claude přestane a řekne to (#147).

Děkuji všem za rychlá hlášení e-mailem i na GitHubu.

## 0.9.1 – 6. 11. 2026

**Nové**
- Kontrola nové verze i proti GitHubu: Claude na začátku konverzace zjistí, jestli nevyšla novější verze, než je
  nainstalovaná (nejvýš jednou denně), a poradí, jak skill aktualizovat. Dřív to poznal, jen když se kopie skillu
  aktualizovala sama, a to se u některých instalací děje se zpožděním hodin až dnů (#98).

**Opravy**
- Aktualizace projektu odmítne starší kopii skillu, než ze které projekt vznikl – projekt se tak nevrátí ke staré verzi.

## 0.9.0 – 6. 11. 2026

Hlavní novinka: **rodinný web se nově zveřejňuje na Cloudflare.** Nasazování i přenos jsou zdarma bez limitu,
takže web jde aktualizovat kdykoli (bezplatný Netlify vystačí jen na zhruba 20 nasazení měsíčně).

**Nové**
- **Zveřejnění na Cloudflare (výchozí).** Uživatel si jen založí účet a v prohlížeči klikne na „Allow“, zbytek
  udělá Claude: navrhne adresu podle rodu (`https://rodokmen.novakovi.workers.dev`), předem ověří, že je volná,
  a web nasadí příkazem `npm run nasadit-cloudflare`. Rodinná otázka chrání stránky i fotky, kontrola po nasazení
  počká, až se nová adresa rozšíří, a ověří, že web bez přihlášení ukáže otázku (#50, #67).
- Kdo má web na Netlify, nic měnit nemusí – `npm run nasadit` funguje dál. Claude teď ale po zveřejnění nenasazuje
  po každém kole, jen na pokyn nebo jednou na konci sezení, a hlášku „Forbidden“ vysvětlí jako vyčerpané kredity (#54).

**Opravy**
- Vlastní server (Docker, CapRover): nginx kvůli přihlašovací otázce vůbec nenastartoval (chyba 502), u otevřeného
  webu padal na dvojí `default`. Image je nově `nginx:stable-alpine` (#56, #61).
- Odpověď na přihlašovací otázku jen z azbuky nebo symbolů: nasazení teď řekne proč, místo „není odpověď“.
- Hlavička `SKILL.md` je platný YAML – hlásil ji jako chybnou GitHub i GitHub Copilot (#131).
- Indikační skici stabilního katastru: v budově je červeně číslo popisné a černě číslo stavební parcely, ne
  naopak (#132).

**Návody**
- Vlastní server: úklid starého image po přestavbě, příprava webu bez Node.js, přihlášení jen přes https,
  za reverse proxy subdoména místo podadresáře.

Děkuji všem, kdo poslali poznámky a opravy – hlavně za zkušenosti s Cloudflare a Dockerem.

## 0.8.2 – 5. 11. 2026

**Opravy**
- SOA Plzeň (Porta fontium): nástroje se ptají nejvýš jednou za 10 sekund, jak archiv žádá ve svém robots.txt.
  Stahování je pomalejší, hlavně mapa knihy (#129).

## 0.8.1 – 5. 11. 2026

V dnešním vydání jsem se zaměřil na nejčastěji hlášené problémy a vylepšení.

**Nové**
- Porta fontium: `portafontium.py obec "<obec>"` vypíše všechny knihy obce seskupené podle fary a seřazené podle let.
  Je z toho vidět i přechod obce mezi farami a stejnojmenné obce jiných far.
- FamilySearch: snímek z přihlášeného prohlížeče (Playwright) jde uložit do mezipaměti a do projektu v plném
  rozlišení (`cache.py uloz`) a dál normálně vyříznout. Nový postup pro **Slovensko**: najít faru v katalogu,
  zjistit, do kdy jsou knihy natočené (často jen do 1895), a jak pracovat s neúplným indexem.
- Vybledlé snímky: `vyrez.py` a `overit.py` mají přepínač `--kontrast`. Bledá stránka se už nemá prohlásit za prázdnou.
- Vojáci 1. světové války: `anno.py --ztraty` hledá jen v rakouských seznamech ztrát (pluk, domovská obec, ročník,
  raněn/zajat/padl).
- Netlify: po `npm run nasadit` se web sám otevře bez přihlášení a pozná, jestli ho místo rodinné otázky chrání
  přihlášení k Netlify (ochrana týmu u nových webů). Vypíše, jak ji vypnout. Ručně `npm run overit`.

**Opravy**
- Brzda se zastaví i tehdy, když archiv přijme spojení, ale neodpovídá (noční výpadky). Dřív každé volání čekalo
  přes dvě minuty.
- `anno.py`: filtr podle listu (`ANNO_TITLE`) vracel vždy 0 výsledků.

**Návody**
- ZA Opava: detail svazku neotvírat přímou adresou (ukáže jiný svazek), raději trvalým odkazem `permalink?xid`.
  Vestavěný prohlížeč aplikace Claude archiv odmítne, okno aspoň 1400×900, CAPTCHA řeší uživatel.
- SOA Litoměřice: hledání přes pole Místo, vyzkoušený úryvek pro adresy snímků, jak poznat blokaci.
- MZA: sčítací operáty 1857–1921 (jen v prohlížeči). Nástroj na stahování snímků z MZA nebude, archiv to zakázal.
- Claude in Chrome: výstup JavaScriptu s adresou rozšíření zablokuje – jak to obejít.
- Svazky „dosud uložené na matričním úřadě“, knihy řazené po vsích (neúplný popis, samostatné knihy vsí, pasti
  rejstříků) a posun mezi číslem v rejstříku a snímkem.
- Mapy stabilního katastru: jak se dostat k indikační skice a jak ji číst.
- Výpadky archivů: co dělat, když archiv večer nebo v noci neodpovídá.

Děkuji všem, kdo poslali zkušenosti e-mailem.

## 0.8.0 – 4. 11. 2026

Bezpečná aktualizace projektu (vlastní úpravy zůstanou), rychlé stahování z ARONu a přesnější kontrola dat.

**Nové**
- Aktualizace projektu už nepřepisuje vlastní úpravy webu a nástrojů. Projekt si pamatuje šablonu, ze které vznikl,
  a při aktualizaci každý soubor buď přepíše (neupravený), nechá (šablona se nezměnila), nebo sloučí obě změny.
  Kde to nejde, nechá soubor beze změny a Claude s vámi projde, co je nového a co je vaše úprava. Projekt ze starší
  verze se při první aktualizaci přepíše jako dřív, ale původní soubory (nově i `tools/`) zůstanou v záloze
  v `pracovni/` (#79, PR #88).
- ARON: snímek se stahuje celý jedním požadavkem (jako tlačítko „stáhnout“) místo desítek dlaždic. Stránka, která
  trvala minuty, je tu za sekundu, v plném rozlišení přesně původní sken. Zmenšení a výřez se dělají z disku a další
  výřezy téže stránky už archiv nezatěžují.
- `kontrola.py` hlásí sňatek, který nejmenuje partnera z rodokmenu (druhý sňatek vdovce u první ženy), a číslo domu,
  které žádný citovaný zápis nedokládá (#80, PR #86). U předků bez obce na mapě ukáže slova, která vypadají jako obec
  (#81).

**Opravy**
- `mista.py` hledá jen sídla – už nenajde bar nebo kadeřnictví stejného jména – a varuje, když je nové místo přes
  50 km od ostatních (stejnojmenná obec jinde) (#81, PR #85).
- Mezipaměť obrázků ukládá jen celé obrázky: přerušené stažení se neuloží a zkrácený snímek se stáhne znovu.
- Aktualizace projektu neslučuje `package-lock.json`, vezme nový.

**Návody**
- SOA Třeboň: nástroj `trebon.py` je na žádost archivu odstraněn (licence DigiArchivu nepovoluje stahování
  snímků skripty, #91). Matriky se čtou v prohlížeči jako dosud.

Aktualizaci projektu napsal pavelzbornik (PR #88), stejně jako opravu `mista.py` (PR #85) a nové kontroly
(PR #86). Děkuji i všem, kdo poslali zkušenosti e-mailem.

## 0.7.0 – 3. 11. 2026

Sdílená mezipaměť obrázků: každý snímek se z archivu stáhne jen jednou. A kontrola, která nenechá prázdné rody a mapu.

**Nové**
- Mezipaměť obrázků pro všechny projekty na počítači (`~/.cache/rodokmen_snimky`, nejvýš 5 GB, staré se mažou
  samy). Snímek nebo dlaždici, kterou už nějaký nástroj stáhl, vezme příště z disku bez dotazu na archiv. Porta
  fontium dělá výřezy a náhledy z uloženého snímku. Kolik se ušetřilo, ukáže `cache.py stav` (#71, PR #60).
- eBadatelna (SOA Praha): snímek načtený v prohlížeči se uloží do mezipaměti a dál se čte z disku. Při návratu
  ke snímku (rejstřík, opakované čtení) už archiv nedostane žádný dotaz. `cache.py uloz … --nahled x.jpg` uloží
  snímek a rovnou udělá náhled 1600 px.
- `kontrola.py` hlásí známé pradědečky a prababičky (8–15) bez rodu v `LINES` a doložené předky, jejichž obec
  chybí na mapě. Upozornění, že je čas napsat příběh rodu, přijde i bez vyplněných rodů.

**Opravy**
- Hlídač sítě už nezamítá heredoc, který jen obsahuje text „import http.client“ v řetězci.
- `aron_img.py` si vytvoří výstupní složku sám.

**Návody**
- MZA: listovat v otevřené stránce (návrat je z mezipaměti prohlížeče), stránku neobnovovat. SOA Třeboň stahuje
  při každém zobrazení snímku všechno znovu – přečíst všechny potřebné zápisy najednou.
- Fáze 2: rod do `LINES` hned, jak je znám pradědeček nebo prababička, a každou novou obec do mapy.
- `matriky.md`: náboženství dětí ze smíšených manželství, jiné křestní jméno než v dospělosti, jméno opravené
  v zápisu, ale původní v rejstříku.

Mezipaměť navrhl MarekLu (#71) a první verzi napsal AdamFiser (PR #60). Děkuji i všem, kdo poslali zkušenosti
e-mailem.

## 0.6.4 – 3. 11. 2026

SOA Praha jen přes prohlížeč, orientace v knihách řazených po vsích, opravy nástrojů.

**Nové**
- SOA Praha (eBadatelna) od 2. 11. nástroj rodokmen zakazuje (robots.txt, HTTP 403). Skill proto čte středočeské
  matriky a archiválie jen v prohlížeči eBadatelny: výřez zápisu vykreslí ze snímku, který prohlížeč už načetl,
  a uloží snímek obrazovky. `ebadatelna.py` je zatím vypnutý (kromě odkazů) a brzda skripty na soapraha.cz
  zastaví (#72).
- Nástroj `mapa_knihy.py` pro knihy řazené po vsích: horní pruhy každého N-tého snímku pod sebou (stavba knihy
  na jednom obrázku) nebo sloupec se jmény z několika snímků vedle sebe. ARON, Porta fontium, AHMP, nebo
  z uložených snímků obrazovky (#12).
- Brzda: `slusne.py zastav <web>` – když archiv odmítne prohlížeč, stopka platí i pro skripty a pomocníky.

**Opravy**
- Policejní přihlášky: když portál přiškrtí přístup, umí vrátit kartu úplně jiné osoby. Nástroj teď ověří,
  že karta patří k hledání, jinak skončí chybou a nic neuloží. Brzda pro digi.nacr.cz 1 dotaz za 4 s.
- Vějíř: předek, který je v rodokmenu dvakrát, má na obou místech celou větev předků (#31). Velký plakát
  na pomalejším počítači už nehlásí falešnou chybu.
- Import GEDCOM z MyHeritage: český znak rozdělený na konci řádku se už nerozbije.
- `aron_img.py`: méně souběžných stahování (na macOS padal překlad adres), srozumitelné hlášky u svazku bez
  snímků, neexistujícího svazku a výpadku certifikátu ARONu; bez argumentů vypíše nápovědu (stejně
  `kramerius.py`).
- `kontrola.py`: žádné falešné poplachy u „nejsou dluhy“ a u data dovětku.
- `overit.py` si vytvoří výstupní složku sám.

**Návody**
- Čtení v prohlížeči: tempo 5–10 s mezi stránkami, jeden prohlížeč na archiv, při 403/429/503 hned skončit;
  když nejde ani prohlížeč, pošle snímky obrazovky uživatel.
- `matriky.md`: knihy řazené po vsích – nejdřív popis knihy a rejstřík, mapa knihy, montáž sloupců, pasti.
- MZA: doména actapublica.eu archivu nepatří.

Blokaci eBadatelny nahlásil george190321 (#72), chybu vějíře michalspondr (#31). Děkuji i všem, kdo poslali
zkušenosti e-mailem.

## 0.6.3 – 3. 11. 2026

Opravy po hlášeních z praxe.

**Opravy**
- Brzda: `slusne.py curl` se bez `-A` představí stejně jako nástroje. Porta fontium výchozí „curl“ odmítá (403)
  a brzda to brala jako zablokování archivu.
- SOA Litoměřice změnil koncem října cesty k obrázkům – `soal_zoomify.py` je potřeba dávat celou adresu
  obrázku (návod upraven).

**Návody**
- Příprava (Fáze 0): na macOS ověřit https – Python z python.org po instalaci nemá certifikáty.
- Prohlížeč pro Clauda: jak nainstalovat doplněk Playwright (README a příprava).
- Archivní mapy ČÚZK na nové adrese ags.cuzk.gov.cz/archiv.

Děkuji všem, kdo poslali hlášení e-mailem.

## 0.6.2 – 2. 11. 2026

SOA Třeboň jen přes prohlížeč.

**Nové**
- SOA Třeboň od 2. 11. odmítá stahovací nástroje (`trebon.py` dostává HTTP 403). Skill proto čte jihočeské
  matriky jen v prohlížeči archivu: přiblíží zápis a uloží snímek obrazovky, výřez pak jako u jiných archivů.
  `trebon.py` je zatím vypnutý a brzda skripty na digi.ceskearchivy.cz zastaví.

**Návody**
- `portaly.md`: SOA Třeboň a MZA Brno – vyzkoušené úryvky pro přiblížení zápisu v prohlížeči archivu,
  u Třeboně i trvalý odkaz přímo na zápis.

Kdo pracoval s `trebon.py`: Claude teď místo něj otevře prohlížeč (Playwright). Bez prohlížeče pošlete
snímky obrazovky sami. Děkuji všem, kdo na blokaci upozornili e-mailem.

## 0.6.1 – 2. 11. 2026

MZA Brno jen přes prohlížeč, opravy brzdy a hlídače na Windows.

**Nové**
- MZA Brno (Acta Publica) od 2. 11. blokuje stahovací skripty. Skill proto čte snímky jen v jejich prohlížeči:
  přiblíží zápis a uloží snímek obrazovky (Playwright), výřez pak jako u jiných archivů. Bez prohlížeče pošle
  snímky obrazovky uživatel sám. Skriptem jde jen hledání knih, ostatní adresy MZA brzda zastaví (#64).
- Brzda: když archiv odmítne podruhé za 24 hodin, stopka trvá 2 hodiny, potřetí 8 hodin (#53).
- Brzda hlídá i `curl`, `python` a `bash` spuštěné z Pythonu (#53).

**Opravy**
- Windows: hlídač sítě bez Git for Windows zamítal každý příkaz. Nově se spouští bez shellu, takže funguje
  v Git Bashi i v PowerShellu, i v projektu sdíleném přes OneDrive.
- Windows: brzda nepoznala u `curl` odmítnutí archivu (429/503) a po zablokování poslala další dotaz;
  `slusne.py bash` spuštěný z PowerShellu nebrzdil `curl` uvnitř skriptu (#53).
- Windows se Smart App Control: když `curl` z Gitu nejde spustit, brzda použije systémový `curl.exe`.
- Hlášky brzdy a hlídače na Windows bez rozsypané češtiny.
- Hlídač pozná i `import json, urllib.request`, `python -c "…"`, `bash -c "curl …"` a nástroj Monitor.

**Návody**
- `portaly.md`: MZA – postup v prohlížeči a tipy, jak listovat méně (části matriky, rejstříky, strana → snímek).
- `portaly.md`: židovské matriky Národního archivu ve VadeMeCum místo badatelna.eu (#54).
- README: jak aktualizovat skill (#58).

Kdo má na Windows zapnutý hlídač a Claude mu zamítá každý příkaz: nechte Claude aktualizovat projekt
(nabídne to sám), nebo hlídač vypněte příkazem `novy_projekt.py <projekt> --bez-hlidace`.

Opravy pro Windows a testy připravil svamberk (#53), blokaci MZA nahlásil HonzinaThor (#64).
Děkuji i všem, kdo e-mailem poslali zkušenosti z Windows a nápady k MZA.

## 0.6.0 – 2. 11. 2026

Brzda proti zablokování archivem.

**Nové**
- Brzda `tools/slusne.py`: společný limit dotazů pro každý archiv a všechny procesy na počítači
  (stránky 1 za 2 s, obrázky 10 za s). Když archiv dá najevo, že ho zatěžujeme, stahování se na 30 minut
  zastaví. Nástroje ji mají samy, vlastní skripty a `curl` se spouštějí přes ni (#45).
- Volitelný hlídač sítě (`novy_projekt.py --hlidac`): zamítne příkazy, které by šly na archiv mimo brzdu.
- Projekt má v `.claude/settings.json` zakázané přímé `curl` a `wget`.

**Opravy**
- Úvodní stránka webu s prázdným úvodem už nevypíše „0“.
- `kontrola.py`: žádné falešné poplachy u obce Petrovice nebo kontaktu „Petrovi“, zápisy z hypotéz
  se počítají jako citované, chybějící přihlašovací otázku hlídá až nasazení.
- Legenda vějíře neusekne popis rodu na „čp.“, „roz.“ a podobně.
- `novy_projekt.py --help` už nezaloží složku „--help“.

**Návody**
- SKILL.md: „Šetrně k archivům“ – síť jen přes brzdu, i u pomocníků, na jeden archiv nejvýš jeden pomocník.

Brzdu navrhl MarekLu (#45). Děkuji i všem, kdo poslali vlastní vyzkoušená řešení a zkušenosti s blokacemi.

## 0.5.0 – 24. 10. 2026

Zpětná vazba uživatelů (přes čtyřicet podnětů od šesti lidí).

**Nové**
- `zapis.py` – změní jednu položku dat a formát souboru nechá beze změny.
- `kontrola.py`: schválené citlivé zmínky (`citlive_schvaleno` ve `web.json`) a hranice 100 let.
- `mista.py` zkusí i sousední země.

**Opravy**
- Bezpečnost: otevřené přesměrování po přihlášení na webu.
- Konce řádků LF ve všech zápisech nástrojů.
- `soal_zoomify` bez `montage` (padal na ImageMagick 7.1.2), 4 vlákna, úklid dočasné složky.
- ImageMagick 6 (`convert`) mimo Windows.
- `vyrez` a `overit` odmítnou souřadnice v pixelech.
- `aron_search` při chybě opakuje dotaz.
- Mapa na webu přes celou šířku.

**Návody**
- ZA Opava (přepsáno), MZA Acta Publica, Geneteka API, rejstříky v Matricule.
- Druhopisy, roční výtahy, obce mezi farami, nejisté datum, chybějící nejmladší svazky.
- Přihlášení k Netlify v agentovi, oběti 2. světové války.

## 0.4.7 – 22. 10. 2026

**Opravy**
- Roky „– před 1888“ / „po 1921“ ve vějíři i na webu.
- `policie_prihlasky.py`: karta i pro pořadí nad 20.
- Konce řádků LF (`.gitattributes`, `novy_projekt` převede `.sh`).

**Návody**
- Příbuzenství doslova, datum sňatku ve křtu, špatný měsíc v oddacím zápisu, posun snímek–strana, Windows.

## 0.4.6 – 22. 10. 2026

**Opravy**
- UTF-8 výstup ve všech nástrojích (#11).
- Certifikát Porta fontium.
- `ged_import` čte Brother's Keeper (ANSI, česká data).
- `trebon`: hláška pro neznámá místa.

**Návody**
- winget, kontrola Pythonu, rejstřík místo chybějící matriky, pomocníci, Geneteka.

## 0.4.5 – 22. 10. 2026

**Opravy**
- `trebon.py`: místo bez diakritiky a mezer.
- `soal_zoomify` stahuje jen ze serverů archivů.
- `ramecek` ověří ImageMagick před zápisem.
- `.claude/launch.json` pro náhled webu v Claude desktop.

**Návody**
- Netlify Team protection, civilní matriky v Třeboni, posun stran v eBadatelně, víceznačné obce, heredoc ve Windows.

## 0.4.4 – 22. 10. 2026

**Opravy**
- Kontrola ImageMagicku před stahováním.
- `aron_search`: víc slov a řazení podle fary.
- Kontrola nefunkčních odkazů v textech webu.
- ZA Opava přes `soal_zoomify`.

**Návody**
- Rejstříky podle německého pravopisu.

## 0.4.3 – 21. 10. 2026

**Opravy**
- `overit.py` bere souřadnice jako zlomky.

**Návody**
- Rejstříky o pár stran vedle, evangelické a židovské matriky, údaje z cizích stromů ověřit jménem.

## 0.4.2 – 21. 10. 2026

**Nové**
- Claude sám nabídne aktualizaci projektu (verze skillu v `VERZE`, projekt si ji pamatuje v `.skill_verze`).
- Aktualizace projektu přepíše i změněné šablony webu (se zálohou do `pracovni/`); export odmítne starou šablonu přihlášení (#9).

**Opravy**
- `ftb_export`: vazby v rodinách jen na osoby, které jsou v exportu (#4).
- Porta fontium: odkaz spárovaný přímo se snímkem, kontrola výřezu, čekání po HTTP 429 a pauza mezi požadavky (#5).

## 0.4.1 – 21. 10. 2026

**Nové**
- Vedlejší nálezy se nezahazují (jedna věta v deníku).
- Hřbitovy jako doplňující otázka k úmrtí; formulace k hrobům bez návrhů na otevírání.
- FamilySearch: snímky filmů a limit 429.

**Bezpečnost** (podle externí analýzy)
- Nasazení bez přihlašovací otázky skončí chybou, v cookie jen otisk odpovědi.
- Escapování v mapě, v tooltipu mapy a v legendě vějíře.
- Cache ARON ve složce projektu, `novy_projekt` nepíše přes symlinky.

## 0.4.0 – 21. 10. 2026

**Nové**
- `portafontium.py` – matriky SOA Plzeň bez prohlížeče.
- `ebadatelna.py` – matriky a archiválie SOA Praha bez prohlížeče.
- `ftb_export.py` – záloha MyHeritage (`.ftb`) → GEDCOM a přehled přímé linie.
- Podpora Windows (Python bez `python3`, UTF-8, limit délky příkazu, Chrome/Edge).
- Bohatší ukázková rodina, licence MIT, upozornění v README, odkazy na genealogické společnosti, hlášení chyb přes issues.

**Opravy**
- `ged_import --osoby` escapuje jména (uvozovky ve jménu rozbily `osoby.py`).
- `vyrez.py` maže EXIF/GPS z fotek a otáčí je podle orientace.
- `fan_chart.py`: předek starší než 10. generace neshodí vějíř ani export webu.
- `ebadatelna.py`: stránkování u obcí s víc než 50 knihami; `portafontium.py`: název fary s diakritikou.

## 0.3.0 – 20. 10. 2026

- Oprava roků u neznámého narození.
- Policejní přihlášky, SOA Litoměřice.
- Pomocníci na modelu Sonnet, sporná čtení.

## 0.2.0 – 16. 10. 2026

Poučení z prvního ostrého projektu.

- Nové nástroje: `trebon.py`, `ahmp_*`, `matricula_*`, `anno*`, `kramerius.py`, `overit.py`, `ged_import.py`, `napady.py`.
- Metodika: začínat od nejmladšího zápisu, ověřování pomocníků, noviny u úředníků a vojáků.
- Zajímavosti průběžně a „Příběh rodu“ s konceptem ke schválení.
- `kontrola.py`: citlivé údaje z 20. století na webu.

## 0.1.0 – 16. 10. 2026

První verze: průvodce, nástroje, šablona webu a ukázka.
