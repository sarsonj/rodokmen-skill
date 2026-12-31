// Snímkovač – počítadlo ZIPů z eBadatelny (0.22.0). Archiv dovolí 1 ZIP naráz a nejvýš
// 5 ZIPů za 24 hodin (do 30. 12. 2026 deset; počítá se zpětně, ne do půlnoci). Tohle je jen ukazatel: nic neblokuje a nic nestahuje.
// Záznam v chrome.storage.local „zip_log“: {klic, id, nazev, cas, dlId, stav: klik|bezi|hotovo|chyba|nezacalo}.
// Sdílí worker i panel na stránce; tady jsou jen výpočty.
const ZIP_MAX = 5, ZIP_OKNO = 24 * 3600e3, ZIP_CEKA = 10 * 60e3;

// Co se počítá: vše za posledních 24 h kromě kliknutí, po kterých se nic stahovat nezačalo.
// Přerušené stahování se počítá také – archiv ho nejspíš započítal (ze seznamu jde odebrat křížkem).
function zipStav(log, ted = Date.now()) {
  const platne = (log || [])
    .filter(z => ted - z.cas < ZIP_OKNO && z.stav !== 'nezacalo' && !(z.stav === 'klik' && ted - z.cas > ZIP_CEKA))
    .sort((a, b) => a.cas - b.cas);
  const n = platne.length;
  return {
    pocet: n, zbyva: Math.max(0, ZIP_MAX - n), platne,
    dalsi: n ? platne[Math.max(0, n - ZIP_MAX)].cas + ZIP_OKNO : null,   // kdy přibude nejbližší místo
    bezi: platne.find(z => z.stav === 'bezi' || (z.stav === 'klik' && ted - z.cas < 60e3)) || null
  };
}

function zipCas(ms, ted = Date.now()) {
  const d = new Date(ms), den = x => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime();
  const rozdil = Math.round((den(d) - den(new Date(ted))) / 864e5);
  const h = `${d.getHours()}:${String(d.getMinutes()).padStart(2, '0')}`;
  return rozdil === 0 ? h : rozdil === 1 ? `zítra ${h}` : rozdil === -1 ? `včera ${h}` : `${d.getDate()}. ${d.getMonth() + 1}. ${h}`;
}
