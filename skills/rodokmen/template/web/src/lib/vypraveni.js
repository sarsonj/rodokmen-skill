// Vyprávění na stránce osoby: text z data/vypraveni.md (export_web.py ho dá do people[slug].story, u žijících chybí) jako HTML.
import { people } from './data.js';
import { cislaFaktu } from './skupiny-faktu.js';
import { pribuzniOsoby, sOdkazy } from './odkazy-pribehu.js';

const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
/** Jednoduchý převod markdownu (odstavce, odkazy, tučné, kurzíva) na HTML. */
const mdHtml = (t) => t.trim().split(/\n\s*\n/).map((o) => `<p>${esc(o.replace(/\n/g, ' '))
  .replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, '<a href="$2">$1</a>')
  .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
  .replace(/(^|[\s(„])\*([^*\s][^*]*)\*/g, '$1<em>$2</em>')}</p>`).join('');

/** { html, fakta: Set čísel faktů, na které text odkazuje }; bez vyprávění prázdné. */
export function vypraveni(p) {
  if (!p.story) return { html: '', fakta: new Set() };
  const cisla = cislaFaktu(p.facts);
  const { text, pouzite } = sOdkazy(p.story, pribuzniOsoby(p, people), p.facts, (i) => cisla[i]);
  const html = mdHtml(text).replace(/⟦(\d+)⟧/g, (_, n) => `<sup class="na-fakt" id="z-pribehu-${n}"><a href="#fakt-${n}" aria-label="Fakt ${n}">${n}</a></sup>`);
  return { html, fakta: pouzite };
}
