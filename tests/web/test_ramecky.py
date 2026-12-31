"""Test překreslování rámečků na plných snímcích (web/.ramecky_zdroju.json z tools/export_web.py).

Založí ukázkový projekt v dočasné složce, dá k jednomu zápisu plný snímek a rámečky a po každém exportu kontroluje, co se
překreslilo: beze změny nic, po změně rámečků jen ten snímek, po smazání nebo poškození evidence jen snímky, jejichž
rámečky jsou novější než kopie na webu, a po pádu kreslení se snímek nepovažuje za nakreslený.
Z kořene repozitáře:
  python3 -I tests/web/test_ramecky.py skills/rodokmen
"""
import json, os, shutil, subprocess, sys, tempfile, time

SKILL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen")
KLIC = "ukazka_krest_jan_novak_1890"
vysledky = []


def check(nazev, ok, detail=""):
    vysledky.append(bool(ok))
    print(f"[{'OK ' if ok else 'CHYBA'}] {nazev}{'' if ok else '  ' + str(detail)[:800]}", flush=True)


def export(projekt, env=None):
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(projekt, "tools", "export_web.py")],
                       capture_output=True, text=True, cwd=projekt, env=env)
    m = [x for x in r.stdout.split(";") if "zkopírováno" in x]
    pocet = int(m[0].split("zkopírováno")[1].split()[0]) if m else -1
    return r, pocet


def zapis_ramecky(projekt, boxes):
    json.dump({KLIC: {"boxes": boxes}}, open(os.path.join(projekt, "data", "zvyrazneni.json"), "w"))


def evidence(cesta):
    return json.load(open(cesta, encoding="utf-8"))


def main():
    if not shutil.which("magick"):
        sys.exit("Test potřebuje ImageMagick 7 (magick).")
    tmp = tempfile.mkdtemp(prefix="ramecky-")
    projekt = os.path.join(tmp, "p")
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(SKILL, "tools", "novy_projekt.py"), projekt, "--ukazka"],
                       capture_output=True, text=True)
    check("ukázkový projekt založen", r.returncode == 0, r.stderr)
    vyrez = os.path.join(projekt, "vyrezy", KLIC + ".jpg")
    plny = os.path.join(projekt, "zdroje", KLIC + ".jpg")
    web = os.path.join(projekt, "web", "public", "zdroje", KLIC + ".jpg")
    evid = os.path.join(projekt, "web", ".ramecky_zdroju.json")
    os.makedirs(os.path.dirname(plny), exist_ok=True)
    subprocess.run(["magick", vyrez, "-resize", "200%", plny], check=True)   # stejný poměr stran jako výřez

    zapis_ramecky(projekt, [[0.1, 0.1, 0.4, 0.4]])
    r, n = export(projekt)
    check("první export nakreslí rámeček a zapíše evidenci",
          r.returncode == 0 and os.path.exists(web) and evidence(evid).get(KLIC) == [[0.1, 0.1, 0.4, 0.4]], (r.stdout, r.stderr))
    kreslene = open(web, "rb").read()
    check("snímek na webu se liší od původního (rámeček je nakreslený)", kreslene != open(plny, "rb").read())

    r, n = export(projekt)
    check("beze změny se nepřekresluje nic", r.returncode == 0 and n == 0, (r.stdout, r.stderr))

    zapis_ramecky(projekt, [[0.5, 0.5, 0.9, 0.9]])
    r, n = export(projekt)
    check("po změně rámečků se překreslí jen ten snímek", r.returncode == 0 and n == 1, (r.stdout, r.stderr))
    check("evidence nese nové rámečky", evidence(evid).get(KLIC) == [[0.5, 0.5, 0.9, 0.9]])

    # evidence smazána, rámečky novější než kopie na webu: první běh musí snímek překreslit (dřívější kontrola časem)
    os.remove(evid)
    time.sleep(1.1)
    zapis_ramecky(projekt, [[0.2, 0.2, 0.6, 0.6]])
    r, n = export(projekt)
    check("bez evidence se překreslí snímek s novějšími rámečky", r.returncode == 0 and n == 1, (r.stdout, r.stderr))
    check("evidence se obnoví", evidence(evid).get(KLIC) == [[0.2, 0.2, 0.6, 0.6]])

    # evidence poškozená nebo cizího tvaru nesmí export shodit a chová se jako první běh
    for obsah in ("[1, 2]", "{nesmysl", "null"):
        open(evid, "w").write(obsah)
        r, n = export(projekt)
        check(f"evidence „{obsah}“ export nesrazí a obnoví se", r.returncode == 0 and isinstance(evidence(evid), dict),
              (r.stdout, r.stderr))

    # pád kreslení (magick skončí chybou): snímek se nesmí zapsat jako nakreslený
    open(evid, "w").write("{}")
    zapis_ramecky(projekt, [[0.3, 0.3, 0.7, 0.7]])
    falesny = os.path.join(tmp, "bin")
    os.makedirs(falesny)
    skript = os.path.join(falesny, "magick")
    open(skript, "w").write(f'#!/bin/sh\ncase "$*" in *-draw*) exit 1;; esac\nexec "{shutil.which("magick")}" "$@"\n')
    os.chmod(skript, 0o755)
    r, n = export(projekt, dict(os.environ, PATH=falesny + os.pathsep + os.environ["PATH"]))
    check("pád kreslení export zastaví", r.returncode != 0, r.stdout)
    check("nenakreslený snímek není v evidenci jako nakreslený", evidence(evid).get(KLIC) != [[0.3, 0.3, 0.7, 0.7]], open(evid).read())
    check("po pádu nezůstal dočasný soubor evidence", not os.path.exists(evid + ".tmp"))
    r, n = export(projekt)
    check("další export snímek nakreslí", r.returncode == 0 and n == 1 and evidence(evid).get(KLIC) == [[0.3, 0.3, 0.7, 0.7]],
          (r.stdout, r.stderr))

    print(f"\n{sum(vysledky)}/{len(vysledky)} v pořádku")
    sys.exit(0 if all(vysledky) else 1)


main()
