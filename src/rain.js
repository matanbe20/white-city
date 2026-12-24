// Falling rain: streaks in a box that follows the camera, wrapped in the vertex shader so nothing is uploaded per frame
import * as THREE from 'three/webgpu'; import { attribute, cameraPosition, vec2, vec3, float, mix, mod, normalize, cross, varying, smoothstep, step, abs, max } from 'three/tsl';
import { U } from './env.js'; import { lampLight } from './sky_occ.js';
export function rain(scene) {
  const N = 14000, B = vec3(44, 26, 44), A = new Float32Array(N * 4); let s = 11; for (let i = 0; i < N * 4; i++) A[i] = (s = (s * 16807) % 2147483647) / 2147483647;
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('rnd', new THREE.InstancedBufferAttribute(A, 4)); g.instanceCount = N;
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide }), r = attribute('rnd', 'vec4'), q = attribute('position', 'vec3'), sp = r.w.mul(3).add(8), fall = normalize(vec3(.13, -1, .06));
  const at = mod(r.xyz.mul(B).add(fall.mul(sp).mul(U.time)).sub(cameraPosition), B).sub(B.mul(.5)), D = at.length(), side = normalize(cross(fall, at)), w = max(float(.003), D.mul(.0008)), on = step(r.w.mul(.98), U.rain);
  m.positionNode = cameraPosition.add(at).add(side.mul(q.x).mul(w)).sub(fall.mul(q.y).mul(sp.mul(.055))).mul(on);
  const y = varying(q.y, 'rainY'), x = varying(q.x, 'rainX'), a = varying(smoothstep(1.2, 3, D).mul(smoothstep(22, 12, D)).mul(on), 'rainA');
  m.colorNode = U.horizon.mul(1.25).add(vec3(1, .70, .42).mul(lampLight(vec2(0))).mul(U.night).mul(.9)); m.opacityNode = a.mul(y.mul(y.oneMinus()).mul(4)).mul(abs(x).oneMinus()).mul(mix(.62, .42, U.night)); m.fog = false;
  const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.renderOrder = 5; o.visible = false; o.name = 'rain'; scene.add(o); return { update() { o.visible = U.rain.value > .01; } };
}
