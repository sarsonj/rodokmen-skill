"""Test odkazu na snímek v prohlížeči ARON (aron_img.py <apu> link <n>) bez sítě – popis svazku je vymyšlený a uložený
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
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{sum(vysledky)} z {len(vysledky)} správně")
sys.exit(0 if all(vysledky) else 1)
