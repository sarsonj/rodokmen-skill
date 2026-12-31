// Snímkovač – upozornění, že se tu neukládá (0.27.0). Běží na známých archivech i bez zapnutí, jen v hlavním okně stránky.
// Když je otevřený prohlížeč snímků a web v tomhle prohlížeči není zapnutý (nebo je Snímkovač vypnutý), ukáže štítek.
// Nic neukládá, nezapíná ani neposílá; ze stránky zjišťuje jen to, jestli je na ní prohlížeč snímků.
(() => {
  if (window.top !== window || window.__snimkovacHlidac) return;
  window.__snimkovacHlidac = true;
  const H = location.hostname, je = d => H === d || H.endsWith('.' + d);
  // tady vypnutý Snímkovač hlásí odznak z content.js, druhý štítek by překážel
  const VYP_HLASI_SAM = je('noela.findbuch.net') || H === 'data.matricula-online.eu';
  let stav = null, stitek = null, bylVypnuty = false, dotaz = 0;

  // --- je na stránce otevřený snímek? ---
  const velky = e => { const r = e.getBoundingClientRect(); return r.width >= 200 && r.height >= 150; };
  function dokumenty() {   // stránka a vložené rámy ze stejného webu (SOA Třeboň má prohlížeč v rámu)
    const vse = [document];
    for (const f of document.querySelectorAll('iframe, frame')) try { if (f.contentDocument && velky(f)) vse.push(f.contentDocument); } catch (e) { /* cizí rám */ }
    return vse;
  }
  function jeSnimek() {
    if (je('familysearch.org')) { try { return /\/ark:\/61903\/3:/.test(decodeURIComponent(location.pathname)); } catch (e) { return false; } }
    if (je('noela.findbuch.net')) { const im = document.querySelector('img.viewer_image'); return !!(im && im.getAttribute('src')); }
    const platna = dokumenty().flatMap(d => [...d.querySelectorAll('canvas')]).filter(velky);
    if (H === 'data.matricula-online.eu') return location.pathname.split('/').filter(Boolean).length >= 5 && (/[?&]pg=\d/.test(location.search) || platna.length > 0);
    if (je('mza.cz')) return platna.length > 0 || [...document.querySelectorAll('.openseadragon-container')].some(velky);
    return platna.some(c => /^viewportDisplay\d*$/.test(c.id));   // Zoomify: Třeboň, AHMP, Litoměřice, Opava, Vademecum
  }

  // --- štítek ---
  const TEXTY = {
    nezapnuto: ['✗ Snímkovač tu není zapnutý, nic se neukládá', 'Klikni na ikonu Snímkovače (Alt+S) → „Ukládat na tomto webu“.', '#cf222e'],
    povoleni: ['✗ Snímkovač tu nemá povolení, nic se neukládá', 'Klikni na ikonu Snímkovače (Alt+S) → „Přestat ukládat na tomto webu“ a pak ho zapni znovu.', '#cf222e'],
    vypnuto: ['✗ Snímkovač je vypnutý, nic se neukládá', 'Klikni na ikonu Snímkovače (Alt+S) a zapni ukládání.', '#cf222e'],
    zapnuto: ['Snímkovač je tu teď zapnutý', 'Ještě obnov stránku (F5).', '#9a6700']
  };
  const klic = d => 'snimkovac_hlidac_' + d;
  const zavreno = d => { try { return !!sessionStorage.getItem(klic(d)); } catch (e) { return false; } };
  function skryj() { if (stitek) stitek.remove(); stitek = null; }
  function ukaz(druh) {
    if (stitek && stitek.isConnected && stitek.dataset.snimkovacHlidac === druh) return;
    skryj();
    const [nadpis, rada, barva] = TEXTY[druh];
    stitek = document.createElement('div');
    stitek.dataset.snimkovacHlidac = druh;
    stitek.setAttribute('role', 'status');
    // vypnutý Snímkovač: vlevo dole už je panel s mapou, proto doprava
    stitek.style.cssText = `position:fixed;${druh === 'vypnuto' ? 'right' : 'left'}:16px;bottom:16px;z-index:2147483647;max-width:400px;padding:10px 38px 10px 14px;`
      + `border-radius:8px;background:${barva};color:#fff;font:14px/1.4 system-ui,"Segoe UI",sans-serif;text-align:left;box-shadow:0 4px 14px rgba(0,0,0,.35)`;
    const b = document.createElement('b'), r = document.createElement('div'), x = document.createElement('button');
    b.textContent = nadpis; r.textContent = rada;
    x.textContent = '×'; x.type = 'button'; x.title = 'Zavřít (znovu se ukáže v nové kartě)';
    x.style.cssText = 'position:absolute;right:6px;top:4px;width:26px;height:26px;padding:0;border:0;background:none;color:#fff;font:20px/1 system-ui;cursor:pointer';
    x.onclick = e => { e.stopPropagation(); try { sessionStorage.setItem(klic(druh), '1'); } catch (y) { /* nic */ } if (druh === 'zapnuto') bylVypnuty = false; skryj(); };
    stitek.append(b, r, x);
    document.body.appendChild(stitek);
  }

  // --- stav ze service workeru ---
  function konec() { clearInterval(casovac); skryj(); }   // rozšíření se obnovilo; novou verzi načte až F5
  const zivy = () => { try { return !!(chrome.runtime && chrome.runtime.id); } catch (e) { return false; } };
  async function zjisti() {
    const ja = ++dotaz;
    let r = null;
    try { r = await chrome.runtime.sendMessage({ typ: 'hlidac' }); } catch (e) { if (!zivy()) konec(); }
    if (ja === dotaz && r) { stav = r; prekresli(); }
  }
  function prekresli() {
    if (!stav || !document.body) return;
    let druh = !stav.web ? 'nezapnuto' : !stav.povoleni ? 'povoleni' : !stav.zap ? 'vypnuto' : '';
    if (druh === 'nezapnuto' || druh === 'povoleni') bylVypnuty = true;
    if (!druh && bylVypnuty) druh = 'zapnuto';   // háčky prohlížečů se mají načíst dřív než stránka
    if (!druh || (druh === 'vypnuto' && VYP_HLASI_SAM) || zavreno(druh) || !jeSnimek()) return skryj();
    ukaz(druh);
  }
  const casovac = setInterval(() => { if (!zivy()) return konec(); if (!stav) zjisti(); else prekresli(); }, 1500);
  chrome.storage.onChanged.addListener((z, kde) => { if (kde === 'local' && (z.weby || z.zap)) zjisti(); });
  document.addEventListener('visibilitychange', () => { if (!document.hidden && zivy()) zjisti(); });   // změna povolení v nastavení prohlížeče
  zjisti();
})();
