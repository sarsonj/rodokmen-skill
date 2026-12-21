#!/usr/bin/env python3
"""Kramerius NKP full-text search (API v5). Usage: kramerius.py 'SOLR_QUERY' [rows] [--verejna]
e.g. kramerius.py 'text_ocr:"Jan Novák" AND datum_begin:[1860 TO 1920]'
Ukáže i neveřejná díla a označí je NEVEŘEJNÉ: úryvek je cenná stopa, ale celý text strany server nevydá (HTTP 403) –
uživatel ho otevře v knihovně nebo se čtenářským účtem. --verejna: jen veřejná díla."""
import sys,json,urllib.request,urllib.parse
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import slusne  # noqa: E402 – brzda proti zablokování archivem (společný limit dotazů, tools/slusne.py)
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
if len(sys.argv)<2 or sys.argv[1] in ('-h','--help'): sys.exit(__doc__)
q=sys.argv[1]; args=sys.argv[2:]; verejna='--verejna' in args; rows=next((a for a in args if a.isdigit()),'30')
if [a for a in args if a!='--verejna' and not a.isdigit()]: sys.exit(__doc__)   # překlep ve volbě nesmí tiše hledat jinak
p={'q':'('+q+') AND fedora.model:page'+(' AND dostupnost:public' if verejna else ''),'fl':'PID,root_title,root_pid,datum_str,details,dostupnost','rows':rows,'wt':'json','hl':'true','hl.fl':'text_ocr','hl.fragsize':'250'}
u='https://kramerius5.nkp.cz/search/api/v5.0/search?'+urllib.parse.urlencode(p)
d=json.load(urllib.request.urlopen(u,timeout=90))
print('found',d['response']['numFound'])
hl=d.get('highlighting',{})
for x in d['response']['docs']:
    h=' | '.join(hl.get(x['PID'],{}).get('text_ocr',[]))[:400].replace('\n',' ')
    print('-',x.get('datum_str'),'|',str(x.get('root_title'))[:60],'|',x.get('details'),'|',x['PID'],'|',x.get('dostupnost') if x.get('dostupnost')=='public' else f"NEVEŘEJNÉ ({x.get('dostupnost')})")
    if h: print('   ',h)
