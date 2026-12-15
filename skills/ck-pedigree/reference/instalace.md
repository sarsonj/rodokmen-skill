# Príprava počítača a projektu (Fáza 0)

Čítaj pri zakladaní projektu alebo keď nejaký nástroj chýba či padá pri inštalácii.

## Nástroje
Skontroluj: `python3 --version` (≥ 3.9), `node --version` (≥ 22.12, kvôli Astru 7), `magick -version` (ImageMagick 7; ak je len
verzia 6 s príkazom `convert`, nástroje ju mimo Windows použijú samy), `git --version`.
**Keď sa ImageMagick nedá nainštalovať** (napr. Mac bez práv na Homebrew, firemný počítač), nevadí: `vyrez.py`,
`ramecek.py` a `overit.py` použijú knižnicu Pillow (`tools/obrazky.py`) – pri prvom použití si ju samy nainštalujú
do `.venv-obrazky` v projekte (jednorazovo, potrebuje internet). Ručne: `python3 -m venv .venv-obrazky &&
  .venv-obrazky/bin/python -m pip install pillow`. Inštaláciu ImageMagicku potom už neskúšaj znova. Bez ImageMagicku
ide aj `aron_img.py` (snímky z ARONu: zmenšenie, výrez aj skladanie dlaždíc cez Pillow; plné rozlíšenie bez výrezu
uloží sken bez úprav a nepotrebuje nič) a výrezy z medzipamäte (`cache.py`, napr. Portafontium). Niektoré ďalšie
nástroje (mapa knihy, eBadatelna, SOA Litoměřice) ImageMagick zatiaľ potrebujú.
Čo chýba, pomôž nainštalovať. Inštaláciu systémových vecí nechaj používateľa potvrdiť; interaktívne príkazy mu daj
s predponou `!`, nech ich spustí sám.
- **macOS:** Homebrew `brew install python node imagemagick git`.
- **Windows:** winget alebo inštalátory z python.org, nodejs.org, imagemagick.org. **winget vždy s plnými prepínačmi**,
  inak spadne na otázke k zdroju msstore („Error reading input in prompt“):
  `winget install --id <balík> --source winget --accept-source-agreements --accept-package-agreements`
  (balíky `Python.Python.3.12` + `--scope user`, `OpenJS.NodeJS.LTS`, `ImageMagick.ImageMagick`, `Git.Git`).

## macOS: https a certifikáty
Over: `python3 -I -c "import urllib.request; urllib.request.urlopen('https://aron.vychodoceskearchivy.cz')"`.
Python z python.org po inštalácii nemá certifikáty (`CERTIFICATE_VERIFY_FAILED`) – nech používateľ spustí
`Install Certificates.command` v priečinku `/Applications/Python 3.x/`, alebo použi Python z Homebrew (`/opt/homebrew/bin/python3`).

## Windows
- **Python:** `python3` tam býva len nefunkčný alias z Microsoft Store („Python nebyl nalezen“) – skontroluj
  `python --version` (prípadne `py -3 --version`) a vo všetkých príkazoch skillu namiesto `python3 -I` používaj
  `python -I -X utf8` (ak funguje len launcher, tak `py -3 -I -X utf8`). `-I` ignoruje premennú `PYTHONUTF8`; bez
  `-X utf8` je výstup do rúry alebo súboru v cp1250 – diakritika sa rozbije a niektoré nástroje spadnú na znakoch ako „→“.
- Skontroluj, **ktorý** Python to je (`which -a python`) – môže byť pribalený k inému programu (Inkscape, GIMP…) a nemať
  certifikáty. Over https: `python -I -c "import urllib.request; urllib.request.urlopen('https://aron.vychodoceskearchivy.cz')"`.
  Pri `CERTIFICATE_VERIFY_FAILED` nainštaluj bežný Python (winget vyššie) a volaj ho plnou cestou
  `"$LOCALAPPDATA/Programs/Python/Python312/python.exe"` (do PATH sa dostane až po reštarte Claude Code).
- **ImageMagick:** `winget install --id ImageMagick.ImageMagick --source winget --accept-source-agreements --accept-package-agreements`;
  do PATH sa dostane až po reštarte Claude Code (dovtedy pred príkazmi `export PATH="/c/Program Files/ImageMagick-7…:$PATH"`
  s presným priečinkom z `C:\Program Files`). **Nikdy `convert`** (systémový nástroj Windows), vždy `magick`.
- Skripty `.sh` spúšťaj cez Git Bash (`bash tools/…`). Dlhšie jednorazové skripty v Pythone nepíš ako heredoc
  (`python - <<EOF`), v Git Bash občas spadnú na „unexpected EOF“ – zapíš ich do súboru v `pracovni/` a spusti.
- Tieto pravidlá zapíš hneď po založení projektu do jeho `CLAUDE.md`, nech platia aj nabudúce, a daj ich do zadania
  pomocníkom (ďalšie pasce pri práci: `matriky.md` → Technické pasce (Windows)).

## Prenos projektu na iný počítač (napr. z macOS na Windows)
1. **Smeti z macOS:** kópia cez USB disk alebo iný než macový disk prinesie tisíce súborov `._*` a `.DS_Store` (aj
   v `.git` – git potom hlási „non-monotonic index“). Zmaž ich v priečinku projektu:
   `find . -name '._*' -delete && find . -name '.DS_Store' -delete`.
2. **Prostredia Pythonu** (`.venv-obrazky`, `.venv-nasadenie`) z iného systému nefungujú – zmaž ich; `obrazky.py`
   a `nasadit_ftp.py` si pri ďalšom použití vytvoria nové.
3. **`web/node_modules`** z iného systému tiež nefunguje (napr. „astro“ sa nenájde) – v `web/` spusti `npm ci`.
4. **Aktualizácia projektu** na novom počítači (`novy_projekt.py <priečinok projektu>`) zapíše do strážcu siete Python
   tohto počítača; inak sa strážca potichu nespustí (`kontrola.py` na to upozorní).

## Prehliadač pre Clauda
Potrebuješ ho pre archívy, ktoré nástroje nepúšťajú (SOA Praha, MZA Brno, SOA Třeboň, ZA Opava, hľadanie v SOA
Litoměřice). Keď predkovia žili tam a nemáš nástroje `mcp__…playwright…`, ponúkni doplnok Playwright:
`/plugin install playwright@claude-plugins-official` (daj ho používateľovi s `!` ako
`claude plugin install playwright@claude-plugins-official`), potom reštart Claude Code. Inou možnosťou je Claude in Chrome
(`/chrome`); postupy v `portaly.md` sú vyskúšané hlavne s Playwrightom (snímka obrazovky do súboru), **ZA Opava
ide len v Claude in Chrome** (Playwright tamojšia ochrana proti robotom od 11/2026 nepustí).
Bez prehliadača nech používateľ posiela snímky obrazovky.

## Založenie projektu
1. Opýtaj sa, kde má projekt byť (navrhni `~/Rodokmen`), a založ ho: `python3 -I SKILL_DIR/tools/novy_projekt.py <priečinok>`.
   Ak chce používateľ najprv vidieť, ako web vyzerá, založ vedľa ukážku: `… novy_projekt.py ~/Rodokmen-ukazka --ukazka`,
   potom `cd web && npm install && npm run nahled` (na pozadí) a pošli mu odkaz http://localhost:4321.
   Ukážka patrí len do nového priečinka, do existujúceho projektu ju skript nedá. Priečinok, v ktorom už je niečo iné než
   `dokumenty/` a git, odmietne; ak tam projekt naozaj má byť, pridaj `--do-existujuceho`.
2. Opýtaj sa, či zapnúť **strážcu siete** (`… novy_projekt.py <priečinok> --hlidac`, vypnutie `--bez-hlidace`).
   Vysvetli jednou vetou: archívy blokujú IP adresu po sérii rýchlych dopytov. Strážca je malý skript v projekte
   (`tools/hlidac_site.py`), ktorý pred každým príkazom skontroluje, že sťahovanie ide cez brzdu, a inak ho zamietne.
   Sám nič nesťahuje. Bez neho platia len pravidlá brzdy a zákaz priameho `curl`/`wget` v `.claude/settings.json`.
3. V projekte `git init` a prvé uloženie (git = história zmien, keby sa niečo pokazilo). Odporuč pokračovať v Claude Code
   **z tohto priečinka** (súbor `CLAUDE.md` v ňom zabezpečí, že nabudúce nadviažeš).
4. Vyplň v `data/STAV.md` sekciu „Pre koho“ (v starších projektoch „Pro koho“) a v `data/web.json` názov webu („Rodokmeň Novákovcov“), hneď ako poznáš
   priezvisko východiskovej osoby (šablóna je prázdna).
