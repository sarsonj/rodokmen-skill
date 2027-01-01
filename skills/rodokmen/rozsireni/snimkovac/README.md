# Snímkovač

Malé rozšíření prohlížeče (Comet, Chrome, Edge), které **samo ukládá snímky matrik, jež si zobrazíš** na eBadatelně
SOA Praha (`https://ebadatelna.soapraha.cz/d/<kniha>/<snímek>`). Nemusíš pak posílat Claudovi snímky obrazovky:
Claude si uložené snímky přečte najednou a může najít souvislosti, které by ti při listování ušly.

Změny po verzích: [CHANGELOG.md](CHANGELOG.md). Při každém zvýšení verze tam přidej řádek.

## Co dělá
- Při listování na eBadatelně uloží každý nově zobrazený snímek **v plném rozlišení** (původní obrázek, ne snímek obrazovky)
  jako `<kniha>_<snímek>.jpg` a vedle něj malý soubor `.json` (adresa, číslo knihy a snímku, název knihy, čas, rozměry).
- Každý snímek uloží jen jednou. Přiblížení nic nespustí. Přepnutí na další snímek (šipkami, adresou) = nové uložení.
  Znovu otevřený snímek se neukládá podruhé.
- Ikona rozšíření ukazuje počet uložených dnes; v okénku (klik na ikonu) je přepínač **Ukládat: ZAP / VYP**.

- **Náhledy knihy z eBadatelny (od 0.25.0):** na záložce „Náhledy“ uloží z každé stránky, kterou si otevřeš, jeden přehled
  s čísly snímků do `<kniha>/_nahledy/<číslo knihy>_nahledy_0153-0160.jpg` (a `.json`). Podle něj se pozná, kde v knize jsou křty,
  oddaní a zemřelí. Skládá se jen z náhledů, které stránka už načetla; co se nenačetlo, v přehledu chybí a je v `.json` pod `chybi`.
  Když se náhled načte později, přehled se sám doplní. Stav ukazuje štítek vlevo dole;
  u stránky uložené dřív je zelený hned po otevření i s datem (od 0.25.1), na načtení nemusíš čekat. Listuješ vždy ty. Náhledy se nepočítají mezi
  uložené snímky a `snimky_import.py` je nechává na místě.

## Co NEDĚLÁ (důležité – pravidla projektu)
- **Nelistuje sám, nepředbíhá, nestahuje další snímky, nemá žádné smyčky.** Ukládá jen to, co jsi sám zobrazil.
- Neptá se archivu na nic navíc: kreslí z obrázku, který už stránka načetla (server o ukládání nic nepozná).
- Nic neposílá na internet. Vše jde jen na tvůj disk. Neukládá hesla ani cookies.
- Sám od sebe běží **jen na `ebadatelna.soapraha.cz`**. SOA Praha od 2. 11. 2026 zakazuje roboty a skripty; pasivní uložení
  toho, co zobrazuješ sám, je jediná cesta, kterou tam projekt používá. Rozšíření nikdy nepřidávej žádné automatické procházení.
- **Jediná výjimka je FamilySearch** (od 0.24.0, volba v panelu): na straně, kterou sis otevřel, jednou klikne na vlastní tlačítko webu „Stáhnout“.

## Jiné weby (zapíná se ručně, jen na tvé potvrzení)
**Upozornění, že se neukládá (od 0.27.0):** když ve známém archivu otevřeš snímek a web v tomhle prohlížeči není zapnutý (každý prohlížeč
si to pamatuje zvlášť), ukáže se dole červený štítek „✗ Snímkovač tu není zapnutý, nic se neukládá“. Stejně se ozve, když je Snímkovač
celý vypnutý nebo mu prohlížeč odebral povolení, a po zapnutí připomene F5. Křížek ho v té kartě zavře. V katalogu mlčí.
- Hlídané weby jsou v `manifest.json` u `hlidac.js`: MZA, SOA Třeboň, AHMP, SOA Litoměřice, ZA Opava, Vademecum, NÖ Landesarchiv,
  FamilySearch a Matricula. Nový web přidej i tam. Jinde upozornit neumí. Zkouška: `node tests/snimkovac/test_hlidac.mjs`.
- Štítek jen upozorňuje. Nic neukládá ani nezapíná a povolení k ukládání tím web nedostane.

Na jiném webu rozšíření nic neukládá, dokud ho tam sám nezapneš: otevři stránku, klikni na ikonu, v okénku zaškrtni
„Rozumím“ a klikni na **„Ukládat na tomto webu“**. Prohlížeč se pak jednou zeptá na oprávnění k tomu webu. Seznam webů a jejich stavu je v `weby.js`:
- **povoleno** – pravidla serveru pasivní ukládání nezakazují (sem se web přidává až po přečtení jeho `robots.txt` a podmínek
  užití; zatím je tu jen eBadatelna). Zapne se bez dalšího varování.
- **zakázáno** – server nástroje výslovně zakazuje; před zapnutím výzva, že tím porušuješ jeho pravidla.
- **neověřeno** (MZA a všechno ostatní) – výzva ukáže, co o pravidlech webu víme (u MZA: robots.txt nezakazuje,
  podmínky užití o ukládání mlčí, ale zakazují zveřejňování bez souhlasu), a bez tvého potvrzení se nic nezapne.
  Rozhodnutí i odpovědnost jsou tvoje.
- Zapnutí jde kdykoli vypnout stejným tlačítkem („Vypnout na tomto webu“).
- Funguje jen tam, kde je snímek **jeden velký obrázek** (min. 1200 px široký). Dlaždicové prohlížeče (MZA, SOA Třeboň, ARON,
  Porta fontium) **neumí** – ty chtějí složit dlaždice, to je odložené. Když obrázek pochází z jiného serveru než stránka,
  prohlížeč ho nedovolí přečíst a popup to ohlásí.
- Soubory z cizích webů jdou do `rodokmen-snimky/<název stránky>/`; import je dá do mezipaměti podle adresy obrázku a do
  rejstříku jako archiv `jiny` (kniha = web, snímek = otisk adresy).

## Dlaždicové prohlížeče (MZA Acta Publica a další s OpenSeadragonem)
Po zapnutí na webu (tlačítko „Zapnout na tomto webu“, u MZA s potvrzením) rozšíření ukládá **dlaždice, které prohlížeč
sám načetl** při tvém prohlížení, do úložiště rozšíření. Nic nestahuje navíc, samo nepřibližuje ani neposouvá.
- **Okénko Snímkovače** (klik na ikonu nebo **Alt+S**): nahoře přepínač ukládání. Pod ním **karta „tento web“** s jedním
  hlavním tlačítkem podle stavu (Ukládat na tomto webu / Uložit teď / Povolit focení …) a u dlaždicových prohlížečů
  pruhy pokrytí Přehled / Čtení / Záznam. Méně častá nastavení (hranice úrovní, smazat rozpracovanou stránku, zapomenout
  uložené) jsou v **Pokročilých**, ladicí nástroje (Analyzovat stránku, statistika) v **Pro ladění**.
- **Panel na stránce** (vlevo dole; tažením za tmavou hlavičku ho přesuneš, ▾ sbalí, ⚙ ukáže nastavení; poloha se pamatuje):
  - **Mapa stránky** v barvách úrovní; šedá = neviděno, červená = málo přiblíženo, modrý rámeček = co je vidět.
  - **Přehled / Čtení / Záznam** – cíl (zároveň legenda a pokrytí stránky). Cíl je **detail** = skutečné body obrazu na bod
    snímku, takže funguje stejně na každém PC bez ohledu na škálování Windows.
  - **Další pole ▸** přiblíží na první nehotové pole (jeden klik = jeden pohyb), **Uložit teď** uloží hned.
    Hotovo: „✓ Stránka hotová – můžeš na další“; sbalený panel ukazuje v hlavičce „4/6“.
  - **⚙**: jemné doladění cíle v % a výběr mřížky (auto podle cíle, bez mřížky, 2×1 … 3×3).
  - **Kalibrace:** každý archiv, prohlížeč a počítač potřebuje pro stejnou kvalitu jiné přiblížení (dlaždice ve stupních,
    škálování Windows). Dokud zvolená úroveň na webu není zkalibrovaná, **mřížka se neukazuje** a panel napíše
    „Kalibrace (záznam): přibližuj kdekoli na stránce, dokud místo tmavě nezezelená“. Jakmile zezelená, hodnota se
    **zamkne** pro tento web (✓) a mřížka se objeví. Další stránky ani rozmazané dlaždice na začátku ji nezmění;
    znovu ji nastavíš v ⚙ tlačítkem **Znovu kalibrovat …** (jen zvolená úroveň).
  - Když se nedaří fotit, žlutý pruh řekne proč a nabídne **Fotit teď**.
  - **Focení záložky** (AHMP): Chrome dovolí fotit buď po kliknutí na ikonu (Alt+S, platí do načtení další stránky),
    nebo trvale po jednorázovém povolení „Povolit focení“ (prohlížeč se zeptá na přístup ke všem webům; Snímkovač dál
    fotí jen archivy, které jsi povolil, a nic nikam neposílá).
- **Minimapa** vlevo dole: obdélník stránky, barvy podle nejlepšího uloženého přiblížení v každém místě –
  šedá nic, červená málo, **oranžová přehled** (čitelná jména), **světle zelená čtení**, **tmavě zelená záznam**;
  modrý rámeček = co je teď vidět. Pod ní „Přiblížení 45 %“ (100 % = plné rozlišení snímku) a kolik stránky je
  v přehledu, ve čtení a v záznamu.
- **Prahy** se nastavují v okénku. Výchozí **přehled 25 %, čtení 50 %, záznam 75 %** plného rozlišení – změřeno na MZA
  (14. 11. 2026, Velký Újezd sn. 70): při 25 % jsou jména čitelná, při 50 % skoro jako v plném rozlišení, 12,5 % už
  nestačí; na AHMP (HOS N11 sn. 97) je při 58 % drobné písmo měkké, při 70–80 % ostré → záznam (zápis, který se bude
  přepisovat do rodokmenu) od 75 %.
  Plné rozlišení (100 %) jen u těžko čitelných míst; 50 % potřebuje 4× méně dlaždic než 100 %, 25 % 16× méně.
- Dlaždice zůstávají i po zavření prohlížeče: když se na stejnou stránku vrátíš jindy a přiblížíš jiné místo,
  **snímek se doskládává**.
- **Ukládá se samo:** asi 8 s po posledním přiblížení, při přechodu na jiný snímek a při zavření stránky se snímek
  poskládá a uloží do `rodokmen-snimky/<kniha>/<detail>_<snímek>.jpg`. Každý kus stránky je v nejlepším rozlišení,
  jaké jsi kdy viděl (dlaždice mají pevné místo v mřížce, takže do sebe zapadnou); zbytek je rozmazaný z hrubší
  úrovně, místa bez dlaždic bílá. Další uložení soubor přepíše úplnější verzí. Pod minimapou je „uloženo 14:43“.
- Ty jen listuješ a přibližuješ, kde potřebuješ. Výřezy k osobám si Claude udělá sám z uloženého snímku.
  Když bude potřebovat místo ostřeji, řekne ti třeba „snímek 70, přibliž pravý dolní roh, až na minimapě zezelená“.
- Tlačítko „Uložit teď“ a v části „Pro pokročilé“ uložení výřezu a „Přejít na výřez“ (souřadnice od Clauda) jsou jen záloha.
- Při přiblížení se načítají **jen dlaždice toho, co je vidět**, ne celá stránka. Celou stránku v plném rozlišení
  bys musel projet posouváním – u MZA to zbytečně čerpá denní limit (asi 45 snímků na IP, počítá se i přibližování).
  **Doporučení: ukládej vždy celou stránku, ne jen řádek se zápisem** – celou stránku aspoň
  ve **čtení** (u MZA kvůli limitu stačí **přehled**), zápis navíc v **záznamu**. Celá stránka ukáže sousední zápisy,
  začátek roku a vsi a dá se k ní vrátit bez dalšího stahování.
- **Od 0.16.3:** při procházení polí se snímek skládá a ukládá **až po posledním poli** (dřív po každém poli, to brzdilo);
  jinak po 45 s klidu, při přepnutí snímku nebo odchodu. Na pole tedy nečekej na „Uloženo“, stačí počítadlo polí.
  **Stav pro Clauda skriptem:** `document.querySelector('[data-snimkovac-mapa]').dataset` → `snimek`, `pole` („3/6“),
  `ulozeno` (čas), `uklada` („1“ = čeká na uložení), `plne` („1“ = celá strana v plném rozlišení), `plneProcent`, `skok`, `verze`.
  **MZA – snímek, na který stránka skočila sama** (chybný konec adresy `?image=…`, prohlížeč otevře snímek 1): Snímkovač ho
  sám neuloží a „drž pohled“ na něm nepřibližuje; panel ukáže ⚠ a `skok`. Oprav adresu (konec jména se v knihách liší).
  **„nenačteno N“** v patičce = server dlaždici nevrátil (síť, 403). Dlaždice, které prohlížeč archivu zrušil sám při rychlém
  listování („Image load aborted“), se už jako chyby nepočítají.
- **Archiválie v eBadatelně (od 0.28.0)** – pozemkové knihy, kroniky, urbáře (adresa `/a/<číslo>/<snímek>`): ukládají se snímky i přehledy náhledů
  do složky `archiválie <číslo>` (dřív `kniha <číslo>`, staré složky zůstávají). Matriky a archiválie se číslují zvlášť, proto číslo samo nestačí.
  Název je v `.json`, když jsi u knihy aspoň jednou otevřel „Popis archiválie“ nebo „Náhledy“. Zkouška: `node tests/snimkovac/test_archivalie.mjs`.
- **Od 0.21.3** panel u archivů, které se fotí z obrazovky (AHMP, SOA Litoměřice), pozná stránku zmenšenou v prohlížeči (Ctrl a minus) a řekne „Stiskni Ctrl+0“. Dřív kalibrace nikdy nezezelenala.
- **Od 0.21.7** (AHMP): nefotí dvakrát přes sebe (panel Snímkovače a ovládání archivu se už nedostanou do snímku) a fotku s víc než 30 % černé neuloží nikdy.
- **Od 0.21.6** (AHMP): při rychlém přechodu na jinou stranu se už nevlepí kus předchozí strany. Dokud archiv neukáže vybranou stranu, Snímkovač nefotí.
- **Od 0.21.5** (AHMP): po rychlém přiblížení se počká, až se strana dočte. Místa, která prohlížeč ještě nenačetl, jsou úplně černá; taková fotka se neuloží a zkusí se znovu po 1,5 s, nejvýš 4× na jeden pohled.
- **Od 0.21.4** (AHMP): rozměr snímku se po přepnutí ověřuje podle náhledu (dřív se strany na šířku ukládaly podle rozměru obálky bez pravé poloviny), každý pohled se fotí jednou místo dvakrát (méně problikávání), celá černá fotka se neuloží a kousky se starým špatným rozměrem se zahodí.
- **Od 0.21.2** se strana uloží i při rychlejším přepnutí: po 15 s klidu (dřív 45 s), a když se to nestihne, hned po otevření další
  strany ve stejné kartě. Úplně poslední strana potřebuje 15 s klidu nebo „Uložit teď“.
- **Od 0.21.1** drží tlačítka panelu stálou výšku (dřív je kratší text pod nimi posunul o řádek a kliknutí je minulo) a v SOA Třeboň
  zůstane výřez z adresy `…/<kniha>/<snímek>/<x>/<y>/<zvětšení>/0` (dřív ho Snímkovač po 1,5 s vrátil na celou stranu).
- **Od 0.21.0 – je uložená celá strana v plném rozlišení?** V `.json` je `plne: true`, když má aspoň 98 % strany škálu ≥ 0,75
  (na MZA tedy plný stupeň 1); v `pokryti` jsou `plne_procent` a `nejmensi_skala`. Pole `skala` samo nestačí, je to jen
  nejlepší kousek strany. Panel při cíli „Čtení“ napíše, kolik procent strany je v plném rozlišení; plné se dosáhne cílem
  **Záznam** a tlačítkem „Další pole“ (jeden klik = jeden pohyb, nic se neprochází samo).
  Kontrola souborů: `python3 -I tools/snimkovac_kontrola.py --dnes`. Slepené snímky dvou stran příznak nepozná.
- **Po obnovení rozšíření (↻ v chrome://extensions) vždy F5 na stránce archivu** – starý skript se sám odpojí a panel zmizí.
  **Od 0.16.4:** „Držet pohled“ nepřenese výřez menší než 2 % stránky ani přiblížení přes 2× plné rozlišení a přechod na pole
  (Zoomify: AHMP, Třeboň) nepřiblíží víc než 2×; po focení záložky se panel a ovládání archivu ukážou vždy (i když focení selže).
- Soubory: `rodokmen-snimky/<kniha>/<detail>_<snímek>.jpg` (+ `_vyrez_x0_y0_x1_y1`). Importér dá poskládaný snímek
  do mezipaměti a rejstříku (archiv `mza`, kniha = číslo z adresy `detail/<id>`); výřezy nechá ve složce pro Clauda.
- **Počítadlo pro denní limity:** pod minimapou a v okénku je „Dnes: 12 snímků, 840 dlaždic ze serveru (31 MB)“,
  kolik šlo z mezipaměti prohlížeče (to server nevidí) a chyby načtení s časem první chyby. Počítá se ze záznamů
  prohlížeče o stažení, nic se neposílá ven. Odkaz „Uložit přehled počítadla pro Clauda“ uloží historii (60 dní) do
  `_analyza/pocitadlo_<datum>.json` – z ní zjistíme, kde je opravdový limit MZA (poznámky projektu uvádějí asi 45 snímků).
- **Podmínky MZA:** snímky jsou k prohlížení; **zveřejňovat je (i na rodinném webu) bez písemného souhlasu MZA nesmíš.**

## Minimapa: přesun, skrytí, orazítkování
- Mapu přesuneš tažením za lištu „Snímkovač“, tlačítko **–** ji skryje (zůstane jen lišta). Poloha se pamatuje pro každý web.
- **drž** (zapnuto = „drž ✓“): po otevření dalšího snímku nastaví jednou stejné přiblížení a stejné místo jako na
  minulém snímku (třeba pole 1 mřížky). Bez „drž“ (nebo když ještě žádný pohled zapamatovaný není) ukáže celou stránku,
  pokud ji archiv otevřel přiblíženou (AHMP otevírá vpravo dole na největší přiblížení). Stane se to asi 1,5 s po otevření
  a jen když jsi mezitím sám nic neposunul ani nepřiblížil. Vypneš ho kliknutím; volba se pamatuje pro každý web.
- **Mřížka auto** (první volba tlačítka mřížky): vedle tlačítka je políčko s **cílovým přiblížením** (výchozí 76 %, tedy
  těsně nad záznamem; pamatuje se pro každý web). Rozšíření samo spočítá, kolik polí je potřeba, aby každé vyplnilo
  obrazovku přesně v tomto přiblížení, a **klik na pole přiblíží přesně na cíl** – nemusíš ladit kolečkem.
  Počet polí závisí na velikosti okna prohlížeče: čím větší okno (celá obrazovka F11, schovaný panel náhledů), tím méně
  polí. AHMP dvojstrana 4000×3000 při 76 % v okně 1537×794 = 3×4 pole.
- **Mřížka** (tlačítko na liště: vyp → 2×1 → 1×2 → 2×2 → 2×3 → 3×2 → 3×3, vždy sloupce × řádky; 2×1 = levá a pravá polovina (AHMP); vyber tu, kde jedno pole
  zhruba vyplní obrazovku v přiblížení pro čtení – u dvojstrany na širokém monitoru bývá nejlepší 2×3): mapa se rozdělí na pole s čísly. Pole, které už máš celé aspoň
  ve čtení, dostane ✓, v záznamu ✓✓; pod mapou je „Pole: čtení 3/4, záznam 1/4“. **Klik na pole na mapě** přiblíží prohlížeč na to pole
  (s malým překryvem) – jedno přiblížení na jedno tvoje kliknutí, jako bys přiblížil ručně. Tempo určuješ ty:
  počkej, až se pole vykreslí a na mapě zezelená, pak klikni na další. Rozšíření samo nikam nepřechází
  (pravidelné automatické procházení by server mohl vyhodnotit jako robota).

## Fronta ZIPů z eBadatelny (od 0.17.0)
Server eBadatelny pustí jen jedno stahování naráz (další vrátí chybu 500). Fronta ti hlídá, kdy ZIP doběhl, a přichystá
další knihu. **Stahování spouštíš vždy ty kliknutím**.
1. Otevři stránku knihy (`https://ebadatelna.soapraha.cz/pages/MatrikaPage/matrikaId/<id>`), vpravo dole je panel (tažením za zelené záhlaví ho přesuneš, poloha se pamatuje)
   „Snímkovač – fronta ZIPů“. Klikni **Do fronty** a kartu nech otevřenou. Tak přidej nejvýš 5 knih.
2. První kniha je hned na řadě: Snímkovač přepne na její kartu, otevře „Popis knihy“, zeleně orámuje
   **Stáhnout knihu jako ZIP**, pípne a ukáže oznámení systému. Klikneš ty.
3. Když ZIP doběhne, Snímkovač počká 10 s a stejně přichystá další knihu.
4. Klik na „Stáhnout“ u jiné knihy, zatímco se ještě stahuje, Snímkovač zadrží a napíše, na co čekáš (jinak by přišla chyba 500).
5. Když stahování selže (500, přerušení, odhlášení), fronta **stojí**. Nic se neopakuje samo, pokračuješ tlačítkem **Pokračovat**.

**Počítadlo ZIPů (od 0.22.0):** archiv dovolí 1 ZIP naráz a nejvýš **5 ZIPů za 24 hodin** (počítá se zpětně, ne do půlnoci; do 30. 12. 2026 jich bylo 10).
Panel nahoře ukazuje „Zbývá X z 5 ZIPů · další místo: HH:MM“ a upozorní, když se ZIP ještě stahuje nebo je limit vyčerpaný. Počítadlo samo
nic neblokuje (zadržení druhého kliknutí z bodu 4 platí dál). Čas se bere od konce stahování. Kliknutí, po kterém se do 10 minut nic
stahovat nezačalo, se nepočítá; přerušené stahování ano. V „Stažené ZIPy za 24 h“ jde záznam odebrat křížkem nebo přidat ZIP stažený jinde.
Každý prohlížeč počítá zvlášť. Počítadlo je v `chrome.storage.local`, zavření prohlížeče ho nesmaže.

**Hranice:** do fronty přidáváš ty a na stažení klikáš ty. Rozšíření nic nestahuje samo, nečte přihlášení ani cookies
a nevolá odkazy `…-downloadZip`. Běží jen v otevřených kartách: zavřená karta z fronty zmizí a zavřením prohlížeče
se fronta smaže. SOA Praha od 13. 11. 2026 omezuje automatizované nástroje, proto rozšíření jen upozorní a samo neklikne.
Claude frontu neovládá. ZIPy se ukládají do složky stahování prohlížeče; rozbalit je jde potom zvlášť.

## AHMP a jiné focené weby: přiblížení (od 0.22.1)
- Kalibrace se tu nedělá. Pole se počítá z té části prohlížeče, kterou je v okně opravdu vidět, a nikdy nevyjde pod zvolený cíl
  (dřív mohlo vyjít na 73,7 %, jenže tmavě zelená je od 74,5 %).
- „Držet pohled mezi snímky“ vrací přesně stejné přiblížení a počká, až archiv novou stranu opravdu ukáže.
- Když se rozšíření obnoví (⟳) a stránka ne, panel nahradí červená hláška „Snímkovač se odpojil a teď NEUKLÁDÁ. Stiskni F5.“ (od 0.22.2).
- Černé kousky uložené staršími verzemi se při otevření strany jednou smažou (víc než 5 % úplně černé). Pole pak stačí vyfotit znovu.

## SOA Praha: uloženo, nebo neuloženo (od 0.23.0)
- Vlevo dole je pořád vidět stav zobrazeného snímku: zeleně „✓ Snímek 23 je uložený“, červeně „✗ Snímek 23 NENÍ uložený“ s důvodem.
- Snímek uložený dřív pozná hned, i s datem. Řídí se vlastním seznamem; když soubor z disku smažeš, pořád ho bere jako uložený.
- Po obnovení rozšíření (⟳) ukáže „Snímkovač se odpojil a NEUKLÁDÁ – stiskni F5“.

## SOA Třeboň: nenačtená místa (od 0.22.3)
- Pohled, ve kterém kus strany ještě chybí, se neuloží. Panel napíše „Strana se ještě načítá, zatím neukládám“ a zkouší to sám asi 2 minuty.
- Skutečný černý okraj skenu se ukládá normálně. Kontroluje se průhlednost plátna, ne barva.
- Stranu s černým obdélníkem uloženou starší verzí spravíš takto: otevři ji, v okénku klikni na „Smazat rozpracovanou stránku“ a nech ji načíst znovu.

## Bez bubliny stahování
Snímkovač ukládá na pozadí: na dobu ukládání vypne bublinu „stahování“ prohlížeče (oprávnění `downloads.ui`)
a asi 1,5 s potom ji zase zapne. Uložené soubory jsou dál v seznamu stahování (Ctrl+J). Když si v té krátké chvíli
stáhneš něco jiného, bublina se pro to taky neukáže. Prohlížeč, který to neumí, bublinu ukazuje dál.

## AHMP – Praha Publica (katalog.ahmp.cz, digi.ahmp.cz)
- Prohlížeč Zoomify jako v Třeboni, ale dlaždice jdou z jiného serveru (images.ahmp.cz) a stránka je nesmí číst.
  Snímkovač proto ukládá **snímek viditelné části záložky** (jako snímek obrazovky): po ustálení pohledu na chvilku
  skryje minimapu, vyfotí záložku a vyřízne z ní stránku snímku. Nic se nestahuje. Dál platí minimapa, mřížka,
  „drž“ i skládání – jen rozlišení je dané obrazovkou, takže pro čtení stačí 2×1 nebo 1×2, pro záznam 2×2.
- Funguje jen v **aktivní záložce** (snímek obrazovky jde jen z toho, co je vidět). Kdyby minimapa hlásila
  „snímek obrazovky nepovolen“, klikni na ikonu Snímkovače (prohlížeč tím dá jednorázové povolení té záložce).
- **Pravidla:** robots.txt obou katalogů zakazuje všem robotům celý web; podmínky online katalogu o nástrojích nic
  neříkají. Badatelna AHMP dovoluje kopie vlastním zařízením pro osobní studijní potřebu. Proto je AHMP vedené jako
  neověřené: zapnutí chce zaškrtnout „Rozumím“. Snímky jen pro vlastní bádání.

## Digitální badatelna: nový katalog AHMP, SOA Litoměřice, ZA Opava (od 0.20.0)
- Nový Archivní katalog AHMP (digi.ahmp.cz/pragapublica, od 1. 12. 2026), SOA Litoměřice (digi.soalitomerice.cz)
  a ZA Opava (digi.archives.cz) jsou stejný software: prohlížeč Zoomify, dlaždice z obrázkového serveru archivu.
  Ukládá se jako u AHMP výše – snímek viditelné části záložky (aktivní záložka, klik na ikonu, když chybí povolení).
- Snímek pozná Snímkovač podle svazku (myEntityUuid / entityDetail / vysledekDetail) a čísla snímku (výběr snímku
  nebo `imageNumberSeparate` v samostatném prohlížeči `showZoomifySeparate`); kniha se jmenuje „AHMP / SOAL / ZA Opava
  + signatura“. Při listování se adresa nemění – když číslo snímku chybí, rozliší snímky cesta obrázku.
- **Pravidla:** všechny tři archivy zakazují nebo omezují automatizované prohlížení (AHMP výslovně i „AI nástroje“).
  Prohlížej sám, ručním tempem a jen potřebné snímky. Litoměřice
  po desítkách rychlých kroků zablokují aplikaci na 30 minut, Opava občas chce CAPTCHU (řeší uživatel).

## FamilySearch (od 0.24.0)
- Otevři stranu v prohlížeči snímků, klikni na ikonu, zaškrtni „Rozumím“ a zapni ukládání. Potom **obnov stránku (F5)**: rozměr strany
  se dá zjistit jen při jejím načítání.
- **Stažení tlačítkem webu** (výchozí, volba v panelu): když stranu otevřeš a asi 3 sekundy na ní zůstaneš, Snímkovač jednou klikne na
  tlačítko „Stáhnout“, které má FamilySearch, a soubor pojmenuje a uloží mezi ostatní snímky. Dostaneš celou stranu, nic se neskládá.
  Nelistuje, stejnou stranu nestáhne dvakrát (znovu až po „Zapomenout“ v Pokročilých), po dvou neúspěších přestane sám klikat. Když se web na něco ptá
  (podmínky, přihlášení), nechá to na tobě. Prohlížeč se může jednou zeptat, jestli web smí stahovat víc souborů.
- **Velký štítek dole uprostřed** (od 0.24.1): zeleně „✓ Strana 3 JE stažená“ i s datem, červeně „✗ Strana 3 NENÍ stažená“ s důvodem, modře
  „zatím není stažená / stahuji“, žlutohnědě když je potřeba něco potvrdit. Stranu staženou dřív pozná hned po otevření. Řídí se vlastním
  seznamem; když soubor z disku smažeš, pořád ji bere jako staženou (napraví „Zapomenout“).
- **Složka podle knihy** (od 0.25.2): `FamilySearch 100000000`. Když stranu otevřeš přes sbírku a číslo knihy na stránce není, složka se
  jmenuje podle značky knihy z adresy, např. `FamilySearch ABCD-123`. Dřív měla každá taková strana vlastní složku `FamilySearch 3_1_…`.
- **Ruční stažení** (od 0.25.4): když na „Stáhnout“ klikneš sám, Snímkovač soubor pojmenuje a uloží mezi ostatní, i po dvou neúspěších.
- **Po načtení nové verze rozšíření** je v otevřené kartě starý odpojený skript. Od 0.25.4 to hlásí červený štítek „Snímkovač se odpojil a NESTAHUJE“: stiskni F5.
- Když se stažení nepovede, štítek od 0.25.4 rozliší, jestli web nic neposlal, nebo stranu poslal a soubor neuložil prohlížeč.
- Když FamilySearch stažení u strany nedovoluje (tlačítko je šedé), Snímkovač ji neuloží ani nesloží.
- **S vypnutou volbou** se strana skládá z toho, co vidíš. Pro dobře čitelný snímek ji přibliž a posouvej, dokud mapa nezezelená. Tlačítko „Další pole“ tu není
  a pohled se nedrží, prohlížeč FamilySearch se zvenku ovládat nedá.
- Dlaždice jsou z jiného serveru. Když je stránka nedovolí přečíst, Snímkovač fotí obrazovku (stejně jako u AHMP, chce povolení focení).
- Otočenou stranu neukládá, panel to řekne.
- Soubory: `rodokmen-snimky/FamilySearch <číslo skupiny snímků>/<číslo skupiny>_<strana>.jpg`, název knihy a adresa jsou v .json.
- Pravidla webu: stahovat jen pro osobní nekomerční potřebu, ne hromadně, nezveřejňovat bez svolení. Listuj sám a stahuj
  jen strany, které potřebuješ; kde FamilySearch stažení nenabízí, neukládej ani Snímkovačem.

## Matricula Online (rakouské a další matriky)
- Prohlížeč Matriculy si stáhne **celý snímek najednou** (žádné dlaždice). Snímkovač ho po zobrazení uloží celý
  v plném rozlišení – nemusíš nic přibližovat ani používat mřížku.
- Zapnutí: ikona → **Zapnout na tomto webu** → **obnov stránku (F5)**. Snímek, který byl otevřený už před zapnutím,
  se zachytí až po obnovení nebo přechodu na další snímek.
- Ukládá se do `rodokmen-snimky/Matricula <farnost> <signatura>/<farnost>_<signatura>_<snímek>.jpg` a `.json`
  (číslo snímku = `?pg=` v adrese, název stránky v knize, např. „03-Taufe_0187“, a původní adresa obrázku).
- **Odznak vlevo dole (od 0.18.4)** trvale ukazuje stav právě otevřeného snímku: modrá „čekám na načtení“,
  žlutá „ukládám…“, zelená „✓ Snímek N uložen“ / „už máš uložený“, červená „NEULOŽENO“ (když se snímek do 15 s
  nezachytí nebo uložení selže – obnov stránku F5 nebo v Snímkovači „Uložit znovu“). Při listování se mění s `?pg=`.
- **Pravidla:** snímky jsou pod licencí CC BY-NC-ND 2.0 – pro vlastní bádání v pořádku; zveřejnit jen nekomerčně,
  s uvedením zdroje (odkaz) a s informováním archivu. robots.txt zakazuje automatické procházení stránek snímků –
  listuj jen ručně, jako dosud.
- Import: `tools/snimky_import.py` je zapíše do mezipaměti (`matricula/<diecéze>/<farnost>/<signatura>/snNNNN.jpg`)
  a do rejstříku jako archiv `matricula`, kniha `<diecéze>/<farnost>/<signatura>`.

## Národní archiv – Vademecum (vademecum.nacr.cz, od verze 0.19.0)
- Stejná platforma jako AHMP Praha Publica (Zoomify, odkaz `permalink?xid=…&scan=…`), ale dlaždice jdou ze stejného
  serveru, takže se snímek **skládá z toho, co prohlížeč vykreslil** (jako v Třeboni), ne ze snímku obrazovky.
  Vyzkoušeno 7. 12. 2026: Matriky židovských náboženských obcí, inv. č. 1665 – 4 snímky (5320 × 3547 px), bez chyb.
- Složka knihy: „NA inv. č. … (název fondu)“ nebo „NA č. pom. 1316 (JOSEFSKÝ KATASTR 1785 - 1875)“, soubor
  `<značka>_<název>_<snímek>.jpg` (do 0.25.4 `<xid>_<snímek>.jpg`); číslo snímku je z výběru stran prohlížeče.
- **Oprava 0.25.5 (30. 12. 2026):** když prohlížeč snímků nezačíná v levém horním rohu okna (nad ním je lišta archivu),
  Snímkovač počítal výřez posunutý, narazil na prázdné místo a pořád hlásil „Strana se ještě načítá, zatím neukládám“.
  Teď počítá od rohu prohlížeče. Dál: do `.json` se nezapisují dočasné kódy z adresy (`_sourcePage`, `__fp`); po výběru
  jiného čísla se starý obraz neuloží pod nové; při návratu na uloženou stranu panel ukáže „Uloženo“ s datem.
- **Stálý odkaz:** při listování je v adrese `PaginatorMedia.action`, kde stálý odkaz není. Snímkovač ho zná, jen když jsi
  knihu v tomto prohlížeči aspoň jednou otevřel přes `permalink?xid=…` (pak si ho pamatuje). Jinak má `.json`
  `adresa_trvala: false` a adresa nemusí později fungovat; snímek určí kniha, číslo a cesta obrázku v poli `obraz`.
- Zkouška bez archivu: `node tests/snimkovac/test_vademecum.mjs` (napodobená stránka na tomto počítači).
  (Do verze 0.18.4 se všechny snímky ukládaly pod jedním jménem „vademecum permalink“ a přepisovaly se.)
- **Pravidla:** robots.txt zakazuje všem robotům celý web; podmínky užití nenalezeny → web je „neověřený“, zapíná se
  jen tvým potvrzením. Listuj ručně, ukládá se jen to, co sám zobrazíš.

## NÖ Landesarchiv (noela.findbuch.net, od verze 0.26.0)
- Archiv načte celý snímek najednou do skrytého obrázku. Snímkovač ho uloží celý, nemusíš přibližovat ani posouvat.
- Zapnutí: ikona → zaškrtnout souhlas → **Ukládat na tomto webu** → **F5**. Vlevo dole je trvalý odznak: „Čekám, až archiv načte
  snímek…“ (běžně 6–15 s), „✓ Snímek N uložen“, nebo červeně „✗ Snímek NENÍ uložený“.
- Ukládá se do `rodokmen-snimky/NÖLA KG_Stockerau_032-042/KG_Stockerau_032-042_<snímek>.jpg` a `.json`.
- **Číslo snímku** je z adresy obrázku (`count`) a srovnává se s názvem v seznamu („…_00001“). Když se srovnat nedá, odznak připíše
  „číslo porovnej se seznamem“ a `.json` má `cislo_podle_nahledu: false`.
- **Pravidla:** robots.txt zakazuje robotům hledání i snímky → listuj ručně a jen potřebné snímky. Zkouška bez archivu:
  `node tests/snimkovac/test_noela.mjs`.

## SOA Třeboň (prohlížeč Zoomify ve vloženém rámu)
Po zapnutí na `digi.ceskearchivy.cz` funguje stejně jako u MZA (minimapa, prahy, samo se ukládá, doskládává se).
Adresy dlaždic jsou tu zašifrované, proto se neberou dlaždice, ale **to, co prohlížeč vykreslil**: když se pohled
ustálí (asi 1,5 s a znovu po 5 s, kdyby se dokreslovalo), uloží se viditelná část plátna i s polohou na snímku.
Nic se nestahuje navíc. Číslo snímku se bere z prohlížeče („Snímek 43“); trvalý odkaz portálu má číslo o jedna
větší (`/2231/44`). Kniha se jmenuje podle titulku stránky („Bílsko 12 1811-1895“).
Pozor: u Třeboně každé otevření snímku stáhne dlaždice znovu – na snímku přibliž vše, co potřebuješ, najednou.

## MZA ARON (od 0.18.0)
ARON (`www.mza.cz/aron/…`, lánové rejstříky, rektifikační akta) má OpenSeadragon schovaný uvnitř své aplikace, takže ho
háček nenajde. Od 0.18.0 si Snímkovač vezme dlaždice DeepZoom (`iipsrv.fcgi?Deepzoom=…_files/…`) a popis `.dzi` přímo
z odpovědí a obrázků, které stránka sama stáhla (nic navíc nestahuje; dlaždice ARON jsou obyčejné obrázky, popis .dzi přes XHR). Přiblížení a výřez pohledu (minimapa, pole podle přiblížení) se počítají z toho, kam stránka dlaždice kreslí; „Přejít na výřez“ v ARONu nefunguje.
Zapnout jako u Acta Publica: „Zapnout na tomto webu“ na `www.mza.cz`, pak stránku obnovit (F5).

## Analýza stránky (pro nové badatelny)
Tlačítko **„Analyzovat stránku“** v okénku funguje na kterémkoli webu (i nepovoleném) a uloží zprávu
`rodokmen-snimky/_analyza/<web>_<čas>.json`. Claude z ní pozná, jak daná badatelna snímky zobrazuje, a napíše pro ni úpravu.
Ve zprávě je:
- velké obrázky, plátna (`canvas`), typ prohlížeče snímků (OpenSeadragon, Zoomify, Leaflet, IIIF, DeepZoom …),
- vzory adres obrázků a dlaždic, které si stránka **už sama stáhla** (ze záznamu prohlížeče, žádný nový dotaz),
- výběry a pole s čísly snímků, texty v horní liště (název knihy), odkazy na podmínky užití,
- **robots.txt** webu: jestli zakazuje tuto stránku všem robotům, jestli žádá pauzu mezi dotazy a jestli jmenovitě
  zakazuje AI roboty (např. PerplexityBot, ClaudeBot). Shrnutí se ukáže hned v okénku.

Projde i vložené rámy stránky (SOA Třeboň má prohlížeč v rámu) a u každého plátna zjistí, jestli ho rozšíření
smí přečíst (obraz z cizího serveru bez povolení CORS přečíst nejde – pak se snímek uložit nedá). U prohlížeče Zoomify
(SOA Třeboň, ZA Opava, SOA Litoměřice) zapíše rozměry snímku a dlaždic.

Jediný dotaz na server navíc je načtení `/robots.txt` (jednou, po kliknutí). Z adres se mažou hodnoty parametrů
(mohou v nich být přístupové tokeny), cookies se nečtou. Složku `_analyza` importér přeskakuje.
robots.txt je jen dobrovolná dohoda pro automatické procházení webu; co smí uživatel s rozšířením a se snímky, říkají
podmínky užití nebo badatelský řád archivu – ty si přečti zvlášť (odkazy na ně jsou ve zprávě).

## Instalace (Comet / Chrome), jednou
1. Otevři `chrome://extensions` (v Cometu stejně).
2. Vpravo nahoře zapni **Režim pro vývojáře**.
3. Klikni **Načíst rozbalené** a vyber složku `nastroje/snimkovac` z projektu Rodokmen.
4. Rozšíření se objeví v seznamu. Připni si ho z ikony skládačky u adresního řádku (ať vidíš počítadlo a přepínač).
5. Nastavení prohlížeče → Stahování: **vypni „Před stažením se zeptat, kam soubor uložit“**, jinak bude vyskakovat okno u každého snímku.

Po změně souborů rozšíření v `chrome://extensions` klikni na kulatou šipku (obnovit) a stránku archivu načti znovu.
Každá úprava zvyšuje číslo verze – je vidět v `chrome://extensions` a dole v okénku rozšíření, takže poznáš, že máš novou.
Povolené weby (MZA aj.) si rozšíření po obnovení samo zaregistruje znovu.

## Jak to vyzkoušet
1. Otevři libovolný snímek na eBadatelně, např. `https://ebadatelna.soapraha.cz/d/<id>/<snímek>`.
2. Počkej, až se snímek načte (pár sekund). Na ikoně rozšíření naskočí číslo 1.
3. Ve složce **Stažené / rodokmen-snimky / <název knihy> /** je `<id>_<snímek>.jpg` a `.json`.
4. Šipkou přejdi na další snímek: číslo naskočí na 2. Vrať se na předchozí: číslo se nezmění.
5. V okénku přepni na **VYP**: další snímky se neukládají.

Název knihy se bere z hlavičky stránky (poslední část za „/“, např. „Benešov 58“). Pokud ji rozšíření nenajde, složka se
jmenuje `kniha <číslo>`; snímky to nerozbije. Napiš, ať se výběr názvu doladí.

## Předání Claudovi
V projektu spusť (nebo to nech udělat Clauda):

```
python3 -I tools/snimky_import.py
```

Skript projde `~/Downloads/rodokmen-snimky`, uloží snímky do sdílené mezipaměti (`tools/cache.py`, pak je najde
`cache.py najdi <adresa>` i `tools/ebadatelna.py`), zapíše řádky do rejstříku `data/snimky.tsv` (stav `nejisty` =
uloženo, ještě nepřečteno) a zpracované soubory přesune do `_importovano/`. Jiná složka: `… snimky_import.py <složka>`;
jen náhled: `--nahled`; nechat soubory na místě: `--nechat`. Uložené snímky jsou JPEG překódovaný z canvasu (kvalita 92),
ne bajt po bajtu původní soubor.

## Odloženo na později
- **ZA Opava**, SOA Litoměřice (Zoomify bez rámu?) a další prohlížeče (IIIF …): nejdřív „Analyzovat stránku“.
- Sdílený rejstřík přečtených zápisů pro jiné badatele (mimo tento repozitář): do veřejného rejstříku patří jen přečtené
  zápisy a čísla snímků, **ne obrázky**.
