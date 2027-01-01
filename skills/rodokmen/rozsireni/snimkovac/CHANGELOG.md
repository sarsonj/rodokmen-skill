# Snímkovač – přehled změn

Nejnovější verze je nahoře. Číslo své verze najdeš dole v okénku rozšíření. Po každé aktualizaci klikni v `chrome://extensions`
u Snímkovače na kulatou šipku a otevřené stránky archivů obnov (F5).

## 0.28 – pozemkové knihy a kroniky v eBadatelně (1. 1. 2027)
- **0.28.0** eBadatelna, sekce Archiválie (pozemkové knihy, kroniky, urbáře): ukládají se i přehledy ze záložky „Náhledy“.
  Snímky jdou do složky „archiválie <číslo>“, aby se nepomíchaly s matrikou stejného čísla. Název knihy je v `.json`.

## 0.27 – upozornění, že se neukládá (31. 12. 2026)
- **0.27.0** Když otevřeš snímek ve známém archivu a web v tomhle prohlížeči není zapnutý, ukáže se červený štítek s návodem.
  Ozve se i tehdy, když je Snímkovač celý vypnutý nebo mu prohlížeč odebral povolení, a po zapnutí připomene F5.

## 0.26 – NÖ Landesarchiv (30. 12. 2026)
- **0.26.1** eBadatelna: počítadlo ZIPů podle nového limitu archivu, 5 za 24 hodin (dřív 10).
- **0.26.0** Nový archiv: NÖ Landesarchiv (noela.findbuch.net). Uloží celý snímek najednou, stav ukazuje trvalý odznak.

## 0.25 – náhledy z eBadatelny (27.–30. 12. 2026)
- **0.25.5** Vademecum: oprava chyby, kvůli které se nic neuložilo, když nad prohlížečem snímků byla lišta archivu.
  Do souborů `.json` se už nezapisují dočasné kódy z adresy.
- **0.25.4** FamilySearch: štítek hlásí odpojené rozšíření, pojmenuje se i ručně stažená strana a u neúspěchu je vidět příčina.
- **0.25.3** eBadatelna: srozumitelná hláška, když kniha tolik snímků nemá.
- **0.25.2** FamilySearch: strany jedné knihy jdou do jedné složky.
- **0.25.1** eBadatelna: u náhledů uložených dřív je to vidět hned po otevření, i s datem.
- **0.25.0** eBadatelna: ze záložky „Náhledy“ se ukládá přehled s čísly snímků.

## 0.24 – FamilySearch (27. 12. 2026)
- **0.24.1** Velký štítek, jestli je otevřená strana stažená.
- **0.24.0** Nový web: FamilySearch. Na otevřené straně jednou klikne na vlastní tlačítko webu „Stáhnout“ (jde vypnout),
  jinak skládá stranu z toho, co vidíš.

## 0.23 – uloženo, nebo ne (26. 12. 2026)
- **0.23.0** eBadatelna: trvalý odznak, jestli je zobrazený snímek uložený.

## 0.22 – počítadlo ZIPů (25.–26. 12. 2026)
- **0.22.3** SOA Třeboň: nenačtená místa se už neukládají jako černá.
- **0.22.2** Hláška, když se rozšíření odpojí a přestane ukládat.
- **0.22.1** Focené weby (AHMP): při přechodu na další snímek zůstává přesně stejné přiblížení. Staré černé kousky se samy smažou.
- **0.22.0** eBadatelna: počítadlo ZIPů za 24 hodin.

## 0.21 – celá strana v plném rozlišení (25. 12. 2026)
- **0.21.7** AHMP: nefotí dvakrát přes sebe, panel se nedostane do snímku.
- **0.21.6** AHMP: do snímku se nevlepí kus předchozí strany.
- **0.21.5** AHMP: nenačtená (černá) místa se neuloží a vyfotí se znovu.
- **0.21.4** AHMP: správný rozměr stran na šířku a méně problikávání.
- **0.21.3** AHMP, SOA Litoměřice: pozná stránku zmenšenou v prohlížeči a poradí Ctrl+0.
- **0.21.2** Strana se neztratí ani při rychlém přepnutí na další.
- **0.21.1** Tlačítka panelu drží na místě. SOA Třeboň zachová výřez z adresy.
- **0.21.0** Soubor `.json` říká, jestli je uložená celá strana v plném rozlišení.

## 0.20 – Digitální badatelna (10. 12. 2026)
- **0.20.3** Fotí jen z karty, která je vpředu, a jen když se pohled mezitím nezměnil.
- **0.20.2** AHMP: „Další pole“ se už nezasekne na spodních polích.
- **0.20.1** AHMP: signatura knihy se bere ze záhlaví prohlížeče.
- **0.20.0** Nové archivy: nový katalog AHMP, SOA Litoměřice a ZA Opava.

## 0.19 – Vademecum (7. 12. 2026)
- **0.19.0** Nový archiv: Národní archiv – Vademecum. Snímky se pojmenují podle knihy a čísla.

## 0.18 – MZA ARON (25. 11. – 4. 12. 2026)
- **0.18.4** Matricula: trvalý odznak se stavem aktuálního snímku.
- **0.18.3** SOA Třeboň: mřížka se nepřepočítá uprostřed práce.
- **0.18.2** MZA ARON: funguje minimapa a pole podle přiblížení.
- **0.18.1** MZA ARON: zachytí i dlaždice načtené jako obrázky.
- **0.18.0** Nový prohlížeč: MZA ARON (lánové rejstříky, rektifikační akta).

## 0.17 – fronta ZIPů z eBadatelny (21. 11. 2026)
- **0.17.4** Fronta se nezasekne a jde vyprázdnit i během stahování.
- **0.17.3** Dlaždice se neztratí, když prohlížeč restartuje pozadí rozšíření.
- **0.17.2** Panel fronty jde přesunout, polohu si pamatuje.
- **0.17.1** Fronta funguje i na stránce knihy bez čísla v adrese.
- **0.17.0** Fronta připraví další knihu, zvýrazní tlačítko a upozorní. Stahování vždy spouštíš ty.

## 0.16 – první zveřejněná verze (14.–21. 11. 2026)
- **0.16.5** Vlastní ikona.
- **0.16.4** AHMP: pojistky proti extrémnímu přiblížení, panel se po focení vždy vrátí.
- **0.16.3** MZA: neukládá snímek, na který stránka skočila sama. Zrušené dlaždice se nepočítají jako chyby.
- **0.16.1–0.16.2** Matricula: ukládá původní soubor a nebrzdí listování.
- **0.16.0** Kalibrace: potřebné přiblížení se pro každý web jednou naučí a zamkne.

## 0.1–0.15 – vývoj před zveřejněním (14. 11. 2026)
- Archivy v pořadí, jak přibývaly: eBadatelna SOA Praha, MZA Acta Publica, SOA Třeboň, Matricula, AHMP Praha Publica.
- Panel s mapou pokrytí, cíle Přehled / Čtení / Záznam, mřížka polí a analýza stránky pro přidání dalšího archivu.
