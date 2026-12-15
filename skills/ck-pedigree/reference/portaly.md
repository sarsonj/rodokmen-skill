# Portály archívov a ako z nich dostať snímky

Matriky sú online v ôsmich štátnych archívoch – podľa toho, **kde predkovia žili** (dnešné kraje zhruba zodpovedajú):

| Archív | Oblasť | Portál s matrikami | Vyskúšané so skillom |
|---|---|---|---|
| SOA Zámrsk | východné Čechy (Hradecký a Pardubický kraj) | ARON – aron.vychodoceskearchivy.cz | **áno – hotové nástroje** |
| SOA Praha | stredné Čechy | eBadatelna – ebadatelna.soapraha.cz | **len v prehliadači** – archív nástroj od 2. 11. 2026 zakazuje (postup nižšie; aj urbáre a gruntovné knihy) |
| SOA Plzeň | západné Čechy | Porta fontium – portafontium.eu | **áno – nástroj `portafontium.py`** |
| SOA Třeboň | južné Čechy | digi.ceskearchivy.cz | **len čítať v prehliadači** – snímky sťahuje len používateľ (podmienky 11/2026, postup nižšie) |
| SOA Litoměřice | severné Čechy | Digitální badatelna – digi.soalitomerice.cz | **čiastočne – `soal_zoomify.py`** (knihu nájdi v prehliadači) |
| AHMP | hl. m. Praha | Archivní katalog digi.ahmp.cz/pragapublica (od 30. 11. 2026) | len v prehliadači (Claude in Chrome, postup ako ZA Opava); nástroje `ahmp_*` sú ukončené |
| MZA Brno | južná Morava, sčasti Vysočina | Acta Publica – www.mza.cz/actapublica | **len v prehliadači** – snímka obrazovky priblíženého zápisu (postup nižšie) |
| ZA Opava | severná Morava a Sliezsko, Olomoucko a Litovelsko | Digitální badatelna – digi.archives.cz/da/ | **len v prehliadači, Claude in Chrome** – snímka obrazovky priblíženého zápisu, celá snímka z medzipamäte prehliadača (postup nižšie; CAPTCHU rieši používateľ) |
| Národní archiv | židovské matriky (HBMa), súpisy; pražské policajné prihlášky 1850–1914 | HBMa: VadeMeCum NA – vademecum.nacr.cz (Digitální badatelna → Matriky židovských náboženských obcí; stará adresa badatelna.eu už nepatrí archívu); digi.nacr.cz/prihlasky2 | prihlášky **áno – `policie_prihlasky.py`** |

Adresy pri nevyskúšaných portáloch over pri prvom použití (portály sa menia). Pre pohraničie a mimo ČR pozri `metodika.md`
(Matricula pre Rakúsko/Nemecko, Geneteka pre Poľsko, FamilySearch pre Slovensko) a nižšie.

**Claude in Chrome – výstup JavaScriptu** (platí pre všetky portály):
- Výstup, ktorý obsahuje adresu s parametrami (`?`, `&`, `=`) alebo dlhý hex, rozšírenie zahodí ako
  „[BLOCKED: Cookie/query string data]“. Vracaj len cestu (`location.pathname`, `new URL(a.href).pathname`) a hodnoty
  parametrov zvlášť, prípadne znaky `?&=` nahraď medzerami; celú adresu poskladaj až v shelli.
- Výstup sa oreže asi na 1000 znakov (pri zoznamoch asi 30 riadkov) – dlhšie zoznamy vypisuj po častiach (`.slice(0, 25)`, …).
- Snímky obrazovky na ťažkých stránkach padajú na timeout; text čítaj cez `get_page_text` / `read_page` alebo
  `innerText`.

## ARON (SOA Zámrsk) – hotové nástroje
- **Hľadanie zväzkov:** `python3 -I tools/aron_search.py "Holice"` → riadky `apu_id | signatura, roky | druh, obce`.
  Popis obsahuje druh knihy (NAROZENÝCH / ODDANÝCH / ZEMŘELÝCH, index) a všetky obce farnosti.
- **Informácie o zväzku:** `python3 -I tools/aron_img.py <apu_id> info` → názov a počet snímok.
- **Stiahnutie snímky:** `python3 -I tools/aron_img.py <apu_id> <snímka> 1 pracovni/holice_n_57.jpg`
  (úroveň 1 = polovičné rozlíšenie – stačí na orientáciu; 0 = plné rozlíšenie – na čítanie a výrez).
  Len časť stránky v plnom rozlíšení: `… <snímka> 0 pracovni/detail.jpg 0.0,0.4,1.0,0.7`.
  Nástroj stiahne celý sken jednou požiadavkou (ako tlačidlo „stáhnout“ v ARONe) a zmenšenie aj výrez robí z disku;
  ďalšie výrezy tej istej stránky už na archív nejdú. Dlaždice (desiatky pomalých požiadaviek) len ako záloha.
- **Odkaz na snímku** (pole `odkaz` v `zaznamy.json`): `python3 -I tools/aron_img.py <apu_id> link <snímka>`.
- **Zväzok do dát:** `python3 -I tools/aron_img.py <apu_id> svazek` (kľúč = prvých 8 znakov apu_id → pole `svazek` v zápise).
- V ARON sú aj ďalšie fondy (sčítanie ľudu, niektoré gruntovné knihy, kroniky) – `aron_search.py "Obec" "název fondu"`.
- Rovnomenných obcí býva viac (Vinice u Hořic × Vinice u Velké Jesenice). Výsledky sú zoradené podľa farnosti;
  zúžiť sa dá viacerými slovami oddelenými čiarkou, ktoré musia byť v popise všetky: `aron_search.py "Vinice,Hořice"`
  (alebo hľadaj susednú obec či farskú obec).
- Pri starých farách hľadaj najprv **súhrnné indexy** (popis „index NAROZENÝCH…“ za mnoho rokov), často siahajú do 17. storočia.
- Obec sa nenašla? Skús názov **bez prívlastku** („Lhota“ namiesto „Horní Lhota“) a starý názov. Staršie matriky
  (pred ~1784) bývajú vo fare susedného mesta; indexy fary majú oddiely po dedinách
  („Copulati Gross Lhota“).
- Ber ohľad na server: sťahuj len to, čo čítaš; žiadne hromadné sťahovanie celých zväzkov.

## SOA Třeboň (digi.ceskearchivy.cz) – len v prehliadači
- **Od 2. 11. 2026 archív nástroj odmieta** (HTTP 403 podľa User-Agenta „rodokmen“), `trebon.py` je odstránený a brzda
  skripty na digi.ceskearchivy.cz zastaví. Neobchádzaj to (iný User-Agent, vlastný skript). Matriky čítaj v prehliadači
  (najlepšie Playwright). Tempo 5–10 s medzi stránkami (SKILL.md, Šetrne k archívom), len stránky, ktoré čítaš, žiadni pomocníci.
- **Podmienky DigiArchivu (11/2026) – platia prednostne pred všetkým nižšie (ck-pedigree):** snímky sú len na prezeranie
  online, kopírovanie a šírenie je zakázané a **nástroj umelej inteligencie ich nesmie sťahovať**. Pri prvom otvorení
  ich používateľ v prehliadači potvrdzuje sám – **nikdy ich neodklikávaj za neho**. Preto:
  1. V DigiArchive **len čítaj** (zväčšenie, tempo 5–10 s) a zapisuj prepis, preklad, súhrn a odkaz na snímku.
  2. **Nič neukladaj:** žiadne skripty, pomocníci ani snímky obrazovky uložené na disk (napr. `save_to_disk`, screenshot
     do súboru). Úryvok kódu nižšie slúži len na priblíženie zápisu a trvalý odkaz.
  3. Zápis zo SOA Třeboň je **bez výrezu, kým snímku nestiahne používateľ**; výrez rob len zo snímky, ktorú exportoval
     on (`pracovni/digiarchiv_export/`, `vyrez.py`). Zo 6 krokov zápisu nálezu (SKILL.md, Fáza 2, krok 5) teda urob hneď
     1, 2, 5 a 6; kroky 3 a 4 (výrez, rámček) až po prevzatí snímky.
  4. Keď snímku potrebuješ (výrez, overenie ťažkého čítania), zapíš ju do zoznamu:
     `python3 -I tools/trebon_rucne.py pridaj --kniha 1234 --snimka 56 --zapis "krst Jána Nováka 12. 3. 1790, ľavá
     strana" --klic holice_krest_jan_novak_1790 --popis "Holice 2"` (`--klic` = kľúč zápisu, ku ktorému výrez patrí;
     `--preco` vlastný dôvod, predvolene „výrez“; v staršom projekte so zoznamom v pláne – oddiel „### 3b.“ – sa
     čítajú obe miesta naraz a nové riadky číslujú za plánom). Používateľovi daj stránku
     **„Snímky z DigiArchivu na stiahnutie“** (`tools/trebon_rucne.py zoznam --otvor` → `pracovni/trebon_stiahnut.html`):
     pri každej snímke odkaz do DigiArchivu, čo na nej je, postup exportu a čo je už stiahnuté. Exporty uloží do
     `pracovni/digiarchiv_export/` (alebo nechá v Stiahnutých súboroch); potom `tools/trebon_rucne.py prevezmi`
     (`--sleduj` počas sťahovania) ich premenuje na `<kniha>_<snímka>.jpg`, každé stiahnutie zapíše do denníka
     `data/digiarchiv_stiahnute.md` (rozlíšenie, odtlačok súboru) a upozorní na menšie rozlíšenie. Export má **denný
     limit** – `stav` ukáže, koľko je dnes stiahnutých. `kontrola.py` pri chýbajúcich výrezoch rozlíši: čaká na
     snímku od používateľa / snímka stiahnutá, výrez ešte nie je / mimo zoznamu.
  5. **Automatické sťahovanie ani agenta**, ktorý by za používateľa klikal na Export, **nerob – ani s jeho súhlasom**;
     len s písomným povolením archívu.
  6. Do zoznamu píš číslo **„Snímek“ z prehliadača** (rozbaľovacie pole vľavo dole), nie číslo z adresy – v niektorých
     knihách sa líšia o 1 aj viac (a nie všade rovnako); hlavička exportu má obe čísla.
  7. Výrezy na rodinnom webe: podmienky zakazujú najmä komerčné využitie a zverejnenie. Či výrezy z exportov smú ísť
     na web chránený rodinnou otázkou (súkromný výskum vlastnej rodiny), rozhodne používateľ – vysvetli mu podmienky.
     Na verejný web ich nedávaj.
- **Písomné rešerše:** SOA Třeboň a jeho okresné archívy (SOkA) **od 24. 11. 2026 nevybavujú písomné rešerše** zo
  spracovaných fondov ani z archiválií dostupných v DigiArchive – dajú sa len študovať osobne v študovni po objednaní.
  Žiadosti v `archivni_dotazy.md` smeruj na matričné úrady (mladšie matriky) alebo ich označ „len osobne v študovni“.
- Obec: `https://digi.ceskearchivy.cz/<Obec>` (bez diakritiky a medzier, napr. `RatiborskeHory`) → stránka miesta, vľavo
  „Matriční knihy“ (stránka je v rámci `ram_obsah`) → zoznam kníh s rokmi a obcami; kliknutie otvorí knihu v novej karte.
  **Skontroluj názov a okres**: pri rovnomenných obciach portál vyberie inú (Buk → Bukovka), pri mestách aj okres alebo synagógu.
  Malé osady portál nepozná (Malá Chyška) – hľadaj farskú alebo susednú obec a osadu v popise kníh.
- Snímka: `https://digi.ceskearchivy.cz/<kniha>/<snímka>` (zároveň trvalý odkaz). Knihy mávajú dobrovoľnícky menný
  register (stránka miesta → „Rejstříky“) – obrovská úspora; nie každá kniha ho má.
- **Každé zobrazenie snímky stiahne všetky dlaždice znova** – aj šípka späť na snímku, ktorá bola práve na obrazovke
  (rám sa načíta znova s novým tokenom, medzipamäť prehliadača nepomôže). Na snímke preto vybav všetko naraz: priblíž
  a prečítaj všetky zápisy, ktoré môžeš potrebovať, skôr než prejdeš ďalej.
- Prehliadač je Zoomify v rámci `ram_obsah`. Postup: pohľad na okno (scale css, bez uloženia do súboru) → odčítaj rohy zápisu → úryvok nižšie
  (browser_evaluate) skryje panely Navigátor a Náhledy, priblíži zápis a vráti odkaz `/<kniha>/<snímka>/<x>/<y>/<zoom>/0`
  priamo na zápis (do `odkaz`) → zápis prečítaj na obrazovke. Nič neukladaj; snímku na výrez pridaj do zoznamu cez
  `trebon_rucne.py pridaj` (podmienky vyššie, bod 4):
  ```js
  async () => {
    const [x0, y0, x1, y1] = [185, 688, 590, 795];   // rohy zápisu na snímku okna (CSS px)
    const f = document.querySelector('iframe[name=ram_obsah]'), d = f.contentDocument, vp = f.contentWindow.Z.Viewport;
    if (!d.getElementById('rodokmen-skryj')) d.head.insertAdjacentHTML('beforeend',
      '<style id="rodokmen-skryj">#navigat_b,#thumbs_b{display:none!important}</style>');
    const r = f.getBoundingClientRect(), z = vp.getZoom(), c = vp.calculateCurrentCenterCoordinates();
    const W = vp.getViewW(), H = vp.getViewH();
    const obr = (x, y) => ({x: (x - r.left - W / 2) / z + c.x, y: (y - r.top - H / 2) / z + c.y});
    const a = obr(x0, y0), b = obr(x1, y1);
    vp.zoomAndPanToView((a.x + b.x) / 2, (a.y + b.y) / 2, Math.min(W / (b.x - a.x), H / (b.y - a.y)));
    await new Promise(ok => setTimeout(ok, 6000));
    return location.href;
  }
  ```
  Súradnice ber vždy z aktuálneho pohľadu na okno (po načítaní stránky alebo `vp.reset()`), nie zo staršej.
- Zväzok do `svazky.json` cez `zapis.py` (Ostatné portály, krok 4, kľúč `trebon_<kniha>`).
- Niektoré fary majú knihy po dedinách, ktoré nie sú v zozname kníh miesta (Vacov → Žár) – hľadaj podľa názvov kníh fary.
- **Civilné matriky (1920–1945) ľudí bez vyznania** sú v knihách okresných úradov (napr. Tábor, kniha 12304) a majú
  dobrovoľnícky register. Dobrá cesta, keď farská matrika mlčí. Pri obci sa neukážu (patria okresu) – hľadaj pri okresnom meste.

**Doplnky (ck-pedigree) – SOA Třeboň, len čítanie v prehliadači:**
- **Register na konci knihy:** kniha označená „s indexem“ ho má priamo na konci (posledných ~40 snímok s písmenovými
  záložkami), aj keď dobrovoľnícky register je prázdny. Odkazuje na strany, nie na snímky (1 snímka = 2 strany).
- **Panel „Index | Poznámky uživatelů“ prečítaj ako text:** `document.querySelector('iframe').contentDocument.body.innerText`
  (od slova „Index“). Dobrovoľníci tam často majú menný zoznam ku každej snímke, výpis zápisov jednej obce alebo obsah
  knihy („N sn. 2–152, O1 sn. 153–183 …“) – 30 snímok za pár minút bez čítania obrázka. Nález over na snímke; v denníku
  typ „index“, nie dôkaz.
- **Fara s knihami po obciach:** register fary uvádza „paginu“ knihy príslušnej obce (nie spoločnej knihy). Knihy obcí sú
  vidieť len na stránke danej obce, nie pri farskej. Varianty názvu na stránke obce (nemecký a český tvar)
  pomôžu určiť pôvod „z …“ v zápise. Zoznam kníh fary vrátane obcí vyčítaš JS z iframe (`tr`).
- **ID miest sú číslované abecedne** (napr. `/406977`, `/406978`); skratka `/<Obec>` berie prvú zhodu podľa začiatku názvu
  (`/Dub` → Dubliny). Pri nejednoznačnom názve skús susedné ID alebo stránku obce → „Matriční knihy“. Všetky osady
  rovnakého mena v kraji nájde Nominatim (pozri „Ostatné portály“).
- **Pozemkové a mestské knihy** (typ „Land registers“) sú online aj pre menšie mestá; sú pramenom pre remeslá, domy, kšafty
  a cechy. Pozemkové knihy nie sú chronologické (pozri `matriky.md`, Čítanie písma).
- **Ochrana proti botom:** pri zväčšovaní cez URL (`…/x/y/150/0`) sa raz zobrazila „Web protection activated – verifying
  the connection…“ (prešla sama za ~10 s). Každú zmenu výrezu počítaj ako novú stránku a drž ≥ 10 s.
- **Prehliadač niekedy nestihne načítať ďalšiu snímku** a ponechá starý obraz (dve „snímky“ po sebe sú identické).
  Kontroluj číslo strany v rohu; pri zhode načítaj znovu s čakaním 8–10 s.
- **Drobné písmo:** maximum prehliadača je 150 %; ďalej `Z.Viewport.zoomAndPanToView(x, y, zoom)` (aj posun o šírku okna:
  stred + šírka/zoom). Súradnice zo snímky obrazovky prepočítaj na CSS px (× šírka okna CSS / šírka snímky obrazovky).
- **Vyblednuté strany (len zobrazenie, nič sa neukladá):** obraz kreslí do `<canvas>` v iframe (`iframe.contentWindow.Z`);
  CSS filter na canvas `grayscale(1) brightness(0.7) contrast(3)` urobí čitateľný veľmi bledý atrament a
  `transform: scaleX(-1)` ukáže, či ide o presvit z rubu (zrkadlový text = strana je v skutočnosti prázdna). Filter sa po
  novej navigácii stratí.

## SOA Plzeň (Porta fontium, portafontium.eu) – `tools/portafontium.py`, bez prehliadača
- **Obec → knihy:** `portafontium.py obec "<obec>"` → všetky knihy s obcou v popise, zoskupené podľa fary a zoradené podľa
  rokov (kniha | obce | roky a druhy: `*` N, `oo` O, `+` Z, `i` index | popis). Je z neho vidieť aj prechod obce medzi farami
  (Bučí: Dolní Bělá do 1795, Krašovice od 1787) a civilné matriky okresných úradov. Portál hľadá aj historické a podobné
  názvy – rovnomenné obce iných fár (Bučí × Buč u Komárova) vyraď podľa stĺpca obcí. Nič sa nenašlo? Skús iný tvar
  (Stajanovice × Stojanovice, nemecký názov) alebo susednú obec.
- `portafontium.py fara <fara>` → všetky knihy fary v rovnakom tvare. `<fara>` je názov („Dolní Bělá“, „Mýto“ –
  diakritiku nástroj odstráni) alebo časť adresy fary (`dolni-bela`); rovnomenné fary majú príponu okresu
  (`plana-ps`, `radnice-ro`) – správnu adresu ukáže `obec`.
- `portafontium.py info <kniha>` (`dolni-bela-17`) → signatúra, druh, text dosky a **obsah** – pri knihách písaných po dedinách
  vypíše, na ktorých foliách je ktorá obec („Ves X z let 1862–1901 = fol. 121–200“).
- `portafontium.py snimek <kniha> <snímka> pracovni/x.jpg [nahled] [x0,y0,x1,y1]` → celá stránka v plnom rozlíšení jednou
  požiadavkou (IIIF), `nahled` = 1/4. Číslo snímky = poradie náhľadu v prehliadači; súbory nesú číslo folia
  (`dolni-bela-17_0951` = fol. 95), takže pri knihách so súvislou foliáciou je **snímka ≈ folio**.
  Odkaz z cudzieho rodokmeňa (MyHeritage) s `…_0450` v adrese je preto folio 45, nie snímka – stiahni aj susednú snímku.
- `link <kniha> <snímka>` → trvalý odkaz, `svazek <kniha>` → `svazky.json` (kľúč `pf_<kniha>`).
- **Tempo:** portál žiada 10 s medzi dopytmi (robots.txt „Crawl-delay: 10“) – brzda to drží sama, aj pri snímkach.
- Bez prehliadačového User-Agenta portál vracia 403 (nástroj ho posiela). Menné hľadanie portál nemá – indexy sú len vnútri kníh
  (`*i`, `ooi`, `+i` v zozname kníh fary).

## SOA Praha (eBadatelna, ebadatelna.soapraha.cz) – len v prehliadači
- **Od novembra 2026 archív obmedzuje aj automatizovanú prevádzku** (oznámenie na úvodnej stránke: „automatizované bezpečnostní
  opatření a limity“). Čítanie v prehliadači tempom človeka ďalej funguje (overené 13. 11. 2026 v Playwrighte). Ak narazíš
  na stránku s obmedzením, „Forbidden“ alebo snímku, ktorá sa nenačíta, skonči: `python3 -I tools/slusne.py zastav
  ebadatelna.soapraha.cz "omezení v prohlížeči"` a čítanie odovzdaj používateľovi.
- **Od 2. 11. 2026 archív nástroj zakazuje** (robots.txt „User-agent: rodokmen – Disallow: /“, HTTP 403),
  `ebadatelna.py` nesmie sťahovať (fungujú `link`, `a-link` a `snimek` zo snímok uložených z prehliadača) a brzda
  skripty na soapraha.cz zastaví. Neobchádzaj to (iný User-Agent, vlastný skript, fetch). Matriky čítaj v prehliadači
  (najlepšie Playwright).
  Tempo 5–10 s medzi stránkami (SKILL.md, Šetrne k archívom), len stránky, ktoré čítaš, žiadni pomocníci. Bez prehliadača
  nech pošle snímky obrazovky používateľ.
- Hľadanie: Matriky → pole „lokalita“ vyplň obcou bez posledného písmena (`browser_type`) a posledné písmeno napíš
  so `slowly` (až to ukáže našepkávač; písanie po písmenách do prázdneho poľa sa pripojí k textu „lokalita“). Vyber
  celý názov (`.ui-menu-item`, „Obec - obec X - okres Y“), Vyhledat. Zoznam kníh jedným `browser_evaluate`:
  `[...document.querySelectorAll('table tr')].map(r => [...r.cells].map(c => c.innerText.trim()).join(' | ') + ' | ' + (r.querySelector('a')?.getAttribute('href') ?? ''))`
  (kniha | pôvodca | okres | lokality | roky N, O, Z, indexy | snímok | `/pages/MatrikaPage/matrikaId/<id>`).
- Popis knihy: `https://ebadatelna.soapraha.cz/pages/MatrikaPage/matrikaId/<id>` (archiválie
  `…/pages/ArchivaliePage/archivalieId/<id>`) – `document.body.innerText`. „Obecný popis matriky“ uvádza pri knihách písaných
  po dedinách **rozvrhnutie strán** („1–48 Ves A, 49–82 Ves B …“, každá dedina môže mať vlastné stránkovanie) – neodhaduj snímku
  podľa roku, ale podľa strán dediny; ak je register, začni ním.
  Archív popis oreže asi na 250 znakov (koniec rozvrhnutia chýba) – úplný zoznam dedín je v poli Lokality, zvyšok pozri
  `matriky.md` (Knihy zoradené po dedinách).
- Snímka: `https://ebadatelna.soapraha.cz/d/<matrikaId>/<snímka>` (archiválie `/a/<archivalieId>/<snímka>`, zároveň
  trvalý odkaz, do `odkaz`; šípky „<“ a „>“ v prehliadači na túto adresu tiež prejdú). Prehliadač načíta celú snímku
  v plnom rozlíšení. **Ulož ju raz do medzipamäte a ďalej pracuj z disku** – archív už nedostane žiadny ďalší dopyt.
  Pri listovaní ulož každú zobrazenú snímku hneď (uloženie archív nič nestojí) a pred ďalším krokom sa pozri, či
  ďalšiu snímku už nemáš – potom ju čítaj z disku a v prehliadači prejdi rovno na adresu tej, ktorú ešte nemáš:
  1. Už ju máš? `python3 -I tools/cache.py najdi <adresa snímku> --nahled pracovni/nahled.jpg` – vypíše cestu
     a urobí náhľad (1600 px), potom prehliadač neotváraj.
  2. Inak otvor adresu, počkaj na načítanie (pár s) a ulož ju (`browser_evaluate` s `filename: "pracovni/ebad.json"`):
     ```js
     () => {
       const im = document.getElementById('scanImage');
       if (!im || !im.complete || !im.naturalWidth) return 'snímek se ještě načítá – zkus to za chvíli';
       const c = document.createElement('canvas'); c.width = im.naturalWidth; c.height = im.naturalHeight;
       c.getContext('2d').drawImage(im, 0, 0);
       return JSON.stringify({w: c.width, h: c.height, adresa: location.origin + new URL(im.src).pathname.split(';')[0],
                              data: c.toDataURL('image/jpeg', 0.92)});
     }
     ```
     a `python3 -I tools/cache.py uloz pracovni/ebad.json --nahled pracovni/nahled.jpg` (uloží snímku, urobí náhľad
     1600 px na čítanie stránky a súbor .json zmaže).
  3. Iný náhľad alebo výrez z uloženej snímky bez siete: `python3 -I tools/ebadatelna.py snimek <matrikaId> <snímka>
     pracovni/x.jpg [nahled] [x0,y0,x1,y1]` (archiválie `a-snimek`), ďalej `vyrez.py` ako pri iných archívoch.
  Bez Playwrightu (Claude in Chrome nevie výsledok uložiť do súboru) nech snímku uloží používateľ (snímka obrazovky).
- Staršie snímky bývajú z mikrofilmu alebo silno vyblednuté – výrez rob s `--kontrast` (`vyrez.py`, `overit.py`;
  pozri `matriky.md`, Čítanie písma) a poznamenaj to v prepise.
- Zväzok do `svazky.json` cez `zapis.py` (Ostatné portály, krok 4, kľúč `ebad_<matrikaId>`, archiválie `ebad_a_<id>`).
  Denná údržba portálu okolo 4:44 (asi 2 minúty); večer a v noci býva nedostupná (zhruba 22:45–0:45 a okolo 2:00).

**Doplnky (ck-pedigree) – eBadatelna:**
- **Čítanie bez sťahovania v Claude in Chrome:** Chrome ukladá súbory do `~/Downloads`, kam Claude Code nemusí mať
  prístup (macOS). Otvor `…/d/<matrikaId>/<snímka>`, zaškrtni „Keep zoom“, nastav 30 % (celá strana na obrazovke) a čítaj výrezom
  obrazovky po polovičkách strany (latinské matriky 18. stor. sú čitateľné); šípka „ďalší“ s pauzou 5–6 s.
  Alternatíva: JS nakreslí výrez `#scanImage` (načítaný v plnom rozlíšení) cez celé okno do `<canvas>` a vyfotí sa obrazovka –
  dve polovice stĺpca vedľa seba = 1 snímka na stranu.
- **Súradnice na plátne:** výrez je v zlomkoch SNÍMKY, ale snímka obrazovky je zmenšená (výrez 2048 px CSS → 1501 px obrázka);
  zlomok z obrazovky prepočítaj šírkou zobrazenej snímky, inak výrez netrafí stĺpec.
- **Čítanie po pásoch:** v knihe po obciach vykresli len stĺpce Otec + Matka (x ~0,24–0,39 a 0,69–0,84) rozdelené na 3 zvislé
  pásy vedľa seba (~1,07×, 2 snímky obrazovky na snímku knihy); nájdené zápisy potom zväčši celé. Poloha stĺpcov sa medzi
  snímkami posúva o ±0,02. Hlavičky oddielov: z každej sondy vyrež horných ~12 % strany a poskladaj pod seba.
- **Zväzky „jen rejstřík“:** po písmenách a vo vnútri po rokoch, stĺpce Baptizati / Copulati / Mortui; „fol.“ odkazuje do
  hlavnej knihy. V knihe sobášených môže fol. = číslo snímky, v knihe narodených je posun (napr. fol. ≈ snímka + 66,
  alebo fol. ≈ 2 × snímka − 6 pri dvojstranách). Posun **nie je stály** (aj +2 a +21 v jednej knihe): 2–3 sondy, „Fol.“
  vpravo hore, dopočítaj (`tools/folio.py`).
- **Oddiel obce pokračuje inde:** „Continuatur hujus libri Folio 181 Anno 1824“ – roky dopísané na voľných stranách iných
  obcí. Register môže mať aj chybné folio (324 namiesto 374).
- **Vlepený lístok:** časť registra môže byť prekrytá menším vlepeným listom a list pod ním nie je naskenovaný – negatív
  z registra tam neplatí. Údaj „Matr. II-382“ v neskoršom zápise je strana knihy, nie snímka.
- **Popis knihy** („Register description“, `/pages/MatrikaPage/idx/3/matrikaId/<id>`) vypíše Localities, nie strany; oddiely
  nie sú abecedne. Uvádza aj pripojené oddiely (nemanželské deti, nepokrstené úmrtia) – bývajú na konci, čítaj ich zvlášť.
  Keď popis uvádza len prázdne strany, mapa knihy = náhľad hlavičky každej ~10. snímky; oddiel z popisu, ktorý sa nedá
  nájsť, zapíš ako otvorený.
- **Biely snímok 1728×1152 s čiernym rámom** je zástupný obrázok (chýba sken / prázdna strana), nie chyba servera.

## AHMP Praha – len v prehliadači (Claude in Chrome)
**Starý katalóg katalog.ahmp.cz archív 30. 11. 2026 ukončil.** Nástroje `ahmp_search.sh` a `ahmp_scan.py` (a `mapa_knihy.py`
s archívom `ahmp`) preto len vypíšu hlásenie a odkážu sem – nespúšťaj ich. **Staré odkazy** `https://katalog.ahmp.cz/pragapublica/permalink?xid=<XID>&scan=<N>`
v dátach nechaj, nemaž ani hromadne neprepisuj: archív sľúbil presmerovanie do nového katalógu. Keď sa k takému zápisu
vrátiš, otvor odkaz v prehliadači; ak ukáže tú istú knihu a snímku (over signatúru a stranu), zapíš nový odkaz
(`zapis.py zaznamy <kľúč> pracovni/x.json --sloucit` len s poľom `odkaz`), inak nechaj starý a do denníka zapíš, že nefunguje.

**Nový Archivní katalog `https://digi.ahmp.cz/pragapublica/`** – rovnaký softvér ako ZA Opava (platí tamojší postup
a pasce: `vysledekDetail` priamou adresou, `showZoomifySeparate`, tlačidlo „Uložit obrázek“ nefunguje). Nástroje
nepúšťa (robots.txt „Disallow: /“, ochrana proti robotom). Úvodná stránka má rovnaké upozornenie na automatizované
prehliadanie ako ZA Opava – platí tamojší odsek **Podmienky archívu** (vysvetli používateľovi, nechaj rozhodnúť jeho;
inak číta používateľ sám a posiela snímky obrazovky). Pracuj v **Claude in Chrome** tempom človeka, len snímky, ktoré
čítaš, žiadne dávky ani pomocníci; overenie v Chrome používateľa obvykle prebehne bez CAPTCHY (24. 11. 2026).
Hľadanie: dlaždica **Matriky** (alebo „Sbírka matrik“ na úvodnej stránke) a obec
v poli „Místo / Lokalita“; ID snímok a entitu zistíš ako pri ZA Opava.
- **Zápis do dát:** zväzok cez `zapis.py svazky` (kľúč ako pri iných archívoch, napr. `ahmp_smichov_n_1890_1898`; do
  `svazek` signatúra a názov z katalógu, do `url` trvalý odkaz zväzku). Do `odkaz` zápisu daj adresu snímky
  `https://digi.ahmp.cz/pragapublica/showZoomifySeparate?imageNumberSeparate=N&myEntityUuid=<entita>&myImageUuid=<uuid>`
  (jediná adresa, ktorá nezávisí od relácie – ako pri ZA Opava). Ak katalóg pri zväzku ukazuje tlačidlo trvalého odkazu,
  daj do `url` ten. Tvar adries nového katalógu je odvodený od ZA Opava: pri prvom zápise ho over (otvor odkaz
  v novej karte, ukáže tú istú snímku?) a poznatok zapíš do `poznamky_pro_skill.md`. Čítaj zo **snímky obrazovky priblíženého
zápisu**; celú snímku poskladá `cache.py z-chromu` (dlaždice z `digi-images.ahmp.cz` drží Chrome len **1 hodinu** –
skladaj hneď po prejdení stránky). Správnu farnosť nájdeš podľa zoznamov na https://www.ahmp.cz/index.html?mid=75
(vnútorná Praha podľa čísla domu, vonkajšie obvody podľa obce); odkazy v nich vedú priamo na zväzky.
- Pražské matriky 1890–1940 väčšinou **nemajú registre** a farností je mnoho – bez presného dátumu a farnosti
  (z úmrtia/sobáša alebo od rodiny) je hľadanie veľmi drahé.

## SOA Litoměřice (severné Čechy) – `tools/soal_zoomify.py`
Rovnaký softvér ako ZA Opava (Digitální badatelna; Opava však nástroje už nepúšťa) – platia aj tamojšie pasce (`vysledekDetail` priamou adresou ukáže iný
zväzok, výstup JavaScriptu bez parametrov v Claude in Chrome).
- `https://digi.soalitomerice.cz/digitalnibadatelna/` má na vstupe automatické overenie (asi 15 s „počítania“, prejde
  samo) → knihu a cestu k obrázkom nájdi v prehliadači (Playwright alebo Claude in Chrome), snímky sťahuj nástrojom.
- **Hľadanie:** ikona Matriky a obec do poľa **„Místo / Lokalita“** (hlavný fulltext vracia všetkých ~18 000 matrík), Enter.
  Výsledky všetky naraz (počet na stránku prepni jedným výberom, neprechádzaj stránky). Zväzok otvor kliknutím
  vo výsledkoch a **na detaile over signatúru**. Popis knihy uvádza „Územní rozsah“ (obce knihy) – čítaj ho prvý.
  Knihy bývajú **rozdelené po obciach** s vlastným stránkovaním a registrom na konci.
- **Adresy snímok** (záložka snímok, `actualDetailTab=attachmentsImg`) zisti úryvkom – len pre snímky, ktoré čítaš
  (najviac pár naraz), postupne s pauzou 3 s (`browser_evaluate`; na stránke toho istého zväzku, inak showZoomify vracia prázdnu odpoveď):
  ```js
  async () => {
    const snimky = [1, 50, 120];   // jen snímky, které opravdu čteš
    const ent = document.querySelector('[entityuuid]').getAttribute('entityuuid');
    const ids = Object.fromEntries([...document.querySelectorAll('select.getScanSelect option')].map(o => o.value.split('%20')));
    const out = [];
    for (const n of snimky) {
      if (!ids[n]) { out.push(`${n}: snímek v knize není`); continue; }
      const h = await (await fetch(`/digitalnibadatelna/showZoomify/${ent}/${ids[n]}`)).text();
      if (h.trim().length < 300 && !/images\//.test(h)) { out.push(`${n}: BLOKACE („${h.trim().slice(0, 20)}“) – přestaň na 35 minut`); break; }
      const m = h.match(/https?:\/\/images\.[^"'\s]+?\/images\/[^"'\s]+?\.jpe?g/i);
      out.push(`${n}: ${m ? m[0] : 'adresa v odpovědi nenalezena'}`);
      await new Promise(ok => setTimeout(ok, 3000));
    }
    return out.join('\n');
  }
  ```
  Priečinok v ceste (`…/images/0046/…`, `…/NAD-856/dao/images/0701/…`) sa líši medzi knihami aj vnútri jednej knihy –
  adresu nikdy neskladaj, vždy celú z výstupu.
- Snímky sťahuj nástrojom: `python3 -I tools/soal_zoomify.py "<celá adresa>" 0 pracovni/x.jpg` (0 = plné rozlíšenie,
  1 = polovičné, 2 = štvrtinové na orientáciu). Obrázkový server images.soalitomerice.cz neobmedzuje a cookies nepotrebuje.
- **POZOR na blokáciu aplikácie** (obrázky nie): príde už po 25–100 rýchlych krokoch (listovanie výsledkami, Späť, rýchle
  `fetch`). Ohlási ju stránka „!“ s **HTTP 200** (asi 116 bajtov) – kontroluj obsah, nie stavový kód. Dopyty len postupne
  (žiadne `Promise.all`), pauza aspoň 3 s, vždy len jedna slučka; po blokácii 35 minút nič (ďalšie pokusy ju predlžujú).
  Pomocníkom to napíš do zadania.
## ZA Opava (severná Morava, Sliezsko, Olomoucko, Litovelsko) – len v prehliadači, Claude in Chrome
- Pozor na hranicu: obce na Litovelsku a Olomoucku patria pod **ZA Opava**, nie pod MZA Brno.
- **Bez prehliadača to nejde.** Bádateľňa `https://digi.archives.cz/da/` (stará adresa matriky.archives.cz len presmeruje)
  má ochranu proti robotom (Radware) a nepúšťa nástroje ani k obrázkom (robots.txt „Disallow: /“, images.archives.cz
  vracia skriptom 403/404) – `soal_zoomify.py`, curl ani WebFetch, brzda ich zastaví. Pracuj ako človek, jednu
  snímku po druhej, len snímky, ktoré čítaš.
  **Podmienky archívu:** úvodná stránka bádateľne uvádza, že aplikácia nie je určená na automatizované prehliadanie
  a vyťažovanie dát softvérovými nástrojmi. Správca skillu to vykladá tak, že ide o hromadné a automatické
  prechádzanie a sťahovanie (skripty, roboty, dávky), nie o čítanie jednotlivých snímok, ktoré používateľ vedie a jeho
  asistent v jeho vlastnom prehliadači otvára na jeho pokyn a jeho tempom. Je to výklad, nie povolenie archívu:
  povedz ho používateľovi aj so znením oznámenia a nechaj rozhodnúť jeho. Keď nesúhlasí on, alebo to nechceš robiť ty,
  použi inú cestu (FamilySearch, alebo číta používateľ sám – pozri nižšie); nikdy neskonči bez nej.
  **Prehliadač: Claude in Chrome** (používateľ ho pripojí príkazom `/chrome`) – v používateľovom Chrome overenie obvykle
  prebehne bez CAPTCHY (24. 11. 2026). **Playwright nie:** od novembra 2026 ho Radware rozpozná a po CAPTCHA sa
  overenie („Verifying your browser…“) točí donekonečna. **Vstavaný prehliadač aplikácie Claude** archív odmietne hneď
  („Anomaly detected“).
  Overenie prejde len v karte v popredí. Okno aspoň 1400×900, v užšom sa nezobrazia filtre ani snímka. **CAPTCHU**
  (keď príde, potom zhruba po hodine) **vyrieši používateľ** v okne prehliadača, ty nikdy.
- **Bez asistovaného prehliadania** (používateľ nechce, Claude in Chrome nemá, alebo to odmietneš): matriky ZA Opava
  sú aj na FamilySearch (nižšie „To isté na FamilySearch“), alebo číta používateľ sám – povedz mu zväzok (signatúru)
  a číslo snímky, on snímku otvorí, priblíži zápis a pošle snímku obrazovky; ty z nej čítaš a zapisuješ ako inokedy
  (`vyrez.py` zo snímky obrazovky).
- Hľadaj obec a vyfiltruj Matriky (ikona, potom znova lupa). Hľadanie vracia aj civilné matriky (pri obci stovky zväzkov) –
  filter „Datum od – do“ (podľa začiatku zväzku, napr. 1680–1873) nechá len cirkevné. Knihy bývajú zoradené po obciach
  a na konci majú register. Popri farských knihách bývajú aj **druhopisy** („T“ v signatúre, pozri `matriky.md`).
  Keď pole Signatura „zamrzne“ a vracia stále predchádzajúcu knihu, napíš obec do hlavného fulltextového poľa (Enter)
  alebo ju vyber v poli „Územní rozsah“ z našepkávača.
- **Detail zväzku nikdy neotváraj priamou adresou `vysledekDetail/<id>`.** Bádateľňa drží výsledky hľadania v relácii
  a taká adresa ukáže N-tý (bez `page` prvý) výsledok posledného hľadania alebo snímky naposledy otvoreného
  zväzku – nie zväzok z adresy. Zväzok otvor trvalým odkazom `https://digi.archives.cz/da/permalink?xid=<id>`
  (id je koniec cesty odkazu vo výsledkoch, `vysledekDetail/<id>`) – ten ukáže zväzok podľa id bez ohľadu na posledné
  hľadanie, ale len v prehliadači, ktorý už prešiel overením. Inak klikni vo výsledkoch (ikona snímok v riadku, alebo
  mozaika výsledkov a dvojklik na náhľad). **Vždy na stránke over signatúru a názov knihy**, skôr než z nej čokoľvek čítaš.
- **Zoznam zväzkov a ID snímok si hneď ulož** do `pracovni/<svazek>/` – relácia po pár hodinách vyprší a výsledky
  hľadania platia len v nej. Na detaile zväzku: entita `document.querySelector('[entityuuid]').getAttribute('entityuuid')`
  (pri zväzkoch uložených v inom archíve nemá tvar UUID – nehľadaj ju regexom), ID snímok sú hodnoty
  `select.getScanSelect option` (tvar „N%20uuid“). Snímku potom otvoríš kedykoľvek bez hľadania (jediná priama adresa,
  ktorá na relácii nezávisí):
  `/da/showZoomifySeparate?imageNumberSeparate=N&myEntityUuid=<entita>&myImageUuid=<uuid>`.
- **Čítanie: snímka obrazovky priblíženého zápisu** (predvolené, funguje na všetkých systémoch). Na stránke
  `showZoomifySeparate` priblíž zápis `Z.Viewport.zoomAndPanToView(x, y, 0.5)` (súradnice originálu, rozmer
  v `Z.imageW`/`Z.imageH`; 1 = plné rozlíšenie na ťažko čitateľné miesto), počkaj 2–3 s, myš odsuň mimo zápis
  (`hover` na okraj okna – inak je kurzor v obraze) a ulož oblasť zápisu: `computer` → `zoom` s `region` a
  `save_to_disk` (ostrejšie než celá snímka obrazovky). Súbor z výsledku skopíruj do `pracovni/` a ďalej `vyrez.py`
  ako pri iných archívoch – priblížený zápis je zároveň výrez pre web. Dlaždice nesťahuj ani neskladaj vlastným
  `fetch`/`new Image()` – to sú dopyty navyše, ktoré prehliadač sám nerobí.
- **Celá snímka (voliteľne, z medzipamäte prehliadača)** – na register alebo keď sa k stránke budeš vracať. Funkčné
  sťahovanie bádateľňa nemá (tlačidlo „Uložit obrázek“ pri detaile zväzku nič neurobí – chyba skriptu archívu
  `sendInput is not defined`; obraz z plátna prehliadača vziať nejde, dlaždice nemajú CORS). Dlaždice, ktoré si
  prehliadač snímok načíta, však Chrome drží 10 hodín na disku a `cache.py` z nich snímku poskladá bez jediného dopytu
  na archív (overené 24. 11. 2026 na macOS; na Windows má Chrome iný formát medzipamäte, zatiaľ neoverené):
  1. Už ju máš? `python3 -I tools/cache.py najdi "<adresa showZoomifySeparate…>" --nahled pracovni/nahled.jpg`.
  2. Otvor snímku **jej adresou** `showZoomifySeparate…` a prejdi stránku po pohľadoch (`javascript_tool`;
     2,5 s na pohľad ako človek, pri polovičnom rozlíšení 4–6 pohľadov):
     ```js
     await new Promise(r => setTimeout(r, 3000));
     const z = 0.5;   // 1 = plné rozlišení (4× víc dlaždic), jen na těžko čitelné místo
     const [W, H, vw, vh] = [Z.imageW, Z.imageH, Z.viewerW, Z.viewerH];
     const sx = vw / z, sy = vh / z, nx = Math.ceil(W / sx), ny = Math.ceil(H / sy);
     const stred = (n, i, s, D) => n === 1 ? D / 2 : Math.min(D - s / 2, s / 2 + i * s);
     for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
       Z.Viewport.zoomAndPanToView(stred(nx, i, sx, W), stred(ny, j, sy, H), z);
       await new Promise(r => setTimeout(r, 2500));
     }
     [Z.imagePath, W + 'x' + H, nx * ny + ' pohledů']
     ```
  3. `python3 -I tools/cache.py z-chromu "<adresa showZoomifySeparate…>" <Z.imagePath> <W>x<H> pracovni/x.jpg
     --nahled pracovni/nahled.jpg` (s `--plne` pre plné rozlíšenie, keď si v kroku 2 prechádzal so `z = 1`). Uloží
     snímku do medzipamäte a do `pracovni/x.jpg`; ďalej `vyrez.py`. Ak hlási chýbajúce dlaždice, zopakuj krok 2; keď
     nepribudnú (iný prehliadač, Windows), zostaň pri snímkach obrazovky.
  Len snímky, ktoré čítaš, žiadne dávky celých zväzkov ani pomocníci na tomto archíve.
- **POZOR na blokovanie**: rýchle dopyty → CAPTCHA, „operace vyhodnoceny jako
  nestandardní“ alebo „Access blocked“ na 30 minút. Pauza aspoň 5 s medzi stránkami, stránky výsledkov neprechádzaj
  za sebou a nespúšťaj slučky na pozadí ani dávky celých zväzkov. **Žiadny `fetch`** (na `showZoomify`, permalinky
  ani nič iné) – ochrana proti robotom ho zachytí, pri permalinkoch hneď napoprvé; čísla a adresy snímok zisťuj
  len bežnou navigáciou, po jednej.
  - **Denný limit:** oficiálne ho archív neuvádza; zo skúsenosti asi **50 snímok** (a 200–300 stránok aplikácie) za deň.
    Potom „Server Exception“ v okne snímky, „Přístup zablokován!“ aj na úvodnej stránke. Po prvom odmietnutí v ten deň
    skonči (`python3 -I tools/slusne.py zastav digi.archives.cz "denní limit"`) – druhé odmietnutie blokáciu predĺži.
    Hlásenia používateľov bývajú aj nižšie (20–40 snímok za 2–3 dni) – počítaj s rezervou.
  - **„Server Exception“ hneď po CAPTCHA** (presmerovanie cez `/da/human/verify`) limit nie je: otvor znova
    `https://digi.archives.cz/da/` alebo adresu snímky; keď to nepomôže, raz zatvor kartu a otvor novú – overenie
    potom obvykle prejde samo. Až potom ber chybu ako limit.
- **To isté na FamilySearch:** matriky ZA Opava (zbierka „Czech Republic, Church Books, 1552–1981“, signatúry
  `217000010-…`) a pozemkové a gruntovné knihy Opavy a Olomouca („Land Records, 1450–1889“) sú na FamilySearch
  v plnom rozlíšení a bez CAPTCHY – dobrá náhrada, keď Opava blokuje alebo sa minul denný limit (postup v oddiele
  FamilySearch nižšie). Zväzok páruj cez „vol. NNNN“ v katalógu FS = inventárne číslo ZA Opava (popisky rokov vo FS bývajú
  chybné). **Čísla snímok sa líšia kniha od knihy** (0, ±1, niekde +7 až +8, inde iné poradie listov): pred čítaním
  z FS porovnaj stránku s archívom (folio alebo pagina, rok, aspoň dve mená), nikdy nepočítaj s odhadnutým posunom.
  Do `odkaz` daj snímku, z ktorej si naozaj čítal.

**Doplnky (ck-pedigree) – ZA Opava:**
- **Fond „Farní úřad X“ býva „Fond je nezpracován“** – bez rozpisu kníh, strom fondu sa nerozklikne. Matriky sú v súhrnnom
  fonde **„Sbírka matrik Severomoravského kraje“ (NAD 165)**: Digitální badatelna → v ľavom stĺpci ikona **Matriky** →
  „Datum od–do“ → „Místo/Lokalita“ → „Druh matriky (N, O, Z, indexy)“. Najprv skús toto, nie fulltext.
- Keď fulltext podľa obce vráti školy a mapy, zadaj pole **„Inventární číslo“** (číslo z FamilySearch „vol. NNNN“) – vráti
  priamo zväzok; ikona obrázka v riadku otvorí prehliadač snímok. Číslo snímky: pole nad miniatúrami + Enter, „>“ listuje.
- `showZoomifySeparate` stačí `imageNumberSeparate=N&myEntityUuid=<entita>` (bez `myImageUuid`). Po prechode šípkou
  ukáže prehliadač niekedy ešte predchádzajúci snímok – vždy skontroluj folio/dátum v záhlaví. Odkazy `vysledekDetail/<guid>`
  vypršia s reláciou: citáciu a snímku ulož hneď.
- Po polnoci sa denný limit obnoví; prvá stránka ukáže „Probíhá ověření přístupu…“ (~10 s) a prejde sama, bez CAPTCHY.

**Doplnky (ck-pedigree) – MZA Acta Publica:**
- **Registre sú samostatné zväzky** (veľké fary: index sobášených, index zomrelých; pri malých aj spoločný). Vo výsledku
  `matrika/hledani?typ=obec…` sú to riadky, kde sú roky v druhej polovici stĺpcov (index), nie v prvej. **Pred čítaním kníh
  vypíš zoznam kníh obce a najprv otvor register** – 1 snímka registra nahradí desiatky snímok (denný limit). Register
  zomrelých je po písmenách a vo vnútri chronologicky s „pag.“: pag. ÷ 2 ≈ číslo snímky.
- **Čo sa ráta do denného limitu:** „zobrazenie“ = každé otvorenie snímky + každé nové priblíženie alebo posun do nenačítanej
  časti (`goToPage`, `fitBounds`, `panBy`). ~50 takých krokov za noc prešlo bez 403. Návrat na už zobrazené miesto
  a výrezy obrazovky (`zoom`) nič nestoja – čítaj radšej výrezmi z jedného priblíženia než ďalším približovaním.
- **Priblíženie v zlomkoch snímky** (spoľahlivé, strana sa číta po tretinách či polovičkách; počkaj ~3,5 s na dlaždice):
  ```js
  const it = viewer.world.getItemAt(0), s = it.getContentSize();   // x0..y1 = zlomky 0–1
  viewer.viewport.fitBounds(it.imageToViewportRectangle(
    new OpenSeadragon.Rect(x0*s.x, y0*s.y, (x1-x0)*s.x, (y1-y0)*s.y)), true);
  ```
- **Súradnice zo snímky obrazovky v Claude in Chrome:** snímka má vlastný rámec (napr. 1501 × 812), stránka `innerWidth`
  2048 – body vynásob `k = innerWidth / šírka rámca snímky` (pomer sa mení s oknom, zisti ho pred každým priblížením).
  Pred výpočtom `viewer.viewport.goHome(true)` (z medzipamäte, nič nestojí), aby súradnice z celej strany platili. Inak
  priblíženie trafí vedľa a minie zobrazenie z limitu.
- **Neplatné číslo snímky** v URL → viewer skočí na začiatok knihy (pozor pri hromadnom listovaní; bezpečnejšie „Další
  snímek“). URL `…/detail/<id>?image=<prefix>-<kód knihy B…>-<snímka×10>.jp2`: kód knihy zisti z `location.href`
  po otvorení `…/detail/<id>`; číslo v URL a „Snímek“ vo vieweri sa môže líšiť o 1.

## MZA Brno (južná Morava, Acta Publica) – len v prehliadači
- Portál `https://www.mza.cz/actapublica/`, bez prihlásenia. **Od 2. 11. 2026 MZA blokuje sťahovacie skripty** (overenie
  Altcha, adresy dlaždíc s tokenom) a výnimky nerobí. Skriptom len hľadanie kníh (nižšie, brzda 1 dopyt za 4 s, iné
  adresy MZA brzda zastaví). Snímky len v ich prehliadači: priblížiť zápis a uložiť snímku obrazovky. Žiadne
  sťahovanie, `fetch` ani skladanie dlaždíc, žiadni pomocníci. **Prehliadač: Playwright** (uloží snímku do súboru).
  **Vstavaný prehliadač Claude desktop pre MZA nepoužívaj** – podľa hlásení používateľov dostáva na snímky 403 aj po dni
  pauzy, zatiaľ čo bežný prehliadač prejde. Bez Playwrightu nech používateľ otvorí snímku vo svojom prehliadači a pošle snímky
  obrazovky sám (celá dvojstrana na orientáciu, potom priblížený zápis – koliesko myši, macOS Cmd+Shift+4,
  Windows Win+Shift+S) a ulož ich do `pracovni/`.
- Kniha: `python3 -I tools/slusne.py curl -s "https://www.mza.cz/actapublica/matrika/hledani?typ=obec&search_by_obec=<obec>&page=<n>"`
  → HTML tabuľka (číslo knihy, pôvodca, roky N/O/Z, počet snímok, odkaz `matrika/detail/<id>`; číslo knihy ≠ id).
  Výsledky po 20 – prejdi aj ďalšie stránky, skôr než povieš, že tam obec nie je. Pri veľkých farách sú samostatné zväzky registrov (N/O/Z) – začni nimi. Fary založené
  okolo 1784 majú staršie zápisy v materskej fare. Overenie na detaile knihy prebehne samo za pár sekúnd.
- Detail knihy má „Části matriky“ s rozsahmi snímok (narodenie 1–43, index narodených 43–93, pri knihách pre viac obcí po obciach).
  Snímku s hľadaným rokom odhadni (snímky ÷ roky). Registre uvádzajú stranu, nie snímku: prečítaj čísla strán na 1–2 snímkach
  a dopočítaj (vzťah býva lineárny, kniha od knihy iný).
- **Listuj v otvorenej stránke** (`viewer.goToPage(n-1)`, šípky) – návrat na už zobrazenú snímku ide z medzipamäte
  prehliadača a MZA nič nestojí. Stránku neobnovuj a adresu snímky znova neotváraj: nové načítanie dostane nový token
  a stiahne všetky dlaždice znova.
- Prehliadač je OpenSeadragon v premennej `viewer`: `viewer.goToPage(n-1)`, `viewer.viewport.goHome(true)` a snímka okna
  (scale css) – rok a mesiac v záhlaví. Pri nájdenom zápise odčítaj z aktuálnej snímky okna rohy zápisu a priblíž ho
  úryvkom (browser_evaluate); potom ulož snímku prvého prvku `.openseadragon-container` v rozlíšení zariadenia do
  `pracovni/mza_<kniha>_<snímka>.png` (Playwright ukladá len do priečinka projektu) a ďalej `vyrez.py` ako pri iných portáloch:
  ```js
  async () => {
    const [x0, y0, x1, y1] = [145, 435, 595, 500];   // rohy zápisu na snímku okna (CSS px)
    const vp = viewer.viewport, e = viewer.container.getBoundingClientRect();
    const P = (x, y) => vp.pointFromPixel(new OpenSeadragon.Point(x - e.left, y - e.top));
    const a = P(x0, y0), b = P(x1, y1);
    vp.fitBounds(new OpenSeadragon.Rect(a.x, a.y, b.x - a.x, b.y - a.y), true);
    await new Promise(ok => setTimeout(ok, 5000));
    return location.href;
  }
  ```
- Nezobrazuj celú stránku v plnom rozlíšení (veľké okno) – stovky dlaždíc naraz a MZA vracia 503. Tempo 5–10 s medzi
  stránkami (SKILL.md, Šetrne k archívom), len stránky, ktoré naozaj čítaš. Keď overenie nepustí alebo MZA hlási chybu, skonči a povedz to používateľovi.
- **Blokácia snímok (403):** MZA po zhruba 45–60 snímkach za deň (počíta sa každé priblíženie – sťahuje nové dlaždice)
  prestane vydávať obraz: stránka aj overenie prejdú, ale snímka zostane biela a dlaždice vracajú 403. **Nie je to pomalé
  načítavanie – okamžite prestaň**, neskúšaj znova a povedz to používateľovi. Blokácia trvala aj druhý deň; ďalší deň skús najviac
  jednu snímku.
- Dlaždice vracajúce **410** nie sú blokácia – vypršal token v adrese; stačí znova otvoriť rovnakú adresu snímky (`?image=…jp2`).
- Trvalý odkaz = adresa v prehliadači `…/matrika/detail/<id>?image=<súbor>.jp2` (súbor končí číslom snímky × 10:
  snímka 16 → `…-00160.jp2`). Zväzok do `svazky.json` cez `zapis.py` (Ostatné portály, krok 4).
- Doména actapublica.eu MZA nepatrí (MZA to potvrdila) – nepoužívaj ju, len www.mza.cz/actapublica. Keď MZA nejde
  načítať ani v prehliadači, nech používateľ skúsi vypnúť VPN alebo inú sieť.
- **Sčítacie operáty (1857–1921) nie sú v Acta Publica**, ale v samostatnom portáli
  `https://www.mza.cz/scitacioperaty/digisada/search` – len v prehliadači (brzda iné adresy MZA nepustí), rovnaké pravidlá
  ako pri matrikách: žiadne sťahovanie ani skladanie dlaždíc. Hľadaj obec (pole „Město/obec nebo část obce/osada“); sada =
  jedna obec a jeden rok (pri obci býva len niektorý rok, napr. len 1921), s rozsahom čísel domov. Detail
  `…/digisada/detail/<id>` má rovnaký prehliadač `viewer` ako matriky (postup vyššie). Snímka 1 je súpis s metadátami
  (rozpis čísel, poznámky typu „čp. 134 má 2 archy“), potom hárky po domoch. 1857 uvádza len rok narodenia, 1869 a 1880
  miesto aj dátum; stĺpec dátumov narodenia býva písaný zvislo – pri čítaní priblížený výrez otoč o 90°.

## Pražské policajné prihlášky 1850–1914 (Národní archiv) – `tools/policie_prihlasky.py`
- Karty pražských rodín: hlava rodiny, manželka s rokom a miestom narodenia, deti s rokmi, adresy, niekedy miesto sobáša.
  Výborné, keď rodina žila v Prahe a nevieš farnosť (pražské matriky nemajú registre).
- `python3 -I tools/policie_prihlasky.py Kolar [Jan] [1850] [1870]` – priezvisko bez diakritiky (začiatok mena), meno a roky
  narodenia voliteľne. Bez prehliadača vráti len prvých 20 výsledkov, preto hľadaj čo najužšie.
  Kartu stiahni `policie_prihlasky.py karta <pořadí> pracovni/karta.jpg Kolar [Jan] [1850] [1870]` (rovnaké hľadanie; ide aj poradie
  nad 20) – vypíše citáciu a trvalý odkaz (`index.php?action=link&ref=czarch:CZ-100000010:874&karton=K&folium=F`).
- **Nepokrýva Smíchov, Vinohrady, Žižkov, Karlín a ďalšie predmestia pred 1922** (boli to samostatné mestá). Náboženstvo karty neuvádzajú.

## Matricula (Rakúsko, Bavorsko, Poľsko…; data.matricula-online.eu) – `tools/matricula_*.sh`
- Bez prihlásenia. Zoznam kníh: `…/de/oesterreich/<diecéze>/<farnost>/?page=N`; snímka knihy `…/<id>/?pg=<snímka>`
  (zároveň trvalý odkaz).
- URL obrázka obsahuje `csrf` a `ctrl` počítané JavaScriptom → je potrebný prehliadač (Playwright / Claude in Chrome):
  otvor knihu, klikni na stránku (`.docview-pagelink`), URL obrázka vezmi z `performance.getEntriesByType('resource')`
  a stiahni `bash tools/matricula_dl.sh "<url>" pracovni/x.jpg`. Viac stránok: súbor riadkov „<snímka> <url>“ → `matricula_batch.sh`.
- Register nájdeš bez prehliadača: HTML stránky knihy má zoznam `labels` s popiskami snímok („04-Index Taufe_0001“).
- Vojenské matriky (napr. Štajerský Hradec) tam nie sú – sú v Kriegsarchive vo Viedni (offline).

## Poľsko – Geneteka (geneteka.genealodzy.pl)
- Zadarmo dobrovoľnícke indexy krstov, sobášov a úmrtí po farnostiach; hľadaj vo webovom rozhraní (vojvodstvo → farnosť →
  priezvisko). Index je vodidlo – skeny často online nie sú (farský alebo diecézny archív), potom zápis žiadaj tam.
- **Farská príslušnosť sa menila**: obec mohla patriť k susednej fare (Lipowa → Radziechowy do 1896) – hľadaj aj tam.
- Nesťahuj hromadne: PTG uvádza „linkujemy, nie pobieramy danych“ (odkazujeme, nesťahujeme) a po desiatkach rýchlych dopytov
  server vracia nefiltrované dáta. Dopyty dávkuj, s pauzami, a výsledky si over.
- Jednotlivý dopyt ide aj bez prehliadača: `https://geneteka.genealodzy.pl/api/getAct.php?draw=1&start=0&length=10&bdm=B&rid=B&w=12sl&search_lastname=<příjmení>&search_name=&search_lastname2=&search_name2=&from_date=1850&to_date=1900&exac=1`
  (`bdm`/`rid` B krsty, S sobáše, D úmrtia; `w` vojvodstvo, napr. 12sl sliezske, 08op opolské) → JSON. Pasca: `recordsTotal` > 0
  a prázdne `data` – skús len jedno priezvisko bez krstného mena a užšie roky. Stránkovanie opakuje riadky.
- Skeny niektorých poľských fár sú aj na Matricule (vyššie) alebo FamilySearch (nižšie).

## Uhorsko a Slovensko – online zdroje (ck-pedigree)
- **MNL AdatbázisokOnline** (adatbazisokonline.mnl.gov.hu; zoznam databáz `/osszes-adatbazis`), zadarmo bez prihlásenia:
  - **„Az 1828. évi országos összeírás“** – súpis daňovníkov celého Uhorska 1828, snímky podľa žúp a obcí, AI prepis
    rukopisu a fulltext mena (prah istoty 50 %), filter župa. Dobré na hľadanie priezviska v regióne; **nález vždy over na
    snímke** (AI zamieňa podobné mená). Pasce: hľadanie cez `?search=` v URL sa nespustí – zadaj meno do poľa; prehliadač
    snímok (OpenSeadragon) citlivo posúva myšou, radšej „−“ a potom `zoom` výrezu obrazovky; karty nezatváraj hromadne
    v jednej dávke (rozbije skupinu kariet).
  - **Súpisy 1715 (N 78) a 1720 (N 79):** menné zoznamy hospodárov (aj taxalistov) každej obce Uhorska. Hľadá sa podľa
    **obce** (maďarský alebo Lipszkého názov), nie podľa mena; výsledok sa otvorí v novej karte. Dobré na otázku „bol rod
    v obci už 1715/1720?“ – negatív je rýchly a jednoznačný.
- **Hungaricana** (hungaricana.hu, bezplatná): **„Mária Terézia Úrbéri Tabellák“** (archives.hungaricana.hu/hu/urberi/) –
  skeny urbárskych tabuliek 1767/68 s menami sedliakov a želiarov pri každej obci (klik na obálku → prehliadač strán).
  Hľadaj podľa **maďarského názvu obce**, s diakritikou aj bez (iný tvar nenájde). Matriky tu nie sú; Urbaria et
  Conscriptiones (MNL OL E 156) majú pri slovenských obciach často len súhrnné riadky bez mien.
  **„Királyi Könyvek“** (libri regii) zahŕňajú Illésy-gyűjtemény: heslá rodov s odkazmi na „C 30 Acta nobilium – <župa> –
  Series investigationis nobilium“ – rýchla kontrola zemianstva rodu v župe; výsledok = signatúra pre žiadosť do MNL OL.
- **Nagy Iván, *Magyarország családai*** je voľne v MEK (09379, 13 PDF). Veľké PDF sa v Chrome načítava ~1 min; na stranu
  skoč poľom čísla strany; hľadaj v registri na konci zväzku (Cmd+F v PDF zhodil spojenie s rozšírením).
- **Staršie súpisy 16.–17. storočia v MNL AdatbázisokOnline – len katalógy, nie mená** (overené 3. 12. 2026; hľadaj
  **maďarský názov obce** alebo župy (napr. „Nyitra“) do poľa vyhľadávania; náhľady pri výsledkoch sú len
  ilustračný obrázok, snímky online nie sú):
  - **„Kamarai bérelt tizedek összeírásai (E 159)“** (Regesta decimarum) – desiatkové súpisy asi 1530–1700, najviac
    zo severovýchodu Uhorska, ale aj z iných žúp (Nitrianska ~1 200 položiek). Výsledok = župa, obec, rok, druh (dézsma,
    számadás, nyugta), plodina a signatúra „E 159 – sorszám – csomó“. Samotné súpisy uvádzajú mená platiteľov desiatku
    (aj chudobných, ktorí v urbároch chýbajú; šľachta a nekatolíci neplatili) – kópiu treba objednať v MNL OL podľa
    signatúry.
  - **„Porta (dika) összeírások (E 158)“** – dikálne (portálne) súpisy 1536–1707 po obciach: zväzok, strana, súpisovatelia
    a ďalšie obce na tej istej strane. Tiež bez snímok a mien – signatúra pre objednávku.
  - **„Oszmán összeírások gyűjteménye“** – turecké súpisy po obciach (zatiaľ sandžaky Hatvan a Fiľakovo, južné
    Zadunajsko, Segedín, Požega): počet domácností, osmanskí držitelia, mapy; **mená obyvateľov tam nie sú**. Hodí sa na
    otázku, či obec v tureckom období existovala a koľko mala domácností (zaujímavosti).
- **Turecké súpisy s menami – vydané knižne (Hungaricana Könyvtár):** časť súpisov (defter) vyšla v maďarskom preklade
  s menami hláv domácností po obciach, napr. Vass Előd: *A szécsényi szandzsák 1554. évi adóösszeírása* (Nógrád Megyei
  Múzeumok Évkönyve XVIII, library.hungaricana.hu/hu/view/MEGY_NOGR_Muzevkonyv1992_93/, od s. 7). Hľadanie v zväzku:
  pole „Keresés ebben a kötetben“ alebo `&query=<slovo>` v adrese (nález zvýrazní; „Nincs találat“ = v OCR nie je –
  skús iný tvar mena či obce). Hungaricana odmieta automatické sťahovanie (WebFetch: HTTP 403) – otváraj v prehliadači.
  Súpisy Novozámockého ejáletu (J. Blaškovič, 1993; Nitrianska župa a Žabokrecký okres 1664 v časopise Agrikultúra 1971
  a 1978) online nie sú – knižnica.
- **Len v archíve (štátne archívy SR, fondy žúp a miest):** stoličné (župné) súpisy – hlavy domácností, niekedy počty
  mužov, žien a chlapcov a majetkové pomery; súpisy obyvateľov slobodných kráľovských miest – niekedy s číslami domov
  (rodina dom po dome). Prehľad týchto druhov súpisov: geni.sk → „Ďalšie druhy súpisov“.
- **Štátne archívy SR písomné genealogické rešerše nerobia** (prípis MV SR č. SVS-204-2008/00065, odpoveď ŠA Nitra
  XII/2026) – ponúknu študovňu (objednať sa telefonicky, poplatok za zväzok matriky v e-kolkoch). Úzky dotaz na jeden
  zápis niekedy vybavia. Žiadosť o zápis smeruj radšej na matričný úrad alebo faru (cirkevné knihy po roku 1895 bývajú
  na fare); od archívu čakaj informáciu, kde kniha je, alebo návštevu študovne.
- **Kataster ÚGKK** (kataster.skgeodesy.sk/eskn-portal → Vyhľadávanie → Fyzické osoby): vlastníci podľa **presného**
  priezviska v k. ú. (predpona nefunguje, diakritiku ignoruje). Ukazuje dnešný stav; historické pozemkové knihy (vložky)
  online nie sú – sú na katastrálnom odbore okresného úradu. Výsledky sú často žijúci ľudia: zapisuj len meno a rok.
- **Slovakiana** (slovakiana.sk → „Sčítacie hárky“, originály Slovenský národný archív): popisné hárky sčítania 1930, 1939
  a 1940 pre celé dnešné Slovensko. Filter okres → obec (názov obce z roku 1930 sa môže líšiť od dnešného). Metadáta
  = škatuľa/hárok a ulica/číslo domu, **mená nie sú indexované** – bez čísla domu sa prechádzajú hárky celej obce.
  Náhľady sú 640×640 px. Hromadné porovnávanie náhľadov skriptom v prehliadači zastaví systém povolení – opýtaj sa používateľa.
- **Evanjelici pred 1783:** krsty a sobáše sú v rímskokatolíckej knihe (matky bez rodného priezviska); po tolerančnom patente
  aj sobáše s asistenciou kňaza v RK knihe – hľadaj v oboch. **Reformované (kalvínske) fary** zapisovali úmrtia svojich
  veriacich aj z filiálok, keď katolícka fara obce je inde – úmrtie kalvína hľadaj v ref. fare.
- **Reformované knihy v Maďarsku:** od 1864 tlačený formulár „Halottak anyakönyve“ a za každým rokom abecedný register
  („Betűrendes mutató tábla“). Pod jedným menom môžu byť dve osoby (dve čísla) – každé číslo dohľadaj v knihe. Zväzok môže
  pokračovať na tom istom filme novou knihou (pred ňou karta „ENDE“ a snímky v zlom poradí): nájdi prvú snímku podľa
  nadpisu roka.
- **Maďarská civilná matrika od X/1895** („Hungary Civil Registration 1895–1980“ na FamilySearch, s indexom) pokrýva aj obce
  dnešného Slovenska pri hranici, ktoré patrili do matričného obvodu v Maďarsku.

## matriky-index – spoločný dobrovoľnícky index prečítaných matrík (ck-pedigree)
- Verejný repozitár **github.com/pe-pan/matriky-index** (nástroje MIT, dáta CC BY 4.0): strojový text (PERO OCR) a zápisy
  prečítané okom či modelom, opravy OCR, výklady chýb pisára; web s hľadaním a JSON po obciach
  (`pe-pan.github.io/matriky-index/data/obce/<obec>.json`). Pokrýva len časť kníh.
- **Pred čítaním knihy** sa pozri do súboru obce (ak existuje) – ušetrí to čítanie. Nález ber ako vodidlo a over na snímke.
- Prečítané zápisy staršie než lehoty (100/75 rokov) môžeš používateľovi **ponúknuť na príspevok** do indexu (formát podľa
  README repozitára). Súbory pripravíš ty; pull request odošle používateľ sám (alebo ty na jeho výslovný pokyn pre tento
  príspevok). Ide verejne pod jeho účtom: žiadne údaje o žijúcich a nič mladšie než lehoty.

## FONTES – edície stredovekých prameňov (sources.cms.flu.cas.cz) (ck-pedigree)
- Edície prameňov Filozofického ústavu AV ČR vrátane urbárov (napr. Urbář zboží rožmberského 1379). Hodí sa na „obce predkov
  v 14. storočí“ (zaujímavosti), nie na hľadanie osôb.
- Kniha: `index.php?s=v&bookid=<id>&page=<n>`; sken strany `src/online/<id>/<n>.jpg` (číslo obrázka ≠ tlačená strana,
  napr. posun +10). Fulltext v skenovaných edíciách nič nevracia – čítaj register na konci knihy (zoom po stĺpcoch; na
  stranách bez hlavičky začína text vyššie, horné riadky ľahko vypadnú).
- **Fulltext naprieč knihami** funguje len s `s=v`: `index.php?s=v&fulltext=<slovo>&ftsearchby=ftsearchbyall&action=OK`
  (bez `s=v` prázdna stránka). Výsledok = zoznam odkazov „kniha strana: N“ (`bookid`, `page` = číslo obrázka), bez úryvku;
  hľadá podreťazec v OCR (aj fraktúra, s chybami). Zoznamy pre viac slov sťahuj po jednom (pauza 6 s, každé v samostatnom
  volaní, inak timeout 45 s) a rob prieniky strán (meno × obec). Pozor: české „kaplice“ = kaplnka; obce hľadaj
  v nemeckom a latinskom tvare.

## FamilySearch (cez prihlásený prehliadač používateľa)
- **Tempo (jediné miesto, kde je určené):** FamilySearch je archív s vlastným tempom, nie platená služba – ale ide cez účet
  používateľa, preto opatrne. Brzda tu neplatí (prehliadač), strážiš sa sám:
  - **snímky** (otvorenie v prehliadači, `$dist` aj panel Image Index): po jednej, aspoň 5 s medzi nimi, pri listovaní 10 s;
  - **hľadanie v indexe** (stránka aj JSON API): dopyty jeden po druhom, aspoň 2 s medzi nimi;
  - žiadne súbežné dopyty (`Promise.all`), žiadne sťahovanie celých kníh; pri HTTP 429 alebo 403 hneď skonči
    a zapíš `python3 -I tools/slusne.py zastav www.familysearch.org "HTTP 429 v prehliadači"`.
- Prihlásenie je potrebné aj na hľadanie v indexoch. České matriky tam takmer zindexované nie sú (Slovensko áno, hlavne krsty).
- Len keď ho má používateľ otvorený a sám ponúkne. Z kontextu stránky sa dá volať JSON API
  `https://www.familysearch.org/service/search/hr/v2/personas?q.surname=…&q.givenName=…&q.fatherGivenName=…&count=20`
  (`fetch(…, {credentials:'include'})`); výsledky v `entries[].content.gedcomx`.
- Užitočné na indexy matrík a hroby (BillionGraves, Find a Grave). Výsledok je vodidlo – over v matrike.
- Nemeň používateľovi otvorené karty (po hľadaní vráť pôvodnú adresu). Stránky za Cloudflare neobchádzaj – nech ich používateľ
  otvorí sám a pošle snímku obrazovky.
- Snímky filmu (DGS): zoznam cez `POST /search/filmdatainfo/image-data` s `{"type":"film-data","args":{"dgsNum":"00…","state":{"i":"0"},"locale":"cs"}}`
  (`images[]` = ARK). Snímka: `https://www.familysearch.org/service/records/storage/deepzoomcloud/dz/v1/<ARK 3:1:…>/$dist`
  (plné rozlíšenie), malé náhľady `…/image_files/8/0_0.jpg`. **Po ~1000 rýchlych požiadavkách príde HTTP 429** a blokácia
  na desiatky minút – sťahuj len konkrétne snímky, tempom vyššie.
- **Slovensko** (zbierka „Slovakia Church and Synagogue Books 1592–1935“; bez účtu FamilySearch to nejde):
  1. **Fara:** katalóg `https://www.familysearch.org/search/catalog/results?q.keywords=Farský úrad <obec>` (tiež
     „Grécko-katolícka …“, „Evanjelická …“). Nájde aj fary celého okolia – v zátvorke za farou je obec, pod ktorou ich
     katalóg vedie. Hľadanie podľa miesta (`q.place`) a maďarské názvy obcí často nenájdu nič alebo rovnomennú obec v ČR.
  2. **Nafilmované roky:** v zázname fary prečítaj tabuľku filmov (`browser_evaluate`, len text, bez odkazov):
     `[...document.querySelectorAll('tr')].map(r => [...r.cells].map(c => c.innerText.trim()).join(' | '))`
     → Poznámka (druhy a roky) | Film | **DGS**. Názov záznamu preceňuje: „Cirkevná matrika, 1762–1927“ má krsty,
     sobáše aj úmrtia len do **1895** (do 1927 len birmovania). Po ~1895 viedol štát civilné matriky – mladšie zápisy sú
     v štátnom archíve alebo na matričnom úrade (na Slovensku štátne matriky 100 rokov od posledného zápisu; cirkevné knihy v archíve po 90 rokoch od zápisu), nie online.
  3. **Index je neúplný** (hlavne krsty) a mená skomolené, pri dvoch krstných menách býva len jedno; `q.anyPlace`
     výsledky nefiltruje, len zoraďuje. Hľadaj cez rodičov a bez krstného mena, inak listuj snímky filmu (DGS vyššie;
     najprv register „Zoznam krstov A–Z“, býva na začiatku knihy).
  4. **1900–1940:** doklady od rodiny (rodné listy detí uvádzajú aj starých rodičov), náhrobky a evidencia hrobov (Košice:
     gisplan.kosice.sk; cintoriny.sk len časť obcí). Rusíni vedení po 1950 ako pravoslávni majú staršie zápisy
     v gréckokatolíckych knihách.
- **Snímka do projektu (Playwright):** nástroje dostanú od FamilySearch 403, snímku vydá len prihlásený prehliadač.
  Používateľ sa raz prihlási v okne Playwrightu (prihlásenie zostane). ARK snímky je v adrese prehliadača
  (`/ark:/61903/3:1:…`) aj vo výsledkoch hľadania. Najprv `python3 -I tools/cache.py najdi <adresa nebo ark>
  --nahled pracovni/nahled.jpg` – ak je snímka už uložená, prehliadač nepotrebuješ. Inak `browser_evaluate`
  s `filename: "pracovni/fs.json"`:
  ```js
  async () => {
    const ark = '3:1:XXXX-XXXX-XXX';
    const adresa = `https://www.familysearch.org/service/records/storage/deepzoomcloud/dz/v1/${ark}/$dist`;
    const r = await fetch(adresa, {credentials: 'include'});
    if (!r.ok) return `HTTP ${r.status} – snímek nejde stáhnout (přihlášení? omezený snímek?)`;
    const b = await r.blob(), bm = await createImageBitmap(b);
    const data = await new Promise(ok => { const f = new FileReader(); f.onload = () => ok(f.result); f.readAsDataURL(b); });
    return JSON.stringify({w: bm.width, h: bm.height, adresa, data});
  }
  ```
  a `python3 -I tools/cache.py uloz pracovni/fs.json pracovni/fs_<ark>.jpg --nahled pracovni/nahled.jpg` (snímku
  v plnom rozlíšení do medzipamäte aj do `pracovni/`, json zmaže). Ďalej `vyrez.py` ako pri iných archívoch.
- **Bez Playwrightu (Claude in Chrome nevie ukladať do súboru):** nech používateľ snímku stiahne tlačidlom Download
  (alebo ju so súhlasom stiahneš ty) – súbor príde do `~/Downloads` ako `<id snímku>.jpg`, chvíľu môže mať
  príponu `.tmp`. Presuň **len súbor s očakávaným názvom**, nikdy „najnovší súbor v Stiahnutých“ (je tam aj cudzí).
  Žiadne vlastné prijímače na localhoste ani iné obchádzanie ochrán prehliadača.

**Doplnky (ck-pedigree) – FamilySearch:**
- **Číslovanie snímok:** `?i=N` v URL je o 1 menšie než pole „Image“ a nespoľahlivo preskakuje – zadaj číslo do poľa „Image“,
  Enter, po 6–7 s over číslo strany / nadpis roka. Zväzok v prehliadači zbierky (waypoint) má iné číslovanie než celý film
  (`/search/film/<DGS>`) – do `svazky.json` zapíš, ktoré platí.
- **„View the image“ z výsledkov** (`view=index`) neumožňuje posúvať obraz; otvor ten istý snímok trvalým odkazom
  `/ark:/61903/3:1:<id>` bez parametrov (starý prehliadač posúvanie ťahaním zvláda).
- **Názvy kníh v zbierke zavádzajú** (rok v názve ≠ obsah; slovo v názve, ktoré vyzerá ako obec, môže byť druh knihy) – rok over na snímke.
  Prehliadač zbierky neukazuje všetky filmy, ktoré katalóg vedie ako digitalizované: chýbajúce otvor cez
  `familysearch.org/search/film/<DGS>`; pred záverom „úmrtia po roku X nie sú online“ porovnaj katalóg s prehliadačom.
  Staršie knihy fary môžu byť v **inom waypointe** (ark ukáže iný film) – pred záverom „staršie nie sú“ hľadaj v indexe
  záznamy fary z rokov pred začiatkom známej knihy. FS má aj knihy, ktoré archívny portál nemá online (nespracované fondy).
- **Panel „Image Index“ ako text:** `[...document.querySelectorAll('table tr')].map(r => r.innerText)` vypíše indexované
  zápisy snímky (~10 s na snímku; filter regexom na priezviská, zhody potom zväčši).
  Len knihy s indexom; sobáše pred ~1830 a úmrtia často indexované nie sú. Po zatvorení „X“ ostáva panel zatvorený aj na
  ďalších snímkach a skript vráti prázdno (vyzerá to ako „bez indexu“) – otvor snímku priamo cez ark URL a skontroluj počet
  `table tr`. Snímky „Correction“ / „Intentionally refilmed / Soiled document“ sú duplikáty bez indexu – pohľadom ich
  over, nevynechaj ako „prázdne“. Zamknutá snímka („Image Restricted“) je **skutočná medzera**: do evidencie rozsahov
  ako `neuplne`.
- **JSON API s `f.collectionId`:** bez neho vracia `/service/search/hr/v2/personas` hlavne stromy a sčítania; s ním
  zápisy z matrík – `f.collectionId=1804263` (Czech Republic, Church Books 1552–1981, čiastočne indexované: deti,
  rodičia, zomrelí), `1554443` (Slovakia Church and Synagogue Books). Použiteľné parametre: `q.surname`, `q.givenName`,
  `q.spouseGivenName`, `q.fatherGivenName`, `q.motherGivenName`, `q.anyPlace`, `q.anyDate.from/to`,
  `q.deathLikeDate.from/to`, `count`. Sumárne `results` (10000) je nespoľahlivé – filtruj lokálne. Najstaršie výskyty rodu
  v celej zbierke: presné priezvisko s hviezdičkou (`q.surname=Nov*&q.surname.exact=on`) a rozsah rokov. 2–4 dopyty na jedno
  volanie JS, po jednom s pauzou 2 s (inak timeout 45 s). Výsledok s `?`, `&`, `=` rozšírenie blokuje („BLOCKED: Cookie/query string data“) –
  v návratovom texte ich nahraď medzerou. Výsledok obsahuje ark snímky (`3:1:…`): otvor a prečítaj zápis.
- **Sobáš** má dátum v `gedcomx.relationships[].facts`, nie v `persons[].facts` – filter podľa faktov osoby ho nezobrazí
  (vyzerá, že sobáše nie sú indexované). Miesto býva historické alebo len „Slovensko, Czechoslovakia“ (tak ho `q.anyPlace`
  s dnešnou obcou nenájde); spoľahlivejšie je prejsť „Image Index“ snímku po snímke.
- **Pasce indexu:** roky môžu byť chybné (1761 zapísané ako „1592“); priezvisko ženícha alebo matky často chýba; pohreby
  s miestom „Slovensko, Czechoslovakia“ sa bez otvorenia snímky nepriradia obci; mená matiek sú skomolené – hľadaj cez
  `q.fatherGivenName` + `q.motherGivenName` + obec a filtruj ručne; varianty priezvisk (napr. Novák / Nováki / Nowak)
  hľadaj všetky. `q.anyPlace=<obec>` s `exact=on` nájde len hlavné osoby záznamu (krstenca, zomrelého), nie rodičov. Kniha môže byť
  v indexe pod **inou obcou** (krsty obce A pod obcou B): pozri stĺpec „Event Place“ v Image Index, alebo hľadaj bez miesta.
  Pri „Hungary, Church Books“ prehľad často neuvádza obec – pred prijatím či vylúčením kandidáta otvor záznam;
  „Hungary Reformed Church Christenings“ pri starých knihách niektoré zápisy vynecháva. Index je typ „index“, nie dôkaz.
  Pri Slovensku často chýbajú celé oddiely sobášov a úmrtí (zväzok N/O/Z) – sobáš hľadaj listovaním.
- **Registre (indexy) fary:** zväzky typu „Marriages 1700–1888 (vol. …)“ / „Burials 1769–1888“ sú dobové abecedné registre
  po písmenách a rokoch s odkazom tom/folio; zahŕňajú filiálky (iná obec má vlastný „Tom“ a folio potom nesedí s knihou
  hlavnej obce). Za časťami kníh zomrelých býva „Repertorium der Gestorbenen“ – stačí prečítať písmeno; nájdeš ho listovaním
  od konca časti (v prehliadači zbierky uvedené nie je). Rýchly zoznam zväzkov: otvor ľubovoľnú snímku obce a klikni na
  názov obce v drobčekovej navigácii.
- **Vyblednuté strany:** úprava jasu a kontrastu vo FS prehliadači nepomáha – také strany rovno do zoznamu na čítanie
  silnejším modelom.
- **Výrez bez sťahovania súboru (Claude in Chrome):** v karte prihlásenej na FS načítaj plný obraz cez `fetch(<adresa obrázka snímky>/$dist,
  {credentials:'include'})` (adresu nájdeš v sieťových požiadavkách prehliadača snímok) do `Image`, vykresli zvolený výsek (zlomky 0–1) do `canvas` s `position:fixed`
  cez celé okno, potom `zoom` so `save_to_disk: true` a **bez `scale`** a prevod `sips -s format jpeg … --out`. Canvas po
  práci odstráň. Výhoda: plné rozlíšenie, rovnaký postup pre všetky snímky.
- **Sčítania:** kolekcia „Czech Republic, Censuses and Inhabitant Registers, 1800–1990“ (1930345) má ~4,9 mil. snímok, ale
  indexovaných len niekoľko tisíc mien (sčítanie 1921, východné Čechy) – pre iné kraje nepomôže. „Slovakia, Census, 1869“ je
  len prehliadanie snímok (index podľa mena nič nevráti) a nepokrýva všetky župy.
- **Zápis odkazu na snímku:** `ark:/61903/3:1:<ark knihy>?i=<obr−1>` (slovenské knihy), `search/film/<film>?i=<obr−1>`
  (filmy).

## Hroby a cintoríny
- Kde sú predkovia pochovaní, vieš z rozhovoru s rodinou (Fáza 1). Fotky náhrobkov (mená, dátumy, rodné priezviská) sú
  cenný prameň hlavne pre 20. storočie, kde matriky ešte nie sú prístupné.
- Evidencia hrobových miest: správa cintorína (kto je v hrobe uložený, kto platí nájom – často žijúci potomok);
  rad miest má online vyhľadávanie hrobov. Medzinárodne BillionGraves a Find a Grave.

## Noviny a ročenky – `tools/anno.py`, `tools/anno_snap.py`, `tools/kramerius.py`
**Kedy sa oplatí:** štátni a vrchnostenskí úradníci, sudcovia, učitelia, farári, dôstojníci, vojenskí lekári, notári,
poštmajstri, starostovia, podnikatelia – noviny uverejňovali menovania, preloženia, vyznamenania, penzie, konkurzy, oznámenia
sobášov a parte (zhruba od 1860). Z toho vyplýva, **kde človek kedy žil** → kde hľadať krsty detí, sobáš, úmrtie.
A keď osoba „chýba“ v očakávaných matrikách (sťahovala sa so službou). **Skôr nie:** sedliaci a remeselníci na dedine.
- ANNO (rakúske noviny 1700–1950, aj Prager Zeitung, Wiener Zeitung): `python3 -I tools/anno.py '"Johann Nowak"' 1860 1915 [stran] [--snip]`
  – mená **nemecky** („Johann Nowak“, „Wenzel Dworschak“). Výrez miesta: `tools/anno_snap.py <docId> "<dotaz>" pracovni/x.jpg`.
  ALEX a annoshow sú za Cloudflare – neobchádzať.
- Kramerius NK ČR (české noviny, ročenky, adresáre): `python3 -I tools/kramerius.py 'text_ocr:"Jan Novák" AND datum_begin:[1900 TO 1910]'`.
- Vojenské schematizmy: fulltext na archive.org (napr. `militrschematis13kriegoog` = 1850).
- **Vojaci 1. svetovej vojny – zoznamy strát** (ANNO, plný text): `python3 -I tools/anno.py '"Příjmení Jméno"' 1914 1919 3 --snip --ztraty`
  (len `vll` Verlustliste, `vlv` abecedný register s číslom zoznamu, `nvv` Nachrichten über Verwundete; iné listy
  `ANNO_TITLE=ptb,wrz`). Záznam: hodnosť, pluk, rota, **domovská obec, ročník**, ranený/zajatý/padol – napr.
  „Hromadko Wenzel, Inft., IR. Nr. 98, 4. Marschkomp., Rokosnitz, 1881, Schuß …“. Poradie je „Priezvisko Meno“, nemecky
  (Wenzel, Johann) a skús aj bez mäkčeňov; zhodu potvrď obcou a ročníkom. Bežné priezviská majú tisíce výskytov – hľadaj
  vzácnym priezviskom alebo domovskou obcou v nemeckom tvare. Krajské noviny uverejňovali zoznamy padlých okresu.
  Padlí na fronte v domovskej matrike zomrelých často nie sú. Kartotéka padlých VÚA je len v Digitální badatelně MO
  po registrácii (stará databáza VÚA už neexistuje).
- **Riziká:** mená sa opakujú a fulltext šumí („Winter“ = aj zima, „Novák“ = nový obyvateľ). Stotožni len pri zhode viacerých údajov (bydlisko,
  funkcia nadväzujúca na matriku, časová postupnosť). Zdroj je „J“ (iný prameň) – vodidlo a príbeh, nie náhrada matriky.
- Výstrižky sú skvelé na web: ulož do `dokumenty/noviny/`, cez `vyrez.py` a do `dokumenty.json`.
- Poradie: najprv matriky; noviny, keď chýba stopa kvôli sťahovaniu, alebo keď ide o úradníka/vojaka a chceme príbeh.

## Ostatné portály – všeobecný postup
Nástroje pre ne hotové nie sú. Postupuj takto a výsledok zapíš do `STAV.md`, nech to nabudúce vieš:
1. Otvor portál v prehliadači (Claude in Chrome / Playwright, ak sú k dispozícii; inak požiadaj používateľa).
   Nájdi fond „Sbírka matrik“ / „Matriky“ a zväzok podľa obce a rokov.
2. **Snímka:** väčšina prehliadačov má tlačidlo na stiahnutie obrázka – ulož do `pracovni/`. Keď nie, pozri sa v sieťovej
   prevádzke, odkiaľ sa načítavajú dlaždice/obrázky (IIIF, DeepZoom, Zoomify), a stiahni celý obrázok touto cestou – jednotlivo,
   len snímky, ktoré čítaš, a len keď to archív nezakazuje (`<portál>/robots.txt`, podmienky použitia). Krajná možnosť: požiadaj používateľa, nech snímku uloží a dá do `pracovni/`.
3. **Trvalý odkaz** na snímku (tlačidlo „trvalý odkaz“/permalink, inak URL zväzku + číslo snímky) daj do `odkaz` v zápise.
4. Zväzok zapíš cez nástroj: objekt `{"archiv": "SOA Třeboň", "portal": "digi.ceskearchivy.cz",
   "svazek": "N Volary 1784–1820, sign. …", "popis": "obce…", "url": "<odkaz na svazek>"}` napíš do `pracovni/svazek.json`
   a spusti `python3 -I tools/zapis.py svazky <kľúč> pracovni/svazek.json` (ručne ani skriptom `svazky.json` neupravuj).
5. Ďalej rovnako ako pri ARON: `vyrez.py`, `ramecek.py`, prepis, osoby, denník.
6. Keď sa postup osvedčí, napíš pre portál vlastný malý nástroj podľa `portafontium.py` (bez prehliadača, len keď to archív nezakazuje)
   a postup zapíš do `STAV.md`. Poznatok zapíš aj do `poznamky_pro_skill.md` (pre správcu skillu).

**Doplnky (ck-pedigree) – všeobecné pre prehliadač (Claude in Chrome):**
- Akcia `zoom` s `save_to_disk` ukladá **zmenšený** súbor, ak zadáš `scale` – na výrez vždy bez `scale`; myš odsuň mimo obraz.
  Prehliadač neukladá do projektu (súbory idú do `~/Downloads`, kam Claude Code nemusí mať prístup – na macOS ochrana
  súkromia) – exporty nech používateľ ukladá rovno do priečinka projektu.
- Pomocníci s prehliadačom: kedy smú a koľkí, určuje tabuľka v SKILL.md → Pomocníci. Pomocník s prehliadačom nech si vytvorí
  vlastnú kartu a vo všetkých volaniach uvádza jej `tabId` – inak si ju s tebou alebo s používateľom prepisujete. Po stovkách požiadaviek portál zablokuje (HTTP 503).
- Dlhý beh s prehliadačom: záznam relácie narastá (snímky obrazovky) a môže zhodiť počítač. Každý nález zapíš hneď do
  denníka (a do gitu) a beh delí na kratšie relácie (napr. nová každé 2–3 h).
- **Nominatim** (cez `slusne.py curl`) nájde všetky malé osady rovnakého mena v kraji – pomôže určiť obec z neúplného čítania
  „z Hol…“. Keď `mista.py` zlyhá na DNS (sandbox), zisti súradnice iným geokóderom a obec zapíš do `mista.json` ručne
  s poznámkou „neoverené“.

## Staršie pramene (17.–18. storočie)
- **Soupis poddaných podle víry 1651** – celé rodiny s vekom, po krajoch; edícia Národního archivu ako PDF
  (nacr.cz, hľadaj „Soupis poddaných podle víry“ + kraj). Fulltext v PDF, priezviská často bez diakritiky / s inou ortografiou
  (Šaršoun → „Šaroun“, dlhé ſ ako f). Dedina je v rámci panstva; poznač si stránku edície.
- **Berní rula 1654** – len hospodári s pôdou; edície a registre v knižniciach (Kramerius/DNNT).
- **Gruntovné (pozemkové) knihy** – prevody domov z otca na syna; online len časť: SOA Plzeň takmer všetko, SOA Praha časť,
  **SOA Třeboň** pozemkové knihy veľkostatkov (len v prehliadači: stránka obce → „Pozemkové knihy“; kniha je vidieť len
  pri obci, ku ktorej je priradená – hľadaj aj pri sídle panstva), **ZA Opava** urbáre a pozemkové knihy v Digitální
  badatelně (snímky na rovnakom serveri ako matriky). Časť kníh z Třeboně a Opavy je aj na FamilySearch („Czech Republic,
  Land Records, 1450–1889“). Ostatné archívy skôr bádateľňa. Fond „Velkostatek <panství>“.
- **Mapy stabilného katastra (1824–43)** – kde stál dom s daným číslom domu: ags.cuzk.gov.cz/archiv (Archiv ČÚZK; stará adresa archivnimapy.cuzk.cz už nefunguje).
  Na **cisárskych odtlačkoch** chýbajú pri časti listov farby a čísla domov. Lepšie sú **indikačné skice**: majú čísla domov
  a pri pozemkoch meno majiteľa („N. 13“ = patrí k domu čp. 13). Dom bez pozemkov mimo dedinu = domkár bez polí.
  Meno majiteľa samotného domu býva len v písomnom operáte (archív, nie online). Výrezy máp patria na web k rodine.
  - **Postup (len v prehliadači, služby sú za tokenom – ten si stránka berie sama, nevypisuj ho):** na ags.cuzk.gov.cz/archiv
    nájdi katastrálne územie, klikni do mapy na obec → „Indikační skici“ (alebo „Císařské povinné otisky“) → ID rastra
    (napr. `HRA235018400`). Skicu potom možno otvoriť priamo: `https://ags.cuzk.gov.cz/archiv/openmap.html?typ=skicic&idrastru=<ID>`
    (list odtlačku `typ=cioc`); načítava sa asi 20 s. ID rastra dá aj tlačidlo `#btn_skicic` v okne obce. Osada často nemá
    vlastný kataster (Polom → k. ú. Lhota u Dobrušky) – hľadaj podľa susednej obce.
  - **Ostrý výrez dediny (lepší než snímka obrazovky):** stránka si skicu kreslí volaním `…/archiv_nespojene_skici/ImageServer/exportImage`
    (pri odtlačku obdobná služba) s `bbox` v S-JTSK a `size` v pixeloch. V prehliadači (javascript) vezmi poslednú takú adresu
    z `performance.getEntriesByType('resource')`, prepočítaj `bbox` na výrez dediny (bod obrázka px, py → x = x0 + (x1−x0)·px/W,
    y = y1 − (y1−y0)·py/H podľa pôvodného `bbox` a `size`), `size` nastav na šírku 2000–4000 px v rovnakom pomere strán
    (server pustí najviac 15000 × 4100) a obrázok stiahni cez `fetch` na stránke. Token v adrese nechaj tak a nevypisuj ho.
    Uloženie: `URL.createObjectURL(blob)` → odkaz `<a download="skica_obec.jpg">` a klik (prehliadač ho uloží do stiahnutých
    súborov, Playwright do svojho výstupného priečinka), potom presuň do `dokumenty/`. Okolo 1,4 m na pixel sú čitateľné mená
    držiteľov aj čísla parciel. Len výrezy dedín pre rodinu, žiadne hromadné sťahovanie listov.
  - **Morava:** odkaz vedie do prehliadača MZA (fond D 9, často dva listy: pôvodný z 30. rokov a reambulácia zo 70. rokov 19. stor.).
    MZA sťahovacie skripty zakazuje – len priblížiť a snímka obrazovky (ako pri matrikách MZA). Listy Moravy nie sú georeferencované.
  - **Čítanie:** v budove je **červené číslo domu** a **čierne číslo stavebnej parcely** (pozemkové parcely majú čísla
    červené); zámena prečíta celú dedinu obrátene. Pri pochybnosti over na pár domoch: vrstva pozemkového katastra
    (archiv_spojene_pk) s adresnými bodmi RÚIAN ukáže, na ktorej parcele stojí dnešné čp. „N° 35 Příjmení“ pri pozemku
    = patrí k domu čp. 35.
    Žltá stavba drevená, ružová murovaná. Popisky bývajú hore nohami (výrez otoč o 180°). Pri mestách býva intravilán prázdny.
    Na web daj výrez so zakrúžkovaným domom (pri rodine mávajú staré mapy veľký úspech).
- **Dnešná adresa domu** podľa čísla domu: RÚIAN (ČÚZK, vrstva AdresniMisto). Pozor, staré centrum máva od 19. storočia
  rovnaké čp., ale predmestia a dediny čísla prečíslovávali. Hodí sa na „prechádzku po stopách predkov“.
  Stavbu podľa obce a čísla domu nájde aj nahlizenidokn.cuzk.gov.cz (overenie adresy z dokladu); vlastník je za
  CAPTCHou a je to údaj o žijúcom človeku – nezisťuj ho.

**Doplnky (ck-pedigree):**
- **Soupis poddaných 1651:** edície Národního archivu sú voľne online aj pre menej známe kraje (na.gov.cz → Publikace →
  E-knihy). PDF môže byť zamknuté (AES): text vytiahne `pypdf` + `cryptography`; diakritika vyjde rozbitá (vlastné kódovanie
  fontu), hľadaj aj bez nej. Veľké panstvá majú len súhrnný súpis bez mien – nehľadaj tam.
- **Edície stredovekých prameňov a urbárov:** FONTES (pozri vyššie).

## Obete 2. svetovej vojny
- **Arolsen Archives** (collections.arolsen-archives.org): dokumenty o väzňoch, nútene nasadených a vysídlených. Vyhľadávanie
  v prehliadači, vstupné vyhlásenie musí odsúhlasiť používateľ.
- **Mauthausen – Raum der Namen** (raumdernamen.mauthausen-memorial.org): väzni zomrelí v Mauthausene, s dátumom a miestom
  narodenia aj úmrtia. Také údaje sú citlivé – na web len so súhlasom rodiny (`soukromi.md`).

## Priezviská dnes a DNA
- **Rozšírenie priezvisk dnes**: kdejsme.cz (počty nositeľov po okresoch). Rýchlo ukáže, či je priezvisko vzácne a kde
  sú jeho „hniezda“. Pri hľadaní vzdialených príbuzných vyškrtni vlastnú rodinu.
- **DNA** (len keď o to používateľ stojí, a je to jeho rozhodnutie): autozomálny test (MyHeritage, Ancestry) nájde bratrancov
  do ~5. kolena. **Y-DNA** (FamilyTreeDNA, Y-37 až Big Y) sa dedí po meči bez zmeny. Overí, či dve línie rovnakého
  priezviska majú spoločného predka, a pri nemanželskom dieťati môže zhoda s iným priezviskom ukázať otca. Kontakt so žijúcimi
  príbuznými vždy len cez používateľa.
Všetko, čo ide len v bádateľni, zapisuj do `data/archivni_dotazy.md` (archív, fond, inventárne číslo, čo hľadať).
