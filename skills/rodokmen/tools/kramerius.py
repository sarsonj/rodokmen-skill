#!/usr/bin/env python3
"""Kramerius NKP full-text search (API v5). Usage: kramerius.py 'SOLR_QUERY' [rows] [--vse]
e.g. kramerius.py 'text_ocr:"Jan Novák" AND datum_begin:[1860 TO 1920]'
Hledá jen veřejná díla (dostupnost:public) – text neveřejných stran server nevydá (HTTP 403, jde jen číst v knihovně
nebo se čtenářským účtem). Kolik neveřejných nálezů se skrylo, program vypíše. --vse: ukáže i neveřejná (sloupec dostupnost)."""
import sys,json,urllib.request,urllib.parse
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import slusne  # noqa: E402 – brzda proti zablokování archivem (společný limit dotazů, tools/slusne.py)
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
if len(sys.argv)<2 or sys.argv[1] in ('-h','--help'): sys.exit(__doc__)
q=sys.argv[1]; args=sys.argv[2:]; vse='--vse' in args; rows=next((a for a in args if a.isdigit()),'30')
if [a for a in args if a!='--vse' and not a.isdigit()]: sys.exit(__doc__)   # překlep ve volbě nesmí tiše hledat jinak
def hledej(rows,verejne):
    p={'q':'('+q+') AND fedora.model:page'+(' AND dostupnost:public' if verejne else ''),'fl':'PID,root_title,root_pid,datum_str,details,dostupnost','rows':rows,'wt':'json','hl':'true','hl.fl':'text_ocr','hl.fragsize':'250'}
    return json.load(urllib.request.urlopen('https://kramerius5.nkp.cz/search/api/v5.0/search?'+urllib.parse.urlencode(p),timeout=90))
d=hledej(rows,not vse)
print('found',d['response']['numFound'])
if not vse:   # skrytá neveřejná díla se nesmí ztratit bez zmínky
    skryto=hledej('0',False)['response']['numFound']-d['response']['numFound']
    if skryto>0: print(f'skryto {skryto} neveřejných nálezů (jdou číst jen v knihovně) – ukáže je --vse')
hl=d.get('highlighting',{})
for x in d['response']['docs']:
    h=' | '.join(hl.get(x['PID'],{}).get('text_ocr',[]))[:400].replace('\n',' ')
    print('-',x.get('datum_str'),'|',str(x.get('root_title'))[:60],'|',x.get('details'),'|',x['PID'],'|',x.get('dostupnost'))
    if h: print('   ',h)
