#!/usr/bin/env python3
"""Vyprávění u osob (data/vypraveni.md): krátký čtivý text nahoře na stránce osoby. Načtení, kontrola, seznam chybějících.

Formát (číslo osoby z data/osoby.py; jméno hlídá, že po přečíslování nepatří text někomu jinému):

    ## 16 | Václav Novák
    Václav se vyučil kovářem u otce a …

    Druhý odstavec. Odkaz na osobu: [Jan Novák](/osoba/jan-novak-1890/).

Jak psát: reference/pribehy.md → Vyprávění u osob.

Použití:
  python3 -I tools/vypraveni.py kontrola             chyby a upozornění
  python3 -I tools/vypraveni.py chybi                předci bez vyprávění
  python3 -I tools/vypraveni.py podklady 16 [17 …]   fakta a poznámky osob, ze kterých se píše (i „16-31“)
"""
import os, re, sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("RODOKMEN_PROJEKT") or os.path.dirname(TOOLS)
DATA = os.path.join(ROOT, "data")
MAX_ZNAKU = 1200   # delší text už není „krátké vyprávění“; patří do zajímavostí nebo příběhu rodu
MESICE = "ledna|února|března|dubna|května|června|července|srpna|září|října|listopadu|prosince"
PRESNE = re.compile(r"\b\d{1,2}\.\s*(?:\d{1,2}\.|(?:%s)\b)" % MESICE)
ROK = re.compile(r"\b(1[3-9]\d\d|20\d\d)\b")
BEZ_JMENA = re.compile(r"neuveden|neznám|^\?|^N\. ?N\.?", re.I)


def nacti(text):
    """(seznam (číslo, jméno, text), chyby formátu). Poznámky <!-- … --> se vynechají."""
    text = re.sub(r"<!--.*?-->", "", text.replace("\r\n", "\n"), flags=re.S)
    out, chyby = [], []
    for cast in re.split(r"(?m)^## ", text)[1:]:
        hlava, _, telo = cast.partition("\n")
        m = re.fullmatch(r"(\d+)\s*\|\s*(.+?)\s*", hlava)
        if m:
            out.append((int(m.group(1)), m.group(2), telo.strip()))
        else:
            chyby.append(f"vyprávění: nadpis „## {hlava.strip()}“ nemá tvar „## číslo | Jméno“")
    return out, chyby


def je_zijici(p):
    return bool(p.get("living")) or "Žijící" in (p.get("note") or "")


def bez_osoby(p):
    """Zástupný záznam (otec neuveden…) – vyprávění nemá."""
    return not (p.get("n") or "").strip() or bool(BEZ_JMENA.search(p["n"]))


def _roky(p):
    return set(ROK.findall(" ".join([str(p.get("y", ""))] + [f for f in p.get("f", []) if isinstance(f, str)] + [p.get("note") or ""])))


def pro_web(text, P, same=None):
    """{číslo osoby: text} jen pro osoby, u kterých sedí jméno a nežijí; druhá hodnota = hlášky, co se vynechalo."""
    same, out, hlasky = same or {}, {}, []
    sekce, chyby = nacti(text)
    for k, jmeno, telo in sekce:
        k = same.get(k, k)
        p = P.get(k)
        if not p or p.get("n") != jmeno:
            hlasky.append(f"vyprávění „{k} | {jmeno}“ nepatří k žádné osobě ({'osoba ' + str(k) + ' je ' + p['n'] if p else 'číslo v osoby.py není'}), na web nejde")
        elif telo and not je_zijici(p) and k not in out:
            out[k] = telo
    return out, chyby + hlasky


def chybejici(P, same, sekce):
    maji = {(same or {}).get(k, k) for k, _, telo in sekce if telo}
    return [k for k in sorted(k for k in P if isinstance(k, int))
            if k not in (same or {}) and k not in maji and not je_zijici(P[k]) and not bez_osoby(P[k])]


def kontrola(P, same, text):
    """(chyby, upozornění)."""
    same = same or {}
    sekce, err = nacti(text)
    warn, videne = [], set()
    for k, jmeno, telo in sekce:
        k = same.get(k, k)
        p = P.get(k)
        if not p:
            err.append(f"vyprávění {k} ({jmeno}): osoba s tímto číslem v osoby.py není – po přečíslování oprav číslo")
            continue
        if p.get("n") != jmeno:
            err.append(f"vyprávění {k}: nadpis říká „{jmeno}“, osoba {k} je „{p.get('n')}“ – oprav číslo nebo jméno")
            continue
        if k in videne:
            err.append(f"vyprávění {k} ({jmeno}) je v souboru dvakrát")
        videne.add(k)
        if je_zijici(p):
            warn.append(f"vyprávění {k} ({jmeno}): žijící osoba – na web nejde, text smaž")
        if not telo:
            warn.append(f"vyprávění {k} ({jmeno}) je prázdné")
        if len(telo) > MAX_ZNAKU:
            warn.append(f"vyprávění {k} ({jmeno}) má {len(telo)} znaků – zkrať ho (nejvýš {MAX_ZNAKU})")
        if PRESNE.search(telo):
            warn.append(f"vyprávění {k} ({jmeno}): přesné datum „{PRESNE.search(telo).group(0)}“ patří do faktů, ve vyprávění stačí roční doba a rok")
        blizci = [k, k ^ 1, k // 2, 2 * k, 2 * k + 1, 4 * k, 4 * k + 1, 4 * k + 2, 4 * k + 3, k // 4]   # partner, dítě, rodiče, prarodiče, vnuk
        zname = set().union(*(_roky(P[x]) for x in blizci if x in P))
        cizi = sorted(set(ROK.findall(telo)) - zname)
        if cizi:
            warn.append(f"vyprávění {k} ({jmeno}): rok {', '.join(cizi)} není ve faktech osoby ani nejbližších – ověř ho")
    ch = chybejici(P, same, sekce)
    if ch:
        warn.append(f"vyprávění chybí u {len(ch)} předků (python3 -I tools/vypraveni.py chybi; pravidla reference/pribehy.md)")
    return err, warn


def _nacti_projekt():
    ns = {}
    exec(open(os.path.join(DATA, "osoby.py"), encoding="utf-8-sig").read(), ns)
    cesta = os.path.join(DATA, "vypraveni.md")
    text = open(cesta, encoding="utf-8-sig").read() if os.path.exists(cesta) else ""
    return ns.get("P", {}), ns.get("SAME", {}), ns.get("SIDE", []), text


def main(argv):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    if not argv or argv[0] not in ("kontrola", "chybi", "podklady"):
        print(__doc__.strip())
        return 0 if not argv or argv[0] in ("-h", "--help") else 2
    P, same, side, text = _nacti_projekt()
    if argv[0] == "kontrola":
        err, warn = kontrola(P, same, text)
        for e in err:
            print("CHYBA:", e)
        for w in warn:
            print("upozornění:", w)
        if not err and not warn:
            print("Vyprávění v pořádku.")
        return 1 if err else 0
    if argv[0] == "chybi":
        for k in chybejici(P, same, nacti(text)[0]):
            print(f"{k} | {P[k]['n']}  ({P[k].get('y', '')})")
        return 0
    cisla = []
    for a in argv[1:]:
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", a)
        if not m:
            print(f"„{a}“ není číslo osoby ani rozsah")
            return 2
        cisla += [k for k in sorted(k for k in P if isinstance(k, int)) if int(m.group(1)) <= k <= int(m.group(2) or m.group(1))]
    for k in cisla:
        if k in same or je_zijici(P[k]) or bez_osoby(P[k]):
            continue
        p = P[k]
        print(f"## {k} | {p['n']}\n({p.get('y', '')}; stav {p.get('st', '')}; dítě v linii: {P.get(k // 2, {}).get('n', '–')})")
        for f in p.get("f", []):
            print("-", f)
        if p.get("note"):
            print("poznámka:", p["note"])
        for s in side:
            if s.get("k") == k:
                print("příbuzný:", s.get("n"), "–", s.get("t", ""))
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
