// Pohled „V čase“ na záložce Strom: životní linky na ose let, události ze zápisů a dějiny v pozadí.
// Data: web/src/generated/cas.json z tools/export_web.py (timeline_data + data/historie.json), klíčovaná id ze strom.json.
// Strom (strom.astro) předává vazby a ovládání; tady je jen rozložení řádků a kreslení.

export type TNode = {
  id: string; n: string; nf?: string; y?: string; st: string; sex: 'M' | 'F'; k?: number; line?: string; of?: string; vztah?: string;
};
import {
  type CasData, type Dej, type D, type Span, NOW, at, DRUH, span, regionsOf, applies as appliesTo, lived as livedIn, ageAt, when,
} from './cas-dejiny';
export type { CasData, Dej };

export type Ctx = {
  byId: Map<string, TNode>;
  parents: (n: TNode) => TNode[];
  children: (n: TNode) => TNode[];
  siblings: (n: TNode) => TNode[];
  spousesOf: (n: TNode) => TNode[];
  lineColor: (n: TNode) => string | undefined;
  uncertain: (n: TNode) => boolean;
  range: () => { up: number; down: number; sibs: boolean };
  go: (id: string) => void;
  panel: HTMLElement;
  restorePanel: () => void;
};

const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);
const ROWH = 34, HEADH = 88, PAD = 24;   // hlavička: 3 řady popisků dějin + pruh s letopočty
const MON = ['ledna', 'února', 'března', 'dubna', 'května', 'června', 'července', 'srpna', 'září', 'října', 'listopadu', 'prosince'];
const fmt = (x: D) => {
  const q = x.q === 'asi' ? 'asi ' : x.q === 'před' ? 'před ' : x.q === 'po' ? 'po ' : x.q === 'mezi' ? 'mezi ' : '';
  const base = x.d && x.m ? `${x.d}. ${x.m}. ${x.y}` : x.m ? `${MON[x.m - 1]} ${x.y}` : String(x.y);
  return q + base + (x.q === 'mezi' && x.y2 ? ` a ${x.y2}` : '') + (x.q === 'snad' ? ' (?)' : '');
};

export class Timeline {
  private el: HTMLElement;
  private ctx: Ctx;
  private data: CasData;
  private k = 6;              // px na rok
  private y0 = 1700; private y1 = 2030;
  private rows: TNode[] = [];
  private focus!: TNode;
  private fitted = false;

  constructor(el: HTMLElement, ctx: Ctx, data: CasData) {
    this.el = el; this.ctx = ctx; this.data = data;
    el.addEventListener('click', (e) => this.onClick(e));
    el.addEventListener('keydown', (e) => this.onKey(e));
    el.addEventListener('wheel', (e) => {
      if (!e.ctrlKey) return;   // obyčejné kolečko posouvá, s Ctrl (a gesto sevření na touchpadu) přibližuje čas
      e.preventDefault();
      const r = el.getBoundingClientRect();
      this.zoom(Math.exp(-e.deltaY * 0.01), e.clientX - r.left);
    }, { passive: false });
  }

  // ---------- které osoby a v jakém pořadí: otcova větev nad, matčina pod, každý mezi svými rodiči ----------
  private collect(f: TNode) {
    const { parents, children, siblings, spousesOf } = this.ctx;
    const { up, down, sibs } = this.ctx.range();
    const seen = new Set<string>();
    const yr = (n: TNode) => { const c = this.data.osoby[n.id]; const s = span(c); return s ? s.s0 : 9999; };
    const add = (out: TNode[], n: TNode) => { if (!seen.has(n.id)) { seen.add(n.id); out.push(n); } };
    const block = (n: TNode, extra: TNode[], mid: (out: TNode[]) => void, out: TNode[]) => {
      const all = [...extra.filter((s) => !seen.has(s.id)), n].sort((a, b) => yr(a) - yr(b));
      const i = all.indexOf(n);
      all.slice(0, i).forEach((s) => add(out, s));
      add(out, n);
      mid(out);
      all.slice(i + 1).forEach((s) => add(out, s));
    };
    const split = (n: TNode) => {
      const p = parents(n);
      return [p.find((x) => x.sex === 'M') ?? (p.length === 2 ? p[0] : undefined), p.find((x) => x.sex === 'F') ?? (p.length === 2 ? p[1] : p.find((x) => x.sex !== 'M'))];
    };
    const upBlock = (n: TNode, g: number, out: TNode[]) => {
      if (seen.has(n.id)) return;
      const [fa, mo] = g < up ? split(n) : [undefined, undefined];
      if (fa) upBlock(fa, g + 1, out);
      block(n, sibs ? siblings(n).filter((s) => !s.k) : [], () => {}, out);
      if (mo && mo !== fa) upBlock(mo, g + 1, out);
    };
    const downBlock = (n: TNode, d: number, out: TNode[]) => {
      if (seen.has(n.id)) return;
      add(out, n);
      spousesOf(n).forEach((s) => add(out, s));
      if (d < down) children(n).forEach((c) => downBlock(c, d + 1, out));
    };
    const out: TNode[] = [];
    seen.add(f.id);
    const [fa, mo] = up > 0 ? split(f) : [undefined, undefined];
    if (fa) upBlock(fa, 1, out);
    seen.delete(f.id);
    block(f, siblings(f), (o) => {
      spousesOf(f).forEach((s) => add(o, s));
      if (down > 0) children(f).forEach((c) => downBlock(c, 1, o));
    }, out);
    if (mo && mo !== fa) upBlock(mo, 1, out);
    return out;
  }

  private regionOf?: (id: string) => Set<string>;
  private applies(e: Dej, n: TNode) {
    this.regionOf ??= regionsOf(this.data, (id) => {
      const n = this.ctx.byId.get(id);
      return n ? [...this.ctx.parents(n), ...this.ctx.children(n)].map((x) => x.id) : [];
    });
    return appliesTo(e, n.id, this.data, this.regionOf);
  }
  private lived(n: TNode, e: Dej) { return livedIn(this.data.osoby[n.id], e); }

  // ---------- kreslení ----------
  render(f: TNode, keepScroll = false) {
    const prevFocus = this.focus;
    this.focus = f;
    this.rows = this.collect(f);
    const spans = this.rows.map((n) => span(this.data.osoby[n.id]));
    const known = spans.filter(Boolean) as Span[];
    const lo = known.length ? Math.min(...known.map((s) => s.lead?.[0] ?? s.s0)) : 1800;
    const hi = known.length ? Math.max(...known.map((s) => (s.open ? NOW : s.tail?.[1] ?? s.s1))) : 2026;
    const y0 = Math.floor((lo - 6) / 10) * 10, y1 = Math.min(2040, Math.ceil((hi + 6) / 10) * 10);
    const changed = y0 !== this.y0 || y1 !== this.y1;
    this.y0 = y0; this.y1 = y1;
    if (!this.fitted || changed) this.fit(false);   // přiblížení od uživatele zůstává, dokud se nezmění rozsah let
    this.draw();
    if (!keepScroll || prevFocus !== f) this.scrollToFocus(prevFocus !== undefined);
  }

  private nameW() { return this.el.clientWidth < 600 ? 132 : 208; }
  fit(redraw = true) {
    const w = Math.max(200, this.el.clientWidth - this.nameW() - PAD * 2);
    this.k = Math.max(2, Math.min(40, w / (this.y1 - this.y0)));
    this.fitted = true;
    if (redraw) { this.draw(); this.el.scrollLeft = 0; }
  }
  zoom(f: number, cx = this.el.clientWidth / 2) {
    const nw = this.nameW();
    const year = (this.el.scrollLeft + cx - nw - PAD) / this.k + this.y0;
    this.k = Math.max(1.5, Math.min(60, this.k * f));
    this.draw();
    this.el.scrollLeft = (year - this.y0) * this.k + PAD + nw - cx;
  }
  private x(y: number) { return PAD + (y - this.y0) * this.k; }

  private draw() {
    const { rows } = this;
    const W = Math.ceil(PAD * 2 + (this.y1 - this.y0) * this.k);
    const H = rows.length * ROWH;
    const rowOf = new Map(rows.map((n, i) => [n.id, i]));
    const cy = (i: number) => i * ROWH + ROWH / 2;
    const svg: string[] = [];

    // mřížka let
    const step = this.k >= 14 ? 5 : this.k >= 5 ? 10 : this.k >= 2.5 ? 25 : 50;
    const labStep = this.k * step >= 44 ? step : step * 2;
    const ticks: string[] = [];
    for (let y = Math.ceil(this.y0 / step) * step; y <= this.y1; y += step) {
      const major = y % 100 === 0;
      svg.push(`<line class="tl-grid${major ? ' is-major' : ''}" x1="${this.x(y)}" x2="${this.x(y)}" y1="0" y2="${H}"/>`);
      if (y % labStep === 0) ticks.push(`<span class="tl-tick${major ? ' is-major' : ''}" style="left:${this.x(y)}px">${y}</span>`);
    }

    // dějiny v pozadí (jen ty, které se týkají aspoň jedné ukázané osoby)
    const dej = this.data.dejiny.filter((e) => (e.do ?? e.od) >= this.y0 && e.od <= this.y1 && rows.some((n) => this.applies(e, n) && this.lived(n, e)));
    const lanes: number[] = [-1e9, -1e9, -1e9];
    const heads: string[] = [];
    for (const e of [...dej].sort((a, b) => a.od - b.od)) {
      const band = (e.do ?? e.od) - e.od >= 1;
      const x0 = this.x(e.od), x1 = band ? this.x((e.do ?? e.od) + 1) : x0;
      if (band) svg.push(`<rect class="tl-band is-${e.druh}" x="${x0}" y="0" width="${x1 - x0}" height="${H}"/>`);
      else svg.push(`<line class="tl-ev is-${e.druh}" x1="${x0 + this.k / 2}" x2="${x0 + this.k / 2}" y1="0" y2="${H}"/>`);
      const label = e.nazev;
      const w = label.length * 6.1 + 14;
      const lx = Math.max(4, band ? x0 : x0 + this.k / 2 - w / 2);
      const lane = lanes.findIndex((end) => lx > end + 6);
      if (lane < 0) continue;   // není místo – pás zůstane, popisek se ukáže po přiblížení
      lanes[lane] = lx + w;
      heads.push(`<button type="button" class="tl-dej is-${e.druh}" data-dej="${e.id}" style="left:${lx}px;top:${4 + lane * 19}px"
        title="${esc(`${e.nazev} (${e.datum ?? e.od + (e.do ? '–' + e.do : '')})`)}">${esc(label)}</button>`);
    }

    // spojnice rodič → dítě v roce narození
    for (const [i, n] of rows.entries()) {
      const c = this.data.osoby[n.id];
      if (!c?.b || c.b.q === 'před') continue;
      const ps = this.ctx.parents(n).map((p) => rowOf.get(p.id)).filter((v): v is number => v !== undefined);
      if (!ps.length) continue;
      const xb = this.x(at(c.b));
      const ys = [i, ...ps].map(cy);
      // vazby vybrané osoby výrazně, ostatní jen jemně (v hlubokém rodokmenu jsou rodiče daleko od sebe)
      const near = n === this.focus || this.ctx.parents(n).includes(this.focus) ? ' is-near' : '';
      svg.push(`<line class="tl-kin${near}" x1="${xb}" x2="${xb}" y1="${Math.min(...ys)}" y2="${Math.max(...ys)}"/>`);
      for (const p of ps) svg.push(`<circle class="tl-kin-dot${near}" cx="${xb}" cy="${cy(p)}" r="2.5"/>`);
    }

    // životní linky a události
    const names: string[] = [];
    for (const [i, n] of rows.entries()) {
      const c = this.data.osoby[n.id];
      const s = span(c);
      const yc = cy(i);
      const isF = n === this.focus;
      const col = n.k ? this.ctx.lineColor(n) ?? '#c9b48f' : '#cfc3b2';
      const cls = `tl-life${n.k ? ' is-anc' : ' is-rel'}${isF ? ' is-focus' : ''}${this.ctx.uncertain(n) ? ' is-unsure' : ''}`;
      svg.push(`<rect class="tl-row${isF ? ' is-focus' : ''}" data-go="${n.id}" x="0" y="${i * ROWH}" width="${W}" height="${ROWH}"/>`);
      if (s) {
        svg.push(`<g class="${cls}" style="--c:${col}">`);
        if (s.lead) svg.push(`<line class="tl-dash" x1="${this.x(s.lead[0])}" x2="${this.x(s.lead[1])}" y1="${yc}" y2="${yc}"/>`);
        if (s.tail) svg.push(`<line class="tl-dash" x1="${this.x(s.tail[0])}" x2="${this.x(s.tail[1])}" y1="${yc}" y2="${yc}"/>`);
        const a = this.x(s.s0), b = Math.max(this.x(s.s1), a + 3);
        svg.push(`<rect class="tl-bar" x="${a}" y="${yc - 5}" width="${b - a}" height="10" rx="5"/>`);
        if (s.open) svg.push(`<path class="tl-open" d="M${b - 1} ${yc - 5}l7 5l-7 5z"/>`);
        svg.push('</g>');
      }
      for (const e of c?.ev ?? []) {
        const ex = this.x(at(e)), muted = e.pre || e.pm ? ' is-muted' : '';
        const tip = `<title>${esc(fmt(e))} – ${esc(e.t)}${e.pre ? ' (zápis o rodině před narozením)' : e.pm ? ' (zmínka po smrti)' : ''}</title>`;
        let mark = '';
        if (e.k === 'b') mark = `<circle class="tl-m tl-b${muted}" cx="${ex}" cy="${yc}" r="4.5">${tip}</circle>`;
        else if (e.k === 'm') mark = `<circle class="tl-m tl-mar${muted}" cx="${ex}" cy="${yc}" r="4.5">${tip}</circle>`;
        else if (e.k === 'd') mark = `<path class="tl-m tl-d${muted}" d="M${ex} ${yc - 6}v12M${ex - 3.5} ${yc - 2.5}h7">${tip}</path>`;
        else if (e.k === 'r') mark = `<rect class="tl-m tl-r${muted}" x="${ex - 3.5}" y="${yc - 3.5}" width="7" height="7" transform="rotate(45 ${ex} ${yc})">${tip}</rect>`;
        else mark = `<circle class="tl-m tl-f${muted}" cx="${ex}" cy="${yc}" r="2.5">${tip}</circle>`;
        svg.push(e.r ? `<a href="/zdroj/${encodeURIComponent(e.r)}/" class="tl-a">${mark}</a>` : mark);
      }
      const yrs = n.y || (s ? '' : 'bez data');
      names.push(`<button type="button" class="tl-name${isF ? ' is-focus' : ''}${n.k ? ' is-anc' : ''}${this.ctx.uncertain(n) ? ' is-unsure' : ''}" data-go="${n.id}"
        tabindex="${isF ? 0 : -1}" style="--c:${col}" aria-current="${isF ? 'true' : 'false'}" title="${esc(`${n.nf ?? n.n}${n.y ? ', ' + n.y : ''}`)}">
        <span class="tl-n">${esc(n.n)}</span><span class="tl-y">${esc(yrs)}</span></button>`);
    }

    const nw = this.nameW();
    this.el.innerHTML = `
      <div class="tl-grid" style="--nw:${nw}px;--w:${W}px;--hh:${HEADH}px">
        <div class="tl-corner"><span>${rows.length} ${rows.length === 1 ? 'osoba' : rows.length < 5 ? 'osoby' : 'osob'}</span></div>
        <div class="tl-head">${heads.join('')}<div class="tl-ticks">${ticks.join('')}</div></div>
        <div class="tl-names" role="list">${names.join('')}</div>
        <svg class="tl-chart" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" aria-hidden="true">${svg.join('')}</svg>
      </div>
      <ul class="tl-legend" aria-label="Vysvětlivky">
        <li><span class="tl-sw-bar"></span>doložený život</li>
        <li><span class="tl-sw-dash"></span>nejisté</li>
        <li><svg width="12" height="12"><circle cx="6" cy="6" r="4.5" class="tl-b"/></svg>narození</li>
        <li><svg width="12" height="12"><circle cx="6" cy="6" r="4.5" class="tl-mar"/></svg>sňatek</li>
        <li><svg width="12" height="14"><path d="M6 1v12M2.5 4.5h7" class="tl-d"/></svg>úmrtí</li>
        <li><svg width="12" height="12"><rect x="2.5" y="2.5" width="7" height="7" transform="rotate(45 6 6)" class="tl-r"/></svg>zápis</li>
        <li><span class="tl-sw-kin"></span>narození dítěte</li>
      </ul>`;
  }

  private scrollToFocus(smooth: boolean) {
    const i = this.rows.indexOf(this.focus);
    const s = span(this.data.osoby[this.focus.id]);
    const top = i * ROWH + HEADH - this.el.clientHeight / 2 + ROWH / 2;
    const nw = this.nameW();
    const mid = s ? (this.x(s.lead?.[0] ?? s.s0) + this.x(s.open ? NOW : s.tail?.[1] ?? s.s1)) / 2 : this.el.scrollLeft + (this.el.clientWidth - nw) / 2;
    const left = mid - (this.el.clientWidth - nw) / 2;
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
    this.el.scrollTo({ top: Math.max(0, top), left: Math.max(0, left), behavior: smooth && !reduce ? 'smooth' : 'auto' });
  }

  focusRow() { this.el.querySelector<HTMLElement>('.tl-name.is-focus')?.focus({ preventScroll: true }); }

  // ---------- ovládání ----------
  private onClick(e: MouseEvent) {
    const t = e.target as Element;
    if (t.closest('a')) return;
    const dej = t.closest<HTMLElement>('[data-dej]');
    if (dej) { this.showDej(dej.dataset.dej!); return; }
    const g = t.closest<Element>('[data-go]');
    if (g) this.ctx.go((g as HTMLElement).dataset.go ?? g.getAttribute('data-go')!);
  }
  private onKey(e: KeyboardEvent) {
    const i = this.rows.indexOf(this.focus);
    let to: TNode | undefined;
    if (e.key === 'ArrowUp') to = this.rows[i - 1];
    else if (e.key === 'ArrowDown') to = this.rows[i + 1];
    else if (e.key === '+' || e.key === '=') { this.zoom(1.4); e.preventDefault(); return; }
    else if (e.key === '-') { this.zoom(1 / 1.4); e.preventDefault(); return; }
    else return;
    e.preventDefault();
    if (to) { this.ctx.go(to.id); requestAnimationFrame(() => this.focusRow()); }
  }

  // detail dějinné události: kdo z ukázaných lidí ji zažil a v kolika letech
  showDej(id: string) {
    const e = this.data.dejiny.find((x) => x.id === id);
    if (!e) return;
    const who = this.rows.filter((n) => this.applies(e, n) && this.lived(n, e));
    const age = (n: TNode) => ageAt(this.data.osoby[n.id], e, n.sex);
    const whenTxt = when(e);
    this.ctx.panel.innerHTML = `
      <div class="ft-p-head">
        <p class="tl-p-kind is-${esc(e.druh)}">${esc(DRUH[e.druh] ?? e.druh)}</p>
        <h2 class="ft-p-name">${esc(e.nazev)}</h2>
        <p class="ft-p-years">${esc(whenTxt)}</p>
      </div>
      ${e.popis ? `<p class="ft-p-text">${esc(e.popis)}</p>` : ''}
      ${e.zdroj ? `<p class="tl-p-src"><a href="${esc(e.zdroj)}" target="_blank" rel="noopener">Více o události (Wikipedie)</a></p>` : ''}
      ${who.length ? `<h3 class="ft-p-h">Kdo z lidí v pohledu ji zažil</h3>
        <ul class="ft-p-others">${who.map((n) => `<li><button type="button" class="ft-link" data-go="${n.id}">${esc(n.n)}</button> <span class="ft-dim">${esc(age(n))}</span></li>`).join('')}</ul>` : ''}
      <p class="ft-p-cta"><button type="button" class="ft-btn" data-back>Zpět na detail osoby</button></p>`;
  }
}
