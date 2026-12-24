// How the car moves: four wheels that spin, steer and carry their own share of the weight, tyres with a grip limit shared between
// braking and cornering, springs, dampers and anti-roll bars, an engine with a torque curve and an eight-speed automatic,
// ABS, traction control and stability control. No drawing here, so tests can drive it (tests/test_carphysics.mjs).
// Axes: u forward, v right, w yaw rate to the right; heading h points along (cos h, sin h) in the world's x, z.
export const CAR = { // a mid-size rear-wheel-drive saloon with a two-litre turbo
  m: 1560, Iz: 2650, Iy: 2500, Ix: 640, h: .54, ax: [1.42, -1.40], cg: .06, tr: .80, R: .335, Iw: [1.3, 1.5], k: [31000, 32000], c: [3300, 3300], bar: [24000, 14000], CdA: .62, Cl: .05, roll: .012,
  rpm: [[700, 170], [1000, 210], [1500, 340], [2000, 385], [4500, 385], [5200, 370], [5800, 335], [6400, 285], [6900, 190], [7100, 0]], gears: [4.71, 3.14, 2.11, 1.67, 1.285, 1, .839, .667], rev: 3.3, final: 3.15, eff: .90, brake: [2550, 1350], hand: 1900,
  mu: 1.05, long: 1.13, kp: .11, ap: .155, C: 1.42, vmax: 64 };
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, table = (T, x) => { if (x <= T[0][0]) return T[0][1]; for (let i = 1; i < T.length; i++) if (x < T[i][0]) { const a = T[i - 1], b = T[i]; return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]); } return T[T.length - 1][1]; };
const G = 9.81, PI2 = 2 * Math.PI;
export class Car {
  constructor(p = CAR) {
    this.p = p; this.B = Math.tan(Math.PI / (2 * p.C)); /* puts the peak of the tyre curve at 1 */ const front = p.cg - p.ax[1], L = p.ax[0] - p.ax[1]; this.L = L;
    this.W = [0, 1, 2, 3].map(i => { const f = i < 2; return { x: p.ax[f ? 0 : 1] - p.cg, y: i % 2 ? p.tr : -p.tr, f, w: 0, k: 0, a: 0, F: 0, rot: 0, d: 0, g: 0, to: 0, mu: 1, drag: 0, abs: 1, N0: p.m * G * (f ? front : L - front) / L / 2, Fx: 0, Fy: 0, slip: 0, y0: 0 }; }); this.place(0, 0, 0, 0);
  }
  place(x, y, z, h) { Object.assign(this, { x, z, h, u: 0, v: 0, w: 0, y, vy: 0, th: 0, vth: 0, ph: 0, vph: 0, st: 0, gear: 1, rpm: 750, cut: 0, sf: 0, sr: 0, thr: 0, brk: 0, hb: 0, sport: 0, tc: 1, lift: 0, t: 0, held: 0 }); for (const q of this.W) Object.assign(q, { w: 0, k: 0, a: 0, F: q.N0, d: 0, g: y, to: y, Fx: 0, Fy: 0, slip: 0, abs: 1 }); }
  get speed() { return Math.hypot(this.u, this.v); }
  /** where wheel i stands in the world */
  at(i) { const q = this.W[i], c = Math.cos(this.h), s = Math.sin(this.h), x = q.x + this.p.cg; return [this.x + c * x - s * q.y, this.z + s * x + c * q.y]; }
  // the origin is the middle of the car; the mass sits p.cg in front of it
  /** one driver's input: steer -1..1, gas 0..1, brake 0..1, hand 0..1; dir -1 asks for reverse */
  step(dt, I) {
    const p = this.p, W = this.W, u = this.u, au = Math.abs(u), v0 = this.speed; this.t += dt;
    // steering: the wheels never turn much further than the tyres can use at this speed, and a little of any slide is caught, as hands on a real wheel do
    const most = Math.min(.61, this.L * 9.2 / Math.max(u * u, 1) + .085), slide = au > 3 && u > 0 ? Math.atan2(this.v, au) : 0, want = clamp(I.steer * most + clamp(slide * .75, -.45, .45), -.61, .61); this.st += clamp(want - this.st, -dt * 2.6, dt * 2.6);
    // automatic gearbox
    if (I.dir < 0 && this.gear > 0 && u < .6) { this.gear = -1; this.cut = .25; } if (I.dir > 0 && this.gear < 0 && u > -.6) { this.gear = 1; this.cut = .25; }
    const ratio = (this.gear < 0 ? -p.rev : p.gears[this.gear - 1]) * p.final, wd = (W[2].w + W[3].w) / 2, inR = Math.abs(wd * ratio) * 60 / PI2; this.thr += clamp(I.gas - this.thr, -dt * 9, dt * 6); this.cut = Math.max(0, this.cut - dt); this.since = (this.since || 0) + dt;
    if (this.gear > 0 && !this.cut && this.since > .35) { const road = u * 60 / PI2 / p.R * p.final, up = 1900 + 4650 * Math.pow(this.thr, 1.5), dn = 1150 + 2600 * Math.pow(this.thr, 2); let g = this.gear; if (g < 8 && road * p.gears[g - 1] > up) g++; else if (g > 1 && road * p.gears[g - 1] < dn && road * p.gears[g - 2] < up * .94) g--; if (g !== this.gear) { this.gear = g; this.cut = .14; this.since = 0; } }
    const stall = 750 + this.thr * 1750, rpm = Math.max(inR, stall), tq = table(p.rpm, rpm), conv = this.gear === 1 || this.gear < 0 ? 1 + .75 * clamp(1 - inR / stall, 0, 1) : 1; this.rpm += (rpm - this.rpm) * Math.min(1, dt * 14);
    const back = inR > 900 ? (22 + rpm * .008) * (1 - this.thr) : 0, lim = (u > p.vmax || (this.gear < 0 && u < -11)) ? 0 : 1; let drive = (this.cut ? .12 : 1) * (tq * this.thr * conv * lim * this.tc - back) * ratio * p.eff / 2; if (back && Math.abs(wd) < 2) drive = Math.max(0, drive * Math.sign(ratio)) * Math.sign(ratio);
    // stability control: brakes one front wheel when the car turns more or less than asked. The handbrake switches it off for a while
    this.sport = I.hand > .1 ? 1.6 : Math.max(0, this.sport - dt); let esc = [0, 0, 0, 0], ease = 1; if (u > 7 && !this.sport) { const g = this.grip || 1, r0 = u * this.st / (this.L * (1 + u * u / 900)), r1 = clamp(r0, -g * G / u, g * G / u), e = this.w - r1, over = Math.abs(this.w) > Math.abs(r1) || this.w * r1 < 0; if (over && Math.abs(e) > .09) { esc[e > 0 ? 0 : 1] = Math.min(1900, (Math.abs(e) - .09) * 9000); ease = clamp(1.25 - Math.abs(e) * 2.5, 0, 1); } }
    // held at a standstill when nobody asks for anything, like the auto-hold of a real car
    const hold = !I.gas && !I.brake && v0 < .5 || I.hold; let Fx = 0, Fy = 0, Mz = 0, Up = 0, Mth = 0, Mph = 0, tcs = 0, gmu = 0; const cs = Math.cos(this.st), sn = Math.sin(this.st), n = W.map(q => q.F);
    for (let i = 0; i < 4; i++) {
      const q = W[i], N = q.F, cd = q.f ? cs : 1, sd = q.f ? sn : 0, a = u - this.w * q.y, b = this.v + this.w * q.x, lo = a * cd + b * sd, la = b * cd - a * sd, al = Math.abs(lo);
      // the tread bends before it slides: slip builds up over a short distance, which also lets the car stand still on a hill
      const sx = q.w * p.R - lo, rx = .11, ry = .32; q.k = clamp((q.k + sx * dt / rx) / (1 + al * dt / rx), -3, 3); q.a = clamp((q.a + la * dt / ry) / (1 + al * dt / ry), -1.6, 1.6);
      const mu = p.mu * q.mu * (1 - .10 * (N / q.N0 - 1)), s = q.k / p.kp, t = q.a / p.ap, r = Math.hypot(s, t); q.slip = r; let f = 0; if (r > 1e-6) f = mu * N * Math.sin(p.C * Math.atan(this.B * r)) / r;
      let fx = f * s * p.long, fy = -f * t; const soft = Math.max(0, 1 - al / 4); if (soft && N > 0) { const top = mu * N; fx = clamp(fx + soft * 1400 * sx, -top, top); fy = clamp(fy - soft * 2600 * la, -top, top); } q.Fx = fx; q.Fy = fy; gmu += q.mu * p.mu / 4;
      // wheel spin: engine, brakes (never past a standstill) and the road
      let br = I.brake * (q.f ? p.brake[0] : p.brake[1]) + esc[i] + (q.f ? 0 : I.hand * p.hand) + (hold ? 1500 : 0); if (I.brake > 0 && !I.hand && al > 2) { q.abs = clamp(q.abs + clamp((1 + q.k * Math.sign(lo) / p.kp) * 30 + .5, -45, 14) * dt, .1, 1); br *= q.abs; } else q.abs = 1;
      const dr = q.f ? 0 : drive * ease, Iw = p.Iw[q.f ? 0 : 1] + (q.f ? 0 : .10 * ratio * ratio * (this.cut ? 0 : .35)), wn = q.w + (dr - fx * p.R) * dt / Iw, bk = (br + p.roll * q.drag * N * p.R + p.roll * N * p.R * Math.min(1, al)) * dt / Iw; q.w = Math.abs(wn) <= bk ? 0 : wn - Math.sign(wn) * bk; q.rot = (q.rot + q.w * dt) % PI2; if (!q.f) tcs = Math.max(tcs, q.k * Math.sign(ratio) / p.kp);
      const X = fx * cd - fy * sd, Y = fx * sd + fy * cd; Fx += X; Fy += Y; Mz += q.x * Y - q.y * X;
      // spring, damper, anti-roll bar, bump stop
      const roll = Math.min(1, v0 * dt / .16 + dt * 9), g0 = q.g; q.g += (q.to - q.g) * roll; const gv = clamp((q.g - g0) / dt, -3, 3), ax = q.f ? 0 : 1, y = this.y + q.x * this.th - q.y * this.ph, vy = this.vy + q.x * this.vth - q.y * this.vph, s0 = q.N0 / p.k[ax], d = s0 - (y - q.g), o = W[i ^ 1], od = s0 - (this.y + o.x * this.th - o.y * this.ph - o.g); q.d = d; q.F = d < -.02 ? 0 : clamp(p.k[ax] * d + p.c[ax] * (gv - vy) + p.bar[ax] * (d - od) + (d > s0 + .08 ? 220000 * (d - s0 - .08) : 0), 0, q.N0 * 5); Up += q.F; Mth += q.x * q.F; Mph -= q.y * q.F;
    }
    this.grip = gmu; this.tc = I.hand > .1 || this.sport ? 1 : clamp(this.tc + clamp((1.05 - tcs) * 16, -25, 8) * dt, .06, 1);
    // the slope of the street, felt through the wheels
    const e = Math.min(1, dt * 9), f1 = (W[0].g + W[1].g - W[2].g - W[3].g) / 2 / this.L, r1 = (W[1].g + W[3].g - W[0].g - W[2].g) / 4 / p.tr; this.sf += (clamp(f1, -.4, .4) - this.sf) * e; this.sr += (clamp(r1, -.4, .4) - this.sr) * e;
    const V = v0 * .5 * 1.2 * p.CdA, off = Up < 200; Fx -= V * u; Fy -= V * this.v * 2.5; const Gx = -Up * this.sf / (1 + this.sf * this.sf), Gy = -Up * this.sr / (1 + this.sr * this.sr);
    this.ax = (Fx + Gx) / p.m; this.ay = (Fy + Gy) / p.m; const du = this.ax + this.v * this.w, dv = this.ay - u * this.w; this.u += du * dt; this.v += dv * dt; this.w += (Mz - this.w * 260) / p.Iz * dt; if (off) this.w *= 1 - dt * .2;
    this.vy += (Up / p.m - G) * dt; this.y += this.vy * dt; this.vth += (Mth + p.h * Fx) / p.Iy * dt - this.vth * dt * .6; this.th += this.vth * dt; this.vph += (Mph - p.h * Fy) / p.Ix * dt - this.vph * dt * .6; this.ph += this.vph * dt; this.th = clamp(this.th, -.6, .6); this.ph = clamp(this.ph, -.5, .5);
    // forward, with the mass and not the middle as the turning point
    const c = Math.cos(this.h), s = Math.sin(this.h), mx = this.x + c * p.cg + (c * this.u - s * this.v) * dt, mz = this.z + s * p.cg + (s * this.u + c * this.v) * dt; this.h += this.w * dt; this.x = mx - Math.cos(this.h) * p.cg; this.z = mz - Math.sin(this.h) * p.cg; this.stopped = hold && v0 < .3;
  }
  /** moves the car out of something it overlaps by d at a point, turning it as far as the lever arm asks, and drops the speed that led into it. h: time since the last look */
  shove(px, pz, nx, nz, d, h) {
    const p = this.p, c = Math.cos(this.h), s = Math.sin(this.h), mx = this.x + c * p.cg, mz = this.z + s * p.cg, rn = (px - mx) * nz - (pz - mz) * nx, l = d / (1 / p.m + rn * rn / p.Iz), e = l / p.m; this.h += clamp(rn * l / p.Iz, -.06, .06); this.x = mx + nx * e - Math.cos(this.h) * p.cg; this.z = mz + nz * e - Math.sin(this.h) * p.cg;
    let X = c * this.u - s * this.v, Z = s * this.u + c * this.v; const into = -(X * nx + Z * nz); if (into > 0) { const k = Math.min(into, e / h); X += nx * k; Z += nz * k; this.u = c * X + s * Z; this.v = c * Z - s * X; }
  }
  /** a push at a point (from the mass, world axes) along n, with what is hit weighing 1/im (0 = a wall). Returns the strength of the blow in m/s */
  bump(px, pz, nx, nz, vx = 0, vz = 0, im = 0, rest = .12, rub = .35) {
    const p = this.p, c = Math.cos(this.h), s = Math.sin(this.h), rx = px - this.x - c * p.cg, rz = pz - this.z - s * p.cg; let X = c * this.u - s * this.v, Z = s * this.u + c * this.v; const qx = X - this.w * rz - vx, qz = Z + this.w * rx - vz, vn = qx * nx + qz * nz; if (vn >= 0) return 0;
    const m = 1 / p.m, i = 1 / p.Iz, rn = rx * nz - rz * nx, J = -(1 + (vn < -2 ? rest : 0)) * vn / (m + im + rn * rn * i), tx = -nz, tz = nx, vt = qx * tx + qz * tz, rt = rx * tz - rz * tx, T = clamp(-vt / (m + im + rt * rt * i), -rub * J, rub * J), jx = nx * J + tx * T, jz = nz * J + tz * T;
    X += jx * m; Z += jz * m; this.w = clamp(this.w + (rx * jz - rz * jx) * i, -5, 5); this.u = c * X + s * Z; this.v = c * Z - s * X; this.vph += clamp((nx * -s + nz * c) * J / p.m * .25, -1, 1); this.vth -= clamp((nx * c + nz * s) * J / p.m * -.12, -.6, .6); this.hitJ = J; return -vn;
  }
}
