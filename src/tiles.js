import { BASE } from './env.js'; import * as THREE from 'three/webgpu';
const K = 32767 / 64, SZ = 512;
// both detail levels share one index buffer (full, then reduced) and are chosen by draw range, so disposing the geometry frees everything
const both = (G, x, y) => { const a = new Uint32Array(x), b = new Uint32Array(y), I = new Uint32Array(a.length + b.length); I.set(a); I.set(b, a.length); G.setIndex(new THREE.BufferAttribute(I, 1)); G.setDrawRange(0, a.length); return [a.length, b.length]; };
export class Tiles {
  constructor(scene, mats, opt) { Object.assign(this, { scene, mats, opt }); this.T = new Map(); this.q = []; this.busy = 0; this.done = 0; this.W = Array.from({ length: 4 }, () => { const w = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' }); w.onmessage = e => this.recv(e.data); return w; }); this.cb = new Map(); this.n = 0; this.up = []; this.bytes = 0; this.hooks = []; this.wait = new Map(); }
  /** the tiles of a city: { dir, T } */
  static async list(dir) { const T = new Map(); for (const t of (await (await fetch(BASE + 'tiles/' + dir + 'manifest.json')).json()).tiles) T.set(t.k.join('_'), { ...t, key: t.k.join('_'), cx: (t.k[0] + .5) * SZ, cz: -(t.k[1] + .5) * SZ, st: 0, lod: -1, seen: 0 }); return T; }
  use(T, dir) { for (const t of this.T.values()) if (t.st === 2) this.drop(t); else t.st = 0; this.up.length = 0; this.wait.clear(); this.T = T; this.dir = dir; }
  recv({ id, h, out, err }) { const t = this.cb.get(id); this.cb.delete(id); this.busy--; if (this.T.get(t.key) !== t) return; /* of a city left behind */ if (err) { console.error(err); t.st = 0; t.fail = (t.fail || 0) + 1; return; } this.up.push([t, h, out]); }
  update(cam, frame) {
    const R = this.opt.radius; let near = [];
    for (const t of this.T.values()) { t.d = Math.hypot(Math.max(0, Math.abs(cam.x - t.cx) - 256), Math.max(0, Math.abs(cam.z - t.cz) - 256), Math.max(0, cam.y - t.top) * .7); if (t.d < R && t.st === 0 && !(t.fail > 2)) near.push(t); if (t.d < R * 1.15) t.seen = frame; }
    near.sort((a, b) => a.d - b.d); while (this.busy < 8 && near.length) { const t = near.shift(); t.st = 1; const id = ++this.n; this.cb.set(id, t); this.busy++; this.W[id % 4].postMessage({ id, url: `${BASE}tiles/${this.dir}${t.key}.bin` }); }
    for (let i = 0; i < this.opt.uploads && this.up.length; i++) this.build(...this.up.shift());
    for (const t of this.T.values()) if (t.st === 2) { if (t.d > R * 1.25) this.drop(t); else { const L = t.d > this.opt.lod1 * (t.lod === 1 ? .92 : 1) ? 1 : 0; if (L !== t.lod) this.setLod(t, L); t.g.traverse(o => { if (o.userData.far) o.visible = t.d < o.userData.far * this.opt.detail && t.d >= (o.userData.near || 0) * this.opt.detail && !(o.userData.pool && !this.night); }); } }
  }
  get pending() { let n = this.up.length + this.busy; return n; }
  setLod(t, L) { t.lod = L; for (const [m, a, b] of t.sw) m.geometry.setDrawRange(L ? a : 0, L ? b : a); }
  build(t, h, o) {
    const g = new THREE.Group(); t.g = g; t.st = 2; t.h = h; t.sw = []; t.geo = []; t.bytes = Object.values(o).reduce((a, b) => a + b.byteLength, 0); this.bytes += t.bytes;
    if (o.bpos) {
      const G = new THREE.BufferGeometry(); const p4 = new THREE.BufferAttribute(new Int16Array(o.bpos), 4, true); G.setAttribute('position', p4); G.setAttribute('p4', p4); const nn = new THREE.BufferAttribute(new Int8Array(o.bnor), 4, true); G.setAttribute('normal', nn); G.setAttribute('n4', nn); G.setAttribute('fuv', new THREE.BufferAttribute(new Uint16Array(o.buv), 4, true));
      const [a, b] = both(G, o.bi0, o.bi1);
      G.boundingBox = new THREE.Box3(new THREE.Vector3(-400 / K, -262 / K, -400 / K), new THREE.Vector3(400 / K, (h.top - 256) / K, 400 / K)); G.boundingSphere = G.boundingBox.getBoundingSphere(new THREE.Sphere());
      const m = new THREE.Mesh(G, this.mats.facade); m.scale.setScalar(K); m.position.set(h.c[0], 256, h.c[1]); m.castShadow = m.receiveShadow = true; m.name = 'b'; g.add(m); t.sw.push([m, a, b]); t.geo.push(G); t.bm = m;
    }
    if (o.gpos) {
      const G = new THREE.BufferGeometry(); const p4 = new THREE.BufferAttribute(new Int16Array(o.gpos), 4, true); G.setAttribute('position', p4); G.setAttribute('p4', p4); const [a, b] = both(G, o.gi0, o.gi1);
      const Y = 32767 / 128, gb = h.gb || 0; G.boundingBox = new THREE.Box3(new THREE.Vector3(-256 / K, (h.lo - gb) / Y, -256 / K), new THREE.Vector3(256 / K, (h.hi - gb) / Y, 256 / K)); G.boundingSphere = G.boundingBox.getBoundingSphere(new THREE.Sphere());
      const m = new THREE.Mesh(G, this.mats.ground); m.scale.set(K, Y, K); m.position.set(h.c[0], gb, h.c[1]); m.receiveShadow = true; m.name = 'g'; g.add(m); t.sw.push([m, a, b]); t.geo.push(G); t.gm = m;
    }
    t.dem = new Float32Array(o.dem); t.fin = null; if (o.fin) { const F = new Float32Array(o.fin); t.fin = new Map(); for (let k = 0; k < F.length; k += 82) t.fin.set(F[k], F.subarray(k + 1, k + 82)); } // walls: heights every metre
    for (const f of this.hooks) f(t, h, o, g);
    const late = this.wait.get(t.key); if (late) { this.wait.delete(t.key); for (const w of late) if (this.T.get(w.by)?.dem) w.f(); }
    g.updateMatrixWorld(true); g.traverse(m => { m.matrixAutoUpdate = false; }); t.lod = -1; this.scene.add(g); this.done++;
  }
  known(x, z) { return !!this.T.get(Math.floor(x / SZ) + '_' + Math.floor(-z / SZ))?.dem; }
  // runs f now, or as soon as the ground at x, z is loaded; forgotten when tile `by` goes first
  whenKnown(x, z, by, f) { if (this.known(x, z)) return f(); const k = Math.floor(x / SZ) + '_' + Math.floor(-z / SZ); (this.wait.get(k) || this.wait.set(k, []).get(k)).push({ by, f }); }
  at(x, z) { const t = this.T.get(Math.floor(x / SZ) + '_' + Math.floor(-z / SZ)); return !!t?.dem && !!t.gm; }
  height(x, z) { const t = this.T.get(Math.floor(x / SZ) + '_' + Math.floor(-z / SZ)); if (!t?.dem) return (!t || this.dir) && this.land ? this.land(x, z) : 14; const u = (x - t.cx + 256) / 8, v = (z - t.cz + 256) / 8, i = Math.min(63, Math.max(0, u | 0)), j = Math.min(63, Math.max(0, v | 0)), a = u - i, b = v - j, D = t.dem, k = j * 65 + i, f = t.fin?.get(j * 64 + i); if (f) { const p = Math.min(1, Math.max(0, a)) * 8, q = Math.min(1, Math.max(0, b)) * 8, m = Math.min(7, p | 0), n = Math.min(7, q | 0), c = n * 9 + m, s = p - m, r = q - n; return (f[c] * (1 - s) + f[c + 1] * s) * (1 - r) + (f[c + 9] * (1 - s) + f[c + 10] * s) * r; } return (D[k] * (1 - a) + D[k + 1] * a) * (1 - b) + (D[k + 65] * (1 - a) + D[k + 66] * a) * b; }
  drop(t) { this.scene.remove(t.g); t.g.traverse(m => { if (m.isInstancedMesh) m.dispose(); else if (m.isMesh) m.dispatchEvent({ type: 'dispose' }); }); /* the renderer drops its per-mesh records only on this event */ t.dem = null; for (const [k, L] of this.wait) { const l = L.filter(w => w.by !== t.key); if (l.length) this.wait.set(k, l); else this.wait.delete(k); } for (const G of t.geo) G.dispose(); t.onDrop?.(); t.onDrop = null; this.bytes -= t.bytes; t.g = t.h = t.bm = t.gm = null; t.sw = t.geo = []; t.st = 0; t.lod = -1; this.done--; }
}
