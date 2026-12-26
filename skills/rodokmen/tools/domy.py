#!/usr/bin/env python3
"""Domy předků pro mapu na webu (data/domy.json).

Použití:
  domy.py            najde v údajích osob domy („Holice čp. 112“), dohledá jejich dnešní polohu a vypíše seznam
  domy.py --znovu    znovu zkusí i domy, které minule nenašel (po opravě mista.json nebo údajů)
  domy.py poloha "Holice" 112 50.06905,15.98516
                     poloha zadaná ručně (dům, který registr nezná nebo byl přečíslovaný)

Polohu bere z registru adres RÚIAN (ČÚZK), takže jen v Česku: dům se stejným číslem popisným v téže obci. Obec musí být
v data/mista.json (mista.py). Když je v obci dnes domů s tím číslem víc nebo je jen v její části s vlastními čísly, nic
nehádá a vypíše je – polohu pak zadej ručně, až zjistíš, který to je. POZOR: obce se přečíslovávaly, dnešní dům nemusí být ten původní.

Kdo v domě bydlel, se neukládá: export_web.py to čte pokaždé z údajů osob. Žijící lidi mapa u domů neukazuje.
"""
import json, os, re, sys, time, unicodedata, urllib.parse, urllib.request
if sys.argv[1:2] in (["-h"], ["--help"]):   # nápověda místo pádu
    sys.exit(__doc__.strip())
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import slusne  # noqa: E402 – brzda proti zablokování archivem (společný limit dotazů, tools/slusne.py)
from export_web import DATA, domy_osob, jload, load_people  # noqa: E402
from mista import vzdalenost_km  # noqa: E402

OUT = os.path.join(DATA, "domy.json")
RUIAN = "https://ags.cuzk.cz/arcgis/rest/services/RUIAN/Vyhledavaci_sluzba_nad_daty_RUIAN/MapServer/1/query?"
OKOLI_KM = 4      # dál od středu obce už to není ona
U_SEBE_KM = 0.1   # nárožní dům má dvě adresy kousek od sebe


def tvar(s):
    """Název pro porovnání: bez diakritiky, závorky a čísla obvodu („Praha 2“ → „praha“)."""
    s = unicodedata.normalize("NFKD", re.sub(r"\(.*?\)|\d+", "", s)).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z]+", " ", s).split())


def sedi(a, obec):
    """Patří číslo na adrese z RÚIAN obci (nebo části obce) `obec`? 2 = ano, 1 = jen v jiné její části, 0 = ne.
    Každá část obce má vlastní čísla popisná, „Holice čp. 41“ proto není „Staroholická 41, Staré Holice, 53401 Holice“.
    Další tvary: „Komenského 112, 53401 Holice“, „č.p. 112, 53375 Horní Ředice“, „Horní Roveň 52, 53371 Dolní Roveň“
    (před číslem část obce bez ulic), „Koubkova 685/16, Vinohrady, 12000 Praha 2“."""
    if "č.ev." in a["adresa"]:   # chata s číslem evidenčním
        return 0
    casti = [tvar(x) for x in a["adresa"].split(",")]
    bez_ulic = a.get("ulice") is None and casti[0] != "c p"
    cast = casti[0] if bez_ulic else casti[1]
    if cast in (tvar(obec), tvar(obec) + " mesto"):   # „Litomyšl-Město“
        return 2
    return int(tvar(obec) in casti[1:])


def vyber(kandidati, obec, stred):
    """(poloha, None), nebo (None, důvod)."""
    v = sorted((vzdalenost_km(stred, (a["lat"], a["lon"])), a["adresa"], a) for a in kandidati if sedi(a, obec))
    v = [a for km, _, a in v if km <= OKOLI_KM]
    presne = [a for a in v if sedi(a, obec) == 2]
    if not v:
        return None, "v registru není"
    if not presne:
        return None, "jen v částech obce s vlastními čísly: " + "; ".join(a["adresa"] for a in v)
    prvni = presne[0]
    if any(vzdalenost_km((prvni["lat"], prvni["lon"]), (a["lat"], a["lon"])) > U_SEBE_KM for a in presne):
        return None, "je tu dnes vícekrát: " + "; ".join(a["adresa"] for a in presne)
    return dict(lat=round(prvni["lat"], 6), lon=round(prvni["lon"], 6), adresa=prvni["adresa"]), None


def ruian(cisla, stred):
    """Adresy s těmito čísly popisnými v okolí obce, jedním dotazem."""
    lat, lon = stred
    par = dict(where=f"cislodomovni IN ({','.join(str(int(c)) for c in cisla)})", geometry=f"{lon - .06},{lat - .04},{lon + .06},{lat + .04}",
               geometryType="esriGeometryEnvelope", inSR=4326, outSR=4326, outFields="cislodomovni,adresa,ulice", returnGeometry="true", f="json")
    req = urllib.request.Request(RUIAN + urllib.parse.urlencode(par), headers={"User-Agent": "rodokmen-skill/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        v = json.load(r)
    time.sleep(1)
    if "features" not in v:
        raise ValueError(str(v)[:120])
    return [dict(cislo=x["attributes"]["cislodomovni"], adresa=x["attributes"]["adresa"] or "", ulice=x["attributes"].get("ulice"), lat=x["geometry"]["y"], lon=x["geometry"]["x"])
            for x in v["features"] if x.get("geometry")]


def main():
    domy = jload("domy.json", {})
    mista = jload("mista.json", {})

    def uloz():
        with open(OUT, "w", encoding="utf-8", newline="\n") as f:
            json.dump(domy, f, ensure_ascii=False, indent=1)

    if sys.argv[1:2] == ["poloha"]:
        m = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*", sys.argv[4] if len(sys.argv) > 4 else "")
        if not m or not sys.argv[3].isdigit():
            sys.exit('Použití: domy.py poloha "Holice" 112 50.06905,15.98516')
        if sys.argv[2] not in mista:
            sys.exit(f"Obec „{sys.argv[2]}“ není v data/mista.json.")
        domy[f"{sys.argv[2]} čp. {sys.argv[3]}"] = dict(lat=float(m.group(1)), lon=float(m.group(2)), rucne=True)
        uloz()
        return
    osoby = domy_osob(load_people()["P"], mista)
    hledat = {}   # obec → čísla domů, které ještě nemají polohu
    for obec, cislo in sorted(osoby):
        stary = domy.get(f"{obec} čp. {cislo}")
        if not stary or "lat" not in stary and "--znovu" in sys.argv:
            hledat.setdefault(obec, []).append(cislo)
    chyba = None
    for obec, cisla in hledat.items():
        stred = (mista[obec]["lat"], mista[obec]["lon"])
        try:
            adresy = ruian(cisla, stred)
        except (OSError, ValueError, slusne.Zastaveno) as e:
            chyba = f"Registr adres teď neodpovídá ({type(e).__name__}). Dohledané domy jsou uložené, zbytek zkus později."
            break
        for c in cisla:
            nalez, duvod = vyber([a for a in adresy if a["cislo"] == c], obec, stred)
            domy[f"{obec} čp. {c}"] = nalez or dict(nenalezeno=duvod)
        uloz()   # po každé obci, ať přerušení nic neztratí
    for (obec, cislo), kdo in sorted(osoby.items()):
        d = domy.get(f"{obec} čp. {cislo}", {})
        poloha = d.get("adresa") or ("zadáno ručně" if "lat" in d else "BEZ POLOHY: " + d.get("nenalezeno", "nedohledáno"))
        print(f"{obec + ' čp. ' + str(cislo):34} {len(kdo):2} os.  {poloha}")
    if chyba:
        sys.exit(chyba)


if __name__ == "__main__":
    main()
