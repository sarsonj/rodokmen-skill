// Zkouška archiválií eBadatelny (pozemkové knihy, /a/…) s OPRAVDOVÝM rozšířením v dočasném Chromu. Do archivu nechodí:
// jméno webu vede na 127.0.0.1, stránky jsou napodobené podle analýzy z 1. 1. 2027. Popisky „Snímek N“ jsou převzaté z matrik (odhad).
//   node tests/snimkovac/test_archivalie.mjs [složka rozšíření]      (výchozí skills/rodokmen/rozsireni/snimkovac)
import https from 'node:https';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn, execFileSync } from 'node:child_process';

const CHROME = process.env.CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'snimkovac-archivalie-'));
const zdroj = path.resolve(process.argv[2] || 'skills/rodokmen/rozsireni/snimkovac'), slozka = path.join(tmp, 'rozsireni');
fs.cpSync(zdroj, slozka, { recursive: true });
execFileSync('openssl', ['req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '2', '-subj', '/CN=test', '-keyout', 'k.pem', '-out', 'c.pem'],
  { cwd: tmp, stdio: 'ignore', env: { ...process.env, MSYS_NO_PATHCONV: '1' } });
// stahovat jen do dočasné složky, ne do Stažených
fs.mkdirSync(path.join(tmp, 'profil', 'Default'), { recursive: true });
fs.writeFileSync(path.join(tmp, 'profil', 'Default', 'Preferences'), JSON.stringify({ download: { default_directory: path.join(tmp, 'stazene'), prompt_for_download: false } }));
const NAZEV = 'Pozemková kniha pro Horní Lhotu';
const server = https.createServer({ key: fs.readFileSync(path.join(tmp, 'k.pem')), cert: fs.readFileSync(path.join(tmp, 'c.pem')) }, (q, o) => {
  const u = q.url;
  if (/scanImage|obr=/.test(u) || q.headers['sec-fetch-dest'] === 'image') {
    const v = /scanImage/.test(u) ? [400, 400] : [1868, 3200];
    o.setHeader('content-type', 'image/svg+xml');
    return o.end(`<svg xmlns="http://www.w3.org/2000/svg" width="${v[0]}" height="${v[1]}"><rect width="100%" height="100%" fill="#865"/></svg>`);
  }
  o.setHeader('content-type', 'text/html; charset=utf-8');
  const volby = n => `<select>${Array.from({ length: 73 }, (_, i) => `<option${i + 1 === n ? ' selected' : ''}>${i + 1}</option>`).join('')}</select>`;
  const sn = u.match(/^\/(a|d)\/(\d+)\/(\d+)/);
  let t = '';
  if (sn) t = `${sn[1] === 'd' ? '<div><a href="#">Benešov 49</a></div>' : ''}<img id=scanImage width=400 src="${u}?obr=1">${volby(+sn[3])}`;
  else if (/PreviewData/.test(u)) t = `<h1>${/Archivalie/.test(u) ? NAZEV : 'Benešov 49'}</h1>` + [1, 2, 3, 4, 5, 6, 7, 8].map(n =>
    `<div style="display:inline-block;width:200px"><img id=scanImage width=180 height=180 src="${u}?6--previewImageContainer-images-${n - 1}-imageLink-scanImage=1"><div>Snímek ${n}</div></div>`).join('') + volby(1);
  o.end(`<!doctype html><meta charset=utf-8><title>Státní oblastní archiv v Praze</title><body>${t}`);
}).listen(0, '127.0.0.1');
await new Promise(ok => server.once('listening', ok));

const chrome = spawn(CHROME, ['--headless=new', '--remote-debugging-pipe', '--enable-unsafe-extension-debugging', `--user-data-dir=${path.join(tmp, 'profil')}`,
  '--no-first-run', '--ignore-certificate-errors', `--host-resolver-rules=MAP * 127.0.0.1:${server.address().port}`, 'about:blank'],
  { stdio: ['ignore', 'ignore', 'ignore', 'pipe', 'pipe'] });
let id = 0, zb = ''; const cekaji = new Map();
chrome.stdio[4].on('data', d => { zb += d; const c = zb.split('\0'); zb = c.pop(); for (const s of c) { const m = JSON.parse(s); if (cekaji.has(m.id)) { cekaji.get(m.id)(m); cekaji.delete(m.id); } } });
const cdp = (method, params = {}, sessionId) => Promise.race([
  new Promise((ok, ne) => { cekaji.set(++id, m => m.error ? ne(new Error(method + ': ' + m.error.message)) : ok(m.result)); chrome.stdio[3].write(JSON.stringify({ id, method, params, sessionId }) + '\0'); }),
  new Promise((ok, ne) => setTimeout(() => ne(new Error(method + ': bez odpovědi')), 20000).unref())]);
const spi = ms => new Promise(ok => setTimeout(ok, ms));
const pripoj = async targetId => (await cdp('Target.attachToTarget', { targetId, flatten: true })).sessionId;
const js = async (s, expression, gesto) => { const r = await cdp('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true, userGesture: !!gesto }, s);
  if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 400)); return r.result.value; };
let chyb = 0; const over = (co, ok, info = '') => { if (!ok) chyb++; console.log(ok ? 'OK   ' : 'CHYBA', co, ok ? '' : info); };
const otevri = async url => { const { targetId } = await cdp('Target.createTarget', { url }); const s = await pripoj(targetId); await spi(900); return s; };

const B = 'https://ebadatelna.soapraha.cz';
const text = s => js(s, 'document.body.innerText');
const pockej = async (s, r, ms = 15000) => { for (const k = Date.now() + ms; Date.now() < k; await spi(300)) if (r.test(await text(s))) return true; return false; };

try {
  const { id: ext } = await cdp('Extensions.loadUnpacked', { path: slozka });
  await spi(1500);
  const e = await otevri(`chrome-extension://${ext}/popup.html`);
  const soubory = async () => (await js(e, 'chrome.downloads.search({}).then(d=>d.map(x=>x.filename))')).map(f => f.replace(/\\/g, '/').split('/rodokmen-snimky/')[1]);
  const nacti = async konec => { const f = (await js(e, 'chrome.downloads.search({}).then(d=>d.map(x=>x.filename))')).find(x => x.replace(/\\/g, '/').endsWith(konec)); return f ? JSON.parse(fs.readFileSync(f, 'utf8')) : {}; };
  const p = await otevri(`${B}/a/1234/2`);
  over('snímek archiválie se uloží i bez známého názvu', await pockej(p, /✓ Snímek 2 uložen/), await text(p));
  const n = await otevri(`${B}/pages/PreviewDataArchivaliePage/archivalieId/1234/idx/1?6`);
  over('náhledy archiválie se uloží', await pockej(n, /✓ Náhledy 1–8 jsou uložené/), await text(n));
  const s1 = await otevri(`${B}/a/1234/3`);
  over('snímek po náhledech', await pockej(s1, /✓ Snímek 3 uložen/), await text(s1));
  over('název v .json', (await nacti('archiválie 1234/1234_3.json')).kniha === NAZEV, JSON.stringify(await nacti('1234_3.json')));
  // matrika se stejným číslem: nesmí se považovat za uloženou ani jít do stejné složky
  const m = await otevri(`${B}/pages/PreviewDataMatrikaPage/matrikaId/1234/idx/1?6`);
  over('náhledy matriky stejného čísla se uloží zvlášť', await pockej(m, /✓ Náhledy 1–8 jsou uložené/), await text(m));
  const d = await otevri(`${B}/d/1234/3`);
  over('snímek matriky stejného čísla', await pockej(d, /✓ Snímek 3 uložen/), await text(d));
  const f = await soubory();
  for (const x of ['archiválie 1234/1234_2.jpg', 'archiválie 1234/1234_3.jpg', 'archiválie 1234/_nahledy/1234_nahledy_0001-0008.jpg', 'Benešov 49/_nahledy/1234_nahledy_0001-0008.jpg', 'Benešov 49/1234_3.jpg'])
    over(x, f.includes(x), f.join(', '));
  const n2 = await otevri(`${B}/pages/PreviewDataArchivaliePage/archivalieId/1234/idx/1?6`);
  over('náhledy uložené dřív pozná hned', await pockej(n2, /✓ Náhledy 1–8 jsou uložené/, 2500), await text(n2));
} catch (x) { chyb++; console.log('CHYBA', x.message); } finally {
  await Promise.race([cdp('Browser.close').catch(() => {}), spi(3000)]);
  server.close(); server.closeAllConnections(); await spi(1000);
  try { fs.rmSync(tmp, { recursive: true, force: true }); } catch { /* Chrome ještě drží soubory */ }
}
console.log(chyb ? `CELKEM CHYB: ${chyb}` : 'VŠE V POŘÁDKU');
process.exit(chyb ? 1 : 0);
