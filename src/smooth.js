// Work saved per frame without a change in the picture: far shadow layers are kept while they still fit, and things too small or too near to matter there stay out of the farthest one.
import * as THREE from 'three/webgpu';
/** layer for things that never get far enough from the viewer to be seen in the farthest shadow layer, which starts 700 m away */
export const NEAR = 3; export const nearOnly = o => { o.layers.set(NEAR); return o; };
// per shadow layer: how far (m) the view may drift before it is redrawn, and after how many frames it is redrawn anyway, for what moves. Each layer reaches further than the view it serves: 25 m the third, 325 m the fourth
const DRIFT = [0, 0, 8, 90], AGE = [1, 1, 3, 8];
// Ambient occlusion turns its samples a little every frame and lets the anti-aliasing average them. It reads its place in that cycle from a counter that also counts shadow renders: give it one of its own
export function evenAO(g) { let n = 0; const f = g.updateBefore; g.updateBefore = function (frame) { return f.call(this, Object.create(frame, { frameId: { value: n++ } })); }; }
export function lazyShadows(csm, sun, app) {
  const at = [], dir = new THREE.Vector3(), was = new THREE.Vector3(), d = new THREE.Vector3(), before = csm.updateBefore, S = app.shadows = { on: true, frame: 0, drawn: [0, 0, 0, 0] }; let done = -1;
  csm.updateBefore = function (frame) {
    const r = before.call(this, frame); if (done === S.frame) return r; done = S.frame; /* called once per pass, decided once per frame */ dir.subVectors(sun.target.position, sun.position).normalize(); const turned = dir.distanceToSquared(was) > 1e-12; was.copy(dir); let spare = true; // one layer a frame for age alone
    this.lights.forEach((l, i) => {
      const s = l.shadow, a = at[i] ||= { p: new THREE.Vector3(), n: 1e9, w: 0, m: 0 }, W = s.camera.right - s.camera.left; if (i === 3) s.camera.layers.mask = 1 | 1 << 30; // without NEAR; bit 30 keeps three.js from copying the view's layers
      d.subVectors(l.position, a.p); d.addScaledVector(dir, -d.dot(dir)); a.n++; let go = !S.on || S.jump || !app.ready || i < 2 || turned || W !== a.w || s.mapSize.x !== a.m || d.length() > DRIFT[i]; if (!go && spare && a.n >= AGE[i]) { go = true; spare = false; }
      s.autoUpdate = false; if (go) { s.needsUpdate = true; a.p.copy(l.position); a.n = 0; a.w = W; a.m = s.mapSize.x; S.drawn[i]++; }
    }); S.jump = false; return r;
  };
}
