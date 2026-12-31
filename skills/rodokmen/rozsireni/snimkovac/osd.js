// Snímkovač – dlaždicové prohlížeče (OpenSeadragon): minimapa pokrytí, ukládání dlaždic, poskládání snímku.
// Běží v izolovaném světě rozšíření vedle content.js; s háčkem osd_hook.js (svět stránky) mluví přes postMessage.
// Dlaždice se ukládají do úložiště rozšíření (IndexedDB ve workeru), takže se snímek doskládává i při dalších
// návštěvách. Barvy minimapy: šedá = nic, červená = pod minimem, oranžová = přehled (čitelná jména), světle zelená = čtení, tmavě zelená = záznam.
(() => {
  if (window.__snimkovacOsdUi) return;
  window.__snimkovacOsdUi = true;
  const TAG = 'snimkovac-osd';
  let info = null, procent = null, pohled = null, aktivni = false;
  let dlazdice = [];   // {skala, rect} pro tento snímek (z úložiště i nové)
  // změřeno na MZA 14. 11. 2026: 25 % jména čitelná, 50 % skoro jako plné; AHMP: 58 % drobné písmo měkké, 70–80 % ostré
  const VYCHOZI_PRAHY = { min: 25, ideal: 50, zapis: 75 };
  let prahy = { ...VYCHOZI_PRAHY };
  const nastavPrahy = p => { prahy = { ...VYCHOZI_PRAHY, ...(p || {}) }; };
  let obrazKlic = null;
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
  let intervalPocitadla = null;
  function odpoj() { clearInterval(intervalPocitadla); clearTimeout(casovacUlozeni); if (box) { box.remove(); ukazOdpojeno(); } }
  // 0.22.2 (AP Z34 25. 12.): panel po obnovení rozšíření jen tiše zmizel a devět dalších stran se neuložilo → říct to
  function ukazOdpojeno() {
    if (document.querySelector('[data-snimkovac-odpojeno]')) return;
    const d = document.createElement('div');
    d.setAttribute('data-snimkovac-odpojeno', '1');
    d.style.cssText = 'position:fixed;left:12px;bottom:12px;z-index:2147483646;max-width:260px;padding:10px 12px;border-radius:10px;'
      + 'background:#cf222e;color:#fff;font:600 13px/1.4 system-ui,sans-serif;box-shadow:0 4px 16px rgba(0,0,0,.3)';
    d.textContent = 'Snímkovač se odpojil a teď NEUKLÁDÁ. Stiskni F5.';
    document.body.appendChild(d);
  }


  // --- totožnost snímku ---------------------------------------------------------------------------------------
  // FamilySearch (0.24.0): každá strana má vlastní adresu /ark:/61903/<označení>. Číslo strany je v políčku prohlížeče;
  // dokud do něj uživatel píše, platí číslo, které u téže strany bylo předtím (jinak by se strana uložila pod cizím číslem).
  const JE_FS = /(^|\.)familysearch\.org$/.test(location.hostname);
  const fsCisla = new Map();
  let fsText = '', fsStav = '';   // co dělá stahování tlačítkem webu (fs_stahni.js)
  // Kniha: číslo skupiny snímků z drobečkové cesty („#100000000“). Když stranu otevřeš přes sbírku, číslo na stránce není,
  // ale adresa a titulek mají značku knihy „wc=ABCD-123:…“, u všech stran stejnou (0.25.2; dřív měla každá strana svou složku).
  const FS_KNIHY = {};   // vlastní doplnění: značka knihy z adresy → číslo skupiny snímků
  function fsKniha() {
    const dgs = [...document.querySelectorAll('ol, nav, [class*="readcrumb"]')].map(e => ((e.textContent || '').match(/#\s*(\d{6,12})/) || [])[1]).find(Boolean);
    if (dgs) return dgs;
    const wc = (`${location.search} ${document.title || ''}`.match(/[?&]wc=([A-Z0-9]+-[A-Z0-9]+)(?=[^A-Z0-9-]|$)/i) || [])[1];
    return wc ? FS_KNIHY[wc.toUpperCase()] || wc.toUpperCase() : '';
  }
  window.__snimkovacFsKniha = fsKniha;   // totéž používá fs_stahni.js
  function popisFs(u) {
    const ark = (decodeURIComponent(u.pathname).match(/\/ark:\/61903\/([^/]+)/) || [])[1] || '';
    const pole = document.querySelector('input[type=number]');
    if (pole && /^\d+$/.test(pole.value) && !(pole === document.activeElement && fsCisla.has(ark))) fsCisla.set(ark, parseInt(pole.value, 10));
    const snimek = fsCisla.get(ark) || null;
    const id = fsKniha() || ark.replace(/[^\w-]+/g, '_') || 'familysearch';
    return { host: location.hostname, matrikaId: id, snimek: snimek || ark.replace(/[^\w-]+/g, '_'), obraz: ark, kniha: `FamilySearch ${id}`,
             nazev: (document.title || '').split('|')[0].trim().slice(0, 150), adresa: location.origin + u.pathname + (u.searchParams.get('cat') ? '?cat=' + u.searchParams.get('cat') : ''),
             klic: `${location.hostname}|${ark || u.pathname}` };
  }

  // Národní archiv – Vademecum (Zoomify, výběr stran select rowTxt). Stálý odkaz permalink?xid=…&scan=… je v adrese jen při
  // příchodu přes něj; při listování je tam PaginatorMedia.action?rowTxt=…&_sourcePage=…&__fp=… – poslední dvě hodnoty jsou
  // dočasné kódy formuláře a nesmí se uložit (0.25.5). Kniha se proto pozná podle názvu, xid se k ní pamatuje v prohlížeči.
  const bezDiakritiky = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/\W+/g, '_').replace(/^_+|_+$/g, '');
  let naPrvniObraz = '';
  function popisVademeca(u) {
    const cislo = t => /^\d+$/.test((t || '').trim()) ? parseInt(t, 10) : null;
    const pole = document.querySelector('[name=rowTxt], #rowTxt');
    const volby = pole && pole.options ? [...pole.options] : [];
    // Po výběru jiného čísla je do načtení nové stránky vidět ještě starý obraz → platí číslo, se kterým stránka přišla.
    // Kdyby web vyměnil obraz bez načtení stránky, platí vybrané číslo.
    const zdroj = (info && info.zdroj) || '';
    if (zdroj && !naPrvniObraz) naPrvniObraz = zdroj;
    const volba = (zdroj === naPrvniObraz && volby.find(o => o.defaultSelected)) || (volby.length ? volby[pole.selectedIndex] : null);
    const snimek = (volba && (cislo(volba.text) ?? cislo(volba.value))) ?? cislo(pole && !pole.options ? pole.value : '')
      ?? cislo(u.searchParams.get('scan'));
    // „JOSEFSKÝ KATASTR 1785 - 1875 • sign. pomůcky 001362/00 • č. pom. 1316“ → „NA č. pom. 1316 (JOSEFSKÝ KATASTR 1785 - 1875)“
    const nazev = [...document.querySelectorAll('a')].map(a => (a.textContent || '').replace(/\s+/g, ' ').trim()).find(t => /•/.test(t) && t.length < 300) || '';
    const casti = nazev.split('•').map(t => t.trim()).filter(Boolean);
    const znacka = casti[casti.length - 1] || '';
    const klicXid = `snimkovac_xid_${nazev}|${volby.length}`;
    let xid = (u.searchParams.get('xid') || '').replace(/[^\w-]/g, '');
    try {
      if (xid && nazev) localStorage.setItem(klicXid, xid);
      else if (nazev) xid = localStorage.getItem(klicXid) || '';
    } catch (x) { /* úložiště zakázané */ }
    // samotné „inv. č. 1665“ mají i jiné fondy → do označení patří i začátek názvu
    const id = nazev ? `${bezDiakritiky(znacka).slice(0, 25)}_${bezDiakritiky(casti[0]).slice(0, 28)}` : xid || 'na';
    const obraz = zdroj.split('/zoomify/').pop().replace(/^\/+/, '');
    return { host: location.hostname, matrikaId: id, snimek, obraz, nazev: nazev.slice(0, 200),
             kniha: nazev ? `NA ${znacka} (${casti[0].slice(0, 50)})` : `NA ${xid.slice(0, 8)}`,
             adresa: xid ? `${location.origin}/vademecum/permalink?xid=${xid}&scan=${snimek || ''}` : location.origin + location.pathname + (snimek ? `?rowTxt=${snimek}` : ''),
             adresa_trvala: !!xid, klic: `${location.hostname}|${id}|${snimek ?? (obraz || '?')}` };
  }

  function popisStranky() {
    const u = new URL(location.href);
    if (JE_FS) return popisFs(u);
    if (location.hostname === 'digi.ceskearchivy.cz') {   // SOA Třeboň: prohlížeč v rámu view.php
      const id = (document.querySelector('input[name=id]') || {}).value || u.searchParams.get('id') || '';
      const dp = document.getElementById('dirpage');
      const vyber = document.getElementById('page');
      const zVyberu = vyber && vyber.options[vyber.selectedIndex] ? (vyber.options[vyber.selectedIndex].text.match(/\d+/) || [])[0] : null;
      const snimek = parseInt((dp && /^\d+$/.test(dp.value) ? dp.value : zVyberu) || '0', 10) || null;
      let kniha = '';
      try { kniha = (window.top.document.title || '').trim(); } catch (x) { /* jiný původ */ }
      kniha = kniha || `SOA Třeboň ${id}`;
      return { host: location.hostname, matrikaId: id, snimek, obraz: '', kniha,
               // trvalý odkaz portálu má číslo o jedna větší než „Snímek N“ v prohlížeči (Bílsko 12: sn. 43 = /2231/44)
               adresa: `https://digi.ceskearchivy.cz/${id}/${snimek ? snimek + 1 : ''}`,
               klic: `${location.hostname}|${id}|${snimek}` };
    }
    // „Digitální badatelna“ (0.20.0, 10. 12. 2026): nový katalog AHMP (digi.ahmp.cz/pragapublica), SOA Litoměřice
    // (digi.soalitomerice.cz/digitalnibadatelna) a ZA Opava (digi.archives.cz/da) – stejný software. Svazek = entita
    // (myEntityUuid, /entityDetail/<id>, /vysledekDetail/<id> nebo atribut entityuuid), snímek = imageNumberSeparate
    // nebo vybraná volba select.getScanSelect („N%20uuid“). Adresa svazku se při listování nemění, proto bez čísla
    // snímku rozliší snímky cesta obrázku Zoomify (Z.imagePath z háčku).
    const BADATELNY = { 'digi.ahmp.cz': 'AHMP', 'digi.soalitomerice.cz': 'SOAL', 'digi.archives.cz': 'ZA Opava' };
    if (BADATELNY[location.hostname]) {
      const pre = BADATELNY[location.hostname];
      const atr = document.querySelector('[entityuuid]');
      const ent = u.searchParams.get('myEntityUuid') || (location.pathname.match(/\/(?:entityDetail|vysledekDetail)\/([\w-]+)/) || [])[1]
        || (atr && atr.getAttribute('entityuuid')) || '';
      const vyber = document.querySelector('select.getScanSelect');
      const volba = vyber && vyber.options[vyber.selectedIndex];
      const zVolby = volba ? decodeURIComponent(volba.value || '').split(/\s+/) : [];
      const obrUuid = u.searchParams.get('myImageUuid') || zVolby[1] || '';
      const snimek = parseInt(u.searchParams.get('imageNumberSeparate') || zVolby[0] || (volba && (volba.text.match(/\d+/) || [])[0]) || '', 10) || null;
      const cesta = ((info && info.zdroj) || '').split('/').filter(Boolean).pop() || '';
      // popisek a hodnota: „Signatura“ v buňce / dt, hodnota v sousedním prvku; záloha z textu stránky (dva řádky)
      const pole = t => {
        const e = [...document.querySelectorAll('th, td, dt, label, span, div, strong, b')]
          .find(x => x.children.length === 0 && (x.textContent || '').trim().replace(/:$/, '') === t);
        const n = e && (e.nextElementSibling || (e.parentElement && e.parentElement.nextElementSibling));
        const v = n ? (n.textContent || '').trim() : '';
        return (v && v.length < 80 ? v : '') || ((document.body.innerText || '').match(new RegExp(t + ':?\\s*\\n?\\s*([^\\n]{1,60})')) || [])[1] || '';
      };
      // AHMP v záhlaví prohlížeče: „NAD 156 Sbírka matrik • č. pom. • sign.STŘ N9“ (ověřeno 10. 12. 2026)
      const zZahlavi = ((document.body.innerText || '').match(/sign\.\s*:?\s*([^\n•]{1,30})/i) || [])[1] || '';
      const sig = (pole('Signatura') || zZahlavi).trim();
      const nazev = pole('Název').trim();
      const kniha = sig ? `${pre} ${sig}${nazev ? ' (' + nazev.slice(0, 50) + ')' : ''}` : `${pre} ${ent.slice(0, 8) || document.title.slice(0, 40)}`;
      const id = ent || sig.replace(/[^\w.-]+/g, '_') || pre.toLowerCase();
      const ktery = snimek || obrUuid || cesta || location.pathname + location.search;
      const zaklad = { 'digi.ahmp.cz': '/pragapublica', 'digi.soalitomerice.cz': '/digitalnibadatelna', 'digi.archives.cz': '/da' }[location.hostname];
      return { host: location.hostname, matrikaId: id, snimek, obraz: obrUuid || cesta, kniha,
               adresa: ent && obrUuid && snimek
                 ? `${location.origin}${zaklad}/showZoomifySeparate?imageNumberSeparate=${snimek}&myEntityUuid=${ent}&myImageUuid=${obrUuid}`
                 : location.href,
               klic: `${location.hostname}|${id}|${ktery}` };
    }
    if (location.hostname === 'vademecum.nacr.cz') return popisVademeca(u);
    if (location.hostname === 'katalog.ahmp.cz') {   // AHMP Praha Publica (starý katalog do 30. 11. 2026; Zoomify, permalink?xid=…&scan=…, pole rowTxt)
      const xid = u.searchParams.get('xid') || '';
      const pole = document.querySelector('[name=rowTxt], #rowTxt');
      const snimek = pole && /^\d+$/.test(String(pole.value).trim()) ? parseInt(pole.value, 10) : (parseInt(u.searchParams.get('scan'), 10) || null);
      const odkaz = [...document.querySelectorAll('a')].map(a => (a.textContent || '').trim()).find(t => /•/.test(t) && t.length < 140);
      const kniha = odkaz ? 'AHMP ' + odkaz.replace(/\s*•\s*/, ' ') : `AHMP ${xid.slice(0, 8)}`;
      // po kliknutí na náhled je stránka bez xid – kniha se pak pozná podle názvu („HOS N11 • 1825-1846“)
      const id = xid || (odkaz ? odkaz.split('•').pop().trim().replace(/[^\w.-]+/g, '_') : 'ahmp');
      return { host: location.hostname, matrikaId: id, snimek, obraz: '', kniha,
               adresa: xid ? `https://${location.hostname}/pragapublica/permalink?xid=${xid}&scan=${snimek || ''}` : location.href,
               klic: `${location.hostname}|${id}|${snimek}` };
    }
    if (/\/aron\/apu\//.test(location.pathname)) {   // MZA ARON (lánové rejstříky, rektifikační akta…): /aron/apu/<jednotka>/dao/<…>/file/<snímek>
      const m = location.pathname.match(/\/aron\/apu\/([0-9a-f-]{36})(?:\/dao\/([0-9a-f-]{36})(?:\/file\/([0-9a-f-]{36}))?)?/i) || [];
      const apu = m[1] || '', soubor = m[3] || '';
      const pole = [...document.querySelectorAll('input[type=text], input:not([type])')].find(i => /^\d+$/.test((i.value || '').trim()));
      const snimek = pole ? parseInt(pole.value, 10) : null;
      return { host: location.hostname, matrikaId: apu, snimek, obraz: soubor, kniha: `MZA ARON ${apu.slice(0, 8)}`,
               adresa: location.origin + location.pathname, klic: `${location.hostname}|${apu}|${soubor || snimek}` };
    }
    const detail = (location.pathname.match(/\/detail\/(\d+)/) || [])[1] || '';
    const obraz = u.searchParams.get('image') || '';
    const pole = document.getElementById('input-page');   // MZA: „Snímek: 70 z 146“
    const snimek = pole && /^\d+$/.test(pole.value) ? parseInt(pole.value, 10) : null;
    const popisek = t => {   // MZA hlavička: „Číslo knihy 11075“, „Původce Velký Újezd“
      const e = [...document.querySelectorAll('body *')].find(x => x.children.length === 0 && (x.textContent || '').trim() === t);
      if (!e) return '';
      let n = e.nextElementSibling || (e.parentElement && e.parentElement.nextElementSibling);
      return n ? (n.textContent || '').trim().slice(0, 60) : '';
    };
    // záloha: text stránky má popisek a hodnotu na dvou řádcích („Číslo knihy\n11075“)
    const zTextu = t => ((document.body.innerText || '').match(new RegExp(t + '\\s*\\n\\s*([^\\n]{1,60})')) || [])[1] || '';
    const puvodce = popisek('Původce') || zTextu('Původce');
    const cislo = popisek('Číslo knihy') || zTextu('Číslo knihy');
    const kniha = [puvodce, cislo].map(s => s.trim()).filter(Boolean).join(' ') || (detail ? `${location.hostname.replace(/^www\./, '')} ${detail}` : document.title.slice(0, 60));
    const id = detail || location.hostname;
    return { host: location.hostname, matrikaId: id, snimek: snimek ?? (obraz || location.pathname).slice(-40),
             obraz, kniha, adresa: location.origin + location.pathname + (obraz ? '?image=' + obraz : ''),
             klic: `${location.hostname}|${id}|${obraz || location.pathname + location.search}` };
  }

  // MZA (Acta Publica): při chybném tvaru adresy (?image=…-00170 místo …-01350) prohlížeč sám otevře snímek 1.
  // Takový snímek nikdo nechtěl: neukládá se sám a „drž pohled“ na něm nepřibližuje (každé přiblížení stojí denní limit).
  // Vrací důvod (text) nebo ''. Ručně („Uložit teď“) uložit jde dál.
  function skokStranky() {
    if (!/(^|\.)mza\.cz$/.test(location.hostname)) return '';
    const obraz = new URL(location.href).searchParams.get('image') || '';
    if (!obraz) return '';
    const jmeno = obraz.replace(/\.(jp2|jpe?g|tiff?)$/i, '');
    const zdroj = (info && info.zdroj) || '';
    // jen když zdroj má jméno snímku ve tvaru MZA (216000010-000253-…); jinak by se nedalo porovnat
    if (/\d{6,}-\d{6}-\d{6}-/.test(zdroj) && jmeno.length > 8) return zdroj.includes(jmeno) ? '' : 'prohlížeč ukazuje jiný snímek, než chce adresa';
    // záloha bez adresy zdroje: adresa míří jinam, a přitom je otevřený snímek 1
    const pole = document.getElementById('input-page');
    const n = parseInt((jmeno.match(/-(\d+)$/) || [])[1] || '', 10);
    if (pole && pole.value === '1' && n && n !== 1 && n !== 10) return 'adresa chce jiný snímek, prohlížeč otevřel snímek 1';
    return '';
  }

  // --- panel s minimapou -------------------------------------------------------------------------------------
  // Panel je ve stínovém DOM (Shadow DOM), aby mu styly archivu neměnily vzhled. Hlavní volba je CÍL (přehled / čtení /
  // záznam): nastaví přiblížení (práh + 1 %) a auto mřížku. Mřížka je druhá, volitelná volba (rozbalovací seznam).
  let box, koren, platno, chybaZachytu = '', stavZachytu = '', fotim = false, fotiSe = false, fotimPovoleni = false;
  const UROVNE = [
    { id: 'prehled', nazev: 'Přehled', prah: () => prahy.min, barva: '#ef8f00' },
    { id: 'cteni', nazev: 'Čtení', prah: () => prahy.ideal, barva: '#7cb342' },
    { id: 'zapis', nazev: 'Záznam', prah: () => prahy.zapis, barva: '#1b5e20' }
  ];
  let uroven = 'cteni';
  let cilRucne = {};   // ručně upravený cíl pro úroveň (pamatuje se pro web), jinak práh + 1
  const urovenInfo = () => UROVNE.find(u => u.id === uroven) || UROVNE[1];
  const cilUrovne = () => cilRucne[uroven] || (urovenInfo().prah() + 1);
  const H = location.hostname;
  const ulozNast = (k, v) => chrome.storage.local.set({ [k + '_' + H]: v });

  const CSS = `
    :host { all: initial; }
    .panel { width: 196px; box-sizing: border-box; background: #fff; color: #1f2328; border-radius: 10px;
      box-shadow: 0 4px 16px rgba(0,0,0,.28); font: 12px/1.35 system-ui, -apple-system, "Segoe UI", sans-serif; overflow: hidden; }
    .hlava { display: flex; align-items: center; gap: 6px; padding: 6px 8px; background: #24292f; color: #fff; cursor: move; user-select: none; }
    .hlava b { flex: 1; font-size: 12px; letter-spacing: .2px; }
    .hlava .stav { width: 8px; height: 8px; border-radius: 50%; background: #8c959f; }
    .hlava .stav.ok { background: #2da44e; } .hlava .stav.prace { background: #d29922; } .hlava .stav.chyba { background: #cf222e; }
    .ikona { all: unset; cursor: pointer; color: #fff; opacity: .8; padding: 0 4px; font-size: 13px; }
    .ikona:hover { opacity: 1; }
    .telo { padding: 8px; display: grid; grid-template-columns: minmax(0, 1fr); gap: 8px; }
    .radek > * { min-width: 0; }
    .telo[hidden] { display: none; }
    canvas { display: block; width: 180px; border-radius: 4px; box-shadow: inset 0 0 0 1px rgba(0,0,0,.15); }
    .urovne { display: grid; grid-template-columns: repeat(3, 1fr); gap: 4px; }
    .urovne button { all: unset; cursor: pointer; text-align: center; border-radius: 6px; padding: 4px 2px;
      background: #f6f8fa; box-shadow: inset 0 0 0 1px #d0d7de; font-size: 11px; }
    .urovne button i { display: block; width: 100%; height: 3px; border-radius: 2px; margin-bottom: 3px; }
    .urovne button small { display: block; color: #57606a; font-size: 10px; }
    .urovne button.zvoleno { color: #1f2328; box-shadow: none; font-weight: 600; }
    .urovne button.zvoleno small { color: rgba(31,35,40,.75); }
    .urovne button.zvoleno.tmava { color: #fff; } .urovne button.zvoleno.tmava small { color: rgba(255,255,255,.85); }
    .legenda { display: flex; gap: 8px; font-size: 10px; color: #57606a; margin-top: -4px; }
    .legenda i { display: inline-block; width: 8px; height: 8px; border-radius: 2px; margin-right: 3px; vertical-align: -1px; }
    .akce { display: flex; gap: 6px; }
    .akce button { all: unset; cursor: pointer; flex: 1; text-align: center; border-radius: 6px; padding: 5px 4px; font-size: 11px;
      background: #f6f8fa; box-shadow: inset 0 0 0 1px #d0d7de; }
    .akce button.hlavni { background: #1b5e20; color: #fff; box-shadow: none; }
    .akce button:hover { filter: brightness(.96); }
    .hotovo { color: #1a7f37; font-weight: 600; }
    .nastaveni[hidden] { display: none; }
    .malé { font-size: 10px; color: #57606a; }
    .tl { all: unset; cursor: pointer; text-align: center; border-radius: 6px; padding: 4px; font-size: 11px; background: #fff; box-shadow: inset 0 0 0 1px #d0d7de; }
    .kalibrace { background: #ddf4ff; border: 1px solid #54aeff; border-radius: 6px; padding: 5px 6px; color: #0a3069; }
    .odkaz { all: unset; cursor: pointer; color: #0969da; text-decoration: underline; font-size: 11px; }
    .nastaveni { display: grid; gap: 6px; padding: 6px; border-radius: 6px; background: #f6f8fa; }
    .varovani { display: flex; gap: 6px; align-items: center; }
    .varovani button { all: unset; cursor: pointer; white-space: nowrap; font-weight: 600; text-decoration: underline; }
    .radek { display: flex; align-items: center; gap: 6px; font-size: 11px; color: #57606a; }
    .radek label { display: flex; align-items: center; gap: 4px; }
    input[type=number] { width: 38px; box-sizing: border-box; padding: 2px 4px; border: 1px solid #d0d7de; border-radius: 4px; font: inherit; color: #1f2328; }
    select { flex: 1; min-width: 0; padding: 2px; border: 1px solid #d0d7de; border-radius: 4px; font: inherit; color: #1f2328; background: #fff; }
    input[type=checkbox] { margin: 0; }
    /* 0.21.1: místo na 5 řádků je vyhrazené pořád – panel stojí na dolním okraji, takže kratší text posunul tlačítka
       o řádek a kliknutí na zapamatované místo je minulo (Třeboň 25. 12. 2026) */
    .info { font-size: 11px; color: #1f2328; display: grid; gap: 2px; min-height: 80px; align-content: start; }
    .info .slabe { color: #57606a; }
    .varovani { background: #fff8c5; border: 1px solid #d4a72c; border-radius: 4px; padding: 3px 5px; color: #4d2d00; }
    .varovani[hidden] { display: none; }
    .pata { font-size: 10px; color: #8c959f; border-top: 1px solid #eaeef2; padding-top: 4px; min-height: 1.35em; }
  `;

  function vytvorMapu() {
    if (box) return;
    box = document.createElement('div');
    box.setAttribute('data-snimkovac-mapa', '1');
    box.style.cssText = 'position:fixed;left:12px;bottom:12px;z-index:2147483646';
    koren = box.attachShadow({ mode: 'open' });
    koren.innerHTML = `<style>${CSS}</style>
      <div class="panel">
        <div class="hlava" title="Tažením přesuneš"><span class="stav"></span><b>Snímkovač</b>
          <span data-souhrn style="font-size:11px;opacity:.85"></span>
          <button class="ikona" data-ozubene title="Nastavení: cílový detail a mřížka">⚙</button>
          <button class="ikona" data-skryj title="Sbalit / rozbalit">▾</button></div>
        <div class="telo">
          <canvas title="Modrý rámeček = co je vidět. Klik na pole přiblíží to pole."></canvas>
          <div class="legenda"><span><i style="background:#d0d7de"></i>neviděno</span><span><i style="background:#cf222e"></i>málo</span><span><i style="border:1.5px solid #0969da;box-sizing:border-box"></i>pohled</span></div>
          <div class="urovne">${UROVNE.map(u => `<button data-uroven="${u.id}" title="Cíl ${u.nazev.toLowerCase()} (od ${u.prah()} % plného rozlišení)"><i style="background:${u.barva}"></i>${u.nazev}<small data-pokryti="${u.id}">–</small></button>`).join('')}</div>
          <div class="akce"><button class="hlavni" data-dalsi title="Přiblíží na první pole, které ještě není hotové">Další pole ▸</button>
            <button data-ulozit title="Poskládat a uložit stránku hned">Uložit teď</button></div>
          <div class="nastaveni" data-nastaveni hidden>
          <div class="radek">
            <label title="Cílový detail (% plného rozlišení). Klik na pole mřížky přiblíží přesně na tuto hodnotu.">Detail <input type="number" data-cil min="10" max="200" step="1"> %</label>
            <select data-mrizka title="Mřížka na mapě – klik na pole přiblíží to pole">
              <option value="auto">mřížka auto</option><option value="0">bez mřížky</option>
              <option value="2x1">2×1</option><option value="1x2">1×2</option><option value="2x2">2×2</option>
              <option value="2x3">2×3</option><option value="3x2">3×2</option><option value="3x3">3×3</option>
            </select>
          </div>
          <div class="malé" data-kalinfo></div>
          <button class="tl" data-kalznovu title="Zapomene zjištěnou hodnotu zvolené úrovně pro tento web – pak stačí přibližovat, dokud nezezelená">Znovu kalibrovat</button>
          </div>
          <label class="radek" title="Po otevření dalšího snímku jednou nastaví stejné přiblížení a místo jako na minulém"><input type="checkbox" data-drz> Držet pohled mezi snímky</label>
          <div class="info"><div data-pohled></div><div data-pole></div><div data-ulozeni class="slabe"></div></div>
          <div class="varovani" data-varovani hidden><span data-varovani-text></span><button data-fotit>Fotit teď</button></div>
          <div class="pata" data-pata></div>
        </div>
      </div>`;
    document.body.appendChild(box);
    platno = koren.querySelector('canvas');
    const $ = s => koren.querySelector(s);
    const telo = $('.telo'), hlava = $('.hlava'), tlSkryj = $('[data-skryj]');

    // poloha a sbalení se pamatují (pro každý web zvlášť)
    const klicPolohy = 'mapa_' + H;
    const ukazSbaleni = () => { tlSkryj.textContent = telo.hidden ? '▸' : '▾'; };
    chrome.storage.local.get(klicPolohy).then(d => {
      const p = d[klicPolohy];
      if (p) { umisti(p.left, p.top); telo.hidden = !!p.skryto; ukazSbaleni(); }
    });
    const ulozPolohu = () => chrome.storage.local.set({ [klicPolohy]: { left: box.offsetLeft, top: box.offsetTop, skryto: telo.hidden } });
    let tah = null;
    hlava.addEventListener('pointerdown', e => {
      if (e.target.closest('button')) return;
      tah = { dx: e.clientX - box.offsetLeft, dy: e.clientY - box.offsetTop };
      hlava.setPointerCapture(e.pointerId);
    });
    hlava.addEventListener('pointermove', e => { if (tah) umisti(e.clientX - tah.dx, e.clientY - tah.dy); });
    hlava.addEventListener('pointerup', () => { if (tah) { tah = null; ulozPolohu(); } });
    tlSkryj.onclick = () => { telo.hidden = !telo.hidden; ukazSbaleni(); ulozPolohu(); };
    $('[data-ozubene]').onclick = () => { const n = $('[data-nastaveni]'); n.hidden = !n.hidden; };
    $('[data-kalznovu]').onclick = () => {   // jen zvolená úroveň
      delete kalibrace[uroven]; ulozNast('kal', kalibrace);
      zamekMrizky = null; try { sessionStorage.removeItem('snimkovac_mrizka'); } catch (x) { /* nic */ }   // nová kalibrace = nová mřížka
      if (mrizka !== 'auto') { mrizka = 'auto'; vyber.value = 'auto'; ulozNast('mrizka', 'auto'); }
      kresli();
    };
    $('[data-dalsi]').onclick = () => {   // jeden klik = jedno přiblížení na první nehotové pole
      if (!mrizka) { mrizka = 'auto'; vyber.value = 'auto'; ulozNast('mrizka', 'auto'); kresli(); }
      const [ns, nr] = rozmer(), stav = stavPoli();
      const i = stav.findIndex(h => !h);
      if (i < 0) return;
      window.postMessage({ [TAG + '-pokyn']: 'prejdi', vyrez: pole(Math.floor(i / ns), i % ns) }, location.origin);
    };
    $('[data-ulozit]').onclick = () => {   // uložit hned i bez nových kousků v tomto sezení
      if (!info) return;
      posledniPopis = posledniPopis || { ...popisStranky(), sirka: info.sirka, vyska: info.vyska };
      novych = Math.max(novych, 1);
      ulozPoskladany(true);
    };
    $('[data-fotit]').onclick = () => { chybaZachytu = ''; kresli(); window.postMessage({ [TAG + '-pokyn']: 'stav' }, location.origin); };
    // kolečko a klávesy v panelu nesmí ovládat prohlížeč archivu pod ním
    for (const ud of ['wheel', 'keydown']) box.addEventListener(ud, e => e.stopPropagation());

    const polCil = $('[data-cil]'), vyber = $('[data-mrizka]'), zaskrt = $('[data-drz]');
    chrome.storage.local.get(['uroven_' + H, 'cile_' + H, 'mrizka_' + H, 'drzet_' + H, 'kal_' + H]).then(d => {
      if (d['uroven_' + H]) uroven = d['uroven_' + H];
      cilRucne = d['cile_' + H] || {};
      kalibrace = d['kal_' + H] || {};
      // převod z 0.15.0: naučená hodnota bez zámku se zamkne
      for (const k of Object.values(kalibrace)) if (k && k.ok && !(k.ne >= k.ok)) k.zamceno = true;
      const v = d['mrizka_' + H];
      mrizka = v === undefined || v === 'auto' ? 'auto' : Array.isArray(v) ? v : (v ? [v, v] : 0);
      drzet = d['drzet_' + H] !== false;
      zaskrt.checked = drzet;
      vyber.value = mrizka === 'auto' ? 'auto' : mrizka ? mrizka.join('x') : '0';
      kresli();
    });
    for (const b of koren.querySelectorAll('[data-uroven]')) b.onclick = () => {
      uroven = b.dataset.uroven;
      ulozNast('uroven', uroven);
      if (mrizka !== 'auto') { mrizka = 'auto'; vyber.value = 'auto'; ulozNast('mrizka', 'auto'); }   // cíl = auto mřížka
      kresli();
    };
    polCil.onchange = () => {
      const v = Math.max(10, Math.min(200, Math.round(+polCil.value) || cilUrovne()));
      if (v === urovenInfo().prah() + 1) delete cilRucne[uroven]; else cilRucne[uroven] = v;
      ulozNast('cile', cilRucne);
      kresli();
    };
    vyber.onchange = () => {
      const v = vyber.value;
      mrizka = v === 'auto' ? 'auto' : v === '0' ? 0 : v.split('x').map(Number);
      ulozNast('mrizka', mrizka);
      kresli();
    };
    zaskrt.onchange = () => { drzet = zaskrt.checked; ulozNast('drzet', drzet); };
    if (JE_FS) {   // pohled se tu držet nedá; místo toho volba, jestli stranu stáhnout tlačítkem webu
      const novy = zaskrt.cloneNode(), radek = zaskrt.parentElement;
      radek.title = 'Po otevření strany jednou klikne na tlačítko Stáhnout, které má FamilySearch. Vypnuto = skládat z toho, co vidíš.';
      radek.replaceChildren(novy, ' Stáhnout stranu tlačítkem webu');
      chrome.storage.local.get('fsTlacitko').then(d => { novy.checked = d.fsTlacitko !== false; });
      novy.onchange = () => chrome.storage.local.set({ fsTlacitko: novy.checked });
    }
    // klik na pole mapy = jedno přiblížení na to pole (stejně, jako by ho uživatel přiblížil ručně)
    platno.addEventListener('click', e => {
      if (!mrizka) return;
      const [ns, nr] = rozmer();
      const r = platno.getBoundingClientRect();
      const s = Math.min(ns - 1, Math.floor((e.clientX - r.left) / r.width * ns));
      const rd = Math.min(nr - 1, Math.floor((e.clientY - r.top) / r.height * nr));
      window.postMessage({ [TAG + '-pokyn']: 'prejdi', vyrez: pole(rd, s) }, location.origin);
    });
  }

  function umisti(left, top) {
    box.style.left = Math.max(0, Math.min(innerWidth - 60, left)) + 'px';
    box.style.top = Math.max(0, Math.min(innerHeight - 30, top)) + 'px';
    box.style.bottom = 'auto';
  }

  // Mřížka pro ruční „orazítkování“: pole jsou hotová, když je mapa má celá aspoň ve zvolené úrovni (cíli).
  // Nic se neděje samo – přiblížení na pole jen na kliknutí uživatele.
  let mrizka = 'auto';   // 0, 'auto' nebo [sloupců, řádků]
  // Hustota obrazu prohlížeče = skutečné body obrazu na bod stránky (škálování Windows, displej s vyšší hustotou).
  // Detail = přiblížení × hustota; cíle (přehled / čtení / záznam) jsou v detailu, takže fungují stejně na každém PC.
  let hustota = 1;
  // Focení obrazovky (AHMP, SOA Litoměřice): stránka zmenšená v prohlížeči (Ctrl a minus) nedovolí dosáhnout prahu ani při
  // plném přiblížení → říct to rovnou, místo nekonečné kalibrace (0.21.3).
  let focenim = false;
  const zmenseno = prah => focenim && hustota < 0.99 && hustota * 100 < prah - 0.5;
  // Dlaždicové prohlížeče se stupni (OpenSeadragon, MZA): dlaždice jsou jen ve stupních 1, 1/2, 1/4 … plného rozlišení
  // a prohlížeč bere stupeň až do 1/minPixelRatio (obvykle 2×) ostřejší, než kolik je vidět. Potřebný detail na obrazovce
  // je proto menší: stupeň, který splní cíl, × minPixelRatio (+10 % rezerva).
  let stupne = false, minPixelRatio = 0.5;
  function odhadDetailu() {   // v % (detail obrazovky): výpočet z vlastností prohlížeče, když kalibrace ještě není
    const cil = cilUrovne();
    if (!stupne) return cil;
    const stupen = Math.min(1, Math.pow(2, Math.ceil(Math.log2(Math.max(0.01, (cil - 1) / 100)))));
    return Math.min(cil, Math.ceil(stupen * minPixelRatio * 110));
  }

  // Kalibrace (pro každý web a úroveň zvlášť, pamatuje se): rozšíření si všímá, při jakém detailu obrazovky přicházejí
  // kousky v jaké kvalitě. ok = nejmenší detail, při kterém úroveň přišla; ne = největší detail, při kterém nepřišla.
  // Každý prohlížeč, archiv a počítač se tak „naučí“ sám – stačí jednou pomalu přiblížit, dokud pole nezezelená.
  let kalibrace = {};   // { prehled: {ok, ne}, cteni: {...}, zapis: {...} }
  let casZoomu = 0, posledniProcent = null;
  function potrebnyDetail() {
    if (focenim) return cilUrovne();   // 0.22.1: u focení je detail přímo daný přiblížením, nic se neodhaduje ani neučí
    const k = kalibrace[uroven];
    if (k && k.zamceno && k.ok) return Math.ceil(k.ok * 1.02);       // zjištěno a zamčeno pro tento web (+2 % rezerva)
    const odhad = odhadDetailu();
    if (k && k.ne >= odhad) return Math.ceil(k.ne * 1.1);             // odhad nestačil – zkusit o kus víc
    return odhad;
  }
  const kalibrovano = () => { if (focenim) return true; const k = kalibrace[uroven]; return !!(k && k.zamceno && k.ok); };
  // kalibrační režim: auto mřížka a zvolená úroveň ještě nezkalibrovaná → mřížka se neukazuje, jen se přibližuje
  const kalibrujeSe = () => mrizka === 'auto' && !kalibrovano();
  // Učí se z NEJLEPŠÍ kvality, která pro ustálený pohled přišla (prohlížeč nejdřív načte rozmazané dlaždice a ostré
  // až po nich) – vyhodnotí se 1,5 s po posledním kousku nebo při změně přiblížení.
  let nejlepsi = 0, detailPohledu = null, casUceni = null;
  function uc(skala) {
    const d = detail();
    if (focenim || !d || Date.now() - casZoomu < 500) return;   // ještě se přibližuje
    nejlepsi = Math.max(nejlepsi, skala);
    detailPohledu = d;
    clearTimeout(casUceni);
    casUceni = setTimeout(vyhodnotUceni, 1500);
  }
  function vyhodnotUceni() {
    clearTimeout(casUceni);
    const d = detailPohledu, s = nejlepsi;
    nejlepsi = 0; detailPohledu = null;
    if (!d || !s) return;
    let zmena = false;
    for (const u of UROVNE) {
      const k = kalibrace[u.id] || (kalibrace[u.id] = {});
      if (k.zamceno) continue;                               // zkalibrováno – drží až do „Znovu kalibrovat“
      if (s * 100 >= u.prah() - 0.5) { k.ok = d; k.zamceno = true; delete k.ne; zmena = true; }
      else if (!zmenseno(u.prah()) && !(k.ne >= d)) { k.ne = d; zmena = true; }
    }
    if (zmena) { ulozNast('kal', kalibrace); kresli(); }
  }
  const detail = () => procent == null ? null : Math.round(procent * hustota);
  let oknoPohledu = null;   // velikost oblasti prohlížeče v bodech obrazovky (z posledního pohledu)
  const PREKRYV = 0.06;
  // Auto: pole má velikost obrazovky při cílovém přiblížení (s malým překryvem) → klik přiblíží přesně na cíl
  // Auto mřížka: pole velikosti obrazovky při cílovém přiblížení. Počet polí = kolik jich je potřeba bez povinného
  // překryvu (překryv vznikne sám); když by pole o kousek nestačila (do 3 %), pole se mírně zvětší a přiblížení
  // klesne o 1–3 % – pořád nad prahem, protože cíl je práh + 1 % a výchozí prahy mají rezervu. Výsledek: méně záběrů.
  const TOLERANCE = 0.03, MIN_PREKRYV = 0.01;
  // Mřížka jedné stránky se nemění, dokud je stránka otevřená (i po přenačtení rámu prohlížeče, SOA Třeboň): jinak by
  // změna okna nebo doladěná kalibrace uprostřed práce přepočítala pole (15 → 6) a počítadlo začalo znovu (0/6).
  // Nová mřížka až na jiném snímku nebo po změně úrovně / cíle.
  let zamekMrizky = null;
  function autoMrizka() {
    if (!info || !oknoPohledu) return null;
    const klic = `${obrazKlic}|${uroven}|${cilRucne[uroven] || ''}|${info.sirka}x${info.vyska}${focenim ? '|f' : ''}`;
    if (!zamekMrizky) try { zamekMrizky = JSON.parse(sessionStorage.getItem('snimkovac_mrizka') || 'null'); } catch (x) { /* nic */ }
    if (zamekMrizky && zamekMrizky.klic === klic) return zamekMrizky.a;
    const a = spocitejMrizku();
    if (a && obrazKlic && !kalibrujeSe()) {
      zamekMrizky = { klic, a };
      try { sessionStorage.setItem('snimkovac_mrizka', JSON.stringify(zamekMrizky)); } catch (x) { /* nic */ }
    }
    return a;
  }
  function spocitejMrizku() {
    const t = potrebnyDetail() / 100 / hustota;   // přiblížení prohlížeče, při kterém má obraz cílový detail
    const cw = oknoPohledu.W / t, ch = oknoPohledu.H / t;   // pole v bodech snímku při cílovém přiblížení
    // 0.22.1: u focení se pole nesmí zvětšit pod práh (AP Z34: mřížka vyšla na 73,7 %, tmavě zelená je od 74,5 %)
    const tol = focenim ? 0 : TOLERANCE;
    let ns = Math.max(1, Math.ceil(info.sirka / cw - tol)), nr = Math.max(1, Math.ceil(info.vyska / ch - tol));
    if (focenim) {
      const nejmin = Math.min(t, urovenInfo().prah() / 100 / hustota);
      if (oknoPohledu.W * ns / (info.sirka * (1 + MIN_PREKRYV)) < nejmin) ns++;
      if (oknoPohledu.H * nr / (info.vyska * (1 + MIN_PREKRYV)) < nejmin) nr++;
    }
    // nejmenší přiblížení, při kterém ns × nr polí pokryje snímek s malým překryvem
    const z = Math.min(t, oknoPohledu.W * ns / (info.sirka * (1 + MIN_PREKRYV)), oknoPohledu.H * nr / (info.vyska * (1 + MIN_PREKRYV)));
    return { ns, nr, w: oknoPohledu.W / z, h: oknoPohledu.H / z, z };
  }
  function velikostPole() { const a = autoMrizka(); return a && { w: a.w, h: a.h }; }
  function rozmer() {
    if (mrizka !== 'auto') return mrizka;
    const a = autoMrizka();
    return a ? [a.ns, a.nr] : [1, 1];
  }
  function pole(rd, s) {
    if (mrizka === 'auto') {
      const v = velikostPole(), [ns, nr] = rozmer();
      if (!v) return [0, 0, 1, 1];
      // pole rovnoměrně tak, aby krajní pole začínala na okraji snímku
      const x0 = ns > 1 ? s * (info.sirka - v.w) / (ns - 1) : (info.sirka - v.w) / 2;
      const y0 = nr > 1 ? rd * (info.vyska - v.h) / (nr - 1) : (info.vyska - v.h) / 2;
      return [x0 / info.sirka, y0 / info.vyska, (x0 + v.w) / info.sirka, (y0 + v.h) / info.vyska];
    }
    const kx = 1 / mrizka[0], ky = 1 / mrizka[1];
    return [Math.max(0, s * kx - PREKRYV), Math.max(0, rd * ky - PREKRYV), Math.min(1, (s + 1) * kx + PREKRYV), Math.min(1, (rd + 1) * ky + PREKRYV)];
  }

  function barva(skala) {
    const p = skala * 100;
    if (!skala) return '#d0d7de';
    if (p >= prahy.zapis - 0.5) return '#1b5e20';
    if (p >= prahy.ideal - 0.5) return '#7cb342';
    if (p >= prahy.min - 0.5) return '#ef8f00';
    return '#cf222e';
  }

  // Nejlepší uložená škála v každé buňce mřížky; vrací i podíl plochy nad prahy
  function pokryti(sloupcu) {
    if (!info) return null;
    const radku = Math.max(1, Math.round(sloupcu * info.vyska / info.sirka));
    const m = new Float32Array(sloupcu * radku);
    const cw = info.sirka / sloupcu, ch = info.vyska / radku;
    for (const d of dlazdice) {
      const [x, y, w, h] = d.rect;
      const c0 = Math.max(0, Math.floor(x / cw)), c1 = Math.min(sloupcu - 1, Math.floor((x + w - 1) / cw));
      const r0 = Math.max(0, Math.floor(y / ch)), r1 = Math.min(radku - 1, Math.floor((y + h - 1) / ch));
      for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) {
        // buňka se počítá, jen když v ní dlaždice leží středem buňky
        const sx = (c + 0.5) * cw, sy = (r + 0.5) * ch;
        if (sx >= x && sx < x + w && sy >= y && sy < y + h && d.skala > m[r * sloupcu + c]) m[r * sloupcu + c] = d.skala;
      }
    }
    let nadMin = 0, nadIdeal = 0, nadZapis = 0;
    for (const v of m) {
      if (v * 100 >= prahy.min - 0.5) nadMin++;
      if (v * 100 >= prahy.ideal - 0.5) nadIdeal++;
      if (v * 100 >= prahy.zapis - 0.5) nadZapis++;
    }
    const pr = x => Math.round(100 * x / m.length);
    return { m, sloupcu, radku, min: pr(nadMin), ideal: pr(nadIdeal), zapis: pr(nadZapis) };
  }

  // 0.21.0: je CELÁ strana uložená v plném rozlišení? Nezávisí na zvoleném cíli ani na nastavených prazích: aspoň 98 %
  // plochy ve škále ≥ 0,75 (MZA má jen stupně 1, 1/2, 1/4 → tedy 1). Samotná „skala“ v .json nestačí: je to škála
  // nejlepší dlaždice, takže 1 má i strana, kde je ostrý jen kousek.
  const PLNE_SKALA = 0.745, PLNE_PLOCHA = 98;
  function plnost(p) {
    let n = 0, nejhorsi = 1;
    for (const v of p.m) { if (v >= PLNE_SKALA) n++; if (v < nejhorsi) nejhorsi = v; }
    const procent = Math.floor(100 * n / p.m.length);
    return { plne: procent >= PLNE_PLOCHA, procent, nejhorsi: Math.round(nejhorsi * 1000) / 1000 };
  }
  // pokrytí do .json – jedna podoba pro automatické i ruční uložení
  function pokrytiDoJson() {
    const p = pokryti(40), c = plnost(p);
    return { prehled_procent: p.min, ideal_procent: p.ideal, zapis_procent: p.zapis, prahy,
             plne: c.plne, plne_procent: c.procent, nejmensi_skala: c.nejhorsi };
  }

  // Pro každé pole mřížky: je celé (aspoň 95 % buněk mapy) ve zvolené úrovni?
  function stavPoli() {
    if (!mrizka || !info) return [];
    const p = pokryti(40), [ns, nr] = rozmer(), prah = urovenInfo().prah();
    const vys = [];
    for (let rd = 0; rd < nr; rd++) for (let s = 0; s < ns; s++) {
      let n = 0, ok = 0;
      for (let r = 0; r < p.radku; r++) for (let c = 0; c < p.sloupcu; c++) {
        const cx = (c + 0.5) / p.sloupcu, cy = (r + 0.5) / p.radku;
        if (cx >= s / ns && cx < (s + 1) / ns && cy >= rd / nr && cy < (rd + 1) / nr) {
          n++;
          if (p.m[r * p.sloupcu + c] * 100 >= prah - 0.5) ok++;
        }
      }
      vys.push(!!(n && ok / n >= 0.95));
    }
    return vys;
  }

  function kresli() {
    if (!aktivni || !info) return;
    vytvorMapu();
    const $ = s => koren.querySelector(s);
    const p = pokryti(40);
    const W = 180, Hm = Math.round(W * info.vyska / info.sirka);
    platno.width = W * 2; platno.height = Hm * 2;   // ostré i na displeji s vyšší hustotou
    platno.style.height = Hm + 'px';
    platno.style.cursor = mrizka ? 'pointer' : 'default';
    const g = platno.getContext('2d');
    g.setTransform(2, 0, 0, 2, 0, 0);
    const bw = W / p.sloupcu, bh = Hm / p.radku;
    for (let r = 0; r < p.radku; r++) for (let c = 0; c < p.sloupcu; c++) {
      g.fillStyle = barva(p.m[r * p.sloupcu + c]);
      g.fillRect(c * bw, r * bh, Math.ceil(bw), Math.ceil(bh));
    }
    // mřížka: pole hotové = celé aspoň ve zvolené úrovni
    let hotovo = 0, poli = 0;
    if (mrizka && !kalibrujeSe()) {
      const [ns, nr] = rozmer(), hotova = stavPoli();
      poli = ns * nr;
      g.font = '600 11px system-ui'; g.textAlign = 'center'; g.textBaseline = 'middle';
      for (let rd = 0; rd < nr; rd++) for (let s = 0; s < ns; s++) {
        const x0 = s * W / ns, y0 = rd * Hm / nr, w = W / ns, h = Hm / nr;
        const jeHotovo = hotova[rd * ns + s];
        if (jeHotovo) hotovo++;
        g.strokeStyle = 'rgba(255,255,255,.85)'; g.lineWidth = 1; g.strokeRect(x0 + 0.5, y0 + 0.5, w - 1, h - 1);
        const znak = jeHotovo ? '✓' : String(rd * ns + s + 1);
        g.lineWidth = 3; g.strokeStyle = 'rgba(0,0,0,.6)'; g.strokeText(znak, x0 + w / 2, y0 + h / 2);   // čitelné na každé barvě
        g.fillStyle = '#fff'; g.fillText(znak, x0 + w / 2, y0 + h / 2);
      }
    }
    if (pohled) {
      g.strokeStyle = '#0969da'; g.lineWidth = 2;
      const [x0, y0, x1, y1] = pohled.map((v, i) => Math.max(0, Math.min(1, v)) * (i % 2 ? Hm : W));
      g.strokeRect(x0 + 1, y0 + 1, Math.max(2, x1 - x0 - 2), Math.max(2, y1 - y0 - 2));
    }
    // úrovně (zároveň legenda): pokrytí stránky a zvolený cíl
    const pk = { prehled: p.min, cteni: p.ideal, zapis: p.zapis };
    for (const u of UROVNE) {
      const b = $(`[data-uroven="${u.id}"]`);
      b.classList.toggle('zvoleno', u.id === uroven);
      b.classList.toggle('tmava', u.id === 'zapis');
      b.style.background = u.id === uroven ? u.barva : '';
      b.title = `Cíl ${u.nazev.toLowerCase()}: od ${u.prah()} % plného rozlišení. Stránka v této úrovni: ${pk[u.id]} %`;
      $(`[data-pokryti="${u.id}"]`).textContent = `${pk[u.id]} %`;
    }
    const polCil = $('[data-cil]');
    if (koren.activeElement !== polCil) polCil.value = cilUrovne();
    const pd = potrebnyDetail(), d = detail();
    $('[data-pohled]').textContent = `Detail ${d ?? '?'} % · pro ${urovenInfo().nazev.toLowerCase()} ${kalibrovano() ? '' : 'asi '}${pd} %`
      + (kalibrovano() ? ' ✓' : '');
    $('[data-kalinfo]').textContent = 'Zjištěno na tomto webu: ' + UROVNE.map(u => { const k = kalibrace[u.id]; return `${u.nazev.toLowerCase()} ${k && k.zamceno ? k.ok + ' %' : '?'}`; }).join(', ');
    $('[data-kalznovu]').textContent = `Znovu kalibrovat ${urovenInfo().nazev.toLowerCase()}`;
    const pl = $('[data-pole]'), cela = plnost(p);
    const kal = kalibrujeSe(), maly = zmenseno(urovenInfo().prah());
    pl.className = maly || kal ? 'kalibrace' : mrizka && poli && hotovo === poli ? 'hotovo' : '';
    pl.textContent = maly ? `⚠ Stránka je v prohlížeči zmenšená. Snímek teď může mít nejvýš ${Math.round(hustota * 100)} % detailu, `
        + `pro ${urovenInfo().nazev.toLowerCase()} je potřeba ${urovenInfo().prah()} %. Stiskni Ctrl+0 a pak znovu přibliž.`
      : kal ? `Kalibrace (${urovenInfo().nazev.toLowerCase()}): přibližuj kdekoli na stránce, dokud místo `
        + `${uroven === 'zapis' ? 'tmavě ' : ''}nezezelená. Pak se mřížka ukáže sama.`
      : !mrizka ? '' : hotovo === poli ? (cela.plne ? '✓ Celá strana v plném rozlišení'
        : `✓ Hotovo pro ${urovenInfo().nazev.toLowerCase()}, v plném rozlišení ${cela.procent} % strany`)
      : `Zbývá ${poli - hotovo} z ${poli} polí (${urovenInfo().nazev.toLowerCase()})` + (info.rucne ? ' – přibliž a posouvej sám' : '');
    $('[data-souhrn]').textContent = maly ? '⚠ Ctrl+0' : kal ? 'kalibrace' : mrizka && poli ? `${hotovo}/${poli}` : '';
    $('[data-dalsi]').style.display = kal || info.rucne ? 'none' : '';   // FamilySearch: přibližuje jen uživatel
    $('[data-dalsi]').style.visibility = mrizka && hotovo === poli ? 'hidden' : '';
    const skok = skoky.get(obrazKlic);
    $('[data-ulozeni]').textContent = skok ? `⚠ Sám neukládám: ${skok}. Zkontroluj adresu snímku (uložit jde tlačítkem Uložit teď).`
      : (novych ? (mrizka && poli && hotovo < poli ? 'Uložím, až budou hotová všechna pole' : 'Ukládám…') : ulozenoV ? `Uloženo ${ulozenoV}` : 'Zatím nic k uložení') + (stavZachytu ? ` · ${stavZachytu}` : '');
    // 0.24.1: mapa a procenta patří jen ke skládání; u stahování tlačítkem by „0 %“ mátlo
    if (JE_FS) for (const e of koren.querySelectorAll('.telo canvas, .legenda, .urovne, .akce, [data-pohled], [data-souhrn], .kalibrace')) e.style.display = fsStav && fsStav !== 'skladej' ? 'none' : '';
    if (JE_FS && fsText) {
      $('[data-ulozeni]').textContent = fsText;
      if (fsStav !== 'skladej') $('[data-pole]').textContent = '';
    }
    // stav čitelný skriptem (Claude v prohlížeči): document.querySelector('[data-snimkovac-mapa]').dataset
    try {
      Object.assign(box.dataset, { snimek: String(snimekOtevreny ?? ''), pole: mrizka && poli ? `${hotovo}/${poli}` : '',
        ulozeno: ulozenoV, uklada: novych ? '1' : '', plne: cela.plne ? '1' : '0', plneProcent: String(cela.procent), skok: skok || '', verze: chrome.runtime.getManifest().version });
    } catch (x) { /* rozšíření mezitím obnoveno – stav se nezapíše, panel se odpojí sám */ }
    $('[data-varovani]').hidden = !chybaZachytu;
    $('[data-varovani-text]').textContent = chybaZachytu;
    const pata = $('[data-pata]');
    pata.textContent = dnes ? `Dnes ${dnes.snimku} snímků` + (dnes.chyby ? ` · nenačteno ${dnes.chyby} dlaždic ⓘ` : '') : '';
    pata.title = dnes ? `${dnes.zeServeru} dlaždic ze serveru (${(dnes.bajtu / 1048576).toFixed(1)} MB)`
      + (dnes.zruseno ? `, ${dnes.zruseno} zrušil prohlížeč archivu sám (rychlé listování – v pořádku)` : '')
      + (dnes.chyby ? `.\nNenačteno = server dlaždici nevrátil (výpadek sítě, 403 / blokace). Pár kusů nevadí, `
        + `snímek se doskládá. Když jich přibývá a snímky zůstávají bílé, přestaň – archiv nejspíš blokuje.`
        + (dnes.zpravy && dnes.zpravy.length ? `\nPoslední: ${dnes.zpravy[dnes.zpravy.length - 1]}` : '') : '') : '';
    const st = $('.hlava .stav');
    st.className = 'stav ' + (JE_FS && fsText ? { hotovo: 'ok', prace: 'prace', ceka: 'prace', ty: 'prace' }[fsStav] || 'chyba' : chybaZachytu ? 'chyba' : novych ? 'prace' : ulozenoV ? 'ok' : '');
  }

  // --- spojení s háčkem a workerem ----------------------------------------------------------------------------
  // --- automatické ukládání: po chvíli klidu, při přepnutí snímku a při odchodu ze stránky ---
  let novych = 0, ulozenoV = '', casovacUlozeni = null, posledniPopis = null;
  const skoky = new Map();   // klíč snímku → důvod: snímek, na který stránka skočila sama (neukládá se sám)
  let casOtevreni = 0, snimekOtevreny = null;
  const KLID_MS = 8000;

  function ulozPoskladany(rucne) {
    if (!zivy()) return Promise.resolve();
    clearTimeout(casovacUlozeni);
    if (!novych || !posledniPopis || !info) return Promise.resolve();
    // snímek, na který stránka skočila sama (MZA, chybná adresa), se neukládá – jen na „Uložit teď“
    if (rucne !== true && skoky.has(posledniPopis.klic)) { novych = 0; kresli(); return Promise.resolve(); }
    const zprava = { typ: 'osd-sloz', obraz: obrazKlic, popis: posledniPopis, vyrez: null,
                     pokryti: pokrytiDoJson() };
    novych = 0;
    return chrome.runtime.sendMessage(zprava).then(r => {
      if (r && r.ok) zapomenResty(zprava.obraz);
      if (r && r.ok) ulozenoV = new Date().toLocaleTimeString('cs-CZ', { hour: '2-digit', minute: '2-digit' });
      kresli();
      return r;
    }, () => {});
  }

  // Poskládání celého snímku v plném rozlišení trvá několik sekund. Při procházení polí (Další pole) se proto
  // neskládá po každém poli, ale až když jsou všechna pole hotová (pak hned) – nebo po delším klidu, při přepnutí
  // snímku a při odchodu ze stránky. Bez mřížky jako dřív po 8 s klidu.
  // 0.21.2: klid 15 s (dřív 45 s) – strana prohlédnutá jen vcelku se při čtení stihne uložit
  const KLID_POLE_MS = 15000, HOTOVO_MS = 1500;
  // 0.21.2: resty – strana, která se před přepnutím nestihla uložit (AHMP načítá celou stránku znovu a zpráva při odchodu
  // se může ztratit), se uloží hned po otevření další strany ve stejné kartě. Obraz je už ve worker úložišti, nic se nestahuje.
  const KLIC_REST = 'snimkovac_rest';
  function zapisRest() {
    if (skoky.has(obrazKlic)) return;
    try { sessionStorage.setItem(KLIC_REST, JSON.stringify({ obraz: obrazKlic, popis: posledniPopis, pokryti: pokrytiDoJson() })); } catch (x) { /* nic */ }
  }
  function nactiRest() { try { return JSON.parse(sessionStorage.getItem(KLIC_REST) || 'null'); } catch (x) { return null; } }
  function zapomenResty(obraz) {
    const z = nactiRest();
    if (z && z.obraz === obraz) try { sessionStorage.removeItem(KLIC_REST); } catch (x) { /* nic */ }
  }
  function ulozRest() {
    const z = nactiRest();
    if (!z || !z.obraz || !z.popis || z.obraz === obrazKlic) return;
    zapomenResty(z.obraz);
    chrome.runtime.sendMessage({ typ: 'osd-sloz', obraz: z.obraz, popis: z.popis, vyrez: null, pokryti: z.pokryti, rest: true }).catch(() => {});
  }
  function naplanujUlozeni() {
    clearTimeout(casovacUlozeni);
    let ms = KLID_MS;
    if (mrizka && !kalibrujeSe()) {
      const stav = stavPoli();
      ms = stav.length && stav.every(Boolean) ? HOTOVO_MS : KLID_POLE_MS;
    }
    casovacUlozeni = setTimeout(ulozPoskladany, ms);
  }

  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') ulozPoskladany(); });
  window.addEventListener('pagehide', () => { posliPocitadlo(); ulozPoskladany(); });

  // --- počítadlo (denní limity archivu): jen čísla, ukládají se lokálně v rozšíření ---
  let dnes = null;
  const prazdny = () => ({ dlazdice: 0, zeServeru: 0, zMezipameti: 0, nevime: 0, bajtu: 0, chyby: 0, zruseno: 0, zpravy: [], snimky: [] });
  const sber = prazdny();
  function posliPocitadlo() {
    if (!zivy()) return;
    if (!sber.dlazdice && !sber.chyby && !sber.zruseno && !sber.snimky.length) return;
    const data = { ...sber, zpravy: sber.zpravy.slice(0, 5), snimky: [...sber.snimky] };
    Object.assign(sber, prazdny());
    chrome.runtime.sendMessage({ typ: 'pocitadlo', host: location.hostname, data }).then(r => { if (r) { dnes = r; kresli(); } }, () => {});
  }
  intervalPocitadla = setInterval(posliPocitadlo, 5000);
  chrome.runtime.sendMessage({ typ: 'pocitadlo', host: location.hostname, data: null }).then(r => { if (r) dnes = r; }, () => {});

  // Držení přiblížení mezi snímky: pamatuje poslední přiblížený pohled; po přepnutí snímku (tvým klikem v archivu)
  // ho jednou nastaví i na novém snímku – jen když jsi mezitím sám nepřiblížil jinam.
  let drzet = true, presneTed = null, drzenyPresne = null, drzenyPohled = null, drzenyKlic = null, casDrz = 0;
  // pamatuje se i v úložišti: některé archivy (Třeboň) při přepnutí snímku načtou rám znovu
  const KLIC_DRZ = 'drzpohled_' + location.hostname;
  const nactenDrz = chrome.storage.local.get(KLIC_DRZ).then(d => {
    const z = d[KLIC_DRZ];
    if (z && Date.now() - z.cas < 30 * 60e3 && !drzenyPohled) { drzenyPohled = z.v; drzenyKlic = z.klic; drzenyPresne = z.presne || null; }
  });
  function zapamatujPohled(v) {
    drzenyPohled = v; drzenyKlic = obrazKlic; drzenyPresne = presneTed;
    const klic = obrazKlic, presne = presneTed;
    clearTimeout(casDrz);
    casDrz = setTimeout(() => chrome.storage.local.set({ [KLIC_DRZ]: { v, klic, presne, cas: Date.now() } }), 400);
  }
  const jePriblizeny = v => v && (v[2] - v[0] < 0.92 || v[3] - v[1] < 0.92);
  // pohled k držení jen rozumný: aspoň 2 % stránky a ne přes 2× plné rozlišení (jinak by „drž“ přenesl extrémní přiblížení)
  const rozumnyPohled = v => v && v[2] - v[0] >= 0.02 && v[3] - v[1] >= 0.02 && !(procent > 200);
  // Po otevření snímku: s „drž“ poslední známý pohled, jinak (když archiv otevře snímek přiblížený, např. AHMP vpravo
  // dole) celá stránka. Jen když uživatel mezitím sám nic neposunul ani nepřiblížil. Do té doby se pohled nepamatuje,
  // aby si rozšíření nezapamatovalo výchozí pohled archivu.
  // 0.21.1: SOA Třeboň – adresa …/<kniha>/<snímek>/<x>/<y>/<zvětšení %>/<otočení> si o výřez výslovně říká, tak ho neměnit
  // (dřív ho „celá stránka“ nebo „drž“ po 1,5 s zrušily). Bere se adresa, se kterou se stránka načetla: portál ji pak při
  // každém pohybu sám přepisuje. Platí jen pro první snímek po načtení.
  let vyrezZAdresy = null;
  function adresaMaVyrez() {
    if (vyrezZAdresy !== null) return false;
    vyrezZAdresy = false;
    if (location.hostname !== 'digi.ceskearchivy.cz') return false;
    try {
      const nav = window.top.performance.getEntriesByType('navigation')[0];
      if (!nav || window.top.performance.now() > 60000) return false;   // rám načtený znovu až při listování
      vyrezZAdresy = /^\/\d+\/\d+\/\d+\/\d+\/\d+(\/|$)/.test(new URL(nav.name).pathname);
    } catch (x) { /* jiný původ */ }
    return vyrezZAdresy;
  }
  let casInterakce = 0, cekaNaObnovu = false, obnovujeKlic = null;
  for (const ud of ['wheel', 'pointerdown', 'keydown']) window.addEventListener(ud, () => { casInterakce = Date.now(); }, true);
  let vynechano = false;
  const cilObnovy = () => info && info.rucne ? null : drzet && drzenyPohled && rozumnyPohled(drzenyPohled) ? drzenyPohled : (jePriblizeny(pohled) ? [0, 0, 1, 1] : null);
  function obnovPriblizeni(klic) {
    if (adresaMaVyrez()) { cekaNaObnovu = false; return; }
    const start = Date.now();
    cekaNaObnovu = true;
    // 0.22.1: archiv může starou stranu ukazovat ještě několik sekund a novou pak otevře oddálenou → obnovit až na nové
    let sediOd = 0;
    const zkus = () => {
      const jinak = obrazKlic !== klic || casInterakce > start;
      if (!jinak && (focenim || /(^|\.)ahmp\.cz$/.test(location.hostname)) && Date.now() - start < 25000) {
        if (!obrazSedi((info && info.zdroj) || '')) { sediOd = 0; return setTimeout(zkus, 300); }
        if (!sediOd) sediOd = Date.now();
        if (Date.now() - sediOd < 700) return setTimeout(zkus, 300);
      }
      if (obrazKlic === klic || !obnovujeKlic || obnovujeKlic === klic) cekaNaObnovu = false;
      const chybi = vynechano; vynechano = false;
      const dofotit = () => { if (chybi) window.postMessage({ [TAG + '-pokyn']: 'stav' }, location.origin); };
      if (obrazKlic !== klic || casInterakce > start) return dofotit();   // mezitím jiný snímek nebo uživatel sám pohnul
      const skok = skokStranky();   // snímek, který nikdo nechtěl: nepřibližovat (stálo by to denní limit)
      if (skok) { skoky.set(klic, skok); kresli(); return dofotit(); }
      const cil = cilObnovy();
      if (!cil) return dofotit();
      window.postMessage({ [TAG + '-pokyn']: 'prejdi', vyrez: cil, presne: cil === drzenyPohled ? drzenyPresne : null }, location.origin);
    };
    obnovujeKlic = klic;
    setTimeout(zkus, 1500);
  }

  async function nactiUlozene() {
    await nactenDrz;
    const predchozi = obrazKlic || drzenyKlic;
    sber.snimky.push(popisStranky().klic);   // otevřený snímek (worker počítá různé za den)
    await ulozPoskladany();   // předchozí snímek uložit dřív, než se přepne
    ulozenoV = '';
    const d = popisStranky();
    obrazKlic = d.klic;
    snimekOtevreny = d.snimek;
    if (predchozi !== obrazKlic) cekaNaObnovu = true;   // výchozí pohled nové strany si nepamatovat jako „držený“
    casOtevreni = Date.now();
    ulozRest();
    let r = null;
    try { r = await chrome.runtime.sendMessage({ typ: 'osd-seznam', obraz: obrazKlic }); } catch (x) { /* worker se restartuje */ }
    dlazdice = (r && r.dlazdice) || [];
    // Vademecum načítá při listování celou stránku znovu → u návratu ukázat, že je strana uložená z dřívějška
    if (r && r.ulozeno && location.hostname === 'vademecum.nacr.cz') ulozenoV = new Date(r.ulozeno).toLocaleString('cs-CZ', { day: 'numeric', month: 'numeric', hour: '2-digit', minute: '2-digit' });
    kresli();
    if (predchozi !== obrazKlic) obnovPriblizeni(obrazKlic);
    else if (obnovujeKlic !== obrazKlic) cekaNaObnovu = false;
  }

  const doDataUrl = b => new Promise(ok => { const f = new FileReader(); f.onload = () => ok(f.result); f.readAsDataURL(b); });

  // 0.21.6 (AHMP AP Z34 sn. 508 a 510): po výběru jiné strany se číslo změní hned, ale prohlížeč archivu ještě chvíli
  // ukazuje předchozí stranu – její kus se uložil pod nové číslo a v jednom snímku byly dvě strany. Obrázek (cesta
  // Zoomify) se proto váže k číslu strany a fotka strany, která k číslu nepatří, se zahodí.
  const obrazPatri = new Map();   // cesta obrázku → klíč strany
  let sledZdroj = '', zdrojOd = 0, sledKlic = '', klicOd = 0;
  function sleduj(zdroj) {
    const k = popisStranky().klic, ted = Date.now();
    if (k !== sledKlic) { sledKlic = k; klicOd = ted; }
    if (zdroj && zdroj !== sledZdroj) { sledZdroj = zdroj; zdrojOd = ted; }
    return k;
  }
  setInterval(() => { if (aktivni && !odpojeno) sleduj(''); }, 250);
  function obrazSedi(zdroj) {
    const k = sleduj(zdroj);
    if (!zdroj) return true;
    const patri = obrazPatri.get(zdroj);
    if (patri) return patri === k;
    const stari = Date.now() - klicOd;
    if (stari < 1000) return false;                              // číslo strany se právě změnilo
    if (zdrojOd < klicOd - 700 && stari < 20000) return false;   // obrázek je starší než číslo → ještě předchozí strana
    obrazPatri.set(zdroj, k);
    return true;
  }

  window.addEventListener('message', async e => {
    if (e.source !== window || !e.data || !e.data[TAG]) return;
    if (!zivy()) return;
    const typ = e.data[TAG];
    if (typ === 'fs-stav') { fsText = e.data.text || ''; fsStav = e.data.stav || ''; if (box) kresli(); return; }
    if (typ === 'pripojeno' || typ === 'otevreno') {
      aktivni = true;
      const s = await chrome.storage.local.get(['prahy']);
      if (s.prahy) nastavPrahy(s.prahy);
      setTimeout(nactiUlozene, 300);   // po přepnutí snímku se mění adresa a číslo snímku
    }
    if (typ === 'stav') {
      aktivni = true;
      if (obrazKlic !== popisStranky().klic) await nactiUlozene();
      if (e.data.info) sleduj(e.data.info.zdroj);
      info = e.data.info; procent = e.data.procent; pohled = e.data.pohled; hustota = e.data.hustota || 1; focenim = !!e.data.focenim; presneTed = e.data.presne || null;
      // až po ustálení (číslo snímku v poli stránky se po přepnutí chvíli nemění)
      if (obrazKlic && !skoky.has(obrazKlic) && Date.now() - casOtevreni > 1500) { const s = skokStranky(); if (s) skoky.set(obrazKlic, s); }
      if (procent !== posledniProcent) { if (detailPohledu) vyhodnotUceni(); posledniProcent = procent; casZoomu = Date.now(); }
      if (info && pohled && procent) {   // oblast prohlížeče v bodech obrazovky = viditelná část snímku × přiblížení
        // velikost okna prohlížeče: přímo od háčku (stabilní), jinak odvozená z pohledu
        oknoPohledu = Array.isArray(e.data.okno) && e.data.okno[0] > 0 ? { W: e.data.okno[0], H: e.data.okno[1] }
          : { W: (pohled[2] - pohled[0]) * info.sirka * procent / 100, H: (pohled[3] - pohled[1]) * info.vyska * procent / 100 };
        stupne = !!e.data.stupne;
        minPixelRatio = e.data.minPixelRatio || 0.5;
      }
      if (jePriblizeny(pohled) && rozumnyPohled(pohled) && obrazKlic && !cekaNaObnovu) zapamatujPohled(pohled.map(v => Math.max(0, Math.min(1, v))));
      kresli();
    }
    if (typ === 'nacteno') {
      sber.dlazdice++;
      if (e.data.zeServeru === true) { sber.zeServeru++; sber.bajtu += e.data.bajtu || 0; }
      else if (e.data.zeServeru === false) sber.zMezipameti++;
      else sber.nevime++;
    }
    if (typ === 'chyba') {
      // „Image load aborted“ = prohlížeč archivu sám zrušil dlaždici, která už nebyla potřeba (rychlé listování nebo
      // přibližování). Není to chyba serveru ani blokace – počítá se zvlášť a v panelu se nestraší.
      if (/abort/i.test(e.data.zprava || '')) { sber.zruseno++; return; }
      sber.chyby++;
      sber.zpravy.push(new Date().toLocaleTimeString('cs-CZ') + ' ' + e.data.zprava);
      posliPocitadlo();
    }
    // 0.22.3 (SOA Třeboň): pohled, ve kterém ještě chybí kus strany, se neuloží; háček to zkouší sám znovu
    if (typ === 'nenacteno') {
      chybaZachytu = e.data.hotovo ? '' : e.data.konec ? 'Kus strany se nenačetl, neukládám. Posuň obraz nebo stiskni F5.'
        : 'Strana se ještě načítá, zatím neukládám. Nech ji otevřenou.';
      kresli(); return;
    }
    if (typ === 'ladeni') { chybaZachytu = e.data.duvod; kresli(); return; }
    if (typ === 'zachyt-obrazovku') {   // plátno nejde přečíst: rozšíření vyfotí viditelnou část záložky
      aktivni = true;
      // 0.21.4: pohled se za chvíli sám přesune (Držet pohled) → tenhle nefotit, jen by to bliklo
      if (cekaNaObnovu && cilObnovy()) { vynechano = true; return; }
      const zn = () => window.postMessage({ [TAG + '-pokyn']: 'znovu' }, location.origin);
      // 0.21.7 (N21 sn. 79): dvě fotky přes sebe – první po dokončení ukázala panel a ovládání archivu, druhá je vyfotila
      if (fotiSe) { zn(); return; }
      const zdrojFota = (e.data.info && e.data.info.zdroj) || '';
      if (!obrazSedi(zdrojFota)) { stavZachytu = 'čekám, až archiv ukáže vybranou stranu'; zn(); kresli(); return; }
      const klicFota = popisStranky().klic;
      fotim = true; fotiSe = true;
      const [fx, fy, fw, fh] = e.data.klient, br = box && box.getBoundingClientRect();
      if (br && br.right > fx && br.left < fx + fw && br.bottom > fy && br.top < fy + fh) box.style.visibility = 'hidden';   // minimapa ani ovládání prohlížeče nesmí být na snímku
      const skryj = document.createElement('style');
      skryj.textContent = '[data-snimkovac-skryt]{visibility:hidden!important}';
      document.documentElement.appendChild(skryj);
      await new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(ok)));
      let r = null;
      // panel a ovládání archivu se ukážou vždy – i když rozšíření mezitím odpadne nebo focení nedoběhne (nejvýš 10 s)
      try {
        r = await Promise.race([
          chrome.runtime.sendMessage({ typ: 'zachyt-obrazovku', klient: e.data.klient, okno: e.data.okno, rect: e.data.rect, hustota: e.data.hustota, pokus: e.data.pokus }),
          new Promise(ok => setTimeout(() => ok({ chyba: 'Focení nedoběhlo do 10 s – zkus Fotit teď' }), 10000))
        ]);
      } catch (x) { /* nic */ }
      finally {
        skryj.remove();
        for (const el of document.querySelectorAll('[data-snimkovac-skryt]')) el.removeAttribute('data-snimkovac-skryt');
        if (box) box.style.visibility = '';
        fotiSe = false;
      }
      if (!r || !r.dataUrl) {
        chybaZachytu = (r && r.chyba) || 'Nepovedlo se vyfotit – zkus to znovu';
        fotimPovoleni = !!(r && r.povoleni);
        if (!fotimPovoleni) zn();
        kresli();
        return;
      }
      if (popisStranky().klic !== klicFota) { stavZachytu = 'strana se během focení přepnula – nevlepuji'; kresli(); return; }
      // 0.20.3: pohled se mezi výpočtem a focením změnil (přibližování, nový snímek) → výřez by ležel jinde, nevlepovat
      if (e.data.pohledKlic && pohled && pohled.map(x => x.toFixed(4)).join('/') !== e.data.pohledKlic) {
        stavZachytu = 'pohled se během focení změnil – vyfotím znovu po ustálení'; zn(); kresli(); return;
      }
      chybaZachytu = ''; fotimPovoleni = false;
      stavZachytu = 'vyfoceno ' + new Date().toLocaleTimeString('cs-CZ') + ` (${Math.round(r.skala * 100)} %)`;
      const blob = await (await fetch(r.dataUrl)).blob();   // data: URL – žádná síť
      window.postMessage({ [TAG]: 'dlazdice', info: e.data.info, level: Math.round(r.skala * 1000), x: Math.round(e.data.rect[0]),
                           y: Math.round(e.data.rect[1]), skala: r.skala, rect: e.data.rect, blob, prepsat: !!e.data.prepsat, klicFota }, location.origin);
      return;
    }
    if (typ === 'dlazdice') {
      aktivni = true;
      if (typeof e.data.skala === 'number') uc(e.data.skala);
      const d = popisStranky();
      if (e.data.klicFota && e.data.klicFota !== d.klic) return;   // mezitím se otevřela jiná strana
      // FamilySearch: adresa se změní dřív než obraz → dlaždice předchozí strany neukládat pod novou
      if (JE_FS && !e.data.klicFota && !obrazSedi((e.data.info && e.data.info.zdroj) || '')) { window.postMessage({ [TAG + '-pokyn']: 'znovu' }, location.origin); return; }
      if (d.klic !== obrazKlic) await nactiUlozene();
      if (e.data.info) info = e.data.info;
      if (!info) return;
      const zpr = {
        typ: 'osd-dlazdice', obraz: d.klic, popis: { ...d, sirka: info.sirka, vyska: info.vyska },
        level: e.data.level, x: e.data.x, y: e.data.y, skala: e.data.skala, rect: e.data.rect, prepsat: !!e.data.prepsat,
        data: await doDataUrl(e.data.blob)
      };
      // Pozadí rozšíření (worker) se občas uspí nebo restartuje a zpráva se ztratí („message channel closed“,
      // „Receiving end does not exist“). Dlaždice by pak v uloženém snímku chyběla – jednou to zkusit znovu.
      let r = null;
      for (let pokus = 0; pokus < 2 && !r; pokus++) {
        if (!zivy()) return;
        try { r = await chrome.runtime.sendMessage(zpr); }
        catch (x) { await new Promise(ok => setTimeout(ok, 1000)); }
      }
      if (r && r.smazano) dlazdice = [];
      if (r && r.nova) {
        dlazdice.push({ skala: e.data.skala, rect: e.data.rect });
        novych++;
        posledniPopis = { ...d, sirka: info.sirka, vyska: info.vyska };
        naplanujUlozeni();
        zapisRest();
        kresli();
      }
    }
  });

  chrome.storage.local.get(['prahy']).then(s => { if (s.prahy) nastavPrahy(s.prahy); });
  chrome.storage.onChanged.addListener(z => { if (z.prahy) { nastavPrahy(z.prahy.newValue); kresli(); } });

  // Pokyny z popupu
  chrome.runtime.onMessage.addListener((z, od, odpoved) => {
    if (!z) return;
    if (!aktivni || !info) return;   // tady prohlížeč snímků neběží – odpoví jiný rám
    if (z.typ === 'osd-stav') {
      posliPocitadlo();
      // otevřením okénka dal prohlížeč záložce povolení ke snímku – když focení selhalo, vyfotit hned znovu
      // (uživatel nemusí hýbat přiblížením)
      const opakovat = !!chybaZachytu;
      odpoved({ procent, detail: detail(), pohled, pokryti: (() => { const p = pokryti(40); return { min: p.min, ideal: p.ideal, zapis: p.zapis }; })(),
                popis: popisStranky(), fotim, chyba: chybaZachytu, potrebujePovoleni: fotimPovoleni, ulozeno: ulozenoV });
      if (opakovat) { chybaZachytu = ''; kresli(); window.postMessage({ [TAG + '-pokyn']: 'stav' }, location.origin); }
    }
    if (z.typ === 'osd-smaz') {
      clearTimeout(casovacUlozeni);
      novych = 0;
      chrome.runtime.sendMessage({ typ: 'osd-smaz-obraz', obraz: obrazKlic }).then(r => {
        dlazdice = [];
        ulozenoV = '';
        kresli();
        odpoved(r);
      }, e => odpoved({ ok: false, chyba: String(e) }));
      return true;
    }
    if (z.typ === 'osd-prejdi') window.postMessage({ [TAG + '-pokyn']: 'prejdi', vyrez: z.vyrez }, location.origin);
    if (z.typ === 'osd-uloz') {
      clearTimeout(casovacUlozeni);
      novych = 0;
      chrome.runtime.sendMessage({ typ: 'osd-sloz', obraz: obrazKlic, popis: { ...popisStranky(), sirka: info.sirka, vyska: info.vyska },
                                   vyrez: z.vyrez ? pohled.map(v => Math.max(0, Math.min(1, v))) : null,
                                   pokryti: pokrytiDoJson() }, odpoved);
      return true;
    }
  });

  window.postMessage({ [TAG + '-pokyn']: 'stav' }, location.origin);   // háček už mohl být připojený dřív
})();
