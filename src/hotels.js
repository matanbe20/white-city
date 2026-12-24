// The hotels along the seafront, after photographs, on their mapped outlines (pipeline/landmarks.py)
import { PLAIN, WIN, CONC, GLASS, GLOW, WATER, frame, box, plate, arch, area, longest, wallFrame, letters, place, mid, grow, scaled } from './build.js';
const W = [.80, .79, .76], SAND = [.66, .59, .48], PALE = [.72, .69, .62], GREY = [.50, .47, .41], NIGHT = [.035, .042, .05], RAIL = [.42, .50, .54];
const edges = r => r.map((a, i) => { const b = r[(i + 1) % r.length]; return { a, b, l: Math.hypot(b[0] - a[0], b[1] - a[1]) }; });
// n of a wall: x east, z south
const facing = (e, x, z) => { const nx = -(e.b[1] - e.a[1]) / e.l, nz = (e.b[0] - e.a[0]) / e.l; return nx * x + nz * z; };
// a wall of rooms: dark glass at the back, floor slabs and fins in front of it, rails or solid fronts between them
function rooms(B, a, b, y0, y1, o) {
  const f = wallFrame(a, b, 0), h = Math.hypot(b[0] - a[0], b[1] - a[1]) / 2, n = Math.max(1, Math.round((y1 - y0) / (o.fh || 3.2))), s = (y1 - y0) / n, k = Math.max(1, Math.round(2 * h / (o.bay || 3.7))), w = 2 * h / k, d = o.d || 1.2, c = o.col, t = o.slab || .22, fin = o.fin ?? .14;
  B.quad(f(-h, y0, .05), f(h, y0, .05), f(h, y1, .05), f(-h, y1, .05), f.n(0, 0, 1), o.back || c, WIN, [w, s, .80, .74], [[0, 0, 2 * h, y1 - y0], [2 * h, 0, 2 * h, y1 - y0], [2 * h, y1 - y0, 2 * h, y1 - y0], [0, y1 - y0, 2 * h, y1 - y0]]);
  for (let j = 0; j <= n; j++) box(B, f, -h, h, y0 + j * s - t / 2, y0 + j * s + t / 2, 0, d, c);
  if (fin) for (let i = 0; i <= k; i++) box(B, f, -h + i * w - fin, -h + i * w + fin, y0, y1, 0, d + (o.out || 0), o.finCol || c);
  for (let j = 0; j < n; j++) if (o.solid) box(B, f, -h, h, y0 + j * s, y0 + j * s + o.solid, d - .12, d, o.front || c); else if (o.rail !== false) { box(B, f, -h, h, y0 + j * s + 1.0, y0 + j * s + 1.06, d - .08, d - .02, o.front || RAIL); box(B, f, -h, h, y0 + j * s + .2, y0 + j * s + .92, d - .06, d - .03, (o.front || RAIL).map(v => v * .55)); }
}
const roof = (B, r, y, h = 1.0, c = W) => { B.flat(r, y, [.45, .44, .41]); B.walls(r, y, y + h, c); B.walls([...grow(r, -.25)].reverse(), y, y + h, c); };
const hut = (B, r, y, s, h, c = W) => B.prism(scaled(r, s), y, y + h, c);
// letters on the wall that looks toward (x, z)
const sign = (add, r, text, y, h, x, z, ink = [0.91, 0.89, 0.84], glow = 1, out = 1.5) => { const e = edges(r).filter(q => q.l > 6).sort((p, q) => facing(q, x, z) - facing(p, x, z))[0], f = wallFrame(e.a, e.b, 0), m = letters(text, h, '600 $px "Segoe UI", Arial, sans-serif', ink, glow); add(place(m, f, 0, y, out)); };
const pool = (B, x, y, z, a, w, d) => { const f = frame(x, y, z, a); box(B, f, -w / 2 - .5, w / 2 + .5, 0, .3, -d / 2 - .5, d / 2 + .5, W); B.quad(f(-w / 2, .32, d / 2), f(w / 2, .32, d / 2), f(w / 2, .32, -d / 2), f(-w / 2, .32, -d / 2), [0, 1, 0], [.05, .30, .38], WATER); };
const slabTower = (B, d, r, y0, y1, o, ends = W, min = 15) => { const c = grow(r, -(o.d || 1.2)); B.prism(c, y0, y1, ends); for (const e of edges(c)) if (e.l > min) rooms(B, e.a, e.b, y0 + (o.base || 0), y1, o); };
export const HOTELS = {
  // Dan: the sea front of 1986 by Yaacov Agam, a white grid whose panels run through the rainbow from blue in the north to red in the south
  dan(B, d, add) {
    const y = d.g, [a, b] = d.r, H = 25.5, fr = 5.2, hue = [[.03, .10, .42], [.04, .24, .60], [.03, .42, .58], [.10, .52, .48], [.62, .66, .52], [.82, .64, .07], [.86, .47, .03], [.82, .27, .03], [.70, .12, .04], [.80, .36, .04], [.84, .60, .08]];
    B.walls(b, y - 2, y + 30, W, WIN, [3.6, 3.3, .60, .52]); roof(B, b, y + 30); hut(B, b, y + 30, .42, 4.5); B.walls(a, y + fr, y + H, W, PLAIN); B.walls(grow(a, -2.4), y - 2, y + fr, [.42, .40, .36], GLASS, [3, 5, .06, 0.1]); B.flat(a, y + fr, W, PLAIN, -1); roof(B, a, y + H, 1.2);
    const e = edges(a).sort((p, q) => q.l - p.l).slice(0, 2).sort((p, q) => facing(q, -1, 0) - facing(p, -1, 0))[0], f = wallFrame(e.a, e.b, y), h = e.l / 2, n = 6, s = (H - fr - .6) / n, k = Math.round(e.l / 2.75), w = e.l / k, north = e.a[1] < e.b[1] ? 0 : 1;
    B.quad(f(-h, fr, .06), f(h, fr, .06), f(h, H, .06), f(-h, H, .06), f.n(0, 0, 1), W, WIN, [w, s, .92, .90], [[0, 0, e.l, H - fr], [e.l, 0, e.l, H - fr], [e.l, H - fr, e.l, H - fr], [0, H - fr, e.l, H - fr]]);
    for (let i = 0; i < k; i++) { const t = (i + .5) / k, q = (north ? 1 - t : t) * (hue.length - 1), m = Math.min(hue.length - 2, Math.floor(q)), g = q - m, c = hue[m].map((v, j) => v + (hue[m + 1][j] - v) * g), u = -h + i * w; box(B, f, u - .10, u + .10, fr, H, 0, .55, W); for (let j = 0; j <= n; j++) { const v = fr + j * s, z = (i * 7 + j * 3) % 5; box(B, f, u + .10, u + w - .10, Math.max(fr, v - .35), Math.min(H, v + .75), .05, .34, z ? c : c.map(p => p * .62 + .20)); box(B, f, u + .10, u + .42, Math.max(fr, v + .7), Math.min(H, v + s), .05, .30, c.map(p => p * .85)); } }
    box(B, f, -h, h, H, H + 1.2, -.3, .6, W); box(B, f, -h, h, fr - .5, fr, -1, .6, W); for (let i = 0; i <= k; i += 2) box(B, f, -h + i * w - .22, -h + i * w + .22, -2, fr, -.6, -.1, W);
  },
  // Hilton (Rechter, 1965): a long slab standing across the cliff, its two faces a deep grid of concrete, with the lift tower on the south side
  hilton(B, d, add) {
    const y = d.g, [r, top, core] = d.r, H = 62, b = 9.5, c = [.64, .59, .50], g = grow(r, -1.3); B.walls(grow(r, -4), y - 6, y + b, [.40, .37, .32], GLASS, [3.6, 5, .1, .1]); B.flat(r, y + b, c, CONC, -1); B.prism(g, y + b, y + H, c, CONC); roof(B, g, y + H, 1.1, c);
    for (const e of edges(g)) if (e.l > 40) rooms(B, e.a, e.b, y + b, y + H, { col: c, back: [.30, .27, .23], bay: 3.9, fh: 3.28, d: 1.5, slab: .34, fin: .20, solid: .75, front: [.70, .65, .56] }); for (const e of edges(r)) if (e.l > 40) { const f = wallFrame(e.a, e.b, y); for (let i = 0; i <= 12; i++) { const u = -e.l / 2 + 1 + i * (e.l - 2) / 12; box(B, f, u - .5, u + .5, -6, b, -1.6, -.4, c, CONC); } }
    B.prism(grow(top, -1.5), y + H, y + H + 3.4, c, CONC); B.prism(core, y - 6, y + H + 8, c, CONC); sign(add, core, 'HILTON', y + H + 5.2, 2.6, 0, 1, [0.91, 0.89, 0.84], 1.6, .1);
  },
  // Renaissance: two white slabs side by side, one longer, each front folded into tall fins with small balconies between them
  renaissance(B, d, add) {
    const y = d.g, H = 60, r = d.r[0], b = 9; B.prism(grow(r, 3), y - 3, y + b, [.70, .68, .63], WIN, [4.4, 4.2, .66, .5]); const c = grow(r, -1.3); B.prism(c, y + b, y + H, W); roof(B, c, y + H, 1.0);
    for (const e of edges(c)) if (e.l > 20) { rooms(B, e.a, e.b, y + b, y + H, { col: W, bay: 3.5, fh: 3.0, d: 1.7, slab: .2, fin: .17, out: .5, solid: .9 }); }
    const q = edges(c).filter(e => e.l < 30).sort((p, s) => facing(s, 0, -1) - facing(p, 0, -1))[0], f = wallFrame(q.a, q.b, y); box(B, f, -3.2, 3.2, b, H + 7.5, -7, 1.0, W); const m = letters('R', 4.4, '600 $px Georgia, serif', [0.10, 0.07, 0.04], 1.2); add(place(m, f, 0, H + 3.6, 1.06));
  },
  // Sheraton: a sand-coloured tower on a podium with the pool, rooms behind a square grid, a brown attic with the emblem
  sheraton(B, d, add) {
    const y = d.g, [t, pod, core] = d.r, c = [.70, .62, .49], br = [.24, .16, .10], b = 11, H = 74; B.prism(pod, y - 3, y + b, [.62, .56, .46], WIN, [4.8, 3.6, .74, .55]); const q = grow(t, -.7); B.walls(q, y + b, y + H, c, WIN, [3.6, 3.15, .82, .72]); B.flat(q, y + H, [.4, .38, .34]); B.walls(grow(t, -.3), y + H, y + H + 3.6, c); B.flat(grow(t, -.3), y + H + 3.6, c);
    for (const e of edges(q)) if (e.l > 9) rooms(B, e.a, e.b, y + b, y + H, { col: c, back: [.33, .27, .20], bay: 3.6, fh: 3.15, d: .85, slab: .30, fin: .16, rail: false }); B.prism(core, y + H, y + H + 9.5, br); sign(add, core, 'S', y + H + 6.4, 4.2, -1, .2, [0.82, 0.70, 0.44], 1.6, .1);
    const e = edges(pod).sort((p, s) => facing(s, -1, 0) * s.l - facing(p, -1, 0) * p.l)[0], f = wallFrame(e.a, e.b, y); const p = f(-6, b, -7); pool(B, p[0], p[1], p[2], f.ang, 13, 6);
  },
  // Herods: a dark grid of bronze glass between thin pale fins, on a waist of columns
  herods(B, d, add) {
    const y = d.g, r = d.r[0], b = 9, H = 66, c = [.46, .42, .36]; B.prism(grow(r, 2), y - 3, y + b - 3, [.55, .52, .46], WIN, [4.4, 4, .75, .62]); B.walls(grow(r, -3), y + b - 3, y + b, NIGHT, GLASS, [3, 3, .05, 5.1]); B.flat(r, y + b, c, CONC, -1); const g = grow(r, -.9); B.prism(g, y + b, y + H, c, CONC); roof(B, g, y + H, 3.0, c);
    for (const e of edges(g)) if (e.l > 9) rooms(B, e.a, e.b, y + b, y + H, { col: c, back: [.20, .17, .14], bay: 3.7, fh: 3.0, d: 1.0, slab: .26, fin: .15, finCol: [.58, .54, .47], front: [.12, .11, .10] }); hut(B, r, y + H, .4, 6, c); sign(add, r, 'HERODS', y + H + 1.5, 2.0, -1, 0, [0.90, 0.74, 0.44], 1.6, -.7);
  },
  // Crowne Plaza: white, every room with its own blue-green balcony, the top edge cut into small arches
  crowne(B, d, add) {
    const y = d.g, r = d.r[0], b = 9, H = 69, bl = [.24, .44, .50]; B.prism(grow(r, 3.5), y - 3, y + b, [.74, .73, .70], GLASS, [3.4, 4.5, .12, .14]); const g = grow(r, -1.0); B.prism(g, y + b, y + H, W); roof(B, g, y + H, .9);
    for (const e of edges(g)) if (e.l > 24) { const f = wallFrame(e.a, e.b, y), h = e.l / 2, k = Math.round(e.l / 3.75), w = e.l / k, n = 19, s = (H - b) / n; B.quad(f(-h, b, .05), f(h, b, .05), f(h, H, .05), f(-h, H, .05), f.n(0, 0, 1), W, WIN, [w, s, .62, .66], [[0, 0, e.l, H - b], [e.l, 0, e.l, H - b], [e.l, H - b, e.l, H - b], [0, H - b, e.l, H - b]]); for (let i = 0; i < k; i++) { const u = -h + (i + .5) * w; box(B, f, u - w / 2 - .22, u - w / 2 + .22, b, H + 1.6, 0, .75, W); for (let j = 0; j < n; j++) { const v = b + j * s; box(B, f, u - w / 2 + .3, u + w / 2 - .3, v - .1, v + .12, 0, 1.05, W); box(B, f, u - w / 2 + .3, u + w / 2 - .3, v + .12, v + 1.0, .97, 1.03, bl); for (const q of [-1, 1]) box(B, f, u + q * (w / 2 - .33) - .03, u + q * (w / 2 - .33) + .03, v + .12, v + 1.0, 0, 1.03, bl); } const a = arch(u, H - .4, w - .5, 2.2, 8); plate(B, f, a, .5, [.60, .60, .58]); } box(B, f, h - .22, h + .22, b, H + 1.6, 0, .75, W); }
    hut(B, r, y + H, .5, 4); sign(add, r, 'CROWNE PLAZA', y + H + 2.6, 1.7, -1, 0, [1.00, 1.00, 1.00], 1.4, -4);
  },
  // Carlton: a beige block whose rooms hang over a narrow foot like a tulip
  carlton(B, d, add) {
    const y = d.g, r = d.r[0], c = [.72, .68, .60], b = 12, H = 51; B.walls(scaled(r, .72), y - 4, y + b, c, CONC); const m = 10; for (let j = 0; j < 3; j++) { const p = scaled(r, .72 + j * .08), q = scaled(r, .72 + (j + 1) * .08), y0 = y + b - 4.5 + j * 1.5; p.forEach((a, i) => { const k = (i + 1) % p.length, n = wallFrame(a, p[k], 0).n(0, -.6, .8); B.quad([a[0], y0, a[1]], [p[k][0], y0, p[k][1]], [q[k][0], y0 + 1.5, q[k][1]], [q[i][0], y0 + 1.5, q[i][1]], n, c, CONC); }); }
    const g = grow(r, -1.1); B.flat(r, y + b, c, PLAIN, -1); B.prism(g, y + b, y + H, c); roof(B, g, y + H, 1.2, c); for (const e of edges(g)) if (e.l > 9) rooms(B, e.a, e.b, y + b, y + H, { col: c, bay: 3.6, fh: 3.25, d: 1.2, slab: .24, fin: .22, solid: .85, front: [.78, .75, .68] }); hut(B, r, y + H, .45, 4.5, c); sign(add, r, 'CARLTON', y + H + 3.0, 2.4, 1, 0, [0.59, 0.04, 0.01], 1.5, -8); const p = mid(r); pool(B, p[0] - 8, y + H + .3, p[1], .3, 10, 5);
  },
  // InterContinental David: long bands of pale pink stone and glass over three stepped fronts
  david(B, d, add) {
    const y = d.g, r = d.r[0], c = [.66, .57, .47], H = 78; B.walls(r, y - 3, y + 14, c, WIN, [4.6, 4.6, .62, .56]); B.flat(r, y + 14, c); const g = grow(r, -.6); B.walls(g, y + 14, y + H, c, GLASS, [1.9, 3.2, .46, .05]); roof(B, g, y + H, 1.6, c); hut(B, r, y + H, .5, 6, c); for (let j = 0; j <= 20; j++) { const v = y + 14 + j * 3.2; B.slab(grow(r, -.15), v - .16, v + .1, c.map(q => q * 1.08)); }
    for (const e of edges(g)) if (e.l < 17 && e.l > 6) { const f = wallFrame(e.a, e.b, y); box(B, f, -e.l / 2, e.l / 2, 14, H + 1.6, -.4, .5, c); } sign(add, r, 'INTERCONTINENTAL', y + H - 1.2, 1.9, -1, 0, [1.00, 0.90, 0.72], 1.5, .3);
  },
  // Dan Panorama: a broad slab of brown-grey concrete, rows of deep boxes
  panorama(B, d, add) {
    const y = d.g, r = d.r[0], c = [.60, .54, .45], b = 10, H = 60; B.prism(grow(r, 4), y - 3, y + b, [.58, .53, .45], WIN, [4.6, 4.6, .60, .5]); const g = grow(r, -1.0); B.prism(g, y + b, y + H, c, CONC); roof(B, g, y + H, 1.4, c); for (const e of edges(g)) if (e.l > 24) rooms(B, e.a, e.b, y + b, y + H, { col: c, back: [.30, .26, .21], bay: 3.8, fh: 3.1, d: 1.3, slab: .28, fin: .20, solid: .95 }); hut(B, r, y + H, .35, 6, c); sign(add, r, 'DAN PANORAMA', y + H + .4, 1.9, -1, 0, [1.00, 1.00, 1.00], 1.5, .8);
  },
  // David Kempinski: a slim glass tower with pale uprights, open at the top
  kempinski(B, d, add) {
    const y = d.g, r = d.r[0], H = 108; B.prism(grow(r, 9), y - 2, y + 13, [.70, .69, .66], GLASS, [3, 4.3, .14, .16]); const g = grow(r, -1.2); B.walls(g, y + 13, y + H - 7, [.70, .72, .72], GLASS, [1.8, 3.15, .14, 1.12]); B.flat(g, y + H - 7, [.45, .44, .41]); for (let v = 16.2; v < H - 8; v += 3.15) for (const e of edges(g)) if (facing(e, -1, 0) > .5 || facing(e, 1, 0) > .5) { const f = wallFrame(e.a, e.b, y); box(B, f, -e.l / 2 + 1, e.l / 2 - 1, v - .12, v + .1, 0, 1.1, W); box(B, f, -e.l / 2 + 1, e.l / 2 - 1, v + .1, v + 1.05, 1.05, 1.09, RAIL); }
    for (const e of edges(g)) { const f = wallFrame(e.a, e.b, y), k = Math.round(e.l / 4); for (let i = 0; i <= k; i++) { const u = -e.l / 2 + i * e.l / k; box(B, f, u - .16, u + .16, 13, H, -.1, 1.2, W); } box(B, f, -e.l / 2 - .5, e.l / 2 + .5, H - .7, H, -1.6, 1.3, W); } hut(B, r, y + H - 7, .55, 5); sign(add, r, 'Kempinski', y + 9, 1.9, -1, 0, [1.00, 1.00, 1.00], 1.5, 9.2);
  },
  // Isrotel Tower: a round white tower that winds down in steps, with the pool deck on top like a tray
  isrotel(B, d, add) {
    const y = d.g; if (!d.lv) return; let last = null; for (const [a, b, R] of d.lv) for (const r of R) {
      if (a >= 104) { const c = mid(r), m = [], n = 48; for (let i = 0; i < n; i++) { const t = -i / n * 6.28318; m.push([Math.cos(t), Math.sin(t)]); } const o = k => m.map(q => [c[0] + q[0] * k, c[1] + q[1] * k]); B.lathe(c[0], c[1], [[8.6, y + a - 2.6], [13.2, y + a + .4], [13.4, y + b]], W, PLAIN, 48); B.flat(o(13.4), y + b - 1.0, [.62, .60, .55]); B.flat(o(9), y + b - .7, [.06, .32, .42], WATER); B.walls(o(9.3), y + b - 1.0, y + b - .68, W); last = o(13.4); continue; }
      if (b <= 15) { B.prism(r, y + a - (a < 1 ? 3 : 0), y + b, PALE, WIN, [4.2, 3.7, .68, .55]); continue; }
      const n = Math.max(1, Math.round((b - a) / 3.55)), s = (b - a) / n, g = grow(r, -1.1); B.walls(g, y + a, y + b, [.70, .69, .66], WIN, [2.6, s, .74, .70]); for (let j = 0; j < n; j++) { const v = y + a + j * s; B.slab(r, v - .14, v + .14, W); B.walls(r, v + .14, v + 1.0, W); B.walls([...grow(r, -.14)].reverse(), v + .14, v + 1.0, W); } B.flat(r, y + b, [.60, .59, .55]); }
    if (last) { const c = mid(last), m = letters('ISROTEL', 1.7, '700 $px "Segoe UI", Arial, sans-serif', [0.01, 0.08, 0.24], 1.2); add(place(m, frame(c[0], y + 106.2, c[1], -Math.PI / 2 - .3), 0, 0, 13.5)); }
  },
  // Opera Tower: white grid of square windows with red ledges, stepping down to the square, arcades of pointed arches around the foot
  opera(B, d, add) {
    const y = d.g, red = [.44, .16, .11]; if (!d.lv) return; for (const [a, b, R] of d.lv) for (const r of R) {
      const n = Math.max(1, Math.round((b - a) / 3.2)); if (b <= 5.2) { B.walls(grow(r, -3.2), y - 2, y + b, [.55, .52, .46], GLASS, [3, 4.6, .08, .1]); B.flat(r, y + b - .4, W, PLAIN, -1); B.walls(r, y + b - .5, y + b + .9, W); B.flat(r, y + b, [.52, .50, .46]); for (const e of edges(r)) { if (e.l < 5) continue; const f = wallFrame(e.a, e.b, y), k = Math.max(1, Math.round(e.l / 5.2)), w = e.l / k; for (let i = 0; i < k; i++) { const u = -e.l / 2 + (i + .5) * w, p = w / 2; for (const q of [-1, 1]) plate(B, f, q < 0 ? [[u - p, -1], [u - p + .55, -1], [u - p + .55, 2.6], [u, b - .4], [u - p, b - .4]] : [[u + p - .55, -1], [u + p, -1], [u + p, b - .4], [u, b - .4], [u + p - .55, 2.6]], 0, W); } } continue; }
      B.walls(r, y + a, y + b, W, WIN, [3.0, (b - a) / n, .56, .56]); B.flat(r, y + b, [.52, .50, .46]); for (const e of edges(r)) if (e.l > 2.5) { const f = wallFrame(e.a, e.b, y); box(B, f, -e.l / 2, e.l / 2, b - .1, b + .75, -.3, .22, b > 15 && facing(e, -1, 0) > .4 ? red : W); } }
  },
};
