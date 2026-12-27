// One world with two cities at their true places: Tel Aviv by the sea, and Jerusalem 55 km away and up in the hills. Coordinates on the graphics card are only fine enough near zero, so each city
// has its own origin. Halfway between them, in the air, the origin moves from one to the other: the camera and everything far away keep their places, and only the maps and the tiles of the city ahead come in.
import * as THREE from 'three/webgpu'; import { BASE, U } from './env.js'; import { facadeMaterial, buildingTable } from './facade.js'; import { loadSVF, useSVF } from './sky_occ.js'; import { loadMirror, useMirror } from './mirror.js'; import { Landmarks } from './landmarks.js';
import { Tiles } from './tiles.js'; import { Airport } from './airport.js'; import { Far } from './far.js'; import { lampPoints } from './night.js'; import { Trains } from './trains.js'; import { Wires } from './wires.js'; import { Stops } from './stops.js'; import { Country } from './country.js';
const V = (x, y, z) => new THREE.Vector3(x, y, z), S = (a, b, x) => THREE.MathUtils.smoothstep(x, a, b), wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
// off: the city's zero in Tel Aviv's coordinates (pipeline/config.py SHIFT); mid: about the middle of what is mapped; ll: pipeline/fit_ll.py; hill: no ground is higher; now: the button that sets the clock
export const CITIES = {
  tlv: { name: 'Tel Aviv', dir: '', off: V(0, 0, 0), mid: [1000, 0], ll: [34.774150, 32.078060, 94415.248, -1028.566, 442.432, 110891.029, -376.743, 442.964, 0, 0], hill: 60, stone: 0 },
  jlm: { name: 'Jerusalem', dir: 'jlm/', off: V(43520, 400, 33280), mid: [-3200, -300], ll: [35.2, 31.78, 94719.203, -1019.314, 4.473, 110884.369, -3.821, 435.345, -3314.907, 148.07], hill: 530, stone: 1 } };
const NEAR = 40000, SEEN = 46000; // the other city is fetched when it is this near, and drawn while the haze still lets it through
export class World {
  constructor(app, scene, cam) { Object.assign(this, { app, scene, cam, all: {}, R: null, loading: 0 }); for (const k in CITIES) { const g = new THREE.Group(); g.name = k; g.matrixAutoUpdate = false; scene.add(g); this.all[k] = { key: k, ...CITIES[k], g, ready: false }; } this.country = new Country(scene); }
  /** place names on the globe to metres in one city's frame */
  static at(C, lat, lon) { const L = C.ll, e = lon - L[0], n = lat - L[1]; return [e * (L[2] + L[3] * n) + L[4] * n + L[8], -(n * L[5] + e * L[6] + L[7] * e * e + L[9])]; }
  static of(lon) { return lon > 35.05 ? 'jlm' : 'tlv'; }
  /** the files of a city that its materials need */
  async fetch(k) {
    const R = this.all[k], [tb, svf, mirror, lm, T] = await Promise.all([fetch(BASE + 'tiles/' + R.dir + 'buildings.bin').then(r => { if (!r.ok) throw new Error(r.url + ' ' + r.status); return r.arrayBuffer(); }), loadSVF(R.dir), loadMirror(R.dir), Landmarks.load(R.dir), Tiles.list(R.dir)]);
    if (k === 'tlv') { R.airport = await new Airport(R.g).load().catch(e => (console.warn('airport', e), null)); if (R.airport) lm.hide.push(...R.airport.hide); }
    R.table = new Float32Array(tb); R.tex = buildingTable(R.table, lm.hide); Object.assign(R, { svf, mirror, landmarks: lm, T, frame: svf.frame }); return R;
  }
  /** what is made once and then stays: its distance layer, landmarks, lamps, trains */
  async raise(R, tex, tiles, step = async () => { }) {
    R.landmarks.build(R.g); const far = R.far = new Far(R.g, tiles, facadeMaterial(tex, R.tex, R.stone), R.dir, this.country.t && { ...this.country, off: R.off }); await Promise.all([far.init(), R.landmarks.made]); await step(); await lampPoints(R.g, R.dir); if (R.airport) { R.airport.attach(tiles); R.airport.build(); R.airport.clear(); this.app.airport = R.airport; await step(); } R.trains = new Trains(R.g, R.dir); R.wires = new Wires(R.g, R.dir); R.stops = new Stops(R.g, R.dir);
    const b = far.box, i = Object.keys(this.all).indexOf(R.key); this.country.hole[i].value.set(b.x0 + R.off.x + 90, b.z0 + R.off.z + 90, b.x0 + b.w + R.off.x - 90, b.z0 + b.h + R.off.z - 90); return R;
  }
  /** the other city, while the visitor looks around: without a pause anybody could notice */
  load(k) {
    const R = this.all[k]; return R.p ||= (async () => { this.loading++; const { app } = this; try { await this.fetch(k); await this.raise(R, app.tex, app.tiles); while (R.far.done < R.far.total) await new Promise(r => setTimeout(r, 30)); app.landmarks.t = R.landmarks.t = null; R.landmarks.update(app.state.h); if (this.wish != null) R.landmarks.future(this.wish); app.go.hold(R.g); this.place(); R.ready = true; } catch (e) { R.p = null; throw e; } finally { this.loading--; } return R; })();
  }
  future(on) { this.wish = on; return Promise.all(Object.values(this.all).map(R => R.landmarks?.future(on))); }
  place() { const o = this.R.off; for (const R of Object.values(this.all)) { R.g.position.subVectors(R.off, o); R.g.updateMatrix(); R.g.updateMatrixWorld(true); } const c = this.country.g; c.position.copy(o).negate(); c.updateMatrix(); c.updateMatrixWorld(true); if (this.sea) { this.sea.position.copy(o).negate(); this.sea.updateMatrixWorld(true); } U.origin.value.copy(o); }
  /** makes a loaded city the one whose streets are on screen */
  use(k) {
    const { app } = this, A = this.R, B = this.all[k]; if (A === B) return; this.R = B; useSVF(B.svf); useMirror(B.mirror); app.mats?.facade.use(B.tex, B.stone); this.place(); U.hills.value = B.stone; const t = app.tiles; if (t) t.use(B.T, B.dir); if (!A) return;
    const d = A.off.clone().sub(B.off), f = app.find; app.cam.position.add(d); app.cam.updateMatrixWorld(true); U.lift.value -= d.y; A.far.idle(); app.drive?.roads?.city(); if (app.tour?.back && app.tour.on) app.tour.back.p.add(d); if (f?.path) { f.path.p0.add(d); f.path.p1.add(d); } U.pick.value = -1; f?.swapped(); app.shadows && (app.shadows.jump = true); app.onCity?.(B);
  }
  /** metres from the middle of a city to a point of the present frame */
  far(R, p) { const o = this.R.off; return Math.hypot(p.x + o.x - R.off.x - R.mid[0], p.z + o.z - R.off.z - R.mid[1]); }
  height(x, z) { const o = this.R.off; return this.country.height(x + o.x, z + o.z) - o.y; }
  update(dt) {
    this.app.airport?.update(dt, this.cam.position); const p = this.cam.position, { app } = this, busy = app.go.Q.length > 0; U.dip.value = Math.min(.12, Math.max(0, p.y - this.height(p.x, p.z) - 60) / 42000); U.lift.value *= Math.exp(-dt / 5); if (Math.abs(U.lift.value) < .5) U.lift.value = 0; const here = this.far(this.R, p);
    for (const R of Object.values(this.all)) { if (R === this.R) { R.g.visible = true; continue; } const d = this.far(R, p); R.g.visible = busy || d < SEEN; if (app.ready && !R.p && !this.loading && d < NEAR && this.country.j) this.load(R.key).catch(e => console.warn(R.name, e)); if (R.ready && d < here - 2500 && app.ctl.mode === 'fly' && !app.tour?.on) { this.use(R.key); return; } }
  }
  /** a long flight to a point of another city (its own metres) with a view of the country below; onto `then` when it arrives */
  travel(k, to, then) {
    const B = this.all[k], c = this.cam, p0 = c.position.clone().add(this.R.off), p1 = V(to[0], 0, to[1]).add(B.off), dir = p1.clone().sub(p0).setY(0), L = dir.length(); dir.normalize(); const land = this.country.height(p1.x, p1.z); p1.addScaledVector(dir, -1900).setY(land + 780);
    this.trip = { k, p0, p1, then, L, s: 0, T: 13 + L / 5500, r0: [c.rotation.x, c.rotation.y], yaw: Math.atan2(-dir.x, -dir.z), f0: c.fov, top: Math.max(p0.y, land + 780, Math.min(4300, 1200 + L * .06)) }; this.load(k).catch(e => { console.warn(B.name, e); this.trip = null; });
  }
  fly(dt) {
    const q = this.trip, c = this.cam, B = this.all[q.k], hold = B.ready ? 1 : Math.max(0, 1 - q.s / .47); q.s = Math.min(1, q.s + dt * hold / q.T); const s = q.s, e = s * s * s * (s * (s * 6 - 15) + 10), up = S(0, .30, s), dn = S(.66, 1, s); // it waits over the hills for a slow connection
    const y = (q.p0.y * (1 - up) + q.top * up) * (1 - dn) + q.p1.y * dn; c.position.set(q.p0.x + (q.p1.x - q.p0.x) * e, y, q.p0.z + (q.p1.z - q.p0.z) * e).sub(this.R.off); const g = this.height(c.position.x, c.position.z) + 120; if (c.position.y < g && s > .1) c.position.y = g;
    const k = S(0, .22, s), pit = -.17 - .20 * dn; c.rotation.set(q.r0[0] + (pit - q.r0[0]) * k, q.r0[1] + wrap(q.yaw - q.r0[1]) * k, 0); const f = q.f0 + (60 - q.f0) * k; if (Math.abs(c.fov - f) > .01) { c.fov = f; c.updateProjectionMatrix(); } if (s >= 1 && this.R === B) { this.trip = null; q.then?.(); }
  }
}
