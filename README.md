# Rodokmen – plugin pro Claude Code a Codex

![Rodokmen z matrik a rodinný web – vějíř předků, mapa a zajímavosti](docs/banner.jpg)

Rodokmen vás v Claude Code i Codexu provede **od rodinných vzpomínek přes digitalizované matriky až k rodinnému webu** s vějířem předků, mapou, příběhem rodu a výřezy původních zápisů s přepisem a překladem. Nemusíte umět programovat ani mít zkušenosti s genealogií. Vy znáte svou rodinu a rozhodujete, aplikace se stará o technickou část.

Vznikl při skutečném hledání předků jedné rodiny.

**Autor a správce:** Jindřich Šaršon ([sarsonj@gmail.com](mailto:sarsonj@gmail.com), [GitHub](https://github.com/sarsonj))

**Aktuální verze: 0.13.1 (vydána 22. 12. 2026).** Skill se průběžně vyvíjí – opravuji chyby a doplňuji postupy pro další archivy
podle toho, na co narazíte vy. Jak aktualizovat, najdete v části [Aktualizace](#aktualizace), přehled změn
po verzích v [CHANGELOG.md](CHANGELOG.md).

[Návod k instalaci pro Claude Code i Codex](#instalace). Od verze 0.13.1 je podpora Codexu zkušební. Kde se dál píše o Claudovi, platí to i pro Codex, pokud není uvedeno jinak.

> **Než začnete**
>
> Tento skill **nenahrazuje genealoga** ani zkušeného badatele. Je to pomůcka, která umí rychle projít hodně matrik.
> Umělá inteligence ale dělá chyby: špatně přečte jméno, splete si dva Jany ze stejné vsi nebo spojí rodiny, které
> k sobě nepatří. Skill se tomu snaží bránit – u každého údaje je zdroj a výřez původního zápisu, údaje se navzájem
> kontrolují a nejisté věci jsou označené. Za správnost rodokmenu ale ručíte vy. Používáte ho na vlastní odpovědnost.
>
> Projekt vznikl i jako **test toho, kam současná AI dosáhne**. Chtěl jsem zkusit úkol, který je opravdu těžký:
> kurrent, latina, zkratky farářů, stejná jména a dlouhé řetězce závěrů. Výsledky mě překvapily, ale nejsou to
> výsledky profesionála.
>
> Kdo potřebuje rodokmen, na který se dá spolehnout (dědictví, publikace, sporné případy), nebo se zasekne na místě,
> kam matriky nestačí, ať se obrátí na genealoga. Začít můžete u
> [České genealogické a heraldické společnosti](https://www.genealogie.cz) (Praha a pobočky po Čechách) nebo
> u [Moravské genealogické a heraldické společnosti](https://www.mghs.cz) (Brno). Obě pořádají kurzy a přednášky
> a mají knihovnu. Rodokmen ze skillu, kde je u každého údaje zdroj a snímek, může genealogovi posloužit jako dobrý
> podklad.
>
> **Jste genealog nebo zkušený badatel?** Budu rád za kritiku. Když uvidíte chybu v postupu, ve čtení nebo v tom,
> co skill radí, [založte issue](https://github.com/sarsonj/rodokmen-skill/issues) nebo mi napište. Vaše zkušenost
> je přesně to, co AI chybí.

**Přečetla AI něco špatně, něco nefunguje nebo jste narazili na jiný problém?**
[Založte prosím issue na GitHubu →](https://github.com/sarsonj/rodokmen-skill/issues/new)
(víc v části [Zpětná vazba](#zpětná-vazba-a-vaše-zkušenosti)).

## Jak vypadá web
Ukázkový web s vymyšlenou rodinou Novákových (260 předků v 11 generacích) má na úvodní stránce příběh rodu, zajímavosti,
mapu, kde předci žili, osm rodů a vějíř předků. Další stránky: rodokmen po rodinách, karty osob, výřezy zápisů
s přepisem a překladem, „Co hledáme“ a deník hledání. **[Podívejte se na celou úvodní stránku ukázky →](docs/ukazka-web.png)**

## Co budete potřebovat
- **Přístup ke Claude Code nebo Codexu**. Stačí jedna aplikace. Práce na rodokmenu zabere několik večerů a může spotřebovat hodně kreditů.
  - **Claude Code** můžete používat v aplikaci pro Mac nebo Windows či v terminálu. Tarif Pro nejspíš stačí jen na vyzkoušení, na celý rodokmen počítejte aspoň s nejnižším tarifem Max. Po dokončení můžete předplatné snížit nebo zrušit, web i data vám zůstanou.
  - V **Codexu** vám stačí účet s přístupem ke Codexu. Předplatné Claude nepotřebujete.
- **Počítač s macOS nebo Windows** (obojí vyzkoušeno; Windows 11 s Pythonem z python.org a Git Bashem).
  Linux by měl fungovat, ale vyzkoušený není.
- **Python 3, Node.js, ImageMagick a git**. Aplikace zkontroluje, co chybí, a pomůže s instalací (na Macu přes [Homebrew](https://brew.sh), na Windows přes winget). Pro instalaci pluginu z terminálu potřebujete git předem.
- **Prohlížeč pro některé archivy** (SOA Praha, SOA Třeboň, MZA Brno). V Claude Code můžete přidat Playwright příkazem `/plugin install playwright@claude-plugins-official` a aplikaci restartovat. Pro AHMP a ZA Opava potřebujete v Claude Code rozšíření Claude in Chrome. V Codexu použijte prohlížeč, který má aplikace k dispozici. Pokud aplikace archiv neotevře, můžete jí v obou případech poslat snímky obrazovky.
- Volitelně účet na [Cloudflare](https://www.cloudflare.com) (zdarma, založíte ho při zveřejnění), pokud chcete web zveřejnit pro rodinu.

## S jakými modely to vzniklo
AI se vyvíjí rychle a za pár měsíců může skill dávat lepší, nebo jen jiné výsledky. Proto je tu uvedeno, s čím byl
vyzkoušený.

- **Stav k 22. 12. 2026 (verze 0.13.1):** v Claude Code používejte jako hlavní model **Claude Opus 5.6**, staré písmo
  čte výrazně lépe než předchozí Opus 5.5. Pomocníci, kteří hledají a čtou matriky jako první, běží na
  **Claude Sonnet 5.6**. Každý jejich nález pak hlavní model ověřuje na snímku.
- **V Codexu** (zkušebně) doporučuji na čtení matrik model **GPT-6.3-Astra**.
- Skill vznikal s modely Opus 5.5 a Sonnet 5.5 a je vyzkoušený na několika skutečných rodokmenech (největší má
  243 předků v 11 generacích a 192 matričních zápisů). Výsledek se porovnával s větví, kterou jsme léta dělali ručně.

S jiným nebo slabším modelem počítejte s víc chybami ve čtení starého písma.

## Instalace

V obou aplikacích získáte celý plugin včetně návodů, nástrojů, šablony webu a ukázkových dat. Pokud chcete aplikace střídat, nainstalujte plugin v každé zvlášť. Rodokmen pak otevřete ze stejné složky.

### Nejjednodušeji přes chat

V Claude Code nebo Codexu pošlete tuto zprávu:

```text
Nainstaluj mi plugin rodokmen z https://github.com/sarsonj/rodokmen-skill
```

Po instalaci aplikaci restartujte a přejděte k [prvnímu spuštění](#první-spuštění). Pokud raději používáte terminál, vyberte si níže postup pro svou aplikaci.

### Claude Code v terminálu

```sh
claude plugin install rodokmen --marketplace sarsonj/rodokmen-skill
claude plugin list
```

U položky `rodokmen@rodokmen-skill` má být stav `enabled`. Restartujte Claude Code.

### Codex v terminálu

```sh
codex plugin marketplace add sarsonj/rodokmen-skill
codex plugin add rodokmen@rodokmen-skill
codex plugin list -m rodokmen-skill
```

U položky `rodokmen@rodokmen-skill` má být stav `installed, enabled`. Restartujte Codex.

Při práci s archivy může Codex požádat o přístup k síti a ke společným složkám pro pauzy, snímky a přehledy. Při přechodu z Claude Code zkontrolujte [nastavení](docs/nastaveni.md). Hlídač sítě z Claude Code v Codexu nefunguje. Rodinné podklady můžete zpracovat i bez internetu.

### Aktualizace
Napište **„Aktualizuj plugin rodokmen“** a aplikaci restartujte. Pokud máte víc kopií, požádejte o kontrolu verze přímo z otevřeného skillu. Ruční kopii s vlastními úpravami si před přechodem na plugin zálohujte mimo složky se skilly.

Aktualizaci rozpracovaného projektu vám aplikace nabídne zvlášť. Data zůstanou na místě, případné konflikty při slučování vlastních úprav webu a nástrojů projdete společně.

Aby se nové verze v Claude Code stahovaly samy, zapněte jednou v `/plugin` na kartě **Marketplaces** u `rodokmen-skill`
**Enable auto-update**.

## První spuštění
1. Spusťte Claude Code nebo Codex a napište třeba:
   > Chci udělat rodokmen své rodiny.

   V Claude Code můžete použít i `/rodokmen`.
2. Aplikace zkontroluje programy, založí složku projektu (např. `~/Rodokmen`) a začne se ptát na rodinu.
   Připravte si, co víte o rodičích, prarodičích a pradědečcích, a rodinné dokumenty (rodné a oddací listy, parte,
   fotky, kroniky) – stačí vyfotit mobilem.
3. **Příště otevřete stejnou složku projektu** v Claude Code nebo Codexu a napište „Pokračuj v rodokmenu“. I při střídání aplikací navážete na uložený stav. Nový projekt nezakládejte.

Chcete nejdřív vidět, jak web vypadá? Řekněte: *„Ukaž mi ukázkový web.“* Aplikace založí ukázkový projekt s vymyšlenou rodinou a spustí náhled.

## Jak to probíhá
| Fáze | Co děláte vy | Co dělá Claude |
|---|---|---|
| 0. Příprava | potvrdíte instalaci programů | založí projekt |
| 1. Rozhovor | vyprávíte, dodáte dokumenty, zeptáte se příbuzných | zapisuje, čte dokumenty, navrhuje otázky |
| 2. Matriky | rozhodujete sporná místa | hledá svazky, stahuje a čte zápisy, dělá výřezy, přepisy a překlady, vede deník hledání |
| 3. Příběhy | doplníte rodinné historky, schválíte texty | průběžně sbírá zajímavosti, napíše „Příběh <vašeho rodu>“ |
| 4. Web | díváte se a říkáte, co upravit | staví web a ukazuje náhled |
| 5. Zveřejnění | založíte účet na Cloudflare (nebo Netlify), schválíte obsah | nasadí web s přihlášením rodinnou otázkou |

Matriky jsou online jen do určitého data: narození starší než 100 let, sňatky a úmrtí starší než 75 let.
O mladší údaje se žádá na matričním úřadě. Claude vám řekne, kdy to je potřeba.

## Co je v repozitáři
```
skills/rodokmen/
  SKILL.md           průvodce pro Clauda (fáze, pravidla)
  reference/         podrobné návody: příprava počítače, čtení matrik, portály archivů, metodika
                     (spojování záznamů, mrtvé body, prameny mimo ČR), formát dat, web, soukromí
  tools/             nástroje v Pythonu (ARON, výřezy, rámečky, mapa, kontrola dat, export do webu, vějíř)
  template/          šablona projektu: prázdná data, ukázková rodina, web (Astro)
.claude-plugin/      instalace jako plugin
```

## Co umí a co ne
- **Hotové nástroje** (bez prohlížeče) mají: východní Čechy (SOA Zámrsk, ARON), západní Čechy (SOA Plzeň,
  Porta fontium) a z Prahy policejní přihlášky 1850–1914. Pražské matriky (AHMP) jdou jen přes prohlížeč.
  Pro severní Čechy (SOA Litoměřice) stahuje snímky nástrojem, knihu ale najde přes prohlížeč. Pro Rakousko je
  postup přes Matriculu.
- **Jen přes prohlížeč:** střední Čechy (SOA Praha, eBadatelna – i urbáře a gruntovní knihy), jižní Čechy
  (SOA Třeboň) a Morava (MZA Brno) – tyto archivy od listopadu 2026 stahovací nástroje odmítají, Claude proto
  zápis přiblíží v jejich prohlížeči a uloží snímek obrazovky. Opava taky přes prohlížeč. Funguje to, ale je to
  pomalejší.
- U úředníků, vojáků a lékařů hledá i v **dobových novinách** (ANNO, Kramerius) – kariéra, vyznamenání, parte.
- Umí načíst **rodinný strom z MyHeritage** a dalších služeb (export GEDCOM, z MyHeritage i zálohu stromu z programu
  Family Tree Builder) a udělat z něj plán hledání.
- Průběžně sbírá **zajímavosti** (svatby na poslední chvíli, rod sto let v jednom domě…) a s vámi napíše
  **Příběh vašeho rodu** – hlavní článek webu.
- Claude čte staré písmo dobře, ale ne bezchybně. Proto ke každému zápisu ukládá výřez s vyznačeným místem,
  aby se to dalo zkontrolovat, a nejistá místa označuje otazníkem.
- Placené služby (MyHeritage, Ancestry) Claude hromadně neprochází – vede to k zablokování účtu.

## Nastavení
Nic nastavovat nemusíte. Když chcete něco změnit, třeba velikost mezipaměti snímků, řekněte to Claudovi; přehled je
v [docs/nastaveni.md](docs/nastaveni.md).

## Soukromí
Projekt obsahuje osobní údaje vaší rodiny. Zůstává na vašem počítači. Web je chráněný rodinnou otázkou
a není indexovaný vyhledávači; bez nastavené otázky ho nástroj nenasadí. Je to lehká ochrana proti náhodným
návštěvníkům, ne trezor: kdo zná odpověď, vidí všechno, co na web dáte. Claude má pokyn psát o žijících lidech
jen jméno a rok narození a před zveřejněním s vámi projít, co o nich web říká – kód to ale nevynucuje,
rozhodnutí je na vás.
Pokud projekt chcete zálohovat na GitHub, použijte **soukromý** repozitář.

## Zpětná vazba a vaše zkušenosti
Děkuji všem, kdo mi poslali připomínky – jen verze 0.5.0 zapracovala přes čtyřicet podnětů od šesti lidí (podpora
Windows a staršího ImageMagicku, postupy pro MZA Brno a ZA Opava, bezpečná úprava dat a další). Každou připomínku čtu
a průběžně zapracovávám – ne každou hned a ne každou doslova, aby skill zůstal jednoduchý pro všechny.

**Chyby a problémy** – AI špatně přečetla zápis, spojila nesprávné lidi, nějaký krok nefunguje nebo spadl nástroj –
prosím [založte jako issue na GitHubu](https://github.com/sarsonj/rodokmen-skill/issues/new) (stačí bezplatný účet).
Popište, co se stalo, a pokud jde o čtení zápisu, přidejte odkaz na snímek v archivu. Issues jsou veřejné, proto
do nich nepište údaje o žijících lidech.

Budu rád i za další zkušenosti. Napište mi na **sarsonj@gmail.com**, co fungovalo, co ne, jaký archiv jste použili, co vám na webu chybělo.
Užitečné změny rád zapracuji do skillu, aby je měli k dispozici i ostatní. Další verze tak bude lepší pro každého,
kdo hledá své předky.

Nemusíte nic sepisovat sami. Claude si během práce zapisuje do `poznamky_pro_skill.md` (v projektu), co by šlo zlepšit:
chyby, nové archivy, postupy a nápady, bez údajů o vaší rodině. Občas vám je nabídne k odeslání. Nic se neposílá samo:
když budete chtít, zkopírujte je do e-mailu.

## Bezpečnost
Skill je obyčejný text (návod pro Clauda) a pár skriptů v Pythonu. Všechno si můžete před instalací prohlédnout
tady v repozitáři.
- **Žádný automaticky spouštěný kód.** Plugin nemá hooky ani MCP servery. Skripty spouští jen Claude, když je
  při práci potřebuje, a Claude Code se vás na ně zeptá.
  Jediná výjimka je volitelný **hlídač sítě**. Claude se na něj zeptá při zakládání projektu a bez vašeho souhlasu
  se nezapne. Je to malý skript v projektu (`tools/hlidac_site.py`, hook v `.claude/settings.json` projektu). Před
  každým příkazem i čtením stránky přes WebFetch zkontroluje, jestli nejde na web archivu mimo brzdu, a takový příkaz
  zamítne. Sám nic nestahuje
  ani nikam neposílá. Vypnete ho příkazem `novy_projekt.py <projekt> --bez-hlidace`.
- **Brzda proti zablokování archivem.** Archivy blokují IP adresu po sérii rychlých dotazů. Nástroje proto mají
  společný limit pro každý web (`tools/slusne.py`) a po varování archivu se na 30 minut zastaví. Projekt má
  v `.claude/settings.json` zakázané přímé `curl` a `wget`, stahuje se jen přes brzdu.
- **Kam skripty sahají:** zapisují do složky projektu rodokmenu (stažené snímky, mezivýsledky, web).
  Výjimkou jsou dočasné soubory systému, stav brzdy (pár malých souborů v `~/.cache/rodokmen_slusne`, na Windows
  v `%LOCALAPPDATA%`), mezipaměť stažených snímků (`~/.cache/rodokmen_snimky`, nejvýš 5 GB, lze kdykoli smazat),
  složka `~/.rodokmen_sdilene` (co Claude zjistil o farách a knihách a vaše souhlasy s podmínkami portálů; tu nemažte),
  npm při instalaci webu a přihlášení nástroje pro nasazení (Cloudflare, Netlify, CapRover), pokud web zveřejňujete. Mimo
  projekt nic nemažou ani nepřepisují – kromě nejdéle nepoužitých snímků ve vlastní mezipaměti nad limitem.
- **Na které servery chodí:** archivní portály (ARON SOA Zámrsk, SOA Třeboň, SOA Plzeň – Porta fontium, SOA Praha –
  eBadatelna, AHMP, Národní archiv, SOA Litoměřice, Matricula, zayt.org), hřbitovy a oběti perzekuce
  (cintoriny.sk, Raum der Namen v Mauthausenu, a po vašem souhlasu s podmínkami portálu holocaust.cz a Arolsen Archives),
  Encyklopedie dějin města Brna, noviny (ANNO, Kramerius), OpenStreetMap (mapa a souřadnice obcí) a při instalaci webu registr npm.
  Na Cloudflare (nebo Netlify) jen tehdy, když web sami zveřejníte. Nikam jinam nic neposílají, ani vaše data, ani poznámky.
- **Doporučení:** nechte v Claude Code zapnuté schvalování příkazů, aspoň dokud si nezvyknete, co Claude dělá.
  Obecně instalujte skilly a pluginy jen od lidí, kterým věříte. Skill nikdo předem nekontroluje a Claude se
  jeho návodem řídí.

## Licence
Skill je pod licencí [MIT](LICENSE): smíte ho volně používat, upravovat a šířit dál, jen zachovejte uvedení autora (Jindřich Šaršon).
