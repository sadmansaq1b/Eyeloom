import { forceCollide, forceSimulation, forceX, forceY } from "d3-force";
import { select } from "d3-selection";
import { zoom, zoomIdentity, type ZoomTransform } from "d3-zoom";

type Tech = { id: string; job: string; name: string; what: string; use: string; motion: string; watch: string };
type Job = { id: string; name: string; line: string };
type Img = { id: string; title: string; set: "own" | "client" | "study" | "sample"; project: string; tech: string[]; read: string; w: number; h: number };
declare global { interface Window { ATLAS: { jobs: Job[]; techniques: Tech[]; images: Img[]; rules: string; folder: string } } }

/** Where a node is drawn: centre, size multiplier, opacity. */
type Pose = { x: number; y: number; s: number; a: number };
type Node = { kind: "tech" | "img" | "job"; id: string; w: number; h: number; home: Pose; from: Pose; to: Pose; now: Pose; el?: HTMLImageElement; sharp?: HTMLImageElement; tech?: Tech; img?: Img; job?: Job };

const { jobs, techniques, images } = window.ATLAS;
const T = new Map(techniques.map(t => [t.id, t]));
const I = new Map(images.map(i => [i.id, i]));
const $ = <E extends HTMLElement>(id: string) => document.getElementById(id) as E;
const css = { void: "#06051A", cyan: "#00D1FF", text: "#F4F2FA", soft: "#ADA9C9", violet: "#B98CFF", edge: "#3A3380" };
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const MAX = 3;

// ---- state, kept in the URL hash so Back works and a view can be linked
let picked: string[] = [];
let shown: string | null = null;
let set = "all";
let hover: Node | null = null;

const inSet = (i: Img) => set === "all" || (set === "study" ? i.set === "study" : i.set === "own" || i.set === "client");
const using = (id: string) => images.filter(i => inSet(i) && i.tech.includes(id));
const go = (h: string) => { if (location.hash.slice(1) === h) return; location.hash = h; };
const goTech = (ids: string[]) => go(ids.length ? "t=" + ids.join("+") : "");
const goImg = (id: string) => go("i=" + id);
const toggle = (id: string) => goTech(picked.includes(id) ? picked.filter(p => p !== id) : [...picked, id].slice(-MAX));

function read() {
  const [k, v = ""] = location.hash.slice(1).split("=");
  picked = k === "t" ? v.split("+").filter(id => T.has(id)).slice(0, MAX) : [];
  shown = k === "i" && I.has(v) ? v : null;
}

// ---- nodes and the resting map
const pose = (x = 0, y = 0, s = 1, a = 1): Pose => ({ x, y, s, a });
const node = (kind: Node["kind"], id: string, w: number, h: number, extra: Partial<Node>): Node =>
  ({ kind, id, w, h, home: pose(), from: pose(), to: pose(), now: pose(), ...extra });
const AREA = 8600 * Math.min(1.45, Math.max(1, Math.sqrt(135 / Math.max(images.length, 1)))) ** 2;
const techNodes = techniques.map(t => node("tech", t.id, 30, 30, { tech: t }));
const jobNodes = jobs.map(j => node("job", j.id, 200, 70, { job: j }));
const imgNodes = images.map(i => {
  const r = i.w / i.h, h = Math.sqrt(AREA / r);
  const el = new Image(); el.src = `media/${i.id}.s.webp`; el.onload = () => draw();
  return node("img", i.id, h * r, h, { img: i, el });
});
const nodes = [...imgNodes, ...jobNodes, ...techNodes];
const N = new Map(nodes.map(n => [n.kind + n.id, n]));
const tn = (id: string) => N.get("tech" + id)!, im = (id: string) => N.get("img" + id)!;

function rest() {
  jobs.forEach((j, k) => {
    const cx = (k % 3 - 1) * 940, cy = (k < 3 ? -1 : 1) * 480;
    N.get("job" + j.id)!.home = pose(cx, cy);
    const mine = techniques.filter(t => t.job === j.id);
    mine.forEach((t, n) => {
      const a = (n / mine.length) * Math.PI * 2 - Math.PI / 2;
      tn(t.id).home = pose(cx + Math.cos(a) * 335, cy + Math.sin(a) * 300);
    });
  });
  type S = { x: number; y: number; fx?: number; fy?: number; r: number; gx: number; gy: number; n: Node };
  const sim: S[] = nodes.map((n, k) => {
    if (n.kind !== "img") return { x: n.home.x, y: n.home.y, fx: n.home.x, fy: n.home.y, r: n.kind === "job" ? 120 : 62, gx: 0, gy: 0, n };
    const [first, ...others] = n.img!.tech.map(t => tn(t).home);
    const mean = (f: "x" | "y") => others.reduce((s, o) => s + o[f], 0) / others.length;
    const gx = first.x * .88 + mean("x") * .12, gy = first.y * .88 + mean("y") * .12;
    return { x: gx + Math.cos(k * 2.4) * 60, y: gy + Math.sin(k * 2.4) * 60, r: Math.hypot(n.w, n.h) / 2 * .94, gx, gy, n };
  });
  forceSimulation(sim).force("x", forceX<S>(d => d.gx).strength(.09)).force("y", forceY<S>(d => d.gy).strength(.09))
    .force("hit", forceCollide<S>(d => d.r).strength(.9).iterations(3)).stop().tick(260);
  for (const d of sim) d.n.home = pose(d.x, d.y);
}

// ---- layouts: every view gives each node a pose
let links: [Node, Node, number][] = [];
let fitTo: Node[] = nodes;

/** Stretch layouts to the shape of the space they get. */
const wide = () => Math.max(.8, Math.min(1.6, W / (H - 90)));

function ring(list: Node[], start: number, size: number, scale: number) {
  // Fill ellipses outwards. Each picture takes the arc it needs, so none overlap.
  let k = 0, r = start;
  while (k < list.length) {
    const rx = r * wide(), need: number[] = [], from = k;
    const room = Math.PI * (3 * (rx + r) - Math.sqrt((3 * rx + r) * (rx + 3 * r)));
    let used = 0;
    while (k < list.length) {
      const w = Math.max(list[k].w, list[k].h) * scale + 22;
      if (used + w > room && need.length) break;
      need.push(w); used += w; k++;
    }
    let acc = 0;
    need.forEach((w, j) => {
      const a = ((acc + w / 2) / used) * Math.PI * 2 - Math.PI / 2; acc += w;
      list[from + j].to = pose(Math.cos(a) * rx, Math.sin(a) * r, scale, 1);
    });
    r += size;
  }
  return r;
}

function arrange() {
  links = []; hover = null;
  for (const n of nodes) n.to = { ...n.home, a: n.img && !inSet(n.img) ? .05 : 1 };
  fitTo = nodes;
  if (!picked.length && !shown) return;
  for (const n of nodes) n.to.a = 0;

  if (picked.length) {
    picked.forEach((id, k) => { tn(id).to = pose((k - (picked.length - 1) / 2) * 250, 0, 1.7, 1); });
    const score = (i: Img) => picked.filter(p => i.tech.includes(p)).length;
    const pool = images.filter(i => inSet(i) && score(i)).sort((a, b) => a.tech.indexOf(picked[0]) - b.tech.indexOf(picked[0]));
    const all = pool.filter(i => score(i) === picked.length).map(i => im(i.id));
    const some = pool.filter(i => score(i) < picked.length).map(i => im(i.id));
    const next = ring(all, picked.length > 1 ? 270 : 220, 215, 1.45);
    ring(some, all.length ? next + 10 : 300, 130, .8);
    for (const n of some) n.to.a = .5;
    for (const n of [...all, ...some]) for (const p of picked) if (n.img!.tech.includes(p)) links.push([tn(p), n, n.to.a * .55]);
    fitTo = [...picked.map(tn), ...all, ...some];
  } else {
    const n = im(shown!), big = 2.9, near = new Set([shown!]);
    n.to = pose(0, 0, big, 1); fitTo = [n];
    if (!n.sharp) { n.sharp = new Image(); n.sharp.onload = () => draw(); n.sharp.src = `media/${n.id}.webp`; }
    const tags = n.img!.tech, R = Math.hypot(n.w, n.h) * big / 2;
    tags.forEach((id, k) => {
      const a = (k / tags.length) * Math.PI * 2 - Math.PI * (tags.length % 2 ? .5 : .75);
      const c = Math.cos(a), s = Math.sin(a), t = tn(id);
      t.to = pose(c * (R + 130), s * (R + 80), 1.5, 1); links.push([n, t, .7]); fitTo.push(t);
      const kin = using(id).filter(i => !near.has(i.id)).sort((a, b) => a.tech.indexOf(id) - b.tech.indexOf(id)).slice(0, 4);
      kin.forEach((i, j) => {
        near.add(i.id);
        const b = a + (j - (kin.length - 1) / 2) * .27, m = im(i.id);
        m.to = pose(Math.cos(b) * (R + 380 * wide()), Math.sin(b) * (R + 380), 1, .9);
        links.push([t, m, .4]); fitTo.push(m);
      });
    });
  }
}

// ---- drawing
const canvas = $<HTMLCanvasElement>("map"), g = canvas.getContext("2d")!;
let view: ZoomTransform = zoomIdentity, W = 0, H = 0, queued = false;
function draw() { if (!queued) { queued = true; requestAnimationFrame(() => { queued = false; paint(); }); } }

function star(x: number, y: number, r: number) {
  // Khatam: two squares, one turned 45 degrees.
  g.beginPath();
  for (let k = 0; k < 16; k++) {
    const a = k * Math.PI / 8 - Math.PI / 2, q = k % 2 ? r * .765 : r;
    g[k ? "lineTo" : "moveTo"](x + Math.cos(a) * q, y + Math.sin(a) * q);
  }
  g.closePath();
}
function curve(a: Node, b: Node, alpha: number, width: number) {
  const p = a.now, q = b.now, mx = (p.x + q.x) / 2, my = (p.y + q.y) / 2, dx = q.x - p.x, dy = q.y - p.y;
  g.globalAlpha = alpha; g.lineWidth = width / view.k; g.beginPath(); g.moveTo(p.x, p.y);
  g.quadraticCurveTo(mx - dy * .12, my + dx * .12, q.x, q.y); g.stroke();
}

function paint() {
  const d = devicePixelRatio || 1, resting = !picked.length && !shown;
  g.setTransform(d, 0, 0, d, 0, 0); g.globalAlpha = 1; g.fillStyle = css.void; g.fillRect(0, 0, W, H);
  g.translate(view.x, view.y); g.scale(view.k, view.k);

  const line = Math.max(17, 12 / view.k); // never smaller than 12px on screen
  g.strokeStyle = css.cyan;
  for (const [a, b, o] of links) curve(a, b, Math.min(a.now.a, b.now.a, o), 1);
  const lit = new Set<Node>();
  if (hover && resting && hover.kind !== "job") {
    lit.add(hover);
    const ends = hover.img ? hover.img.tech.map(tn) : using(hover.id).map(i => im(i.id));
    for (const e of ends) { lit.add(e); curve(hover, e, .8, 1.2); }
  }
  for (const n of nodes) {
    const { x, y, s } = n.now, a = n.now.a * (lit.size && !lit.has(n) ? .22 : 1);
    if (a < .02) continue;
    g.globalAlpha = a;
    if (n.kind === "img") {
      const w = n.w * s, h = n.h * s;
      g.save(); g.beginPath(); g.roundRect(x - w / 2, y - h / 2, w, h, 4); g.clip();
      const pic = n.id === shown && n.sharp?.naturalWidth ? n.sharp : n.el!;
      if (pic.complete && pic.naturalWidth) g.drawImage(pic, x - w / 2, y - h / 2, w, h);
      else { g.fillStyle = "#17133f"; g.fillRect(x - w / 2, y - h / 2, w, h); }
      g.restore();
      g.strokeStyle = hover === n ? css.cyan : css.edge; g.lineWidth = (hover === n ? 2 : 1) / view.k;
      g.beginPath(); g.roundRect(x - w / 2, y - h / 2, w, h, 4); g.stroke();
    } else if (n.kind === "job") {
      g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = css.text;
      g.font = `500 64px "EB Garamond", serif`; g.fillText(n.job!.name, x, y - 6);
      g.fillStyle = css.soft; g.font = `400 ${line}px "DM Sans", sans-serif`; if (view.k > .5) g.fillText(n.job!.line, x, y + 40);
    } else {
      const on = picked.includes(n.id) || hover === n, r = 13 * s;
      star(x, y, r); g.fillStyle = on ? css.cyan : css.void; g.fill(); g.strokeStyle = css.cyan; g.lineWidth = 1.6; g.stroke();
      const fs = Math.max(line, 17 * Math.sqrt(s));
      g.font = `500 ${fs}px "DM Sans", sans-serif`; g.textAlign = "center"; g.textBaseline = "top";
      const ly = y + r + 6, tw = g.measureText(n.tech!.name).width;
      g.globalAlpha = a * .82; g.fillStyle = css.void; g.beginPath(); g.roundRect(x - tw / 2 - 7, ly - 3, tw + 14, fs + 8, 5); g.fill();
      g.globalAlpha = a; g.fillStyle = on ? css.cyan : css.text; g.fillText(n.tech!.name, x, ly);
    }
  }
  // Names for hovered pictures, at a fixed screen size
  if (hover?.img) {
    const n = hover, px = n.now.x * view.k + view.x, py = (n.now.y + n.h * n.now.s / 2) * view.k + view.y + 8;
    g.setTransform(d, 0, 0, d, 0, 0); g.globalAlpha = 1; g.font = `500 13px "DM Sans", sans-serif`; g.textAlign = "center"; g.textBaseline = "top";
    const w = g.measureText(n.img!.title).width + 18, cx = Math.max(w / 2 + 4, Math.min(W - w / 2 - 4, px)), cy = Math.min(py, H - 30);
    g.fillStyle = css.text; g.beginPath(); g.roundRect(cx - w / 2, cy, w, 24, 5); g.fill(); g.fillStyle = css.void; g.fillText(n.img!.title, cx, cy + 5);
  }
}

// ---- camera and movement
const z = zoom<HTMLCanvasElement, unknown>().scaleExtent([.12, 5]).on("zoom", e => { view = e.transform; if (e.sourceEvent) cancelAnimationFrame(raf); draw(); if (e.sourceEvent) settle(); });
const sel = select(canvas).call(z).on("dblclick.zoom", null);
let raf = 0;
function settle() { for (const n of nodes) n.now = { ...n.to }; }

function fit(list: Node[]) {
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (const n of list) {
    const p = n.to, hw = Math.max(n.w * p.s / 2, n.kind === "tech" ? 85 : 0), hh = n.kind === "tech" ? 48 : n.h * p.s / 2;
    x0 = Math.min(x0, p.x - hw); x1 = Math.max(x1, p.x + hw); y0 = Math.min(y0, p.y - hh); y1 = Math.max(y1, p.y + hh);
  }
  const k = Math.min(1.5, (W - 40) / (x1 - x0), (H - 116) / (y1 - y0));
  return zoomIdentity.translate(W / 2, H / 2 + 4).scale(k).translate(-(x0 + x1) / 2, -(y0 + y1) / 2);
}
function move(jump = false) {
  cancelAnimationFrame(raf);
  const a = view, b = fit(fitTo), t0 = performance.now(), ms = jump || calm.matches ? 0 : 620;
  for (const n of nodes) {
    n.from = { ...n.now };
    if (n.from.a < .02) n.from = { ...n.to, a: 0 };
    if (n.to.a === 0) n.to = { ...n.from, a: 0 };
  }
  const step = (now: number) => {
    const t = ms ? Math.min(1, (now - t0) / ms) : 1, e = 1 - (1 - t) ** 4, mix = (p: number, q: number) => p + (q - p) * e;
    for (const n of nodes) n.now = { x: mix(n.from.x, n.to.x), y: mix(n.from.y, n.to.y), s: mix(n.from.s, n.to.s), a: mix(n.from.a, n.to.a) };
    sel.call(z.transform, zoomIdentity.translate(mix(a.x, b.x), mix(a.y, b.y)).scale(mix(a.k, b.k)));
    if (t < 1) raf = requestAnimationFrame(step);
  };
  if (ms) raf = requestAnimationFrame(step); else step(t0);
}
function size() {
  const r = canvas.getBoundingClientRect(), d = devicePixelRatio || 1;
  if (r.width === W && r.height === H) return false;
  W = r.width; H = r.height; canvas.width = W * d; canvas.height = H * d; return true;
}

function at(e: PointerEvent | MouseEvent): Node | null {
  const r = canvas.getBoundingClientRect(), x = (e.clientX - r.left - view.x) / view.k, y = (e.clientY - r.top - view.y) / view.k;
  for (let k = nodes.length - 1; k >= 0; k--) {
    const n = nodes[k], p = n.now;
    if (n.kind === "job" || p.a < .1) continue;
    const pad = n.kind === "tech" ? 22 * p.s : 0, hw = n.kind === "tech" ? 60 : n.w * p.s / 2, hh = n.kind === "tech" ? pad : n.h * p.s / 2;
    if (Math.abs(x - p.x) < hw && y > p.y - hh && y < p.y + hh + (n.kind === "tech" ? 22 : 0)) return n;
  }
  return null;
}
canvas.addEventListener("pointermove", e => { if (e.pointerType === "touch") return; const n = at(e); if (n !== hover) { hover = n; canvas.classList.toggle("over", !!n); draw(); } });
canvas.addEventListener("pointerleave", () => { hover = null; draw(); });
canvas.addEventListener("click", e => {
  const n = at(e);
  if (!n) return;
  if (n.kind === "img") n.id === shown ? undefined : goImg(n.id);
  else if (e.shiftKey) toggle(n.id);
  else goTech([n.id]);
});

// ---- panels
type Kid = Element | string | null | false;
function h(tag: string, props: Record<string, unknown> = {}, ...kids: Kid[]) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) k.startsWith("on") ? e.addEventListener(k.slice(2), v as EventListener) : k in e && k !== "list" ? ((e as any)[k] = v) : e.setAttribute(k, String(v));
  put(e, ...kids); return e;
}
const put = (e: Element, ...kids: Kid[]) => e.append(...kids.filter((k): k is Element | string => !!k));
const closeMenu = () => { document.body.classList.remove("open"); $("menu").setAttribute("aria-expanded", "false"); $("menu").textContent = "Techniques"; };

function list() {
  const q = $<HTMLInputElement>("q").value.trim().toLowerCase(), hit = (...s: string[]) => s.join(" ").toLowerCase().includes(q);
  const box = $("list"), top = $("index").scrollTop; box.replaceChildren();
  for (const j of jobs) {
    const mine = techniques.filter(t => t.job === j.id && (!q || hit(t.name, t.what, t.use, j.name)));
    if (!mine.length) continue;
    box.append(h("h2", {}, j.name), h("p", {}, j.line), h("ul", {}, ...mine.map(t => {
      const n = using(t.id).length;
      return h("li", {}, h("button", { className: "row" + (n ? "" : " none"), "aria-pressed": picked.includes(t.id),
        onclick: (e: MouseEvent) => { closeMenu(); e.shiftKey ? toggle(t.id) : goTech([t.id]); } }, t.name, h("i", {}, String(n))));
    })));
  }
  if (q) {
    const pics = images.filter(i => inSet(i) && hit(i.title, i.project, i.read)).slice(0, 30);
    if (pics.length) box.append(h("h2", {}, "Images"), h("div", {}, ...pics.map(i =>
      h("button", { className: "pic", onclick: () => { closeMenu(); goImg(i.id); } }, h("img", { src: `media/${i.id}.s.webp`, alt: "" }), i.title))));
    if (!box.children.length) box.append(h("p", {}, "Nothing matches. Try a simpler word, like light or door."));
  }
  $("index").scrollTop = top;
  if (!q) box.querySelector("[aria-pressed=true]")?.scrollIntoView({ block: "nearest" });
}

async function copy(b: HTMLButtonElement, text: string) {
  try { await navigator.clipboard.writeText(text); }
  catch { const a = h("textarea", { value: text }) as HTMLTextAreaElement; document.body.append(a); a.select(); document.execCommand("copy"); a.remove(); }
  const was = b.textContent; b.textContent = "Copied. Paste it into your AI chat"; setTimeout(() => b.textContent = was, 2200);
}

function detail() {
  const d = $("detail"); d.replaceChildren(); d.scrollTop = 0; d.hidden = !picked.length && !shown;
  $("back").hidden = $("hint").hidden = false; ($("hint").hidden = !d.hidden); ($("back").hidden = d.hidden);
  if (shown) {
    const i = I.get(shown)!;
    put(d, h("img", { className: "shot", src: `media/${i.id}.webp`, alt: i.title }), h("h1", {}, i.title),
      h("p", { className: "sub" }, [i.project, { client: "client work", own: "my work", study: "", sample: "" }[i.set]].filter(Boolean).join(", ")),
      i.set === "study" && h("p", { className: "study" }, "For study only. Borrow the technique, never the picture."),
      i.read && h("p", { className: "lead" }, i.read), h("h3", {}, "Techniques in it"),
      h("div", { className: "chips" }, ...i.tech.map(t => h("button", { onclick: () => goTech([t]) }, T.get(t)!.name))),
      h("button", { className: "act main", onclick: () => openBrief(i.tech) }, "Write a brief with these"),
      h("div", { className: "chips" }, h("button", { onclick: () => openEditor(i) }, "Edit"), h("button", { onclick: () => removeImage(i) }, "Remove")));
  } else if (picked.length) {
    const both = images.filter(i => inSet(i) && picked.every(p => i.tech.includes(p)));
    if (picked.length > 1) d.append(h("section", {}, h("h1", {}, picked.map(p => T.get(p)!.name).join(" + ")),
      h("p", { className: "lead" }, both.length === 1 ? `One image uses ${picked.length === 2 ? "both" : "all three"}: the large picture nearest the centre.` : both.length ? `${both.length} images use ${picked.length === 2 ? "both" : "all three"}: the large pictures nearest the centre.` : "No image here uses them together yet. That may be a gap worth trying.")));
    for (const id of picked) {
      const t = T.get(id)!;
      d.append(h("section", {}, h(picked.length > 1 ? "h2" : "h1", {}, t.name), h("p", { className: "lead" }, t.what),
        h("h3", {}, "Use it"), h("p", {}, t.use), h("h3", {}, "In motion"), h("p", {}, t.motion), h("h3", {}, "Watch for"), h("p", {}, t.watch),
        picked.length > 1 && h("div", { className: "chips" }, h("button", { onclick: () => toggle(id) }, `Remove ${t.name.toLowerCase()}`))));
    }
    const pair = new Map<string, number>();
    for (const i of both) for (const t of i.tech) if (!picked.includes(t)) pair.set(t, (pair.get(t) || 0) + 1);
    const top = [...pair].sort((a, b) => b[1] - a[1]).slice(0, 7);
    d.append(h("section", {},
      picked.length < MAX && top.length > 0 && h("h3", {}, "Combine with"),
      picked.length < MAX && top.length > 0 && h("div", { className: "chips" }, ...top.map(([t, n]) => h("button", { onclick: () => toggle(t) }, T.get(t)!.name, h("i", {}, String(n))))),
      picked.length < MAX && h("p", { className: "sub" }, "Or hold Shift and pick any other technique."),
      h("button", { className: "act main", onclick: () => openBrief(picked) }, "Write a campaign brief")));
  }
}

function update(jump = false) { read(); list(); detail(); size(); arrange(); move(jump); }
addEventListener("hashchange", () => update());
$("home").onclick = $("back").onclick = () => { closeMenu(); go(""); };
$("menu").onclick = () => { const o = document.body.classList.toggle("open"); $("menu").setAttribute("aria-expanded", String(o)); $("menu").textContent = o ? "Close" : "Techniques"; };
$("q").oninput = list;
$("sets").onchange = e => { set = (e.target as HTMLInputElement).value; update(); };
addEventListener("keydown", e => {
  if (document.querySelector("dialog[open]")) return;
  if (e.key === "Escape") { if (document.body.classList.contains("open")) closeMenu(); else if (picked.length || shown) go(""); }
  if (e.key === "/" && document.activeElement?.tagName !== "INPUT") { e.preventDefault(); $("q").focus(); }
});
new ResizeObserver(() => { if (size()) move(true); }).observe($("stage"));

// ---- editing: every change goes to the app on this PC, then the page reloads with the new library
const token = document.querySelector<HTMLMetaElement>("meta[name=eyeloom-token]")!.content;
async function api(name: string, body: unknown, meta?: unknown) {
  const raw = body instanceof Blob;
  const r = await fetch("/api/" + name, { method: "POST", body: raw ? body as Blob : JSON.stringify(body),
    headers: { "X-Eyeloom": token, ...(meta ? { "X-Meta": encodeURIComponent(JSON.stringify(meta)) } : {}) } })
    .catch(() => { throw new Error("Eyeloom is not answering. Close the window and open it again."); });
  const d = await r.json(); if (!r.ok) throw new Error(d.error); return d;
}
const act = (name: string, body: unknown = {}) => api(name, body).catch(e => { alert(e.message); return null; });
const reload = (hash = "") => { history.replaceState(null, "", hash ? "#" + hash : location.pathname); location.reload(); };

const editor = $<HTMLDialogElement>("editor"), edImg = $<HTMLImageElement>("ed-img"), edVideo = $<HTMLVideoElement>("ed-video");
const field = (id: string) => $<HTMLInputElement>(id);
let editing: Img | null = null, file: File | null = null, tags: string[] = [], blobUrl = "";

function tagList() {
  $("ed-tech").replaceChildren(...jobs.flatMap(j => [h("h2", {}, j.name), h("div", {}, ...techniques.filter(t => t.job === j.id).map(t => {
    const n = tags.indexOf(t.id);
    return h("button", { type: "button", className: "tag", title: t.what, "aria-pressed": n >= 0, onclick: () => {
      tags = n >= 0 ? tags.filter(x => x !== t.id) : tags.length < 4 ? [...tags, t.id] : tags; tagList(); } }, n >= 0 && h("b", {}, String(n + 1)), t.name);
  }))]));
}
function setFile(f: File | null) {
  file = f; if (blobUrl) URL.revokeObjectURL(blobUrl); blobUrl = f ? URL.createObjectURL(f) : "";
  const video = !!f && f.type.startsWith("video/");
  edVideo.hidden = $("ed-tip").hidden = !video; edImg.hidden = video || !(f || editing); $("ed-pick").hidden = !!(f || editing);
  edVideo.removeAttribute("src"); edVideo.load(); if (video) edVideo.src = blobUrl;
  if (!video) edImg.src = f ? blobUrl : editing ? `media/${editing.id}.webp` : "data:,";
  if (f && !field("ed-title").value) field("ed-title").value = f.name.replace(/\.[^.]+$/, "").replace(/[-_]+/g, " ").trim();
}
function openEditor(i: Img | null, f: File | null = null) {
  editing = i; tags = i ? [...i.tech] : [...picked];
  $("ed-head").textContent = i ? "Edit image" : "Add an image"; $("ed-error").textContent = "";
  field("ed-title").value = i?.title ?? ""; field("ed-project").value = i?.project ?? ""; field("ed-read").value = i?.read ?? "";
  for (const r of editor.querySelectorAll<HTMLInputElement>("[name=ed-set]")) r.checked = r.value === (i ? i.set : "own");
  tagList(); setFile(f); if (!editor.open) editor.showModal(); editor.querySelector(".fields")!.scrollTop = 0;
}
async function frame(): Promise<Blob> {
  const c = document.createElement("canvas"); c.width = edVideo.videoWidth; c.height = edVideo.videoHeight;
  if (!c.width) throw new Error("This video cannot be read here. Save a frame as an image and add that.");
  c.getContext("2d")!.drawImage(edVideo, 0, 0);
  return new Promise((ok, no) => c.toBlob(b => b ? ok(b) : no(new Error("That frame could not be saved.")), "image/png"));
}
editor.querySelector("form")!.addEventListener("submit", async e => {
  e.preventDefault();
  const save = $<HTMLButtonElement>("ed-save"); save.disabled = true; $("ed-error").textContent = "";
  try {
    if (!editing && !file) throw new Error("Choose an image first.");
    const set = editor.querySelector<HTMLInputElement>("[name=ed-set]:checked")?.value ?? editing?.set;
    const meta = { title: field("ed-title").value, project: field("ed-project").value, read: field("ed-read").value, set, tech: tags };
    const d = editing ? await api("edit", { id: editing.id, ...meta }) : await api("add", file!.type.startsWith("video/") ? await frame() : file!, meta);
    reload("i=" + d.id);
  } catch (x) { $("ed-error").textContent = (x as Error).message; save.disabled = false; }
});
$("ed-cancel").onclick = () => editor.close();
editor.addEventListener("close", () => { setFile(null); });
$("ed-pick").onclick = () => $("ed-file").click();
$("ed-file").onchange = () => { const f = field("ed-file").files?.[0]; if (f) setFile(f); field("ed-file").value = ""; };
$("add").onclick = () => { closeMenu(); openEditor(null); };
async function removeImage(i: Img) {
  if (confirm(`Remove "${i.title}" from your library?\n\nIt moves to the "removed" folder inside your library folder.`) && await act("remove", { id: i.id })) reload();
}

let drag = 0;
const hasFile = (e: DragEvent) => !!e.dataTransfer?.types.includes("Files");
addEventListener("dragenter", e => { if (hasFile(e)) { drag++; document.body.classList.add("dropping"); } });
addEventListener("dragleave", e => { if (hasFile(e) && --drag <= 0) { drag = 0; document.body.classList.remove("dropping"); } });
addEventListener("dragover", e => { if (hasFile(e)) e.preventDefault(); });
addEventListener("drop", e => {
  if (!hasFile(e)) return;
  e.preventDefault(); drag = 0; document.body.classList.remove("dropping");
  const f = [...e.dataTransfer!.files].find(f => /^(image|video)\//.test(f.type));
  if (!f) alert("Drop an image or a video.");
  else if (editor.open && !editing) setFile(f);
  else if (!document.querySelector("dialog[open]")) openEditor(null, f);
});

// ---- campaign brief
const brief = $<HTMLDialogElement>("brief"); let briefTech: string[] = [];
function openBrief(ids: string[]) {
  briefTech = [...ids]; $("br-tech").textContent = ids.map(t => T.get(t)!.name).join(" + ");
  field("br-rules").value = window.ATLAS.rules; brief.showModal();
}
$("br-copy").onclick = e => {
  const v = (id: string) => field(id).value.trim(), row = (k: string, id: string) => v(id) && `${k}: ${v(id)}`;
  if (v("br-rules") !== window.ATLAS.rules) { window.ATLAS.rules = v("br-rules"); act("rules", { rules: v("br-rules") }); }
  const seen = images.filter(i => briefTech.every(t => i.tech.includes(t)) && i.read).slice(0, 4);
  copy(e.currentTarget as HTMLButtonElement, [
    "You are an art director. Give me 3 different campaign concepts built on the visual techniques below.",
    [row("For", "br-what"), row("Audience", "br-who"), row("The one message", "br-say"), row("Format", "br-format")].filter(Boolean).join("\n"),
    "Techniques to use:\n" + briefTech.map(id => { const t = T.get(id)!; return `- ${t.name}: ${t.what} How: ${t.use} In motion: ${t.motion} Watch for: ${t.watch}`; }).join("\n"),
    seen.length > 0 && "What has worked before with these techniques (learn from it, do not copy the picture):\n" + seen.map(i => `- ${i.title}: ${i.read}`).join("\n"),
    v("br-rules") && "Rules to respect:\n" + v("br-rules"),
    "For each concept give: a name, the picture (what is in frame, where, what light, what colour), a line of 8 words or fewer, the first 2 seconds and last frame if it moves, and the main risk. No two concepts may share the same metaphor. Then recommend one and say why.",
  ].filter(Boolean).join("\n\n"));
};

// ---- library folder
$("folder").textContent = window.ATLAS.folder;
$("open-folder").onclick = () => act("open-folder");
$("choose-folder").onclick = async () => { if ((await act("choose-folder"))?.changed) reload(); };
$("remove-samples").hidden = !images.some(i => i.set === "sample");
$("remove-samples").onclick = async () => { if (confirm("Remove the sample images? Your own images stay.") && await act("remove-samples")) reload(); };

rest();
for (const n of nodes) n.now = { ...n.home };
update(true);
document.fonts.load('500 20px "EB Garamond"').then(() => document.fonts.load('500 20px "DM Sans"')).then(draw);
