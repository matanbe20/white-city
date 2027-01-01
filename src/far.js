// Always-resident distance layer: every building of the region as a simple block, and the regional ground map.
import { picture } from './picture.js'; import * as THREE from 'three/webgpu'; import { Fn, attribute, varying, vec2, vec3, float, mix, step, smoothstep, clamp, max, min, floor, fract, select, texture, positionWorld, positionGeometry, normalGeometry, fwidth, hash, property, positionLocal, textureLoad, ivec2, int } from 'three/tsl'; import { U, BASE } from './env.js'; import { breathe } from './start.js'; import { pulse, sparkle } from './pattern.js'; import { lampLight } from './sky_occ.js'; import { land } from './country.js';
export class Far {
  constructor(scene, tiles, facade, dir = '', country = null) { this.dir = dir; this.country = country;
    // one texel per 512 m tile: 255 while the detailed tile is on screen, so shaders can hide the matching piece of the merged far meshes
    this.flag = new THREE.DataTexture(new Uint8Array(64 * 64), 64, 64, THREE.RedFormat); this.flag.minFilter = this.flag.magFilter = THREE.NearestFilter; this.flag.needsUpdate = true; this.flags = new Map();
    this.facade = facade; const id = attribute('tid', 'vec4').mul(255).round(); facade.positionNode = select(textureLoad(this.flag, ivec2(int(id.x), int(id.y))).r.greaterThan(.5), vec3(0), facade.shown);
    this.scene = scene; this.tiles = tiles; this.done = 0; this.total = 1; this.big = /[?&]far1\b/.test(location.search) ? 1 : 2; }
  async init() {
    const [j, hb, lb, far] = await Promise.all([fetch(BASE + 'tiles/' + this.dir + 'ctx.json').then(r => r.json()), gun('tiles/' + this.dir + 'ctx_h.bin'), gun('tiles/' + this.dir + 'ctx_l.bin'), fetch(BASE + 'tiles/' + this.dir + 'far.json').then(r => r.json())]); const t = await picture(BASE + 'tiles/' + this.dir + 'ctx.webp'); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 8;
    this.box = j; const G = varying(positionGeometry), m = new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide }), c = texture(t, G.xz.sub(vec2(j.x0, j.z0)).div(vec2(j.w, j.h))); const q = this.country, C = q ? mix(land(q.t, q.j, G.add(vec3(q.off.x, 0, q.off.z))), c.rgb, smoothstep(150, 2600, min(min(G.x.sub(j.x0), float(j.x0 + j.w).sub(G.x)), min(G.z.sub(j.z0), float(j.z0 + j.h).sub(G.z))))) : c.rgb; /* the edge of a city's map melts into the country */ m.colorNode = C; m.maskNode = c.a.greaterThan(.5).and(textureLoad(this.flag, ivec2(int(floor(G.x.div(512)).add(32)), int(floor(G.z.negate().div(512)).add(32)))).r.lessThan(.5)); m.roughness = .95; m.emissiveNode = c.rgb.mul(vec3(1, .75, .51)).mul(lampLight(vec2(0)).mul(.9).add(.012)).mul(U.night); await this.ground(j, new Int16Array(hb), new Uint8Array(lb), m); this.load(far.n);
  }
  async ground(j, H, L, mat) {
    const S = j.step, K = 16, G = new Map(), at = (i, k) => H[Math.min(j.gh - 1, k) * j.gw + Math.min(j.gw - 1, i)] / 50 - .35; // 512 m pieces, drawn in 4 km blocks
    const ox = Math.floor(j.x0 / 512) * 512, oz = Math.floor(j.z0 / 512) * 512; for (let px = ox; px < j.x0 + j.w; px += 512, await breathe()) for (let pz = oz; pz < j.z0 + j.h; pz += 512) {
      let land = 0; const P = [], I = []; for (let k = 0; k <= K; k++) for (let i = 0; i <= K; i++) { const x = px + i * S, z = pz + k * S, u = Math.max(0, Math.min(j.gw - 1.001, (x - j.x0) / S)), v = Math.max(0, Math.min(j.gh - 1.001, (z - j.z0) / S)), a = u | 0, b = v | 0, f = u - a, g = v - b; land |= L[b * j.gw + a]; P.push(x, (at(a, b) * (1 - f) + at(a + 1, b) * f) * (1 - g) + (at(a, b + 1) * (1 - f) + at(a + 1, b + 1) * f) * g, z); if (i < K && k < K && x >= j.x0 - 1 && z >= j.z0 - 1 && x + S <= j.x0 + j.w && z + S <= j.z0 + j.h) { const q = k * (K + 1) + i; I.push(q, q + K + 1, q + 1, q + 1, q + K + 1, q + K + 2); } }
      if (!land || !I.length) continue; const id = 'b' + Math.floor(px / 2048 / this.big) + '_' + Math.floor(pz / 2048 / this.big); if (!G.has(id)) G.set(id, { P: [], I: [] }); const q = G.get(id), n = q.P.length / 3; for (const v of P) q.P.push(v); for (const v of I) q.I.push(v + n); }
    for (const [id, q] of G) { await breathe(); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(q.P, 3)); g.setIndex(q.I); g.computeVertexNormals(); g.computeBoundingSphere(); const x = new THREE.Mesh(g, mat); x.receiveShadow = true; x.name = 'fg'; x.matrixAutoUpdate = false; this.scene.add(x); x.updateMatrixWorld(true); }
  }
  load(n) { this.total = n; let next = 0; const W = Array.from({ length: 3 }, () => { const w = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' }), go = () => next < n ? w.postMessage({ id: next, url: BASE + 'tiles/' + this.dir + 'far/' + next++ + '.bin', bundle: 1 }) : w.terminate(); w.onmessage = ({ data }) => { if (data.err) console.error(data.err); else for (const { h, out } of data.list) this.build(h, out); if (this.done + 1 === n) this.merge().then(() => { this.done = n; }); else this.done++; go(); }; go(); return w; }); }
  build(h, o) { (this.cells ||= []).push({ h, o }); }
  // cells share meshes of 2 km: the cost of a frame is mostly the number of objects, not their triangles
  async merge() { const own = this.cells, B = this.big; this.cells = null; await this.join(own, 1024 * B, 64, 32 / B, this.facade, 'fm'); }
  async join(cells, S, from, to, mat, name) { // from/to: position steps per metre before and after
    const G = new Map(), K = 32767 / to, f = to / from; for (const c of cells) { const k = Math.floor(c.h.c[0] / S) + '_' + Math.floor(c.h.c[1] / S); (G.get(k) || G.set(k, []).get(k)).push(c); }
    for (const [k, L] of G) { await breathe();
      const [i, j] = k.split('_').map(Number), cx = (i + .5) * S, cz = (j + .5) * S; let nv = 0, ni = 0; for (const { o } of L) { nv += o.bpos.byteLength / 8; ni += o.bi0.byteLength / 4; }
      const own = name === 'fm', P = new Int16Array(nv * 4), N = new Int8Array(nv * 4), T = new Uint16Array(nv * 4), I = new Uint32Array(ni), D = own && new Uint8Array(nv * 4), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; let a = 0, b = 0;
      for (const { h, o } of L) {
        const p = new Int16Array(o.bpos), q = new Uint32Array(o.bi0), d = [(h.c[0] - cx) * to, 0, (h.c[1] - cz) * to], n = p.length / 4;
        for (let s = 0; s < p.length; s += 4) { const e = a * 4 + s; for (let c = 0; c < 3; c++) { const v = Math.round(p[s + c] * f + d[c]); if (v > 32767 || v < -32767) throw new Error('far merge out of range'); P[e + c] = v; if (v < lo[c]) lo[c] = v; if (v > hi[c]) hi[c] = v; } P[e + 3] = p[s + 3]; if (own) { D[e] = h.i + 32; D[e + 1] = h.j + 32; } }
        N.set(new Int8Array(o.bnor), a * 4); T.set(new Uint16Array(o.buv), a * 4); for (let s = 0; s < q.length; s++) I[b + s] = q[s] + a; a += n; b += q.length;
      }
      const g = new THREE.BufferGeometry(), p = new THREE.BufferAttribute(P, 4, true); g.setAttribute('position', p); g.setAttribute('p4', p); const nn = new THREE.BufferAttribute(N, 4, true); g.setAttribute('normal', nn); g.setAttribute('n4', nn); g.setAttribute('fuv', new THREE.BufferAttribute(T, 4, true)); if (own) g.setAttribute('tid', new THREE.BufferAttribute(D, 4, true)); g.setIndex(new THREE.BufferAttribute(I, 1));
      g.boundingBox = new THREE.Box3(new THREE.Vector3(...lo).divideScalar(32767), new THREE.Vector3(...hi).divideScalar(32767)); g.boundingSphere = g.boundingBox.getBoundingSphere(new THREE.Sphere());
      const m = new THREE.Mesh(g, mat); m.scale.setScalar(K); m.position.set(cx, 256, cz); m.updateMatrix(); m.matrixAutoUpdate = false; m.castShadow = own; m.receiveShadow = true; m.name = name; this.scene.add(m); m.updateMatrixWorld(true);
    }
  }
  update() { const d = this.flag.image.data; let ch = false; for (const t of this.tiles.T.values()) { const v = t.st === 2 ? 255 : 0, i = this.flags.get(t.key) ?? this.slot(t.key); if (d[i] !== v) { d[i] = v; ch = true; } } if (ch) this.flag.needsUpdate = true; }
  /** another city's tiles are on screen now: this one shows all of its simple blocks */
  idle() { this.flag.image.data.fill(0); this.flag.needsUpdate = true; }
  slot(key) { const [i, j] = key.split('_').map(Number), s = (j + 32) * 64 + i + 32; if (i < -32 || i > 31 || j < -32 || j > 31) throw new Error('tile outside flag map ' + key); this.flags.set(key, s); return s; }
}
const gun = async u => { const ab = await fetch(BASE + u).then(r => r.arrayBuffer()), m = new Uint8Array(ab, 0, 2); return m[0] === 0x1f && m[1] === 0x8b ? new Response(new Blob([ab]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : ab; };
