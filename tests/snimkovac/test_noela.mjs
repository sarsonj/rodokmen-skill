// Zkouška Snímkovače na NAPODOBENÉ stránce NÖ Landesarchivu (noela.findbuch.net). Do archivu nechodí: vše běží na 127.0.0.1.
// Podle analýzy z 30. 12. 2026 (skrytý img.viewer_image, plátno, názvy v seznamu); podoba náhledů a hodnoty adres jsou odhad.
//   node tests/snimkovac/test_noela.mjs [složka rozšíření]      (výchozí skills/rodokmen/rozsireni/snimkovac)
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';

const slozka = process.argv[2] || 'skills/rodokmen/rozsireni/snimkovac';
const CHROME = process.env.CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const BE = '4b472053746f636b6572617520303332';
const obr = c => `/php/gtpc.php?be_id=${BE}&ve_id=43&count=${c}&PHPSESSID=TAJNE`;
// posun: o kolik je číslo v názvu větší než count; null = náhledy číslo count neobsahují
const stranka = posun => `<!doctype html><meta charset=utf-8><title>NÖ Landesarchiv - Viewer</title>
<a href="view.php?link=x">-&gt; Direkter Link zum Bild</a><ul id=S></ul>
<div style="width:0;height:0;overflow:hidden"><img class=viewer_image src="${obr(17)}" style="width:0;height:0"></div><canvas class=viewer_canvas width=800 height=500></canvas>
<script>
setTimeout(()=>{S.innerHTML=[1,2,3,4].map(n=>'<li>'+(${posun}===null?'':'<img width=50 src="/php/nahled.php?be_id=${BE}&amp;ve_id=43&amp;count='+(n-${posun})+'">')+'<a href="#">KG_Stockerau_032-042_0000'+n+'</a></li>').join('')},2500);
window.T=[];const nast=JSON.parse(localStorage.nast||'{}'),posl=[];
window.chrome={storage:{local:{async get(q){return Object.fromEntries([].concat(q).filter(k=>k in nast).map(k=>[k,nast[k]]))}},onChanged:{addListener(f){posl.push(f)}}},
 runtime:{id:'t',onMessage:{addListener(){}},async sendMessage(m){if(m.typ!=='uloz')return null;if(nast.zap===false)return{ulozeno:false,duvod:'vypnuto'};
  const k=m.meta.matrikaId+'_'+m.meta.snimek;nast.videno=nast.videno||{};if(nast.videno[k]&&!m.znovu)return{ulozeno:false,duvod:'uz-ulozeno',kdy:nast.videno[k]};
  nast.videno[k]=m.meta.cas;localStorage.nast=JSON.stringify(nast);T.push(m);return{ulozeno:true}}}};
window.zap=v=>{nast.zap=v;localStorage.nast=JSON.stringify(nast);posl.forEach(f=>f({zap:{newValue:v}},'local'))};
</script><script src=/content.js></script>`;

const server = http.createServer((q, o) => {
  const u = new URL(q.url, 'http://localhost');
  if (u.pathname === '/content.js') {
    o.setHeader('content-type', 'text/javascript; charset=utf-8');
    return o.end(fs.readFileSync(path.join(slozka, 'content.js'), 'utf8').replace(/JE_NOELA = .*;/, 'JE_NOELA = true;'));
  }
  if (u.pathname.endsWith('gtpc.php') || u.pathname.endsWith('nahled.php')) {   // snímek přijde až za chvíli, jako v archivu
    const velky = u.pathname.endsWith('gtpc.php');
    o.setHeader('content-type', 'image/svg+xml');
    return void setTimeout(() => o.end(`<svg xmlns="http://www.w3.org/2000/svg" width="${velky ? 1939 : 50}" height="${velky ? 2438 : 60}"><rect width="100%" height="100%" fill="rgb(${u.searchParams.get('count')},90,40)"/></svg>`), velky ? 1200 : 50);
  }
  o.setHeader('content-type', 'text/html; charset=utf-8');
  o.end(u.pathname.endsWith('view.php') ? stranka(u.searchParams.get('posun') || 0) : '');
}).listen(0, '127.0.0.1');
await new Promise(ok => server.once('listening', ok));

const profil = fs.mkdtempSync(path.join(os.tmpdir(), 'snimkovac-test-'));
const chrome = spawn(CHROME, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profil}`, '--no-first-run',
  '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const adresa = await new Promise((ok, ne) => { let s = ''; chrome.stderr.on('data', d => { s += d; const m = s.match(/ws:\S+/); if (m) ok(m[0]); }); setTimeout(() => ne(new Error('Chrome se nespustil')), 20000); });
const ws = new WebSocket((await (await fetch(`http://${new URL(adresa).host}/json`)).json()).find(c => c.type === 'page').webSocketDebuggerUrl);
await new Promise(ok => { ws.onopen = ok; });
let id = 0; const cekaji = new Map();
ws.onmessage = e => { const m = JSON.parse(e.data); if (cekaji.has(m.id)) { cekaji.get(m.id)(m); cekaji.delete(m.id); } };
const cdp = (method, params = {}) => new Promise(ok => { cekaji.set(++id, ok); ws.send(JSON.stringify({ id, method, params })); });
const js = async v => { const r = await cdp('Runtime.evaluate', { expression: v, awaitPromise: true, returnByValue: true }); if (r.result.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails).slice(0, 400)); return r.result.result.value; };
const spi = ms => new Promise(ok => setTimeout(ok, ms));
const otevri = async p => { await cdp('Page.navigate', { url: `http://localhost:${server.address().port}/php/view.php?link=TAJNE&posun=${p}` }); await spi(700); };
const pockej = async (vyraz, ms = 12000) => { for (const k = Date.now() + ms; Date.now() < k; await spi(200)) if (await js(vyraz)) return true; return false; };
const odznak = () => js(`(document.querySelector('[title="Snímkovač"]')||{}).textContent||''`);
let chyb = 0;
const over = (co, ok, detail = '') => { if (!ok) chyb++; console.log(`${ok ? 'OK    ' : 'CHYBA '} ${co}${detail ? ' – ' + detail : ''}`); };

try {
  await otevri(0);
  over('odznak při načítání', /Čekám/.test(await odznak()), await odznak());
  over('snímek se uloží', await pockej('T.length===1'), await odznak());
  const m = await js('T[0]&&T[0].meta') || {};
  console.log('       ', JSON.stringify(m));
  over('svazek a číslo', m.matrikaId === 'KG_Stockerau_032-042' && m.snimek === 17 && m.cislo_podle_nahledu === true);
  over('celý snímek', m.sirka === 1939 && m.vyska === 2438);
  over('stálá adresa svazku, bez cizích parametrů', m.adresa?.endsWith(`/php/main.php#${BE}x43`) && !/TAJNE/.test(JSON.stringify(m)));
  await spi(900);
  over('odznak: uložen', /✓ Snímek 17 uložen/.test(await odznak()), await odznak());
  await js(`document.querySelector('.viewer_image').src='${obr(18)}'`);
  over('další snímek ve stejné stránce', await pockej('T.length===2') && await js('T[1].meta.snimek') === 18);
  const barva = await js(`(async()=>{const b=await createImageBitmap(await(await fetch(T[1].dataUrl)).blob()),k=new OffscreenCanvas(9,9).getContext('2d');k.drawImage(b,0,0);return k.getImageData(4,4,1,1).data[0]})()`);
  over('pod číslem 18 je opravdu obraz 18', Math.abs(barva - 18) <= 3, String(barva));
  await otevri(0);
  over('návrat: už uložený, neukládá se znovu', await pockej(`/je uložený/.test((document.querySelector('[title="Snímkovač"]')||{}).textContent)`) && await js('T.length') === 0, await odznak());
  await js(`zap(false);document.querySelector('.viewer_image').src='${obr(30)}'`);
  over('vypnutý Snímkovač to řekne', await pockej(`/NENÍ uložený.*vypnutý/.test((document.querySelector('[title="Snímkovač"]')||{}).textContent)`), await odznak());
  await js('zap(true)');
  over('po zapnutí se uloží', await pockej('T.length===1&&T[0].meta.snimek===30'), await odznak());
  await otevri(1);
  over('count od nuly: číslo podle názvu náhledu', await pockej(`/Snímek 18 /.test((document.querySelector('[title="Snímkovač"]')||{}).textContent)`), await odznak());
  await js('localStorage.clear()');
  await otevri('null');
  over('náhledy bez count: číslo z adresy, označené jako neověřené', await pockej('T.length===1') && await js('T[0].meta.snimek===17&&T[0].meta.cislo_podle_nahledu===false'));
} finally {
  await Promise.race([cdp('Browser.close'), spi(3000)]);
  server.close(); server.closeAllConnections();
  await spi(1000);
  try { fs.rmSync(profil, { recursive: true, force: true }); } catch { /* Chrome ještě drží soubory */ }
}
console.log(chyb ? `CELKEM CHYB: ${chyb}` : 'VŠE V POŘÁDKU');
process.exit(chyb ? 1 : 0);
