// Moving around: free flight and street-level walking, with collision against the real building meshes.
import * as THREE from 'three/webgpu';
const EYE = 1.7, R = .45, UP = new THREE.Vector3(0, 1, 0), DOWN = new THREE.Vector3(0, -1, 0), clamp = (v, a, b) => Math.min(b, Math.max(a, v));
export class Controls {
  constructor(app, el, ui) {
    Object.assign(this, { app, el, cam: app.cam, tiles: app.tiles, mode: 'fly', k: new Set(), mul: 1, vel: new THREE.Vector3(), ray: new THREE.Raycaster(), touch: new Map(), pinch: [0, 0] });
    const coarse = matchMedia('(pointer: coarse)').matches;
    ui.innerHTML = `<div id="bar2"><button id="mode"></button><button id="drive">Drive a car</button><button id="tourb">Take the tour</button><button id="help" aria-label="Show controls">?</button></div><div id="keys">${coarse ? '<p><b>One finger</b> look around</p><p><b>Two fingers</b> drag up or down to move forward or back, sideways to strafe</p>' : '<p><b>Click</b> then move the mouse, or <b>drag</b>, to look. <b>Esc</b> frees the mouse</p><p><b>Click a building</b> to see what it is, <kbd>/</kbd> to search</p><p><kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd> or arrow keys to move, <kbd>Shift</kbd> faster</p><p><kbd>E</kbd> up, <kbd>Q</kbd> down, <b>wheel</b> flying speed</p><p><kbd>F</kbd> switch between flying and walking</p><p><kbd>1</kbd> to <kbd>5</kbd> jump to a viewpoint, <kbd>T</kbd> time and weather</p>'}</div><div id="keysd">${coarse ? '<p><b>Buttons</b> steer, gas, brake and reverse</p><p><b>Drag</b> to look around the car</p>' : '<p><kbd>W</kbd> gas, <kbd>S</kbd> brake, then reverse</p><p><kbd>A</kbd><kbd>D</kbd> steer, <kbd>Space</kbd> handbrake</p><p><b>Mouse</b> looks around the car, <b>wheel</b> nearer or farther</p><p><kbd>R</kbd> back onto the street, <kbd>F</kbd> get out</p><p>A game controller works too</p>'}</div>`; this.keysd = ui.querySelector('#keysd'); 
    const drv = this.drv = ui.querySelector('#drive'); drv.onclick = () => { drv.blur(); this.drive(); }; this.btn = ui.querySelector('#mode'); this.keys = ui.querySelector('#keys'); this.btn.onclick = () => { this.toggle(); this.btn.blur(); }; ui.querySelector('#help').onclick = e => { this.keys.classList.toggle('off'); this.keysd.classList.toggle('off', this.keys.classList.contains('off')); e.currentTarget.blur(); }; ui.querySelector('#tourb').onclick = e => { e.currentTarget.blur(); app.tour?.start(); }; this.label();
    let id = null, moved = 0;
    el.addEventListener('pointerdown', e => {
      if (e.pointerType === 'touch') { this.touch.set(e.pointerId, [e.clientX, e.clientY]); el.setPointerCapture(e.pointerId); return; }
      app.find?.stop(); if (e.button === 0 && document.pointerLockElement === el) app.find?.click(innerWidth / 2, innerHeight / 2);
      if (e.button === 0 && document.pointerLockElement !== el) { id = e.pointerId; moved = 0; el.setPointerCapture(id); }
    });
    el.addEventListener('pointermove', e => {
      if (e.pointerType === 'touch') { const p = this.touch.get(e.pointerId); if (!p) return; const dx = e.clientX - p[0], dy = e.clientY - p[1]; p[0] = e.clientX; p[1] = e.clientY; if (this.touch.size === 1) this.look(-dx * 1.6, -dy * 1.6); else { this.pinch[0] = clamp(this.pinch[0] + dx / 120, -1, 1); this.pinch[1] = clamp(this.pinch[1] - dy / 120, -1, 1); } return; }
      if (document.pointerLockElement === el) this.look(e.movementX, e.movementY); else if (e.pointerId === id) { moved += Math.abs(e.movementX) + Math.abs(e.movementY); this.look(-e.movementX * 1.4, -e.movementY * 1.4); }
    });
    const end = e => { if (e.pointerType === 'touch') { this.touch.delete(e.pointerId); if (this.touch.size < 2) this.pinch = [0, 0]; return; } if (e.pointerId === id) { id = null; if (e.type === 'pointerup' && moved < 5) { app.find?.click(e.clientX, e.clientY); el.requestPointerLock()?.catch?.(() => { }); } } };
    el.addEventListener('pointerup', end); el.addEventListener('pointercancel', end);
    el.addEventListener('wheel', e => { e.preventDefault(); if (this.mode === 'drive') { app.drive.zoom(Math.exp(e.deltaY * .0009)); return; } this.mul = clamp(this.mul * Math.exp(-e.deltaY * .0012), .15, 8); }, { passive: false });
    addEventListener('keydown', e => { if (app.tour?.on) return; // physical keys, so WASD works on every keyboard layout
      if (e.ctrlKey || e.metaKey || e.altKey || /INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) return; if (/^(Arrow|Space)/.test(e.code)) e.preventDefault(); this.k.add(e.code); if (e.repeat) return; if (/^(Key[WASDEQC]|Arrow|Space)/.test(e.code)) app.find?.stop(); if (e.code === 'Slash') { e.preventDefault(); this.k.delete(e.code); document.exitPointerLock?.(); app.find?.focus(); return; }
      if (e.code === 'KeyF') this.toggle(); if (e.code === 'KeyR' && this.mode === 'drive') app.drive.reset(); const n = ['Digit1', 'Digit2', 'Digit3', 'Digit4', 'Digit5'].indexOf(e.code); if (n >= 0) { this.mode = 'fly'; this.vel.set(0, 0, 0); app.view(['skyline', 'rothschild', 'beach', 'jaffa', 'ayalon'][n]); this.label(); }
      if (e.code === 'BracketLeft' || e.code === 'BracketRight') app.set({ h: (app.state.h + (e.code === 'BracketRight' ? .5 : 23.5)) % 24 });
    });
    addEventListener('keyup', e => this.k.delete(e.code)); addEventListener('blur', () => this.k.clear()); document.addEventListener('pointerlockchange', () => this.k.clear());
  }
  drive() { if (this.mode === 'drive') return; if (this.app.drive.start()) { this.mode = 'drive'; this.label(); } else { this.drv.textContent = 'No street here, move closer to a street'; setTimeout(() => { this.drv.textContent = 'Drive a car'; }, 2500); } }
  label() { this.btn.textContent = this.mode === 'drive' ? 'Get out of the car' : this.mode === 'fly' ? 'Walk at street level' : 'Fly'; }
  look(dx, dy) { if (this.mode === 'drive') return this.app.drive.look(dx, dy); const r = this.cam.rotation, s = .0022 * this.cam.fov / 60; r.y -= dx * s; r.x = clamp(r.x - dy * s, -1.55, 1.55); }
  near(p, r = 40) { const L = []; for (const t of this.tiles.T.values()) if (t.st === 2 && Math.abs(p.x - t.cx) < 256 + r && Math.abs(p.z - t.cz) < 256 + r) L.push(t); return L; }
  hit(o, d, far, key) { this.ray.set(o, d); this.ray.near = 0; this.ray.far = far; return this.ray.intersectObjects(this.near(o, Math.min(far, 60)).map(t => t[key]).filter(Boolean), false)[0]; }
  // per-frame tests use only the triangles within 80 m, copied out of the tile meshes when the camera has moved 30 m
  local(key, p) {
    const C = this.cache ||= {}, T = this.near(p, 80).filter(t => t[key]), sig = T.map(t => t.key).join(); let c = C[key]; if (c && c.sig === sig && Math.hypot(c.x - p.x, c.z - p.z) < 30) return c.m;
    const P = []; for (const t of T) { const m = t[key], a = m.geometry.attributes.position.array, I = m.geometry.index.array, k = [m.scale.x / 32767, m.scale.y / 32767, m.scale.z / 32767], w = m.position, x0 = (p.x - 80 - w.x) / k[0], x1 = (p.x + 80 - w.x) / k[0], z0 = (p.z - 80 - w.z) / k[2], z1 = (p.z + 80 - w.z) / k[2];
      const n = t.sw.find(s => s[0] === m)[1]; for (let i = 0; i < n; i += 3) { const q = I[i] * 4, r = I[i + 1] * 4, s = I[i + 2] * 4, xa = a[q], xb = a[r], xc = a[s]; if ((xa < x0 && xb < x0 && xc < x0) || (xa > x1 && xb > x1 && xc > x1)) continue; const za = a[q + 2], zb = a[r + 2], zc = a[s + 2]; if ((za < z0 && zb < z0 && zc < z0) || (za > z1 && zb > z1 && zc > z1)) continue; for (const v of [q, r, s]) P.push(a[v] * k[0] + w.x, a[v + 1] * k[1] + w.y, a[v + 2] * k[2] + w.z); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); c = C[key] = { sig, x: p.x, z: p.z, m: new THREE.Mesh(g) }; return c.m;
  }
  fast(o, d, far, key) { if (key === 'bm' && far > 45) return this.hit(o, d, far, key); this.ray.set(o, d); this.ray.near = 0; this.ray.far = far; return this.ray.intersectObject(this.local(key, o), false)[0]; }
  floor(p) { const h = this.fast(new THREE.Vector3(p.x, p.y + .6, p.z), DOWN, 2000, 'gm'); return h ? h.point.y : null; } // bridge decks and pavements are one mesh: the first surface under the feet counts
  open(x, z) { const o = new THREE.Vector3(x, 700, z); return this.hit(o, DOWN, 1000, 'gm') && !this.hit(o, DOWN, 1000, 'bm'); }
  toggle() {
    if (this.mode === 'drive') { this.mode = this.app.drive.out(); this.vel.set(0, 0, 0); this.label(); return true; }
    if (this.mode === 'walk') { this.mode = 'fly'; this.vel.set(0, 0, 0); this.label(); return true; }
    const c = this.cam.position; let s = null; for (let r = 0; r <= 160 && !s; r += r < 40 ? 5 : 12) for (let a = 0, n = r ? 10 : 1; a < n; a++) { const x = c.x + Math.cos(a / n * 6.283) * r, z = c.z + Math.sin(a / n * 6.283) * r; if (this.open(x, z)) { s = [x, z]; break; } }
    if (!s) { this.btn.textContent = 'No street here, move closer to land'; setTimeout(() => this.label(), 2500); return false; }
    c.x = s[0]; c.z = s[1]; c.y = this.hit(new THREE.Vector3(c.x, 700, c.z), DOWN, 1000, 'gm').point.y + EYE; this.cam.rotation.x = clamp(this.cam.rotation.x, -.1, .25); this.mode = 'walk'; this.vel.set(0, 0, 0); this.label(); return true;
  }
  update(dt) {
    const D = this.app.drive; if (this.mode === 'drive') return D.update(dt); if (D?.on) { D.end(); this.label(); } // a jump to another place leaves the car
    const k = this.k, on = (...c) => c.some(q => k.has(q)) ? 1 : 0, f = on('KeyW', 'ArrowUp') - on('KeyS', 'ArrowDown') + this.pinch[1], s = on('KeyD', 'ArrowRight') - on('KeyA', 'ArrowLeft') + this.pinch[0], u = this.mode === 'fly' ? on('KeyE', 'Space') - on('KeyQ', 'KeyC') : 0;
    const c = this.cam, p = c.position, run = on('ShiftLeft', 'ShiftRight'), walk = this.mode === 'walk', want = new THREE.Vector3(); if (!f && !s && !u && this.vel.lengthSq() < 1e-4 && !walk) return;
    const dir = c.getWorldDirection(new THREE.Vector3()); if (walk) dir.setY(0).normalize(); const side = new THREE.Vector3(Math.cos(c.rotation.y), 0, -Math.sin(c.rotation.y)); want.addScaledVector(dir, f).addScaledVector(side, s).addScaledVector(UP, u); if (want.lengthSq() > 1) want.normalize();
    const g = this.tiles.height(p.x, p.z), v = walk ? (run ? 9 : 3.2) : clamp((p.y - g) * .7, 9, 420) * this.mul * (run ? 4 : 1); want.multiplyScalar(v); this.vel.lerp(want, 1 - Math.exp(-dt * (walk ? 12 : 5)));
    const m = this.vel.clone().multiplyScalar(dt);
    for (let i = 0; i < 3 && m.lengthSq() > 1e-10; i++) { // slide along walls and roofs
      const L = m.length(), d = m.clone().divideScalar(L), pad = walk ? R : 1.5, o = walk ? new THREE.Vector3(p.x, p.y - .7, p.z) : p, h = this.fast(o, d, L + pad, 'bm'); if (!h) break;
      const n = h.face.normal.clone(); if (walk) n.setY(0); if (n.lengthSq() < 1e-6) break; n.normalize(); const into = m.dot(n); if (into >= 0) break; const room = Math.max(0, h.distance - pad) * -d.dot(n); m.addScaledVector(n, -into - Math.min(room, -into)); this.vel.addScaledVector(n, -Math.min(0, this.vel.dot(n))); if (i === 2) m.set(0, 0, 0);
    }
    if (walk) { const q = p.clone().add(m), y = this.floor(q); if (y === null || y < -.55) { this.vel.set(0, 0, 0); } /* wading ends at the knees */ else { const o = this.app.drive?.roads.out(q.x, q.z, R); p.x = o ? o[0] : q.x; p.z = o ? o[1] : q.z; } const t = (y ?? p.y - EYE) + EYE; p.y += (t - p.y) * (1 - Math.exp(-dt * 14)); }
    else { p.add(m); const w = this.app.world, o = w.R.off, s = w.R.key === 'tlv' ? 1 : -1e9; /* as far as the country reaches */ p.x = clamp(p.x, -13500 - o.x, 85000 - o.x); p.z = clamp(p.z, -31500 - o.z, 75000 - o.z); p.y = clamp(p.y, Math.max(s, this.tiles.height(p.x, p.z)) + 1.5, 5000); }
  }
}
