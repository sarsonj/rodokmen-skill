// Snímkovač – zápis ZIPů z eBadatelny do počítadla (viz zip_pocitadlo.js). Jen zapisuje časy, stahování neřídí.

// Změny jdou po jedné, ať se dva zápisy nepřepíšou
let zipRada = Promise.resolve();
function zipUprav(zmen) {
  const p = zipRada.then(async () => {
    const d = await chrome.storage.local.get('zip_log'), ted = Date.now(), pred = JSON.stringify(d.zip_log);   // otisk před změnou – záznamy se mění na místě
    const log = (d.zip_log || []).filter(z => ted - z.cas < 2 * ZIP_OKNO);
    await zmen(log, ted);
    if (JSON.stringify(log) !== pred) await chrome.storage.local.set({ zip_log: log });
    return log;
  });
  zipRada = p.catch(() => {});
  return p;
}
const zipKlic = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6);

// Srovná záznamy se seznamem stahování (prohlížeč se mohl mezitím zavřít)
async function zipSrovnej(log, ted) {
  for (const z of log) {
    if (z.stav === 'klik' && ted - z.cas > ZIP_CEKA) z.stav = 'nezacalo';
    if (z.stav !== 'bezi') continue;
    let d = null;
    try { [d] = await chrome.downloads.search({ id: z.dlId }); } catch (e) { continue; }
    if (d && d.state === 'in_progress') continue;
    z.stav = d && d.state === 'complete' ? 'hotovo' : 'chyba';
    if (d && d.endTime) z.cas = Date.parse(d.endTime) || z.cas;
  }
}

function zipKlik(id, nazev) {
  return zipUprav((log, ted) => {
    const z = log.find(x => x.id === id && x.stav === 'klik' && ted - x.cas < ZIP_CEKA);   // druhé kliknutí na totéž
    if (z) z.cas = ted;
    else log.push({ klic: zipKlic(), id, nazev: nazev || '', cas: ted, dlId: null, stav: 'klik' });
  });
}

chrome.runtime.onMessage.addListener((z, od, odpoved) => {
  if (!z || !String(z.typ || '').startsWith('zip-')) return;
  if (!od.tab || !zEbad(od.tab.url || od.url)) return;
  zipUprav(async (log, ted) => {
    await zipSrovnej(log, ted);
    if (z.typ === 'zip-odeber') { const i = log.findIndex(x => x.klic === z.klic); if (i >= 0) log.splice(i, 1); }
    if (z.typ === 'zip-pridej' && z.cas <= ted && ted - z.cas < ZIP_OKNO)
      log.push({ klic: zipKlic(), id: '', nazev: 'zadáno ručně', cas: z.cas, dlId: null, stav: 'hotovo' });
  }).then(odpoved, () => odpoved(null));
  return true;
});

chrome.downloads.onCreated.addListener(d => {
  if (/^(data|blob):/.test(d.url || '')) return;   // vlastní snímky Snímkovače
  const zArchivu = zEbad(d.url) || zEbad(d.finalUrl) || zEbad(d.referrer);
  if (!jeZip(d) && !zArchivu) return;
  return zipUprav((log, ted) => {
    if (log.some(x => x.dlId === d.id)) return;
    // ZIP odjinud se ke kliknutí přiřadí jen do minuty, ZIP z archivu do 10 minut
    const z = log.filter(x => x.stav === 'klik' && ted - x.cas < (zArchivu ? ZIP_CEKA : 60e3)).pop();
    if (z) { z.dlId = d.id; z.stav = 'bezi'; z.cas = ted; }
    else if (zArchivu && jeZip(d)) log.push({ klic: zipKlic(), id: '', nazev: 'ZIP z eBadatelny', cas: ted, dlId: d.id, stav: 'bezi' });
  });
});

chrome.downloads.onChanged.addListener(d => {
  const s = d.state && d.state.current;
  if (s !== 'complete' && s !== 'interrupted') return;
  return zipUprav((log, ted) => {
    const z = log.find(x => x.dlId === d.id && x.stav === 'bezi');
    if (z) { z.stav = s === 'complete' ? 'hotovo' : 'chyba'; z.cas = ted; }   // čas konce: místo se uvolní raději později než dřív
  });
});
