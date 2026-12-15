#!/usr/bin/env python3
"""Snímky zo SOA Třeboň (DigiArchiv) na ručné stiahnutie – pomocník pre používateľa (ck-pedigree).

Podmienky DigiArchivu (11/2026): snímky sú len na prezeranie online, nástroj umelej inteligencie ich nesmie sťahovať
(reference/portaly.md → SOA Třeboň). Tento nástroj preto NIČ zo siete nesťahuje a DigiArchiv neotvára – nemá
v sebe žiadne sieťové volanie. Snímky sťahuje používateľ sám, prihlásený pod svojím menom, vstavaným Exportom
DigiArchivu (denný limit). Nástroj mu pripraví zoznam a po stiahnutí urobí poriadok:

  pridaj --kniha ID --snimka N [N …] --zapis TEXT [--klic KĽÚČ] [--preco TEXT] [--popis TEXT]
                     zapíše snímku do zoznamu data/digiarchiv_na_stiahnutie.md (číslo „Snímek“ z prehliadača,
                     nie z adresy – v niektorých knihách sa líšia); --klic = kľúč zápisu, ku ktorému patrí výrez
                     (kontrola.py podľa neho vie, či snímka čaká, alebo je stiahnutá); --preco dôvod (predvolene „výrez“)
  zoznam [--otvor] [--ak-je]
                     zo zoznamu urobí stránku „Snímky z DigiArchivu na stiahnutie“ (pracovni/trebon_stiahnut.html):
                     pri každej snímke priamy odkaz do DigiArchivu, čo na nej je a či už je stiahnutá; stránku
                     obnovuje aj tools/po_zmene.py (--ak-je: len keď zoznam existuje). V stĺpci Snímek berie čísla
                     za slovom Snímek/Image alebo bunku len z čísel („56, 57“, „206 a 207“, „316–317“); číslo
                     z adresy, pag. či fol. nehádže – taký riadok ohlási
  prevezmi           exporty, ktoré používateľ uložil (export-<kniha>-<snímka>.jpg), premenuje na <kniha>_<snímka>.jpg,
                     presunie do pracovni/digiarchiv_export/ a KAŽDÉ stiahnutie zapíše do data/digiarchiv_stiahnute.md
                     (aj snímky, ktoré tam už ležia a v denníku ešte nie sú); potom obnoví stránku
    --sleduj         beží, kým používateľ sťahuje, a preberá súbory hneď, ako ich uloží (Ctrl+C ukončí)
    --z PRIEČINOK    odkiaľ ešte preberať exporty (dá sa zopakovať); inak pracovni/digiarchiv_export/
                     a ~/Downloads, ak k nemu má Terminál prístup
  stav               koľko snímok čaká, koľko je stiahnutých a koľko ich používateľ stiahol dnes (denný limit Exportu)

Výrez sa potom robí len zo stiahnutej snímky: python3 -I tools/vyrez.py pracovni/digiarchiv_export/<kniha>_<snímka>.jpg …
Spúšťaj z koreňa projektu: python3 -I tools/trebon_rucne.py <príkaz>   (Windows: python -I -X utf8 …)
"""
import argparse
import datetime
import hashlib
import html
import re
import shutil
import sys
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ZOZNAM = ROOT / 'data' / 'digiarchiv_na_stiahnutie.md'
PLAN = ROOT / 'data' / 'plan_konsolidovany.md'   # starší spôsob: tabuľka v pláne, oddiel „### 3b.“
CIEL = ROOT / 'pracovni' / 'digiarchiv_export'
DENNIK = ROOT / 'data' / 'digiarchiv_stiahnute.md'
STRANKA = ROOT / 'pracovni' / 'trebon_stiahnut.html'
ODKAZ = 'https://digi.ceskearchivy.cz/DA?lang=cs&menu=3&id={kniha}&page={snimka}'

# názvy súborov, ktoré poznáme: export z DigiArchivu (Chrome pri opakovaní pridá „ (1)“),
# <kniha>_<snímka>.jpg (aj s pomlčkou alebo _2 pri druhej verzii) a staršie popisné názvy …_<kniha>_img<snímka>_…
VZOR_EXPORT = re.compile(r'^export-(\d+)-(\d+)(?:\s*\(\d+\))?\.jpe?g$', re.I)
VZORY = [
    VZOR_EXPORT,
    re.compile(r'^(\d{4,})[_-](\d+)(?:_\d+)?\.jpe?g$', re.I),
    re.compile(r'(?:^|_)(\d{4,})_img(\d+)(?:_|\.)', re.I),
]

HLAVICKA_DENNIKA = """# DigiArchiv SOA Třeboň – denník stiahnutí

Každý riadok = jedna snímka, ktorú **používateľ sám stiahol** v DigiArchive (Export pod svojím menom; podmienky archívu
zakazujú sťahovanie nástrojom umelej inteligencie). Nástroj `tools/trebon_rucne.py prevezmi` ju len premenoval,
presunul do `pracovni/digiarchiv_export/` a zapísal sem; sám nič zo siete nesťahuje. „Uložené“ = čas, keď súbor vznikol
na disku (= čas stiahnutia), „prevzaté“ = kedy ho nástroj zapísal. „Uložené skôr“ = stiahnuté pred zavedením denníka.

| # | uložené | kniha | snímka | súbor | pôvodný názov | rozlíšenie | veľkosť | zoznam | prevzaté | sha256 (začiatok) |
|---|---|---|---|---|---|---|---|---|---|---|
"""

HLAVICKA_ZOZNAMU = """# Snímky zo SOA Třeboň (DigiArchiv) na stiahnutie

Snímky, ktoré treba na výrez, overenie alebo čítanie v plnom rozlíšení. **Sťahuje ich používateľ sám** (Export
v DigiArchive pod svojím menom) – podmienky archívu zakazujú sťahovanie nástrojom umelej inteligencie. Riadky pridáva
`python3 -I tools/trebon_rucne.py pridaj …`, stránku s odkazmi urobí `… zoznam --otvor`, stiahnuté prevezme `… prevezmi`.
Do stĺpca Snímek patrí číslo „Snímek“ z prehliadača (rozbaľovacie pole vľavo dole), nie číslo z adresy.

| # | Kniha (DigiArchiv id) | Snímek | Zápis | Prečo | Stav |
|---|---|---|---|---|---|
"""


def pocet(n, jeden, dva, vela):
    """Slovenský tvar podľa počtu: 1 / 2–4 / 0 a 5+ (1 snímka, 2 snímky, 5 snímok)."""
    return f"{n} " + (jeden if n == 1 else dva if 2 <= n <= 4 else vela)


def caka_text(n, tucne=False):
    """„Čaká 1 snímka“ / „Čakajú 2 snímky“ / „Čaká 5 snímok“ (tucne: číslo v <b>, pre stránku)."""
    sloveso = 'Čakajú' if 2 <= n <= 4 else 'Čaká'
    cislo, tvar = pocet(n, 'snímka', 'snímky', 'snímok').split(' ', 1)
    return f"{sloveso} {'<b>' + cislo + '</b>' if tucne else cislo} {tvar}"


def kratko(cesta):
    try:
        return str(cesta.relative_to(ROOT))
    except ValueError:
        return str(cesta)


def rozpoznaj(nazov):
    for vzor in VZORY:
        m = vzor.search(nazov)
        if m:
            return m.group(1), int(m.group(2))
    return None


def sha256(cesta):
    h = hashlib.sha256()
    with open(cesta, 'rb') as f:
        for kus in iter(lambda: f.read(1 << 20), b''):
            h.update(kus)
    return h.hexdigest()


def jpeg_rozmer(cesta):
    """(šírka, výška) z hlavičky JPEG, bez knižníc; None, ak to nejde."""
    try:
        with open(cesta, 'rb') as f:
            if f.read(2) != b'\xff\xd8':
                return None
            while True:
                b = f.read(1)
                while b and b != b'\xff':
                    b = f.read(1)
                while b == b'\xff':
                    b = f.read(1)
                if not b:
                    return None
                m = b[0]
                if m == 0x01 or 0xD0 <= m <= 0xD8:
                    continue
                dlzka = int.from_bytes(f.read(2), 'big')
                if m in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    f.read(1)
                    vyska = int.from_bytes(f.read(2), 'big')
                    sirka = int.from_bytes(f.read(2), 'big')
                    return sirka, vyska
                f.seek(dlzka - 2, 1)
    except OSError:
        return None


_ZNACKA = r'(?:Image|Sn[ií]m(?:ek|ky|ka))'       # číslo z prehliadača DigiArchivu („Snímek“ vľavo dole)
_RAD = r'\d+(?:(?:\s*[,;–-]\s*|\s+(?:a|and|und)\s+)\d+)*'   # 56 · 56, 57 · 206 a 207 · 316–317
NAJVIAC_V_ROZSAHU = 20                             # „Snímek 1744–1784“ sú roky, nie 41 snímok


def _rad_cisel(rad):
    """„56, 57“ → [56, 57]; „316–317“ → [316, 317]; nezmyselný rozsah (obrátený, priveľký) → None."""
    vysledok = []
    for cast in re.split(r'\s*[,;]\s*|\s+(?:a|and|und)\s+', rad.strip()):
        od_do = re.fullmatch(r'(\d+)\s*[–-]\s*(\d+)', cast)
        if od_do:
            a, b = int(od_do.group(1)), int(od_do.group(2))
            if not a < b <= a + NAJVIAC_V_ROZSAHU:
                return None
            vysledok += range(a, b + 1)
        else:
            vysledok.append(int(cast))
    return vysledok


def snimky_z(text):
    """Čísla snímok (ako ich ukazuje prehliadač) zo stĺpca „Snímek“ zoznamu.

    Berie čísla za slovom Snímek / Snímky / Snímka / Image („Snímek 50 a Snímek 150“, „Snímky 13, 14“, „Snímek 316–317“)
    alebo bunku len z čísel („56, 57“ – tak ju píše `pridaj`; „206 a 207“; „34 (a 35)“). Zátvorka so slovom URL / adresa
    sa nepočíta. Iné čísla (adresa mimo zátvorky, pag., fol., sn.) nehádže – vráti [] a riadok sa ohlási ako chybný:
    číslo z adresy alebo strany sa od čísla „Snímek“ v niektorých knihách líši a stiahla by sa zlá strana."""
    text = re.sub(r'\([^()]*(?:URL|adres)[^()]*\)', ' ', text, flags=re.I)              # adresa do zátvorky nepatrí
    text = re.sub(r'\(\s*((?:a|and|und)\s+' + _RAD + r')\s*\)', r' \1 ', text, flags=re.I)   # „34 (a 35)“ = 34 a 35
    rady = re.findall(_ZNACKA + r'\s*(' + _RAD + r')', text, flags=re.I)
    if not rady:
        rady = [text] if re.fullmatch(r'\s*' + _RAD + r'\s*', text) else []
    vysledok = []
    for rad in rady:
        cisla = _rad_cisel(rad)
        if cisla is None:
            return []
        for c in cisla:
            if c not in vysledok:
                vysledok.append(c)
    return vysledok


_CO_SNIMKA = ('číslo snímky – napíš „Snímek N“ podľa prehliadača (čísla z adresy, pag., fol. ani „sn.“ nehádam; '
              f'rozsah najviac {NAJVIAC_V_ROZSAHU} snímok)')


def _riadky_tabulky(riadky_textu):
    """Riadky tabuľky zoznamu: [{cislo, kniha_text, kniha, snimky, zapis, preco, stav}], chyby."""
    riadky, chyby = [], []
    for ln in riadky_textu:
        if not ln.startswith('|'):
            continue
        bunky = [c.strip() for c in ln.strip().strip('|').split('|')]
        if len(bunky) < 6 or bunky[0] == '#' or re.fullmatch(r'[-: ]*', bunky[0]):
            continue
        cislo, kniha_text, snimka_text = bunky[0], bunky[1], bunky[2]
        zapis, preco, stav = ' | '.join(bunky[3:-2]), bunky[-2], bunky[-1]
        zatvorky = [z for z in re.findall(r'\(([^()]*)\)', kniha_text) if re.search(r'\d{4,}', z)]
        kniha = (re.findall(r'\d{4,}', zatvorky[-1])[-1] if zatvorky
                 else (re.findall(r'\d{4,}', kniha_text) or [None])[-1])
        snimky = snimky_z(snimka_text)
        if not kniha or not snimky:
            chyby.append(f'zoznam, riadok {cislo}: nepoznám {"knihu" if not kniha else _CO_SNIMKA} – „{kniha_text} / {snimka_text}“')
            continue
        riadky.append(dict(cislo=cislo, kniha_text=kniha_text, kniha=kniha, snimky=snimky,
                           snimka_text=snimka_text, zapis=zapis, preco=preco, stav=stav))
    riadky.sort(key=lambda r: (int(r['cislo']) if r['cislo'].isdigit() else 9999, r['cislo']))
    return riadky, chyby


def zdroj_zoznamu():
    """Kde je zoznam: data/digiarchiv_na_stiahnutie.md, inak (starší projekt) oddiel „### 3b.“ v pláne."""
    if ZOZNAM.exists():
        return ZOZNAM
    if PLAN.exists() and '\n### 3b.' in PLAN.read_text(encoding='utf-8'):
        return PLAN
    return ZOZNAM


def zdroje_zoznamu():
    """Všetky miesta, kde zoznam je: oddiel „### 3b.“ v pláne (starší projekt) aj data/digiarchiv_na_stiahnutie.md.

    Čítajú sa obe naraz: prvé `pridaj` v staršom projekte založí nový súbor a tabuľka v pláne nesmie zmiznúť zo
    stránky na stiahnutie ani zo `stav`."""
    zdroje = []
    if PLAN.exists() and '\n### 3b.' in PLAN.read_text(encoding='utf-8'):
        zdroje.append(PLAN)
    if ZOZNAM.exists():
        zdroje.append(ZOZNAM)
    return zdroje


def nacitaj_zoznam():
    """Snímky na stiahnutie: ([{cislo, kniha_text, kniha, snimky, zapis, preco, stav}], chyby) zo všetkých zdrojov."""
    riadky, chyby = [], []
    for zdroj in zdroje_zoznamu():
        text = zdroj.read_text(encoding='utf-8').splitlines()
        if zdroj == PLAN:   # len oddiel 3b
            i = next(i for i, ln in enumerate(text) if ln.startswith('### 3b.'))
            koniec = next((j for j in range(i + 1, len(text)) if text[j].startswith('#')), len(text))
            text = text[i + 1:koniec]
        r, ch = _riadky_tabulky(text)
        riadky += r
        chyby += ch
    riadky.sort(key=lambda r: (int(r['cislo']) if r['cislo'].isdigit() else 9999, r['cislo']))
    return riadky, chyby


nacitaj_3b = nacitaj_zoznam   # starší názov (projekty so zoznamom v pláne)


def pridaj(kniha, snimky, zapis, preco, popis, klic=''):
    """Pridá riadok do data/digiarchiv_na_stiahnutie.md (súbor sa nikdy neprepisuje celý)."""
    if not re.fullmatch(r'\d{3,}', kniha):
        sys.exit(f'--kniha musí byť číslo knihy v DigiArchive (z adresy digi.ceskearchivy.cz/<kniha>/…), nie „{kniha}“')
    if not ZOZNAM.exists():
        ZOZNAM.parent.mkdir(parents=True, exist_ok=True)
        ZOZNAM.write_text(HLAVICKA_ZOZNAMU, encoding='utf-8')
    riadky, _ = nacitaj_zoznam()     # aj riadky z plánu (### 3b.): číslo pokračuje za nimi, duplicity sa hlásia
    if PLAN in zdroje_zoznamu():
        print(f'Zoznam je na dvoch miestach: staršie riadky v {kratko(PLAN)} (### 3b.), nové v {kratko(ZOZNAM)}. '
              'Čítajú sa oba.')
    for r in riadky:
        spolocne = set(r['snimky']) & set(snimky)
        if r['kniha'] == kniha and spolocne:
            jedna = len(spolocne) == 1
            print(f'Pozor: {"snímka" if jedna else "snímky"} {", ".join(map(str, sorted(spolocne)))} knihy {kniha} '
                  f'{"už je" if jedna else "už sú"} v zozname (č. {r["cislo"]}).')
    cislo = max([int(r['cislo']) for r in riadky if r['cislo'].isdigit()], default=0) + 1
    bunka = lambda s: s.replace('|', '/').replace('\n', ' ').strip()
    if klic:
        preco = f"{preco or 'výrez'} – `{klic}`"
    with open(ZOZNAM, 'a', encoding='utf-8') as f:
        f.write(f"| {cislo} | {bunka(popis) + ' ' if popis else ''}({kniha}) | {', '.join(map(str, snimky))} | "
                f"{bunka(zapis)} | {bunka(preco) or '–'} | čaká |\n")
    print(f'Zapísané do {kratko(ZOZNAM)} ako č. {cislo}: kniha {kniha}, '
          f'{"snímka" if len(snimky) == 1 else "snímky"} {", ".join(map(str, snimky))}.')


def subory_v_cieli():
    """{(kniha, snímka): [cesty]} pre snímky v pracovni/digiarchiv_export/ (exporty ešte nepremenované nerátam)."""
    mame = {}
    if CIEL.is_dir():
        for p in sorted(CIEL.iterdir()):
            if p.is_file() and not VZOR_EXPORT.match(p.name):
                kluc = rozpoznaj(p.name)
                if kluc:
                    mame.setdefault(kluc, []).append(p)
    return mame


def nacitaj_dennik():
    """(zoznam riadkov ako dict, množina sha) z data/digiarchiv_stiahnute.md."""
    riadky, sha = [], set()
    if DENNIK.exists():
        for ln in DENNIK.read_text(encoding='utf-8').splitlines():
            b = [c.strip() for c in ln.strip().strip('|').split('|')]
            if len(b) == 11 and b[0].isdigit():
                riadky.append(dict(cislo=int(b[0]), ulozene=b[1], kniha=b[2], snimka=b[3], subor=b[4], sha=b[10]))
                sha.add(b[10].strip('`'))
    return riadky, sha


def zapis_do_dennika(zaznamy):
    """Pridá riadky na koniec denníka (súbor sa nikdy neprepisuje celý)."""
    if not zaznamy:
        return
    novy = not DENNIK.exists()
    riadky, _ = nacitaj_dennik()
    cislo = max([r['cislo'] for r in riadky], default=0)
    with open(DENNIK, 'a', encoding='utf-8') as f:
        if novy:
            f.write(HLAVICKA_DENNIKA)
        for z in zaznamy:
            cislo += 1
            f.write('| ' + ' | '.join(str(x) for x in [
                cislo, z['ulozene'], z['kniha'], z['snimka'], f"`{z['subor']}`", z['povodny'], z['rozmer'],
                z['velkost'], z['b3'], z['prevzate'], f"`{z['sha']}`"]) + ' |\n')


def popis_suboru(cesta, kniha, snimka, povodny, b3_mapa, poznamka=''):
    rozmer = jpeg_rozmer(cesta)
    st = cesta.stat()
    vznik = datetime.datetime.fromtimestamp(getattr(st, 'st_birthtime', st.st_mtime))  # macOS: kedy súbor vznikol
    return dict(
        px=rozmer,
        ulozene=vznik.strftime('%Y-%m-%d %H:%M') + (f' ({poznamka})' if poznamka else ''),
        kniha=kniha, snimka=snimka, subor=cesta.name, povodny=povodny,
        rozmer=f'{rozmer[0]} × {rozmer[1]} px' if rozmer else '?',
        velkost=f'{cesta.stat().st_size / 1e6:.1f} MB',
        b3=b3_mapa.get((kniha, snimka), 'mimo zoznamu'),
        prevzate=datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
        sha=sha256(cesta)[:16])


def zoznam_mapa():
    riadky, _ = nacitaj_zoznam()
    mapa = {}
    for r in riadky:
        for s in r['snimky']:
            mapa.setdefault((r['kniha'], s), f"č. {r['cislo']}")
    return mapa


def zdrojove_priecinky(dodatocne):
    priecinky = [CIEL] + [Path(p).expanduser().resolve() for p in dodatocne or []]
    if not dodatocne:
        stiahnute = Path.home() / 'Downloads'
        try:
            next(stiahnute.iterdir(), None)
            priecinky.append(stiahnute)
        except OSError:
            pass  # Terminál nemá prístup k Stiahnutým súborom – používateľ ukladá priamo do pracovni/digiarchiv_export/
    return priecinky


def prevezmi_raz(dodatocne, tichy=False):
    """Jedno kolo preberania. Vráti počet nových zápisov v denníku."""
    CIEL.mkdir(parents=True, exist_ok=True)
    mapa = zoznam_mapa()
    _, zname_sha = nacitaj_dennik()
    nove, hlasky = [], []
    teraz = time.time()

    # 1) exporty export-<kniha>-<snímka>.jpg → <kniha>_<snímka>.jpg
    for priecinok in zdrojove_priecinky(dodatocne):
        try:
            subory = sorted(priecinok.iterdir())
        except OSError as e:
            hlasky.append(f'  ! {priecinok}: nedá sa čítať ({e.strerror})')
            continue
        for p in subory:
            m = VZOR_EXPORT.match(p.name)
            if not m or not p.is_file() or p.stat().st_size == 0 or teraz - p.stat().st_mtime < 2:
                continue  # nie je export, alebo ho prehliadač ešte zapisuje
            kniha, snimka = m.group(1), int(m.group(2))
            ciel = CIEL / f'{kniha}_{snimka}.jpg'
            h = sha256(p)[:16]
            if ciel.exists() and sha256(ciel)[:16] == h:
                p.unlink()
                hlasky.append(f'  = {p.name}: rovnaká snímka už je ako {ciel.name} – kópiu som zmazal')
                if h not in zname_sha:
                    nove.append(popis_suboru(ciel, kniha, snimka, p.name, mapa))
                    zname_sha.add(h)
                continue
            n = 2
            while ciel.exists():
                ciel = CIEL / f'{kniha}_{snimka}_{n}.jpg'
                n += 1
            if n > 2:
                hlasky.append(f'  ! {p.name}: {kniha}_{snimka}.jpg už je a je iná – ukladám ako {ciel.name}, pozri obe')
            try:
                shutil.move(str(p), str(ciel))
            except OSError:
                shutil.copy2(str(p), str(ciel))
                hlasky.append(f'  ! {p.name}: nedá sa presunúť, skopíroval som ho (originál zostal v {priecinok})')
            zaznam = popis_suboru(ciel, kniha, snimka, p.name, mapa)
            nove.append(zaznam)
            zname_sha.add(h)
            hlasky.append(f'  + {p.name} → {ciel.name}  ({zaznam["rozmer"]}, {zaznam["velkost"]}, zoznam {zaznam["b3"]})')

    # 2) snímky, ktoré už v pracovni/trebon_od_petra/ ležia a v denníku nie sú (stiahnuté pred denníkom)
    for (kniha, snimka), cesty in subory_v_cieli().items():
        for c in cesty:
            h = sha256(c)[:16]
            if h not in zname_sha:
                nove.append(popis_suboru(c, kniha, snimka, '–', mapa, poznamka='uložené skôr'))
                zname_sha.add(h)
                hlasky.append(f'  + {c.name}: zapísaný do denníka dodatočne')

    # 3) varovanie pri menšom rozlíšení, než majú ostatné snímky tej istej knihy
    vsetky = subory_v_cieli()
    for z in nove:
        ine = [jpeg_rozmer(c) for (k, _), cc in vsetky.items() if k == z['kniha'] for c in cc]
        ine = [r for r in ine if r]
        if z['px'] and ine and z['px'][0] * z['px'][1] < 0.6 * max(a * b for a, b in ine):
            hlasky.append(f'  ! {z["subor"]}: menšie rozlíšenie ({z["rozmer"]}) než iné snímky knihy {z["kniha"]} – '
                          'bol to export v plnom rozlíšení?')

    zapis_do_dennika(nove)
    if nove or not tichy:
        for h in hlasky:
            print(h)
    if nove:
        n = len(nove)
        print(f'Do denníka {kratko(DENNIK)} {"pribudol" if n == 1 else "pribudli" if n <= 4 else "pribudlo"} '
              f'{pocet(n, "riadok", "riadky", "riadkov")}. Dnes stiahnuté: {dnes_stiahnute()}.')
        vytvor_stranku()
    elif not tichy:
        print('Nič nové na prevzatie.')
    return len(nove)


def dnes_stiahnute():
    dnes = datetime.date.today().isoformat()
    riadky, _ = nacitaj_dennik()
    return sum(1 for r in riadky if r['ulozene'].startswith(dnes))


def md_na_html(text):
    t = html.escape(text.replace('**', ''))
    return re.sub(r'`([^`]+)`', r'<code>\1</code>', t)


def vytvor_stranku():
    riadky, chyby = nacitaj_zoznam()
    mame = subory_v_cieli()
    caka, hotove = [], []
    pocet_caka = pocet_mame = 0
    for r in riadky:
        polozky = []
        for s in r['snimky']:
            subory = mame.get((r['kniha'], s), [])
            if subory:
                pocet_mame += 1
            else:
                pocet_caka += 1
            polozky.append((s, subory))
        (hotove if all(sub for _, sub in polozky) else caka).append((r, polozky))

    def karta(r, polozky):
        riadky_snimok = []
        for s, subory in polozky:
            url = ODKAZ.format(kniha=r['kniha'], snimka=s)
            kluc = f"{r['kniha']}:{s}"
            if subory:
                st = subory[0].stat()
                d = datetime.datetime.fromtimestamp(getattr(st, 'st_birthtime', st.st_mtime)).strftime('%d. %m. %Y')
                stav = f'<span class="ok">✓ stiahnutá {d} ({html.escape(subory[0].name)})</span>'
            else:
                stav = f'<span class="caka">čaká · uložiť ako <code>export-{r["kniha"]}-{s}.jpg</code></span>'
            riadky_snimok.append(
                f'<li><label class="hotovo" title="Odškrtni si, keď ju vyexportuješ"><input type="checkbox" data-k="{kluc}"'
                f'{" checked disabled" if subory else ""}></label>'
                f'<a href="{url}" target="digiarchiv">Otvoriť snímku {s}</a> {stav}</li>')
        return (f'<article><h3><span class="c">{html.escape(r["cislo"])}</span> {md_na_html(r["kniha_text"])}'
                f' <span class="id">kniha {r["kniha"]}</span></h3>'
                f'<p class="zapis">{md_na_html(r["zapis"])}</p>'
                f'<p class="preco">Prečo: {md_na_html(r["preco"])}</p><ul>{"".join(riadky_snimok)}</ul></article>')

    chyby_html = ''.join(f'<li>{html.escape(c)}</li>' for c in chyby)
    obsah = f"""<!doctype html>
<html lang="sk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Snímky z DigiArchivu na stiahnutie</title>
<style>
:root {{ --bg:#faf8f4; --karta:#fff; --text:#24211c; --tlmene:#6b655a; --hrana:#e4ded2; --odkaz:#1d5fa8;
        --navstivene:#7a4fa0; --ok:#2e7d4f; --caka:#9a5b00; --kod:#f1ede5; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#1b1a18; --karta:#252320; --text:#ece7dd;
        --tlmene:#a39c8f; --hrana:#3a3631; --odkaz:#7fb2ec; --navstivene:#c29be0; --ok:#6fcf97; --caka:#e0a54a; --kod:#312e29; }} }}
:root[data-theme="dark"] {{ --bg:#1b1a18; --karta:#252320; --text:#ece7dd; --tlmene:#a39c8f; --hrana:#3a3631;
        --odkaz:#7fb2ec; --navstivene:#c29be0; --ok:#6fcf97; --caka:#e0a54a; --kod:#312e29; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--text); font:16px/1.5 -apple-system, "Segoe UI", sans-serif; }}
main {{ max-width:860px; margin:0 auto; padding:24px 16px 64px; }}
h1 {{ font-size:1.6rem; margin:0 0 4px; }} h2 {{ font-size:1.15rem; margin:32px 0 12px; }}
.suhrn {{ color:var(--tlmene); margin:0 0 16px; }}
ol.postup {{ background:var(--karta); border:1px solid var(--hrana); border-radius:10px; padding:14px 18px 14px 36px; }}
ol.postup li {{ margin:4px 0; }}
article {{ background:var(--karta); border:1px solid var(--hrana); border-radius:10px; padding:14px 18px; margin:12px 0; }}
h3 {{ font-size:1rem; margin:0 0 6px; }} .c {{ display:inline-block; min-width:2em; color:var(--tlmene); }}
.id {{ color:var(--tlmene); font-weight:normal; font-size:.85rem; }}
.zapis {{ margin:0 0 4px; }} .preco {{ margin:0 0 8px; color:var(--tlmene); font-size:.9rem; }}
ul {{ list-style:none; margin:0; padding:0; }} li {{ margin:6px 0; display:flex; flex-wrap:wrap; gap:6px 10px; align-items:baseline; }}
a {{ color:var(--odkaz); font-weight:600; }} a:visited {{ color:var(--navstivene); }}
.ok {{ color:var(--ok); font-size:.9rem; }} .caka {{ color:var(--caka); font-size:.9rem; }}
code {{ background:var(--kod); padding:1px 5px; border-radius:4px; font-size:.85em; overflow-wrap:anywhere; }}
.hotovo input {{ width:18px; height:18px; vertical-align:-3px; }}
details summary {{ cursor:pointer; font-weight:600; margin:24px 0 8px; }}
.chyby {{ color:var(--caka); }}
</style></head><body><main>
<h1>Snímky z DigiArchivu na stiahnutie</h1>
<p class="suhrn">{caka_text(pocet_caka, tucne=True)}, stiahnuté: <b>{pocet_mame}</b> · dnes stiahnuté podľa denníka: <b>{dnes_stiahnute()}</b>
(denný limit ukazuje dialóg Export) · zoznam {html.escape(" + ".join(kratko(z) for z in zdroje_zoznamu()) or kratko(ZOZNAM))}, vytvorené {datetime.datetime.now().strftime('%d. %m. %Y %H:%M')}</p>
<ol class="postup">
<li>V DigiArchive sa prihlás pod svojím menom (stačí raz – všetky odkazy sa otvárajú v tej istej záložke).
Podmienky archívu zakazujú sťahovanie nástrojom umelej inteligencie – preto snímky exportuješ ty, Claude len pripraví zoznam.</li>
<li>Klikni na <b>Otvoriť snímku</b>, skontroluj, že je to tá strana (číslo „Snímek“ vľavo dole), a daj <b>Export</b> v plnom rozlíšení.</li>
<li>Ulož ho do <code>{html.escape(str(CIEL))}</code> a názov nechaj, ako ho dá DigiArchiv (<code>export-…-….jpg</code>).
Ak máš v Chrome zapnuté „Pýtať sa, kam uložiť“, priečinok si zapamätá.</li>
<li>Políčko si odškrtni (len pre teba, nič neposiela). Odkaz, na ktorý si už klikol, zmení farbu.</li>
<li>Na konci napíš Claudovi „stiahnuté“ alebo spusti <code>! python3 -I tools/trebon_rucne.py prevezmi</code> – súbory premenuje,
zapíše do denníka a pripraví na výrez.</li>
</ol>
{f'<ul class="chyby">{chyby_html}</ul>' if chyby else ''}
<h2>Čaká na stiahnutie ({len(caka)})</h2>
{''.join(karta(r, p) for r, p in caka) or '<p>Nič nečaká.</p>'}
<details><summary>Už stiahnuté ({len(hotove)})</summary>
{''.join(karta(r, p) for r, p in hotove)}
</details>
</main>
<script>
document.querySelectorAll('input[data-k]:not([disabled])').forEach(function (el) {{
  var k = 'trebon-hotovo:' + el.dataset.k;
  try {{ el.checked = localStorage.getItem(k) === '1'; }} catch (e) {{}}
  el.addEventListener('change', function () {{
    try {{ el.checked ? localStorage.setItem(k, '1') : localStorage.removeItem(k); }} catch (e) {{}}
  }});
}});
</script>
</body></html>
"""
    STRANKA.parent.mkdir(parents=True, exist_ok=True)
    STRANKA.write_text(obsah, encoding='utf-8')
    return STRANKA, pocet_caka, pocet_mame, chyby


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='prikaz', required=True)
    z = sub.add_parser('zoznam', help='stránka so snímkami na stiahnutie')
    z.add_argument('--otvor', action='store_true', help='otvoriť stránku v prehliadači')
    z.add_argument('--ak-je', action='store_true', dest='ak_je',
                   help='len keď zoznam existuje (tools/po_zmene.py), inak nič nerobí a skončí kódom 0')
    d = sub.add_parser('pridaj', help='pridať snímku do zoznamu na stiahnutie')
    d.add_argument('--kniha', required=True, help='číslo knihy v DigiArchive (z adresy)')
    d.add_argument('--snimka', required=True, type=int, nargs='+', help='číslo „Snímek“ z prehliadača')
    d.add_argument('--zapis', required=True, help='čo na snímke je (zápis, strana)')
    d.add_argument('--klic', default='', help='kľúč zápisu, ku ktorému patrí výrez')
    d.add_argument('--preco', default='', help='načo ju treba (predvolene „výrez“)')
    d.add_argument('--popis', default='', help='obec a kniha slovami (napr. „Holice 2“)')
    p = sub.add_parser('prevezmi', help='prevziať exporty používateľa a zapísať ich do denníka')
    p.add_argument('--sleduj', action='store_true', help='preberať priebežne, kým používateľ sťahuje (Ctrl+C ukončí)')
    p.add_argument('--z', action='append', metavar='PRIECINOK', help='ďalší priečinok s exportmi')
    sub.add_parser('stav', help='súhrn: čaká / stiahnuté / dnes')
    a = ap.parse_args()

    if a.prikaz == 'pridaj':
        pridaj(a.kniha, a.snimka, a.zapis, a.preco, a.popis, a.klic)
        vytvor_stranku()
    elif a.prikaz == 'zoznam':
        if a.ak_je and not zdroje_zoznamu():
            print('Zoznam snímok na stiahnutie nie je – stránku nerobím.')
            return 0
        cesta, caka, mame, chyby = vytvor_stranku()
        for c in chyby:
            print('  !', c)
        print(f'{kratko(cesta)}: {caka_text(caka).lower()}, stiahnuté: {mame}.')
        if a.otvor:
            webbrowser.open(cesta.as_uri())
    elif a.prikaz == 'prevezmi':
        prevezmi_raz(a.z)
        if a.sleduj:
            print('Sledujem – každú uloženú snímku preberiem hneď. Ctrl+C ukončí.')
            try:
                while True:
                    time.sleep(3)
                    prevezmi_raz(a.z, tichy=True)
            except KeyboardInterrupt:
                print(f'\nKoniec sledovania. Dnes stiahnuté: {dnes_stiahnute()}.')
    elif a.prikaz == 'stav':
        _, caka, mame, chyby = vytvor_stranku()
        print(f'{caka_text(caka)}, stiahnuté: {mame}, dnes stiahnuté: {dnes_stiahnute()}.')
        for c in chyby:
            print('  !', c)
        pristup = [str(x) for x in zdrojove_priecinky(None)]
        print('Preberám z:', ', '.join(pristup))


if __name__ == '__main__':
    import sys as _sys_utf8
    for _s in (_sys_utf8.stdout, _sys_utf8.stderr):   # UTF-8 výstup aj na Windows (konzola cp1252, -I ignoruje PYTHONUTF8)
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
