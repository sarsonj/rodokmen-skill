"""Spustí všechny testy v tests/*/test_*.py, každý tak, jak je napsáno v jeho úvodním popisu (řádek „python3 -I …“).

Z kořene repozitáře:  python3 -I tests/spust_vse.py [vzor]
Volitelný vzor (podřetězec cesty) vybere jen některé testy, např. „web“.
Vrací 0, jen když prošly všechny. Do sítě netestuje nic, testy si pro ni staví lokální server.
"""
import glob, os, re, shlex, subprocess, sys, time

KOREN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(KOREN)
VZOR = sys.argv[1] if len(sys.argv) > 1 else ""
LIMIT = 300          # s na jeden test
RADEK = re.compile(r"python3 -I (\S.*?)\s*$")


def prikaz(soubor):
    """Argumenty pro python3 -I podle prvního řádku „python3 -I …“ v úvodu souboru; jinak jen samotný test."""
    with open(soubor, encoding="utf-8") as f:
        for _, r in zip(range(20), f):
            m = RADEK.search(r)
            if m and "tests/" in m.group(1):
                return shlex.split(m.group(1))
    return [soubor]


testy = sorted(t for t in glob.glob("tests/*/test_*.py") if VZOR in t)
if not testy:
    sys.exit(f"Žádný test neodpovídá vzoru „{VZOR}“.")
spatne = []
for t in testy:
    arg = prikaz(t)
    zacatek = time.time()
    try:
        p = subprocess.run([sys.executable, "-I", "-X", "utf8"] + arg, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=LIMIT)
        ok, vystup = p.returncode == 0, p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        ok, vystup = False, f"Překročen limit {LIMIT} s."
    print(f"{'OK   ' if ok else 'CHYBA'} {time.time() - zacatek:5.1f} s  {t}", flush=True)
    if not ok:
        spatne.append(t)
        print("\n".join("      " + r for r in vystup.strip().splitlines()[-25:]), flush=True)
print(f"\n{len(testy) - len(spatne)}/{len(testy)} testů prošlo.")
if spatne:
    print("Selhaly:", *spatne, sep="\n  ")
sys.exit(1 if spatne else 0)
