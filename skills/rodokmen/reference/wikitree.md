# WikiTree (volitelné)

Jen když o to uživatel sám požádá (má nebo chce mít předky na WikiTree.com). Bez toho skill s WikiTree nepracuje.
Údaje z WikiTree jsou cizí strom: stav `mh` a ověřují se v matrikách (`data.md`, `soukromi.md`).
WikiTree ID uživateli vždy piš jako odkaz na profil: `[Novak-1234](https://www.wikitree.com/wiki/Novak-1234)`; nástroje ho
tak vypisují. Holé ID jen v příkazech, datech a v textu ke vložení na WikiTree.

## Tři kroky
1. **ID z exportu.** Uživatel na WikiTree stáhne GEDCOM svých předků (přihlášený, sám) a uloží ho do `dokumenty/`.
   `python3 -I tools/wikitree_z_gedcomu.py dokumenty/<soubor>.ged --dry-run` ukáže, co by se doplnilo; bez `--dry-run`
   doplní `data/wikitree_ids.py` (jméno, příjmení, datum narození → WikiTree ID). Existující záznamy nemění, rozpor vypíše.
   Potenciálně žijící (narození po 1925 nebo neznámé, bez úmrtí) přeskočí; `--include-living` jen se souhlasem
   uživatele i těch, o koho jde.
2. **Kontrola proti WikiTree.** `python3 -I tools/wikitree_kontrola.py --wikitree-id Novak-1234 --generace 3`
   (nebo `--osoba "Jan Novák" --narozeni "14. 2. 1890" --misto "Hostivice"`) porovná předky s `data/osoby.py`
   (jméno + rok narození, data a místa) a v biografiích najde jména z `osoby.py` bez `[[odkazu]]`. Víc kandidátů
   vypíše a skončí – vyber s uživatelem a spusť znovu s `--wikitree-id`, nikdy nehádej. `--jen-vypis` jen předky,
   `--bez-bio` bez biografií (méně dotazů). Rozdíl je stopa k ověření v matrice, ne oprava sama.
3. **Návrh opravy.** Když matrika ukáže, že WikiTree má údaj jinak:
   `python3 -I tools/wikitree_navrh.py --wikitree-id Novak-1234 --pole datum_narozeni --stara "1890" --nova "14. 2. 1890" --zaznam <klíč>`
   (nebo `--zdroj "citace" --scan <odkaz>`) uloží `pracovni/wikitree/RRRR-MM-DD_<ID>_<pole>.md`: tabulka stará → nová
   hodnota, zdroj, text do okna Edit s `<ref>`, Change Summary a kontrolní seznam. Projdi ho s uživatelem; vloží a uloží ho on.

## Dva režimy
- **A – WikiTree je hlavní strom.** Uživatel strom vede na WikiTree a projekt je jeho pracovní kopie: kostru
  `osoby.py` dá jednorázově `ged_import.py` (`data.md`), ID krok 1, nálezy z matrik se vracejí na WikiTree jako návrhy (krok 3).
- **B – WikiTree jen pro kontrolu.** Hlavní jsou data projektu z matrik; krok 2 občas ukáže rozdíly a chybějící
  předky, které se ověří v matrice. Na WikiTree se nic vracet nemusí.

## Co nástroje nedělají
- Na WikiTree nic neupravují ani neposílají – poslední klik Save dělá vždy člověk.
- Nepřihlašují se a neznají hesla ani tokeny: jen veřejné API přes GET (`api.wikitree.com/api.php`), přes brzdu `slusne.py`.
- Nepřepisují `data/osoby.py`; doplňují jen `data/wikitree_ids.py`.
- Nezakládají profily žijících lidí a bez `--include-living` je ani nezapisují.
- Bez zdroje (citace matriky) návrh nevytvoří.

## Proč ne WikiTree MCP
MCP server pro WikiTree je jen obal nad stejným veřejným API a umí taky jen číst. Logika (párování, porovnání,
návrh) je tu v Pythonu deterministicky, má testy (`tests/wikitree/` v repozitáři skillu) a funguje i bez AI a bez MCP. Volej proto
nástroje výše, ne MCP.
