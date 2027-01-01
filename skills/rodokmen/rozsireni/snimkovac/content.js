// Snímkovač – content script. Běží na eBadatelně SOA Praha a na webech, které uživatel sám povolil v popupu.
// Jen PASIVNĚ: když stránka sama načte snímek, nakreslí se z něj kopie do canvasu a pošle se ke stažení na lokální
// disk. Žádná další síťová komunikace, žádné listování ani předbíhání.
(() => {
  if (window.__snimkovac) return;   // skript se mohl vložit podruhé (registrace + okamžité vložení)
  window.__snimkovac = true;

  let posledniSrc = null;   // adresa obrázku, který už jsme zpracovali (nebo zpracováváme)
  let casovac = null;
  let stavStranky = { ok: true, text: '' };   // pro popup: varování

  const JE_EBAD = location.hostname === 'ebadatelna.soapraha.cz';
  const JE_MATR = location.hostname === 'data.matricula-online.eu';
  const JE_NOELA = /(^|\.)noela\.findbuch\.net$/.test(location.hostname);
  // Po obnovení (aktualizaci) rozšíření zůstane tento skript v otevřené stránce bez spojení s rozšířením
  // („Extension context invalidated“). Pak se tiše odpojí; nová verze se načte po obnovení stránky (F5).
  let odpojeno = false;
  function zivy() {
    if (odpojeno) return false;
    try { if (chrome.runtime && chrome.runtime.id) return true; } catch (e) { /* zneplatněno */ }
    odpojeno = true;
    try { odpoj(); } catch (e) { /* nic */ }
    return false;
  }
  function odpoj() { clearTimeout(casovac); clearInterval(hlidacPg); pozorovatel.disconnect();
    if ((JE_EBAD || JE_NOELA) && odznak && odznak.isConnected) ukazOdznak('✗ Snímkovač se odpojil a NEUKLÁDÁ – stiskni F5', 'chyba');
    else if (odznak) odznak.remove();
  }
  let hlidacPg = null;
  // barevná tečka: zelená = hotovo, modrá = informace, žlutá = čeká na tebe, červená = chyba
  const TECKY = { ok: '#2da44e', info: '#54aeff', pozor: '#d29922', chyba: '#cf222e' };


  // --- adaptér Matricula Online: celý snímek předá háček matricula_hook.js (svět stránky) ----------------------
  // Adresa knihy /<jazyk>/<země>/<diecéze>/<farnost>/<signatura>/?pg=N
  let posledniMatr = null;
  function knihaMatriculy() {
    const c = location.pathname.split('/').filter(Boolean).map(s => { try { return decodeURIComponent(s); } catch (e) { return s; } });
    if (c.length < 5) return null;
    const [, , dieceze, farnost, signatura] = c;
    const casti = (document.title || '').split('|').map(s => s.trim());
    const nazevFarnosti = casti[1] || farnost;
    return { id: `${farnost}_${signatura}`, dieceze, farnost, signatura, kniha: `Matricula ${nazevFarnosti} ${signatura}`,
             druhKnihy: (casti[0] || '').split(' - ')[0] };
  }
  // Trvalý odznak vlevo dole: stav AKTUÁLNÍHO snímku (uloženo / už máš / ukládám / neuloženo). Mění se s ?pg= v adrese.
  const stavMatr = new Map();   // číslo snímku (i pg z adresy) -> { druh, text }
  let odznak = null, zapnuto = true, pgVidim = null, pgOd = 0;
  const pgTed = () => parseInt(new URLSearchParams(location.search).get('pg'), 10) || null;
  function ukazOdznak(text, druh) {
    if (!document.body) return;
    // beze změny stránku nesahat: každá změna spouští pozorovatele a odkládala by ukládání (naplanovat)
    if (odznak && odznak.isConnected && odznak.dataset.stav === druh + text) return;
    if (!odznak) {
      odznak = document.createElement('div');
      odznak.style.cssText = `position:fixed;left:16px;bottom:${JE_EBAD ? 64 : 16}px;`   // eBadatelna má dole lištu
        + 'z-index:2147483647;padding:6px 12px;border-radius:8px;'
        + 'background:#24292f;color:#fff;font:13px/1.3 system-ui,"Segoe UI",sans-serif;box-shadow:0 4px 14px rgba(0,0,0,.3);'
        + 'pointer-events:none;opacity:.92';
      odznak.title = 'Snímkovač';
    }
    odznak.dataset.stav = druh + text;
    if (!odznak.isConnected) document.body.appendChild(odznak);
    const t = document.createElement('span');
    t.style.cssText = `display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:8px;background:${TECKY[druh] || TECKY.info}`;
    odznak.replaceChildren(t, document.createTextNode(text));
  }
  function nastavMatr(snimky, druh, text) {
    for (const n of snimky) if (n) stavMatr.set(n, { druh, text });
    if (snimky.includes(pgTed()) || !pgTed()) ukazOdznak(text, druh);
  }
  function obnovOdznak() {   // volá se pravidelně: změnil se snímek v adrese?
    if (!zivy()) return;
    const pg = pgTed();
    if (!zapnuto) { ukazOdznak('Snímkovač je vypnutý – nic se neukládá', 'pozor'); return; }
    if (pg !== pgVidim) { pgVidim = pg; pgOd = Date.now(); }
    const st = pg && stavMatr.get(pg);
    if (st) ukazOdznak(st.text, st.druh);
    else if (pg) ukazOdznak(Date.now() - pgOd < 15000 ? `Snímek ${pg}: čekám na načtení…`
      : `Snímek ${pg}: NEULOŽENO – obnov stránku (F5) nebo v Snímkovači „Uložit znovu“`, Date.now() - pgOd < 15000 ? 'info' : 'chyba');
  }
  async function ulozMatriculu(d, znovu) {
    if (!zivy()) return;
    const k = knihaMatriculy();
    if (!k) { stavStranky = { ok: false, text: 'neznámá adresa knihy – neukládám' }; ukazOdznak('Neznámá adresa knihy – neukládám', 'chyba'); return; }
    const pg = pgTed();
    const snimek = (d.poradi && d.poradi.snimek) || pg;
    if (!snimek) { stavStranky = { ok: false, text: 'neznámé číslo snímku – neukládám' }; ukazOdznak('Neznámé číslo snímku – neukládám', 'chyba'); return; }
    stavStranky = { ok: true, text: '' };
    nastavMatr([snimek, pg], 'pozor', `Snímek ${snimek}: ukládám…`);
    const dataUrl = await new Promise(ok => { const r = new FileReader(); r.onload = () => ok(r.result); r.readAsDataURL(d.blob); });
    const meta = {
      adresa: `${location.origin}${location.pathname}?pg=${snimek}`, obrazek: d.puvodni || '', druh: 'matricula', host: location.hostname,
      matrikaId: k.id, snimek, stitek: (d.poradi && d.poradi.stitek) || '', snimku_v_knize: (d.poradi && d.poradi.pocet) || null,
      kniha: k.kniha, druh_knihy: k.druhKnihy, dieceze: k.dieceze, farnost: k.farnost, signatura: k.signatura,
      pg_v_adrese: pg, cas: new Date().toISOString(), sirka: d.sirka, vyska: d.vyska, uzivatel_zobrazil: true,
      licence: 'CC BY-NC-ND 2.0 (Matricula Online) – jen nekomerčně, při zveřejnění uvést zdroj a informovat archiv'
    };
    if (znovu) meta.ulozeno_znovu = true;
    try {
      const r = await chrome.runtime.sendMessage({ typ: 'uloz', dataUrl, meta, znovu: !!znovu });
      const st = meta.stitek ? ' (' + meta.stitek + ')' : '';
      if (r && r.duvod === 'uz-ulozeno') { stavStranky = { ok: true, text: '', uz: r.kdy || true }; nastavMatr([snimek, pg], 'ok', `✓ Snímek ${snimek}${st} už máš uložený`); }
      else if (r && r.ulozeno) nastavMatr([snimek, pg], 'ok', `✓ Snímek ${snimek}${st} ${znovu ? 'uložen znovu' : 'uložen'}`);
      else if (r && r.duvod === 'vypnuto') nastavMatr([snimek, pg], 'pozor', `Snímek ${snimek}: neuloženo – ukládání je vypnuté`);
      else nastavMatr([snimek, pg], 'chyba', `✗ Snímek ${snimek}: nepovedlo se uložit – v Snímkovači „Uložit znovu“`);
    } catch (e) {
      console.warn('Snímkovač: zpráva se nepodařila', e);
      nastavMatr([snimek, pg], 'chyba', `✗ Snímek ${snimek}: neuloženo (rozšíření neodpovídá – obnov stránku F5)`);
    }
  }
  if (JE_MATR) {
    window.addEventListener('message', e => {
      if (e.source !== window || !e.data || !e.data['snimkovac-matricula']) return;
      if (e.data['snimkovac-matricula'] === 'chyba') {
        stavStranky = { ok: false, text: e.data.zprava };
        nastavMatr([pgTed()], 'chyba', `✗ Snímek ${pgTed() || ''}: ${e.data.zprava}`);
        return;
      }
      posledniMatr = e.data;
      setTimeout(() => ulozMatriculu(e.data, false), 300);   // ať se stihne přepsat ?pg= v adrese
    });
    // háčku říct, jestli je ukládání zapnuté (vypnutý Snímkovač na stránce nic nedělá)
    const rekniZap = z => { zapnuto = z !== false; window.postMessage({ 'snimkovac-matricula-pokyn': 'zap', hodnota: zapnuto }, location.origin); };
    hlidacPg = setInterval(obnovOdznak, 700);
    chrome.storage.local.get('zap').then(d => rekniZap(d.zap));
    chrome.storage.onChanged.addListener(z => { if (z.zap && zivy()) rekniZap(z.zap.newValue); });
  }

  // --- adaptér eBadatelna SOA Praha ---------------------------------------------------------------------------
  // Adresa PŘÍSNĚ /d/<matrikaId>/<snímek> nebo /a/<archivalieId>/<snímek> (nic dalšího, ani mezery)
  function zAdresyEbad() {
    const m = location.pathname.match(/^\/(d|a)\/(\d+)\/(\d+)\/?$/);
    return m ? { druh: m[1], id: m[2], snimek: parseInt(m[3], 10) } : null;
  }

  // Číslo snímku, které ukazuje prohlížeč eBadatelny (select v dolní liště: ≥5 číselných voleb). null = nenalezeno.
  // Vrací i nejvyšší číslo v nabídce = počet snímků knihy.
  function cisloZPrehlizece() {
    for (const s of document.querySelectorAll('select')) {
      const volby = [...s.options];
      if (volby.length < 5 || !volby.every(o => /^\d+$/.test(o.text.trim()))) continue;
      const o = s.options[s.selectedIndex];
      if (o) return { cislo: parseInt(o.text.trim(), 10), pocet: Math.max(...volby.map(v => parseInt(v.text.trim(), 10))) };
    }
    return null;
  }

  // Název archiválie (pozemková kniha, kronika…) je v nadpisu jen na jejích stránkách „Popis“ a „Náhledy“, u snímku /a/… ne.
  // Proto si ho Snímkovač z nadpisu zapamatuje a ke snímkům ho připíše; když ho nezná, zůstane prázdný.
  async function nazevArchivalie(id) {
    try { return ((await chrome.storage.local.get('archivalie')).archivalie || {})[id] || ''; } catch (e) { return ''; }
  }
  async function zapamatujArchivalii() {
    const id = (location.pathname.match(/\/(?:PreviewData)?ArchivaliePage\/(?:.*\/)?archivalieId\/(\d+)/) || [])[1];
    const h = id && document.querySelector('h1'), nazev = ((h && h.innerText) || '').replace(/\s+/g, ' ').trim().slice(0, 150);
    if (!nazev) return;
    const vse = (await chrome.storage.local.get('archivalie')).archivalie || {};
    if (vse[id] !== nazev) await chrome.storage.local.set({ archivalie: { ...vse, [id]: nazev } });
  }

  // Název knihy z horní lišty („Benešov 49“); záloha nadpisy a titulek
  function nazevKnihyEbad() {
    const odkazy = [...document.querySelectorAll('a')]
      .map(e => ({ t: (e.innerText || '').trim(), r: e.getBoundingClientRect() }))
      .filter(o => o.r.width > 0 && o.r.top >= 0 && o.r.top < 120 && o.t.length < 60 && /^\S.*\s\d+$/.test(o.t))
      .sort((a, b) => a.r.left - b.r.left);
    if (odkazy.length) return odkazy[0].t;
    const kandidati = [];
    document.querySelectorAll('h1, h2, h3, [class*="title" i], [class*="header" i], [class*="breadcrumb" i]')
      .forEach(e => kandidati.push((e.innerText || '').trim()));
    kandidati.push(document.title || '');
    for (const t of kandidati) {
      if (!t || t.length > 200) continue;
      const casti = t.split(/\s*[\/›»>]\s*/).map(s => s.trim()).filter(Boolean);
      if (casti.length > 1) return casti[casti.length - 1];
    }
    return '';
  }

  // Trvalý odznak (0.23.0): je zobrazený snímek uložený, nebo ne? Drží se, dokud je snímek na obrazovce.
  // Co už je uložené z dřívějška, se pozná ze seznamu uložených snímků hned, ještě než se obrázek načte.
  const stavEbad = new Map();   // klíč snímku → { druh, text }
  let videnoEbad = {}, ebadVidim = '', ebadOd = 0;
  let nesedi = { klic: '', pokusu: 0 };   // číslo v adrese a v liště se liší: kolikrát už se to zkontrolovalo
  const klicEbad = a => `${a.druh}_${a.id}_${a.snimek}`;
  const datumCas = s => { const d = new Date(s); return isNaN(d) ? '' : ` (${d.toLocaleDateString('cs-CZ')})`; };
  function nastavEbad(a, druh, text) { if (JE_EBAD) { stavEbad.set(klicEbad(a), { druh, text }); obnovOdznakEbad(); } }
  function obnovOdznakEbad() {
    if (!zivy()) return;
    const a = zAdresyEbad();
    if (!a || !document.getElementById('scanImage')) { if (odznak) odznak.remove(); ebadVidim = ''; return; }
    const k = klicEbad(a), n = a.snimek, st = stavEbad.get(k), kdy = videnoEbad[k];
    if (k !== ebadVidim) { ebadVidim = k; ebadOd = Date.now(); }
    if (st && st.druh === 'ok') return ukazOdznak(st.text, 'ok');
    if (kdy) return ukazOdznak(`✓ Snímek ${n} je uložený${datumCas(kdy)}`, 'ok');
    if (!zapnuto) return ukazOdznak(`✗ Snímek ${n} NENÍ uložený – Snímkovač je vypnutý`, 'chyba');
    if (st) return ukazOdznak(st.text, st.druh);
    if (Date.now() - ebadOd < 15000) return ukazOdznak(`Snímek ${n}: čekám na načtení…`, 'info');
    ukazOdznak(`✗ Snímek ${n} NENÍ uložený${stavStranky.ok ? '' : ` – ${stavStranky.text}`} – obnov stránku (F5)`, 'chyba');
  }
  if (JE_EBAD) {
    zapamatujArchivalii().catch(() => {});
    chrome.storage.local.get(['zap', 'videno']).then(d => { zapnuto = d.zap !== false; videnoEbad = d.videno || {}; obnovOdznakEbad(); });
    chrome.storage.onChanged.addListener((z, kde) => {
      if (kde !== 'local' || !zivy()) return;
      if (z.zap) { zapnuto = z.zap.newValue !== false; if (zapnuto) { stavEbad.clear(); posledniSrc = null; naplanovat(); } }
      if (z.videno) { videnoEbad = z.videno.newValue || {}; if (!Object.keys(videnoEbad).length) stavEbad.clear(); }
      if (z.zap || z.videno) obnovOdznakEbad();
    });
    hlidacPg = setInterval(obnovOdznakEbad, 700);
  }

  // --- adaptér NÖ Landesarchiv (noela.findbuch.net, 0.26.0) ---------------------------------------------------
  // Prohlížeč má celý snímek ve skrytém <img class="viewer_image"> (gtpc.php?be_id=…&ve_id=…&count=…) a kreslí ho na plátno.
  // Uloží se kopie toho obrázku. Název svazku a číslo jsou v seznamu náhledů („KG_Stockerau_032-042_00001“).
  const stavNoela = new Map();   // adresa obrázku → { druh, text }
  let noelaSrc = '', noelaOd = 0, noelaCekani = 0;
  const obrazekNoela = () => document.querySelector('img.viewer_image');
  const srcNoela = im => (im && (im.currentSrc || im.src)) || '';
  function popisNoela(im) {
    const p = new URL(srcNoela(im), location.href).searchParams;
    const be = p.get('be_id') || '', ve = p.get('ve_id') || '', count = /^\d+$/.test(p.get('count') || '') ? +p.get('count') : null;
    const jmena = [...document.querySelectorAll('a')].map(e => ({ e, m: (e.textContent || '').trim().match(/^(\S.*)_(\d{3,})$/) })).filter(o => o.m);
    const svazek = jmena.length ? jmena[0].m[1] : '';
    // Je „count“ stejné číslo jako v názvu, nebo o jedno jiné? Pozná se podle náhledu, který má u sebe obojí.
    let posun = null;
    for (const { e, m } of jmena) {
      for (let o = e, n = 0; o && n < 4 && posun === null; o = o.parentElement, n++) {
        if (jmena.filter(j => o.contains(j.e)).length > 1) break;
        const c = o.outerHTML.match(/[?&;]count=(\d+)/);
        if (c) posun = +m[2] - +c[1];
      }
      if (posun !== null) break;
    }
    // stálá adresa svazku: main.php#<signatura fondu šestnáctkově>x<svazek>
    const kSvazku = /^(?:[0-9a-f]{2}){4,}$/i.test(be) && /^\d+$/.test(ve) ? `${location.origin}/php/main.php#${be}x${ve}` : '';
    return { be, ve, count, svazek, snimek: count === null ? null : count + (posun || 0), overeno: posun !== null, kSvazku };
  }
  function nastavNoela(src, druh, text) { stavNoela.set(src, { druh, text }); obnovOdznakNoela(); }
  function obnovOdznakNoela() {
    if (!zivy()) return;
    const src = srcNoela(obrazekNoela());
    if (!src) { if (odznak) odznak.remove(); noelaSrc = ''; return; }
    if (src !== noelaSrc) { noelaSrc = src; noelaOd = Date.now(); noelaCekani = 0; }
    const st = stavNoela.get(src);
    if (st) return ukazOdznak(st.text, st.druh);
    if (!zapnuto) return ukazOdznak('✗ Snímek NENÍ uložený – Snímkovač je vypnutý', 'chyba');
    // archiv načítá obrázek běžně 6–15 s
    if (Date.now() - noelaOd < 40000) return ukazOdznak('Čekám, až archiv načte snímek…', 'info');
    ukazOdznak('✗ Snímek NENÍ uložený – obnov stránku (F5)', 'chyba');
  }
  async function ulozNoela(znovu) {
    const im = obrazekNoela(), src = srcNoela(im);
    if (!src || !im.complete || !im.naturalWidth) return;   // po načtení se zavolá znovu (událost load)
    if (src === posledniSrc && !znovu) return;
    if (im.naturalWidth < 600 && im.naturalHeight < 600) return;   // zástupný obrázek, ne snímek
    const p = popisNoela(im);
    if (!p.svazek && noelaCekani++ < 10) { clearTimeout(casovac); casovac = setTimeout(ulozitAktualni, 1000); return; }   // seznam náhledů se ještě načítá
    posledniSrc = src;
    if (p.snimek === null) { stavStranky = { ok: false, text: 'neznámé číslo snímku – neukládám' }; return nastavNoela(src, 'chyba', '✗ Neznámé číslo snímku – neukládám'); }
    stavStranky = { ok: true, text: '' };
    const n = p.snimek, chyba = t => { stavStranky = { ok: false, text: t }; posledniSrc = null; nastavNoela(src, 'chyba', `✗ Snímek ${n} NENÍ uložený – ${t}`); };
    const zkontroluj = p.overeno ? '' : ' (číslo porovnej se seznamem)';
    nastavNoela(src, 'pozor', `Snímek ${n}: ukládám…`);
    let dataUrl;
    try {   // kopie vzniká hned (dřív, než by stránka obrázek vyměnila)
      const c = document.createElement('canvas');
      c.width = im.naturalWidth; c.height = im.naturalHeight;
      c.getContext('2d').drawImage(im, 0, 0);
      dataUrl = c.toDataURL('image/jpeg', 0.92);
    } catch (e) { chyba('obrázek nejde přečíst'); posledniSrc = src; return; }
    const cisty = s => s.replace(/[^\w.-]+/g, '_').slice(0, 60);
    const adr = new URL(src, location.href), obr = new URL(adr.origin + adr.pathname);
    for (const k of ['be_id', 've_id', 'count']) if (adr.searchParams.has(k)) obr.searchParams.set(k, adr.searchParams.get(k));   // jiné parametry neukládat
    const meta = { adresa: p.kSvazku || location.origin + location.pathname, adresa_trvala: !!p.kSvazku, obrazek: obr.href, druh: 'web', host: location.hostname,
      matrikaId: cisty(p.svazek) || cisty(`noela_${p.be}_${p.ve}`), snimek: n, cislo_podle_nahledu: p.overeno, count: p.count,
      kniha: `NÖLA ${p.svazek || p.be.slice(0, 20) + ' ' + p.ve}`, cas: new Date().toISOString(),
      sirka: im.naturalWidth, vyska: im.naturalHeight, uzivatel_zobrazil: true };
    if (znovu) meta.ulozeno_znovu = true;
    try {
      const r = await chrome.runtime.sendMessage({ typ: 'uloz', dataUrl, meta, znovu: !!znovu });
      if (r && r.duvod === 'uz-ulozeno') { stavStranky = { ok: true, text: '', uz: r.kdy || true }; nastavNoela(src, 'ok', `✓ Snímek ${n} je uložený${datumCas(r.kdy)}${zkontroluj}`); }
      else if (r && r.ulozeno) nastavNoela(src, 'ok', `✓ Snímek ${n} ${znovu ? 'uložen znovu' : 'uložen'}${zkontroluj}`);
      else if (r && r.duvod === 'vypnuto') nastavNoela(src, 'chyba', `✗ Snímek ${n} NENÍ uložený – Snímkovač je vypnutý`);
      else { chyba('v Snímkovači klikni na „Uložit znovu“'); posledniSrc = src; }
    } catch (e) { chyba('obnov stránku (F5)'); posledniSrc = src; }
  }
  if (JE_NOELA) {
    chrome.storage.local.get('zap').then(d => { zapnuto = d.zap !== false; obnovOdznakNoela(); });
    chrome.storage.onChanged.addListener((z, kde) => {
      if (kde !== 'local' || !z.zap || !zivy()) return;
      zapnuto = z.zap.newValue !== false;
      if (zapnuto) { stavNoela.clear(); posledniSrc = null; naplanovat(); }
      obnovOdznakNoela();
    });
    hlidacPg = setInterval(obnovOdznakNoela, 700);
  }

  // --- obecný adaptér: jeden velký <img> (neumí dlaždicové prohlížeče) -----------------------------------------
  function hash(s) {   // krátký stabilní otisk adresy obrázku (FNV-1a)
    let h = 0x811c9dc5;
    for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
    return h.toString(16).padStart(8, '0');
  }

  function nejvetsiObrazek() {
    let best = null, plocha = 0;
    for (const im of document.images) {
      if (!im.complete || im.naturalWidth < 1200) continue;
      const r = im.getBoundingClientRect();
      if (r.width < 50 || r.height < 50) continue;
      const p = im.naturalWidth * im.naturalHeight;
      if (p > plocha) { best = im; plocha = p; }
    }
    return best;
  }

  // --- společná část -------------------------------------------------------------------------------------------
  chrome.runtime.onMessage.addListener((z, od, odpoved) => {
    if (z && z.typ === 'stranka') odpoved(stavStranky);
    if (z && z.typ === 'znovu') {   // z popupu: uložit aktuální snímek znovu
      posledniSrc = null;
      ulozitAktualni(true).then(() => odpoved({ ok: true }));
      return true;
    }
  });

  async function ulozitAktualni(znovu) {
    if (!zivy()) return;
    if (JE_MATR) {
      if (znovu && posledniMatr) await ulozMatriculu(posledniMatr, true);
      else if (!posledniMatr) stavStranky = { ok: false, text: 'snímek zatím nezachycen – po zapnutí obnov stránku (F5)' };
      return;
    }
    if (/(^|\.)familysearch\.org$/.test(location.hostname)) return;   // snímky skládá osd.js; ostatní obrázky webu neukládat
    if (JE_NOELA) return ulozNoela(znovu);
    let im, a, kniha;
    if (JE_EBAD && /\/PreviewData(Matrika|Archivalie)Page\//.test(location.pathname)) {   // záložka Náhledy: ukládá nahledy.js
      stavStranky = { ok: true, text: '' };
      return;
    }
    if (JE_EBAD) {
      im = document.getElementById('scanImage');
      if (!im) return;
      a = zAdresyEbad();
      if (!a) {
        stavStranky = { ok: false, text: 'neplatná adresa – neukládám' };
        return;
      }
      const zPrehlizece = cisloZPrehlizece();
      if (zPrehlizece && zPrehlizece.cislo !== a.snimek) {
        // Adresa za koncem knihy: web sám ukáže jiný snímek. Jinak se lišta mohla jen opozdit. V obou případech se
        // neukládá a stránka se ještě chvíli kontroluje (změna výběru v liště sama pozorovatele nespustí).
        const { cislo, pocet } = zPrehlizece, k = klicEbad(a);
        if (a.snimek > pocet) {
          stavStranky = { ok: false, text: `snímek ${a.snimek} v knize není, kniha má jen ${pocet} – neukládám` };
          nastavEbad(a, 'pozor', `Snímek ${a.snimek} v knize není – kniha má jen ${pocet}. Web ukazuje jiný, neukládá se.`);
        } else stavStranky = { ok: false, text: `nesouhlasí číslo snímku (adresa ${a.snimek}, prohlížeč ${cislo}) – neukládám` };
        if (k !== nesedi.klic) { nesedi = { klic: k, pokusu: 0 }; console.info('Snímkovač:', stavStranky.text); }
        if (nesedi.pokusu++ < 15) { clearTimeout(casovac); casovac = setTimeout(ulozitAktualni, 1000); }
        return;
      }
      nesedi = { klic: '', pokusu: 0 };
      kniha = a.druh === 'a' ? await nazevArchivalie(a.id) : nazevKnihyEbad();
    } else {
      im = nejvetsiObrazek();
      if (!im) return;
      const s = (im.currentSrc || im.src || '').split(';jsessionid=')[0];
      a = { druh: 'web', id: location.hostname, snimek: hash(s) };
      kniha = (document.title || '').trim().slice(0, 80);
    }
    stavStranky = { ok: true, text: '' };
    if (!im.complete || !im.naturalWidth) return;   // ještě se načítá; zavolá se znovu po události load
    const src = (im.currentSrc || im.src || '').split(';jsessionid=')[0];
    if (!src || (src === posledniSrc && !znovu)) return;
    posledniSrc = src;
    nastavEbad(a, 'pozor', `Snímek ${a.snimek}: ukládám…`);
    let blob;
    try {
      const c = document.createElement('canvas');
      c.width = im.naturalWidth;
      c.height = im.naturalHeight;
      c.getContext('2d').drawImage(im, 0, 0);
      blob = await new Promise(ok => c.toBlob(ok, 'image/jpeg', 0.92));
    } catch (e) {
      stavStranky = { ok: false, text: 'obrázek nejde přečíst (pochází z jiného serveru)' };
      nastavEbad(a, 'chyba', `✗ Snímek ${a.snimek} NENÍ uložený – obrázek nejde přečíst`);
      console.warn('Snímkovač: obrázek nejde přečíst (canvas)', e);
      return;
    }
    if (!blob) return;
    const dataUrl = await new Promise(ok => {
      const r = new FileReader();
      r.onload = () => ok(r.result);
      r.readAsDataURL(blob);
    });
    const meta = {
      adresa: location.origin + location.pathname,
      obrazek: src.split('?')[0],
      druh: a.druh,
      matrikaId: a.id,
      snimek: a.snimek,
      kniha,
      cas: new Date().toISOString(),
      sirka: im.naturalWidth,
      vyska: im.naturalHeight,
      uzivatel_zobrazil: true
    };
    if (znovu) meta.ulozeno_znovu = true;
    if (!JE_EBAD) meta.obrazek = src;   // u obecného webu je adresa obrázku jediný klíč k jeho nalezení
    try {
      const r = await chrome.runtime.sendMessage({ typ: 'uloz', dataUrl, meta, znovu: !!znovu });
      if (r && r.duvod === 'uz-ulozeno') stavStranky = { ok: true, text: '', uz: r.kdy || true };
      if (JE_EBAD) {   // trvalý odznak místo krátkého oznámení
        const n = a.snimek;
        if (r && r.duvod === 'uz-ulozeno') nastavEbad(a, 'ok', `✓ Snímek ${n} je uložený${datumCas(r.kdy)}`);
        else if (r && r.ulozeno) nastavEbad(a, 'ok', `✓ Snímek ${n} ${znovu ? 'uložen znovu' : 'uložen'}`);
        else if (r && r.duvod === 'vypnuto') nastavEbad(a, 'chyba', `✗ Snímek ${n} NENÍ uložený – Snímkovač je vypnutý`);
        else nastavEbad(a, 'chyba', `✗ Snímek ${n} NENÍ uložený – v Snímkovači klikni na „Uložit znovu“`);
      } else if (r && r.duvod === 'uz-ulozeno') oznameni(`Snímek ${a.snimek} už máš uložený`, 'info');
      else if (r && r.ulozeno) oznameni(`${znovu ? 'Uloženo znovu' : 'Uloženo'} – snímek ${a.snimek}`, 'ok');
      else if (r && r.chyba) oznameni('Nepovedlo se uložit – zkus to znovu', 'chyba');
    } catch (e) {
      console.warn('Snímkovač: zpráva se nepodařila', e);
      nastavEbad(a, 'chyba', `✗ Snímek ${a.snimek} NENÍ uložený – obnov stránku (F5)`);
    }
  }

  // Krátké oznámení vpravo dole na 2,5 s (jen na obrazovce, nic se neodesílá)
  function oznameni(text, druh = 'ok') {
    const d = document.createElement('div');
    const t = document.createElement('span');
    t.style.cssText = `display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:8px;background:${TECKY[druh] || TECKY.ok}`;
    d.append(t, document.createTextNode(text));
    d.style.cssText = 'position:fixed;right:16px;bottom:16px;z-index:2147483647;padding:8px 14px;border-radius:8px;'
      + 'background:#24292f;color:#fff;font:13px/1.3 system-ui,"Segoe UI",sans-serif;box-shadow:0 4px 14px rgba(0,0,0,.3);'
      + 'pointer-events:none;transition:opacity .4s';
    document.body.appendChild(d);
    setTimeout(() => { d.style.opacity = '0'; }, 2100);
    setTimeout(() => d.remove(), 2600);
  }

  // Krátká prodleva, aby se stihla přepsat adresa stránky i hlavička (stránka je jednostránková aplikace).
  function naplanovat() {
    clearTimeout(casovac);
    casovac = setTimeout(ulozitAktualni, 800);
  }

  document.addEventListener('load', e => {
    if (e.target && (JE_EBAD ? e.target.id === 'scanImage' : e.target.tagName === 'IMG')) naplanovat();
  }, true);

  const pozorovatel = new MutationObserver(() => naplanovat());
  pozorovatel.observe(document.documentElement, {
    subtree: true, childList: true, attributes: true, attributeFilter: ['src']
  });

  naplanovat();   // snímek už může být načtený, než se skript spustil
})();
