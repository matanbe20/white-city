// Small shader helpers shared by the facades and the modelled landmarks
import { Fn, vec3, float, floor, fract, mix, max, clamp, dot, sin } from 'three/tsl';
export const h1 = Fn(([p]) => { const q = fract(p.xyx.mul(vec3(.1031, .1030, .0973))).toVar(); q.addAssign(dot(q, q.yzx.add(33.33))); return fract(q.x.add(q.y).mul(q.z)); }, { p: 'vec2', return: 'float' });
// box-filtered periodic pulse: exact coverage at any distance, so window grids never shimmer or pop
const ip = (t, a, b) => floor(t).mul(b.sub(a)).add(clamp(fract(t).sub(a), 0, b.sub(a)));
export const pulse = (t, a, b, w) => ip(t.add(w.mul(.5)), a, b).sub(ip(t.sub(w.mul(.5)), a, b)).div(w);
// Lit windows smaller than a pixel: random brightness on ever coarser groups of windows, average 1, so distant towers glitter instead of turning into flat blocks
export const sparkle = (x, y, w, seed) => { const l = max(w.mul(2.2), 1).log2(), a = floor(l), f = l.sub(a), at = k => { const e = k.exp2(); return fract(sin(floor(x.add(.5).div(e)).mul(12.9898).add(floor(y.add(.5).div(e)).mul(78.233)).add(seed.mul(371.7)).add(k.mul(5.1))).mul(43758.5453)); }, r = mix(at(a), at(a.add(1)), f); return r.pow(4).mul(5.5); };
