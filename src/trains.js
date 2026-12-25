// Trains along the Ayalon and trams of the light rail on their mapped tracks (tiles/rails.json, pipeline/traffic.py). The timetable is not the real one.
import * as THREE from 'three/webgpu'; import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'; import { attribute, varying, vec3, select, normalWorld, vec2 } from 'three/tsl'; import { BASE, U } from './env.js'; import { upload } from './pools.js'; import { lampLight } from './sky_occ.js';
// kinds: 0 white 1 colour of the line 2 glass, lit at night 3 dark underside 4 head lamp 5 grey roof
const part = (w, h, d, x, y, z, k) => { const g = new THREE.BoxGeometry(w, h, d).translate(x, y, z).toNonIndexed(); g.deleteAttribute('uv'); g.setAttribute('kind', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count).fill(k), 1)); return g; };
const nose = (len, W, H, y0, k, cut) => { const s = new THREE.Shape([[-len / 2, y0], [len / 2, y0], [len / 2, y0 + H * .42], [len / 2 - cut, H], [-len / 2, H]].map(p => new THREE.Vector2(...p))), g = new THREE.ExtrudeGeometry(s, { depth: W, bevelEnabled: false }).translate(0, 0, -W / 2); g.deleteAttribute('uv'); g.setAttribute('kind', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count).fill(k), 1)); return g; };
const wheels = (L, W) => [-L * .34, L * .34].map(x => part(3.4, .75, W * .8, x, .45, 0, 3)), done = P => { const g = mergeGeometries(P); g.computeBoundingSphere(); return g; };
const coach = () => { const L = 26.2, W = 2.84, P = [part(L, 3.55, W, 0, 2.55, 0, 0), part(L, .22, W * .86, 0, 4.42, 0, 5), part(L - .5, .55, W * .9, 0, .75, 0, 3), ...wheels(L, W), part(L + .02, .34, W + .03, 0, 1.15, 0, 1), part(.9, 2.6, W * .6, L / 2 + .35, 2.2, 0, 3)]; for (const y of [1.78, 3.42]) for (let i = 0; i < 8; i++) P.push(part(1.9, .74, W + .04, -8.75 + i * 2.5, y, 0, 2)); for (const x of [-11.2, 11.2]) P.push(part(1.5, 2.1, W + .05, x, 1.95, 0, 1)); return done(P); }; // two decks
const loco = () => { const L = 19, W = 2.95, P = [nose(L, W, 4.25, .95, 1, 1.5), part(L - 1, .5, W * .9, 0, .75, 0, 3), ...wheels(L, W), part(L - 3, .25, W * .7, -1, 4.36, 0, 5), part(L - 5, .5, W + .03, -1.6, 2.0, 0, 0), part(.9, .8, W * .8, L / 2 - .82, 3.3, 0, 2)]; for (const z of [-.95, .95]) P.push(part(.08, .26, .34, L / 2 + .02, 1.55, z, 4)); return done(P); };
const tram = () => { const L = 32.6, W = 2.65, P = [part(L - 3.2, 2.95, W, 0, 1.95, 0, 0), part(L - 4, .25, W * .8, 0, 3.5, 0, 5), part(L - 1, .35, W * .85, 0, .32, 0, 3)]; for (const s of [1, -1]) { const g = nose(1.7, W, 3.35, .45, 1, .9).translate(L / 2 - .85, 0, 0); if (s < 0) g.rotateY(Math.PI); P.push(g); for (const z of [-.9, .9]) P.push(part(.06, .2, .3, s * (L / 2 + .02), .85, z, 4)); } for (let i = 0; i < 9; i++) P.push(part(2.5, 1.25, W + .04, -12 + i * 3, 2.3, 0, 2)); P.push(part(L - 3, .3, W + .03, 0, 3.15, 0, 1), part(L - 3, .3, W + .03, 0, .75, 0, 1)); return done(P); };
function paint(line) {
  const m = new THREE.MeshStandardNodeMaterial(), k = varying(attribute('kind', 'float'), 'tk'), is = v => k.sub(v).abs().lessThan(.5); m.colorNode = select(is(0), vec3(.66, .67, .68), select(is(1), vec3(...line), select(is(2), vec3(.02, .025, .03), select(is(3), vec3(.03), select(is(4), vec3(.7), vec3(.36, .37, .38)))))); m.roughnessNode = select(is(2), .08, .4); m.metalness = 0;
  m.emissiveNode = select(is(2), vec3(1, .90, .72).mul(U.night).mul(1.1), select(is(4), vec3(1, .95, .85).mul(U.night.mul(9).add(1.5)), m.colorNode.mul(normalWorld.y.mul(.42).add(.58)).mul(vec3(1, .75, .51).mul(lampLight(vec2(0))).mul(.5).add(.012)).mul(U.night))); return m;
}
export class Trains {
  constructor(scene) {
    this.W = []; const blue = paint([.035, .10, .30]), red = paint([.50, .028, .03]), mesh = (g, m, n, name) => { const x = new THREE.InstancedMesh(g, m, n); x.count = 0; x.frustumCulled = false; x.castShadow = x.receiveShadow = true; x.name = name; scene.add(x); return x; }; this.M = [mesh(loco(), blue, 48, 'loco'), mesh(coach(), blue, 260, 'coach'), mesh(tram(), red, 120, 'tram')];
    fetch(BASE + 'tiles/rails.json').then(r => r.json()).then(L => { this.W = L.map((w, i) => { const D = [0]; for (let k = 1; k < w.p.length; k++) D.push(D[k - 1] + Math.hypot(w.p[k][0] - w.p[k - 1][0], w.p[k][1] - w.p[k - 1][1])); return { ...w, D, L: D[D.length - 1], i }; }); }).catch(() => { }); this.t = 600;
  }
  at(w, d) { const D = w.D; let a = 0, b = D.length - 1; while (b - a > 1) { const m = (a + b) >> 1; D[m] <= d ? a = m : b = m; } const p = w.p[a], q = w.p[b], t = (d - D[a]) / (D[b] - D[a] || 1); return [p[0] + (q[0] - p[0]) * t, p[2] + (q[2] - p[2]) * t, p[1] + (q[1] - p[1]) * t]; }
  update(dt, cam) {
    this.t += dt; const n = [0, 0, 0], h = U.hour.value, off = h > .5 && h < 5; for (const w of this.W) {
      const v = w.t ? 11 : 27, gap = w.t ? 1500 : 5200, back = w.i % 2, first = (this.t * v + w.i * 1777) % gap, cars = w.t ? [[2, 16.6, 33.2]] : [[0, 9.5, 19], ...Array.from({ length: 6 }, (_, k) => [1, 19.8 + 13.4 + k * 26.9, 26.2])]; if (off) continue;
      for (let s = first; s < w.L + 260; s += gap) for (const [k, o, len] of cars) {
        const d = s - o, a = d - len * .36, b = d + len * .36; if (d - len / 2 < 0 || d + len / 2 > w.L) continue; const A = this.at(w, back ? w.L - a : a), B = this.at(w, back ? w.L - b : b), x = (A[0] + B[0]) / 2, y = (A[1] + B[1]) / 2, z = (A[2] + B[2]) / 2; if (Math.hypot(x - cam.x, z - cam.z) > 3200) continue; const M = this.M[k]; if (n[k] >= M.instanceMatrix.count) continue;
        const dx = B[0] - A[0], dy = B[1] - A[1], dz = B[2] - A[2], l = Math.hypot(dx, dy, dz) || 1, q = Math.hypot(dx, dz) || 1, X = [dx / l, dy / l, dz / l], Z = [-dz / q, 0, dx / q], Y = [Z[1] * X[2] - Z[2] * X[1], Z[2] * X[0] - Z[0] * X[2], Z[0] * X[1] - Z[1] * X[0]]; M.instanceMatrix.array.set([...X, 0, ...Y, 0, ...Z, 0, x, y, z, 1], n[k]++ * 16);
      }
    }
    this.M.forEach((m, k) => { m.count = n[k]; m.visible = n[k] > 0; upload(n[k], m.instanceMatrix); });
  }
}
