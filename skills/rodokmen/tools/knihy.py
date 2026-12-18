#!/usr/bin/env python3
"""Společné pomůcky ke knihám (matrikám) pro všechny projekty na počítači – ať nikdo znovu neobjevuje kolo.

Co se o knize jednou zjistí při listování, zapiš sem: kde je její rejstřík (samostatná kniha, vevázaný na
snímcích, není), na kterém snímku začíná který rok nebo ves (mapa), dvojice snímek = folio, chybějící roky
a poškozená místa, jazyk, písmo, rozvržení sloupců, řazení (chronologicky / po vsích) a tipy pro čtení.
Příští hledání (i v jiném projektu, i pomocník) pak otevře rovnou správný snímek místo listování.

Soubor: ~/.rodokmen_sdilene/knihy.json (jinou složku nastaví proměnná RODOKMEN_SDILENE). Klíč knihy je stejný
jako v přehledu rejstříků: <archiv>_<id knihy na portálu>, např. mza_6018, aron_<apu>, soal_<id>, pf_<id>.

Použití (z kořene projektu):
  knihy.py hledej <slovo> [<slovo> …]   karty knih, ve kterých jsou všechna slova (fara, obec, číslo knihy, klíč…),
                                        bez ohledu na velikost písmen a diakritiku
  knihy.py ukaz <klíč>                  karta jedné knihy
  knihy.py zapis <klíč> <vstup.json> [--nahrad]
                                        doplní kartu: seznamy (mapa, folia, chybi, tipy) se sloučí, ostatní pole
                                        přepíše nová hodnota; --nahrad nahradí celou kartu
  knihy.py prevezmi <karty.json>        hromadně doplní karty ze souboru {klíč: karta, …} (třeba z výsledku pomocníka);
                                        vadné karty vypíše a přeskočí, ostatní zapíše najednou
  knihy.py folio <klíč> <folio> [<folio> …] [--pagina]
                                        odhad snímku z dvojic uložených u knihy (jako tools/folio.py)
  knihy.py kontrola                     zkontroluje formát
  knihy.py cesta                        vypíše, kde soubor je
Pole karty (vše kromě „archiv“ nepovinné):
  archiv, fara, druh („N“, „N, O, Z“, „iN“…), roky („1766–1784“), kniha (signatura / číslo knihy), id, url,
  snimky (počet), obce (text), rejstrik (klíč z rejstriky.json, nebo text: „v knize, sn. 210–230“, „není“),
  mapa [[snímek, "co tam začíná"], …], folia [[snímek, "12r"], …], pagina (true = čísla stran místo folií),
  chybi ["1790–1792 úmrtí", "sn. 40–45 rozmazané"], jazyk, pismo, rozvrzeni (sloupce), razeni, citelnost,
  tipy ["…"], pozn, zdroj (odkud to víme – projekt a datum, ne jména), overeno (snímek | katalog | literatura).
Jména předků ani výsledky hledání osob sem nepatří – jen fakta o knize. Formát: reference/data.md.
"""
import json, os, re, shutil, sys, time, unicodedata
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:   # historie git a hlídání jmen ze společných dat, je-li nástroj v projektu
    import sdilene
except ImportError:
    sdilene = None

SLOZKA = os.environ.get("RODOKMEN_SDILENE") or os.path.join(os.path.expanduser("~"), ".rodokmen_sdilene")
SOUBOR = os.path.join(SLOZKA, "knihy.json")
TEXTY = ("archiv", "fara", "druh", "roky", "kniha", "id", "url", "obce", "rejstrik", "jazyk", "pismo",
         "rozvrzeni", "razeni", "citelnost", "pozn", "zdroj", "overeno")
SEZNAMY = ("mapa", "folia", "chybi", "tipy")
POLE = TEXTY + SEZNAMY + ("snimky", "pagina")
OVERENO = ("snímek", "katalog", "literatura")
KLIC = re.compile(r"^[a-z][a-z0-9]*_[\w.:-]+$")


def bez_diakritiky(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t)) if not unicodedata.combining(c)).lower()


def nacti():
    if not os.path.exists(SOUBOR):
        return {}
    with open(SOUBOR, encoding="utf-8-sig") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        sys.exit(f"{SOUBOR}: čekal jsem slovník knih – oprav ho (předchozí stav je v knihy.json.bak).")
    return data


def uloz(data):
    os.makedirs(SLOZKA, exist_ok=True)
    if os.path.exists(SOUBOR):
        shutil.copy2(SOUBOR, SOUBOR + ".bak")
    data = {k: data[k] for k in sorted(data)}
    with open(SOUBOR + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    os.replace(SOUBOR + ".tmp", SOUBOR)


class Zamek:
    """Jen jeden zápis naráz (víc projektů a pomocníků na jednom počítači)."""
    def __enter__(self):
        os.makedirs(SLOZKA, exist_ok=True)
        self.cesta = SOUBOR + ".zamek"
        for _ in range(100):
            try:
                os.close(os.open(self.cesta, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                return self
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(self.cesta) > 60:
                        os.remove(self.cesta)
                except OSError:
                    pass
                time.sleep(0.1)
        sys.exit(f"Pomůcky ke knihám jsou zamčené ({self.cesta}) – zkus to za chvíli.")

    def __exit__(self, *a):
        try:
            os.remove(self.cesta)
        except OSError:
            pass


def do_historie(zprava):
    if sdilene and hasattr(sdilene, "do_historie"):
        sdilene.do_historie("knihy", zprava)


def jmena(text):
    """Příjmení z data/osoby.py projektu v textu – do společných dat nepatří."""
    if not (sdilene and hasattr(sdilene, "jmena_v")):
        return []
    return sdilene.jmena_v(text, sdilene.prijmeni()) + sdilene.osoba_v(text, sdilene.krestni())


def chyby_karty(k, z):
    out = []
    if not KLIC.match(k):
        out.append(f"{k}: klíč má tvar <archiv>_<id>, např. mza_6018")
    if not isinstance(z, dict):
        return out + [f"{k}: karta není objekt"]
    if not z.get("archiv"):
        out.append(f"{k}: chybí „archiv“")
    for p in z:
        if p not in POLE:
            out.append(f"{k}: neznámé pole „{p}“ (povolená: {', '.join(POLE)})")
    for p in TEXTY:
        if p in z and not isinstance(z[p], str):
            out.append(f"{k}: „{p}“ má být text")
    if "snimky" in z and not isinstance(z["snimky"], int):
        out.append(f"{k}: „snimky“ má být počet (číslo)")
    if "pagina" in z and not isinstance(z["pagina"], bool):
        out.append(f"{k}: „pagina“ má být true/false")
    for p in ("mapa", "folia"):
        if p in z and (not isinstance(z[p], list) or any(
                not (isinstance(x, list) and len(x) == 2 and isinstance(x[0], int) and isinstance(x[1], str))
                for x in z[p])):
            out.append(f"{k}: „{p}“ má tvar [[snímek, \"text\"], …]")
    for p in ("chybi", "tipy"):
        if p in z and (not isinstance(z[p], list) or any(not isinstance(x, str) for x in z[p])):
            out.append(f"{k}: „{p}“ má být seznam textů")
    if z.get("overeno") and z["overeno"] not in OVERENO:
        out.append(f"{k}: „overeno“ má být jedno z: {', '.join(OVERENO)}")
    return out


def sluc(stara, nova):
    """Doplní kartu: seznamy sloučí (mapa a folia podle snímku, nové vyhrává), ostatní přepíše."""
    z = dict(stara)
    for p, v in nova.items():
        if p in ("mapa", "folia"):
            podle = {s: t for s, t in z.get(p, [])}
            podle.update({s: t for s, t in v})
            z[p] = [[s, podle[s]] for s in sorted(podle)]
        elif p in ("chybi", "tipy"):
            z[p] = list(z.get(p, [])) + [x for x in v if x not in z.get(p, [])]
        else:
            z[p] = v
    return {p: z[p] for p in POLE if p in z}


def karta(k, z):
    hlava = " ".join(x for x in (z.get("druh"), z.get("roky")) if x)
    print(f"{k}  {z.get('fara', '?')}" + (f" – {hlava}" if hlava else "") + f"  [{z.get('archiv', '?')}"
          + (f", kn. {z['kniha']}" if z.get("kniha") else "") + (f", {z['snimky']} sn." if z.get("snimky") else "")
          + "]")
    for p, n in (("url", "odkaz"), ("obce", "obce"), ("rejstrik", "rejstřík"), ("razeni", "řazení"),
                 ("jazyk", "jazyk"), ("pismo", "písmo"), ("rozvrzeni", "sloupce"), ("citelnost", "čitelnost")):
        if z.get(p):
            print(f"    {n}: {z[p]}")
    if z.get("mapa"):
        print("    mapa: " + "; ".join(f"sn. {s} {t}" for s, t in z["mapa"]))
    if z.get("folia"):
        print(f"    {'strany' if z.get('pagina') else 'folia'}: " + ", ".join(f"sn. {s}={t}" for s, t in z["folia"])
              + f"  (knihy.py folio {k} <{'strana' if z.get('pagina') else 'folio'}>)")
    for x in z.get("chybi", []):
        print(f"    chybí / poškozené: {x}")
    for x in z.get("tipy", []):
        print(f"    tip: {x}")
    for p in ("pozn", "zdroj", "overeno"):
        if z.get(p):
            print(f"    {p}: {z[p]}")


def kratce(z):
    """Jednořádkový souhrn pomůcek pro výpis jiného nástroje (fary.py)."""
    casti = []
    if z.get("rejstrik"):
        casti.append(f"rejstřík: {z['rejstrik']}")
    if z.get("mapa"):
        casti.append(f"mapa {len(z['mapa'])} bodů")
    if z.get("folia"):
        casti.append(f"folia {len(z['folia'])}×")
    if z.get("chybi"):
        casti.append(f"chybí: {'; '.join(z['chybi'])}")
    for p in ("pismo", "razeni"):
        if z.get(p):
            casti.append(z[p])
    if z.get("tipy"):
        casti.append(f"tipy {len(z['tipy'])}")
    return ", ".join(casti)


def hledej(slova):
    data = nacti()
    hledana = [bez_diakritiky(s) for s in slova]
    nalez = [k for k, z in data.items() if all(s in bez_diakritiky(k + " " + json.dumps(z, ensure_ascii=False))
                                                 for s in hledana)]
    for k in nalez:
        karta(k, data[k])
    print(f"nalezeno knih: {len(nalez)}" + ("" if nalez else
          " – co o knize zjistíš (rejstřík, kde začíná rok, folio = snímek, chybějící roky, písmo), zapiš "
          "`knihy.py zapis <klíč> pracovni/x.json`"))


def zapis(k, vstup, nahrad=False):
    with open(vstup, encoding="utf-8-sig") if vstup != "-" else sys.stdin as f:
        nova = json.load(f)
    if not isinstance(nova, dict):
        sys.exit("Vstup je jeden objekt s poli karty (viz knihy.py --help).")
    nezname = [p for p in nova if p not in POLE]
    if nezname:
        sys.exit(f"neznámé pole {', '.join(nezname)} (povolená: {', '.join(POLE)})")
    nalezena = jmena(json.dumps(nova, ensure_ascii=False))
    if nalezena:
        sys.exit(f"V textu je jméno z rodokmenu ({', '.join(nalezena)}) – do pomůcek patří jen fakta o knize.")
    with Zamek():
        data = nacti()
        stara = {} if nahrad else data.get(k, {})
        z = sluc(stara, nova)
        vadne = chyby_karty(k, z)
        if vadne:
            sys.exit("\n".join(vadne))
        zmena = data.get(k) != z
        data[k] = z
        if zmena:
            uloz(data)
            do_historie(f"Knihy: {k}")
    print(("zapsáno" if zmena else "beze změny (už bylo stejně)") + f": {k}")
    karta(k, z)


def prevezmi(vstup):
    with open(vstup, encoding="utf-8-sig") as f:
        nove = json.load(f)
    if not isinstance(nove, dict):
        sys.exit("Vstup je objekt {klíč: karta, …}.")
    with Zamek():
        data = nacti()
        zapsano, vadne = [], []
        for k, nova in nove.items():
            if not isinstance(nova, dict):
                vadne.append(f"{k}: karta není objekt")
                continue
            chyby = [f"{k}: neznámé pole „{p}“" for p in nova if p not in POLE]
            nalezena = jmena(json.dumps(nova, ensure_ascii=False))
            if nalezena:
                chyby.append(f"{k}: jméno z rodokmenu ({', '.join(nalezena)}) – vynecháno")
            z = sluc(data.get(k, {}), {p: v for p, v in nova.items() if p in POLE})
            chyby += chyby_karty(k, z)
            if chyby:
                vadne += chyby
                continue
            if data.get(k) != z:
                data[k] = z
                zapsano.append(k)
        if zapsano:
            uloz(data)
            do_historie(f"Knihy: {len(zapsano)} karet z {os.path.basename(vstup)}")
    print(f"zapsáno nebo doplněno karet: {len(zapsano)}, vadných: {len(vadne)}")
    for c in vadne:
        print("  " + c)


def folio(k, hledane, pagina=None):
    z = nacti().get(k)
    if not z or len(z.get("folia", [])) < 2:
        sys.exit(f"{k}: u knihy nejsou aspoň dvě dvojice snímek = folio – otevři 2–3 snímky, zapiš je "
                 "(`knihy.py zapis {k} …` s \"folia\": [[snímek, \"12r\"], …]) a zkus znovu.")
    import folio as fo
    pag = z.get("pagina", False) if pagina is None else pagina
    try:
        body = sorted((fo.poradi(t, pag), s) for s, t in z["folia"])
        cile = [(fo.poradi(h, pag), h) for h in hledane]
    except ValueError as e:
        sys.exit(f"nerozumím „{e}“ – folio piš jako 12r / 12v / 12" + (" (strany jen čísla)" if pag else ""))
    for p, h in cile:
        s, pozn = fo.odhad(body, p)
        n = round(s)
        rozpeti = "" if abs(s - n) < 0.25 else f" (mezi {int(s)} a {int(s) + 1})"
        print(f"{'strana' if pag else 'folio'} {h} → snímek ≈ {n}{rozpeti}" + (f"  – {pozn}" if pozn else ""))
    print("Odhad – na snímku ověř číslo listu; novou dvojici přidej do karty (knihy.py zapis).")


def main(a):
    if not a or a[0] in ("-h", "--help"):
        sys.exit(__doc__)
    if a[0] == "hledej" and len(a) > 1:
        hledej(a[1:])
    elif a[0] == "ukaz" and len(a) == 2:
        z = nacti().get(a[1])
        if not z:
            sys.exit(f"{a[1]}: karta knihy není – `knihy.py hledej <fara>`")
        karta(a[1], z)
    elif a[0] == "zapis" and len(a) in (3, 4) and (len(a) == 3 or a[3] == "--nahrad"):
        zapis(a[1], a[2], len(a) == 4)
    elif a[0] == "prevezmi" and len(a) == 2:
        prevezmi(a[1])
    elif a[0] == "folio" and len(a) > 2:
        pag = "--pagina" in a
        folio(a[1], [x for x in a[2:] if x != "--pagina"], True if pag else None)
    elif a[0] == "kontrola":
        data = nacti()
        vadne = [c for k, z in data.items() for c in chyby_karty(k, z)]
        print("\n".join(vadne) if vadne else f"v pořádku, {len(data)} knih ({SOUBOR})")
        sys.exit(1 if vadne else 0)
    elif a[0] == "cesta":
        print(SOUBOR)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
