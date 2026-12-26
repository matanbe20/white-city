// Guided tour: slow camera moves over real places, morning to night. A dip to black hides each jump until the city there has loaded.
import * as THREE from 'three/webgpu';
const V = (x, y, z) => new THREE.Vector3(x, y, z), ease = t => t * t * (3 - 2 * t), rad = d => d * Math.PI / 180;
export function shots(ll) {
  const at = (lat, lon, y) => { const [x, z] = ll(lat, lon); return V(x, y, z); };
  const fly = (P, L) => { const c = new THREE.CatmullRomCurve3(P, false, 'centripetal'), l = new THREE.CatmullRomCurve3(L, false, 'centripetal'); return t => [c.getPointAt(t), l.getPoint(t)]; }; // one move through several places
  const orbit = (c, r0, r1, a0, a1, y0, y1, ly0, ly1 = ly0) => t => { const a = rad(a0 + (a1 - a0) * t), r = r0 + (r1 - r0) * t; return [V(c.x + Math.sin(a) * r, y0 + (y1 - y0) * t, c.z - Math.cos(a) * r), V(c.x, ly0 + (ly1 - ly0) * t, c.z)]; }; // angles are compass bearings from the subject
  return [
    { name: 'Tel Aviv coast', he: 'חוף תל אביב', sub: 'Along the beaches, then out to sea for the skyline', h: 17.3, s: 26, f: fly([at(32.0640, 34.7580, 42), at(32.0720, 34.7612, 40), at(32.0800, 34.7630, 55), at(32.0835, 34.7595, 85), at(32.0775, 34.7555, 110)], [at(32.0720, 34.7650, 22), at(32.0800, 34.7680, 26), at(32.0870, 34.7710, 30), at(32.0800, 34.7780, 60), at(32.0725, 34.7850, 80)]) },
    { name: 'Clock Square, Jaffa', he: 'כיכר השעון, יפו', sub: 'The Ottoman clock tower of 1903', h: 17.4, s: 14, f: orbit(V(-1698, 0, 2546), 88, 56, 233, 180, 46, 27, 20, 22) },
    { name: 'Azrieli Center', he: 'מרכז עזריאלי', sub: 'A circle, a triangle and a square, and the Spiral Tower beside them', h: 19.85, s: 16, f: orbit(V(1690, 0, 360), 640, 520, 72, 98, 215, 250, 125, 130) },
    { name: 'Diamond Exchange, Ramat Gan', he: 'הבורסה, רמת גן', sub: 'In between the towers of the Bursa', h: 9.6, s: 17, f: fly([V(1760, 300, -260), V(2040, 190, -560), V(2300, 105, -830)], [V(2650, 80, -1000), V(2600, 75, -1000), V(2494, 75, -974)]) },
    { name: 'Icon Tower and Vertical City', he: 'מגדל אייקון וורטיקל סיטי', sub: 'As it stands today, then with the towers planned next to it', h: 16.2, s: 22, future: .38, f: orbit(V(2520, 0, -1045), 400, 860, 292, 338, 205, 275, 95, 215) },
    { name: 'Superland', he: 'סופרלנד', sub: 'Kumba, the flower tents and the lake, Rishon LeZion', h: 16.0, s: 16, f: fly([V(-2650, 48, 10755), V(-2860, 72, 10780), V(-3060, 82, 10960)], [V(-2770, 26, 10800), V(-2800, 22, 10960), V(-2870, 18, 11010)]) },
    { name: 'National Park and the Safari', he: 'הפארק הלאומי והספארי', sub: 'The lake, then the animals of the open plain', h: 9.2, s: 28, f: fly([V(4560, 95, 2740), V(4660, 75, 3080), V(4765, 52, 3640), V(4865, 50, 3725), V(5010, 50, 3665)], [V(4725, 30, 3062), V(4775, 28, 3520), V(4810, 28, 3780), V(4975, 28, 3660), V(5085, 28, 3625)]) },
    { name: 'Yarkon Park', he: 'פארק הירקון', sub: 'Up the river to the big wheel of Luna Park', h: 16.6, s: 24, f: fly([V(1150, 62, -2030), V(2100, 58, -2290), V(2850, 62, -2520), V(3230, 64, -2860), V(3430, 58, -3040)], [V(2100, 8, -2280), V(2900, 10, -2420), V(3480, 26, -2990), V(3620, 36, -3100)]) },
    { name: 'Microsoft, Herzliya Pituach', he: 'מיקרוסופט, הרצליה פיתוח', sub: 'The campus by the coastal road', h: 18.0, s: 16, f: orbit(V(2966, 0, -8713), 330, 210, 200, 290, 120, 70, 28) },
  ];
}
export class Tour {
  constructor(app, el) {
    Object.assign(this, { app, el, on: false, L: shots(app.ll) }); el.innerHTML = '<div id="fade"></div><div id="cap" aria-live="polite"><h2></h2><h3 lang="he" dir="rtl"></h3><p></p></div><div id="tctl"><button data-t="-1" aria-label="Previous place">Back</button><button data-t="1" aria-label="Next place">Next</button><button data-t="0">End tour</button></div>';
    const $ = s => el.querySelector(s); this.fade = $('#fade'); this.cap = $('#cap'); el.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; b.blur(); +b.dataset.t ? this.go(this.i + +b.dataset.t) : this.end(); });
    addEventListener('keydown', e => { if (!this.on || e.ctrlKey || e.metaKey || e.altKey || e.repeat) return; if (e.code === 'ArrowRight') this.go(this.i + 1); else if (e.code === 'ArrowLeft') this.go(this.i - 1); else if (e.code === 'Escape' || /^(Key[WASDEQF]|Digit[1-5])$/.test(e.code)) this.end(); });
  }
  start() { if (this.on) return; const { app } = this, c = app.cam, s = app.state; app.find.clear(); document.exitPointerLock?.(); app.panel.toggle(false); this.back = { p: c.position.clone(), r: [c.rotation.x, c.rotation.y], fov: c.fov, future: !!app.landmarks.wish, h: s.h, weather: s.weather, play: s.play }; app.ctl.k.clear(); app.ctl.vel.set(0, 0, 0); this.on = true; document.body.classList.add('tour'); this.i = 0; this.shown = null; this.go(0); }
  go(i) { if (i < 0) i = 0; if (i >= this.L.length) return this.end(); this.i = i; this.st = 'out'; this.t = 0; this.fade.classList.add('on'); this.cap.classList.remove('on'); }
  end() { if (!this.on || this.st === 'end') return; this.st = 'end'; this.t = 0; this.fade.classList.add('on'); this.cap.classList.remove('on'); }
  pose(q, t) { const [p, l] = q.f(t), c = this.app.cam; c.position.copy(p); const v = l.clone().sub(p).normalize(); c.rotation.set(Math.asin(v.y), Math.atan2(-v.x, -v.z), 0); const f = q.fov || 50; if (c.fov !== f) { c.fov = f; c.updateProjectionMatrix(); } }
  /** planned towers rise from their plot halfway through a stop that has `future`; elsewhere they are as the visitor left them */
  rise(q, t) { const L = this.app.landmarks, k = q.future ? Math.min(1, Math.max(0, (t - q.future) / .3)) : 1; if (L.plan) { L.plan.visible = q.future ? k > 0 : this.back.future; L.plan.scale.y = Math.max(.001, ease(k)); L.plan.updateMatrixWorld(); } }
  loaded() { const T = this.app.tiles; if (this.L[this.i].future && !this.app.landmarks.plan) return false; if (T.pending || this.app.parks?.busy()) return false; for (const t of T.T.values()) if (t.d < T.opt.radius * .9 && t.st !== 2) return false; return true; }
  update(dt) {
    if (!this.on) return; const { app } = this, q = this.L[this.i]; this.t += dt;
    if (this.st === 'out' || this.st === 'end') { if (this.shown) this.pose(this.shown, Math.min(1, ease(Math.min(1, this.u))));
      if (this.t < .65) return; if (this.st === 'end') { const b = this.back, c = app.cam; app.landmarks.future(b.future); if (app.landmarks.plan) { app.landmarks.plan.scale.y = 1; app.landmarks.plan.updateMatrixWorld(); } c.position.copy(b.p); c.rotation.set(b.r[0], b.r[1], 0); c.fov = b.fov; c.updateProjectionMatrix(); app.set({ h: b.h, weather: b.weather, play: b.play, instant: true }); this.on = false; document.body.classList.remove('tour'); this.fade.classList.remove('on'); return; }
      app.set({ h: q.h, weather: q.weather || 'clear', play: false, instant: true }); if (q.future && !app.landmarks.plan) app.landmarks.future(true).catch(() => { q.future = 0; }); this.rise(q, 0); this.pose(q, 0); this.st = 'load'; this.t = 0; this.u = 0; return; }
    if (this.st === 'load') { this.pose(q, 0); if (this.t < .5 || (!this.loaded() && this.t < 12)) return; this.cap.querySelector('h2').textContent = q.name; this.cap.querySelector('h3').textContent = q.he; this.cap.querySelector('p').textContent = q.sub; this.cap.classList.add('on'); this.fade.classList.remove('on'); this.st = 'play'; this.t = 0; this.shown = q; }
    if (this.st === 'play') { this.u = Math.min(1, this.t / q.s); this.pose(q, ease(this.u)); if (q.future) this.rise(q, this.u); if (this.t > q.s - .6) this.go(this.i + 1); }
  }
}
