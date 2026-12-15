# Rodinný web – stavba, nastavenie, zverejnenie

Web je statický (Astro + vyhľadávanie Pagefind), dáta berie z `data/` cez `tools/export_web.py`.
Stránky: úvod (nadtitul a slogan, vejár, štatistiky, rody, kapitoly histórie, mapa, zaujímavosti, otvorené otázky),
príbeh, zaujímavosti, rody, stránka rodu, mapa (OpenStreetMap), vejár cez celú obrazovku s hľadaním (kruh/polkruh, počet generácií, vejár od ľubovoľnej osoby), zoznam predkov,
zápisy (s výrezom, rámčekom, prepisom a prekladom), stránka osoby (životná os, udalosti, rodina), rodiny,
„Čo hľadáme“, výskumný denník, hľadanie (aj pole v hlavičke).
**Vzhľad (od 0.16.0):** návrh z Claude Design – písma Cormorant Garamond (nadpisy) a Source Sans 3 (text) uložené
priamo na webe cez balíčky `@fontsource` (licencia SIL OFL, žiadne Google Fonts), tlmené farby podľa rodov.
Texty webu sú po slovensky.

## Príkazy (v priečinku `web/`)
| príkaz | čo robí |
|---|---|
| `npm install` | raz na začiatku (stiahne knižnice, ~1 minúta) |
| `npm run data` | prevedie dáta do webu (vždy po zmene dát; `scripts/data.mjs` si sám nájde funkčný Python 3) |
| `npm run build` | zostaví web do `dist/` |
| `npm run nahled` | dáta + build + náhľad na http://localhost:4321 (Ctrl+C ukončí) |
| `npm run dev` | vývojový režim pri úpravách vzhľadu |
| `npm run nasadit-cloudflare` | dáta + build + nahratie na Cloudflare (predvolené) + kontrola |
| `npm run nasadit` | dáta + build + nahratie na Netlify + kontrola |
| `npm run overit` | kontrola nasadeného webu bez prihlásenia (rodinná otázka × ochrana tímu Netlify / stránka Cloudflare) |

Náhľad spúšťaj na pozadí a používateľovi pošli odkaz. Vzhľad si over sám (snímka obrazovky cez prehliadač, ak je k dispozícii).

## `data/web.json`
```json
{
 "nazev": "Rodokmeň Novákovcov",
 "popis": "Popis pre vyhľadávače a zdieľanie (web je ale noindex).",
 "zapati": "Vytvorené pomocou ck-pedigree z digitalizovaných matrík SOA Zámrsk (portál ARON)",
 "kontakt": {"jmeno": "Petrovi", "email": "petr@example.cz"},
 "ochrana_zijucich": "plna",
 "prihlaseni": {"uvod": "Tento web je len pre rodinu.", "otazka": "Ako sa volal pes u babky v Holiciach?", "odpoved": "Alík"},
 "uvod": {"nadtitul": "Rodina Novákovcov · Rodokmeň a rodinný archív", "nadpis": "Kováči z Holíc.\nJedenásť generácií.",
          "odstavce": ["2–3 vety, ktoré zaujmú"], "foto": "klic_obrazku_vo_vyrezoch", "foto_popis": "…"},
 "pribeh": {"menu": "Príbeh Novákovcov", "rod": 8, "tlacitko": "Prečítať príbeh Novákovcov",
            "nadpis_na_uvodu": "Od kovárne k železnici", "perex": "Jedna-dve vety o histórii rodu."},
 "rody": {"8": {"remeslo": "kováči", "miesto": "Holice, Ostřetín"}},
 "zajimavosti_na_uvodu": [{"nadpis": "Najstarší predok", "text": "Kováč Jakub, okolo 1665.", "rod": 8}]
}
```
- **Viac prijatých odpovedí (ck-pedigree):** `"odpoved": ["Alík", "Alik", "pes Alík"]` – stačí ktorákoľvek (porovnáva sa bez
  diakritiky a veľkých písmen, duplicity zmiznú). Platí pre nginx, Netlify, Cloudflare aj `.htaccess`.
- `kontakt.jmeno` je v 3. páde („Napíšte Petrovi na …“ na prihlasovacej stránke); `kontakt.email` sa ukáže pri
  otvorených otázkach („ozvite sa na …“).
- `zapati` = text pätičky; slovo „ck-pedigree“ v ňom sa stane odkazom na skill na GitHube.
- **Úvodná stránka (všetko nepovinné – bez kľúča sa text vezme z dát):**
  - `uvod.nadtitul` – riadok nad sloganom; bez neho „<názov webu bez slova Rodokmeň> · Rodokmeň a rodinný archív“,
    pod ním vždy „Od … storočia“ podľa najstaršieho roku v rodokmeni.
  - `uvod.nadpis` – slogan, riadky oddelené `\n` (každý ostane celý, písmo sa prispôsobí); bez neho
    „N rodov. M generácií. Jedna krv.“
  - `uvod.odstavce` – úvodný text; bez neho prvá veta `lead` z príbehu.
  - `pribeh.nadpis_na_uvodu`, `pribeh.perex` – blok histórie na úvode (inak názov a `lead` z `pribeh.md`);
    kapitoly histórie = nadpisy `## Názov (roky)` v `data/pribeh.md`, rod kapitoly podľa osôb, na ktoré odkazuje.
  - `rody` – pri čísle rodu (8–15) `remeslo` a `miesto` pre karty rodov na úvode a na stránke Rody
    (inak prvá veta popisu rodu z `LINES`).
  - `zajimavosti_na_uvodu` – karty zaujímavostí; `rod` = číslo alebo názov rodu (farba karty), karta odkazuje na
    rovnomenný nadpis v `data/zajimavosti.md`.
  - Otvorené otázky z `ISSUES`, ktorých odpoveď začína „Priorita 1:“ (2, 3), sa ukážu na úvode v bloku „Čo ešte hľadáme“.
- **Prihlásenie:** otázka, na ktorú pozná odpoveď len rodina (nie ľahko dohľadateľná na sociálnych sieťach).
  Odpoveď sa porovnáva bez diakritiky a veľkých písmen a musí obsahovať písmená alebo číslice z latinky (azbuka
  a samotné symboly nejdú). Na serveri aj v cookie prehliadača je len jej odtlačok (SHA-256),
  samotná odpoveď sa nikam neukladá. Krátku alebo bežnú odpoveď (meno, obec) však ide z odtlačku uhádnuť skúšaním,
  preto nech ju používateľ nepoužíva ako heslo inde. Bez odpovede nasadenie (`npm run nasadit-cloudflare`, `nasadit`, `deploy-caprover`)
  skončí chybou; otvorený web len výslovne cez `"otevreny": true` v `prihlaseni`
  a len s `"ochrana_zijucich": "plna"` (inak nasadenie tiež skončí chybou).
  Je to ľahká ochrana proti náhodným návštevníkom, nie bankové zabezpečenie – citlivé veci na web nepatria.
- `uvod.foto` = kľúč obrázka vo `vyrezy/` (ulož cez `vyrez.py`).
- `pribeh`: `menu` a `tlacitko` pomenuj podľa hlavného rodu („Príbeh Novákovcov“), `rod` = číslo rodu (8–15).
  Bez vyplneného `uvod` ukáže úvodná stránka aspoň názov a `lead` príbehu. Pozri `pribehy.md`.
- Šablóna `web.json` je prázdna – názov nastav hneď, ako poznáš priezvisko východiskovej osoby (`kontrola.py` hlási zvyšky ukážky).
- `citlive_schvaleno`: zoznam úryvkov textu, ktoré používateľ na webe schválil (napr. `["oběsil se ve stodole"]`) –
  `kontrola.py` ich potom nehlási ako `CITLIVÉ`. Úryvok musí obsahovať hlásené slovo; keď sa text zmení, hlási sa znova.
- `ochrana_zijucich`: `"plna"` (v novom projekte), `"vyberova"` alebo `"vypnuta"` (aj keď kľúč chýba – staršie projekty) – čo web ukáže o žijúcich
  (`soukromi.md` → Ochrana žijúcich na webe). Iná hodnota je chyba a export sa zastaví. Na skúšku bez zmeny nastavenia:
  `python3 -I tools/export_web.py --ochrana=plna`; čo sa skryje a kde je meno chránenej osoby vo voľnom texte:
  `python3 -I tools/kontrola.py --zijuci`.

## Zverejnenie na Cloudflare (predvolené, zadarmo)
Nasadzovanie aj prenos sú zadarmo bez limitu; brána beží pred každým súborom a to sa počíta do 100 000 požiadaviek denne
(stránka webu je asi 20–40 požiadaviek → tisíce zobrazení denne; po vyčerpaní vracia web do polnoci UTC chybu 429).
1. **Účet:** ak používateľ nemá účet Cloudflare, nech si ho **najprv** založí na dash.cloudflare.com (zadarmo, stačí e-mail)
   a potvrdí e-mail z pošty – registrácia sa do dvoch minút prihlásenia nezmestí. Až keď je v dashboarde prihlásený, pokračuj.
2. **Prihlásenie:** spusti sám na pozadí `cd web && npx -y wrangler@4 login` – otvorí prehliadač. Povedz používateľovi:
   „Otvorí sa stránka Cloudflare – klikni na **Allow**, máš na to asi 2 minúty.“ Overenie: `npx -y wrangler@4 whoami`.
   - **„Application authorization failed / Authentication error, please login“:** prehliadač nie je v Cloudflare prihlásený
     (typicky hneď po registrácii, alebo iné okno/anonymné okno). „Retry authorization“ nepomôže, keď login medzitým
     vypršal. Nech sa používateľ v tom prehliadači prihlási na dash.cloudflare.com, potom spusti `wrangler login` znova
     (nový odkaz). Odkaz bez otvorenia prehliadača: `npx -y wrangler@4 login --browser=false`.
   - „Timed out waiting for authorization code“ = vypršali 2 minúty, spusti login znova.
3. **Adresa webu:** web pobeží na `https://rodokmen.<název>.workers.dev` (`rodokmen` = názov webu na účte, `<název>` =
   subdoména účtu). Vymysli 2–3 názvy podľa rodu (malé písmená
   bez diakritiky, pomlčky: `novakovi`, `novakovi-holice`, `rod-novaku`), over ich
   `cd web && node scripts/nasadit_cloudflare.mjs --volno novakovi novakovi-holice rod-novaku` (pýta sa DNS Cloudflare,
   adresu tým „nevyplašíš“) a používateľovi ponúkni len voľné. Vybraný zapíš do `data/web.json` ako
   `"cloudflare": {"nazev": "novakovi"}`. Názov je subdoména celého účtu Cloudflare (založí sa pri prvom nasadení,
   zmeniť ide len v administrácii); keby bol predsa obsadený, nasadenie skúsi variant s číslom a povie ho.
   **Ak má používateľ účet Cloudflare už skôr**, použije sa jeho existujúca subdoména a názov z `web.json` sa nepoužije –
   adresu potom povie až nasadenie. Subdoména je na účte len jedna a cez API ju zmeniť nejde (len v administrácii).
   **Druhý rodokmeň na rovnakom účte** potrebuje iný názov webu, inak by prvý web prepísal: opýtaj sa naň (napr.
   `rodokmen-dvorakovi`), zapíš `"cloudflare": {"web": "rodokmen-dvorakovi"}` a ukáž celú adresu
   `https://rodokmen-dvorakovi.<subdoména>.workers.dev`. Nasadenie to samo stráži: keď web s tým názvom na účte už je
   a z tohto priečinka sa ešte nenasadzoval, skončí s radou (ten istý projekt z iného počítača: `node scripts/nasadit_cloudflare.mjs --prepsat`).
4. **Nasadenie:** `cd web && npm run nasadit-cloudflare` (spusti sám). Vypíše adresu a sám spustí kontrolu
   `scripts/overit.mjs`. Pri novej adrese kontrola počká, kým sa rozšíri (pár minút); keď ju počítač ešte nepozná, povie to
   a skončí bez chyby – potom over neskôr `npm run overit`. Dovtedy adresu v prehliadači neotváraj: počítač alebo
   router by si zapamätal, že neexistuje, a až 30 minút by ju nevidel (inde, napríklad v telefóne na mobilných dátach,
   web už ide). Povedz to používateľovi, nech sa nezľakne.
5. Over aj sám v anonymnom okne: rodinná otázka, po správnej odpovedi web.
   Bránu (`web/cloudflare/worker.js`) a `web/wrangler.jsonc` vyrába export – ručne neupravovať. Brána musí bežať
   pred každým súborom (`run_worker_first`), inak by sa stránky a fotky dali stiahnuť bez prihlásenia.
Ďalšia aktualizácia = len `npm run nasadit-cloudflare`.

**Pasce:**
- „You need to verify your email address to use Workers“ (403) pri novom účte: Cloudflare chce overený e-mail – overenie
  v dashboarde (pruh hore / My Profile), potvrdiť odkaz v pošte, nasadiť znova (subdoména už ostane založená).
- Safari s blokátorom obsahu ukáže namiesto overovacej stránky Cloudflare prázdnu stránku 403 – skús iný prehliadač
  (kontrola to spozná).
- Nepoužívaj `wrangler pages project create/deploy` ani „Import a repository“ v administrácii – založí iný typ projektu,
  prípadne sám prepíše `astro.config`/`package.json`. Nasadzuj len cez `npm run nasadit-cloudflare`.
- V cloudovom prostredí (claude.ai), kde sa prihlásenie cez prehliadač nevráti do terminálu, použi Netlify (`login --request`).

## Zverejnenie na Netlify (druhá možnosť)
Pre používateľov, ktorí už web na Netlify majú. Bezplatný účet vystačí len na asi 20 nasadení mesačne (pozri kredity nižšie).
1. Používateľ si založí účet na netlify.com (stačí prihlásenie cez Google/GitHub) – urobí sám.
2. Prihlásenie CLI (otvorí prehliadač) – daj používateľovi: `! cd web && npx -y netlify-cli@latest login`.
   Keď `!` nejde (cloudové prostredie): `npx -y netlify-cli@latest login --request "Rodokmen"` vypíše odkaz a číslo
   lístka – používateľ odkaz otvorí a schváli, potom `npx -y netlify-cli@latest login --check <lístek>`.
3. Založenie webu a prepojenie priečinka (interaktívne, raz) – daj používateľovi:
   `! cd web && npx -y netlify-cli@latest sites:create` (zvolí tím a názov → adresa `https://<název>.netlify.app`),
   prípadne `npx netlify-cli link`, ak web už existuje. Ak je používateľ už prihlásený, ide web založiť aj bez otázok
   (môžeš spustiť sám): `cd web && npx -y netlify-cli@latest sites:create --name <název> --account-slug <tým>`.
   **Windows:** keď `!` beží vo Windows PowerShelli 5.1 (`&&` tam nefunguje a `npx` blokuje Execution Policy), nech používateľ
   otvorí PowerShell 7 alebo Príkazový riadok (v českých Windows „Příkazový řádek“), prejde do priečinka `web` a spustí `npx -y netlify-cli@latest login` (a `sites:create`).
   **Nový web býva „Private“ (ochrana tímu)** – rodina by namiesto rodinnej otázky videla prihlásenie k Netlify a majiteľ to
   nespozná (je prihlásený). Povedz to používateľovi vopred; kontrola po nasadení (krok 4) ju spozná. Vypni ju so súhlasom používateľa:
   `npx -y netlify-cli@latest api updateSite --data '{"site_id":"<siteId z web/.netlify/state.json>","body":{"sso_login":false}}'`
   (v administrácii: Project configuration → Access & security → Visitor access → Project visibility → Edit visibility → Public).
4. Nasadenie: `cd web && npm run nasadit` (môžeš spustiť sám; vypíše adresu webu). Na konci sa sama spustí kontrola
   `scripts/overit.mjs` (ručne `npm run overit`): otvorí web bez prihlásenia a spozná rodinnú otázku, ochranu tímu Netlify
   (vypíše, ako ju vypnúť) aj web bez brány. Ak skončí chybou, oprav to a spusti `npm run overit` znova.
5. Over aj sám: otvor adresu **v anonymnom okne** → rodinná otázka, po správnej odpovedi web.
   Prihlásenie zabezpečuje Netlify Edge Function `web/netlify/edge-functions/brana.js` (generuje ju export).
Ďalšia aktualizácia = len `npm run nasadit`. Vlastnú doménu možno nastaviť v administrácii Netlify.

**Kredity Netlify (bezplatný účet):** 300 kreditov mesačne, neprenášajú sa. Každé nasadenie stojí 15 (nepodarené nič),
1 GB prenosu 20 → asi 20 nasadení mesačne, alebo menej, keď rodina sťahuje veľké výrezy zo `zdroje/`. Po vyčerpaní
Netlify nasadzovanie pozastaví a `npm run nasadit` skončí „Forbidden“ – to sú vyčerpané kredity, nie chyba webu
(stav kreditov je v administrácii Netlify). Preto nasadzuj na pokyn používateľa alebo raz na konci sedenia, medzitým len
náhľad. Povedz to používateľovi hneď pri prvom zverejnení.

**Pozor:** „Netlify Drop“ (pretiahnutie priečinka v prehliadači) nevie Edge Functions → web by bol bez prihlásenia. Nepoužívať.

## Náhľad v Claude desktop
Projekt má `.claude/launch.json` – náhľad webu v Claude desktop spustí `npm --prefix web run dev` (port 4321). Dáta sa
predtým musia vyexportovať (`cd web && npm run data`). Keď náhľad nenabehne (napríklad na Windows, kde je `npm` ako `npm.cmd`),
skús v `launch.json` `"runtimeExecutable": "node"` a `"runtimeArgs": ["web/node_modules/astro/bin/astro.mjs", "dev", "--root", "web"]`
(Astro 7 má spúšťač `astro.mjs`, nie `astro.js`). Server beží len na tomto počítači – nepridávaj `--host`.

## Vlastný server (pokročilé)
- Docker: `web/Dockerfile` (build Astro → nginx s `nginx.conf` z `nginx.sablona.conf`). Pred buildom image vždy `npm run data`.
  Bez Node.js na počítači: `python3 -I tools/export_web.py --nasazeni`, potom `docker build` vo `web/` (Astro sa zostaví v image).
- Prestavba necháva na disku starý image bez tagu (stovky MB). Po `docker build` zmaž len starý image tohto webu:
  ```
  OLD=$(docker images -q rodokmen-web:latest); docker build -t rodokmen-web .
  docker rm -f rodokmen-web; docker run -d --name rodokmen-web --restart unless-stopped -p 8080:80 rodokmen-web
  [ -n "$OLD" ] && [ "$OLD" != "$(docker images -q rodokmen-web:latest)" ] && docker image rm "$OLD"
  ```
  `docker system/image/builder prune` nepoužívaj – platí pre celý server a zmaže aj veci iných projektov.
- Web počíta s behom v koreni domény (odkazy, cookie prihlásenia aj hľadanie od `/`) – za reverse proxy mu daj
  subdoménu (`rodokmen.server.cz`), nie podpriečinok (`server.cz/rodokmen/`).
- **Len cez https** (reverse proxy s Let's Encrypt, DSM, CapRover to vedia): prihlasovacia stránka počíta odtlačok odpovede
  v prehliadači a ten to cez obyčajné http (mimo localhost) nedovolí – prihlásenie by nefungovalo.
- CapRover: `npm run deploy-caprover` (vyžaduje nainštalovaný a prihlásený `caprover` CLI).

## Vlastný hosting cez FTP/SFTP (ck-pedigree)
Pre používateľa, ktorý má vlastnú doménu alebo subdoménu u bežného webhostingu (Apache) a prístup cez SFTP, FTPS
alebo FTP. Web sa nahrá príkazom `npm run nasadit-ftp` (v priečinku `web/`): export s `--nasazeni`, build
a `tools/nasadit_ftp.py`.

**Predpoklady na hostingu** (over s používateľom, prípadne v administrácii hostingu):
- **Apache s `.htaccess`** (mod_rewrite, AllowOverride) – rodinnú otázku stráži `web/dist/.htaccess`, ktorý export
  vyrobí zo šablóny `web/htaccess.sablona`, keď je v `web.json` nastavená odpoveď (staršie projekty šablónu dostanú
  aktualizáciou projektu). Bez neho by bol web verejný.
- **HTTPS** na doméne (zvyčajne Let's Encrypt v administrácii) – prihlasovacia stránka funguje len cez https.
- Web v **koreni domény alebo subdomény** (`rodokmen.domena.sk`), nie v podpriečinku (`domena.sk/rodokmen/`).

**Prístupové údaje** zapíše používateľ sám do súboru `.env` v koreni projektu (je v `.gitignore`). **Claude súbor
`.env` nečíta, nevypisuje ani nevypĺňa** – dá používateľovi len vzor:
```
FTP_PROTOKOL=sftp
FTP_HOST=sftp.hosting.sk
FTP_PORT=22
FTP_USER=meno
FTP_PASSWORD="heslo"
FTP_DIR=/cesta/k/priecinku/webu
WEB_URL=https://rodokmen.domena.sk
```
| Premenná | Význam |
|---|---|
| `FTP_HOST`, `FTP_USER`, `FTP_PASSWORD` | povinné (heslo netreba pri `SFTP_KEY`) |
| `FTP_PROTOKOL` | `sftp` / `ftps` / `ftp`; bez neho SFTP, keď je port 22 alebo sú v súbore premenné `SFTP_…`, inak FTPS |
| `FTP_PORT` | predvolený 22 (SFTP), inak 21 |
| `FTP_DIR` | priečinok webu na serveri; bez neho priečinok po prihlásení (nástroj ho vypíše – podľa toho sa doplní) |
| `WEB_URL` | adresa webu – po nahratí nástroj overí, že ho chráni rodinná otázka |
| `SFTP_KEY`, `SFTP_KEY_HESLO` | prihlásenie SSH kľúčom namiesto hesla |
| `FTP_TLS`, `FTP_TLS_OVERENIE`, `FTP_TLS12` | len FTP/FTPS: `FTP_TLS=0` = nešifrované FTP (len keď inak nejde), ďalšie pri problémoch s certifikátom alebo chybou 522 |

Iné názvy, ktoré nástroj tiež pozná: `SFTP_HOST`, `SFTP_USER`, `SFTP_PASSWORD`, `SFTP_DIR`, `SFTP_PORT`, `FTP_SERVER`,
`FTP_USERNAME`, `FTP_LOGIN`, `FTP_PASS`, `FTP_PWD`, `FTP_PATH`, `FTP_REMOTE_DIR`, `SSH_KEY`. Keď niečo chýba,
nástroj vypíše len **názvy** kľúčov, ktoré našiel (nikdy hodnoty).

**Prvé nahratie cez SFTP:** nástroj kľúč servera ešte nepozná – vypíše jeho odtlačok (`ssh-ed25519 SHA256:…`)
a skončí. Používateľ ho porovná s údajom hostingu (alebo sa ho opýta) a až potom spustí
`npm run nasadit-ftp -- --prijmi-kluc SHA256:…` s odtlačkom **od hostingu** – kľúč s iným odtlačkom nástroj neprijme. **Claude odtlačok nikdy nepotvrdzuje sám** – je to ochrana pred podvrhnutým
serverom, ktorému by inak poslal heslo. Kľúč sa uloží do `web/.sftp_known_hosts`; keď sa neskôr zmení, nástroj
zastaví a nič nepošle. Knižnicu paramiko (SFTP) si nástroj pri prvom použití sám nainštaluje do `.venv-nasadenie`.

**Čo nástroj robí:** nahrá len súbory zmenené od posledného nahratia (záznam `web/.ftp_stav.json`), zmaže len súbory,
ktoré tam predtým nahral sám (cudzie súbory na serveri nechá), `.htaccess` a prihlasovaciu stránku nahrá ako prvé,
každý súbor pod dočasným menom a potom ho premenuje, pri výpadku sa pripojí znova a po prerušení pokračuje.
Pred nahratím odmietne web bez `.htaccess` s rodinnou otázkou. **`WEB_URL` je pri webe s rodinnou otázkou povinné**
(bez neho nástroj nič nenahrá; vedome bez kontroly len s `--bez-overenia`): hneď po nahratí `.htaccess` a prihlasovacej
stránky, ešte pred prvou stránkou s údajmi, nástroj zvonka overí, že server otázku naozaj vyžaduje – ak nie (hosting
`.htaccess` ignoruje, zlá adresa), **zastaví sa a zvyšok nenahrá**. Na konci overí úvodnú stránku aj obrázok bez
prihlásenia (401); ak ochrana nedrží, skončí kódom 2 s varovaním **„web je VEREJNÝ“** – vtedy web zo servera zmazať
a vyriešiť s hostingom `.htaccess`; keď sa overenie nedá urobiť (sieť), kódom 3. Keď sa v `.env` zmení server alebo
priečinok, nástroj to povie, nahrá všetko znova a na starom mieste nič nemaže.

**Kontrola zvonka** (aj neskôr, aj na inom hostingu): `npm run overit -- --url https://rodokmen.domena.sk` – otvorí web
bez prihlásenia ako cudzí návštevník a povie, či ho chráni rodinná otázka.

**Prepínače:** `--skusobne` (nič nenahrá, len vypíše plán; `.env` nečíta – to smie Claude spustiť kedykoľvek),
`--vsetko` (nahrá všetko znova), `--nemazat`, `--bez-overenia`, `--url ADRESA`, `--prijmi-kluc SHA256:…`, `--help` (len vypíše
návod); neznámy prepínač nástroj odmietne a nič nenahrá. Skúšobný beh
ručne: `python3 -I tools/slusne.py tools/nasadit_ftp.py --skusobne` (strážca siete priame spustenie nástroja so sieťou
zamietne). Nasadenie len so súhlasom používateľa, ako pri Cloudflare a Netlify.

**Časté chyby:** „Server odmietol prihlásenie“ → meno/heslo v `.env`; „Certifikát … sa nedá overiť“ → na Macu
„Install Certificates.command“ z priečinka Pythonu, alebo názov servera z certifikátu; „nepodporuje šifrované FTPS“
→ skúsiť `FTP_PROTOKOL=sftp` (port 22); chyba 522/425 pri prenose → `FTP_TLS12=1`; „Priečinok FTP_DIR … neexistuje“
→ opraviť cestu podľa priečinka, ktorý nástroj vypísal po pripojení.

## Náhľad z iného počítača (ck-pedigree)
Náhľad (`npm run preview -- --host`) z iného počítača v domácej sieti alebo cez Tailscale/VM: Vite odmietne cudzí názov
stroja („Blocked request. This host … is not allowed“). V `web/astro.config.mjs` odkomentuj blok `vite` a doplň názov
stroja (napr. `'pocitac-v-obyvacke'`, `'.ts.net'`); cez IP adresu to ide aj bez úpravy. Na verejnú sieť náhľad nepúšťaj.

## Stránka osoby a texty na webe (ck-pedigree)
- **Hore** sú len dátum a miesto narodenia (krstu), sobášov a úmrtia (pohrebu) – vyberie ich `tools/vitalne.py` z faktov `f`
  (značky `*`, `×`, `†` a slová ako „pokrstený“, „zomrel“, aj staršie české „pokřtěn“, „zemřel“); zvyšok faktov a plné znenie skrátených riadkov idú do rozbaľovacej
  časti **„Podrobnosti zo zápisov“**. Kontrola: `python3 -I tools/vitalne.py` vypíše hornú časť všetkých osôb; chybný
  odhad oprav poľom `hore=[…]` pri osobe (`reference/data.md`). Po zápise nových osôb ho spusti.
- **`souhrn`** (krátky text pre rodinu) je hore pod údajmi; bez neho sa ukáže poznámka (`note`, aj ako oddiely s nadpismi).
  Každá osoba okrem žijúcich má mať `souhrn` – napíš ho po zápise a aktualizuj pri nových zisteniach.
- **`cz`** a **`varianty`** sa ukážu pod menom („česky: …“, „v zápisoch aj: …“).
- **Čistenie textov:** do dát smieš písať pracovné poznámky („čítané mnou 3. 4. 2026“, „denník #12“, „pozri denník č. 12“, „čítané pomocníkom“, „OVERENÉ MNOU“, „OPRAVA …:“, „(8)“ –
  číslo osoby, „prob“), web ich nezobrazí – `tools/cisty_text.py` ich pri exporte odstráni zo súhrnov, faktov, poznámok,
  textov bočných príbuzných, hypotéz a otvorených otázok (prepisy čistí len opatrne, latinský text nemení). Kontrola:
  `python3 -I tools/cisty_text.py 8` (pôvodný a vyčistený text). Staršie české značky („čteno mnou“, „deník #12“) odstráni tiež.
  Značky „ČÍTANÉ MNOU <dátum>:“ a „OVERENÉ POMOCNÍKOM:“ web neskryje celé (ostane „Čítané:“, „Overené pomocníkom:“). Novú značku, ktorá na webe ostala, doplň do nástroja.
- **Popis rodu** v `LINES` môže mať viac odsekov oddelených prázdnym riadkom: prvý je úvod, ďalšie sa ukážu pod ním.
- **„Podrobnosti zo zápisov“** a **„Historické udalosti“** sú zbalené sekcie s nadpisom a krátkym súhrnom
  (počet údajov, roky života a počet udalostí) – spoločný štýl `.sekcia` v `global.css`.

## Historické udalosti na stránke osoby (ck-pedigree)
Pod textom o osobe je zbalená sekcia **„Historické udalosti“**: čo sa dialo vo svete a v Európe počas jej života, pri
každej udalosti vek osoby, medzi udalosťami jej narodenie, sobáše, úmrtie a narodenie **dieťaťa v línii** (odkaz na jeho
stránku; ostatné deti nie). Pri narodení dieťaťa, sobáši, úmrtí a pohrebe je vek osoby (pri vlastnom narodení a krste
nie); keď je známy celý dátum narodenia aj udalosti, vek je presný, inak podľa rokov („asi“ pri odhadnutom narodení).
Hneď vidno hlavné udalosti, políčko „zobraziť aj podrobnejšie“ pridá ostatné (čisto CSS).
- **Zdroj:** jeden súbor `data/historicke_udalosti.md` – nový projekt ho dostane zo šablóny (≈ 230 udalostí sveta
  a strednej Európy 1500–2026, po slovensky), starší projekt pri aktualizácii, ak ho ešte nemá (vlastný sa neprepíše).
  Bez súboru sa sekcia nezobrazí.
- **Formát:** jedna Markdown tabuľka `| ID | Od | Do | Udalosť | Dôležitosť | Krajiny | Kategória | Popis |` (stĺpce sa
  čítajú podľa názvu). **Dôležitosť** `1` = hlavná (vidno hneď), `2` = podrobnejšia. **Krajiny** = kódy `CZ, SK, HU, AT,
  DE, PR, SN, BY, PL, EU`; udalosť s kódmi uvidí len osoba, ktorá žila v niektorej z krajín (krajina miesta z
  `data/mista.json`, miesto bez krajiny podľa najbližšieho miesta do 60 km; Slovensko do roku 1920 platí aj ako HU);
  prázdne alebo `EU` = každý.
- **Pridať / zmazať / upraviť:** riadok v tabuľke; nové `ID` doplní `python3 -I tools/udalosti.py id --zapis`. Potom
  `python3 -I tools/po_zmene.py` – chybný riadok (bez roku, bez dôležitosti, opakované ID) sa na web nedostane a
  `udalosti.py kontrola` ho vypíše (aj možnú duplicitu: rovnaký rok a podobný názov). ID existujúcej udalosti nemeň.
- **Roky života:** z poľa `y` a hornej časti stránky (`*`, `×`, `†`). Chýbajúci rok narodenia sa odhadne podľa
  **najstaršieho dieťaťa v línii** – matka 20, otec 30 rokov pred jeho narodením (má prednosť pred úmrtím, aby rodič,
  ktorý zomrel krátko po narodení dieťaťa, nevyšiel pri ňom 70-ročný); sobáš − 25 a najstaršia zmienka − 25 („1785“ v `y`
  je zmienka, nie narodenie) sú hranica, odhad nikdy nevyjde neskôr. Bez dieťaťa najskorší z odhadov úmrtie − 80, sobáš
  − 25, zmienka − 25. Chýbajúci rok úmrtia = 80 rokov života; „† pred 1743“ (aj staršie „před“) = horná hranica; žijúca osoba (`note` začína
  „Žij…“) do dnešného roka. Odhad stránka vždy povie („Rok narodenia odhadujeme asi 20 rokov pred narodením syna …“,
  „Rok úmrtia nepoznáme, rátame s 80 rokmi života.“). Osoba bez akéhokoľvek roku sekciu nemá.
- **Kontrola pred zverejnením:** `python3 -I tools/udalosti.py osoba <číslo|slug>` vypíše, čo osoba uvidí a prečo práve
  tieto roky. Na stránke je aj veta, že udalosť v zozname neznamená, že osobu osobne zasiahla.
- **Technicky:** `npm run data` po exporte spustí `tools/udalosti.py web` → `web/src/generated/udalosti.json`;
  vykresľuje `web/src/components/HistorickeUdalosti.astro`. Texty sekcie sú po slovensky – pri preklade webu ich
  uprav v súčasti a v `udalosti.py` (odhad rokov, vek).

## Úpravy vzhľadu
Štýly `web/src/styles/global.css` (farby v `:root`), rozloženie `web/src/layouts/Base.astro`, stránky `web/src/pages/`.
Farby rodov sú v `tools/export_web.py` (`LINE_COLORS`) a `tools/fan_chart.py` (`BASE`). Upravuj len na želanie používateľa
a po úprave skontroluj web na mobile aj počítači.

## Interaktívny vejár (stránka /vejir/, od 0.18.0)
Vejár kreslí `web/src/lib/fan.js` – pri stavbe webu (stránka funguje aj bez JavaScriptu) aj v prehliadači pri každej zmene.
Údaje mu pripraví `tools/fan_chart.py --web` (volá ho `export_web.py`) do `web/src/generated/fan_data.json`:
číslo predka → meno, roky, stav, farba (pre plagát; `fan.js` farby počíta od osoby v strede) a slug; aj predkovia uvedení viackrát (`SAME`).
- **Kruh / Polkruh** – prepínač v lište; pri polkruhu je osoba dole v strede a predkovia nad ňou.
- **Počet generácií** – tlačidlá − a +, predvolene 7, najmenej 2, najviac 10 (viac je neprehľadné); najviac poznaní
  predkovia + jeden prstenec neznámych. Menej generácií = väčšie písmo.
- **Panel vybraného predka** (vpravo) – ✕ alebo Esc ho zavrie; **„Vejár od tejto osoby“** nakreslí vejár so zvolenou
  osobou v strede. Vejár má rovnakú farebnú škálu ako vejár od osoby 1 (otcova / matkina strana, osem farieb
  prastarých rodičov); zoznam vľavo vtedy namiesto rodov ukáže jej prastarých rodičov. Nad vejárom je
  „← Späť na môj vejár“ a klikacia cesta od osoby 1.
- **Hľadanie** nájde aj predka mimo zobrazeného vejára (ukáže ho v paneli s radou, ako sa k nemu dostať).
- **Adresa** si pamätá stav: `/vejir/?od=<slug>&tvar=pol&gen=8&osoba=<slug>` – odkaz sa dá poslať rodine.
Malý vejár na úvodnej stránke ostáva obrázok `fan.svg` z `fan_chart.py`. Pri zmene kreslenia v `fan_chart.py` uprav
rovnako aj `fan.js` (test `tests/web/test_vejar.py` porovná kruh od osoby 1 s obrázkom z Pythonu).

## Vejár ako plagát
`python3 -I tools/fan_chart.py vystupy/` → SVG a HTML (a PNG, ak je nainštalovaný Google Chrome, na Windows aj Microsoft Edge) na tlač.

## Aktualizácia staršieho projektu
Znova spusti `python3 -I SKILL_DIR/tools/novy_projekt.py <priečinok projektu>`. Dáta (`data/`, výrezy) ostanú. Projekt má
v `.skill_sablona/` kópiu šablóny `web/` a `tools/`, z ktorej vznikol (commitovať s projektom), a skript podľa nej rozhodne
o každom súbore a vypíše zoznam:
- **Prepísané** (novou verziou): súbor projekt neupravoval, nahradila ho nová verzia.
- **Ponechané**: vlastná úprava, šablóna sa nezmenila.
- **Zlúčené**: zmenila sa úprava aj šablóna, každá inde; `git merge-file` ich spojil. Over, že súbor dáva zmysel.
- **Na kontrolu**: úprava aj šablóna zmenili rovnaké miesta, chýba `git`, súbor pridal projekt aj nová šablóna, alebo ho
  projekt zmazal a šablóna zmenila. Súbor ostal, ako bol; nová verzia je v `pracovni/zaloha_<datum>/nova_sablona/`
  (pri konflikte zlúčenia, keď je `git`, vedľa aj návrh so značkami `<<<<<<<` ako `.konflikt`). Prevezmi zmeny šablóny
  ručne a potom spusti `python3 -I SKILL_DIR/tools/novy_projekt.py <priečinok projektu> --vyreseno web/src/…` (voľbu možno
  opakovať). Ako základ uloží presne ten návrh, ktorý je v zálohe (zapamätaný v `.skill_sablona/cekajici.json`),
  takže neskoršie zmeny šablóny prídu pri ďalšej aktualizácii; súbor v projekte nezmení. Bez záznamu uloží aktuálnu
  verziu šablóny a povie to. Dovtedy sa súbor hlási pri každej aktualizácii. Do skupiny „Na kontrolu“ patrí aj priečinok na mieste
  súboru (alebo naopak) a na Windows a macOS cesty, ktoré sa líšia len veľkosťou písmen; tie skript nezmení.
- **Zmazané v projekte**: súbor projekt zmazal a šablóna ho nezmenila, ostane zmazaný.
- **Šablóna už nemá**: súbor ostal (skript nič nemaže) a hlási sa pri každej aktualizácii. Skontroluj, či ho web
  ešte potrebuje; prípadne ho zmaž ručne a spusti `--vyreseno` s jeho cestou. Pri prechode na nový vzhľad (0.16.0)
  sú to `web/src/components/Pedigree.astro` a `MobileTree.astro` – nový web ich nepoužíva, zmaž ich.
- **Prepísané, pôvodná verzia je v záloze** (`…/puvodni`): projekt zo staršej verzie bez `.skill_sablona/`. Upravené súbory nahradila nová
  verzia a pôvodné sú v `pracovni/zaloha_<datum>/puvodni/`; vlastné úpravy z nich prevezmi (porovnaj súbory).

Odkaz (symlink, junction) vo `web/`, `tools/`, `.skill_sablona/` alebo `pracovni/`, ktorý vedie mimo projekt, a odkaz
alebo priečinok na mieste zálohy skript odmietne s hláškou POZOR a súbory za nimi preskočí (bez zálohy nič neprepíše).

`web/package-lock.json` (mení ho `npm install`) sa nezlučuje: ak ho zmenila šablóna, vezme sa nový a starý ide do zálohy.

**Súbory v koreni projektu:** do `.gitignore` a `.gitattributes` skript doplní na začiatok riadky, ktoré v šablóne pribudli,
a vypíše ich (vlastné riadky ostanú pod nimi a majú prednosť; riadok, ktorý používateľ zmazal, sa nevráti). `CLAUDE.md`
a `.claude/launch.json` nemení – keď sa ich šablóna zmenila, raz to ohlási; pozri rozdiel a ponúkni prevzatie. V `.claude/settings.json`
obnoví len strážcu siete, cudzie hooky nechá.

**Po aktualizácii prejdi výpis s používateľom** (skript rieši len mechanické prípady):
1. **Na kontrolu:** porovnaj, čo zmenila šablóna (`.skill_sablona/<súbor>` proti `nova_sablona/<súbor>` v zálohe)
   a čo projekt (`.skill_sablona/<súbor>` proti súboru v projekte). Používateľovi povedz jednou-dvoma vetami, čo je nové
   a čo je jeho úprava, navrhni zlúčenie a po súhlase ho urob a spusti `--vyreseno`.
2. **Prepísané, pôvodná verzia je v záloze:** porovnaj `puvodni/<súbor>` s novou verziou. Ak sú v nej vlastné úpravy
   (nie len starší stav šablóny), ponúkni ich prevzatie do novej verzie.
3. **Zlúčené:** prezri výsledok (`git diff`), či dáva zmysel.
4. Vo `web/` `npm install`, `npm run data` a `npm run build`, potom `python3 -I tools/kontrola.py`.
Starú šablónu prihlásenia `export_web.py` odmietne s výzvou na aktualizáciu.
