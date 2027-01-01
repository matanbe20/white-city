// Effects added on top of the lit picture: soft sun shadows, still water that mirrors what stands by it, light shafts, motion blur, dust and falling leaves, colour grade.
// Each has a strength in FX; at 0 its shader branch is skipped. quality.js sets them by graphics level, the "Camera effects" switch turns off those a camera makes.
import * as THREE from 'three/webgpu'; import { Fn, If, Loop, Break, abs, add, attribute, cameraPosition, cameraViewMatrix, clamp, dot, exp, float, fract, getViewPosition, int, interleavedGradientNoise, ivec2, max, min, mix, normalView, PCFShadowFilter, normalize, positionGeometry, reference, reflect, renderGroup, rtt, screenCoordinate, screenUV, select, sin, cos, smoothstep, step, texture, textureLoad, uniform, uv, varying, vec2, vec3, vec4, vogelDiskSample } from 'three/tsl';
import { U } from './env.js';
export const FX = { soft: uniform(1), water: uniform(1), shafts: uniform(0), blur: uniform(0), grade: uniform(1), turn: uniform(0), seaY: uniform(0), sun: uniform(new THREE.Vector2()), aspect: uniform(1) };

// --- soft shadows: the sun is half a degree wide, so an edge blurs by about 1 m per 100 m between the roof that casts it and the street. Close contacts stay crisp
const SUN = .0065, FAR = 1.1, refs = new WeakMap(); // half the blur per metre of distance (a little more than the real .0047: haze widens the sun); widest blur in metres
const of = s => { let r = refs.get(s); if (!r) { const c = s.camera, g = (k, t, o) => reference(k, t, o).setGroup(renderGroup); refs.set(s, r = { size: g('mapSize', 'vec2', s), radius: g('radius', 'float', s), half: g('right', 'float', c), near: g('near', 'float', c), far: g('far', 'float', c), view: g('matrixWorldInverse', 'mat4', c) }); } return r; };
let layers = null; export const softLayers = csm => { layers = csm; }; // the two far shadow layers have texels of 1 to 4 m: wider than any soft edge, so they keep the plain filter
export const softShadow = Fn(({ depthTexture, shadowCoord, shadow }) => {
  if (layers?.lights.findIndex(l => l.shadow === shadow) > 1) return PCFShadowFilter({ depthTexture, shadowCoord, shadow });
  const { size, radius, half, near, far, view } = of(shadow), lit = (p, z) => texture(depthTexture, p).compare(z), c = shadowCoord.xyz.toVar(), deep = far.sub(near), perM = float(.5).div(half), texel = half.mul(2).div(size.x), phi = interleavedGradientNoise(screenCoordinate.xy).add(FX.turn).fract().mul(6.28318).toVar();
  const r = radius.mul(texel).toVar(), slope = vec2(0).toVar(), some = float(0).toVar(); // metres; some: share of the search that met a caster
  If(FX.soft.greaterThan(0), () => {
    const n = view.mul(vec4(vec4(normalView, 0).mul(cameraViewMatrix).xyz, 0)).xyz.toVar() /* normalWorld would be worked out inside the first layer's branch only */, nz = max(abs(n.z), .25); slope.assign(vec2(n.x, n.y.negate()).div(nz).negate().div(deep)); // depth of the surface's own plane per metre sideways in the map: a wide blur must not mistake a slanting surface for its own shade
    const sum = float(0).toVar(), k = float(0).toVar();
    for (let i = 0; i < 5; i++) { const o = vogelDiskSample(int(i), int(5), phi).mul(FAR * .8), z0 = c.z.add(dot(o, slope)), d = textureLoad(depthTexture, ivec2(c.xy.add(o.mul(perM)).mul(size))).r.sub(z0).mul(deep), b = step(1.2, d); sum.addAssign(b.mul(d)); k.addAssign(b); }
    If(k.greaterThan(0), () => { r.assign(max(r, min(sum.div(k).mul(SUN).mul(FX.soft), FAR))); some.assign(k.div(5)); }).Else(() => { slope.assign(vec2(0)); });
  });
  const wide = smoothstep(1.5, 4, r.div(texel)), bias = wide.mul(r).mul(.5).div(deep), tap = (i, n) => { const o = vogelDiskSample(int(i), int(n), phi).mul(r); return lit(c.xy.add(o.mul(perM)), c.z.add(dot(o, slope).mul(wide)).add(bias)); };
  const few = add(tap(0, 5), tap(1, 5), tap(2, 5), tap(3, 5), tap(4, 5)).div(5).toVar();
  If(wide.greaterThan(0).and(few.greaterThan(0).or(some.lessThan(1))), () => { /* deep in the shade there is no edge to draw */ const more = float(0).toVar(); for (let i = 0; i < 9; i++) more.addAssign(tap(i, 9)); few.assign(mix(few, more.div(9), wide)); });
  return few;
});

// --- still water: boats, quays, trees and bridges mirrored on the sea, the marinas and the Yarkon, by a short march through what is on screen
export function waterMirror(cam, depth, normalTex, color) {
  const P = uniform(cam.projectionMatrix), Pi = uniform(cam.projectionMatrixInverse), Vm = uniform(cam.matrixWorldInverse), W = uniform(cam.matrixWorld);
  return c => { If(FX.water.greaterThan(0), () => {
    const d0 = depth.sample(screenUV).r.toVar(); If(d0.greaterThan(0), () => {
      const p = getViewPosition(screenUV, d0, Pi).toVar(), D = p.z.negate(), w = W.mul(vec4(p, 1)).xyz, on = smoothstep(D.mul(.0006).add(.10), D.mul(.0003).add(.05), abs(w.y.sub(FX.seaY))).mul(smoothstep(420, 150, D)).toVar(); // further out the swell breaks every mirror image
      If(on.greaterThan(.02), () => {
        const up = normalize(Vm.mul(vec4(0, 1, 0, 0)).xyz), n = normalTex.sample(screenUV).rgb, v = normalize(p), nn = normalize(mix(up, n, smoothstep(.5, .9, dot(n, up)).mul(smoothstep(130, 8, D)).mul(.24))), r = reflect(v, nn).toVar(), ru = dot(r, up); r.assign(normalize(r.add(up.mul(max(float(.015).sub(ru), 0)))));
        const t = max(float(.3), D.mul(.006)).toVar(), pt = float(0).toVar(), hit = float(0).toVar(), toUV = q => { const k = P.mul(vec4(q, 1)), s = k.xy.div(k.w); return vec2(s.x.mul(.5).add(.5), s.y.mul(-.5).add(.5)); }, gap = q => getViewPosition(toUV(q), depth.sample(toUV(q)).r, Pi).z.sub(q.z);
        Loop({ start: int(0), end: int(26), type: 'int', condition: '<' }, () => { const q = p.add(r.mul(t)), s = toUV(q); If(q.z.greaterThan(-.3).or(s.y.lessThan(0)).or(s.x.lessThan(0)).or(s.x.greaterThan(1)).or(s.y.greaterThan(1)), () => { Break(); }); const g = gap(q); If(depth.sample(s).r.greaterThan(0).and(g.greaterThan(t.mul(.01).add(.02))).and(g.lessThan(t.mul(.5).add(.8))), () => { hit.assign(1); Break(); }); pt.assign(t); t.mulAssign(1.25); });
        If(hit.greaterThan(.5), () => {
          for (let i = 0; i < 5; i++) { const m = pt.add(t).mul(.5), b = gap(p.add(r.mul(m))).greaterThan(0); t.assign(select(b, m, t)); pt.assign(select(b, pt, m)); }
          const h = toUV(p.add(r.mul(t))).toVar(), e = smoothstep(0, .06, h.x).mul(smoothstep(1, .94, h.x)).mul(smoothstep(0, .08, h.y)), L = smoothstep(90, 6, D).mul(.014).add(.003), got = vec3(0).toVar(); // ripples draw a mirror image out up and down
          for (let i = -2; i <= 2; i++) got.addAssign(min(color.sample(h.add(vec2(0, L.mul(i / 2)))).level(0).rgb, vec3(3)).mul([.30, .22, .13][Math.abs(i)]));
          const F = float(1).sub(max(dot(v.negate(), nn), 0)).pow(5).mul(.95).add(.035); c.assign(mix(c, got.mul(vec3(.90, .96, .97)), min(F.mul(1.25), .85).mul(e).mul(on).mul(FX.water)));
        });
      });
    });
  }); };
}

// --- light shafts: what the sun's surroundings send past roofs and branches through the humid air. A small picture, drawn only while the sun is in or near the view
export function lightShafts(depth, color) {
  const N = 30, node = rtt(Fn(() => {
    const q = uv().toVar(), to = FX.sun.sub(q).mul(.9 / N), acc = vec3(0).toVar(), shut = float(0).toVar(), f = float(1).toVar(), j = interleavedGradientNoise(screenCoordinate.xy).toVar(); q.addAssign(to.mul(j));
    for (let i = 0; i < N; i++) { const s = q.sub(FX.sun).mul(vec2(FX.aspect, 1)), near = exp(dot(s, s).mul(-16)), open = step(depth.sample(q).r, 0); acc.addAssign(U.glow.mul(clamp(dot(color.sample(q).level(0).rgb, vec3(.33)).sub(.35), 0, 3)).mul(near).mul(open).mul(f)); shut.addAssign(open.oneMinus()); f.mulAssign(.965); q.addAssign(to); }
    return vec4(acc.div(N).mul(smoothstep(0, 4, shut)), 1); /* where nothing stands in the way there are no shafts, only glare, which bloom already draws */
  })(), null, null, { resolutionScale: .25, depthBuffer: false }); node.autoUpdate = false; return node;
}
export const shaftLight = (node, u) => { const o = 1 / 640, s = (x, y) => node.sample(u.add(vec2(x * o, y * o * 1.78))).rgb; return s(0, 0).mul(.28).add(s(1.6, .5).add(s(-1.6, -.5)).add(s(.5, -1.6)).add(s(-.5, 1.6)).mul(.18)); };

// --- motion blur: half the time between two frames, as a film camera; only when riding or flying, never while looking around
export const blurred = (color, vel, u) => Fn(() => {
  const c = color.sample(u).rgb.toVar(); If(FX.blur.greaterThan(.001), () => { const v = vel.sample(u).xy.mul(vec2(.5, -.5)).mul(FX.blur).toVar(), l = v.length(); v.mulAssign(min(float(.022).div(max(l, 1e-6)), 1)); If(l.greaterThan(.0008), () => { const j = interleavedGradientNoise(screenCoordinate.xy).sub(.5); for (let i = 1; i <= 4; i++) { c.addAssign(color.sample(u.add(v.mul(j.add(i).div(9)))).rgb); c.addAssign(color.sample(u.sub(v.mul(j.negate().add(i).div(9)))).rgb); } c.divAssign(9); }); }); return c;
})();

// --- grade: shade leans to the blue of the sky that lights it, highlights to the sun; corners a touch darker, as through a lens
export const graded = (c, u) => { const l = dot(c, vec3(.2126, .7152, .0722)), hi = smoothstep(.05, .75, l), lo = smoothstep(.22, .01, l), q = u.sub(.5), tone = mix(vec3(1), vec3(1.030, 1.004, .958), hi).mul(mix(vec3(1), vec3(.965, .995, 1.05), lo)); return mix(c, c.mul(mix(tone, vec3(1), U.night.mul(.6))).mul(float(1).sub(dot(q, q).mul(.24))), FX.grade); };

// --- dust in the sunlight, and leaves and petals that come down from the real trees nearby
const LEAF = { shade: 15, ficus: 15, euca: 16, olive: 7 }, NT = 30, MAX = NT * 16, fr = v => v - Math.floor(v); // how many a tree has on the way or on the ground
export class Air {
  constructor(scene, pools, height) {
    this.pools = pools; this.height = height; this.p = new THREE.Vector3(1e9, 0, 0); this.t = 0; this.on = true; let s = 5; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647, quad = n => { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute([0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); const A = new Float32Array(n * 4); for (let i = 0; i < A.length; i++) A[i] = rnd(); g.setAttribute('rnd', new THREE.InstancedBufferAttribute(A, 4)); g.instanceCount = n; return g; };
    const facing = m => { m.normalNode = normalize(cameraViewMatrix.mul(vec4(U.sun, 0)).xyz); m.roughness = 1; m.metalness = 0; m.specularIntensity = 0; }, add = (g, m, name) => { const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.receiveShadow = true; o.renderOrder = 4; o.visible = false; o.name = name; scene.add(o); return o; }, r = attribute('rnd', 'vec4'), q = positionGeometry;
    { // dust: a box of motes that goes along with the camera. Lit as the air is: bright against the sun, gone in the shade
      const g = quad(700), m = new THREE.MeshStandardNodeMaterial({ transparent: true, depthWrite: false }), B = vec3(13, 7, 13), w = vec3(sin(U.time.mul(r.w.mul(.3).add(.1)).add(r.x.mul(40))).mul(.5).add(U.time.mul(.16)), sin(U.time.mul(r.z.mul(.25).add(.1)).add(r.y.mul(40))).mul(.35), cos(U.time.mul(r.y.mul(.3).add(.1)).add(r.z.mul(40))).mul(.5)), a = fract(r.xyz.add(w.sub(cameraPosition).div(B))).sub(.5).mul(B), D = a.length(), v = cameraViewMatrix.mul(vec4(a.add(cameraPosition), 1)).xyz, size = max(r.w.mul(.0016).add(.0014), D.mul(.00055));
      const wp = cameraViewMatrix.transpose().mul(vec4(q.xy.mul(size), 0, 0)).xyz; m.positionNode = cameraPosition.add(a).add(wp); facing(m); m.colorNode = vec3(1, .93, .80); const ph = max(dot(normalize(a), U.sun), 0).pow(5); m.opacityNode = varying(smoothstep(.5, 1.4, D).mul(smoothstep(6.5, 3.5, D)).mul(ph.mul(.9).add(.05)).mul(float(.0026).div(size).min(1)).mul(U.night.oneMinus()).mul(U.rain.oneMinus()), 'dustA').mul(smoothstep(1, .3, varying(q.xy, 'dustQ').length())); this.dust = add(g, m, 'dust');
    }
    { // leaves: every tree lets one go now and then; it rocks down to the ground, lies there a moment and is gone
      const g = this.g = quad(MAX); this.a = new THREE.InstancedBufferAttribute(new Float32Array(MAX * 4), 4); this.b = new THREE.InstancedBufferAttribute(new Float32Array(MAX), 1); g.setAttribute('tree', this.a); g.setAttribute('kind', this.b); const m = new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide }), T = attribute('tree', 'vec4'), K = vec2(attribute('kind', 'float'), 0);
      // tree: where it lands, and how tall its tree is; kind.x: 0 a leaf, 1 a jacaranda petal, 2 one of a flame tree
      const per = r.w.mul(26).add(30), ph = fract(U.time.div(per).add(r.x.mul(7))).mul(per), y0 = T.w.mul(r.y.mul(.25).add(.40)), y = max(y0.sub(ph.mul(r.z.mul(.4).add(.8))), 0), air = smoothstep(0, .25, y), sw = ph.mul(r.z.mul(1.2).add(1.6)), rest = smoothstep(per, per.sub(1.5), ph), sz = select(K.x.greaterThan(.5), .026, .040).mul(r.w.mul(.5).add(.75)).mul(rest);
      const yaw = r.y.mul(6.28).add(sw.mul(.5).mul(air)), tilt = sin(sw.mul(1.3)).mul(.9).mul(air).add(.10), lx = q.x.mul(sz), lz = q.y.mul(sz).mul(.55); m.positionNode = T.xyz.add(vec3(sin(sw).mul(.22).mul(air).sub(y.mul(.10)), y, cos(sw.mul(.8)).mul(.16).mul(air))).add(vec3(lx.mul(cos(yaw)).sub(lz.mul(sin(yaw))), lx.mul(sin(tilt)), lx.mul(sin(yaw)).add(lz.mul(cos(yaw)))));
      m.roughness = .8; m.metalness = 0; m.normalNode = normalize(cameraViewMatrix.mul(vec4(0, 1, 0, 0)).xyz); m.maskNode = varying(q.xy, 'leafQ').length().lessThan(1); m.colorNode = varying(select(K.x.greaterThan(1.5), vec3(.42, .09, .03), select(K.x.greaterThan(.5), vec3(.30, .20, .46), mix(vec3(.11, .11, .035), vec3(.19, .105, .04), r.z))), 'leafC'); this.leaves = add(g, m, 'leaves');
    }
  }
  update(dt, cam, ground) {
    const low = cam.y - ground < 14; this.dust.visible = this.on && low && U.night.value < .9 && U.rain.value < .5; if (!this.on || !low) { this.leaves.visible = false; return; }
    this.t -= dt; if (this.t < 0 && (cam.distanceToSquared(this.p) > 9 || this.t < -2)) {
      this.t = .4; this.p.copy(cam); const N = []; for (const t of this.pools.T.values()) for (const k in LEAF) for (const c of t[k] || []) { if (Math.abs(c.x - cam.x) > 62 || Math.abs(c.z - cam.z) > 62) continue; for (let i = 0; i < c.n; i++) { const M = c.M, j = i * 16, x = M[j + 12], y = M[j + 13], z = M[j + 14], d = Math.hypot(x - cam.x, z - cam.z), H = Math.hypot(M[j + 4], M[j + 5], M[j + 6]); if (d < 30 && H > 2.5) N.push([d, x, y + .11 /* trunks stand 8 cm in the ground */, z, H, k, c.I[i * 4 + 1], c.I[i * 4 + 2]]); } }
      N.sort((a, b) => a[0] - b[0]); let n = 0; for (const [, x, y, z, H, k, ih2, sp] of N.slice(0, NT)) { const petal = sp === 3 && ih2 > .72 && U.bloom.value > .1 && U.hills.value < .1 ? ih2 > .87 ? 2 : 1 : 0, h0 = this.height(x, z); for (let i = 0; i < LEAF[k]; i++, n++) { const a = fr(x * 3.17 + i * .618) * 6.283, R = H * .44 * Math.sqrt(fr(z * 5.31 + i * .382)) + .3, lx = x + Math.cos(a) * R, lz = z + Math.sin(a) * R; this.a.array.set([lx, y + this.height(lx, lz) - h0, lz, H], n * 4); this.b.array[n] = petal; } }
      this.g.instanceCount = n; for (const a of [this.a, this.b]) { a.clearUpdateRanges(); if (n) { a.addUpdateRange(0, n * a.itemSize); a.needsUpdate = true; } } }
    this.leaves.visible = this.g.instanceCount > 0;
  }
}

// once a frame: where the sun stands on screen, how hazy the air is, and how much the camera's ride may blur
const S = new THREE.Vector3(), F = new THREE.Vector3(); let ride = 0;
export function updateEffects(app, dt, shafts) {
  const { cam, state } = app; FX.turn.value = (FX.turn.value + .61803399) % 1; FX.seaY.value = app.world.sea?.position.y ?? -1e4; FX.aspect.value = cam.aspect; const q = app.quality?.fx || {}, cin = app.camera !== false; FX.soft.value = q.soft || 0; FX.water.value = q.water && app.world.R.key === 'tlv' && cam.position.y < 300 ? 1 : 0; FX.grade.value = cin ? 1 : 0;
  const d = U.sun.value, alt = d.y; S.copy(d).multiplyScalar(1000).add(cam.position); cam.getWorldDirection(F); const front = F.dot(d); let k = 0; if (cin && q.shafts && front > .25 && alt > -.03) { S.project(cam); FX.sun.value.set(S.x * .5 + .5, .5 - S.y * .5); const out = Math.max(Math.abs(S.x), Math.abs(S.y)); k = THREE.MathUtils.smoothstep(1.7 - out, 0, .7) * THREE.MathUtils.smoothstep(alt, -.03, .05) * (.32 + .48 * (1 - THREE.MathUtils.smoothstep(alt, .15, .6))) * (state.weather === 'clear' ? 1 : .25); } FX.shafts.value = k; if (shafts) shafts.autoUpdate = k > 0;
  const on = cin && q.blur && (app.drive?.on || app.tour?.on || app.find?.path || app.world.trip); ride += ((on ? 1 : 0) - ride) * Math.min(1, dt * 5); if (!on && ride < .02) ride = 0; FX.blur.value = ride * .5 * Math.min(1, (1 / 60) / Math.max(dt, 1 / 240)); // the same blur at any frame rate
}
