#!/usr/bin/env python3
"""Purpose: Porovná verzi spuštěného skillu, projektu a případně posledního vydání.
Scope: Projekt pouze čte. S --offline vynechá GitHub i jeho mezipaměť.
Usage: python3 -I <skill>/tools/verze.py [<složka projektu>] [--offline]
Used by: Claude Code a Codex při zahájení práce v rodokmenu.
Failure: Bez spojení porovná místní verze. Při více instalacích vyžádá spuštění z aktivního skillu.
Outputs: Stav na standardním výstupu a při úspěšném online dotazu mezipaměť.

GitHubu se ptá nejvýš jednou za 24 hodin (mezipaměť ~/.cache/rodokmen_verze.json, Windows %LOCALAPPDATA%),
bez sítě nebo při chybě se ho prostě nezeptá. Doporučení začíná „→“ a klíčovým slovem:
  NOVA_VERZE_SKILLU   na GitHubu je novější verze než nainstalovaný skill – ať uživatel aktualizuje skill
                      (projekt se pak aktualizuje z nového skillu, ne z GitHubu)
  AKTUALIZUJ_PROJEKT  nainstalovaný skill je novější než projekt – nabídni novy_projekt.py
  PROJEKT_NOVEJSI     projekt vznikl novějším skillem než ten nainstalovaný (stará kopie skillu) – projekt neměnit
  SKILL_NEZJISTEN     projektová kopie nenašla jednoznačnou instalaci
  AKTUALNI            vše sedí (bez odpovědi GitHubu jen projekt a skill, výpis to řekne)
Kopie v tools/ projektu najde nainstalovaný skill sama (registr pluginů Claude Code, ~/.claude/skills/rodokmen, Codex).
Kód je vždy 0 (kontrola nesmí zastavit práci).
"""
import argparse
import glob
import json
import os
import re
import sys
import time
import urllib.request

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = os.environ.get("RODOKMEN_VERZE_URL", "https://api.github.com/repos/sarsonj/rodokmen-skill/releases/latest")
CACHE = os.path.join(os.environ.get("RODOKMEN_CACHE") or os.environ.get("LOCALAPPDATA")
                     or os.path.join(os.path.expanduser("~"), ".cache"), "rodokmen_verze.json")
DEN = 24 * 3600


def cislo(v):
    """„v0.10.0“ → (0, 10, 0); nesrozumitelná verze → None."""
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", (v or "").strip())
    return tuple(int(x) for x in m.groups()) if m else None


def cti(cesta):
    try:
        with open(cesta, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return None


def github():
    """Nejnovější vydání na GitHubu (text verze) nebo None; nejvýš jeden dotaz za 24 hodin."""
    try:
        with open(CACHE, encoding="utf-8") as f:
            c = json.load(f)
        if time.time() - c.get("cas", 0) < DEN and cislo(c.get("verze")):
            return c["verze"]
    except (OSError, ValueError, AttributeError):
        pass
    try:
        req = urllib.request.Request(URL, headers={"User-Agent": "rodokmen-skill", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=8) as r:
            verze = json.load(r).get("tag_name", "").lstrip("v")
    except Exception:
        return None
    if not cislo(verze):
        return None
    try:
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        with open(CACHE, "w", encoding="utf-8") as f:
            json.dump({"cas": time.time(), "verze": verze}, f)
    except OSError:
        pass
    return verze


def nainstalovany(projekt_dir):
    """Z projektové kopie vyber jen jednoznačnou instalaci napříč aplikacemi."""
    cfg = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    projekt = os.path.realpath(projekt_dir) if projekt_dir else None
    try:
        with open(os.path.join(cfg, "plugins", "installed_plugins.json"), encoding="utf-8") as f:
            zaznamy = json.load(f).get("plugins", {}).get("rodokmen@rodokmen-skill", [])
    except (OSError, ValueError, AttributeError):
        zaznamy = []
    mistni, uzivatelske = {}, {}
    for z in zaznamy if isinstance(zaznamy, list) else []:
        if not isinstance(z, dict) or not z.get("installPath"):
            continue
        pp = z.get("projectPath")
        if pp and projekt and os.path.realpath(pp) == projekt:
            cil = mistni
        elif z.get("scope") == "user":
            cil = uzivatelske
        else:
            continue
        cesta = os.path.join(z["installPath"], "skills", "rodokmen")
        verze = cti(os.path.join(cesta, "VERZE")) or z.get("version")
        if cislo(verze):
            cil[cesta] = verze

    # Rozsah projektu má přednost jen uvnitř registru Claude. Cache Codexu může obsahovat i neaktivní vydání.
    nalez = mistni or uzivatelske
    ch = os.environ.get("CODEX_HOME") or os.path.join(os.path.expanduser("~"), ".codex")
    slozky = glob.glob(os.path.join(glob.escape(ch), "plugins", "cache", "rodokmen-skill", "rodokmen", "*", "skills", "rodokmen"))
    slozky.extend(os.path.join(root, "skills", "rodokmen") for root in (cfg, ch))
    for cesta in slozky + desktop():
        verze = cti(os.path.join(cesta, "VERZE"))
        if cislo(verze):
            nalez[cesta] = verze
    if len(nalez) != 1:
        return None, None
    cesta, verze = nalez.popitem()
    return verze, cesta


def je_codex(cesta):
    cfg = os.environ.get("CODEX_HOME") or os.path.join(os.path.expanduser("~"), ".codex")
    return os.path.realpath(cesta).startswith(os.path.realpath(cfg) + os.sep)


def desktop():
    """Najdi složky pluginu v aplikaci Claude desktop na Windows a macOS."""
    zaklady = [os.path.join(os.environ.get("LOCALAPPDATA", ""), "Claude-Data"),
               os.path.join(os.path.expanduser("~"), "Library", "Application Support", "Claude-Data")]
    nalez = []
    for z in zaklady:
        if not os.path.isdir(z):
            continue
        for vzor in ("*/rpm/plugin_*", "*/rpm/*/plugin_*", "*/rpm/*/*/plugin_*"):
            nalez.extend(glob.glob(os.path.join(glob.escape(z), vzor, "skills", "rodokmen")))
    return nalez


def main():
    """Porovnej místní verze a při povoleném připojení ověř i poslední vydání."""
    slozka = SKILL
    parser = argparse.ArgumentParser(allow_abbrev=False, exit_on_error=False, description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("projekt", nargs="?")
    parser.add_argument("--offline", action="store_true", help="porovnat jen místní verze")
    try:
        args, nezname = parser.parse_known_args()
    except argparse.ArgumentError as chyba:
        print(f"verze.py: {chyba}")
        return
    if nezname:
        parser.print_usage()
        return
    projekt_dir = args.projekt
    if projekt_dir and not os.path.isdir(projekt_dir):
        print(f"verze.py: „{projekt_dir}“ není složka projektu – zadej cestu ke složce projektu (nebo nic).")
        return
    skill = cti(os.path.join(SKILL, "VERZE"))
    if skill is None:   # spuštěno z kopie v tools/ projektu
        skill, nalezeny = nainstalovany(projekt_dir or SKILL)
        if nalezeny:
            slozka = nalezeny
    projekt = cti(os.path.join(projekt_dir, ".skill_verze")) if projekt_dir else None
    gh = None if args.offline else github()

    print(f"Skill (nainstalovaný): {skill}")
    if projekt_dir:
        print(f"Projekt: {projekt or 'bez .skill_verze (starší než 0.4)'}")
    proc = "neověřeno (--offline)" if args.offline else "nezjištěno (bez sítě nebo GitHub neodpověděl)"
    print(f"GitHub (nejnovější vydání): {gh or proc}")

    s, p, g = cislo(skill), cislo(projekt), cislo(gh)
    if g and s and g > s:
        if je_codex(slozka):
            jak = "v Codexu: `codex plugin marketplace upgrade rodokmen-skill`, pak restart Codexu"
            if os.sep + "plugins" + os.sep not in slozka:   # ruční kopie ~/.codex/skills/rodokmen
                jak = (f"v Codexu je ručně nakopírovaný ({slozka}): se souhlasem přesuň složku do zálohy mimo cesty skillů a nainstaluj plugin\n"
                       "  `codex plugin marketplace add sarsonj/rodokmen-skill` a `codex plugin add rodokmen@rodokmen-skill`, pak restart Codexu. Ověř jedinou funkční instalaci, při neúspěchu obnov zálohu.")
        elif os.sep + "plugins" + os.sep in slozka:   # nainstalovaný jako plugin (…/.claude/plugins/…)
            jak = ("jako plugin: `claude plugin marketplace update rodokmen-skill` a `claude plugin update\n"
                   "  rodokmen@rodokmen-skill`, pak restart Claude Code (natrvalo: v /plugin zapnout automatické aktualizace;\n"
                   "  když příkaz `claude` nejde spustit, stejné příkazy jdou v Claude Code přes /plugin)")
        else:                                       # nakopírovaný ručně (~/.claude/skills/rodokmen …)
            jak = (f"ručně nakopírovaný skill ({slozka}): stáhnout novou verzi z https://github.com/sarsonj/rodokmen-skill\n"
                   "  (Code → Download ZIP), složkou skills/rodokmen nahradit tu stávající a restartovat Claude")
        print(f"→ NOVA_VERZE_SKILLU: vyšla verze {gh}, nainstalovaný skill je {skill}. Řekni to uživateli jednou větou a poraď,\n"
              f"  jak skill aktualizovat – {jak}. Projekt aktualizuj až z nového skillu.")
    elif projekt_dir and p and s and p > s:
        print(f"→ PROJEKT_NOVEJSI: projekt je z verze {projekt}, nainstalovaný skill je starší ({skill}). Projekt neaktualizuj\n"
              "  (vrátil bys ho ke starší verzi); ať uživatel aktualizuje skill (viz README, část Aktualizace).")
    elif projekt_dir and s and (not p or s > p):
        print(f"→ AKTUALIZUJ_PROJEKT: skill {skill} je novější než projekt. Nabídni aktualizaci projektu:\n"
              f'  python3 -I "{os.path.join(slozka, "tools", "novy_projekt.py")}" "<složka projektu>"')
    elif not s:
        print("→ SKILL_NEZJISTEN: nelze jednoznačně určit instalaci, verzi skillu neporovnávám. Spusť kontrolu ze složky\n"
              '  skillu: python3 -I "SKILL_DIR/tools/verze.py" "<složka projektu>"' + (" --offline" if args.offline else ""))
    else:
        print("→ AKTUALNI" + ("" if g else " (jen místně, novější vydání neověřeno)"))


if __name__ == "__main__":
    main()
