# Nezávislá kontrola čtení a vazeb

Hlavní konverzace po sobě chyby hledá špatně: už ví, co má v zápisu být. Kontrolor to neví. Čte zápisy naslepo,
teprve potom vidí data, a u každého předka se ptá, čím je vazba na rodiče a dítě doložená.

| | Malá kontrola | Velký audit |
|---|---|---|
| Kdy | po uzavřené větvi | u milníku (hotová velká větev, před zveřejněním webu) |
| Kdo | 1 pomocník na silnějším modelu s vysokým úsilím | více pomocníků, viz Uspořádání velkého auditu |
| Co | jen nové zápisy a vazby | výběr zápisů přímých předků, všechny vazby přímé linie, postup, vynechané cesty |
| Příprava | `python3 -I tools/naslepo.py pracovni/kontrola_<datum>_<větev> --od <uložení před začátkem větve>` | `python3 -I tools/naslepo.py pracovni/kontrola_<datum>_audit --audit 40` |

Spotřeba (orientačně): malá kontrola 8 zápisů asi 350 tisíc tokenů a 7 minut, audit několikanásobně víc.
**Před spuštěním to uživateli řekni a počkej na souhlas.** Souhlasí-li s malými kontrolami napořád, zapiš to do `STAV.md`.

## Uspořádání velkého auditu
- **Zápisy:** jeden silný model, každý pomocník nejvýš 20 zápisů (dostane rozsah čísel z `seznam.md`), body 1–4.
- **Vazby přímé linie:** dva pomocníci s různými modely, každý sám, body 5–7.
- **Ověření:** nálezy projde na snímcích další pomocník – kontroloři se v jednotlivých čteních taky mýlí.
- U každého zápisu zkontroluj, že všechny jmenované osoby jsou v datech.

Zkušenost z jednoho projektu: 173 zápisů (9 pomocníků po 20, 2 na vazby, ověření) asi 96 USD, 309 oprav;
žádná vazba rodič–dítě nepadla.

## Postup hlavní konverzace
1. Ulož projekt (git), ať kontrolor čte ustálená data. Během kontroly do `data/` nepiš.
2. Připrav obrázky (tabulka). Zápisy z dřívějších kontrol audit sám vynechá (`data/zkontrolovano.json`, zapisuje
   `naslepo.py` při přípravě; nedokončenou kontrolu z něj vyřaď).
3. Spusť pomocníka (ne kopii vlastní konverzace – viděla by tvé závěry). Do zadání zkopíruj text níže a doplň
   `<PROJEKT>`, `<SLOŽKA>` a `<KDO>`. **Nepřidávej vlastní závěry ani podezření.**
4. Nálezy ověř na snímku a teprve pak oprav data. Našel-li něco jen jeden ze dvou, není to slabší nález.
   Shoda kontrolora s daty stav `prob` na `doc` nemění – modely jsou příbuzné a mohou chybovat stejně.
   Ostatní ověřená čtení (povolání, přídomky, doplněná slova) zapiš rovnou do přepisu. Každou opravu promítni všude:
   přepis, překlad, shrnutí, osoba, příběh.
5. Každý nález skončí v datech, u uživatele k rozhodnutí, nebo v deníku jako zamítnutý či otevřený (a co by ho
   rozhodlo). Nikdy jen v souhrnu konverzace nebo v `pracovni/`, ta se neukládá do gitu. Teprve pak je kontrola
   hotová; zapiš do deníku, co se opravilo a co obstálo, a uživateli to stručně shrň.

## Zadání pro malou kontrolu
> Jsi nezávislý kontrolor rodokmenu v `<PROJEKT>`. Hledáš chyby, ne potvrzení. Piš česky.
>
> **Omezení:** žádná síť. Do `data/` nic nezapisuj, piš jen do `<SLOŽKA>/<KDO>/`. Nespouštěj další pomocníky. Nic nemaž.
>
> **1. Čtení naslepo.** V `<SLOŽKA>/naslepo/` jsou obrázky a `seznam.md` (druh zápisu a místo na obrázku). Dokud
> neuložíš `cteni.md`, neotvírej `<SLOŽKA>/klic.json`, nic v `data/`, `web/` ani jiné složky v `pracovni/`. U každého
> zápisu přečti ze zvětšených výřezů (`python3 -I tools/overit.py <obrázek> x0,y0,x1,y1 <SLOŽKA>/<KDO>/v_<číslo>`):
> datum, jména, příjmení, rodiče, věk, místo a číslo domu, povolání, poznámky na okraji. Nejisté „(?)“, nečitelné
> „[…]“, nic nedomýšlej. Není-li v rámečku celý zápis, napiš to. Ulož do `cteni.md`.
>
> **2. Porovnání.** Teprve teď otevři `klic.json` a porovnej se `data/prepisy.json`, `data/zaznamy.json`
> a `data/osoby.py`. `cteni.md` už neměň. U každého rozdílu se vrať k obrázku a napiš, které čtení je lepší a podle čeho
> (tvar písmen, stejné písmeno nebo číslice jinde u téhož písaře).
>
> **3. Vazby.** U každé osoby, kterou tyto zápisy dokládají: co přesně dokládá vazbu na rodiče a na dítě? Mohl by to být
> jmenovec? Sedí věk, dům, povolání, vyznání a obec? Je stav (`doc` / `prob`) oprávněný?
>
> **4. Zpráva** `zprava.md`: tabulka nálezů podle závažnosti (klíč nebo číslo osoby, co je v datech, co čteš ty, důvod,
> jistota, co by rozhodlo), pak zápisy, které obstály. Co jsi nestihl nebo nešlo přečíst, výslovně uveď.

## Zadání pro velký audit
> Body 1–4 ze zadání pro malou kontrolu (jen pro přidělená čísla zápisů). Pomocník na vazby místo nich dostane body 5–7:
>
> **5. Přímá linie.** Projdi `P` v `data/osoby.py` od výchozí osoby nahoru. U každé vazby rodič–dítě urči doklad
> (klíč zápisu nebo dokument) a sílu: *přímý doklad* / *úsudek* / *jen rodina nebo cizí strom* / *bez dokladu*. Vypiš
> vazby slabší než přímý doklad a ty s více kandidáty, a kolik předků nad nimi by padlo, kdyby byly špatně. Hledej
> i nemožnosti: věk rodičů, dítě po smrti matky, stejná událost u dvou osob.
>
> **6. Postup.** Projdi `data/research_log.md` po částech. Které výsledky „nenalezeno“, na nichž stojí další
> rozhodnutí, nejsou doložené přečtenými snímky? Mohla být ves u jiné fary nebo příjmení psané jinak?
>
> **7. Vynechané cesty.** Nejvýš 10 návrhů podle poměru přínosu a práce: koho by to dalo, ve které knize, proč to
> čekáš a že to v deníku ještě není.
>
> Zprávu začni shrnutím do 15 řádků: nejvážnější nálezy a zda bys rodokmenu v této podobě věřil. Žijící lidi nerozebírej.
