// `npm run pripravit-apache`: po exportu a buildu zkopíruje bránu apache.htaccess (vyrábí ji tools/export_web.py)
// do dist/.htaccess. Do public/ nepatří – na Cloudflare a Netlify by se otisk odpovědi dostal mezi soubory webu.
import { copyFileSync, existsSync } from "node:fs";

if (!existsSync("apache.htaccess")) {
  console.error("CHYBA: chybí web/apache.htaccess. Aktualizuj projekt (novy_projekt.py) a spusť znovu: npm run pripravit-apache");
  process.exit(1);
}
if (!existsSync("dist/index.html")) {
  console.error("CHYBA: chybí sestavený web (dist/). Spusť celé: npm run pripravit-apache");
  process.exit(1);
}
copyFileSync("apache.htaccess", "dist/.htaccess");
console.log([
  "Web pro Apache je ve složce web/dist/ i s bránou dist/.htaccess (skrytý soubor – v některých FTP programech",
  "je potřeba zapnout zobrazení skrytých souborů, jinak se nenahraje a web bude otevřený všem).",
  "Nahraj celý obsah dist/ do kořene domény nebo subdomény (ne do podsložky) a pak ověř:",
  "  npm run overit -- --url https://adresa-webu",
].join("\n"));
