// Global instance pools. Static things (trees, lamps, tanks, parked cars...) live in 64 m cells; whenever the camera has moved
// or turned enough, visible cells are copied into one buffer per level of detail, a few kinds a frame so that no frame gets long. Draw calls and memory stay constant.
import * as THREE from 'three/webgpu'; import { nearOnly } from './smooth.js';
const C = 64, D = new THREE.Object3D(), F = new THREE.Vector3(); D.rotation.order = 'YXZ';
// Send only the instances in use, only when they change. Never mark these buffers DynamicDrawUsage: three.js then uploads
// them whole in every pass of every frame (it was 21 MB per frame and over half the frame time).
export const upload = (n, ...A) => { for (const a of A) { a.clearUpdateRanges(); if (n) { a.addUpdateRange(0, n * a.itemSize); a.needsUpdate = true; } } };
export class Pools {
  constructor(scene, tiles) { this.scene = scene; this.P = new Map(); this.T = new Map(); this.dirty = true; this.O = new Map(); this.detail = 1; tiles.hooks.push(t => { const d = t.onDrop; t.onDrop = () => { d?.(); this.T.delete(t.key); this.dirty = true; }; }); }
  def(name, lods) { const near = lods[lods.length - 1].far <= 560; this.P.set(name, lods.map(l => { const o = { ...l, near: near || l.far <= 560, n: 0, cap: 0 }; this.grow(o, l.cap || 1200); return o; })); }
  grow(o, cap) { const old = o.mesh, g = new THREE.BufferGeometry(); for (const k in o.geo.attributes) g.setAttribute(k, o.geo.attributes[k].clone()); if (o.geo.index) g.setIndex(o.geo.index.clone()); o.cap = cap; o.dat = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4); g.setAttribute('idat', o.dat); const m = o.mesh = new THREE.InstancedMesh(g, o.mat, cap); m.frustumCulled = false; m.castShadow = !!o.shadow; m.receiveShadow = true; m.count = 0; m.name = o.name || 'pool'; if (o.near) nearOnly(m); this.scene.add(m); if (old) { this.scene.remove(old); old.geometry.dispose(); old.dispose(); } }
  // list rows: x y z ry sx sy sz a b c d (world space; a..d are stable per-instance values for the shader)
  add(key, name, L) {
    if (!L.length) return; const cells = new Map(); for (const q of L) { const k = Math.floor(q[0] / C) + '_' + Math.floor(q[2] / C); (cells.get(k) || cells.set(k, []).get(k)).push(q); }
    const out = []; for (const [k, A] of cells) { const [i, j] = k.split('_').map(Number), M = new Float32Array(A.length * 16), I = new Float32Array(A.length * 4); let y = 0; A.forEach((q, n) => { D.position.set(q[0], q[1], q[2]); D.rotation.set(q[11] || 0, q[3], 0); D.scale.set(q[4], q[5], q[6]); D.updateMatrix(); D.matrix.toArray(M, n * 16); I.set([q[7] || 0, q[8] || 0, q[9] || 0, q[10] || 0], n * 4); y += q[1]; }); out.push({ x: (i + .5) * C, z: (j + .5) * C, y: y / A.length, n: A.length, M, I }); }
    if (!this.T.has(key)) this.T.set(key, {}); (this.T.get(key)[name] ||= []).push(...out); this.dirty = true;
  }
  // ms: how long this may take. Kinds are brought up to date in turn, the longest out of date first; one whose margin is used up does not wait
  update(cam, ms = 1e9) {
    cam.getWorldDirection(F); const cp = cam.position, half = Math.atan(Math.tan(cam.fov * Math.PI / 360) * Math.hypot(1, cam.aspect)) + .16, due = []; if (this.dirty) { this.dirty = false; for (const o of this.O.values()) o.dirty = true; }
    for (const name of this.P.keys()) { let o = this.O.get(name); if (!o) this.O.set(name, o = { p: new THREE.Vector3(1e9, 0, 0), f: new THREE.Vector3(), dirty: true, half: 0 }); const q = cp.distanceToSquared(o.p), a = F.dot(o.f), w = Math.max(q / 256, (1 - a) / .0098); /* 1 at 16 m or 8 degrees: the margin is 9 */ if (o.dirty || w > .1 || half > o.half) due.push([half > o.half ? 9 : w + (o.dirty ? .2 : 0), name, o]); }
    if (!due.length) return; due.sort((a, b) => b[0] - a[0]); const t0 = performance.now(); let done = 0;
    for (const [w, name, st] of due) { if (w < 1 && done && performance.now() - t0 > ms) break; done++; st.p.copy(cp); st.f.copy(F); st.half = half; st.dirty = false; const L = this.P.get(name);
      const pick = L.map(() => []), far = L[L.length - 1].far * this.detail; for (const o of L) o.n = 0;
      for (const t of this.T.values()) for (const c of t[name] || []) { const dx = c.x - cp.x, dy = c.y - cp.y, dz = c.z - cp.z, d = Math.hypot(dx, dy, dz), e = Math.max(0, d - 45); if (e > far) continue; if (d > 130 && Math.acos((dx * F.x + dy * F.y + dz * F.z) / d) - Math.asin(50 / d) > half) continue; let k = 0; while (k < L.length - 1 && e > L[k].far) k++; pick[k].push(c); L[k].n += c.n; }
      L.forEach((o, k) => { if (o.n > o.cap) this.grow(o, Math.ceil(o.n * 1.4)); let n = 0; const M = o.mesh.instanceMatrix, a = M.array, b = o.dat.array; for (const c of pick[k]) { a.set(c.M, n * 16); b.set(c.I, n * 4); n += c.n; } o.mesh.count = n; o.mesh.visible = n > 0; upload(n, M, o.dat); });
    }
  }
}
