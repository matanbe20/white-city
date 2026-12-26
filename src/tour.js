// Guided tour: slow camera moves over real places, morning to night. A dip to black hides each jump until the city there has loaded.
import * as THREE from 'three/webgpu';
const V = (x, y, z) => new THREE.Vector3(x, y, z), ease = t => t * t * (3 - 2 * t), rad = d => d * Math.PI / 180;
export function shots(ll) {
  const at = (lat, lon, y) => { const [x, z] = ll(lat, lon); return V(x, y, z); }, path = (P, L) => { const c = P.length > 2 && new THREE.CatmullRomCurve3(P, false, 'centripetal'); return t => [c ? c.getPoint(t) : P[0].clone().lerp(P[1], t), L.length > 1 ? L[0].clone().lerp(L[1], t) : L[0]]; };
  const orbit = (c, r0, r1, a0, a1, y0, y1, ly0, ly1 = ly0) => t => { const a = rad(a0 + (a1 - a0) * t), r = r0 + (r1 - r0) * t; return [V(c.x + Math.sin(a) * r, y0 + (y1 - y0) * t, c.z - Math.cos(a) * r), V(c.x, ly0 + (ly1 - ly0) * t, c.z)]; }; // angles are compass bearings from the subject
  return [
    { name: 'Old Jaffa', he: 'יפו העתיקה', sub: 'The hill above the ancient port', h: 17.0, s: 13, f: path([at(32.0528, 34.7462, 28), at(32.0548, 34.7470, 52), at(32.0572, 34.7488, 80)], [at(32.0535, 34.7522, 20), at(32.0538, 34.7522, 18)]) },
    { name: 'Beach promenade', he: 'הטיילת', sub: 'Hotels from Jaffa to the marina', h: 9.0, s: 13, f: path([at(32.0655, 34.7600, 26), at(32.0725, 34.7630, 42), at(32.0790, 34.7655, 66)], [at(32.0800, 34.7690, 30), at(32.0880, 34.7720, 30)]) },
    { name: 'Dizengoff Square', he: 'כיכר דיזנגוף', sub: 'The heart of the White City, 1934', h: 10.0, s: 12, f: orbit(at(32.07806, 34.77415, 0), 190, 120, 200, 270, 95, 58, 16) },
    { name: 'Rothschild Boulevard', he: 'שדרות רוטשילד', sub: 'Ficus trees and early modern houses', h: 11.0, s: 13, f: path([at(32.0643, 34.7757, 44), at(32.0656, 34.7770, 36), at(32.0672, 34.7779, 33)], [at(32.0690, 34.7787, 20), at(32.0722, 34.7795, 20)]) },
    { name: 'Yarkon Park', he: 'פארק הירקון', sub: 'The river on its way to the sea', h: 15.0, s: 13, f: path([at(32.1010, 34.8120, 120), at(32.0990, 34.8020, 85), at(32.0975, 34.7930, 70)], [at(32.0980, 34.7900, 10), at(32.0975, 34.7780, 10)]) },
    { name: 'Ramat Gan', he: 'רמת גן', sub: 'The towers of the Diamond Exchange', h: 16.6, s: 13, f: orbit(at(32.0838, 34.8030, 0), 560, 430, 120, 190, 230, 270, 110) },
    { name: 'Givatayim', he: 'גבעתיים', sub: 'The city on the hills', h: 17.2, s: 12, f: path([at(32.0660, 34.8190, 210), at(32.0690, 34.8150, 190)], [at(32.0735, 34.8080, 80), at(32.0745, 34.7990, 90)]) },
    { name: 'Tel Aviv from the sea', he: 'תל אביב מהים', sub: 'Sunset on the skyline', h: 19.1, s: 14, f: path([at(32.0745, 34.7570, 22), at(32.0800, 34.7590, 48)], [at(32.0760, 34.7780, 60), at(32.0790, 34.7800, 70)]) },
    { name: 'Luna Park', he: 'לונה פארק', sub: 'The big wheel and the Anaconda beside the Yarkon', h: 19.5, s: 14, f: orbit(at(32.1061, 34.8124, 0), 250, 170, 215, 285, 95, 60, 24, 26) },
    { name: 'Azrieli Center', he: 'מרכז עזריאלי', sub: 'A circle, a triangle and a square, 1999 to 2007', h: 20.4, s: 14, f: orbit(at(32.0744, 34.7919, 0), 520, 400, 60, 140, 180, 240, 110, 130) },
  ];
}
export class Tour {
  constructor(app, el) {
    Object.assign(this, { app, el, on: false, L: shots(app.ll) }); el.innerHTML = '<div id="fade"></div><div id="cap" aria-live="polite"><h2></h2><h3 lang="he" dir="rtl"></h3><p></p></div><div id="tctl"><button data-t="-1" aria-label="Previous place">Back</button><button data-t="1" aria-label="Next place">Next</button><button data-t="0">End tour</button></div>';
    const $ = s => el.querySelector(s); this.fade = $('#fade'); this.cap = $('#cap'); el.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; b.blur(); +b.dataset.t ? this.go(this.i + +b.dataset.t) : this.end(); });
    addEventListener('keydown', e => { if (!this.on || e.ctrlKey || e.metaKey || e.altKey || e.repeat) return; if (e.code === 'ArrowRight') this.go(this.i + 1); else if (e.code === 'ArrowLeft') this.go(this.i - 1); else if (e.code === 'Escape' || /^(Key[WASDEQF]|Digit[1-5])$/.test(e.code)) this.end(); });
  }
  start() { if (this.on) return; const { app } = this, c = app.cam, s = app.state; app.find.clear(); document.exitPointerLock?.(); app.panel.toggle(false); this.back = { p: c.position.clone(), r: [c.rotation.x, c.rotation.y], fov: c.fov, h: s.h, weather: s.weather, play: s.play }; app.ctl.k.clear(); app.ctl.vel.set(0, 0, 0); this.on = true; document.body.classList.add('tour'); this.i = 0; this.shown = null; this.go(0); }
  go(i) { if (i < 0) i = 0; if (i >= this.L.length) return this.end(); this.i = i; this.st = 'out'; this.t = 0; this.fade.classList.add('on'); this.cap.classList.remove('on'); }
  end() { if (!this.on || this.st === 'end') return; this.st = 'end'; this.t = 0; this.fade.classList.add('on'); this.cap.classList.remove('on'); }
  pose(q, t) { const [p, l] = q.f(t), c = this.app.cam; c.position.copy(p); const v = l.clone().sub(p).normalize(); c.rotation.set(Math.asin(v.y), Math.atan2(-v.x, -v.z), 0); const f = q.fov || 50; if (c.fov !== f) { c.fov = f; c.updateProjectionMatrix(); } }
  loaded() { const T = this.app.tiles; if (T.pending || this.app.parks?.busy()) return false; for (const t of T.T.values()) if (t.d < T.opt.radius * .9 && t.st !== 2) return false; return true; }
  update(dt) {
    if (!this.on) return; const { app } = this, q = this.L[this.i]; this.t += dt;
    if (this.st === 'out' || this.st === 'end') { if (this.shown) this.pose(this.shown, Math.min(1, ease(Math.min(1, this.u))));
      if (this.t < .65) return; if (this.st === 'end') { const b = this.back, c = app.cam; c.position.copy(b.p); c.rotation.set(b.r[0], b.r[1], 0); c.fov = b.fov; c.updateProjectionMatrix(); app.set({ h: b.h, weather: b.weather, play: b.play, instant: true }); this.on = false; document.body.classList.remove('tour'); this.fade.classList.remove('on'); return; }
      app.set({ h: q.h, weather: q.weather || 'clear', play: false, instant: true }); this.pose(q, 0); this.st = 'load'; this.t = 0; this.u = 0; return; }
    if (this.st === 'load') { this.pose(q, 0); if (this.t < .5 || (!this.loaded() && this.t < 12)) return; this.cap.querySelector('h2').textContent = q.name; this.cap.querySelector('h3').textContent = q.he; this.cap.querySelector('p').textContent = q.sub; this.cap.classList.add('on'); this.fade.classList.remove('on'); this.st = 'play'; this.t = 0; this.shown = q; }
    if (this.st === 'play') { this.u = Math.min(1, this.t / q.s); this.pose(q, ease(this.u)); if (this.t > q.s - .6) this.go(this.i + 1); }
  }
}
