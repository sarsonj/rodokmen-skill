// Snímkovač – FamilySearch ve workeru: soubor, který web sám stáhne po kliknutí na své tlačítko (fs_stahni.js), pojmenuje
// a uloží do rodokmen-snimky/ a přidá k němu .json. Posluchač názvů běží jen po dobu čekání na jeden soubor.
let fsCeka = null;   // { popis, hotovo(r), slib, casovac, dlId, soubor }
const fsVlastni = new Map();   // adresa → název souboru, který si rozšíření ukládá samo (aby ho posluchač nezměnil)

function fsNazev(item, suggest) {
  if (item.byExtensionId) {
    const f = item.byExtensionId === chrome.runtime.id && fsVlastni.get(item.url);
    return f ? suggest({ filename: f, conflictAction: 'overwrite' }) : suggest();
  }
  const odkud = [item.url, item.finalUrl, item.referrer].join(' ');
  const pripona = ((item.filename || '').match(/\.(jpe?g|png|pdf|tiff?)$/i) || [])[1] || (/image\/jpeg/.test(item.mime || '') ? 'jpg' : '');
  if (!fsCeka || fsCeka.dlId || !/familysearch\.org/i.test(odkud) || !pripona) return suggest();
  const p = fsCeka.popis;
  // FamilySearch pojmenuje soubor označením strany (3Q9M-CS9G-9Q3N.jpg). Soubor jiné strany nesmí dostat číslo té, na kterou se čeká.
  const znacka = ((item.filename || '').match(/[A-Z0-9]{4}(?:-[A-Z0-9]{1,4}){2,4}(?![A-Z0-9])/) || [])[0];
  if (znacka && znacka !== String(p.ark).split(':').pop()) return suggest();
  fsCeka.dlId = item.id;
  fsCeka.soubor = `${SLOZKA}/FamilySearch ${bezpecne(p.matrikaId)}/${bezpecne(p.matrikaId)}_${bezpecne(String(p.snimek))}.${pripona.toLowerCase().replace('jpeg', 'jpg')}`;
  suggest({ filename: fsCeka.soubor, conflictAction: 'overwrite' });
}
function fsZmena(d) {
  if (!fsCeka || d.id !== fsCeka.dlId || !d.state) return;
  if (d.state.current === 'complete') fsKonec({ ok: true });
  if (d.state.current === 'interrupted') fsKonec({ ok: false, chyba: 'Stažení se přerušilo.' });
}
function fsKonec(r) {
  const c = fsCeka;
  if (!c) return;
  fsCeka = null;
  clearTimeout(c.casovac);
  chrome.downloads.onDeterminingFilename.removeListener(fsNazev);
  chrome.downloads.onChanged.removeListener(fsZmena);
  if (!r.ok) return c.hotovo(r);
  (async () => {
    const p = c.popis, cas = new Date().toISOString(), obrazek = !/\.pdf$/.test(c.soubor);
    const meta = { druh: 'web', host: p.host, matrikaId: p.matrikaId, snimek: p.snimek, obraz: p.ark, kniha: `FamilySearch ${p.matrikaId}`, nazev: p.nazev,
                   adresa: p.adresa, cas, verze: chrome.runtime.getManifest().version, zpusob: 'tlačítko Stáhnout na FamilySearch', vyrez: null,
                   ...(obrazek ? { plne: true, pokryti: { plne: true, plne_procent: 100, zapis_procent: 100, ideal_procent: 100, prehled_procent: 100 } } : {}) };
    await stahni('data:application/json;charset=utf-8,' + encodeURIComponent(JSON.stringify(meta, null, 2)), c.soubor.replace(/\.\w+$/, '.json'));
    const s = await nastav();
    s.videno['fs_' + p.ark] = cas;
    if (s.dnes.datum !== dnes()) s.dnes = { datum: dnes(), pocet: 0 };
    s.dnes.pocet++;
    await chrome.storage.local.set({ videno: s.videno, dnes: s.dnes });
    await odznak(true, s.dnes.pocet);
    c.hotovo({ ok: true, soubor: c.soubor.split('/').pop() });
  })().catch(e => c.hotovo({ ok: false, chyba: String(e).slice(0, 100) }));
}

chrome.runtime.onMessage.addListener((z, odesilatel, odpoved) => {
  if (!z || !/^fs-(cekej|vysledek|zrus)$/.test(z.typ || '')) return;
  (async () => {
    if (!(await odesilatelPovolen(odesilatel)) || !/(^|\.)familysearch\.org$/.test(new URL(odesilatel.url).hostname)) return { ok: false, duvod: 'Web není povolený.' };
    if (z.typ === 'fs-zrus') { fsKonec({ ok: false }); return { ok: true }; }
    if (z.typ === 'fs-vysledek') return fsCeka ? fsCeka.slib : { ok: false, chyba: 'Stažení se nepovedlo.' };
    const s = await nastav();
    if (!s.zap) return { ok: false, duvod: 'Ukládání je vypnuté.' };
    if (!z.rucne && s.videno['fs_' + z.popis.ark]) return { ok: false, uz: true };
    if (fsCeka) return { ok: false, duvod: 'Ještě se stahuje jiná strana.' };
    const c = { popis: z.popis };
    c.slib = new Promise(ok => { c.hotovo = ok; });
    c.casovac = setTimeout(() => fsKonec({ ok: false, nezacalo: !c.dlId, chyba: 'Stažení do minuty neskončilo.' }), 60000);
    fsCeka = c;
    chrome.downloads.onDeterminingFilename.addListener(fsNazev);
    chrome.downloads.onChanged.addListener(fsZmena);
    return { ok: true };
  })().then(odpoved, e => odpoved({ ok: false, chyba: String(e).slice(0, 100) }));
  return true;
});
