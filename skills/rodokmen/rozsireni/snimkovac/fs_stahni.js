// Snímkovač – FamilySearch: stažení strany jejím vlastním tlačítkem (0.24.0).
// Když otevřeš stranu a chvíli na ní zůstaneš, jednou za tebe klikne na tlačítko „Stáhnout“, které web sám nabízí.
// Nelistuje, neotevírá další strany, stejnou stranu nestahuje dvakrát a nic nepotvrzuje za tebe (podmínky, přihlášení).
// Když web stažení u strany nedovoluje, neuloží se vůbec. Bez tlačítka (vypnutá volba) se strana skládá z toho, co vidíš.
(() => {
  if (window.__snimkovacFsStahni) return;
  window.__snimkovacFsStahni = true;
  if (!/(^|\.)familysearch\.org$/.test(location.hostname) || window.top !== window) return;
  const TAG = 'snimkovac-osd', KLID = 2500, HLEDAM = 10000;
  const spi = ms => new Promise(ok => setTimeout(ok, ms));
  const zivy = () => { try { return !!(chrome.runtime && chrome.runtime.id); } catch (e) { return false; } };
  let ted = { text: '', stav: '' }, kdy = '';
  const hlas = (text, stav) => { ted = { text, stav, ark: arkTed() }; stitek(); window.postMessage({ [TAG]: 'fs-stav', text, stav }, location.origin); };

  // 0.24.1: velký štítek dole uprostřed – na první pohled je vidět, jestli otevřenou stranu máš, nebo ne
  const BARVY = { ano: '#1a7f37', ne: '#cf222e', ceka: '#0969da', ty: '#9a6700' };
  let el = null;
  function stitek() {
    // 0.25.4: po načtení nové verze rozšíření zůstane v otevřené stránce mrtvý skript. Musí to být vidět, jinak vypadá, že web nestahuje.
    const mrtvy = !zivy();
    if (mrtvy && [...document.querySelectorAll('[data-snimkovac-stitek]')].some(x => x !== el)) { if (el) el.remove(); return; }   // nová verze už běží
    const s = mrtvy ? 'odpojeno' : ted.stav && ted.ark !== arkTed() ? 'ceka' : ted.stav;   // adresa už je jiná → štítek předchozí strany neplatí
    if (!arkTed() || !s || s === 'skladej') { if (el) { el.remove(); el = null; } return; }
    if (!el || !el.isConnected) {
      el = document.createElement('div');
      el.setAttribute('data-snimkovac-stitek', '1');
      el.setAttribute('role', 'status');
      el.style.cssText = 'position:fixed;left:50%;bottom:18px;transform:translateX(-50%);z-index:2147483646;pointer-events:none;max-width:70vw;'
        + 'padding:10px 20px;border-radius:12px;color:#fff;text-align:center;font:700 17px/1.35 system-ui,"Segoe UI",sans-serif;box-shadow:0 4px 18px rgba(0,0,0,.4);border:2px solid #fff';
      const maly = document.createElement('div');
      maly.style.cssText = 'font-weight:400;font-size:13px';
      el.append(document.createElement('div'), maly);
      document.body.appendChild(el);
    }
    const pole = document.querySelector('input[type=number]');
    const strana = pole && /^\d+$/.test(pole.value) ? `Strana ${pole.value}` : 'Strana';
    const [druh, velky, maly] = mrtvy ? ['ne', '✗ Snímkovač se odpojil a NESTAHUJE', 'načetla se jeho nová verze – stiskni F5'] : s === 'hotovo' ? ['ano', `✓ ${strana} JE stažená`, kdy ? 'uloženo ' + kdy : '']
      : s === 'prace' ? ['ceka', `${strana}: stahuji…`, ''] : s === 'ceka' ? ['ceka', `${strana}: zatím není stažená`, 'chvilku na ní zůstaň, stáhnu ji']
      : [s === 'ty' ? 'ty' : 'ne', `✗ ${strana} NENÍ stažená`, ted.text];
    el.style.background = BARVY[druh];
    el.dataset.stav = druh;
    if (el.firstChild.textContent !== velky) el.firstChild.textContent = velky;
    if (el.lastChild.textContent !== maly) el.lastChild.textContent = maly;
  }
  const casem = iso => { const d = new Date(iso); return isNaN(d) ? '' : d.toLocaleString('cs-CZ', { day: 'numeric', month: 'numeric', year: 'numeric', hour: '2-digit', minute: '2-digit' }); };
  // stranu staženou dřív poznat hned po otevření, bez čekání
  async function uzMam(a) {
    const d = (await chrome.storage.local.get('videno')).videno || {};
    if (arkTed() !== a || !d['fs_' + a]) return;
    kdy = casem(d['fs_' + a]);
    if (zapnuto && !bezi && ark === a) rozhodni('Tuhle stranu už máš staženou.', 'hotovo');
  }
  const arkTed = () => (decodeURIComponent(location.pathname).match(/\/ark:\/61903\/(3:[^/]+)/) || [])[1] || '';

  let zapnuto = true;
  chrome.storage.local.get('fsTlacitko').then(d => { zapnuto = d.fsTlacitko !== false; });
  chrome.storage.onChanged.addListener(z => { if (z.fsTlacitko) { zapnuto = z.fsTlacitko.newValue !== false; hotove = ''; arkOd = Date.now(); } });

  const videt = e => { const r = e.getBoundingClientRect(); return r.width > 4 && r.height > 4 && getComputedStyle(e).visibility !== 'hidden'; };
  const popisek = e => [e.getAttribute('aria-label'), e.getAttribute('title'), e.textContent].map(t => (t || '').replace(/\s+/g, ' ').trim());
  // celý popisek musí být „Stáhnout“, „Stáhnout snímek“, „Download JPG“… – ne třeba „Stáhnout aplikaci“
  const JE_STAHNOUT = /^(stáhnout|stažení|stahovat|download|herunterladen|télécharger|descargar|scarica|baixar|pobierz|скачать)( (tento |this |the )?(snímek|obrázek|obraz|soubor|stranu|image|images|file|page|jpe?g|bild|datei))?( \(?jpe?g\)?)?$/i;
  const JE_JPG = /^(\S+ ){0,3}\.?jpe?g\b.{0,20}$/i;
  function tlacitko(kde) {
    const vse = [...kde.querySelectorAll('button, [role=button], [role=menuitem], a')].filter(e => {
      if (e.closest('[data-snimkovac-mapa]') || !videt(e)) return false;
      if (e.tagName === 'A' && e.getAttribute('href') && !e.hasAttribute('download') && !/^(blob:|#|javascript:)/.test(e.getAttribute('href'))) return false;
      return popisek(e).some(t => JE_STAHNOUT.test(t));
    });
    return vse.find(e => !zakazane(e)) || vse[0] || null;
  }
  const zakazane = e => e.disabled || e.getAttribute('aria-disabled') === 'true';
  const okna = () => [...document.querySelectorAll('[role=dialog], [role=alertdialog], dialog[open], [role=menu]')].filter(videt);

  // Po kliknutí může web ukázat volbu formátu: vybrat JPG a potvrdit. Cokoli jiného nechat na člověku.
  async function dokonciOkno(predtim, ark, jeHotovo) {
    for (let n = 0; n < 12 && !jeHotovo(); n++) {
      await spi(500);
      if (arkTed() !== ark) return '';
      const o = okna().find(x => !predtim.has(x));
      if (!o) continue;
      if (/souhlas|podmínk|agree|terms|přihlás|sign in|log in|captcha/i.test(o.textContent || '')) return 'FamilySearch se na něco ptá. Přečti si to a stažení dokonči sám.';
      const jpg = [...o.querySelectorAll('[role=radio], input[type=radio], [role=menuitem], label, button')].filter(videt)
        .find(e => popisek(e).some(t => JE_JPG.test(t)) || /jpe?g/i.test(e.value || ''));
      if (jpg) { jpg.click(); await spi(500); }
      if (jeHotovo() || arkTed() !== ark || !o.isConnected) return '';
      const b = tlacitko(o);
      if (b && b !== jpg && !zakazane(b)) { b.click(); return ''; }
      if (!jpg) return 'Vyber v okně formát JPG a stažení potvrď.';
      return '';
    }
    return '';
  }

  // Poslal web po kliknutí data strany? Podle toho se pozná, jestli stažení nezačal web, nebo soubor neuložil prohlížeč.
  let dataOd = 0;
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (/\/\$dist(?:[?#]|$)/.test(rozkoduj(e.name))) dataOd = Date.now(); }).observe({ type: 'resource' }); } catch (e) { /* bez rozlišení */ }
  function rozkoduj(u) { try { return decodeURIComponent(u); } catch (e) { return u; } }
  const procNe = od => dataOd >= od ? 'FamilySearch stranu poslal, ale prohlížeč soubor neuložil. Podívej se vpravo do adresního řádku, jestli Chrome neblokuje stahování.'
    : 'FamilySearch po kliknutí do minuty nic neposlal.';

  function popisStrany(ja) {
    const pole = document.querySelector('input[type=number]');
    const kniha = window.__snimkovacFsKniha ? window.__snimkovacFsKniha() : '';
    const cat = new URL(location.href).searchParams.get('cat');
    return { host: location.hostname, ark: ja, matrikaId: kniha || ja.replace(/[^\w-]+/g, '_'),
             snimek: pole && /^\d+$/.test(pole.value) ? parseInt(pole.value, 10) : ja.replace(/[^\w-]+/g, '_'),
             nazev: (document.title || '').split('|')[0].trim().slice(0, 150),
             adresa: location.origin + location.pathname + (cat ? '?cat=' + cat : '') };
  }

  // Když na „Stáhnout“ klikne sám uživatel, soubor se jen pojmenuje a uloží mezi ostatní (0.25.4). Klik se nijak nemění.
  async function rucne() {
    const ja = arkTed(), od = Date.now();
    if (!ja || bezi || !zivy()) return;   // při automatickém stahování už se na soubor čeká
    bezi = true;
    try {
      const r = await chrome.runtime.sendMessage({ typ: 'fs-cekej', popis: popisStrany(ja), rucne: true });
      if (!r || !r.ok) return;
      hlas('Ukládám stranu, kterou sis stáhl…', 'prace');
      const v = (await chrome.runtime.sendMessage({ typ: 'fs-vysledek' })) || { ok: false };
      if (v.ok) { chyb = 0; kdy = casem(new Date()); }
      if (arkTed() === ja) { ark = ja; rozhodni(v.ok ? `Celá strana stažena: ${v.soubor}` : (v.nezacalo ? procNe(od) : v.chyba) || 'Stažení se nepovedlo.', v.ok ? 'hotovo' : 'chyba'); }
    } catch (e) { /* rozšíření neodpovídá – štítek to ukáže */ } finally { bezi = false; }
  }
  document.addEventListener('click', e => {
    if (!e.isTrusted || !e.target.closest) return;
    const b = e.target.closest('button, [role=button], [role=menuitem], a');
    if (b && !zakazane(b) && b === tlacitko(b.parentElement || document)) rucne();
  }, true);

  let ark = '', arkOd = 0, hotove = '', bezi = false, chyb = 0;
  const rozhodni = (text, stav) => { hotove = ark; hlas(text, stav); };
  async function krok() {
    stitek();
    if (!zivy() || bezi) return;
    const a = arkTed();
    if (a !== ark) { ark = a; arkOd = Date.now(); hotove = ''; kdy = ''; hlas(a ? 'Čekám, až se strana ukáže…' : '', a ? 'ceka' : ''); if (a) uzMam(a).catch(() => {}); }
    if (!ark || hotove === ark || document.hidden) return;
    const cas = Date.now() - arkOd;
    const dlazdice = [...document.images].some(i => /deepzoomcloud/.test(i.src) && i.complete && i.naturalWidth);
    if (cas < KLID || !dlazdice) return;
    const b = tlacitko(document);
    if (b && zakazane(b)) {
      if (cas < HLEDAM) return;   // tlačítko se může zpřístupnit, až se strana donačte
      return rozhodni('FamilySearch u této strany stažení nedovoluje, neukládám ji.', 'zakazano');
    }
    if (!zapnuto) return rozhodni('', 'skladej');
    if (!b) return cas < HLEDAM ? undefined : rozhodni('Tlačítko ke stažení jsem nenašel. Když u strany opravdu není, neukládej ji.', 'neni');
    if (chyb >= 2) return rozhodni('Stažení se dvakrát nepovedlo, dál sám neklikám. Klikni na „Stáhnout“ ty, soubor uložím.', 'chyba');

    bezi = true;
    const ja = ark;
    try {
      const r = await chrome.runtime.sendMessage({ typ: 'fs-cekej', popis: popisStrany(ja) });
      if (!r || !r.ok) return rozhodni(r && r.uz ? 'Tuhle stranu už máš staženou.' : (r && r.duvod) || 'Stažení se nepodařilo připravit.', r && r.uz ? 'hotovo' : 'chyba');
      if (arkTed() !== ja) { await chrome.runtime.sendMessage({ typ: 'fs-zrus' }); return; }
      hlas('Stahuji stranu tlačítkem FamilySearch…', 'prace');
      let vysledek = null;
      const slib = chrome.runtime.sendMessage({ typ: 'fs-vysledek' }).then(v => { vysledek = v || { ok: false }; });
      const predtim = new Set(okna()), od = Date.now();
      b.click();
      const vzkaz = await dokonciOkno(predtim, ja, () => vysledek);
      if (vzkaz && !vysledek) hlas(vzkaz, 'ty');
      await slib;
      if (vysledek.ok) { chyb = 0; kdy = casem(new Date()); } else chyb++;
      if (arkTed() === ja) { ark = ja; rozhodni(vysledek.ok ? `Celá strana stažena: ${vysledek.soubor}` : ((vysledek.nezacalo ? procNe(od) : vysledek.chyba) || 'Stažení se nepovedlo.'), vysledek.ok ? 'hotovo' : 'chyba'); }
    } catch (e) {
      if (zivy() && arkTed() === ja) rozhodni('Stažení se nepovedlo: ' + String(e.message || e).slice(0, 80), 'chyba');
    } finally { bezi = false; }
  }
  setInterval(stitek, 150);
  setInterval(krok, 500);
})();
