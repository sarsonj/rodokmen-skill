#!/usr/bin/env python3
"""Založí nový projekt rodokmeňa zo šablóny skillu.

Použitie: python3 <skill>/tools/novy_projekt.py <cieľový priečinok> [--ukazka] [--hlidac | --bez-hlidace]
  --ukazka        skopíruje aj vymyslené ukážkové dáta (rodina Novákových), aby sa dal web hneď vyskúšať;
                  len do nového priečinka – k skutočným dátam sa vymyslené nepridávajú
  --do-existujuceho  založí projekt aj v priečinku, kde už sú iné súbory (bez toho skončí a nič nezmení)
  --hlidac        zapne strážcu siete (hook v .claude/settings.json, tools/hlidac_site.py): zamietne príkazy,
                  ktoré idú na web archívu mimo brzdy tools/slusne.py; --bez-hlidace ho vypne
       python3 <skill>/tools/novy_projekt.py <priečinok projektu> --vyreseno <súbor> [--vyreseno <súbor> …]
  --vyreseno      po ručnom prevzatí zmien šablóny (súbor „na kontrolu“, napr. web/src/pages/index.astro) uloží
                  novú verziu šablóny ako základ; súbor v projekte nezmení a ďalšia aktualizácia ho už nehlási

Vytvorí: data/ (prázdne kostry alebo ukážka), web/ (Astro web), tools/ (kópia nástrojov),
vyrezy/, zdroje/, dokumenty/, pracovni/, CLAUDE.md, .gitignore, .gitattributes (konce riadkov LF aj na Windows)
a .claude/launch.json (náhľad v Claude desktop). Do .claude/settings.json doplní zákaz priameho curl/wget
(sťahovanie z archívov ide cez brzdu tools/slusne.py); ostatné nastavenia v súbore nechá bez zmeny.
Existujúce dáta neprepisuje. Pri aktualizácii doplní do .gitignore a .gitattributes chýbajúce riadky šablóny (nad vlastné,
aby vlastné mali prednosť; riadok, ktorý používateľ po doplnení zmaže, už nevráti) a pri CLAUDE.md a .claude/launch.json
len ohlási, že sa šablóna zmenila.
Do .skill_sablona/ uloží kópiu šablóny web/ a tools/, z ktorej projekt vznikol (patrí do gitu s projektom).
Aktualizácia staršieho projektu (znova spustiť na ten istý priečinok) rozhodne o každom súbore web/ a tools/ podľa
troch verzií (uložená šablóna, projekt, nová šablóna): neupravený súbor prepíše, vlastnú úpravu nechá, keď sa šablóna
nezmenila, a inak zlúči po riadkoch (git merge-file). Pri konflikte, bez gitu, pri súbore pridanom projektom
aj šablónou a pri súbore zmazanom v projekte, ktorý šablóna zmenila, súbor nechá a novú verziu uloží do
pracovni/zaloha_<dátum>/nova_sablona/ (pri konflikte zlúčenia s gitom aj návrh so značkami) a zapíše ju do
.skill_sablona/cekajici.json; hlási ho, kým ho nevyriešiš (--vyreseno uloží ako základ práve tento návrh).
Súbor, ktorý šablóna už nemá, nemaže: hlási ho, kým ho nezmažeš ručne a nespustíš --vyreseno. Odkazy (symlink,
junction) mimo projektu a na mieste záloh, priečinok namiesto súboru a cesty líšiace sa len veľkosťou písmen ohlási
a preskočí.
Projekt bez .skill_sablona/ (zo staršej verzie) prepíše a pôvodné verzie zmenených súborov uloží do
pracovni/zaloha_<dátum>/puvodni/.
"""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile, time
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def copy(src, out):
    if os.path.islink(out):   # nepsat přes symlink mimo projekt
        os.remove(out)
    shutil.copy2(src, out)


SKIP = ("node_modules", "dist", ".astro", "__pycache__")
SABLONA = ".skill_sablona"   # kopie šablony, ze které projekt vznikl (základ pro tříčestnou aktualizaci)
CEKAJICI = "cekajici.json"   # v .skill_sablona/: návrhy z konfliktů, které čekají na --vyreseno
VZDY_SABLONA = {"web/package-lock.json"}   # mění ho npm install, ne uživatel: neslučovat, vzít nový (starý do zálohy)
NEROZLISUJE = os.name == "nt" or sys.platform == "darwin"   # disk běžně nerozlišuje velikost písmen


def copy_tree(src, dst):
    """Skopíruje chýbajúce súbory."""
    for base, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in SKIP]
        rel = os.path.relpath(base, src)
        os.makedirs(os.path.join(dst, rel), exist_ok=True)
        for f in files:
            new, out = os.path.join(base, f), os.path.join(dst, rel, f)
            if not os.path.lexists(out):
                copy(new, out)


def soubory(src):
    """Relatívne cesty súborov šablóny (bez závislostí a buildu)."""
    for base, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for f in files:
            yield os.path.relpath(os.path.join(base, f), src)


def cti(p):
    with open(p, "rb") as f:
        return f.read()


def zapis(p, data, mode_z=None):
    if os.path.islink(p):   # nepsat přes symlink mimo projekt
        os.remove(p)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(data)
    if mode_z:
        shutil.copymode(mode_z, p)


def lf(data):
    """Konce riadkov LF – CRLF z gitu na Windows sa nepočíta ako úprava (binárne súbory bez zmeny)."""
    return data if b"\0" in data else data.replace(b"\r\n", b"\n")


def sloucit(nase, zaklad, nova):
    """Zlúči po riadkoch cez `git merge-file`. Vráti (výsledok, bez konfliktu); bez gitu alebo pri chybe (None, False)."""
    git = shutil.which("git")
    if not git:
        return None, False
    d = tempfile.mkdtemp(prefix="slouceni_")
    try:
        cesty = [os.path.join(d, n) for n in ("projekt", "puvodni_sablona", "nova_sablona")]
        for p, data in zip(cesty, (nase, zaklad, nova)):
            zapis(p, data)
        r = subprocess.run([git, "merge-file", "-p", "-L", "projekt", "-L", "puvodni_sablona", "-L", "nova_sablona",
                            *cesty], capture_output=True)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    if not 0 <= r.returncode <= 127:   # chyba (např. binární soubor); 1–127 = počet konfliktů
        return None, False
    return r.stdout, r.returncode == 0


def mimo(dst, *cesty):
    """Vedie niektorá cesta cez odkaz (symlink, junction) mimo projektu? Posledný článok sa nepočíta – symlink na mieste
    súboru zapis() len nahradí. Takú cestu ohlási a volajúci ju preskočí."""
    koren = os.path.normcase(os.path.realpath(dst)) + os.sep
    for p in cesty:
        real = os.path.join(os.path.realpath(os.path.dirname(p)), os.path.basename(p))
        if not os.path.normcase(real).startswith(koren):
            print(f"POZOR: {p} vedie mimo projektu (odkaz) – preskakujem.")
            return True
    return False


def nova_verze(new):
    data = cti(new)
    return data.replace(b"\r\n", b"\n") if new.endswith(".sh") else data   # skill z Windows (core.autocrlf) má CRLF


def zalohuj(dst, p, data=None, z=None):
    """Zapíše do zálohy dáta, alebo kópiu súboru z. Nie cez odkaz či priečinok na mieste zálohy a nie mimo projektu."""
    if os.path.islink(p) or os.path.isdir(p):   # isdir chytí i junction (islink ji v Pythonu 3.9 nepozná)
        print(f"POZOR: na mieste zálohy {p} je odkaz alebo priečinok – zálohu nezapíšem.")
        return False
    if mimo(dst, os.path.realpath(p)):
        return False
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if z:
        shutil.copy2(z, p)
    else:
        zapis(p, data)
    return True


def kolize(dst, p):
    """Je na mieste súboru priečinok, alebo je niektorý nadradený priečinok v projekte súbor?"""
    if os.path.isdir(p) and not os.path.islink(p):
        return True
    d = os.path.dirname(p)
    while len(d) > len(dst):
        if os.path.lexists(d) and not os.path.isdir(d):
            return True
        d = os.path.dirname(d)
    return False


def nacti_cekajici(dst):
    """Konflikty čakajúce na --vyreseno: cesta → odtlačok (sha256) a záloha návrhu šablóny, ktorý používateľ dostal."""
    try:
        with open(os.path.join(dst, SABLONA, CEKAJICI), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def uloz_cekajici(dst, cek):
    p = os.path.join(dst, SABLONA, CEKAJICI)
    if mimo(dst, p):
        return
    if cek:
        zapis(p, (json.dumps(cek, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    elif os.path.isfile(p):
        os.remove(p)


def navrh(dst, cek, jmeno, nova_zal, nova):
    """Konflikt: novú verziu uloží do zálohy a zapamätá si ju pre --vyreseno."""
    if zalohuj(dst, nova_zal, nova):
        cek[jmeno] = {"sha256": hashlib.sha256(nova).hexdigest(),
                      "zaloha": os.path.relpath(nova_zal, dst).replace(os.sep, "/")}


def aktualizuj(src, dst, cast, jmena, zaloha, vysl, stary, cek):
    """Aktualizuje dst/cast podľa troch verzií: pôvodná šablóna (dst/.skill_sablona/cast), projekt a nová šablóna
    (súbory `jmena` zo src). Súbory, ktoré nová šablóna už nemá, len hlási. Uloženú šablónu posunie len tam, kde sa
    nová verzia do projektu dostala; návrhy z konfliktov zapíše do cek. stary=True: projekt bez .skill_sablona/.
    Výsledok pridá do vysl[kategória]."""
    puvodni = os.path.join(dst, SABLONA, cast)
    if mimo(dst, os.path.join(puvodni, "x"), os.path.join(dst, cast, "x")):   # celá složka je odkaz ven
        return
    skupiny = {}
    for rel in sorted(set(jmena) | set(soubory(puvodni) if os.path.isdir(puvodni) else ())):
        skupiny.setdefault(rel.lower() if NEROZLISUJE else rel, []).append(rel)
    for varianty in skupiny.values():
        if len(varianty) > 1:   # liší se jen velikostí písmen – na tomto disku je to jeden soubor: nic nezapisovat
            vysl["konflikt"].append(", ".join(cast + "/" + v.replace(os.sep, "/") for v in varianty)
                                    + " (líšia sa len veľkosťou písmen)")
            continue
        rel = varianty[0]
        new, out, puv = os.path.join(src, rel), os.path.join(dst, cast, rel), os.path.join(puvodni, rel)
        nova_zal = os.path.join(zaloha, "nova_sablona", cast, rel)   # při konfliktu sem nová verze, projekt zůstane
        puvz = os.path.join(zaloha, "puvodni", cast, rel)
        jmeno = cast + "/" + rel.replace(os.sep, "/")
        if mimo(dst, out, puv, nova_zal, puvz):
            continue
        nova = nova_verze(new) if rel in jmena else None
        if kolize(dst, out) or kolize(dst, puv):
            print(f"POZOR: {jmeno} – v projekte je priečinok namiesto súboru (alebo naopak), preskakujem.")
            vysl["konflikt" if nova is not None else "odstraneno"].append(jmeno + " (priečinok namiesto súboru)")
            continue
        cek.pop(jmeno, None)
        nase = lf(cti(out)) if os.path.isfile(out) and not os.path.islink(out) else None
        zaklad = lf(cti(puv)) if os.path.isfile(puv) else None
        if (jmeno in VZDY_SABLONA and nova is not None and nase is not None and zaklad is not None
                and nase not in (zaklad, lf(nova)) and zaklad != lf(nova)):   # změnil ho npm i šablona
            if not zalohuj(dst, puvz, z=out):   # bez zálohy nepřepisovat
                vysl["konflikt"].append(jmeno + " (zálohu sa nepodarilo zapísať, súbor zostal)")
                continue
            zapis(out, nova, new)
            zapis(puv, nova, new)
            vysl["prepsano"].append(jmeno + " (generuje ho npm, starý je v záloze puvodni/)")
            continue
        if nova is None:   # šablona soubor odstranila: nic nemazat, hlásit, dokud ho --vyreseno nepřevezme
            if os.path.lexists(out):
                vysl["odstraneno"].append(jmeno)
            continue
        if os.path.islink(out) or (nase is None and zaklad is None):   # symlink jen přepsat; nový soubor doplnit
            if os.path.lexists(out):
                vysl["prepsano"].append(jmeno)
            zapis(out, nova, new)
        elif nase is None:   # smazaný v projektu
            if zaklad == lf(nova):
                vysl["smazano"].append(jmeno)
                continue
            navrh(dst, cek, jmeno, nova_zal, nova)
            vysl["konflikt"].append(jmeno + " (zmazaný v projekte)")
            continue
        elif nase == lf(nova):
            pass
        elif nase == zaklad:   # bez vlastních úprav
            vysl["prepsano"].append(jmeno)
            zapis(out, nova, new)
        elif zaklad == lf(nova):   # šablona beze změny
            vysl["ponechano"].append(jmeno)
            continue
        elif zaklad is None and stary:   # projekt ze starší verze bez uložené šablony: přepsat, starou verzi zazálohovat
            if not zalohuj(dst, puvz, z=out):   # bez zálohy nepřepisovat
                vysl["konflikt"].append(jmeno + " (zálohu sa nepodarilo zapísať, súbor zostal)")
                continue
            zapis(out, nova, new)
            vysl["zalohovano"].append(jmeno)
        elif zaklad is None:   # soubor přidal projekt i nová šablona
            navrh(dst, cek, jmeno, nova_zal, nova)
            vysl["konflikt"].append(jmeno + " (nový v šablóne aj v projekte)")
            continue
        else:
            sloucene, ok = sloucit(nase, zaklad, lf(nova))
            if not ok:
                navrh(dst, cek, jmeno, nova_zal, nova)
                if sloucene is not None:
                    zalohuj(dst, nova_zal + ".konflikt", sloucene)   # s gitem i návrh se značkami konfliktů
                vysl["konflikt"].append(jmeno)
                continue
            zapis(out, sloucene)
            vysl["slouceno"].append(jmeno)
        if zaklad != lf(nova) or not os.path.isfile(puv):   # nová verze je v projektu: posunout uloženou šablonu
            zapis(puv, nova, new)


def vyresit(dst, cesta):
    """--vyreseno: uloží ako základ návrh šablóny, ktorý používateľ pri konflikte dostal (záznam v cekajici.json), bez
    záznamu aktuálnu verziu šablóny; súbor v projekte nechá. Ak súbor šablóna nemá, základ zmaže a súbor patrí
    len projektu. Vráti False, keď nie je čo riešiť."""
    if not os.path.isdir(os.path.join(dst, SABLONA)):
        print(f"POZOR: projekt nemá {SABLONA}/ – najprv ho aktualizuj (spusti skript bez --vyreseno).")
        return False
    rel = os.path.normpath(os.path.relpath(cesta, dst) if os.path.isabs(cesta) else cesta).replace(os.sep, "/")
    cast, _, zbytek = rel.partition("/")
    src = {"web": os.path.join(SKILL, "template", "web"), "tools": os.path.join(SKILL, "tools")}.get(cast)
    if not src or not zbytek:
        print(f"POZOR: {cesta} – zadaj cestu vo web/ alebo tools/ projektu (napr. web/src/pages/index.astro).")
        return False
    new, puv = os.path.join(src, zbytek), os.path.join(dst, SABLONA, cast, zbytek)
    if mimo(dst, puv) or kolize(dst, puv):
        print(f"POZOR: {rel} – základ sa nedá zapísať (odkaz von alebo priečinok namiesto súboru).")
        return False
    if cast == "web":
        v_sablone = os.path.isfile(new) and not set(zbytek.split("/")) & set(SKIP)
    else:
        v_sablone = os.path.isfile(new) and "/" not in zbytek and zbytek.endswith((".py", ".sh")) and zbytek != "novy_projekt.py"
    cek = nacti_cekajici(dst)
    zaznam = cek.get(rel)
    if isinstance(zaznam, dict):
        z = os.path.join(dst, str(zaznam.get("zaloha", "")))
        data = cti(z) if os.path.isfile(z) and not mimo(dst, os.path.realpath(z)) else None
        if data is None or hashlib.sha256(data).hexdigest() != zaznam.get("sha256"):
            print(f"POZOR: {rel} – uložený návrh {zaznam.get('zaloha')} chýba alebo sa zmenil; nevyriešené. Spusti"
                  " aktualizáciu znova (uloží nový návrh) a potom --vyreseno.")
            return False
        zapis(puv, data)
        del cek[rel]
        uloz_cekajici(dst, cek)
        print(f"Vyriešené: {rel} – ako základ je uložený návrh {zaznam['zaloha']}, súbor v projekte zostal bez zmeny.")
    elif v_sablone:
        zapis(puv, nova_verze(new), new)
        print(f"Vyriešené: {rel} – návrh z konfliktu nie je zaznamenaný, ako základ je uložená aktuálna verzia šablóny;"
              " súbor v projekte zostal bez zmeny.")
    elif os.path.isfile(puv):
        os.remove(puv)
        print(f"Vyriešené: {rel} – šablóna ho už nemá, súbor v projekte zostal a patrí len projektu.")
    else:
        print(f"POZOR: {rel} nie je v šablóne ani v {SABLONA}/ – nie je čo riešiť.")
        return False
    return True


SIT_ZAKAZ = ["Bash(curl:*)", "Bash(wget:*)"]   # stahování z archivů jen přes tools/slusne.py (curl přes něj jde)
# Hlídač spustit, jen když soubor existuje: chybějící skript by Python ukončil kódem 2 a ten by zablokoval každý příkaz.
# mimo Windows ne cestu s číslem verze (po aktualizaci Pythonu by zmizela); na Windows lomítka (projdou Git Bash i cmd)
KOD = ("import os,runpy;p=os.path.join(os.environ.get('CLAUDE_PROJECT_DIR','.'),'tools','hlidac_site.py');"
       "os.path.isfile(p) and runpy.run_path(p,run_name='__main__')")
PY = sys.executable.replace("\\", "/") if os.name == "nt" else "python3"
HLIDAC = f'"{PY}" -I -c "{KOD}"'   # tvar se shellem (macOS, Linux)
MATCHER = "Bash|PowerShell|Monitor"   # Monitor spouští příkaz v bashi stejně jako Bash


def _python_windows():
    """Python pre hook na Windows: vždy plná cesta k Pythonu, ktorým beží aktualizácia. Hooky Claude Code majú iný PATH
    a „python“ tam môže viesť na nefunkčného zástupcu z Microsoft Store – strážca by sa potichu nespustil. Projekt
    zdieľaný cez OneDrive na dvoch počítačoch opraví aktualizácia spustená na druhom počítači (hook sa zakaždým prepíše)."""
    return sys.executable


def hook_hlidace():
    """Hook strážcu siete. Na Windows bez shellu (command + args): hooky tam bežia v Git Bashi, alebo v PowerShelli, keď
    Git Bash chýba – a tam by príkaz s úvodzovkami bol chyba syntaxe a Claude Code by potom zamietal každý príkaz."""
    if os.name == "nt":
        return {"type": "command", "command": _python_windows(), "args": ["-I", "-X", "utf8", "-c", KOD], "timeout": 10}
    return {"type": "command", "command": HLIDAC, "timeout": 10}


def je_hlidac(hook):
    """Je to hook, ktorý spúšťa strážcu siete (aj staršie tvary)? Samotná zmienka o hlidac_site.py nestačí."""
    if not isinstance(hook, dict):
        return False
    prikaz = " ".join([str(hook.get("command", ""))] + [str(a) for a in hook.get("args") or []])
    if "hlidac_site.py" not in prikaz:
        return False
    return "runpy.run_path" in prikaz or bool(
        re.match(r'\s*"?[^"\s]*(?:python[\w.]*|py)(?:\.exe)?"?\s+(?:-\S+\s+(?:utf8\s+)?)*"?[^"\s]*hlidac_site\.py', prikaz))


KOREN = "koren"   # v .skill_sablona/: texty súborov z koreňa šablóny (s príponou .txt, aby ich git ani Claude nebrali ako platné)


def _vzor(riadok, jmeno):
    """Riadok .gitignore / .gitattributes na porovnanie: „/pracovni/*“ = „pracovni/“; pri .gitattributes len vzor súborov."""
    r = riadok.strip()
    if not r or r.startswith("#"):
        return ""
    if jmeno == ".gitattributes":
        return r.split()[0]
    return re.sub(r"/\**$", "", r.lstrip("/"))


def dopln_riadky(dst, jmeno):
    """Do .gitignore / .gitattributes doplní riadky šablóny, ktoré v projekte chýbajú. Vracia zoznam doplnených.

    Idú na začiatok: pri gite platí posledný zodpovedajúci riadok, vlastné pravidlá tak majú prednosť. Nedoplní riadok, ktorý
    bol už v predošlej šablóne (používateľ ho zmazal) ani ten, z ktorého má používateľ výnimku („!pracovni/otazky.md“)."""
    out, zaklad = os.path.join(dst, jmeno), os.path.join(dst, SABLONA, KOREN, jmeno + ".txt")
    if mimo(dst, out, zaklad) or os.path.islink(out) or kolize(dst, out) or kolize(dst, zaklad):
        print(f"POZOR: {jmeno} sa nedá bezpečne upraviť (odkaz alebo kolízia názvov) – riadky šablóny som nedoplnil.")
        return []
    sablona = cti(os.path.join(SKILL, "template", jmeno))
    nove = lf(sablona).decode("utf-8").splitlines()
    text = cti(out)
    try:
        moje = lf(text).decode("utf-8-sig").splitlines()
    except UnicodeDecodeError:
        print(f"POZOR: {jmeno} nie je v UTF-8 – riadky šablóny som nedoplnil.")
        return []
    stare = {_vzor(x, jmeno) for x in lf(cti(zaklad)).decode("utf-8").splitlines()} if os.path.isfile(zaklad) else set()
    mam = {_vzor(x, jmeno) for x in moje}
    vynimky = [_vzor(x.strip()[1:], jmeno) for x in moje if x.strip().startswith("!")]
    chyba = []
    for x in nove:
        v = _vzor(x, jmeno)
        if v and v not in mam and v not in stare and not any(y == v or y.startswith(v + "/") for y in vynimky):
            chyba.append(x.strip())
    if chyba:
        nl = b"\r\n" if b"\r\n" in text else b"\n"
        bom = b"\xef\xbb\xbf" if text.startswith(b"\xef\xbb\xbf") else b""
        blok = ["# doplnené zo šablóny ck-pedigree pri aktualizácii (vlastné riadky nižšie majú prednosť)"] + chyba + [""]
        zapis(out, bom + nl.join(x.encode("utf-8") for x in blok) + nl + text[len(bom):], out)
    zapis(zaklad, lf(sablona))
    return chyba


def ohlas_zmenu(dst, jmeno):
    """CLAUDE.md a launch.json sa neprepisujú; True, keď sa šablóna od poslednej aktualizácie zmenila a projekt ju nemá."""
    out, zaklad = os.path.join(dst, jmeno), os.path.join(dst, SABLONA, KOREN, os.path.basename(jmeno) + ".txt")
    if mimo(dst, out, zaklad) or kolize(dst, zaklad):
        return False
    sablona = lf(cti(os.path.join(SKILL, "template", jmeno)))
    predtym = lf(cti(zaklad)) if os.path.isfile(zaklad) else None
    if predtym != sablona:
        zapis(zaklad, sablona)
    return predtym != sablona and os.path.isfile(out) and lf(cti(out)) != sablona


def nastaveni(dst, hlidac):
    """Doplní do .claude/settings.json zákaz curl/wget; hlidac=True/False zapne/vypne hook, None nechá, ako je."""
    path = os.path.join(dst, ".claude", "settings.json")
    if mimo(dst, path) or kolize(dst, path):   # .claude jako odkaz mimo projekt – nic nezapisovat
        print("POZOR: .claude/settings.json sa nedá bezpečne zapísať – nastavenie brzdy som nedoplnil.")
        return
    data = {}
    if os.path.exists(path) and not os.path.islink(path):   # odkaz na cizí soubor nečíst, zapis() ho nahradí
        try:
            data = json.load(open(path, encoding="utf-8-sig"))
        except ValueError:
            print(f"POZOR: {path} nie je platný JSON – nastavenie brzdy som nedoplnil. Oprav ho a spusti znova.")
            return
    puvodni = json.dumps(data, sort_keys=True)
    deny = data.setdefault("permissions", {}).setdefault("deny", [])
    deny += [r for r in SIT_ZAKAZ if r not in deny]
    pre = data.setdefault("hooks", {}).setdefault("PreToolUse", [])
    # Aktualizácia hook obnoví (cesta k Pythonu aj tvar sa mohli zmeniť): náš hook vyberie a zapíše znova ako vlastnú
    # položku na tom istom mieste. Cudzie hooky – aj v tej istej položke alebo s názvom strážcu v texte – nechá.
    miesto, nove = None, []
    for h in pre:
        hooky = h.get("hooks") if isinstance(h, dict) else None
        cudzie = [x for x in hooky if not je_hlidac(x)] if isinstance(hooky, list) else None
        if cudzie is None or len(cudzie) == len(hooky):
            nove.append(h)
            continue
        if miesto is None:
            miesto = len(nove)
        if cudzie:
            nove.append(dict(h, hooks=cudzie))
    if hlidac is not False and (miesto is not None or hlidac is True):
        nove.insert(len(nove) if miesto is None else miesto, {"matcher": MATCHER, "hooks": [hook_hlidace()]})
    pre[:] = nove
    if not pre:
        del data["hooks"]["PreToolUse"]
    if not data["hooks"]:
        del data["hooks"]
    if json.dumps(data, sort_keys=True) != puvodni or os.path.islink(path):
        zapis(path, (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))   # odkaz nahradí, nepíše přes něj
    zapnuty = any(je_hlidac(x) for h in nove if isinstance(h, dict) and isinstance(h.get("hooks"), list) for x in h["hooks"])
    print("Strážca siete:", "zapnutý" if zapnuty else "vypnutý (zapnúť: --hlidac)")


def _verze(text):
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", (text or "").strip())
    return tuple(int(x) for x in m.groups()) if m else None


def zkontroluj_verzi(dst):
    """Projekt založený novším skillom neaktualizovať staršou kópiou skillu – vrátilo by ho to k starej verzii."""
    try:
        with open(os.path.join(dst, ".skill_verze"), encoding="utf-8") as f:
            projekt = f.read().strip()
        with open(os.path.join(SKILL, "VERZE"), encoding="utf-8") as f:
            skill = f.read().strip()
    except OSError:
        return
    p, s = _verze(projekt), _verze(skill)
    if p and s and p > s:
        sys.exit(f"CHYBA: projekt je z verzie skillu {projekt}, tento skill je starší ({skill}). Aktualizácia by projekt vrátila\n"
                 "k staršej verzii, preto nič nemením. Najprv aktualizuj skill (README, časť Inštalácia) a potom to skús znova.")


PREPINACE = ("--ukazka", "--hlidac", "--bez-hlidace", "--do-existujuceho")
# čo smie byť v priečinku pred založením projektu (git init, súbory systému, dokumenty od rodiny)
NEVADI = {".git", ".gitignore", ".gitattributes", ".ds_store", "thumbs.db", "desktop.ini", ".claude", "dokumenty"}


def over_argumenty(args):
    """Neznámy prepínač alebo druhý priečinok (cesta s medzerou bez úvodzoviek) = chyba, skôr než sa čokoľvek zmení."""
    i, zle = 0, []
    while i < len(args):
        if args[i] == "--vyreseno":
            if i + 1 >= len(args) or args[i + 1].startswith("--"):
                sys.exit("CHYBA: za --vyreseno chýba súbor (napr. --vyreseno web/src/pages/index.astro).")
            i += 2
            continue
        if args[i] not in PREPINACE:
            zle.append(args[i])
        i += 1
    if zle:
        sys.exit("CHYBA: neznámy argument " + ", ".join(f"„{z}“" for z in zle) + " – nič som nezmenil. Povolené: "
                 + ", ".join(PREPINACE) + ", --vyreseno <súbor>. Cestu s medzerou daj do úvodzoviek.")
    if "--hlidac" in args and "--bez-hlidace" in args:
        sys.exit("CHYBA: --hlidac a --bez-hlidace naraz – vyber jedno. Nič som nezmenil.")


def over_ciel(dst, demo, existujuci):
    """Cieľ nesmie byť skill; ukážka len do nového priečinka; cudzí neprázdny priečinok len s --do-existujuceho."""
    d, s = os.path.realpath(dst), os.path.realpath(SKILL)
    if NEROZLISUJE:
        d, s = d.lower(), s.lower()
    if d == s or (d + os.sep).startswith(s + os.sep) or (s + os.sep).startswith(d.rstrip(os.sep) + os.sep):
        sys.exit(f"CHYBA: {dst} je priečinok skillu (alebo ho obsahuje, alebo leží v ňom) – projekt založ inde, napr. ~/Rodokmen.")
    if all(os.path.isfile(os.path.join(dst, *c)) for c in (("SKILL.md",), ("tools", "novy_projekt.py"))):
        sys.exit(f"CHYBA: {dst} je kópia skillu, nie projekt – nič som nezmenil. Projekt založ inde, napr. ~/Rodokmen.")
    if not os.path.isdir(dst):
        if os.path.lexists(dst):
            sys.exit(f"CHYBA: {dst} nie je priečinok.")
        return
    projekt = any(os.path.lexists(os.path.join(dst, *c)) for c in
                  ((".skill_verze",), (SABLONA,), ("data", "STAV.md"), ("data", "osoby.py")))
    if projekt and demo:
        sys.exit("CHYBA: v priečinku už je projekt – --ukazka by k jeho dátam pridala vymyslenú rodinu (príbeh, obrázky) aj na "
                 "web. Nič som nezmenil. Ukážku založ vedľa (napr. ~/Rodokmen-ukazka), projekt aktualizuj bez --ukazka.")
    if not projekt and not existujuci:
        cudzie = sorted(f for f in os.listdir(dst) if f.lower() not in NEVADI and not f.startswith("._"))
        if cudzie:
            sys.exit(f"CHYBA: {dst} nie je projekt rodokmeňa a už v ňom sú súbory ({', '.join(cudzie[:5])}"
                     + ("…" if len(cudzie) > 5 else "") + ") – nič som nezmenil. Zvoľ prázdny priečinok; ak má byť projekt "
                     "naozaj tu, pridaj --do-existujuceho.")


def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
        sys.exit(__doc__)
    over_argumenty(sys.argv[2:])
    dst = os.path.abspath(os.path.expanduser(sys.argv[1]))
    if "--vyreseno" in sys.argv:   # jen označit ručně vyřešené soubory, nic dalšího
        cesty = [sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a == "--vyreseno"]
        if not cesty:
            sys.exit(__doc__)
        sys.exit(0 if all([vyresit(dst, c) for c in cesty]) else 1)
    demo = "--ukazka" in sys.argv
    over_ciel(dst, demo, "--do-existujuceho" in sys.argv)
    zkontroluj_verzi(dst)
    os.makedirs(dst, exist_ok=True)
    copy_tree(os.path.join(SKILL, "template", "ukazka" if demo else "data"), os.path.join(dst, "data"))
    if demo:
        for sub in ("vyrezy", "zdroje"):
            src = os.path.join(SKILL, "template", "ukazka_" + sub)
            if os.path.isdir(src):
                copy_tree(src, os.path.join(dst, sub))
    zaloha = os.path.join(dst, "pracovni", "zaloha_" + time.strftime("%Y%m%d-%H%M%S"))
    vysl = {k: [] for k in ("prepsano", "zalohovano", "slouceno", "ponechano", "smazano", "odstraneno", "konflikt")}
    stary = not os.path.isdir(os.path.join(dst, SABLONA))   # projekt ze starší verze (nebo nový)
    cek = nacti_cekajici(dst)
    sablona_webu = os.path.join(SKILL, "template", "web")
    aktualizuj(sablona_webu, dst, "web", sorted(soubory(sablona_webu)), zaloha, vysl, stary, cek)
    tools = os.path.join(dst, "tools")
    os.makedirs(tools, exist_ok=True)
    nastroje = sorted(f for f in os.listdir(os.path.join(SKILL, "tools"))
                      if f.endswith((".py", ".sh")) and f != "novy_projekt.py")
    aktualizuj(os.path.join(SKILL, "tools"), dst, "tools", nastroje, zaloha, vysl, stary, cek)
    uloz_cekajici(dst, cek)
    for f in nastroje:   # i ponechaný vlastní .sh s CRLF: Git Bash by skript nespustil
        p = os.path.join(tools, f)
        if f.endswith(".sh") and os.path.isfile(p) and not os.path.islink(p) and not mimo(dst, p):
            data = cti(p)
            if b"\r\n" in data:
                zapis(p, data.replace(b"\r\n", b"\n"))
    for d in ("vyrezy", "zdroje", "dokumenty", "pracovni"):
        os.makedirs(os.path.join(dst, d), exist_ok=True)
    os.makedirs(os.path.join(dst, ".claude"), exist_ok=True)
    for name in ("CLAUDE.md", ".gitignore", ".gitattributes", "poznamky_pro_skill.md", os.path.join(".claude", "launch.json")):
        out = os.path.join(dst, name)
        if not os.path.lexists(out) and not mimo(dst, out) and not kolize(dst, out):   # ne přes odkaz mimo projekt
            copy(os.path.join(SKILL, "template", name), out)
    doplnene = {n: dopln_riadky(dst, n) for n in (".gitignore", ".gitattributes") if os.path.isfile(os.path.join(dst, n))}
    ohlasit = [n for n in ("CLAUDE.md", os.path.join(".claude", "launch.json")) if ohlas_zmenu(dst, n)]
    nastaveni(dst, True if "--hlidac" in sys.argv else False if "--bez-hlidace" in sys.argv else None)
    if not kolize(dst, os.path.join(dst, ".skill_verze")):   # SKILL.md podle něj nabídne aktualizaci; odkaz nahradí
        zapis(os.path.join(dst, ".skill_verze"), cti(os.path.join(SKILL, "VERZE")))
    print("Projekt pripravený:", dst)
    for k, popis in (("prepsano", "Prepísané novou verziou (bez vlastných úprav)"),
                     ("zalohovano", "Prepísané, pôvodná verzia je v " + os.path.join(zaloha, "puvodni")
                      + " (projekt nemal uloženú šablónu – vlastné úpravy prevezmi zo zálohy)"),
                     ("slouceno", "Zlúčené (vlastné úpravy aj zmeny šablóny)"),
                     ("ponechano", "Ponechané (vlastné úpravy, šablóna bez zmeny)"),
                     ("smazano", "Zmazané v projekte, ponechané zmazané (šablóna bez zmeny)"),
                     ("odstraneno", "Šablóna už nemá – skontroluj, prípadne zmaž ručne a spusti --vyreseno"),
                     ("konflikt", "Na kontrolu (súbor zostal bez zmeny, nová verzia je v "
                      + os.path.join(zaloha, "nova_sablona") + "; pri konflikte zlúčenia s gitom vedľa aj návrh so"
                      " značkami ako .konflikt)")):
        if vysl[k]:
            print(f"{popis}, {len(vysl[k])}:")
            for f in vysl[k]:
                print("  " + f)
    for n, riadky in doplnene.items():
        if riadky:
            print(f"Doplnené do {n} (chýbajúce riadky šablóny), {len(riadky)}:")
            for x in riadky:
                print("  " + x)
    for n in ohlasit:
        print(f"{n}: šablóna je iná než súbor v projekte – nezmenil som ho. Porovnaj s {os.path.join(SKILL, 'template', n)} a "
              "prevezmi, čo chýba (hlási sa raz).")
    if vysl["konflikt"] or vysl["odstraneno"]:
        print("Hlásia sa pri každej aktualizácii, kým ich nevyriešiš. Po ručnom prevzatí zmien spusti:\n"
              f"  python3 -I {os.path.abspath(__file__)} {dst} --vyreseno <súbor> [--vyreseno <súbor> …]")
    if any(f.startswith("web/") for k in ("prepsano", "zalohovano", "slouceno") for f in vysl[k]):
        print("Vo web/ potom `npm install` a `npm run data`.")


if __name__ == "__main__":
    main()
