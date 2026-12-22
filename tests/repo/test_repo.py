"""Kontrola celistvosti repozitáře: číslo verze na všech místech, platné JSON manifesty a hlavička SKILL.md.

Z kořene repozitáře:
  python3 -I tests/repo/test_repo.py
"""
import json, os, re, sys

KOREN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
vysledky = []


def cti(*cesta):
    with open(os.path.join(KOREN, *cesta), encoding="utf-8") as f:
        return f.read()


def check(nazev, ok, detail=""):
    vysledky.append(bool(ok))
    print(f"[{'OK ' if ok else 'CHYBA'}] {nazev}{'' if ok else '  ' + str(detail)[:700]}", flush=True)


plugin = json.loads(cti(".claude-plugin", "plugin.json"))
market = json.loads(cti(".claude-plugin", "marketplace.json"))
verze = plugin.get("version", "")
check("plugin.json má verzi X.Y.Z", re.fullmatch(r"\d+\.\d+\.\d+", verze), verze)
check("marketplace.json odkazuje na plugin rodokmen",
      any(p.get("name") == plugin.get("name") for p in market.get("plugins", [])), market)

soubor_verze = cti("skills", "rodokmen", "VERZE").strip()
check("VERZE souhlasí s plugin.json", soubor_verze == verze, f"{soubor_verze} != {verze}")

readme = cti("README.md")
m = re.search(r"Aktuální verze: (\d+\.\d+\.\d+) \(vydána (\d+\. ?\d+\. ?\d{4})\)", readme)
check("README nahoře: „Aktuální verze: X.Y.Z (vydána D. M. RRRR)“", m)
n = re.search(r"Stav k (\d+\. ?\d+\. ?\d{4}) \(verze (\d+\.\d+\.\d+)\)", readme)
check("README v požadavcích: „Stav k D. M. RRRR (verze X.Y.Z)“", n)
check("README nahoře má stejnou verzi", m and m.group(1) == verze, m and m.group(1))
check("README v požadavcích má stejnou verzi", n and n.group(2) == verze, n and n.group(2))
check("README: obě data vydání jsou stejná", m and n and m.group(2) == n.group(1), (m and m.group(2), n and n.group(1)))

nadpis = re.search(r"^## (\d+\.\d+\.\d+) – (\d+\. ?\d+\. ?\d{4})\s*$", cti("CHANGELOG.md"), re.M)
check("CHANGELOG: nejnovější sekce má verzi z plugin.json", nadpis and nadpis.group(1) == verze, nadpis and nadpis.group(1))
check("CHANGELOG: datum nejnovější sekce je datum vydání v README", nadpis and m and nadpis.group(2) == m.group(2),
      (nadpis and nadpis.group(2), m and m.group(2)))

skill = cti("skills", "rodokmen", "SKILL.md")
hlavicka = re.match(r"---\n(.*?)\n---\n", skill, re.S)
check("SKILL.md začíná hlavičkou ---", hlavicka)
if hlavicka:
    check("SKILL.md hlavička: name: rodokmen", re.search(r"^name: rodokmen\s*$", hlavicka.group(1), re.M))
    check("SKILL.md hlavička: neprázdný description", re.search(r"^description: \S", hlavicka.group(1), re.M))

odkazy = set(re.findall(r"reference/([\w.-]+\.md)", skill))
chybi = sorted(o for o in odkazy if not os.path.isfile(os.path.join(KOREN, "skills", "rodokmen", "reference", o)))
check("SKILL.md odkazuje jen na existující reference/*.md", not chybi, chybi)

for jmeno in ("package.json", "package-lock.json"):
    try:
        json.loads(cti("skills", "rodokmen", "template", "web", jmeno))
        ok = True
    except ValueError as e:
        ok = False
    check(f"template/web/{jmeno} je platný JSON", ok)

sys.exit(0 if all(vysledky) else 1)
