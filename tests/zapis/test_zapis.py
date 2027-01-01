"""Test tools/zapis.py nad dočasným projektem: vstup omylem obalený klíčem položky a zápis s neznámým svazkem.

Z kořene repozitáře:
  python3 -I tests/zapis/test_zapis.py skills/rodokmen
Nic nestahuje.
"""
import json, os, shutil, subprocess, sys, tempfile

SKILL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen")
vysledky = []


def check(nazev, ok, detail=""):
    vysledky.append(bool(ok))
    print(f"[{'OK ' if ok else 'CHYBA'}] {nazev}{'' if ok else '  ' + str(detail)[-900:]}", flush=True)


d = tempfile.mkdtemp(prefix="zapis_")
try:
    os.makedirs(os.path.join(d, "data"))
    os.makedirs(os.path.join(d, "tools"))
    shutil.copy(os.path.join(SKILL, "tools", "zapis.py"), os.path.join(d, "tools"))
    cesta = lambda n: os.path.join(d, "data", n + ".json")   # noqa: E731

    def uloz(nazev, obj):
        with open(cesta(nazev), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)

    def nacti(nazev):
        with open(cesta(nazev), encoding="utf-8") as f:
            return json.load(f)

    def zapis(soubor, klic, obj, *volby):
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(d, "tools", "zapis.py"), soubor, klic, "-", *volby],
                           input=json.dumps(obj, ensure_ascii=False), capture_output=True, text=True, encoding="utf-8", cwd=d)
        return r.returncode, r.stdout + r.stderr

    krest = {"klic": "holice_krest", "druh": "křest", "shrnuti": "původní", "svazek": "pf_holice-01"}
    uloz("zaznamy", [krest])
    uloz("svazky", {"pf_holice-01": {"archiv": "SOA"}})
    uloz("prepisy", {"holice_krest": {"orig": "a", "cs": "b"}})

    # vstup {"<klíč>": {…}} místo {…} by v položce tiše založil vnořené pole
    for soubor, volby in (("zaznamy", ["--sloucit"]), ("prepisy", ["--sloucit"]), ("prepisy", ["--prepsat"]), ("zaznamy", [])):
        pred = nacti(soubor)
        kod, out = zapis(soubor, "holice_krest", {"holice_krest": {"cs": "nové"}}, *volby)
        check(f"obalený vstup {soubor} {' '.join(volby)}: odmítne a nic nezmění",
              kod != 0 and "obalený" in out and nacti(soubor) == pred, out)
    kod, out = zapis("zaznamy", "novy_krest", {"novy_krest": {"druh": "křest"}})
    check("obalený vstup nové položky: odmítne", kod != 0 and len(nacti("zaznamy")) == 1, out)
    kod, out = zapis("prepisy", "holice_krest", {"cs": "nové"}, "--sloucit")
    check("správný vstup projde", kod == 0 and nacti("prepisy")["holice_krest"] == {"orig": "a", "cs": "nové"}, out)

    # neznámý svazek: zápis se uloží, ale nástroj hned upozorní (dřív to ukázala až kontrola.py)
    kod, out = zapis("zaznamy", "a", {"druh": "křest", "svazek": "holice-01"})
    check("neznámý svazek: uloží a upozorní", kod == 0 and "POZOR" in out and "holice-01" in out and len(nacti("zaznamy")) == 2, out)
    kod, out = zapis("zaznamy", "b", {"druh": "křest", "svazek": "pf_holice-01"})
    check("známý svazek: bez upozornění", kod == 0 and "POZOR" not in out, out)
    kod, out = zapis("zaznamy", "c", {"druh": "křest"})
    check("zápis bez svazku: bez upozornění", kod == 0 and "POZOR" not in out, out)
    os.remove(cesta("svazky"))
    kod, out = zapis("zaznamy", "d", {"druh": "křest", "svazek": "pf_holice-01"})
    check("svazky.json chybí: uloží a upozorní", kod == 0 and "POZOR" in out, out)
finally:
    shutil.rmtree(d, ignore_errors=True)

print(f"\n{sum(vysledky)} z {len(vysledky)} správně")
sys.exit(0 if all(vysledky) else 1)
