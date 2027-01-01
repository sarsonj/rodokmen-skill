// Snímkovač – náhledy z eBadatelny (0.25.0). Záložka „Náhledy“ u knihy ukazuje na stránce
// několik malých obrázků; z těch, které si prohlížeč už načetl, se složí jeden přehled s čísly snímků a uloží se do
// rodokmen-snimky/<kniha>/_nahledy/. Slouží k poznání rozložení knihy, do uložených snímků se nepočítá.
// Jen PASIVNĚ: nelistuje, nic nedonačítá, na adresu obrázku se nesahá (kreslí se z obrázku na stránce).
(() => {
  if (window.__snimkovacNahledy) return;
  window.__snimkovacNahledy = true;
  const SLOUPCU = 4, DLAZDICE = 400, POPISEK = 34, NEJMENSI = 150;
  const TICHO = 2000;          // vše načtené: tak dlouho se stránka nesmí změnit, než se uloží
  const TICHO_NEUPLNE = 6000;  // některé náhledy chybí: počkat déle a uložit, co je

  // Matrika, nebo archiválie (pozemkové knihy, kroniky…; od 0.28.0). Číslují se zvlášť: matrika 1234 a archiválie 1234 jsou různé knihy.
  function idKnihy() {
    const m = location.pathname.match(/\/PreviewData(Matrika|Archivalie)Page\/(?:.*\/)?(matrika|archivalie)Id\/(\d+)/);
    return m && m[1].toLowerCase() === m[2] ? { id: m[3], archivalie: m[2] === 'archivalie' } : null;
  }

  // Popisky „Snímek N“ na stránce (nejvnitřnější prvky)
  function popisky() {
    const ven = [];
    for (const e of document.querySelectorAll('body *')) {
      if (e.children.length > 2 || /^(SCRIPT|STYLE|OPTION|SELECT)$/.test(e.tagName)) continue;
      const m = (e.textContent || '').trim().match(/^Snímek\s+(\d+)$/);
      if (!m || [...e.children].some(d => /^\s*Snímek\s+\d+\s*$/.test(d.textContent || ''))) continue;
      const r = e.getBoundingClientRect();
      if (r.width > 0 && r.height > 0) ven.push({ n: parseInt(m[1], 10), r });
    }
    return ven;
  }

  // Popisek pod obrázkem: vodorovně se kryje a je nejblíž pod spodním okrajem (stránka opakuje stejná id, polohou je to jisté)
  function popisekPod(im, pop) {
    const r = im.getBoundingClientRect();
    if (r.width < 20 || r.height < 20) return null;
    let nej = null, vzd = Infinity;
    for (const p of pop) {
      const stred = (p.r.left + p.r.right) / 2, d = p.r.top - r.bottom;
      if (stred < r.left || stred > r.right || d < -0.25 * r.height || d > 0.5 * r.height) continue;
      if (Math.abs(d) < vzd) { vzd = Math.abs(d); nej = p; }
    }
    return nej ? nej.n : null;
  }

  // { cisla: všechna čísla na stránce, nahledy: [{n, im}] jen načtené }; null = stránce nerozumím, neukládat
  function precti() {
    const pop = popisky(), cisla = [...new Set(pop.map(p => p.n))].sort((a, b) => a - b);
    if (!cisla.length || cisla.length !== pop.length) return null;
    const nahledy = [];
    for (const im of document.querySelectorAll('img[id="scanImage"]')) {
      if (!/previewImageContainer/.test(im.src)) continue;   // točící se kolečko a jiné zástupné obrázky
      if (!im.complete || im.naturalWidth < NEJMENSI || im.naturalHeight < NEJMENSI) continue;
      const n = popisekPod(im, pop);
      if (n === null || nahledy.some(x => x.n === n)) return null;   // nejisté přiřazení čísla = raději nic
      nahledy.push({ n, im });
    }
    return { cisla, nahledy: nahledy.sort((a, b) => a.n - b.n) };
  }

  async function slozPrehled(nahledy) {
    const radku = Math.ceil(nahledy.length / SLOUPCU), sl = Math.min(SLOUPCU, nahledy.length);
    const c = document.createElement('canvas');
    c.width = sl * DLAZDICE; c.height = radku * (DLAZDICE + POPISEK);
    const g = c.getContext('2d');
    g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height);
    g.font = 'bold 22px system-ui, "Segoe UI", sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    nahledy.forEach(({ n, im }, i) => {
      const x = (i % SLOUPCU) * DLAZDICE, y = Math.floor(i / SLOUPCU) * (DLAZDICE + POPISEK);
      const k = Math.min(1, DLAZDICE / im.naturalWidth, DLAZDICE / im.naturalHeight);
      const w = im.naturalWidth * k, h = im.naturalHeight * k;
      g.drawImage(im, x + (DLAZDICE - w) / 2, y + (DLAZDICE - h) / 2, w, h);
      g.fillStyle = '#000'; g.fillText(`snímek ${n}`, x + DLAZDICE / 2, y + DLAZDICE + POPISEK / 2);
    });
    return c.toDataURL('image/jpeg', 0.9);
  }

  let odznak = null;
  function ukaz(text, barva) {
    if (!odznak || !odznak.isConnected) {
      odznak = document.createElement('div');
      odznak.style.cssText = 'position:fixed;left:16px;bottom:64px;z-index:2147483647;padding:8px 14px;border-radius:8px;'
        + 'color:#fff;font:600 14px/1.3 system-ui,"Segoe UI",sans-serif;box-shadow:0 4px 14px rgba(0,0,0,.3);pointer-events:none';
      document.body.appendChild(odznak);
    }
    if (odznak.textContent !== text) odznak.textContent = text;
    odznak.style.background = barva;
  }
  const ZELENA = '#1a7f37', MODRA = '#0969da', CERVENA = '#cf222e';

  // Seznam uložených přehledů (i z dřívějška): „kniha_od-do“ → { pocet, kdy, chybi }; 0.25.0 ukládala jen počet
  let ulozeno = {};
  const zaznam = klic => { const z = ulozeno[klic]; return typeof z === 'number' ? { pocet: z } : z || { pocet: 0 }; };
  const datum = s => { const d = new Date(s || NaN); return isNaN(d) ? '' : ` (${d.toLocaleDateString('cs-CZ')})`; };
  let podpis = '', odKdy = 0, uklada = false, zapnuto = true, chyba = '', casovac = null;

  async function krok() {
    try { if (!chrome.runtime || !chrome.runtime.id) throw 0; } catch (e) {
      clearInterval(casovac);
      if (idKnihy()) ukaz('✗ Snímkovač se odpojil a NEUKLÁDÁ – stiskni F5', CERVENA);
      return;
    }
    const ja = idKnihy();
    if (!ja) { if (odznak) odznak.remove(); return; }
    if (uklada) return;
    const s = precti();
    const vypnuto = '✗ Náhledy se NEUKLÁDAJÍ – Snímkovač je vypnutý';
    if (!s) return zapnuto ? ukaz('Náhledy: čekám na načtení…', MODRA) : ukaz(vypnuto, CERVENA);
    const od = s.cisla[0], po = s.cisla[s.cisla.length - 1], klic = `${ja.archivalie ? 'a' : ''}${ja.id}_${od}-${po}`, celkem = s.cisla.length;
    // bez adres obrázků: stránka je načítá znovu s jiným antiCache a klid by nikdy nenastal
    const novy = `${klic}|${s.nahledy.map(x => x.n).join(',')}`;
    if (novy !== podpis) { podpis = novy; odKdy = Date.now(); chyba = ''; }
    const z = zaznam(klic), ulozene = z.pocet, mam = s.nahledy.length;
    // stačí popisky: na načtení obrázků se u už uložené stránky nečeká
    if (ulozene >= celkem) return ukaz(`✓ Náhledy ${od}–${po} jsou uložené${datum(z.kdy)}`, ZELENA);
    if (!zapnuto) return ukaz(vypnuto, CERVENA);
    if (chyba) return ukaz(chyba, CERVENA);
    if (mam <= ulozene || !mam || Date.now() - odKdy < (mam === celkem ? TICHO : TICHO_NEUPLNE)) {
      return ukaz(ulozene ? `✓ Náhledy ${od}–${po}: uloženo ${ulozene} z ${celkem}${datum(z.kdy)}, chybí ${z.chybi && z.chybi.length ? z.chybi.join(', ') : 'zbytek'}`
        : `Náhledy ${od}–${po}: načteno ${mam} z ${celkem}…`, ulozene ? ZELENA : MODRA);
    }
    uklada = true;
    try {
      const cisla = s.nahledy.map(x => x.n);
      const dataUrl = await slozPrehled(s.nahledy);
      const nadpis = document.querySelector('h1');
      const r = await chrome.runtime.sendMessage({ typ: 'uloz-nahledy', dataUrl, meta: {
        adresa: location.origin + location.pathname, druh: 'nahled', druh_knihy: ja.archivalie ? 'a' : 'd', matrikaId: ja.id, kniha: ((nadpis && nadpis.innerText) || '').trim(),
        od, do: po, snimky: cisla, chybi: s.cisla.filter(n => !cisla.includes(n)), cas: new Date().toISOString(), uzivatel_zobrazil: true
      } });
      if (r && r.pocet) ulozeno[klic] = r;
      else if (r && r.duvod === 'vypnuto') zapnuto = false;
      else chyba = `✗ Náhledy ${od}–${po} NEJSOU uložené – obnov stránku (F5)`;
    } catch (e) {
      console.warn('Snímkovač: náhledy', e);
      chyba = `✗ Náhledy ${od}–${po} NEJSOU uložené – obnov stránku (F5)`;
    } finally { uklada = false; }
  }

  chrome.storage.local.get(['zap', 'nahledy']).then(d => {
    zapnuto = d.zap !== false; ulozeno = d.nahledy || {};
    casovac = setInterval(krok, 700);   // až se seznamem, ať se uložená stránka hned pozná
    krok();
  });
  chrome.storage.onChanged.addListener((z, kde) => {
    if (kde !== 'local') return;
    if (z.zap) zapnuto = z.zap.newValue !== false;
    if (z.nahledy) ulozeno = z.nahledy.newValue || {};
  });
})();
