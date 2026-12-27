import { picture } from './picture.js'; import { BASE } from './env.js'; import * as THREE from 'three/webgpu'; import { texture, vec2, positionWorld, float, uniform, max, Fn, exp, clamp, smoothstep } from 'three/tsl'; import { U } from './env.js';
let now = null; const NS = [], NL = [], uvAt = off => (off ? positionWorld.xz.add(off) : positionWorld.xz).sub(U.frame.xy).div(U.frame.zw);
export async function loadSVF(dir = '') { const [frame, t, l] = await Promise.all([fetch(BASE + 'tiles/' + dir + 'svf.json').then(r => r.json()), picture(BASE + 'tiles/' + dir + 'svf.png'), picture(BASE + 'tiles/' + dir + 'lamp.png')]); t.colorSpace = THREE.NoColorSpace; t.flipY = false; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.needsUpdate = true;
  l.colorSpace = THREE.NoColorSpace; l.flipY = false; l.generateMipmaps = false; l.minFilter = THREE.LinearFilter; l.needsUpdate = true; return { frame, svf: t, lamp: l }; }
/** the maps of the city we are in */
export function useSVF(m) { now = m; const j = m.frame; U.frame.value.set(j.x0, j.z0, j.w, j.h); for (const n of NS) n.value = m.svf; for (const n of NL) n.value = m.lamp; }
const lamp = off => { const n = texture(now.lamp, uvAt(off)), v = n.r; NL.push(n); const s = v.mul(v).mul(2); return s.mul(1.18).div(s.mul(.55).add(1)).add(.04); }; /* where many lamps stand together the eye adapts: no street is washed out */ /* .05: windows, shops and signs light every street a little */
const node = (y, up) => { const n = texture(now.svf, uvAt()), h = n.r.mul(127.5); NS.push(n); const a = max(h.sub(y), 0).div(17); return float(1).div(a.mul(up ? .85 : 1.15).add(1)); };
export const lampLight = off => lamp(off);
export const skyVis = (y, up) => node(y, up);
