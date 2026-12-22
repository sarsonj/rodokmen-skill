# Příprava počítače a projektu (Fáze 0)

## Síť a oprávnění
Před připojením ověř souhlas a rozsah (verze na GitHubu, archivy, stahování a instalace balíčků). Při čekání, odmítnutí či nedostatku oprávnění vysvětli omezení a pokračuj offline. Síť nepovoluje změny projektu ani nastavení. Podmínky portálů řeš zvlášť.

- **Codex** nepřebírá nastavení ani hlídač Claude Code. Volitelné `--codex` žádá v projektovém `.codex/config.toml` síť a zápis do tří složek níže. Vysvětli to, ukaž skutečné cesty a volbu přidej jen se souhlasem se sítí i nastavením. Při odmítnutí pokračuj offline. Respektuj varování, nepřepisuj existující konfiguraci. Po změně ať uživatel restartuje Codex v projektu a potvrdí důvěru.
- **Jen v Claude Code** při založení i po aktualizaci s hláškou „Hlídač sítě: vypnutý“ nabídni `--hlidac` (vypnutí `--bez-hlidace`). Vysvětli riziko blokace IP po rychlých dotazech. `tools/hlidac_site.py` nic nestahuje, před každým příkazem zamítne stahování mimo brzdu i WebFetch na archivy. Bez něj platí brzda a zákaz přímého `curl`/`wget` v `.claude/settings.json`. Po aktualizaci ať uživatel restartuje Claude Code.
- **I s těmito volbami `novy_projekt.py` projekt aktualizuje.** Na existující složku ho spusť jen se samostatným souhlasem s aktualizací.

Před návštěvou archivů i po restartu porovnej cesty a práva zápisu v používaných aplikacích. Brzda (`SLUSNE_STAV`) a snímky (`RODOKMEN_SNIMKY`) mají pod `~/.cache/` (Windows `%LOCALAPPDATA%`) složky `rodokmen_slusne` a `rodokmen_snimky`, přehledy a souhlasy (`RODOKMEN_SDILENE`) sídlí v `~/.rodokmen_sdilene`. Proměnné prostředí mají přednost. Ověř cestu „Stav“ i blokace (`python3 -I tools/slusne.py stav`). Při dočasné náhradě, stavu jen v procesu či neověřeném sdílení brzdy archivy neotvírej ani v prohlížeči.

Složku a limit snímků měň jen se souhlasem v prostředí uživatele. V Claude Code také přes `~/.claude/settings.json` (`"env": {"RODOKMEN_SNIMKY_GB": "<GB>", "RODOKMEN_SNIMKY": "<složka>"}`). Zachovej ostatní nastavení a restartuj aplikaci.

## Nástroje
Zkontroluj: `python3 --version` (≥ 3.9), `node --version` (≥ 22.12, kvůli Astru 7), `magick -version` (ImageMagick 7; je-li jen verze 6
s příkazem `convert`, nástroje ji mimo Windows použijí samy), `git --version`.
Chybějící pomoz doinstalovat, systémové instalace nech potvrdit. Interaktivní příkazy dávej uživateli do terminálu bez `!` (v Claude Code s `!`).
- **macOS:** Homebrew `brew install python node imagemagick git`.
- **Windows:** winget nebo instalátory z python.org, nodejs.org, imagemagick.org. **winget vždy s plnými přepínači**,
  jinak spadne na otázce ke zdroji msstore („Error reading input in prompt“):
  `winget install --id <balík> --source winget --accept-source-agreements --accept-package-agreements`
  (balíky `Python.Python.3.12` + `--scope user`, `OpenJS.NodeJS.LTS`, `ImageMagick.ImageMagick`, `Git.Git`).

## macOS: https a certifikáty
Certifikáty na všech systémech řeš až při chybě prvního schváleného dotazu přes brzdu. U Pythonu z python.org při `CERTIFICATE_VERIFY_FAILED` ať uživatel spustí
`Install Certificates.command` ve složce `/Applications/Python 3.x/`, nebo použij Python z Homebrew (`/opt/homebrew/bin/python3`).

## Windows
- Místo aliasu Microsoft Store `python3` („Python nebyl nalezen“) ověř `python --version` nebo `py -3 --version`. Všude nahraď `python3 -I` za `python -I -X utf8` nebo `py -3 -I -X utf8`. `-I` ignoruje `PYTHONUTF8`, výstup v cp1250 do roury či souboru kazí češtinu a selže na „→“.
- Ověř původ Pythonu (Git Bash `which -a python`, PowerShell `Get-Command python -All`). Pythonu z Inkscape či GIMPu mohou chybět certifikáty. Při `CERTIFICATE_VERIFY_FAILED` nainstaluj běžný Python přes winget. Do restartu volej ověřenou cestu v Git Bash `"$LOCALAPPDATA/Programs/Python/Python312/python.exe"`, v PowerShellu `& "$env:LOCALAPPDATA/Programs/Python/Python312/python.exe"`.
- **ImageMagick:** po instalaci přes winget restartuj aplikaci kvůli PATH (do té doby v Git Bash `export PATH="/c/Program Files/ImageMagick-7…:$PATH"` s přesnou složkou z `C:\Program Files`). **Nikdy `convert`** (systémový nástroj Windows), vždy `magick`.
- Skripty `.sh` spouštěj přes Git Bash (`bash tools/…`). Delší jednorázové skripty v Pythonu nepiš jako heredoc
  (`python - <<EOF`), v Git Bash občas spadnou na „unexpected EOF“ – zapiš je do souboru v `pracovni/` a spusť.
- Tato pravidla zapiš hned po založení projektu do jeho `CLAUDE.md`, ať platí i příště, a dej je do zadání pomocníkům
  (další pasti při práci: `matriky.md` → Technické pasti (Windows)).

## Prohlížeč
U SOA Praha, MZA Brno, SOA Třeboň, ZA Opava i hledání v SOA Litoměřice dodrž `portaly.md`. Bez potřebného ovládání či časovače požádej o snímek obrazovky. Před navigací či kliknutím na další stránku čekej podle pravidel brzdy (časy podle archivu prodluž).
- V Playwrightu použij `browser_wait_for` s `time: 10`, v Claude in Chrome začni každou dávku `browser_batch` krokem `computer` `wait` 10 s. V Codexu použij dostupné časované čekání.
- Jen v Claude Code při potřebě prohlížeče a chybějícím `mcp__…playwright…` nabídni `/plugin install playwright@claude-plugins-official` (uživateli `! claude plugin install playwright@claude-plugins-official`), pak restart. Playwright umí snímky do souboru. Alternativou je Claude in Chrome (`/chrome`), pro ZA Opava jediná možnost (od 11/2026 ochrana blokuje Playwright).

## Pomocníci
Pro běžné hledání v Claude Code Agent s `model: "sonnet"`, v Codexu `spawn_agent` s levnějším modelem. U obtížného písma viz `matriky.md`. Modely i `/model` jen podle nabídky aplikace.

## Založení projektu
1. Dohodni složku (navrhni `~/Rodokmen`) a spusť `python3 -I "SKILL_DIR/tools/novy_projekt.py" "<složka>"` s dohodnutými volbami. Na přání založ nejdřív ukázku vedle v `~/Rodokmen-ukazka` s `--ukazka` a pokračuj podle Fáze 4.
2. V projektu `git init` a první uložení (git = historie změn pro případ chyby). Doporuč pokračovat **z této složky**.
3. Jakmile znáš příjmení výchozí osoby, vyplň „Pro koho“ v `data/STAV.md` a název webu v `data/web.json` („Rodokmen Novákových“).
