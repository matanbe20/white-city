// A start that never freezes the page: materials compile in the background, and the scene reaches the graphics card in portions, what is in view first.
import * as THREE from 'three/webgpu';
const drawable = o => o.isMesh || o.isPoints || o.isLine || o.isSprite, SEEN = new WeakSet();
const waiting = []; let live = false, slice = 0;
const next = () => { slice = performance.now(); waiting.shift()?.(); if (waiting.length) turn(); };
const turn = () => { let done = false; const go = () => { if (!done) { done = true; next(); } }; requestAnimationFrame(() => setTimeout(go)); setTimeout(go, 250); /* a page in the background draws nothing */ };
/** from now on the city is on screen: one piece of work for every picture drawn, or the browser does several in a row and the picture stands still */
export const paced = () => { live = true; };
/** lets the page draw and answer between two pieces of work */
export const breathe = () => live ? performance.now() - slice < 3 ? Promise.resolve() : new Promise(r => { waiting.push(r); if (waiting.length === 1) turn(); }) : globalThis.scheduler?.yield ? scheduler.yield() : new Promise(r => setTimeout(r));
/** f for everything in a list, with a breath before every n-th */
export const each = async (L, n, f) => { for (let i = 0; i < L.length; i++) { if (i % n === 0) await breathe(); f(L[i], i); } };
export class Start {
  constructor(renderer, scene) {
    this.r = renderer; this.scene = scene; this.Q = []; this.seen = new WeakSet(); this.kinds = new Set(); this.behind = true; this.pending = 0; this.made = 0; this.fed = 0; this.all = 0; this.busy = false; this.background = true;
    // three.js throws a shader away when the last object using it leaves the view, and builds it again (20 ms for the house fronts) when one comes back: over the sea and back again it stuttered. Keep those of the city
    const N = renderer._nodes, kept = new WeakSet(); this.kept = 0; if (N?.getForRender) { const make = N.getForRender; N.getForRender = (o, ...a) => { const q = make.call(N, o, ...a); if (q && o.scene === scene && !kept.has(q) && this.kept < 1500) { kept.add(q); q.usedTimes++; this.kept++; } return q; }; }
    const P = renderer._pipelines; if (!P?.getForRender || !P.isReady) return; const get = P.getForRender; // three.js skips objects whose pipeline is not ready, but only compileAsync() asks for background compiling: ask for it always
    P.getForRender = (o, list = null) => { if (list || !this.background) return get.call(P, o, list); const L = [], p = get.call(P, o, L); if (p && o.scene === scene && !kept.has(p) && this.kept < 1500) { kept.add(p); this.kept++; for (const q of [p, p.vertexProgram, p.fragmentProgram]) if (q) q.usedTimes++; } for (const q of L) { this.pending++; p.usedTimes++; /* kept until compiled: WebGL2 would wait for ever for a program thrown away half way */ q.finally(() => { this.pending--; this.made++; if (--p.usedTimes === 0) P._releasePipeline?.(p); }); } return p; };
  }
  now(f) { const b = this.background; this.background = false; try { return f(); } finally { this.background = b; } } // for pictures drawn once, which must not miss anything
  async swallowed() { const q = this.r.backend.device?.queue; if (q) await q.onSubmittedWorkDone(); else await breathe(); }
  async texture(t) { this.r.initTexture(t); await this.swallowed(); await breathe(); }
  hold(root = this.scene) { root.traverse(o => { if (!drawable(o) || this.seen.has(o)) return; this.seen.add(o); this.Q.push([o, o.layers.mask]); o.layers.mask = 0; this.all++; }); }
  weigh(o) { let n = 0; const g = o.geometry; if (g && !SEEN.has(g)) { for (const k in g.attributes) n += (g.attributes[k].array || g.attributes[k].data?.array)?.byteLength || 0; n += g.index?.array.byteLength || 0; } if (o.instanceMatrix) n += o.instanceMatrix.array.byteLength; return n; }
  // objects that need a pipeline of their own: another material, another set of attributes or another part in shadows
  kind(o) { const g = o.geometry; return [].concat(o.material).map(m => m.uuid).join() + (g ? Object.keys(g.attributes).join() + !!g.index : '') + !!o.isInstancedMesh + !!o.instanceColor + o.castShadow + o.receiveShadow; }
  // lets the next portion in, one new kind at a time; returns how many still have to come before the city can be shown: everything in view, and one of every kind
  feed(cam, bytes) {
    if (!this.Q.length) return 0; const F = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse), cam.coordinateSystem, cam.reversedDepth), S = new THREE.Sphere(), first = new Set(); let must = 0;
    for (const q of this.Q) { const o = q[0]; let d = 0, v = true; if (o.isInstancedMesh || o.geometry?.isInstancedBufferGeometry) v = (o.isInstancedMesh ? o.count : o.geometry.instanceCount) > 0; else if (o.geometry) { if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere(); S.copy(o.geometry.boundingSphere).applyMatrix4(o.matrixWorld); d = Math.max(0, S.center.distanceTo(cam.position) - S.radius); if (o.frustumCulled) v = F.intersectsSphere(S); } for (let p = o; v && p; p = p.parent) v = p.visible; q[3] ||= this.kind(o); q[2] = d + (v ? 0 : 1e6); }
    this.Q.sort((a, b) => a[2] - b[2]); for (const q of this.Q) { if (q[2] >= 1e6 && !this.kinds.has(q[3]) && !first.has(q[3])) { first.add(q[3]); q[2] -= 5e5; } if (q[2] < 1e6) must++; } this.Q.sort((a, b) => a[2] - b[2]);
    const out = this.fresh = []; let n = 0;
    while (this.Q.length) {
      const [o, mask, , kind] = this.Q[0], fresh = !this.kinds.has(kind), w = this.weigh(o); if (out.length && (fresh || n + w > bytes)) break; if (fresh && this.pending > 24) break; this.Q.shift(); this.fed++; if (must) must--; n += w; o.layers.mask = mask; if (o.geometry) SEEN.add(o.geometry); this.kinds.add(kind); if (fresh) this.last = o.name || o.parent?.name || o.type;
      // drawn once whether or not it is in view, or meant to be seen now: only behind the loading screen
      const g = o.geometry, was = { o, culled: o.frustumCulled, up: [], count: null, inst: null }; o.frustumCulled = false; if (this.behind) { for (let p = o; p; p = p.parent) if (!p.visible) { was.up.push(p); p.visible = true; } if (o.isInstancedMesh && !o.count) { was.count = 0; o.count = 1; } if (g?.isInstancedBufferGeometry && !g.instanceCount) { was.inst = 0; g.instanceCount = 1; } } out.push(was); if (fresh) break;
    }
    return must;
  }
  progress() { const S = new Set(this.kinds); for (const q of this.Q) S.add(q[3] ||= this.kind(q[0])); return [this.kinds.size, S.size, this.last || '']; } // surfaces prepared, surfaces in all, the newest one's name
  settle() { for (const w of this.fresh || []) { w.o.frustumCulled = w.culled; for (const p of w.up) p.visible = false; if (w.count === 0) w.o.count = 0; if (w.inst === 0) w.o.geometry.instanceCount = 0; } this.fresh = null; }
}
