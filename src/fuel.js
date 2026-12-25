// Filling stations: canopies on their real outlines (pipeline/fuel.py), with pumps, a price sign at the street and light from below at night. The brands are invented.
import * as THREE from 'three/webgpu'; import { texture, uv } from 'three/tsl'; import { U } from './env.js';
import { GLOW, CONC, PLAIN, box, frame, longest, wallFrame } from './build.js';
const BRAND = [['נתיב', 'NATIV', '#f2b705', '#1c2430', [.78, .47, .015]], ['גלאור', 'GALOR', '#1550a8', '#ffffff', [.012, .085, .36]], ['תמר', 'TAMAR', '#e2571c', '#ffffff', [.66, .115, .02]], ['אלה', 'ELLA', '#1d7a4a', '#ffffff', [.02, .17, .065]]];
// one picture for all: per brand a board for the canopy (512 x 128) and the sign with the prices (256 x 512)
function boards() {
  const c = document.createElement('canvas'); c.width = 1024; c.height = 1024; const x = c.getContext('2d'); x.textAlign = 'center'; x.textBaseline = 'middle';
  BRAND.forEach(([he, en, bg, fg], i) => {
    let X = i % 2 * 512, Y = (i >> 1) * 128; x.fillStyle = bg; x.fillRect(X, Y, 512, 128); x.fillStyle = fg; x.font = '800 78px Arial, sans-serif'; x.direction = 'rtl'; x.fillText(he, X + 365, Y + 66); x.direction = 'ltr'; x.font = '700 62px Arial, sans-serif'; x.fillText(en, X + 145, Y + 68);
    X = i * 256; Y = 256; x.fillStyle = bg; x.fillRect(X, Y, 256, 512); x.fillStyle = fg; x.font = '800 84px Arial, sans-serif'; x.direction = 'rtl'; x.fillText(he, X + 128, Y + 62); x.direction = 'ltr'; x.font = '700 38px Arial, sans-serif'; x.fillText(en, X + 128, Y + 124);
    [['95', '7.' + (24 + i * 3)], ['98', '8.' + (61 + i * 4)], ['סולר', '7.' + (88 - i * 2)]].forEach(([k, v], j) => { const y = Y + 160 + j * 114; x.fillStyle = '#0b0c0e'; x.fillRect(X + 14, y, 228, 98); x.fillStyle = '#f4f4f0'; x.font = `700 ${j === 2 ? 34 : 44}px Arial, sans-serif`; x.fillText(k, X + 58, y + 51); x.fillStyle = '#ffb03a'; x.font = '700 62px "Courier New", monospace'; x.fillText(v, X + 168, y + 52); });
  });
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
export const FUEL = {
  fuel(B, d, add) {
    const P = [], N = [], Q = [], WHITE = [.78, .78, .76], METAL = [.42, .43, .44], DARK = [.05, .05, .055], board = (f, u0, u1, v0, v1, w, [a, b, c, e]) => { const n = f.n(0, 0, 1), p = [f(u0, v0, w), f(u1, v0, w), f(u1, v1, w), f(u0, v1, w)], q = [[a, b], [c, b], [c, e], [a, e]]; for (const i of [0, 1, 2, 0, 2, 3]) { P.push(...p[i]); N.push(...n); Q.push(q[i][0], 1 - q[i][1]); } };
    for (const s of d.at) {
      const col = BRAND[s.b][4], lo = s.g + 4.75, hi = lo + .95, top = hi - .22;
      B.walls(s.r, lo, hi, col); B.walls(s.r, lo - .06, lo + .16, WHITE); B.flat(s.r, top, [.56, .55, .52], PLAIN); B.flat(s.r, lo, [.74, .74, .72], PLAIN, -1); B.walls([...s.r].reverse(), top, hi, WHITE);
      for (const { a, b, l } of longest(s.r).slice(0, 2)) if (l > 6) { const f = wallFrame(a, b, lo), w = Math.min(l * .5, 4.2) / 2; board(f, -w, w, .47 - w / 4, .47 + w / 4, .03, [s.b % 2 * .5, (s.b >> 1) * .125 + .125, s.b % 2 * .5 + .5, (s.b >> 1) * .125]); }
      s.p.forEach(([x, y, z, a], i) => {
        const f = frame(x, y, z, a), H = lo - y; box(B, f, -2.5, 2.5, 0, .17, -.55, .55, [.55, .54, .50], CONC); box(B, f, -.14, .14, .17, H, -.14, .14, WHITE); box(B, f, -.19, .19, .17, .95, -.19, .19, col);
        for (const k of [-1, 1]) {
          const u = k * 1.35; box(B, f, u - .42, u + .42, .17, 1.55, -.27, .27, [.70, .70, .69]); box(B, f, u - .45, u + .45, 1.55, 1.98, -.30, .30, col); box(B, f, u - .42, u + .42, .17, .36, -.28, .28, DARK);
          for (const w of [-1, 1]) { box(B, f, u - .24, u + .24, 1.18, 1.46, w * .275 - .01, w * .275 + .01, DARK); box(B, f, u - .15, u + .15, 1.26, 1.40, w * .29 - .004, w * .29 + .004, [.95, .62, .22], GLOW); for (const h of [-.28, 0, .28]) { box(B, f, u + h - .035, u + h + .035, .82, 1.08, w * .31 - .04, w * .31 + .04, h ? [.02, .02, .02] : [.05, .30, .10]); box(B, f, u + h * 1.05 - .012, u + h * 1.05 + .012, .42, .84, w * .33 - .012, w * .33 + .012, [.02, .02, .02]); } }
          box(B, f, k * 2.36 - .05, k * 2.36 + .05, .17, 1.0, -.42, -.34, METAL); box(B, f, k * 2.36 - .05, k * 2.36 + .05, .17, 1.0, .34, .42, METAL); box(B, f, k * 2.36 - .05, k * 2.36 + .05, .92, 1.0, -.42, .42, METAL);
        }
        for (const u of [-1.9, 1.9]) for (const w of [-1.7, 1.7]) box(B, f, u - .42, u + .42, H - .05, H - .02, w - .42, w + .42, [2.4, 2.3, 2.1], GLOW); // lights under the roof
      });
      if (s.s) { const [x, y, z, a] = s.s, f = frame(x, y, z, a + Math.PI / 2); box(B, f, -.75, .75, 0, .25, -.3, .3, [.5, .49, .46], CONC); box(B, f, -.62, -.5, .25, 1.75, -.06, .06, METAL); box(B, f, .5, .62, .25, 1.75, -.06, .06, METAL); box(B, f, -.92, .92, 1.7, 5.3, -.13, .13, WHITE); const q = [s.b * .25, .75, s.b * .25 + .25, .25]; board(f, -.87, .87, 1.76, 5.24, .14, q); board(f.turn(Math.PI), -.87, .87, 1.76, 5.24, .14, q); }
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(Q, 2));
    const m = new THREE.MeshStandardNodeMaterial({ roughness: .5 }), t = texture(boards(), uv()).rgb; m.colorNode = t.mul(.8); m.emissiveNode = t.mul(U.night.mul(.55).add(.02)); const o = new THREE.Mesh(g, m); o.receiveShadow = true; add(o);
  },
};
