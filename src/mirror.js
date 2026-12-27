// What coated glass sees: the graded sky, or the real building the reflected ray runs into (8 m height and tone map, pipeline/maps.py)
import { picture } from './picture.js'; import * as THREE from 'three/webgpu'; import { BASE, U } from './env.js';
import { Fn, Loop, If, Break, textureLoad, pmremTexture, ivec2, vec2, vec3, float, int, floor, fract, mix, step, smoothstep, max, abs, dot, exp, select, sin, clamp } from 'three/tsl';
let map; const envs = [], maps = []; let now = null; export const setMirrorSky = t => { now = t; for (const e of envs) e.value = t; };
export async function loadMirror(dir = '') { const map = await picture(BASE + 'tiles/' + dir + 'mirror.png'); map.colorSpace = THREE.NoColorSpace; map.flipY = false; map.generateMipmaps = false; map.minFilter = map.magFilter = THREE.NearestFilter; map.needsUpdate = true; return map; }
export function useMirror(m) { map = m; for (const n of maps) n.value = m; }
const rnd = p => fract(sin(dot(p, vec2(12.9898, 78.233))).mul(43758.5453));
// P: point on the glass, N: outward normal of the wall, R: reflected direction, px: size of a pixel on the glass in metres
export const mirrored = (P, N, R, px) => {
  const at = q => { const n = textureLoad(map, ivec2(clamp(q.sub(U.frame.xy).div(8), vec2(0), U.frame.zw.div(8).sub(1)))); maps.push(n); return n; }, hOf = s => s.r.mul(s.r).mul(510);
  return Fn(() => {
    const O = P.add(N.mul(9)).toVar(), t = float(6).toVar(), prev = float(0).toVar(), hit = float(0).toVar(), free = float(0).toVar(); // free: the ray has left the building it starts on (upper floors stand behind a wider base)
    Loop({ start: int(0), end: int(20), type: 'int', condition: '<' }, () => { const q = O.add(R.mul(t)); If(q.y.greaterThan(500).and(R.y.greaterThan(0)), () => { Break(); }); If(q.y.lessThan(hOf(at(q.xz))), () => { If(free.greaterThan(.5), () => { hit.assign(1); Break(); }); }).Else(() => { free.assign(1); }); prev.assign(t); t.mulAssign(1.27); });
    // sky: undo the greying used for diffuse light, melt into the haze at the horizon
    const env = pmremTexture(now, vec3(R.x, max(R.y, .012), R.z), float(.03)); envs.push(env); /* one node per use: a shared one keeps the first caller's direction */ const s = env.rgb, l = dot(s, vec3(.2126, .7152, .0722)), sky = mix(max(mix(vec3(l), s, mix(float(2.1), 1.1, U.night)), 0), U.horizon, exp(max(R.y, 0).mul(-7))).toVar(); const clear = sky.toVar();
    If(hit.greaterThan(.5), () => {
      for (let i = 0; i < 4; i++) { const m = prev.add(t).mul(.5), q = O.add(R.mul(m)), b = q.y.lessThan(hOf(at(q.xz))); t.assign(select(b, m, t)); prev.assign(select(b, prev, m)); }
      const q = O.add(R.mul(t)), c = at(q.xz.add(R.xz.mul(2))), e = R.xz.div(max(R.xz.length(), .01)), a = vec2(.13, -.99), b = vec2(.99, .13), da = dot(e, a), db = dot(e, b), n = select(abs(da).greaterThan(abs(db)), a.mul(da.sign().negate()), b.mul(db.sign().negate()));
      const u = select(abs(da).greaterThan(abs(db)), dot(q.xz, b), dot(q.xz, a)), w = vec2(u.div(3.1), q.y.div(3.7)), k = smoothstep(1.3, .3, px), win = step(.28, fract(w.x)).mul(step(.32, fract(w.y))), cov = mix(float(.49), win, k), id = floor(w);
      const alb = mix(vec3(.52, .62, .74), mix(vec3(.82, .76, .66), vec3(.74, .42, .30), smoothstep(.6, 1, c.b)), smoothstep(.2, .5, c.b)).mul(c.g), day = U.night.oneMinus();
      const sunK = max(dot(n, U.sun.xz), 0).mul(1.7), wall = alb.mul(U.sunCol.mul(sunK).add(U.horizon.mul(.55))).mul(mix(1, .42, cov)).add(U.horizon.mul(cov).mul(.10));
      const lamp = mix(float(.11), step(.72, rnd(id)).mul(rnd(id.add(7))).mul(.8), k).mul(cov).mul(U.night);
      sky.assign(mix(wall.mul(day.mul(.97).add(.03)).add(mix(vec3(1, .66, .36), vec3(.9, .95, 1), rnd(floor(q.xz.div(40)))).mul(lamp)), sky, smoothstep(300, 2600, t).mul(.55)));
    });
    // real panes are never perfectly flat: half of what they show is a soft blur of city below and sky above
    const cityC = vec3(.245, .235, .22).mul(U.horizon.mul(.55).add(U.sunCol.mul(.22))).mul(U.night.oneMinus()).add(vec3(.030, .024, .018).mul(U.night)); return mix(sky, mix(cityC, clear, smoothstep(-.12, .42, R.y)), .55);
  })();
};
