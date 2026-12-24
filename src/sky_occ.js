import { picture } from './picture.js'; import { BASE } from './env.js'; import * as THREE from 'three/webgpu'; import { texture, vec2, positionWorld, float, uniform, max, Fn, exp, clamp, smoothstep } from 'three/tsl'; import { U } from './env.js';
let node, lamp; export async function loadSVF() { const j = await (await fetch(BASE + 'tiles/svf.json')).json(), t = await picture(BASE + 'tiles/svf.png'); t.colorSpace = THREE.NoColorSpace; t.flipY = false; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.needsUpdate = true;
  const l = await picture(BASE + 'tiles/lamp.png'); l.colorSpace = THREE.NoColorSpace; l.flipY = false; l.generateMipmaps = false; l.minFilter = THREE.LinearFilter; l.needsUpdate = true;
  lamp = off => { const uv = positionWorld.xz.add(off).sub(vec2(j.x0, j.z0)).div(vec2(j.w, j.h)), v = texture(l, uv).r; return v.mul(v).mul(2).add(.05); }; /* .05: windows, shops and signs light every street a little */
  node = (y, up) => { const uv = positionWorld.xz.sub(vec2(j.x0, j.z0)).div(vec2(j.w, j.h)), h = texture(t, uv).r.mul(127.5), a = max(h.sub(y), 0).div(17); return float(1).div(a.mul(up ? .85 : 1.15).add(1)); }; }
export const lampLight = off => lamp(off);
export const skyVis = (y, up) => node(y, up);
