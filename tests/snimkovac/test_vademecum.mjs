// Zkouška Snímkovače na NAPODOBENÉ stránce Vademeca (Národní archiv). Do archivu nechodí: vše běží na 127.0.0.1.
// Napodobenina podle analýzy z 30. 12. 2026 (rozměry, select rowTxt, nadpis); poloha prohlížeče na stránce je odhad.
//   node tests/snimkovac/test_vademecum.mjs [složka rozšíření]      (výchozí skills/rodokmen/rozsireni/snimkovac)
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';

const slozka = process.argv[2] || 'skills/rodokmen/rozsireni/snimkovac';
const CHROME = process.env.CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const XID = '0123456789ABCDEF0123456789ABCDEF';

const stranka = (n, odsazeni) => `<!doctype html><meta charset=utf-8><title>Národní archiv</title>
<style>body{margin:0;overflow:hidden}#V{position:absolute;left:${odsazeni[0]}px;top:${odsazeni[1]}px;width:1547px;height:703px;overflow:hidden}
#V canvas{position:absolute;left:-979px;top:-444px}</style>
<a href="#">JOSEFSKÝ KATASTR 1785 - 1875 • sign. pomůcky 001362/00 • č. pom. 1316</a>
<select name=rowTxt>${Array.from({ length: 1307 }, (_, i) => `<option value="${i + 1}"${i + 1 === n ? ' selected' : ''}>${i + 1}</option>`).join('')}</select>
<div id=V><canvas id=viewportDisplay0 width=3505 height=1592></canvas></div>
<script>
const W=2302,H=3372,N=${n};let z=0.20848161328588374,cx=W/2,cy=H/2;
// barva nese polohu: červená = vodorovně, zelená = svisle, modrá = číslo snímku
const src=new OffscreenCanvas(W,H),g=src.getContext('2d'),d=g.createImageData(W,H);
for(let y=0;y<H;y++)for(let x=0;x<W;x++){const i=(y*W+x)*4;d.data[i]=x/W*255;d.data[i+1]=y/H*255;d.data[i+2]=N%2?200:60;d.data[i+3]=255}
g.putImageData(d,0,0);
const c=document.getElementById('viewportDisplay0'),k=c.getContext('2d');
function kresli(){k.clearRect(0,0,3505,1592);k.drawImage(src,979+773.5-cx*z,444+351.5-cy*z,W*z,H*z)}
kresli();
window.Z={imageW:W,imageH:H,tileW:null,tileH:null,imagePath:'/mrimage/vademecum/zoomify//cz/archives/x/obraz-'+N+'.jpg',ViewerDisplay:document.getElementById('V'),
 Viewport:{getZoom:()=>z,calculateCurrentCenterCoordinates:()=>({x:cx,y:cy}),getViewW:()=>1547,getViewH:()=>703,zoomAndPanToView(x,y,q){cx=x;cy=y;z=q;kresli()}}};
// náhrada rozhraní rozšíření
window.T={soubory:[],zpravy:[]};
const ulozeneNast=JSON.parse(localStorage.getItem('nast')||'{}'),udalost={addListener(){}};
window.chrome={storage:{local:{async get(q){const o={};for(const x of [].concat(q))if(x in ulozeneNast)o[x]=ulozeneNast[x];return o},
  async set(o){Object.assign(ulozeneNast,o);localStorage.setItem('nast',JSON.stringify(ulozeneNast))}},onChanged:udalost},
 runtime:{id:'test',getManifest:()=>({version:'test'}),onMessage:udalost,async sendMessage(m){
  if(m.typ==='osd-dlazdice'){T.zpravy.push(m.obraz);return ulozDlazdici(m)}
  if(m.typ==='osd-seznam'){const s=await seznamDlazdic(m.obraz);return{dlazdice:s,ulozeno:typeof kdyUlozeno==='function'?await kdyUlozeno(m.obraz):undefined}}
  if(m.typ==='osd-sloz')return slozSnimek(m,async(u,f)=>{T.soubory.push([f,u])},s=>String(s||'').replace(/[\\\\/:*?"<>|]/g,' ').trim().slice(0,60));
  return null}}};
</script><script src=/dlazdice.js></script><script src=/zoomify_hook.js></script><script src=/osd.js></script>`;

const server = http.createServer((q, o) => {
  const u = new URL(q.url, 'http://localhost');
  if (/^\/\w+\.js$/.test(u.pathname)) {
    o.setHeader('content-type', 'text/javascript; charset=utf-8');
    return o.end(fs.readFileSync(path.join(slozka, u.pathname), 'utf8').replaceAll("location.hostname === 'vademecum.nacr.cz'", "location.hostname === 'localhost'"));
  }
  o.setHeader('content-type', 'text/html; charset=utf-8');
  const n = +(u.searchParams.get('rowTxt') || u.searchParams.get('scan') || 0);
  o.end(n ? stranka(n, u.searchParams.has('bez') ? [0, 0] : [160, 115]) : '');
}).listen(0, '127.0.0.1');
await new Promise(ok => server.once('listening', ok));
const Z = `http://localhost:${server.address().port}/vademecum`;

const profil = fs.mkdtempSync(path.join(os.tmpdir(), 'snimkovac-test-'));
const chrome = spawn(CHROME, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profil}`, '--no-first-run',
  '--window-size=1707,960', '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const adresa = await new Promise((ok, ne) => { let s = ''; chrome.stderr.on('data', d => { s += d; const m = s.match(/ws:\S+/); if (m) ok(m[0]); }); setTimeout(() => ne(new Error('Chrome se nespustil')), 20000); });
const cile = await (await fetch(`http://${new URL(adresa).host}/json`)).json();
const ws = new WebSocket(cile.find(c => c.type === 'page').webSocketDebuggerUrl);
await new Promise(ok => { ws.onopen = ok; });
let id = 0; const cekaji = new Map();
ws.onmessage = e => { const m = JSON.parse(e.data); if (cekaji.has(m.id)) { cekaji.get(m.id)(m); cekaji.delete(m.id); } };
const cdp = (method, params = {}) => new Promise(ok => { cekaji.set(++id, ok); ws.send(JSON.stringify({ id, method, params })); });
const js = async v => { const r = await cdp('Runtime.evaluate', { expression: v, awaitPromise: true, returnByValue: true }); if (r.result.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails).slice(0, 400)); return r.result.result.value; };
const spi = ms => new Promise(ok => setTimeout(ok, ms));
const otevri = async u => { await cdp('Page.navigate', { url: Z + u }); await spi(1000); };

let chyb = 0;
const over = (co, ok, detail = '') => { if (!ok) chyb++; console.log(`${ok ? 'OK    ' : 'CHYBA '} ${co}${detail ? ' – ' + detail : ''}`); };
const pockej = async (vyraz, ms) => { for (const k = Date.now() + ms; Date.now() < k; await spi(300)) if (await js(vyraz)) return true; return false; };
const panel = () => js(`(document.querySelector('[data-snimkovac-mapa]')||{shadowRoot:null}).shadowRoot?.querySelector('.telo').innerText.replace(/\\s+/g,' ')||''`);
// největší odchylka barvy (tedy polohy) uloženého obrázku v 9 bodech, ve stupních 0–255
const poloha = modra => js(`(async()=>{const u=T.soubory.findLast(s=>/jpg$/.test(s[0]))[1],b=await createImageBitmap(await(await fetch(u)).blob()),k=new OffscreenCanvas(b.width,b.height).getContext('2d');
 k.drawImage(b,0,0);let m=0;for(const fx of[.03,.5,.97])for(const fy of[.03,.5,.97]){const p=k.getImageData(fx*b.width|0,fy*b.height|0,1,1).data;m=Math.max(m,Math.abs(p[0]-fx*255),Math.abs(p[1]-fy*255),Math.abs(p[2]-${modra}))}return Math.round(m)})()`);
const TOKENY = '&_sourcePage=TAJNE1&__fp=TAJNE2';

try {
  await otevri('/PaginatorMedia.action?rowTxt=315' + TOKENY);
  const ulozeno = await pockej('T.soubory.length>=2', 25000);
  over('PaginatorMedia: snímek se uloží', ulozeno, ulozeno ? '' : await panel());
  if (ulozeno) {
    const [jmeno, u] = await js('T.soubory.findLast(s=>/json$/.test(s[0]))');
    const m = JSON.parse(decodeURIComponent(u.slice(u.indexOf(',') + 1)));
    console.log('       ', jmeno, '|', m.adresa, '|', m.obraz);
    over('kniha', m.kniha === 'NA č. pom. 1316 (JOSEFSKÝ KATASTR 1785 - 1875)', m.kniha);
    over('číslo snímku 315', m.snimek === 315, String(m.snimek));
    over('bez dočasných kódů v adrese', !/TAJNE|_sourcePage|__fp/.test(JSON.stringify(m)));
    const p = await poloha(200);
    over('obraz sedí na místě', p <= 6, `odchylka ${p}`);
    over('panel hlásí Uloženo', /Uloženo \d/.test(await panel()));
  }
  await otevri('/PaginatorMedia.action?rowTxt=315' + TOKENY);
  await spi(7000);
  over('návrat na uložený snímek: panel ví, že je uložený', /Uloženo/.test(await panel()), (await panel()).slice(-90));

  // výběr jiného čísla, než se stránka přenačte: starý obraz nesmí pod nové číslo
  await js('T.zpravy.length=0,document.querySelector("select").value="316",Z.Viewport.zoomAndPanToView(1151,1686,0.5)');
  await spi(6500);
  over('vybrané jiné číslo, starý obraz: neuloží se pod 316', !(await js('T.zpravy.some(k=>k.endsWith("|316"))')), JSON.stringify(await js('[...new Set(T.zpravy)]')));

  // příchod přes stálý odkaz a listování: odkaz zůstane známý
  await otevri(`/permalink?xid=${XID}&scan=400`);
  await pockej('T.soubory.length>=2', 25000);
  await otevri('/PaginatorMedia.action?rowTxt=401' + TOKENY);
  await pockej('T.soubory.some(s=>/_401\\.json$/.test(s[0]))', 25000);
  const j = await js('(T.soubory.find(s=>/_401\\.json$/.test(s[0]))||[])[1]');
  const m2 = j ? JSON.parse(decodeURIComponent(j.slice(j.indexOf(',') + 1))) : {};
  over('po listování zůstane stálý odkaz', String(m2.adresa).endsWith(`permalink?xid=${XID}&scan=401`), m2.adresa);

  // výměna obrazu bez načtení stránky: platí nové číslo
  await js('T.zpravy.length=0,document.querySelector("select").value="402",Z.imagePath="/x/obraz-402.jpg"');
  await spi(6500);
  over('výměna obrazu bez načtení stránky: nové číslo', await js('T.zpravy.length>0&&T.zpravy.at(-1).endsWith("|402")'), JSON.stringify(await js('[...new Set(T.zpravy)]')));

  // přiblížený výřez leží na správném místě (plné rozlišení přes hrubší podklad)
  await js('chrome.storage.local.set({drzet_localhost:false})');   // jinak by se strana otevřela rovnou přiblížená
  await otevri('/PaginatorMedia.action?rowTxt=601' + TOKENY);
  await pockej('T.soubory.length>=2', 25000);
  await js('T.soubory.length=0,Z.Viewport.zoomAndPanToView(700,500,1)');
  const priblizeny = await pockej('T.soubory.length>=2', 25000), pp = priblizeny ? await poloha(200) : await panel();
  over('přiblížený výřez sedí', pp <= 6, `odchylka ${pp}`);

  // prohlížeč přes celou stránku (bez odsazení, jako rám v Třeboni) musí fungovat dál
  await otevri('/PaginatorMedia.action?bez=1&rowTxt=501' + TOKENY);
  const bez = await pockej('T.soubory.some(s=>/_501\\.jpg$/.test(s[0]))', 25000);
  over('prohlížeč bez odsazení', bez && await poloha(200) <= 6);
} finally {
  await Promise.race([cdp('Browser.close'), spi(3000)]);
  server.close(); server.closeAllConnections();
  await spi(1000);
  try { fs.rmSync(profil, { recursive: true, force: true }); } catch { /* Chrome ještě drží soubory */ }
}
console.log(chyb ? `CELKEM CHYB: ${chyb}` : 'VŠE V POŘÁDKU');
process.exit(chyb ? 1 : 0);
