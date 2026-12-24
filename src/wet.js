// Wet streets: a short screen-space ray march on level, wet ground, so signs, lamps and buildings show in the puddles. Costs nothing when dry.
import { Fn, If, Loop, Break, vec2, vec3, vec4, float, int, uniform, max, min, dot, normalize, reflect, smoothstep, mix, abs, select, mx_noise_float, getViewPosition, screenUV } from 'three/tsl'; import { U } from './env.js';
export function wetStreets(cam, depth, normalTex, color, steps = 26) {
  const P = uniform(cam.projectionMatrix), Pi = uniform(cam.projectionMatrixInverse), Vm = uniform(cam.matrixWorldInverse), W = uniform(cam.matrixWorld), pix = uv => color.sample(uv).level(0).rgb;
  return c => { If(U.wet.greaterThan(.02), () => {
    const uv = screenUV, d0 = depth.sample(uv).r.toVar(); If(d0.greaterThan(0), () => {
      const p = getViewPosition(uv, d0, Pi).toVar(), up = normalize(Vm.mul(vec4(0, 1, 0, 0)).xyz), n = normalTex.sample(uv).rgb, w = W.mul(vec4(p, 1)).xyz, flat = smoothstep(.93, .985, dot(n, up)).mul(smoothstep(1.3, 1.8, w.y)).mul(smoothstep(420, 160, p.z.negate())).toVar();
      If(flat.greaterThan(.02), () => {
        const v = normalize(p), green = smoothstep(1.08, 1.3, c.g.div(max(max(c.r, c.b), 1e-4))), n1 = mx_noise_float(w.xz.mul(.09)), n2 = mx_noise_float(w.xz.mul(.9)), pud = smoothstep(.05, .35, n1.add(n2.mul(.25)));
        const tilt = vec3(mx_noise_float(vec3(w.xz.mul(7), U.time.mul(3))), 0, mx_noise_float(vec3(w.zx.mul(7), U.time.mul(3)))).mul(.012).mul(U.rain).add(vec3(n2, 0, n1).mul(.006)), nn = normalize(up.add(Vm.mul(vec4(tilt, 0)).xyz)), r = reflect(v, nn).toVar();
        const t = float(.35).toVar(), pt = float(0).toVar(), hit = float(0).toVar(), h = vec2(0).toVar(), toUV = q => { const k = P.mul(vec4(q, 1)), s = k.xy.div(k.w); return vec2(s.x.mul(.5).add(.5), s.y.mul(-.5).add(.5)); }, gap = q => getViewPosition(toUV(q), depth.sample(toUV(q)).r, Pi).z.sub(q.z); // > 0: the ray is behind what is on screen
        Loop({ start: int(0), end: int(steps), type: 'int', condition: '<' }, () => { const q = p.add(r.mul(t)), s = toUV(q); If(q.z.greaterThan(-.3).or(s.y.lessThan(0)).or(s.x.lessThan(0)).or(s.x.greaterThan(1)).or(s.y.greaterThan(1)), () => { Break(); }); const g = gap(q); If(g.greaterThan(t.mul(.012).add(.02)).and(g.lessThan(t.mul(.55).add(.6))), () => { hit.assign(1); Break(); }); pt.assign(t); t.mulAssign(1.26); });
        If(hit.greaterThan(.5), () => {
          for (let i = 0; i < 5; i++) { const m = pt.add(t).mul(.5), b = gap(p.add(r.mul(m))).greaterThan(0); t.assign(select(b, m, t)); pt.assign(select(b, pt, m)); }
          h.assign(toUV(p.add(r.mul(t)))); const e = smoothstep(0, .08, h.x).mul(smoothstep(1, .92, h.x)).mul(smoothstep(0, .10, h.y)), blur = mix(float(.060), .020, pud), /* rough wet asphalt smears reflections up and down */
          got = vec3(0).toVar(), D = p.z.negate(), Lb = blur.mul(smoothstep(60, 8, D).mul(.75).add(.25)); for (let i = -4; i <= 4; i++) got.addAssign(min(pix(h.add(vec2(0, Lb.mul(i / 4)))), vec3(2.6)).mul([.2, .17, .12, .07, .04][Math.abs(i)])); const F = float(1).sub(max(dot(v.negate(), nn), 0)).pow(4).mul(.72).add(.07);
          c.assign(mix(c, got, F.mul(mix(.55, 1, smoothstep(0, .3, pud))).mul(e).mul(flat).mul(green.oneMinus()).mul(U.wet)));
        });
      });
    });
  }); };
}
