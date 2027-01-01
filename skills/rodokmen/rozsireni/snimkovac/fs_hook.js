// Snímkovač – háček pro FamilySearch (prohlížeč snímků na /ark:/61903/…, od 0.24.0). Běží ve světě stránky (MAIN), jen
// když uživatel web sám povolil. Prohlížeč skládá stranu z obyčejných obrázků <img> …/image_files/<úroveň>/<x>_<y>.jpg
// z jiného serveru; rozměr strany je v …/image.xml, který si stránka načte sama. Háček NIC NESTAHUJE, nelistuje
// ani nepřibližuje: z polohy obrázků na obrazovce spočítá, kterou část strany vidíš, a předá ji osd.js (stejný protokol
// jako ostatní háčky). Když dlaždice nejde přečíst (cizí server), vyfotí rozšíření viditelnou část záložky.
(() => {
  if (window.__snimkovacFs) return;
  window.__snimkovacFs = true;
  const TAG = 'snimkovac-osd';
  const posli = (typ, data) => window.postMessage({ [TAG]: typ, ...data }, location.origin);
  const JE_POPIS = /^(.*\/deepzoomcloud\/dz\/.+)\.xml(?:[?#]|$)/i;
  const JE_DLAZDICE = /^(.*\/deepzoomcloud\/dz\/.+)_files\/(\d+)\/(\d+)_(\d+)\.(?:jpe?g|png|webp)/i;
  const rozkoduj = u => { try { return decodeURIComponent(String(u || '')); } catch (x) { return String(u || ''); } };
  const cele = u => { try { return rozkoduj(new URL(u, location.href).href); } catch (x) { return rozkoduj(u); } };

  // --- rozměr strany z popisu, který si stránka načetla sama ---
  const popisy = new Map();   // základ adresy → {sirka, vyska, dlazdice, presah, maxLevel}
  function zPopisu(url, text) {
    const m = cele(url).match(JE_POPIS);
    if (!m) return;
    const n = jm => { const x = String(text).match(new RegExp('\\b' + jm + '\\s*=\\s*["\'](\\d+)["\']', 'i')); return x ? +x[1] : 0; };
    const sirka = n('Width'), vyska = n('Height');
    if (!sirka || !vyska) return;
    popisy.set(m[1], { sirka, vyska, dlazdice: n('TileSize') || 256, presah: n('Overlap'), maxLevel: Math.ceil(Math.log2(Math.max(sirka, vyska))) });
  }
  try {
    const XO = XMLHttpRequest.prototype.open;
    XMLHttpRequest.prototype.open = function (m, url) {
      if (JE_POPIS.test(cele(url))) this.addEventListener('load', () => {
        try {
          const t = this.responseType;
          if (this.status !== 200) return;
          if (t === '' || t === 'text') zPopisu(url, this.responseText);
          else if (t === 'document' && this.responseXML) zPopisu(url, new XMLSerializer().serializeToString(this.responseXML));
          else if (t === 'blob') this.response.text().then(x => zPopisu(url, x));
          else if (t === 'arraybuffer') zPopisu(url, new TextDecoder().decode(this.response));
        } catch (x) { /* nic */ }
      });
      return XO.apply(this, arguments);
    };
    const F = window.fetch;
    window.fetch = function (vstup) {
      const url = typeof vstup === 'string' ? vstup : (vstup && (vstup.url || vstup.href)) || '';
      const r = F.apply(this, arguments);
      if (JE_POPIS.test(cele(url))) r.then(o => { if (o.ok) o.clone().text().then(t => zPopisu(url, t)).catch(() => {}); }).catch(() => {});
      return r;
    };
  } catch (x) { /* nejde – panel řekne, že chybí rozměr */ }

  // --- co je právě vidět ---
  // Viditelná oblast prohlížeče: okno oříznuté všemi rodiči, kteří přesah schovávají
  function oblast(im) {
    let x0 = 0, y0 = 0, x1 = innerWidth, y1 = innerHeight;
    for (let e = im.parentElement; e && e !== document.documentElement; e = e.parentElement) {
      if (e === document.body) break;
      const s = getComputedStyle(e);
      if (s.overflowX === 'visible' && s.overflowY === 'visible') continue;
      const r = e.getBoundingClientRect();
      x0 = Math.max(x0, r.left); y0 = Math.max(y0, r.top); x1 = Math.min(x1, r.right); y1 = Math.min(y1, r.bottom);
    }
    return [x0, y0, x1, y1];
  }
  function otoceno(im) {
    for (let e = im; e && e !== document.body; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.rotate && s.rotate !== 'none' && parseFloat(s.rotate) % 360) return true;
      if (s.transform && s.transform !== 'none') {
        const m = new DOMMatrixReadOnly(s.transform);
        if (Math.abs(m.b) > 0.001 || Math.abs(m.c) > 0.001 || m.a < 0 || m.d < 0) return true;
      }
    }
    return false;
  }

  let duvodProc = '';
  // {zaklad, info, s (bodů obrazovky na bod strany), ox, oy (levý horní roh strany v okně), ob (viditelná oblast), dl, uplne}
  function pohled() {
    duvodProc = '';
    const vse = [];
    for (const im of document.images) {
      const m = cele(im.currentSrc || im.src).match(JE_DLAZDICE);
      if (!m) continue;
      const r = im.getBoundingClientRect();
      if (r.width < 1 || r.height < 1) continue;
      vse.push({ im, r, zaklad: m[1], level: +m[2], x: +m[3], y: +m[4], hotova: im.complete && im.naturalWidth > 0 });
    }
    if (!vse.length) return null;
    const ob = oblast(vse[0].im);
    const vidim = vse.filter(d => d.r.right > ob[0] && d.r.left < ob[2] && d.r.bottom > ob[1] && d.r.top < ob[3]);
    if (!vidim.length) return null;
    // při přepnutí strany jsou chvíli vidět dvě: platí ta, která zabírá víc místa, a do té doby se neukládá
    const plocha = new Map();
    for (const d of vidim) plocha.set(d.zaklad, (plocha.get(d.zaklad) || 0) + d.r.width * d.r.height);
    const zaklad = [...plocha].sort((a, b) => b[1] - a[1])[0][0];
    const i = popisy.get(zaklad);
    if (!i) { duvodProc = 'Neznám rozměr strany – obnov stránku (F5).'; return null; }
    const info = { ...i, zdroj: zaklad.slice(-300), rucne: true };
    const dl = vidim.filter(d => d.zaklad === zaklad), hotove = dl.filter(d => d.hotova);
    if (!hotove.length) return null;
    if (otoceno(hotove[0].im)) { duvodProc = 'Strana je otočená. Vrať ji do původní polohy, otočenou neukládám.'; return null; }
    const level = Math.max(...dl.map(d => d.level));
    for (const d of hotove) {
      const k = d.skala = Math.pow(2, d.level - i.maxLevel), ov = i.presah, ts = i.dlazdice;
      d.rect = [(d.x * ts - (d.x > 0 ? ov : 0)) / k, (d.y * ts - (d.y > 0 ? ov : 0)) / k, d.im.naturalWidth / k, d.im.naturalHeight / k];
      d.s = d.r.width / d.rect[2];
    }
    const nej = hotove.filter(d => d.level === level);
    if (!nej.length) return { zaklad, info, dl: hotove, uplne: false };
    const stred = a => a.sort((x, y) => x - y)[a.length >> 1];
    const s = stred(nej.map(d => d.s));
    const ox = stred(nej.map(d => d.r.left - d.rect[0] * s)), oy = stred(nej.map(d => d.r.top - d.rect[1] * s));
    // pojistka: všechny dlaždice musí ležet tam, kde podle čísel mají (jinak je strana otočená nebo se právě posouvá)
    if (nej.some(d => Math.abs(d.r.left - d.rect[0] * s - ox) > 4 || Math.abs(d.r.top - d.rect[1] * s - oy) > 4)) {
      duvodProc = 'Poloha strany nesedí (otočená, nebo se ještě hýbe), zatím neukládám.'; return null;
    }
    // viditelná část strany v bodech strany a kontrola, že je celá z načtených dlaždic nejjemnější úrovně
    const v = [Math.max(0, (ob[0] - ox) / s), Math.max(0, (ob[1] - oy) / s), Math.min(i.sirka, (ob[2] - ox) / s), Math.min(i.vyska, (ob[3] - oy) / s)];
    if (v[2] - v[0] < 10 || v[3] - v[1] < 10) return null;
    const mam = new Set(nej.map(d => d.x + '/' + d.y)), t = i.dlazdice / nej[0].skala, okraj = 2 / s;
    let uplne = plocha.size === 1;
    for (let y = Math.floor((v[1] + okraj) / t); uplne && y * t < v[3] - okraj; y++)
      for (let x = Math.floor((v[0] + okraj) / t); x * t < v[2] - okraj; x++) if (!mam.has(x + '/' + y)) { uplne = false; break; }
    return { zaklad, info, s, ox, oy, ob, v, dl: hotove, uplne, skalaDl: nej[0].skala };
  }

  const vyrezPohledu = p => [(p.ob[0] - p.ox) / p.s / p.info.sirka, (p.ob[1] - p.oy) / p.s / p.info.vyska,
                             (p.ob[2] - p.ox) / p.s / p.info.sirka, (p.ob[3] - p.oy) / p.s / p.info.vyska];
  let focenim = false;
  function stav(p) {
    if (!p || !p.s) return;
    // obraz má nejvýš tolik bodů, kolik má načtená dlaždice, i kdyby ho obrazovka roztáhla
    const hustota = Math.min(window.devicePixelRatio || 1, p.skalaDl / p.s);
    posli('stav', { info: p.info, procent: Math.round(p.s * 100), hustota, focenim, okno: [p.ob[2] - p.ob[0], p.ob[3] - p.ob[1]], pohled: vyrezPohledu(p) });
  }

  // --- uložení toho, co je vidět ---
  const odeslane = new Set();
  let pokusu = 0, klicPohledu = '', casZmeny = 0, vyfoceno = '', cekani = 0, posledniZaklad = '', posledniDuvod = '', casovac = null, casovacZnovu = null;

  // přímo z dlaždic; false = dlaždice nejde přečíst (cizí server bez povolení)
  function zDlazdic(p) {
    for (const d of p.dl) {
      const k = `${p.zaklad}|${d.level}/${d.x}/${d.y}`;
      if (odeslane.has(k)) continue;
      const c = document.createElement('canvas');
      c.width = d.im.naturalWidth; c.height = d.im.naturalHeight;
      const g = c.getContext('2d');
      g.drawImage(d.im, 0, 0);
      try { g.getImageData(0, 0, 1, 1); } catch (x) { return false; }
      odeslane.add(k);
      c.toBlob(blob => { if (blob) posli('dlazdice', { info: p.info, level: d.level, x: d.x, y: d.y, skala: d.skala, rect: d.rect, blob }); }, 'image/jpeg', 0.95);
    }
    return true;
  }

  // Ovládání prohlížeče nad stranou by bylo na fotce vidět → osd.js označené prvky na dobu focení skryje
  function oznacPrekryvy(p, [x, y, w, h]) {
    for (const e of document.querySelectorAll('[data-snimkovac-skryt]')) e.removeAttribute('data-snimkovac-skryt');
    const obaly = new Set();
    for (const d of p.dl) for (let e = d.im; e; e = e.parentElement) obaly.add(e);
    for (const e of document.body.querySelectorAll('*')) {
      if (obaly.has(e) || e.closest('[data-snimkovac-mapa]')) continue;
      const r = e.getBoundingClientRect();
      if (!r.width || !r.height || r.right <= x || r.left >= x + w || r.bottom <= y || r.top >= y + h) continue;
      e.setAttribute('data-snimkovac-skryt', '1');
    }
  }
  function vyfot(p) {
    if (window.top !== window) return posli('ladeni', { duvod: 'prohlížeč je ve vloženém rámu – snímek obrazovky neumím' });
    if (!focenim) { focenim = true; stav(p); }
    if (vyfoceno === klicPohledu || pokusu >= 4) return;
    vyfoceno = klicPohledu; pokusu++;
    const [x0, y0, x1, y1] = p.v;
    const klient = [p.ox + x0 * p.s, p.oy + y0 * p.s, (x1 - x0) * p.s, (y1 - y0) * p.s];
    oznacPrekryvy(p, klient);
    posli('zachyt-obrazovku', { info: p.info, rect: [x0, y0, x1 - x0, y1 - y0], hustota: Math.min(window.devicePixelRatio || 1, p.skalaDl / p.s),
                                klient, okno: [innerWidth, innerHeight], prepsat: true, pohledKlic: vyrezPohledu(p).map(x => x.toFixed(4)).join('/'), pokus: pokusu });
  }

  // Skládat se smí, jen když to fs_stahni.js pro otevřenou stranu dovolí (jinak ji stahuje tlačítko webu, nebo je zakázaná)
  let skladat = '';
  function zachyt() {
    if (!skladat || skladat !== location.pathname) return;
    const p = pohled();
    if (!p || klic(p) !== klicPohledu) return;   // mezitím se pohnul; hlidej() naplánuje znovu
    if (!p.uplne) {                              // část strany se teprve načítá: počkat, nic nestahovat (nejvýš 2 minuty)
      if (++cekani <= 80) casovac = setTimeout(zachyt, 1500);
      return posli('nenacteno', { konec: cekani > 80 });
    }
    if (cekani) { cekani = 0; posli('nenacteno', { hotovo: true }); }
    if (!zDlazdic(p)) vyfot(p);
  }

  const klic = p => p.s ? `${p.zaklad}|${p.s.toFixed(4)}|${Math.round(p.ox)}|${Math.round(p.oy)}|${p.ob.map(Math.round).join(',')}|${devicePixelRatio}` : `${p.zaklad}|?`;
  let pripojeno = false;
  function hlidej() {
    const p = pohled();
    if (!p) {
      if (duvodProc) {
        if (!pripojeno) { pripojeno = true; posli('pripojeno', {}); }
        if (duvodProc !== posledniDuvod) posli('ladeni', { duvod: duvodProc });
      }
      posledniDuvod = duvodProc;
      return;
    }
    if (posledniDuvod) { posledniDuvod = ''; klicPohledu = ''; posli('nenacteno', { hotovo: true }); }
    if (!pripojeno) { pripojeno = true; posli('pripojeno', {}); }
    if (p.zaklad !== posledniZaklad) { if (posledniZaklad) posli('otevreno', {}); posledniZaklad = p.zaklad; }
    const k = klic(p);
    if (k === klicPohledu) return;
    klicPohledu = k; casZmeny = Date.now(); vyfoceno = ''; pokusu = 0; cekani = 0;
    stav(p);
    clearTimeout(casovac); clearTimeout(casovacZnovu);
    casovac = setTimeout(zachyt, 1500);
  }
  setInterval(hlidej, 400);   // čte jen polohu obrázků na stránce

  window.addEventListener('message', e => {
    if (e.source === window && e.data && e.data[TAG] === 'fs-stav') {
      skladat = e.data.stav === 'skladej' ? location.pathname : '';
      if (skladat) { vyfoceno = ''; pokusu = 0; clearTimeout(casovacZnovu); casovacZnovu = setTimeout(zachyt, 300); }
      return;
    }
    if (e.source !== window || !e.data || e.data[TAG + '-pokyn'] === undefined || !posledniZaklad) return;
    const pk = e.data[TAG + '-pokyn'];
    if (pk === 'znovu') { vyfoceno = ''; odeslane.clear(); clearTimeout(casovacZnovu); casovacZnovu = setTimeout(zachyt, 1500); }
    if (pk === 'stav') { vyfoceno = ''; pokusu = 0; odeslane.clear(); stav(pohled()); clearTimeout(casovacZnovu); casovacZnovu = setTimeout(zachyt, 300); }
    // 'prejdi' (přiblížení na pole) tenhle prohlížeč zvenku neumí – přibližuje a posouvá uživatel sám
  });
})();
