"""Test odkazu na snímek v prohlížeči ARON (aron_img.py <apu> link <n>) a opravy starých odkazů (aron_img.py odkazy) bez sítě – popis svazku je vymyšlený a uložený
v mezipaměti nástroje (pracovni/.cache_aron/), takže nástroj na archiv nejde.

Z kořene repozitáře:
  python3 -I tests/aron/test_aron_link.py skills/rodokmen
"""
import json, os, shutil, subprocess, sys, tempfile

SKILL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen")
vysledky = []


def check(nazev, ok, detail=""):
    vysledky.append(bool(ok))
    print(f"[{'OK ' if ok else 'CHYBA'}] {nazev}{'' if ok else '  ' + str(detail)[:900]}", flush=True)


def soubory(typ, ids):
    return [{"id": f"{typ.lower()}-{n}", "type": typ, "order": n, "referencedFile": f"/ref/{typ.lower()}/{n}"} for n in ids]


SVAZKY = {
    # Svazek s dlaždicemi: odkaz musí vzít ID souboru TILE (s PUBLISHED by prohlížeč otevřel jiný snímek).
    "aaaaaaaa-1111-4111-8111-111111111111": soubory("PUBLISHED", [1, 2, 3]) + soubory("THUMBNAIL", [1, 2, 3]) + soubory("TILE", [1, 2, 3]),
    # Bez dlaždic: PUBLISHED.
    "bbbbbbbb-2222-4222-8222-222222222222": soubory("THUMBNAIL", [1, 2]) + soubory("PUBLISHED", [1, 2]),
    # Jen náhledy: THUMBNAIL.
    "cccccccc-3333-4333-8333-333333333333": soubory("THUMBNAIL", [1]),
}

tmp = tempfile.mkdtemp(prefix="aron_")
try:
    shutil.copytree(os.path.join(SKILL, "tools"), os.path.join(tmp, "tools"))
    cache = os.path.join(tmp, "pracovni", ".cache_aron")
    os.makedirs(cache)
    for apu, files in SVAZKY.items():
        with open(os.path.join(cache, apu + ".json"), "w", encoding="utf-8") as f:
            json.dump({"id": apu, "name": "Vymyšlená fara N 1800–1850", "digitalObjects": [{"id": "dao-" + apu[:4], "files": files}]}, f)

    def link(apu, n):
        r = subprocess.run([sys.executable, "-I", os.path.join(tmp, "tools", "aron_img.py"), apu, "link", str(n)],
                           capture_output=True, text=True, encoding="utf-8", cwd=tmp)
        return r.returncode, r.stdout.strip(), r.stderr.strip()

    a, b, c = list(SVAZKY)
    kod, out, err = link(a, 2)
    check("svazek s dlaždicemi → ID souboru TILE", kod == 0 and out == f"https://aron.vychodoceskearchivy.cz/apu/{a}/dao/dao-aaaa/file/tile-2", out + err)
    kod, out, err = link(b, 1)
    check("bez dlaždic → PUBLISHED", kod == 0 and out.endswith("/dao/dao-bbbb/file/published-1"), out + err)
    kod, out, err = link(c, 1)
    check("jen náhledy → THUMBNAIL", kod == 0 and out.endswith("/file/thumbnail-1"), out + err)
    kod, out, err = link(a, 9)
    check("neexistující snímek → srozumitelná hláška", kod != 0 and "Snímek 9 ve svazku není" in err and "1–3" in err, out + err)

    # --- odkazy / odkazy --opravit: svazky s uuid, aby je našel regulární výraz odkazu ---
    def uid(apu_no, druh, n):
        return f"{apu_no:08x}-{druh:04x}-4000-8000-{n:012x}"

    def svazek(apu_no, typy, snimky):
        files = [{"id": uid(apu_no, druh, n), "type": typ, "order": n, "referencedFile": f"/ref/{typ}/{n}"}
                 for druh, typ in typy for n in snimky]
        apu = uid(apu_no, 0, 0)
        with open(os.path.join(cache, apu + ".json"), "w", encoding="utf-8") as f:
            json.dump({"id": apu, "name": "Vymyšlená fara N", "digitalObjects": [{"id": uid(apu_no, 9, 0), "files": files}]}, f)
        return apu, uid(apu_no, 9, 0)

    DL, BEZ, NAH = (1, "TILE"), (2, "PUBLISHED"), (3, "THUMBNAIL")
    apu_d, dao_d = svazek(0xd, [BEZ, NAH, DL], [1, 2])       # s dlaždicemi
    apu_e, dao_e = svazek(0xe, [NAH, BEZ], [1, 2])           # bez dlaždic
    apu_f, dao_f = svazek(0xf, [NAH], [1])                   # jen náhledy
    ar = "https://aron.vychodoceskearchivy.cz/apu"
    stary = f"{ar}/{apu_d}/dao/{dao_d}/file/{uid(0xd, 2, 2)}"      # PUBLISHED u svazku s dlaždicemi → chybný
    nove = f"{ar}/{apu_d}/dao/{dao_d}/file/{uid(0xd, 1, 2)}"       # TILE téhož snímku
    ok_e = f"{ar}/{apu_e}/dao/{dao_e}/file/{uid(0xe, 2, 1)}"       # PUBLISHED, `link` ho dává → správný
    ok_f = f"{ar}/{apu_f}/dao/{dao_f}/file/{uid(0xf, 3, 1)}"       # THUMBNAIL, `link` ho dává → správný
    chybi = f"{ar}/{apu_d}/dao/{dao_d}/file/{uid(0xd, 7, 7)}"      # id souboru ve svazku není
    data = os.path.join(tmp, "data")
    os.makedirs(data)
    zaz = os.path.join(data, "zaznamy.json")
    pozn = os.path.join(data, "research_log.md")
    with open(zaz, "w", encoding="utf-8", newline="") as f:
        f.write('[\r\n {"klic": "a", "odkaz": "%s", "pozn": "id %s je v textu bez odkazu"},\r\n'
                ' {"klic": "b", "odkaz": "%s"},\r\n {"klic": "c", "odkaz": "%s"},\r\n {"klic": "d", "odkaz": "%s"}\r\n]\r\n'
                % (stary, uid(0xd, 2, 2), ok_e, ok_f, chybi))
    with open(pozn, "w", encoding="utf-8", newline="") as f:
        f.write(f"Zápis: {stary}\r\nDruhý: {stary}\r\n")
    puvodni = {p: open(p, "rb").read() for p in (zaz, pozn)}

    def odkazy(*args):
        r = subprocess.run([sys.executable, "-I", os.path.join(tmp, "tools", "aron_img.py"), "odkazy", *args],
                           capture_output=True, text=True, encoding="utf-8", cwd=tmp)
        return r.returncode, r.stdout + r.stderr

    kod, out = odkazy()
    check("odkazy bez --opravit nic nezmění", kod == 0 and all(open(p, "rb").read() == b for p, b in puvodni.items()), out)
    check("odkazy: správné fallbacky se nehlásí, chybný a chybějící ano",
          "4 různých, správně 2, na jiný snímek 1, nenalezeno nebo nejde ověřit 1" in out and "3× k opravě" not in out
          and "zaznamy.json: 1× k opravě" in out and "research_log.md: 2× k opravě" in out and uid(0xd, 7, 7) in out, out)
    kod, out = odkazy("--opravit")
    novy_zaz, nova_pozn = open(zaz, "rb").read(), open(pozn, "rb").read()
    check("--opravit přepíše jen odkaz (TILE), ne stejné id v textu mimo odkaz",
          kod == 0 and nove.encode() in novy_zaz and stary.encode() not in novy_zaz
          and f"id {uid(0xd, 2, 2)} je v textu".encode() in novy_zaz and nova_pozn.count(nove.encode()) == 2, out)
    check("--opravit zachová konce řádků CRLF a platný JSON",
          novy_zaz.count(b"\r\n") == puvodni[zaz].count(b"\r\n") and b"\n" not in novy_zaz.replace(b"\r\n", b"")
          and isinstance(json.loads(novy_zaz.decode("utf-8")), list), novy_zaz)
    check("--opravit nechá správné fallbacky beze změny", ok_e.encode() in novy_zaz and ok_f.encode() in novy_zaz, novy_zaz)
    check("--opravit nenechá dočasné soubory", not [n for n in os.listdir(data) if n.endswith(".tmp")], os.listdir(data))
    kod, out = odkazy()
    check("druhý běh: nic k opravě", kod == 0 and "na jiný snímek 0" in out and "k opravě" not in out, out)
    kod, out = odkazy("--opravt")
    check("odkazy s neznámým argumentem skončí s použitím", kod != 0 and "Použití: aron_img.py odkazy [--opravit]" in out, out)
    cil = os.path.join(tmp, "cil.md")
    with open(cil, "w", encoding="utf-8", newline="") as f:
        f.write(stary)
    try:
        os.symlink(cil, os.path.join(data, "odkaz.md"))
    except (OSError, NotImplementedError):
        pass
    else:
        kod, out = odkazy("--opravit")
        check("--opravit nezapisuje přes symbolický odkaz", "přeskočeno (symbolický odkaz)" in out and open(cil, encoding="utf-8").read() == stary, out)

    # --- úroveň při stahování dlaždic (záloha bez celého skenu): výchozí plné rozlišení by bylo ~4× víc požadavků ---
    sys.path.insert(0, os.path.join(tmp, "tools"))
    sys.argv = ["aron_img.py"]
    import aron_img
    check("dlaždice bez zadané úrovně a bez výřezu: poloviční rozlišení", aron_img.uroven_dlazdic(0, False, None) == 1)
    check("dlaždice s výslovnou úrovní 0: plné rozlišení", aron_img.uroven_dlazdic(0, True, None) == 0)
    check("dlaždice jen pro výřez: plné rozlišení", aron_img.uroven_dlazdic(0, False, (0, 0, 1, 0.3)) == 0)
    check("dlaždice s nižší úrovní nikdy nezvýší rozlišení", aron_img.uroven_dlazdic(2, False, None) == 2)
    # --- hláška po stažení: velikost uloženého souboru, ne jen celého skenu (souřadnice výřezu by mířily mimo obraz) ---
    M = aron_img.magick()
    obr = os.path.join(tmp, "x.jpg")
    subprocess.run([M, "-size", "300x200", "xc:white", obr], check=True)
    check("hláška: zmenšený snímek uvádí skutečný rozměr souboru i skenu",
          "300 × 200" in aron_img.popis_velikosti(obr, (600, 400)) and "600 × 400" in aron_img.popis_velikosti(obr, (600, 400)),
          aron_img.popis_velikosti(obr, (600, 400)))
    check("hláška: plné rozlišení", aron_img.popis_velikosti(obr, (300, 200)) == "300 × 200 px (plné rozlišení)",
          aron_img.popis_velikosti(obr, (300, 200)))
    kod, out, err = link(a, 1)   # CLI bez úrovně a bez výřezu se nezměnilo
    check("odkaz po změně výchozí úrovně funguje", kod == 0 and out.endswith("/file/tile-1"), out + err)
    kod = subprocess.run([sys.executable, "-I", os.path.join(tmp, "tools", "aron_img.py"), "--help"],
                         capture_output=True, text=True, encoding="utf-8", cwd=tmp)
    check("nápověda uvádí, že 0 je výchozí", "0 = plné rozlišení (výchozí" in kod.stdout + kod.stderr, kod.stdout + kod.stderr)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{sum(vysledky)} z {len(vysledky)} správně")
sys.exit(0 if all(vysledky) else 1)
