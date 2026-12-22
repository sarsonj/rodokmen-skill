# Nastavení
Nic nastavovat nemusíte, výchozí hodnoty stačí. Pokud ale chcete něco změnit, tady je přehled všeho, co jde.
Nejjednodušší je říct to Claudovi („nastav mezipaměť snímků na 10 GB“, „změň název webu“), ruční úprava funguje taky.

## Pro celý počítač (všechny projekty)
Pokud střídáte Claude Code a Codex, používejte stejné složky pro všechny projekty. Vlastní hodnoty nastavte v prostředí, ze kterého aplikace spouštíte. Codex nepřebírá nastavení Claude Code. Před stahováním ověřte v obou aplikacích příkazem `python3 -I tools/slusne.py stav`, že používají stejnou složku a vidí stejné pauzy. Pokud se liší nebo se stav drží jen v paměti, pokračujte bez připojení k archivům.

| Proměnná | Co mění | Výchozí hodnota |
|---|---|---|
| `RODOKMEN_SNIMKY_GB` | největší velikost mezipaměti stažených snímků v GB (smí být i desetinná, např. `"2.5"`); nad limitem se mažou nejdéle nepoužité snímky | `5` |
| `RODOKMEN_SNIMKY` | složka mezipaměti snímků, třeba na jiném disku | `~/.cache/rodokmen_snimky` (Windows `%LOCALAPPDATA%\rodokmen_snimky`) |
| `SLUSNE_STAV` | složka se stavem brzdy (kdy se naposledy ptala kterého archivu, pauzy po zablokování) | `~/.cache/rodokmen_slusne` (Windows `%LOCALAPPDATA%\rodokmen_slusne`) |
| `RODOKMEN_SDILENE` | složka společná všem rodokmenům: co Claude zjistil o farách a knihách (jména předků tam nepatří) a vaše souhlasy s podmínkami portálů | `~/.rodokmen_sdilene` |
| `SLUSNE_CURL` | cesta k programu `curl`, když ho brzda nenajde nebo najde nefunkční | `curl` z PATH, na Windows záložně `C:\Windows\System32\curl.exe` |

Jen pro Claude Code můžete použít také `~/.claude/settings.json` (Windows `C:\Users\<jméno>\.claude\settings.json`). Zachovejte ostatní nastavení a doplňte například
```json
{
  "env": {
    "RODOKMEN_SNIMKY_GB": "10",
    "RODOKMEN_SNIMKY": "D:\\rodokmen_snimky"
  }
}
```
Po změně restartujte aplikaci. Velikost mezipaměti ověříte příkazem `python3 -I tools/cache.py stav`
ve složce projektu, vypíše např. „… MB z 10 GB“. Po přesunu `RODOKMEN_SNIMKY` začíná mezipaměť nanovo (starou
složku můžete smazat nebo přesunout ručně). Po přesunu `SLUSNE_STAV` brzda zapomene probíhající pauzy, proto ho
neměňte hned po zablokování archivem.

Složka `~/.rodokmen_sdilene` není součástí projektu, takže se nezálohuje s ním. Nemažte ji, a když přecházíte na jiný
počítač, zkopírujte ji také.

## Pro jeden projekt
- **Web** – název, popis, patička, kontakt, rodinná otázka a odpověď pro přihlášení, úvodní text s fotkou a příběh
  rodu jsou v `data/web.json` v projektu. Popis všech položek je v [`skills/rodokmen/reference/web.md`](../skills/rodokmen/reference/web.md).
- **Hlídač sítě** – zapnete ho příkazem `novy_projekt.py <projekt> --hlidac` a vypnete příkazem
  `novy_projekt.py <projekt> --bez-hlidace` (viz [Bezpečnost](../README.md#bezpečnost)).
- **`.claude/settings.json` projektu** obsahuje zákaz přímého `curl`/`wget` a případně hlídač sítě. Spravuje ho
  skill a při aktualizaci projektu ho doplní. Vlastní položky v tomto souboru zůstanou zachované.

## Co nastavit nejde
Rozestupy mezi dotazy na archivy a pauzy po zablokování jsou v kódu pevně dané. Chrání archivy před přetížením
a vás před zablokováním IP adresy.
