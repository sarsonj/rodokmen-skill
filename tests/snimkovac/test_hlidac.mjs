// Zkouška upozornění „tady se neukládá“ (hlidac.js) s OPRAVDOVÝM rozšířením v dočasném Chromu. Do archivů nechodí:
// všechna jména webů vedou na 127.0.0.1 (host-resolver-rules), stránky jsou napodobené. Certifikát se dělá přes openssl.
//   node tests/snimkovac/test_hlidac.mjs [složka rozšíření]      (výchozí skills/rodokmen/rozsireni/snimkovac)
import https from 'node:https';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn, execFileSync } from 'node:child_process';

const CHROME = process.env.CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'snimkovac-hlidac-'));
const zdroj = path.resolve(process.argv[2] || 'skills/rodokmen/rozsireni/snimkovac'), slozka = path.join(tmp, 'rozsireni');
fs.cpSync(zdroj, slozka, { recursive: true });
execFileSync('openssl', ['req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '2', '-subj', '/CN=test', '-keyout', 'k.pem', '-out', 'c.pem'],
  { cwd: tmp, stdio: 'ignore', env: { ...process.env, MSYS_NO_PATHCONV: '1' } });
const PL = '<canvas id=viewportDisplay0 width=800 height=500></canvas>';
const server = https.createServer({ key: fs.readFileSync(path.join(tmp, 'k.pem')), cert: fs.readFileSync(path.join(tmp, 'c.pem')) }, (q, o) => {
  o.setHeader('content-type', 'text/html; charset=utf-8');
  const h = q.headers.host.split(':')[0], u = q.url;
  let t = '<p>Hledání v katalogu</p><canvas width=40 height=40></canvas>';
  if (u.includes('ram-uvnitr')) t = PL;
  else if (u.includes('v-ramu')) t = '<iframe src="/ram-uvnitr" width=900 height=600></iframe>';
  else if (u.includes('snimek')) t = h.includes('findbuch') ? '<img class=viewer_image src="data:," style="width:0;height:0">'
    : h.includes('mza') ? '<div class=openseadragon-container style="width:800px;height:500px"><canvas width=800 height=500></canvas></div>' : PL;
  o.end(`<!doctype html><meta charset=utf-8><title>t</title><body>${t}`);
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
const stitek = s => js(s, `(()=>{const e=document.querySelector('[data-snimkovac-hlidac]');return e?e.dataset.snimkovacHlidac+'|'+e.textContent:''})()`);
const cekej = async (s, chci, ms = 7000) => { let t; for (const k = Date.now() + ms; Date.now() < k; await spi(250)) { t = await stitek(s); if (chci ? t.startsWith(chci + '|') : !t) return true; } return false; };
const otevri = async url => { const { targetId } = await cdp('Target.createTarget', { url }); const s = await pripoj(targetId); await spi(900); return s; };

try {
  const { id: ext } = await cdp('Extensions.loadUnpacked', { path: slozka });
  await spi(1500);
  // karta rozšíření = přístup k jeho úložišti a stejným voláním, jaká dělá okénko
  const e = await otevri(`chrome-extension://${ext}/popup.html`);
  over('rozšíření se načetlo', await js(e, 'chrome.runtime.getManifest().name') === 'Snímkovač');
  over('samotné upozornění nedává povolení číst web', await js(e, `chrome.permissions.contains({origins:['https://www.mza.cz/*']})`) === false);
  for (const [h, cesta] of [['www.mza.cz', '/actapublica/matrika/detail/snimek'], ['digi.ceskearchivy.cz', '/v-ramu'], ['katalog.ahmp.cz', '/snimek'], ['digi.ahmp.cz', '/pragapublica/snimek'],
    ['digi.soalitomerice.cz', '/snimek'], ['digi.archives.cz', '/snimek'], ['vademecum.nacr.cz', '/snimek'], ['www.noela.findbuch.net', '/php/snimek'],
    ['www.familysearch.org', '/ark:/61903/3:1:ABCD'], ['data.matricula-online.eu', '/de/a/b/c/d/?pg=3']]) {
    const s = await otevri(`https://${h}${cesta}`);
    over(`${h}: nezapnutý web upozorní`, await cekej(s, 'nezapnuto'), await stitek(s));
    const k = await otevri(`https://${h}/katalog`); await spi(2200);
    over(`${h}: v katalogu mlčí`, await stitek(k) === '', await stitek(k));
  }
  const m = await otevri('https://www.mza.cz/actapublica/snimek');
  await cekej(m, 'nezapnuto');
  await js(m, `document.querySelector('[data-snimkovac-hlidac] button').click()`); await spi(2000);
  over('křížek zavře', await stitek(m) === '');
  await cdp('Page.reload', {}, m); await spi(3000);
  over('zavřené zůstane i po F5', await stitek(m) === '');
  const m2 = await otevri('https://www.mza.cz/actapublica/snimek');
  over('v nové kartě se ukáže znovu', await cekej(m2, 'nezapnuto'));
  // zapnutí webu přes stejnou zprávu jako okénko, ale bez povolení prohlížeče
  await js(e, `chrome.storage.local.set({weby:{'www.mza.cz':{potvrzeno:true}}})`);
  over('zapnutý web bez povolení prohlížeče', await cekej(m2, 'povoleni'), await stitek(m2));
  await js(e, `chrome.storage.local.set({weby:{}})`); await cekej(m2, 'nezapnuto');
  // druhé rozšíření s povolením napevno: v headless Chromu nejde odkliknout dotaz prohlížeče
  await cdp('Extensions.uninstall', { id: ext });
  const mf = path.join(slozka, 'manifest.json'), man = JSON.parse(fs.readFileSync(mf, 'utf8'));
  man.host_permissions.push('https://www.mza.cz/*'); fs.writeFileSync(mf, JSON.stringify(man));
  const { id: ext2 } = await cdp('Extensions.loadUnpacked', { path: slozka }); await spi(1500);
  const e2 = await otevri(`chrome-extension://${ext2}/popup.html`);
  // zapnout web smí jen okénko (ne stránka v kartě), proto se tu volá přímo service worker
  const w = await pripoj((await cdp('Target.getTargets')).targetInfos.find(t => t.type === 'service_worker' && t.url.includes(ext2)).targetId);
  const m3 = await otevri('https://www.mza.cz/actapublica/snimek');
  over('před zapnutím upozorní', await cekej(m3, 'nezapnuto'));
  over('zapnutí přes Snímkovač projde', (await js(w, `povolWeb('www.mza.cz', true)`))?.ok === true);
  over('po zapnutí připomene F5', await cekej(m3, 'zapnuto'), await stitek(m3));
  await cdp('Page.reload', {}, m3); await spi(3500);
  over('po F5 mlčí', await stitek(m3) === '', await stitek(m3));
  await js(e2, `chrome.runtime.sendMessage({typ:'zap',hodnota:false})`);
  over('vypnutý Snímkovač upozorní', await cekej(m3, 'vypnuto'), await stitek(m3));
  await js(e2, `chrome.runtime.sendMessage({typ:'zap',hodnota:true})`);
  over('po zapnutí Snímkovače zmizí', await cekej(m3, ''), await stitek(m3));
  await js(w, `zrusWeb('www.mza.cz')`);
  over('po zrušení webu zase upozorní', await cekej(m3, 'nezapnuto'), await stitek(m3));
  if (process.env.OBRAZEK) fs.writeFileSync(process.env.OBRAZEK, Buffer.from((await cdp('Page.captureScreenshot', {}, m3)).data, 'base64'));
} catch (x) { chyb++; console.log('CHYBA', x.message); } finally {
  await Promise.race([cdp('Browser.close').catch(() => {}), spi(3000)]);
  server.close(); server.closeAllConnections(); await spi(1000);
  try { fs.rmSync(tmp, { recursive: true, force: true }); } catch { /* Chrome ještě drží soubory */ }
}
console.log(chyb ? `CELKEM CHYB: ${chyb}` : 'VŠE V POŘÁDKU');
process.exit(chyb ? 1 : 0);
