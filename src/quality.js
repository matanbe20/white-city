// Graphics presets, applied live. "Auto" starts at High and steps down until the frame rate holds.
const P = { low: { px: .75, cap: 1, shadow: 1024, far: 1300, r: 1300, lod1: 700, ao: 4, aoScale: .35, cars: .35, grass: false, fx: {} }, medium: { px: 1, cap: 1, shadow: 1536, far: 1900, r: 1700, lod1: 1000, ao: 8, aoScale: .5, cars: .7, grass: true, fx: { water: 1, shafts: 1, blur: 1, air: 1 } }, high: { px: 1, cap: 1.5, shadow: 2048, far: 2600, r: 2200, lod1: 1400, ao: 12, aoScale: .5, cars: 1, grass: true, fx: { soft: 1, water: 1, shafts: 1, blur: 1, air: 1 } }, ultra: { px: 1, cap: 2, shadow: 3072, far: 3200, r: 2800, lod1: 1800, ao: 16, aoScale: 1, cars: 1, grass: true, fx: { soft: 1, water: 1, shafts: 1, blur: 1, air: 1 } } }, STEP = ['high', 'medium', 'low'];
export class Quality {
  constructor(app, { sun, ao, fixed, radius }) {
    Object.assign(this, { app, sun, ao, fixed, radius, base: [app.traffic?.max, app.people?.max], t: 0, extra: 1, onchange: null }); let s = 'auto'; try { s = localStorage.getItem('quality') || 'auto'; } catch { /* storage can be blocked */ }
    this.set(fixed ? 'high' : P[s] ? s : 'auto', false);
  }
  set(name, save = true) { this.name = name; this.extra = 1; this.apply(name === 'auto' ? 'high' : name); if (save) try { localStorage.setItem('quality', name); } catch { /* same */ } }
  apply(level) {
    const q = P[level], { app } = this, { renderer: R, tiles, csm } = app, sun = this.sun; this.level = level; this.t = 0; app.fps.length = 0; const px = (this.fixed || Math.min(devicePixelRatio, q.cap) * q.px) * this.extra; if (Math.abs(R.getPixelRatio() - px) > .001) R.setPixelRatio(px);
    for (const s of [sun.shadow, ...(csm.lights || []).map(l => l.shadow)]) s.mapSize.set(q.shadow, q.shadow); if (csm.maxFar !== q.far) { csm.maxFar = q.far; if (csm.camera) csm.updateFrustums(); }
    tiles.opt.radius = this.radius || q.r; tiles.opt.lod1 = q.lod1; if (this.ao) { this.ao.samples.value = q.ao; this.ao.resolutionScale = q.aoScale; } if (app.traffic) app.traffic.max = this.base[0] * q.cars; if (app.people) app.people.max = this.base[1] * q.cars; app.grass.on = q.grass; this.fx = q.fx; if (app.air) app.air.on = !!q.fx.air; this.onchange?.();
  }
  update(dt) { // judge only steady, visible seconds: tiles still arriving or a hidden tab would look like a slow card
    if (this.name !== 'auto' || this.fixed || !this.app.ready) return; if (document.hidden || this.app.tiles.pending || dt >= .1) { this.t = 0; this.app.fps.length = 0; return; } this.t += dt; if (this.t < 3 || this.app.fps.length < 40) return;
    const s = [...this.app.fps].sort((a, b) => a - b), m = s[s.length >> 1]; this.t = 0; if (m < 19) return; const i = STEP.indexOf(this.level); if (i < STEP.length - 1) this.apply(STEP[i + 1]); else if (this.extra > .7) { this.extra -= .15; this.apply('low'); }
  }
}
