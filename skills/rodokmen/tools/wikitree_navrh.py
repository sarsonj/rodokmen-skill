#!/usr/bin/env python3
"""Návrh opravy profilu na WikiTree z nálezu v matrice – jen soubor k ručnímu vložení (volitelné).

Použití (z kořene projektu):
  wikitree_navrh.py --wikitree-id Novak-1234 --pole datum_narozeni --stara "1890" --nova "14. 2. 1890"
                    (--zaznam <klíč ze zaznamy.json> | --zdroj "citace") [--scan <odkaz nebo soubor>] [--osoba "Jan Novák"]
        -> pracovni/wikitree/RRRR-MM-DD_<WikiTreeID>_<pole>.md: tabulka stará -> nová hodnota, zdroj a sken, text
           do okna Edit na WikiTree s citací <ref>, Change Summary a kontrolní seznam.
  --zaznam    zdroj a sken vezme ze zápisu v data/zaznamy.json (archiv a svazek z data/svazky.json)
  --pole      datum_narozeni, misto_narozeni, datum_umrti, misto_umrti, datum_svatby, jmeno, prijmeni,
              otec, matka, manzelka, manzel, bio, poznamka

Bez zdroje (aspoň 10 znaků), s neplatným WikiTree ID nebo se stejnou starou a novou hodnotou návrh nevytvoří (kód 1).
Na WikiTree nic neposílá: návrh vloží a uloží (Save) vždy člověk. Postup: reference/wikitree.md.
"""
import datetime, json, os, re, sys
from dataclasses import dataclass
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wikitree_z_gedcomu import je_wikitree_id, normalize_date, odkaz  # noqa: E402

VYSTUP = os.path.join("pracovni", "wikitree")
MESICE = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
# pole -> (popis česky, kam na WikiTree, anglický název do Change Summary)
POLE = {
    "datum_narozeni": ("datum narození", "Edit → Birth Date", "birth date"),
    "misto_narozeni": ("místo narození", "Edit → Birth Location", "birth place"),
    "datum_umrti": ("datum úmrtí", "Edit → Death Date", "death date"),
    "misto_umrti": ("místo úmrtí", "Edit → Death Location", "death place"),
    "datum_svatby": ("datum sňatku", "Edit Family → manžel(ka) → Marriage Date", "marriage date"),
    "jmeno": ("jméno", "Edit → Proper First Name", "first name"),
    "prijmeni": ("příjmení", "Edit → Last Name at Birth", "last name at birth"),
    "otec": ("otec", "Edit Family → Father (existující profil podle WikiTree ID)", "father"),
    "matka": ("matka", "Edit Family → Mother (existující profil podle WikiTree ID)", "mother"),
    "manzelka": ("manželka", "Edit Family → Spouse (existující profil podle WikiTree ID)", "spouse"),
    "manzel": ("manžel", "Edit Family → Spouse (existující profil podle WikiTree ID)", "spouse"),
    "bio": ("biografie", "Edit → Biography (text vložit na vhodné místo)", "biography"),
    "poznamka": ("poznámka", "Edit → Biography (Research Notes)", "research note"),
}
DATUMY = ("datum_narozeni", "datum_umrti", "datum_svatby")


# upřesnění data -> stav data na WikiTree
STAVY = {"about": r"asi|kolem|okolo|cca|přibližně|zhruba|abt|about|est", "before": r"před|do|bef|before",
         "after": r"po|aft|after"}
DATUM_RE = re.compile(r"(\d{1,2}\.\s*\d{1,2}\.\s*\d{4}|\d{4}-\d{2}-\d{2}|(?:\d{1,2}\s+)?[A-Za-z]{3,9}\.?\s+\d{4}|\d{4})"
                      r"\s*(?=$|[(,;])")


def rozloz_datum(s):
    """„asi 1820 (20 let při sňatku 22. 2. 1841)“ -> ("about", "1820"); „14. 2. 1890, Hostivice“ -> ("", "14 Feb 1890").

    Bere jen datum na začátku, poznámku za závorkou, čárkou nebo středníkem ne. Nečitelné datum -> None."""
    s, stav = (s or "").strip(), ""
    for nazev, vzor in STAVY.items():
        m = re.match(rf"(?:{vzor})\b\.?\s*", s, re.I)
        if m:
            s, stav = s[m.end():], nazev
            break
    m = DATUM_RE.match(s)
    d = normalize_date(m.group(1)) if m else ""
    casti = [int(c) for c in d.split("-")] if d else []
    try:
        datetime.date(*(casti + [1, 1])[:3])
    except (TypeError, ValueError):
        return None
    if len(casti) == 1 and re.search(r"[A-Za-z]", m.group(1)):   # „Foo 1820“: neznámý měsíc
        return None
    slova = ([str(casti[2])] if len(casti) == 3 else []) + ([MESICE[casti[1] - 1]] if len(casti) > 1 else [])
    return stav, " ".join(slova + [str(casti[0])])


def datum_wikitree(s):
    """„14. 2. 1890“ -> „14 Feb 1890“, „asi 1820 (…)“ -> „about 1820“; nečitelné datum vrátí beze změny."""
    d = rozloz_datum(s)
    return " ".join(c for c in d if c) if d else (s or "").strip()


@dataclass
class Proposal:
    wikitree_id: str
    pole: str
    stara: str
    nova: str
    zdroj: str
    scan: str = ""
    osoba: str = ""
    datum: str = ""

    def validate(self):
        """Chyby návrhu -> ValueError se všemi důvody; platný návrh vrátí True."""
        chyby = []
        if len((self.zdroj or "").strip()) < 10:
            chyby.append("chybí zdroj (citace aspoň 10 znaků) – bez zdroje návrh nevzniká")
        if not je_wikitree_id(self.wikitree_id or ""):
            chyby.append(f"neplatné WikiTree ID {self.wikitree_id!r} (tvar Prijmeni-1234)")
        if self.pole not in POLE:
            chyby.append(f"neznámé pole {self.pole!r} (povolená: {', '.join(POLE)})")
        if not (self.nova or "").strip():
            chyby.append("chybí nová hodnota")
        elif self.pole in DATUMY and not rozloz_datum(self.nova):
            chyby.append(f"nové datum {self.nova!r} nejde přečíst – začněte datem (14. 2. 1890, 1890, asi 1890), "
                         "poznámku dejte až za něj do závorky")
        elif " ".join((self.stara or "").split()).casefold() == " ".join(self.nova.split()).casefold():
            chyby.append("stará a nová hodnota jsou stejné – není co opravit")
        if self.pole in ("otec", "matka", "manzelka", "manzel") and self.nova and not je_wikitree_id(self.nova):
            chyby.append("u vztahu zadejte jako novou hodnotu WikiTree ID existujícího profilu (Prijmeni-1234)")
        if chyby:
            raise ValueError("; ".join(chyby))
        return True

    def hodnota_do_okna(self):
        """Přesně to, co patří do políčka; stav data (about/before/after) se na WikiTree volí zvlášť."""
        return rozloz_datum(self.nova)[1] if self.pole in DATUMY else self.nova.strip()

    def citace(self):
        scan = f" {self.scan.strip()}" if self.scan.strip() and self.scan.strip() not in self.zdroj else ""
        return f"<ref>{self.zdroj.strip()}{scan}</ref>"

    def change_summary(self):
        popis = POLE[self.pole][2]
        if self.pole in ("bio", "poznamka"):
            return f"Added {popis} text with source citation (parish register)"
        stara, nova = self.stara.strip(), self.nova.strip()
        if self.pole in DATUMY:
            stara, nova = datum_wikitree(stara), datum_wikitree(nova)
        stara = f" from {stara}" if stara and not stara.startswith("(") else ""   # „(prázdné)“ není hodnota
        return f"Corrected {popis}{stara} to {nova} per parish register; source cited"

    def text_do_okna(self):
        if self.pole in ("bio", "poznamka"):
            return f"{self.nova.strip()}{self.citace()}"
        stav = rozloz_datum(self.nova)[0] if self.pole in DATUMY else ""
        stav = f"\nStav data (volba u políčka): {stav}" if stav else ""
        return (f"{POLE[self.pole][1]}: {self.hodnota_do_okna()}{stav}\n\n"
                f"Do biografie (sekce Sources, nebo hned za větu o této události):\n{self.citace()}")

    def markdown(self):
        popis, kam, _ = POLE[self.pole]
        kdo = f"{self.osoba} ({self.wikitree_id})" if self.osoba else self.wikitree_id
        return "\n".join([
            f"# Návrh opravy WikiTree: {kdo} – {popis}",
            "",
            f"Profil: {odkaz(self.wikitree_id)}  ",
            f"Připraveno: {self.datum}. Nic se neodeslalo – vložení a Save dělá člověk.",
            "",
            "| pole | stará hodnota (WikiTree) | nová hodnota (matrika) |",
            "|---|---|---|",
            f"| {popis} | {odkaz(self.stara.strip()) if self.stara.strip() else '–'} | {odkaz(self.nova.strip())} |",
            "",
            f"**Zdroj:** {self.zdroj.strip()}  ",
            f"**Sken:** {self.scan.strip() or '–'}",
            "",
            f"## Text do okna Edit ({kam})",
            "",
            "```",
            self.text_do_okna(),
            "```",
            "",
            "## Change Summary",
            "",
            "```",
            self.change_summary(),
            "```",
            "",
            "## Než kliknete Save",
            "",
            "- [ ] Zápis na skenu jsem viděl(a) sám/sama a nová hodnota mu odpovídá.",
            "- [ ] Profil na WikiTree je opravdu tato osoba (jméno, rodiče, místo, roky).",
            "- [ ] Osoba nežije (u žijící jen s jejím souhlasem).",
            "- [ ] Do okna vloženo, citace <ref> je u údaje, Change Summary vyplněn.",
            "- [ ] Profil spravuje někdo jiný? Raději mu napište komentář nebo zprávu s tímto návrhem.",
            "- [ ] Save klikám já.",
            "",
        ])


def zdroj_ze_zaznamu(klic):
    """(zdroj, sken) ze zápisu v data/zaznamy.json a svazku v data/svazky.json."""
    with open(os.path.join("data", "zaznamy.json"), encoding="utf-8-sig") as f:
        zaznamy = {z.get("klic"): z for z in json.load(f)}
    if klic not in zaznamy:
        raise ValueError(f"zápis {klic!r} není v data/zaznamy.json")
    z = zaznamy[klic]
    svazky = {}
    if os.path.exists(os.path.join("data", "svazky.json")):
        with open(os.path.join("data", "svazky.json"), encoding="utf-8-sig") as f:
            svazky = json.load(f)
    s = svazky.get(z.get("svazek"), {})
    casti = [s.get("archiv"), s.get("svazek") or z.get("svazek"), f"snímek {z['snimek']}" if z.get("snimek") else "",
             z.get("nazev"), z.get("datum")]
    return ", ".join(c for c in casti if c), z.get("odkaz") or s.get("url") or ""


def _arg(argv, nazev):
    if nazev in argv:
        i = argv.index(nazev)
        if i + 1 < len(argv):
            return argv[i + 1]
        sys.exit(f"CHYBA: {nazev} potřebuje hodnotu")
    return ""


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 1
    zdroj, scan = _arg(argv, "--zdroj"), _arg(argv, "--scan")
    try:
        if _arg(argv, "--zaznam"):
            z, s = zdroj_ze_zaznamu(_arg(argv, "--zaznam"))
            zdroj, scan = zdroj or z, scan or s
        dnes = datetime.date.today().isoformat()
        n = Proposal(_arg(argv, "--wikitree-id"), _arg(argv, "--pole"), _arg(argv, "--stara"), _arg(argv, "--nova"),
                     zdroj, scan, _arg(argv, "--osoba"), dnes)
        n.validate()
    except (ValueError, OSError) as e:
        print(f"CHYBA: návrh nevznikl – {e}", file=sys.stderr)
        return 1
    os.makedirs(VYSTUP, exist_ok=True)
    zaklad = os.path.join(VYSTUP, f"{dnes}_{n.wikitree_id}_{n.pole}")
    cesta, i = zaklad + ".md", 2
    while os.path.exists(cesta):   # starší návrh nepřepisovat
        cesta, i = f"{zaklad}_{i}.md", i + 1
    with open(cesta, "w", encoding="utf-8", newline="\n") as f:
        f.write(n.markdown())
    print(f"Návrh: {cesta} – projděte ho s uživatelem; na WikiTree ho vkládá a ukládá on sám.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
