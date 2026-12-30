# Místo na disku – `tools/uklid.py`

Nejvíc místa neberou data rodokmenu, ale **přepisy konverzací** Claude Code (`~/.claude/projects/`): každý obrázek
načtený do konverzace se do přepisu uloží dvakrát a snímek z prohlížeče navíc jako soubor. Jedno velké kolo tak zabere
2–10 GB, text z něj desítky MB. V aplikaci Claude se přepisy samy nemažou.
- **Do konverzace jen to, co čteš:** celá stránka jako náhled do 1600 px (`nahled`, `--nahled`, jinak
  `magick x.jpg -resize '1600x1600>' x_n.jpg`), písmo z výřezu v plném rozlišení. Stejný obrázek nenačítej podruhé.
  V prohlížeči nejdřív najdi místo, pak jeden snímek; ne snímek po každém kliknutí. Čitelnost má přednost: kde výřez
  nestačí, vezmi větší. Totéž dej do zadání pomocníků.
- **Náhledy, přehledy a kontrolní obrázky** po vytěžení smaž; nech jen snímky, které nejdou snadno stáhnout znovu,
  a stopy k dořešení (`ne_*`, `nalez_*` nebo jméno souboru v deníku).
- **Na konci velkého kola** (a když `uklid.py stav` ukáže přes 5 GB nebo na disku zbývá pod 10 GB):
  1. zapiš do deníku i vedlejší stopy ze závěrů pomocníků, ne jen hlavní nálezy,
  2. `uklid.py zaloha --proved` uloží texty z `pracovni/` do historie (jinak nemají žádnou kopii); s GitHubem i `git push`,
  3. `uklid.py konverzace <id> --archiv` uloží celý text konverzace bez snímků do `archiv_konverzaci/` a ověří ho,
  4. ukaž uživateli výpis a navrhni smazání: `uklid.py konverzace <id> --smazat`, `uklid.py obrazky`, `uklid.py png`.
- **Mazat jen s výslovným souhlasem uživatele** po výpisu, pak s `--proved`. Konverzaci nikdy bez ověřeného archivu,
  nikdy otevřenou; řekni, že v ní už nepůjde pokračovat. Archiv může obsahovat osobní údaje – na web ani do veřejného
  repozitáře nepatří (`*.tar.gz` je v `.gitignore`).
- Nezkracuj kvůli tomu dobu uchování v nastavení Claude Code: platí i pro ostatní projekty uživatele.
