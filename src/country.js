// The country between and around the cities, for the view from the air (pipeline/country.py): real terrain with the colours of a cloudless Sentinel-2 pass, and the lights of its towns at night.
// Everything here is measured from Tel Aviv's zero; the group is moved when the world changes its origin.
import * as THREE from 'three/webgpu'; import { texture, varying, positionGeometry, vec2, vec3, vec4, float, step, max, fract, floor, sin, dot, mix, smoothstep, fwidth, mx_noise_float, uniform } from 'three/tsl';
import { BASE, U } from './env.js'; import { picture } from './picture.js'; import { gunzip } from './textures.js';
/** the satellite's colours, less blue: its haze is not ours */
export const land = (t, j, P) => texture(t, P.xz.sub(vec2(j.x0, j.z0)).div(vec2(j.w, j.h))).rgb.mul(vec3(1.02, 1.03, .84));
export class Country {
  constructor(scene) { this.g = new THREE.Group(); this.g.name = 'country'; this.g.matrixAutoUpdate = false; scene.add(this.g); this.hole = [0, 1].map(() => uniform(new THREE.Vector4(0, 0, -1, -1))); } // hole: x0, z0, x1, z1 of a city that brings its own ground
  async load() {
    const [j, hb, t, l] = await Promise.all([fetch(BASE + 'tiles/country.json').then(r => r.json()), gunzip(BASE + 'tiles/country_h.bin'), picture(BASE + 'tiles/country.webp'), picture(BASE + 'tiles/country_l.webp')]); this.t = t; this.j = j; const H = this.H = new Int16Array(hb);
    t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; l.colorSpace = THREE.NoColorSpace; const m = new THREE.MeshStandardNodeMaterial(), P = varying(positionGeometry, 'cP'), uv = P.xz.sub(vec2(j.x0, j.z0)).div(vec2(j.w, j.h)); let out = float(1); for (const h of this.hole) out = out.mul(float(1).sub(step(h.x, P.x).mul(step(P.x, h.z)).mul(step(h.y, P.z)).mul(step(P.z, h.w))));
    const px = max(fwidth(P.x), fwidth(P.z)), n = mx_noise_float(P.xz.mul(.021)).mul(smoothstep(60, 12, px)).add(mx_noise_float(P.xz.mul(.11)).mul(smoothstep(12, 3, px))), c = floor(P.xz.div(70)), k = fract(sin(dot(c, vec2(12.9898, 78.233))).mul(43758.5453)), town = texture(l, uv).r, f = fract(P.xz.div(70)).sub(.5).length();
    m.maskNode = out.greaterThan(.5); m.colorNode = land(t, j, P).mul(n.mul(.13).add(1)); m.roughness = .95; const dots = step(.35, k).mul(smoothstep(.16, .05, f)).mul(9), glow = mix(float(.42), dots.mul(.5).add(.1), smoothstep(45, 14, px)); m.emissiveNode = mix(vec3(1, .62, .30), vec3(1, .84, .66), k.mul(smoothstep(45, 14, px))).mul(town.mul(town)).mul(glow).mul(U.night).mul(.55);
    const N = 25, S = j.step, at = (i, k) => H[Math.min(j.gh - 1, Math.max(0, k)) * j.gw + Math.min(j.gw - 1, Math.max(0, i))] / 10; // pieces of 5 km
    for (let q = 0; q < j.gh - 1; q += N) for (let p = 0; p < j.gw - 1; p += N) {
      const P = [], Q = [], I = [], w = Math.min(N, j.gw - 1 - p), h = Math.min(N, j.gh - 1 - q); let top = -1e9; for (let b = 0; b <= h; b++) for (let a = 0; a <= w; a++) { const i = p + a, k = q + b, y = at(i, k), nx = at(i - 1, k) - at(i + 1, k), nz = at(i, k - 1) - at(i, k + 1), L = Math.hypot(nx, 2 * S, nz); if (y > top) top = y; P.push(j.x0 + i * S, y, j.z0 + k * S); Q.push(nx / L, 2 * S / L, nz / L); }
      for (let b = 0; b < h; b++) for (let a = 0; a < w; a++) { const e = b * (w + 1) + a, d = [e, e + 1, e + w + 1, e + w + 2]; if (d.every(v => P[v * 3 + 1] < -20 && P[v * 3 + 1] > -30)) continue; /* the open sea */ I.push(d[0], d[2], d[1], d[1], d[2], d[3]); } if (!I.length) continue;
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(Q, 3)); g.setIndex(I); g.computeBoundingSphere(); const x = new THREE.Mesh(g, m); x.name = 'country'; x.matrixAutoUpdate = false; this.g.add(x); }
    this.g.updateMatrixWorld(true); return this;
  }
  /** height of the land at x, z, all measured from Tel Aviv's zero */
  height(x, z) { const j = this.j; if (!j) return 0; const u = Math.min(j.gw - 1.001, Math.max(0, (x - j.x0) / j.step)), v = Math.min(j.gh - 1.001, Math.max(0, (z - j.z0) / j.step)), i = u | 0, k = v | 0, a = u - i, b = v - k, H = this.H, o = k * j.gw + i; return ((H[o] * (1 - a) + H[o + 1] * a) * (1 - b) + (H[o + j.gw] * (1 - a) + H[o + j.gw + 1] * a) * b) / 10; }
}
