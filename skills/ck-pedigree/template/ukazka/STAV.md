# Stav rodokmeňa a pravidlá práce

Tento súbor je vstupný bod. Po každom reštarte (nová konverzácia, skrátený kontext) ho Claude číta ako prvý,
potom koniec `research_log.md` a sekciu „Rozpracované“.

## Pre koho
- Východisková osoba: (doplniť – meno, rok a miesto narodenia)
- Kto s Claudom pracuje a ako chce komunikovať: (doplniť)

## Kde čo je
| Súbor | Obsah |
|---|---|
| `data/osoby.py` | Priami predkovia podľa Kekulého čísla + rody, boční príbuzní, otvorené otázky, hypotézy. |
| `data/zaznamy.json` | Každý použitý zápis z matriky (kľúč = názov obrázka). |
| `data/svazky.json` | Matričné zväzky (archív, signatúra, odkaz). |
| `data/prepisy.json` | Prepis originálu a preklad každého zápisu (pole `cs`; nové po slovensky, staršie môžu byť po česky). |
| `data/zvyrazneni.json` | Rámčeky – ktoré miesto výrezu čítame. |
| `data/research_log.md` | Denník VŠETKÝCH hľadaní, aj neúspešných. |
| `data/udaje_od_rodiny.md` | Čo povedala rodina, rodinné dokumenty. |
| `data/zajimavosti.md`, `data/pribeh.md` | Texty na web. |
| `data/archivni_dotazy.md` | Čo by sa dalo zistiť len v archíve. |
| `data/plan.md` | Jediný plán odložených a navrhnutých úloh (ck-pedigree). |
| `data/rozsahy.jsonl`, `data/kandidati.md`, `data/farnosti.json` | Prečítané rozsahy, karty sporných totožností, historické farnosti (`reference/metodika.md` → Evidencia pátrania). |
| `data/digiarchiv_na_stiahnutie.md`, `data/digiarchiv_stiahnute.md` | SOA Třeboň: snímky, ktoré stiahne používateľ, a denník stiahnutí (`tools/trebon_rucne.py`). |
| `data/STAV_archiv.md` | Staršie záznamy „Rozpracované“ (tu nechať len posledné). |
| `data/mista.json`, `data/dokumenty.json`, `data/web.json` | Mapa, rodinné fotky a dokumenty, nastavenie webu. |
| `vyrezy/`, `zdroje/` | Výrezy zápisov pre web (1800 px) a v plnom rozlíšení. |
| `dokumenty/` | Rodinné dokumenty a fotky od používateľa (originály). |
| `pracovni/` | Pracovné súbory (stiahnuté stránky, kontrolné obrázky) – nejdú na web. |
| `web/` | Rodinný web. `cd web && npm run nahled` (dáta + zostavenie + náhľad); po zmene dát stačí `npm run data && npm run build`. |

## Pravidlá
Jediné miesto **trvalých pokynov používateľa** (ck-pedigree): nový alebo zmenený pokyn sem s dátumom a jeho
slovami; pamäť Claude Code ich neopakuje, len odkazuje sem. Otvorené úlohy sú v `data/plan.md`.

1. Kým niečo ohlásim ako nové, prehľadám dáta (`python3 -I tools/hladaj.py "<meno> <priezvisko>"` – osoby, zápisy, denník).
2. Údaj je „doložený“ (doc) len vtedy, keď som ho prečítal priamo na snímke. Čítanie od pomocníkov overím sám.
3. Každé hľadanie (aj neúspešné) zapíšem do `research_log.md`.
4. Neisté čítania označím (?) – nič si nedomýšľam.
5. Ku každému novému zápisu: výrez (`tools/vyrez.py`), rámček (`tools/ramecek.py`) a prepis s prekladom.
   Výnimka: SOA Třeboň – snímky neukladám; zápis je bez výrezu a rámčeka, kým snímku nestiahne používateľ
   (zoznam `tools/trebon_rucne.py pridaj`).
6. Po zmene dát spustím `python3 -I tools/kontrola.py`.

## Rozpracované (priebežne aktualizovať)
Len posledné kroky (3–5 záznamov, najnovší hore); staršie presuň do `data/STAV_archiv.md`.
- (zatiaľ nič)
