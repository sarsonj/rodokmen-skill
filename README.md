# ck-pedigree – skill pre Claude Code

> **ck-pedigree** je upravená verzia skillu [rodokmen](https://github.com/sarsonj/rodokmen-skill) od Jindřicha Šaršona
> (licencia MIT). Pridáva nástroje a postupy z dlhodobého skutočného pátrania (Slovensko a Uhorsko, SOA Třeboň, MZA,
> FamilySearch, nasadenie webu cez SFTP…). Zlepšenia, ktoré sa hodia všetkým, posielam pôvodnému autorovi.
> Skill komunikuje a píše zápisy po slovensky (od 4. 12. 2026). Staršie české zápisy v projekte ostávajú a nástroje im rozumejú.

![Rodokmeň z matrík a rodinný web – vejár predkov, životná os a historické udalosti](docs/banner.jpg)

Claude vás prevedie tvorbou rodokmeňa **od rodinných spomienok cez digitalizované matriky až po pekný rodinný web**
s vejárom predkov, mapou, príbehom rodu a výrezmi pôvodných zápisov s prepisom a prekladom.
Je určený pre ľudí, ktorí genealógiu nikdy nerobili a neprogramujú – technickú prácu robí Claude, vy dodávate
znalosť rodiny a rozhodujete.

Vznikol pri skutočnom hľadaní predkov jednej rodiny.

**Pôvodný autor:** Jindřich Šaršon ([GitHub](https://github.com/sarsonj), skill [rodokmen](https://github.com/sarsonj/rodokmen-skill)) · **Správca ck-pedigree:** [peter-pfeifer](https://github.com/peter-pfeifer)

**Aktuálna verzia: 0.18.7 (vydaná 15. 12. 2026).** Skill sa priebežne vyvíja – opravujem chyby a dopĺňam postupy pre ďalšie archívy
podľa toho, na čo narazíte vy. Ako aktualizovať, nájdete v časti [Inštalácia](#inštalácia), prehľad zmien
po verziách v [CHANGELOG.md](CHANGELOG.md).

> **Skôr než začnete**
>
> Tento skill **nenahrádza genealóga** ani skúseného bádateľa. Je to pomôcka, ktorá vie rýchlo prejsť veľa matrík.
> Umelá inteligencia však robí chyby: zle prečíta meno, pomýli si dvoch Jánov z tej istej dediny alebo spojí rodiny,
> ktoré k sebe nepatria. Skill sa tomu snaží brániť – pri každom údaji je zdroj a výrez pôvodného zápisu, údaje sa
> navzájom kontrolujú a neisté veci sú označené. Za správnosť rodokmeňa však ručíte vy. Používate ho na vlastnú
> zodpovednosť.
>
> Projekt vznikol aj ako **test toho, kam dosiahne súčasná AI**. Chcel som vyskúšať úlohu, ktorá je naozaj ťažká:
> kurent, latinčina, skratky farárov, rovnaké mená a dlhé reťazce záverov. Výsledky ma prekvapili, ale nie sú to
> výsledky profesionála.
>
> Kto potrebuje rodokmeň, na ktorý sa dá spoľahnúť (dedičstvo, publikácia, sporné prípady), alebo sa zasekne na mieste,
> kde matriky nestačia, nech sa obráti na genealóga. Začať môžete u
> [Českej genealogickej a heraldickej spoločnosti](https://www.genealogie.cz) (Praha a pobočky po Čechách) alebo
> u [Moravskej genealogickej a heraldickej spoločnosti](https://www.mghs.cz) (Brno). Obe organizujú kurzy a prednášky
> a majú knižnicu. Rodokmeň zo skillu, kde je pri každom údaji zdroj a snímka, môže genealógovi poslúžiť ako dobrý
> podklad.
>
> **Ste genealóg alebo skúsený bádateľ?** Budem rád za kritiku. Ak uvidíte chybu v postupe, v čítaní alebo v tom,
> čo skill radí, [založte issue](https://github.com/peter-pfeifer/ck-pedigree/issues). Vaša skúsenosť
> je presne to, čo AI chýba.

**Prečítala AI niečo zle, niečo nefunguje alebo ste narazili na iný problém?**
[Založte, prosím, issue na GitHube →](https://github.com/peter-pfeifer/ck-pedigree/issues/new)
(viac v časti [Spätná väzba](#spätná-väzba-a-vaše-skúsenosti)).

## Ako vyzerá web
Ukážkový web s vymyslenou rodinou Novákovcov (260 predkov v 11 generáciách) má na úvodnej stránke príbeh rodu, zaujímavosti,
mapu, kde predkovia žili, osem rodov a vejár predkov. Ďalšie stránky: rodokmeň po rodinách, karty osôb, výrezy zápisov
s prepisom a prekladom, „Čo hľadáme“ a výskumný denník. **[Pozrite sa na celú úvodnú stránku ukážky →](docs/ukazka-web.png)**

## Čo budete potrebovať
- **Claude Code** (aplikácia pre Mac/Windows alebo príkazový riadok) a platené predplatné Claude. Rodokmeň je
  dlhá práca – počítajte s niekoľkými večermi a s tým, že spotrebuje dosť kreditov. Najlacnejší tarif **Pro bude
  asi málo** (stačí na vyskúšanie), na celý rodokmeň počítajte aspoň s najnižším tarifom **Max**.
  Po dokončení môžete predplatné zase znížiť alebo zrušiť, web aj dáta vám zostanú.
- **Počítač s macOS alebo Windows** (oboje vyskúšané; Windows 11 s Pythonom z python.org a Git Bashom).
  Linux by mal fungovať, ale vyskúšaný nie je.
- Programy **Python 3, Node.js, ImageMagick a git**. Nemusíte ich inštalovať vopred – Claude skontroluje, čo chýba,
  a pomôže s inštaláciou (na Macu cez [Homebrew](https://brew.sh), na Windows cez winget).
- Pre stredné a južné Čechy a Moravu (SOA Praha, SOA Třeboň, MZA Brno, ZA Opava) **prehliadač pre Clauda** –
  doplnok Playwright.
  Tieto archívy sťahovacie nástroje nepúšťajú, Claude preto číta matriky priamo v ich prehliadači. Inštalácia
  v Claude Code: `/plugin install playwright@claude-plugins-official`, potom reštart. Bez neho môžete Claudovi
  posielať snímky obrazovky sami.
- Voliteľne účet na [Cloudflare](https://www.cloudflare.com) (zadarmo, založíte ho pri zverejnení), ak chcete web zverejniť pre rodinu.

## S akými modelmi to vzniklo
AI sa vyvíja rýchlo a za pár mesiacov môže skill dávať lepšie, alebo len iné výsledky. Preto je tu uvedené, s čím bol
vyskúšaný.

- **Stav k 15. 12. 2026 (verzia 0.18.7):** Claude Code s hlavným modelom **Claude Opus 5.5**. Pomocníci, ktorí hľadajú
  a čítajú matriky, bežia na rovnakom modeli (**Claude Opus 5.5**) – audit čítaní ukázal, že lacnejší Sonnet mal chybu
  v kľúčovom údaji asi dvakrát častejšie. Každý ich nález potom hlavný model overuje na snímke. Najdrahší model (Fable)
  Claude použije len s vaším súhlasom.
- Vyskúšané na niekoľkých skutočných rodokmeňoch (najväčší má 243 predkov v 11 generáciách a 192 matričných zápisov).
  Výsledok sa porovnával s vetvou, ktorú sme roky robili ručne.

S iným alebo slabším modelom počítajte s viacerými chybami v čítaní starého písma.

## Inštalácia

### Variant A – ako plugin (odporúčané)
V Claude Code napíšte:
```
/plugin marketplace add peter-pfeifer/ck-pedigree
/plugin install ck-pedigree@ck-pedigree
```
Potom Claude Code reštartujte (do bežiacej relácie sa nový plugin nenačíta).
**Aktualizácia.** Claude Code pri pluginoch od iných autorov než Anthropic nové verzie sám nesleduje. Máte dve možnosti:
- **Automaticky (odporúčam):** raz v `/plugin` na karte **Marketplaces** vyberte `ck-pedigree` a zapnite
  automatické aktualizácie (Enable auto-update). Nová verzia sa potom stiahne pri spustení Claude Code.
- **Ručne:** v termináli (alebo v Claude Code s `!` na začiatku)
  ```
  claude plugin marketplace update ck-pedigree
  claude plugin update ck-pedigree@ck-pedigree
  ```
  O nových verziách sa dozviete cez **Watch → Custom → Releases** na GitHube.

Po aktualizácii Claude Code reštartujte. Rozpracovaný projekt potom Claude pri ďalšej práci sám ponúkne aktualizovať
na novú verziu (vaše dáta aj vlastné úpravy webu a nástrojov zostanú, zmeny šablóny sa do nich zlúčia).

### Variant B – ručne
Stiahnite repozitár (zelené tlačidlo **Code → Download ZIP** na GitHube, alebo `git clone`) a skopírujte priečinok
`skills/ck-pedigree` do `~/.claude/skills/` (na Windows `C:\Users\<meno>\.claude\skills\`). Výsledok:
`~/.claude/skills/ck-pedigree/SKILL.md`.

**Neinštalujte ho súčasne s pôvodným skillom rodokmen** – oba reagujú na tie isté požiadavky. Pri prechode
z rodokmenu najprv pôvodný skill odinštalujte; rozpracovaný projekt potom Claude aktualizuje na ck-pedigree.

Potom Claude Code reštartujte.

## Prvé spustenie
1. Spustite Claude Code (pokojne v domovskom priečinku) a napíšte napríklad:
   > Chcem urobiť rodokmeň svojej rodiny.

   alebo priamo `/ck-pedigree`.
2. Claude skontroluje programy, založí priečinok projektu (napr. `~/Rodokmen`) a začne sa pýtať na rodinu.
   Pripravte si, čo viete o rodičoch, starých rodičoch a prastarých rodičoch, a rodinné dokumenty (rodné a sobášne listy, parte,
   fotky, kroniky) – stačí odfotiť mobilom.
3. **Nabudúce otvárajte Claude Code priamo v priečinku projektu** (`cd ~/Rodokmen && claude`, alebo v aplikácii
   vyberte tento priečinok). Claude si prečíta, kde ste skončili, a nadviaže.

Chcete najprv vidieť, ako web vyzerá? Povedzte: *„Ukáž mi ukážkový web.“* Claude založí ukážkový projekt
s vymyslenou rodinou a spustí náhľad.

## Ako to prebieha
| Fáza | Čo robíte vy | Čo robí Claude |
|---|---|---|
| 0. Príprava | potvrdíte inštaláciu programov | založí projekt |
| 1. Rozhovor | rozprávate, dodáte dokumenty, opýtate sa príbuzných | zapisuje, číta dokumenty, navrhuje otázky |
| 2. Matriky | rozhodujete sporné miesta | hľadá zväzky, sťahuje a číta zápisy, robí výrezy, prepisy a preklady, vedie výskumný denník |
| 3. Príbehy | doplníte rodinné historky, schválite texty | priebežne zbiera zaujímavosti, napíše „Príbeh <vášho rodu>“ |
| 4. Web | pozeráte sa a hovoríte, čo upraviť | stavia web a ukazuje náhľad |
| 5. Zverejnenie | založíte účet na Cloudflare (alebo Netlify), schválite obsah | nasadí web s prihlásením rodinnou otázkou |

Matriky sú online len do určitého dátumu: narodenia staršie ako 100 rokov, sobáše 75 a úmrtia 30 rokov.
O mladšie údaje sa žiada na matričnom úrade. Claude vám povie, kedy to bude potrebné.

## Čo je v repozitári
```
skills/ck-pedigree/
  SKILL.md           sprievodca pre Clauda (fázy, pravidlá)
  reference/         podrobné návody: príprava počítača, čítanie matrík, portály archívov, metodika
                     (spájanie záznamov, slepé uličky, pramene mimo ČR), formát dát, web, súkromie
  tools/             nástroje v Pythone (ARON, výrezy, rámčeky, mapa, kontrola dát, export do webu, vejár)
  template/          šablóna projektu: prázdne dáta, ukážková rodina, web (Astro)
.claude-plugin/      inštalácia ako plugin
```

## Čo vie a čo nie
- **Hotové nástroje** (bez prehliadača) majú: východné Čechy (SOA Zámrsk, ARON), západné Čechy (SOA Plzeň,
  Porta fontium) a Praha (AHMP a policajné prihlášky 1850–1914). Pre severné Čechy (SOA Litoměřice) sťahuje
  snímky nástrojom, knihu však nájde cez prehliadač. Pre Rakúsko je postup cez Matriculu.
- **Len cez prehliadač:** stredné Čechy (SOA Praha, eBadatelna – aj urbáre a gruntovné knihy), južné Čechy
  (SOA Třeboň) a Morava (MZA Brno) – tieto archívy od novembra 2026 sťahovacie nástroje odmietajú, Claude preto
  zápis priblíži v ich prehliadači a uloží snímku obrazovky. Opava tiež cez prehliadač. Funguje to, ale je to
  pomalšie.
- Pri úradníkoch, vojakoch a lekároch hľadá aj v **dobových novinách** (ANNO, Kramerius) – kariéra, vyznamenania, parte.
- Vie načítať **rodinný strom z MyHeritage** a ďalších služieb (export GEDCOM, z MyHeritage aj zálohu stromu z programu
  Family Tree Builder) a urobiť z neho plán hľadania.
- Priebežne zbiera **zaujímavosti** (svadby na poslednú chvíľu, rod sto rokov v jednom dome…) a s vami napíše
  **Príbeh vášho rodu** – hlavný článok webu.
- Claude číta staré písmo dobre, ale nie bezchybne. Preto ku každému zápisu ukladá výrez s vyznačeným miestom,
  aby sa to dalo skontrolovať, a neisté miesta označuje otáznikom.
- Platené služby (MyHeritage, Ancestry) Claude hromadne neprechádza – vedie to k zablokovaniu účtu.

## Súkromie
Projekt obsahuje osobné údaje vašej rodiny. Zostáva na vašom počítači. Web je chránený rodinnou otázkou
a nie je indexovaný vyhľadávačmi; bez nastavenej otázky ho nástroj nenasadí. Je to ľahká ochrana proti náhodným
návštevníkom, nie trezor: kto pozná odpoveď, vidí všetko, čo na web dáte. Claude má pokyn písať o žijúcich ľuďoch
len meno a rok narodenia a pred zverejnením s vami prejsť, čo o nich web hovorí – kód to však nevynucuje,
rozhodnutie je na vás.
Ak chcete projekt zálohovať na GitHub, použite **súkromný** repozitár.

## Spätná väzba a vaše skúsenosti
Ďakujem všetkým, ktorí mi poslali pripomienky – len verzia 0.5.0 zapracovala vyše štyridsať podnetov od šiestich ľudí (podpora
Windows a staršieho ImageMagicku, postupy pre MZA Brno a ZA Opava, bezpečná úprava dát a ďalšie). Každú pripomienku čítam
a priebežne zapracúvam – nie každú hneď a nie každú doslova, aby skill zostal jednoduchý pre všetkých.

**Chyby a problémy** – AI zle prečítala zápis, spojila nesprávnych ľudí, nejaký krok nefunguje alebo spadol nástroj –
prosím [založte ako issue na GitHube](https://github.com/peter-pfeifer/ck-pedigree/issues/new) (stačí bezplatný účet).
Opíšte, čo sa stalo, a ak ide o čítanie zápisu, pridajte odkaz na snímku v archíve. Issues sú verejné, preto
do nich nepíšte údaje o žijúcich ľuďoch.

Budem rád aj za ďalšie skúsenosti. Napíšte ich ako [issue na GitHube](https://github.com/peter-pfeifer/ck-pedigree/issues/new) (bez údajov o žijúcich ľuďoch) – čo fungovalo, čo nie, aký archív ste použili, čo vám na webe chýbalo.
Užitočné zmeny rád zapracujem do skillu, aby ich mali k dispozícii aj ostatní. Ďalšia verzia tak bude lepšia pre každého,
kto hľadá svojich predkov.

Nemusíte nič spisovať sami. Claude si počas práce zapisuje do `poznamky_pro_skill.md` (v projekte), čo by sa dalo zlepšiť:
chyby, nové archívy, postupy a nápady, bez údajov o vašej rodine. Občas vám ich ponúkne na odoslanie. Nič sa neposiela samo:
keď budete chcieť, skopírujte ich do e-mailu.

## Bezpečnosť
Skill je obyčajný text (návod pre Clauda) a pár skriptov v Pythone. Všetko si môžete pred inštaláciou prezrieť
tu v repozitári.
- **Žiadny automaticky spúšťaný kód.** Plugin nemá hooky ani MCP servery. Skripty spúšťa len Claude, keď ich
  pri práci potrebuje, a Claude Code sa vás na ne opýta.
  Jediná výnimka je voliteľný **strážca siete**. Claude sa naň opýta pri zakladaní projektu a bez vášho súhlasu
  sa nezapne. Je to malý skript v projekte (`tools/hlidac_site.py`, hook v `.claude/settings.json` projektu). Pred
  každým príkazom skontroluje, či nejde na web archívu mimo brzdu, a taký príkaz zamietne. Sám nič nesťahuje
  ani nikam neposiela. Vypnete ho príkazom `novy_projekt.py <projekt> --bez-hlidace`.
- **Brzda proti zablokovaniu archívom.** Archívy blokujú IP adresu po sérii rýchlych dopytov. Nástroje preto majú
  spoločný limit pre každý web (`tools/slusne.py`) a po varovaní archívu sa na 30 minút zastavia. Projekt má
  v `.claude/settings.json` zakázané priame `curl` a `wget`, sťahuje sa len cez brzdu.
- **Kam skripty siahajú:** zapisujú do priečinka projektu rodokmeňa (stiahnuté snímky, medzivýsledky, web).
  Výnimkou sú dočasné súbory systému, stav brzdy (pár malých súborov v `~/.cache/rodokmen_slusne`, na Windows
  v `%LOCALAPPDATA%`), medzipamäť stiahnutých snímok (`~/.cache/rodokmen_snimky`, najviac 5 GB, dá sa kedykoľvek zmazať),
  npm pri inštalácii webu a prihlásenie nástroja na nasadenie (Cloudflare, Netlify, CapRover), ak web zverejňujete. Mimo
  projektu nič nemažú ani neprepisujú – okrem najdlhšie nepoužitých snímok vo vlastnej medzipamäti nad limitom.
- **Na ktoré servery chodia:** archívne portály (ARON SOA Zámrsk, SOA Třeboň, SOA Plzeň – Porta fontium, SOA Praha –
  eBadatelna, AHMP, Národní archiv, SOA Litoměřice, Matricula), noviny (ANNO, Kramerius), OpenStreetMap (mapa
  a súradnice obcí) a pri inštalácii webu register npm.
  Na Cloudflare (alebo Netlify) len vtedy, keď web sami zverejníte. Nikam inam nič neposielajú, ani vaše dáta, ani poznámky.
- **Odporúčanie:** nechajte v Claude Code zapnuté schvaľovanie príkazov, aspoň kým si nezvyknete, čo Claude robí.
  Všeobecne inštalujte skilly a pluginy len od ľudí, ktorým veríte. Skill nikto vopred nekontroluje a Claude sa
  jeho návodom riadi.

## Licencia
Skill je pod licenciou [MIT](LICENSE): smiete ho voľne používať, upravovať a šíriť ďalej, len zachovajte uvedenie autora (Jindřich Šaršon).
