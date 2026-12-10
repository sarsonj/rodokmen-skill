# Práce s rodokmenem v Codexu

Otevři v místním Codexu důvěryhodný klon Rodokmenu. Pracuj s rodinným projektem v samostatné složce. Při další
práci otevři znovu klon Rodokmenu a uveď cestu ke složce projektu. Veškeré projektové příkazy a úpravy dělej v té
složce a navazuj podle jejího `data/STAV.md` a deníku. Verzi a šablonu ber z `SKILL_DIR` v klonu.

## Modely a čtení snímků

- **GPT-6.2 Sol** je výchozí hlavní model pro místní projekt. Vede rozhovor, plánuje, hledá a získává prameny,
  připravuje výřezy, posuzuje souvislosti, zapisuje data a staví web.
- **GPT-6.2 Astra** čte snímky přes vlastního agenta `rodokmen-ctenar`. Použij ho na každý úkol, jehož výsledek
  závisí na skutečném obsahu obrazu. Patří sem i samostatná rodinná fotografie, naskenované PDF, rejstřík, hledání
  zápisu na straně a ověření sporného přepisu. Naskenované PDF podle potřeby připrav jako obrázky stránek.
- Pokud Codex nabízí jen přímý výběr modelu pomocníka, vyber `gpt-6.2-astra` a předej mu pokyny z konfigurace
  [čtenáře](../../../.codex/agents/rodokmen-ctenar.toml).
- Agentovi předej absolutní cesty ke skutečným místním obrázkům, cíl čtení a potřebný kontext, třeba druh matriky
  a popisky sloupců. Přednost mají originál a čitelný výřez. U přílohy bez dostupné cesty požádej uživatele o místní
  kopii. U velkých rešerší dávkuj snímky podle svazku a zachovej pravidla šetrné práce s archivy.
- Před zápisem matričního faktu jako `doc` nech Astru přečíst příslušnou část snímku znovu v novém vlákně agenta,
  bez předchozího přepisu. Podle potřeby připrav výřezy v plném rozlišení pomocí `tools/overit.py`. Sol oba
  výsledky porovná s kontextem, neshody označí jako sporné a zapíše zdroj, přepis a nejistoty.
- Pokud Astra nebo samotný obrázek nejsou dostupné, sděl to uživateli, označ čtení jako neověřené a pokračuj
  v částech práce, které lze udělat bez snímku.

## Prohlížeč a místní projekt

- Pro archiv použij dostupný prohlížeč Codexu a drž se omezení konkrétního portálu v [`portaly.md`](portaly.md).
  Mezi načteními stránek nebo snímků vyčkej alespoň 10 s nebo déle podle portálu. Když prohlížeč chybí, archiv ho
  odmítne nebo snímek nelze předat jako soubor, požádej uživatele o snímek v `pracovni/` a adresu stránky.
- Pro síťové příkazy používej `tools/slusne.py`. Nastavení `.claude/settings.json` a jeho volitelný hlídač jsou
  funkce Claude Code. V Codexu dodržuj brzdu přímo podle hlavního postupu.
- Na Windows používej dostupný Python (`python -I -X utf8`, `py -3 -I -X utf8` nebo funkční `python3 -I -X utf8`),
  `magick` a pro existující `.sh` skripty Git Bash. Pokud `npm run data` nenajde Python spouštěný přes `.bat`, zjisti
  cestu příkazem `python3 -c "import sys; print(sys.executable)"` a přidej adresář s tímto `.exe` na začátek `PATH`
  pro proces sestavení. V PowerShellu zjistíš aktuální datum příkazem `Get-Date -Format yyyy-MM-dd`.
