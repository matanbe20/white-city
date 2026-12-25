// The four railway stations along the Ayalon: mapped platforms, and roofs, halls and footbridges on the outlines measured by pipeline/stations.py
import * as THREE from 'three/webgpu'; import { texture, uv } from 'three/tsl'; import { U } from './env.js';
import { GLOW, CONC, GLASS, PLAIN, box, frame, area, longest, wallFrame } from './build.js';
const ROOF = [.44, .47, .42], EDGE = [.60, .61, .58], BEAM = [.66, .66, .63], SLAB = [.50, .49, .46], METAL = [.40, .41, .42], G = [1.6, 2.6, .92, .94], GL = [.30, .36, .38], WARM = [1.9, 1.75, 1.5];
const NAMES = [['תל אביב - סבידור מרכז', 'Tel Aviv - Savidor Center', 'تل ابيب - سافيدور مركز'], ['תל אביב - השלום', 'Tel Aviv - HaShalom', 'تل ابيب - هشلوم'], ['תל אביב - ההגנה', 'Tel Aviv - HaHagana', 'تل ابيب - ههجناه'], ['תל אביב - אוניברסיטה', 'Tel Aviv - University', 'تل ابيب - الجامعة']];
const out = r => area(r) > 0 ? [...r].reverse() : r, mix = (a, b, t) => a + (b - a) * t, at = ([a, b, c, d]) => (u, v) => [mix(mix(a[0], b[0], u), mix(c[0], d[0], u), v), mix(mix(a[1], b[1], u), mix(c[1], d[1], u), v)];
/** a curved roof: P(u, v) → [x, z], h(u, v) → height; seen from above and from below */
function sheet(B, P, h, nu, nv, col, under = [.60, .60, .57], d = .14) {
  const p = (u, v, o = 0) => { const [x, z] = P(u, v); return [x, h(u, v) - o, z]; }, C = typeof col === 'function' ? col : () => col;
  for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) {
    const u0 = i / nu, u1 = (i + 1) / nu, v0 = j / nv, v1 = (j + 1) / nv, a = p(u0, v0), b = p(u1, v0), c = p(u1, v1), e = p(u0, v1), U1 = [c[0] - a[0], c[1] - a[1], c[2] - a[2]], V1 = [e[0] - b[0], e[1] - b[1], e[2] - b[2]]; let n = [U1[1] * V1[2] - U1[2] * V1[1], U1[2] * V1[0] - U1[0] * V1[2], U1[0] * V1[1] - U1[1] * V1[0]]; const l = Math.hypot(...n) * (n[1] < 0 ? -1 : 1) || 1; n = n.map(q => q / l);
    B.quad(a, b, c, e, n, C((u0 + u1) / 2, (v0 + v1) / 2), PLAIN); B.quad(p(u0, v0, d), p(u1, v0, d), p(u1, v1, d), p(u0, v1, d), n.map(q => -q), under, PLAIN);
  }
  const rim = (f, m) => { for (let i = 0; i < m; i++) { const [u0, v0] = f(i / m), [u1, v1] = f((i + 1) / m), a = p(u0, v0, .02 + d * 2), b = p(u1, v1, .02 + d * 2), c = p(u1, v1, -.05), e = p(u0, v0, -.05), n = [-(b[2] - a[2]), 0, b[0] - a[0]], l = Math.hypot(...n) || 1; for (const s of [1, -1]) B.quad(a, b, c, e, n.map(q => q / l * s), EDGE, PLAIN); } };
  rim(t => [t, 0], nu); rim(t => [t, 1], nu); rim(t => [0, t], nv); rim(t => [1, t], nv);
}
const post = (B, x, z, y0, y1, r = .16, c = BEAM) => box(B, frame(x, 0, z, 0), -r, r, y0, y1, -r, r, c);
const deck = (B, r, y, t = .7) => { const q = out(r); B.walls(q, y - t, y, SLAB, CONC); B.flat(q, y, [.48, .47, .44], CONC); B.flat(q, y - t, SLAB, CONC, -1); };
const glass = (B, r, y0, y1) => { const q = out(r); B.walls(q, y0, y0 + .5, METAL); B.walls(q, y0 + .5, y1, GL, GLASS, G); };
// hall under an arched roof; the arch runs from side to side (u), the ridge along v
function hall(B, P, y, h, rise, col, over = .05, ribs = 0) {
  const r = [P(0, 0), P(1, 0), P(1, 1), P(0, 1)], f = u => y + h + rise * Math.sin(Math.max(0, Math.min(1, u)) * Math.PI) ** .8, Q = (u, v) => P(mix(-over, 1 + over, u), mix(-over * .4, 1 + over * .4, v)); deck(B, r, y); glass(B, r, y, y + h); sheet(B, Q, u => f(u) + .1, 14, 1, col);
  for (const v of [0, 1]) for (let i = 0; i < 14; i++) { const a = P(i / 14, v), b = P((i + 1) / 14, v), n = P(.5, v), m = P(.5, .5), k = [n[0] - m[0], 0, n[1] - m[1]], l = Math.hypot(...k); B.quad([a[0], y + h, a[1]], [b[0], y + h, b[1]], [b[0], f((i + 1) / 14), b[1]], [a[0], f(i / 14), a[1]], k.map(q => q / l), GL, GLASS, G); }
  for (let j = 1; j < ribs; j++) { const v = j / ribs; for (let i = 0; i < 14; i++) { const a = Q(i / 14, v), b = Q((i + 1) / 14, v), c = Q(i / 14, v + .006), d = Q((i + 1) / 14, v + .006), F = u => f(u) + .24; B.quad([a[0], F(i / 14), a[1]], [b[0], F((i + 1) / 14), b[1]], [d[0], F((i + 1) / 14), d[1]], [c[0], F(i / 14), c[1]], [0, 1, 0], [.25, .26, .24]); } }
  for (let j = 0; j < 8; j++) for (const u of [.3, .7]) { const [x, z] = P(u, (j + .5) / 8); box(B, frame(x, 0, z, 0), -.6, .6, y + h - .1, y + h - .04, -.6, .6, WARM, GLOW); }
}
// covered footbridge from a to b
function tube(B, a, b, w, y, round = 1, h = 2.5) {
  const l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = [-(b[1] - a[1]) / l * w / 2, (b[0] - a[0]) / l * w / 2], P = (u, v) => [mix(a[0], b[0], v) + n[0] * (2 * u - 1), mix(a[1], b[1], v) + n[1] * (2 * u - 1)], r = [P(0, 0), P(1, 0), P(1, 1), P(0, 1)];
  deck(B, r, y, .8); glass(B, r, y, y + h); sheet(B, P, u => y + h + (round ? w * .26 * Math.sqrt(Math.max(0, 1 - (2 * u - 1) ** 2)) : .15), round ? 12 : 1, 1, round ? [.48, .49, .49] : ROOF); for (let j = 0; j < l / 9; j++) { const [x, z] = P(.5, (j + .5) / Math.ceil(l / 9)); box(B, frame(x, 0, z, 0), -.4, .4, y + h - .1, y + h - .04, -.4, .4, WARM, GLOW); }
}
const canopy = (B, q, y, g) => { const P = at(q), l = Math.hypot(q[2][0] - q[0][0], q[2][1] - q[0][1]), n = Math.max(1, Math.round(l / 9)); sheet(B, P, u => y + Math.abs(u - .5) * .5, 2, 1, [.56, .57, .55]); for (let i = 0; i < n; i++) { const [x, z] = P(.5, (i + .5) / n); post(B, x, z, g, y + .05); box(B, frame(x, 0, z, 0), -.12, .12, y - .22, y - .16, -1.1, 1.1, WARM, GLOW); } };
export const STATIONS = {
  stations(B, d, add) {
    const V = [], N = [], T = [], board = (f, w, h, v, s) => { for (const k of [0, Math.PI]) { const g = f.turn(k), p = [g(-w, v - h, .05), g(w, v - h, .05), g(w, v + h, .05), g(-w, v + h, .05)], n = g.n(0, 0, 1), q = [[0, 1 - (s + 1) / 4], [1, 1 - (s + 1) / 4], [1, 1 - s / 4], [0, 1 - s / 4]]; for (const i of [0, 1, 2, 0, 2, 3]) { V.push(...p[i]); N.push(...n); T.push(...q[i]); } } };
    for (const { s, y, r } of d.plat) { // platforms: concrete edge, paving, the yellow line half a metre from the edge, benches and name boards
      B.walls(r, y - 1.6, y, [.46, .45, .43], CONC); B.flat(r, y, [.50, .49, .47], CONC); const E = longest(r).filter(e => e.l > 14);
      for (const { a, b, l } of E) { const f = wallFrame(a, b, y), m = l / 2; box(B, f, -m, m, .002, .012, -.72, -.60, [.72, .50, .04]); box(B, f, -m, m, .002, .010, -.34, 0, [.66, .65, .62]); }
      const e = E[0]; if (!e) continue; let L = 0; const c = r.map((a, i) => [a, r[(i + 1) % r.length]]).filter(([a, b]) => Math.hypot(b[0] - a[0], b[1] - a[1]) > 14 && (b[1] - a[1]) * (e.b[1] - e.a[1]) > 0);
      for (const [a, b] of c) { const l = Math.hypot(b[0] - a[0], b[1] - a[1]), f = wallFrame(a, b, y); for (let u = -l / 2 + 9; u < l / 2 - 5; u += 22) { const w = -3.1; for (const k of [-.7, .7]) box(B, f, u + 5 + k - .05, u + 5 + k + .05, 0, .42, w - .2, w + .2, METAL); box(B, f, u + 3.9, u + 6.1, .42, .48, w - .24, w + .24, [.34, .22, .12]); if (L++ % 2 === 0) { for (const k of [-1.3, 1.3]) box(B, f, u + k - .05, u + k + .05, 0, 2.95, w - .05, w + .05, METAL); board(f.at(u, 0, w), 1.4, .35, 2.6, s); } } }
    }
    { // Savidor Center: three strips of vaults over the platforms, a footbridge right across, the northern entrance at the Arlozorov bridge
      const S = d.savidor, g = d.top[0], y = g + 4.9, X = S.strips.map(at);
      S.strips.forEach((q, k) => { const P = X[k], n = q[4]; sheet(B, P, (u, v) => y + 1.55 * Math.abs(Math.sin(v * n * Math.PI)) ** .75, 2, n * 8, ROOF); for (let i = 0; i <= n; i++) { const a = P(-.02, i / n), b = P(1.02, i / n), f = wallFrame(a, b, y), l = Math.hypot(b[0] - a[0], b[1] - a[1]) / 2; box(B, f, -l, l, -.55, .06, -.2, .2, BEAM); for (const u of [.34, .66]) { const [x, z] = P(u, i / n); post(B, x, z, g, y - .5, .2); } if (i < n) for (const u of [.3, .7]) { const [x, z] = P(u, (i + .5) / n); box(B, frame(x, 0, z, 0), -.5, .5, y + .5, y + .56, -.5, .5, WARM, GLOW); } } });
      for (let i = 0; i <= 10; i++) for (const [p, q] of [[0, 1], [1, 2]]) { const v = i / 10, a = X[p](1, Math.min(1, v * 1.0)), b = X[q](0, Math.min(1, v)), f = wallFrame(a, b, y), l = Math.hypot(b[0] - a[0], b[1] - a[1]) / 2; box(B, f, -l, l, -.45, -.1, -.14, .14, BEAM); }
      for (const q of S.thin) canopy(B, q, g + 4.2, g); const D = g + 7.35; for (const [a, b, w] of S.tubes) tube(B, a, b, w, w > 11 ? D + .3 : D, 1, w > 11 ? 3 : 2.5); for (const [x, h, z] of S.piers) post(B, x, z, h - .5, D - .8, .7, SLAB);
      const Y = d.lv[0] ?? D, [nw, sw, ne, se] = S.barrel; hall(B, at([sw, nw, se, ne]), Y, 3.4, 4.2, [.46, .48, .50], .02, 9); for (const r of S.flat) { deck(B, r, Y, .9); glass(B, r, Y, Y + 4.1); const q = out(r); B.walls(q, Y + 4.1, Y + 5, [.62, .62, .60]); B.flat(q, Y + 4.8, [.60, .60, .58]); }
      const P = at([sw, se, S.flat[0][0], S.flat[1][1]]); for (const u of [.06, .35, .65, .94]) for (const v of [.05, .35, .65, .95]) { const [x, z] = P(u, v); post(B, x, z, g - 1, Y - .8, .4, SLAB); }
    }
    { // HaShalom: two long halls on either side of the street bridge, and the covered bridge to the Azrieli mall
      const S = d.shalom, g = d.top[1], Y = d.lv[1] ?? g + 7; for (const [nw, ne, se, sw] of S.halls) { const P = at([sw, se, nw, ne]); hall(B, P, Y, 5, 1.7, ROOF, .03, 4); for (let j = 0; j < 9; j++) for (const u of [.32, .82]) { const [x, z] = P(u, (j + .5) / 9); post(B, x, z, g - 1, Y - .6, .38, SLAB); } for (let j = 0; j < 6; j++) for (const u of [.35, .8]) { const [x, z] = P(u, (j + .5) / 6); box(B, frame(x, 0, z, 0), -.15, .15, Y - .8, Y - .72, -1.4, 1.4, WARM, GLOW); } }
      const [a, b, w] = S.bridge; tube(B, a, b, w, Y + .4, 0, 3); post(B, mix(a[0], b[0], .52), mix(a[1], b[1], .52), g - 1, Y - .3, .7, SLAB);
    }
    { // HaHagana: a barrel of glass and steel beside the bridge
      const S = d.hagana, g = d.top[2], Y = d.lv[2] ?? g + 7, [nw, ne, se, sw] = S.hall, P = at([sw, se, nw, ne]); hall(B, P, Y, 4.2, 3.2, u => u > .42 && u < .62 ? [.40, .47, .52] : [.62, .61, .56], .02, 9); deck(B, S.side, Y); glass(B, S.side, Y, Y + 3.6); { const [a, b, c, e] = S.side; sheet(B, at([e, c, a, b]), (u, v) => Y + 3.8 + .7 * Math.abs(Math.sin(v * 2 * Math.PI)), 1, 12, [.64, .64, .61]); }
      for (const Q of [P, at([S.side[3], S.side[2], S.side[0], S.side[1]])]) for (const u of [.12, .5, .88]) for (const v of [.08, .36, .64, .92]) { const [x, z] = Q(u, v); post(B, x, z, g - 1, Y - .6, .32, SLAB); } for (const q of S.thin) canopy(B, q, g + 3.9, g);
    }
    { // University: a folded green roof over both platforms, light panels along its middle
      const S = d.university, g = d.top[3], P = at(S.roof), n = S.n, y = g + 5.6, f = (u, v) => { const t = 1 - Math.abs(((v * n) % 1) * 2 - 1); return y + t * (.9 + 1.9 * (1 - Math.abs(2 * u - 1))); }; sheet(B, P, f, 8, n * 2, u => Math.abs(2 * u - 1) < .26 ? [.60, .53, .42] : [.27, .43, .33], [.55, .57, .52]);
      for (let i = 0; i <= n; i++) for (const u of [.17, .83]) { const [x, z] = P(u, i / n); post(B, x, z, g - .2, y, .17); if (i < n) { const [p, q] = P(u, (i + .5) / n); box(B, frame(p, 0, q, 0), -.6, .6, y - .1, y - .04, -.15, .15, WARM, GLOW); } }
    }
    const c = document.createElement('canvas'); c.width = 1024; c.height = 1024; const x = c.getContext('2d'); NAMES.forEach(([he, en, ar], i) => { const Y = i * 256; x.fillStyle = '#123e86'; x.fillRect(0, Y, 1024, 256); x.fillStyle = '#fff'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.direction = 'rtl'; x.font = '700 92px Arial, sans-serif'; x.fillText(he, 512, Y + 66); x.font = '700 52px Arial, sans-serif'; x.fillText(ar, 512, Y + 146); x.direction = 'ltr'; x.fillText(en, 512, Y + 212); });
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(V, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(T, 2));
    const m = new THREE.MeshStandardNodeMaterial({ roughness: .5 }), k = texture(t, uv()).rgb; m.colorNode = k.mul(.85); m.emissiveNode = k.mul(U.night.mul(.7)); add(new THREE.Mesh(g, m));
  },
};
