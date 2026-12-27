// Light points seen from afar: street lamps (pipeline/maps.py) and car lights.
// Each set is one draw call; a point never gets smaller than about a pixel, it gets dimmer instead.
import * as THREE from 'three/webgpu'; import { Fn, attribute, varying, vec2, vec3, vec4, float, max, min, mix, smoothstep, hash, positionGeometry, cameraViewMatrix, modelWorldMatrix, cameraProjectionMatrix, cameraPosition, screenSize, instanceIndex, step, exp, uv, dot, normalize, select, cos, sin } from 'three/tsl'; import { U, BASE } from './env.js';
const glowMat = () => new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false });
const QUAD = [-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], IDX = [0, 1, 2, 0, 2, 3];
function points(scene, name, attr, R, power, near, place) { // place(): { at: world position, col, on }
  const n = attr[0][1].count, g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(QUAD, 3)); g.setIndex(IDX); for (const [k, a] of attr) g.setAttribute(k, a); g.instanceCount = n;
  const m = glowMat(), c = varying(vec3(0), 'ptC' + name);
  m.vertexNode = Fn(() => {
    const p = place(), v = cameraViewMatrix.mul(vec4(p.at, 1)), d = max(v.z.negate(), 1), px = d.mul(2).div(cameraProjectionMatrix.element(1).element(1).abs().mul(screenSize.y)), r = max(float(R), px.mul(1.15)); // metres
    c.assign(p.col.mul(min(float(R).div(r).pow(1.15).mul(2.6), 1).mul(smoothstep(near, near * 1.6 + 1, d)).mul(mix(1, .13, smoothstep(2000, 8000, d))).mul(power).mul(U.night)));
    return cameraProjectionMatrix.mul(v.add(vec4(positionGeometry.xy.mul(r), r.add(.6), 0)));
  })();
  m.colorNode = c.mul(smoothstep(1, .25, varying(positionGeometry.xy).length())); const x = new THREE.Mesh(g, m); x.frustumCulled = false; x.name = name; x.matrixAutoUpdate = false; scene.add(x); return x;
}
export async function lampPoints(scene, dir = '') {
  const a = new Int16Array(await fetch(BASE + 'tiles/' + dir + 'lamps.bin').then(r => r.arrayBuffer())), p = new Float32Array(a.length); for (let i = 0; i < a.length; i++) p[i] = a[i] / 2;
  points(scene, 'lampPoints', [['lp', new THREE.InstancedBufferAttribute(p, 3)]], .55, 2.8, 260, () => ({ at: modelWorldMatrix.mul(vec4(attribute('lp', 'vec3'), 1)).xyz, col: mix(vec3(1, .68, .38), vec3(1, .88, .74), step(.35, hash(instanceIndex))) }));
}
// Head- and tail-lights of moving cars: glints for the distance and the pool of light on the road ahead
export class CarLights {
  constructor(scene, cap) {
    this.a = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4); this.b = new THREE.InstancedBufferAttribute(new Float32Array(cap * 2), 2); const at = [['cp', this.a], ['cl', this.b]], P = attribute('cp', 'vec4'), L = attribute('cl', 'vec2'), dir = vec3(cos(P.w), 0, sin(P.w)), end = s => () => { const at = P.xyz.add(dir.mul(L.x.mul(s))).add(vec3(0, .75, 0)), f = dot(normalize(cameraPosition.sub(at)), dir).mul(s); return { at, col: (s > 0 ? vec3(1, .93, .82) : vec3(1, .05, .03)).mul(smoothstep(.05, .6, f)) }; };
    const pool = new THREE.InstancedBufferGeometry(); pool.setAttribute('position', new THREE.Float32BufferAttribute(QUAD, 3)); pool.setIndex(IDX); for (const [k, v] of at) pool.setAttribute(k, v); const m = glowMat(), q = varying(positionGeometry.xy); m.side = THREE.DoubleSide; m.polygonOffset = true; m.polygonOffsetFactor = 4; m.polygonOffsetUnits = 4;
    m.vertexNode = Fn(() => { const s = positionGeometry.x.mul(13).add(9.5), o = positionGeometry.y.mul(4.2), at = P.xyz.add(dir.mul(s.add(L.x))).add(vec3(P.w.sin().negate(), 0, P.w.cos()).mul(o)).add(vec3(0, float(.09).add(L.y.mul(s.add(L.x))), 0)); return cameraProjectionMatrix.mul(cameraViewMatrix.mul(vec4(at, 1))); })();
    const s = q.x.mul(.5).add(.5).mul(26).sub(3.5), o = q.y.mul(4.2), w = max(s.mul(.13).add(.55), .4), beam = c => exp(o.sub(c).div(w).pow(2).negate()), k = beam(.62).add(beam(-.62)).mul(smoothstep(0, 2.2, s)).mul(exp(max(s, 0).mul(-.13))).mul(smoothstep(22, 13, s)).mul(smoothstep(1, .7, q.y.abs()));
    m.colorNode = vec3(1, .88, .70).mul(k).mul(U.night).mul(.17); const x = new THREE.Mesh(pool, m); x.frustumCulled = false; x.matrixAutoUpdate = false; x.name = 'headlight pools'; scene.add(x);
    this.M = [points(scene, 'headPoints', at, .22, 4.5, 60, end(1)), points(scene, 'tailPoints', at, .2, 2.6, 60, end(-1)), x]; this.set(0);
  }
  set(n) { for (const m of this.M) { m.geometry.instanceCount = n; m.visible = n > 0 && U.night.value > .05; } }
}
