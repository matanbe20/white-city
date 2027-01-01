// Time, date, weather and graphics panel
import { sunDirection, localDate } from './sun.js';
const NAMES = { clear: 'Clear', overcast: 'Overcast', rain: 'Rain', fog: 'Haze' }, Q = { auto: 'Auto', low: 'Low', medium: 'Medium', high: 'High', ultra: 'Ultra' };
export const clock = h => { const m = Math.round(((h % 24) + 24) % 24 * 60) % 1440, H = m / 60 | 0; return `${H}:${String(m % 60).padStart(2, '0')}`; };
export function sunTimes(y, m, d) { const alt = h => sunDirection(localDate(y, m, d, h)).alt + .01454, find = (a, b, up) => { for (let i = 0; i < 22; i++) { const c = (a + b) / 2; (alt(c) > 0) === up ? b = c : a = c; } return (a + b) / 2; }; return [find(3, 12.5, true), find(12.5, 22, false)]; }
export class Panel {
  constructor(app, el) {
    Object.assign(this, { app, el, key: '' });
    el.innerHTML = `<button id="chip" aria-expanded="false" aria-controls="set"></button><section id="set" aria-label="Time, weather and graphics" hidden>
<div class="row"><label for="time">Time</label><output id="clock" for="time"></output></div><input id="time" type="range" min="0" max="23.95" step="0.05"><p id="sun"></p>
<div class="two"><button id="run" aria-pressed="false">Run the day</button><button id="now">Local time now</button></div>
<div class="row"><label for="date">Date</label><input id="date" type="date" min="1990-01-01" max="2060-12-31" required></div>
<fieldset><legend>Weather</legend><div class="seg">${Object.entries(NAMES).map(([k, v]) => `<label><input type="radio" name="wx" value="${k}"><span>${v}</span></label>`).join('')}</div></fieldset>
<div class="row"><label for="gfx">Graphics</label><select id="gfx">${Object.entries(Q).map(([k, v]) => `<option value="${k}">${v}</option>`).join('')}</select></div><label class="tick"><input type="checkbox" id="cine"><span>Camera effects (light shafts, motion blur, color grade)</span></label><p id="fps"></p>
<fieldset id="plans"><legend>Future projects</legend><label class="tick"><input type="checkbox" id="vc"><span>Vertical City, Ramat Gan</span></label></fieldset></section>`;
    const $ = this.$ = s => el.querySelector(s); $('#chip').onclick = () => { this.toggle(); $('#chip').blur(); };
    $('#time').oninput = e => app.set({ h: +e.target.value, play: false }); $('#time').onchange = e => e.target.blur(); $('#run').onclick = e => { app.set({ play: !app.state.play }); e.currentTarget.blur(); };
    $('#now').onclick = e => { const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: 'Asia/Jerusalem', hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric' }).formatToParts(new Date()).map(x => [x.type, +x.value])); app.set({ y: p.year, m: p.month, d: p.day, h: p.hour + p.minute / 60, play: false }); e.currentTarget.blur(); };
    $('#date').onchange = e => { if (!e.target.validity.valid || !e.target.value) { this.key = ''; return; } const [y, m, d] = e.target.value.split('-').map(Number); app.set({ y, m, d }); };
    el.addEventListener('change', e => { if (e.target.name === 'wx') { app.set({ weather: e.target.value }); e.target.blur(); } }); $('#gfx').onchange = e => { app.quality.set(e.target.value); e.target.blur(); };
    addEventListener('keydown', e => { if (e.ctrlKey || e.metaKey || e.altKey || e.repeat || /INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) { if (e.code === 'Escape' && el.contains(e.target)) e.target.blur(); return; } if (e.code === 'KeyT') { document.exitPointerLock?.(); this.toggle(); } });
    const vc = $('#vc'), KEY = 'future'; try { vc.checked = localStorage.getItem(KEY) === '1'; } catch { /* private window */ } if (new URLSearchParams(location.search).has('future')) vc.checked = true; if (vc.checked) app.world.future(true); vc.onchange = () => { app.world.future(vc.checked); try { localStorage.setItem(KEY, vc.checked ? '1' : '0'); } catch { /* same */ } vc.blur(); };
    const ci = $('#cine'); try { ci.checked = localStorage.getItem('camera') !== '0'; } catch { ci.checked = true; } app.camera = ci.checked; ci.onchange = () => { app.camera = ci.checked; try { localStorage.setItem('camera', ci.checked ? '1' : '0'); } catch { /* same */ } ci.blur(); };
    app.quality.onchange = () => { this.key = ''; }; this.f = 0;
  }
  toggle(on = this.$('#set').hidden) { this.$('#set').hidden = !on; this.$('#chip').setAttribute('aria-expanded', on); this.key = ''; }
  update(dt) { // runs every frame, touches the page only when something changed
    const { app, $ } = this, s = app.state, q = app.quality, key = [Math.round(s.h * 60), s.weather, s.y, s.m, s.d, !!s.play, q.name, q.level].join(); this.f += dt;
    if (key !== this.key) {
      this.key = key; $('#chip').textContent = `${clock(s.h)}, ${NAMES[s.weather]}`; if ($('#set').hidden) return; $('#clock').textContent = clock(s.h); if (document.activeElement !== $('#time')) $('#time').value = s.h; $('#time').setAttribute('aria-valuetext', clock(s.h));
      const day = [s.y, s.m, s.d].join(); if (day !== this.day) { this.day = day; const [a, b] = sunTimes(s.y, s.m, s.d); $('#sun').textContent = `Sunrise ${clock(a)}, sunset ${clock(b)}`; $('#time').style.setProperty('--a', a / .2395 + '%'); $('#time').style.setProperty('--b', b / .2395 + '%'); }
      if (document.activeElement !== $('#date')) $('#date').value = [s.y, String(s.m).padStart(2, '0'), String(s.d).padStart(2, '0')].join('-'); $('#run').textContent = s.play ? 'Pause' : 'Run the day'; $('#run').setAttribute('aria-pressed', !!s.play); el(`input[value=${s.weather}]`, this.el).checked = true; $('#gfx').value = q.name;
    }
    if (this.f > .5 && !$('#set').hidden) { this.f = 0; const a = app.fps.slice(-60), m = a.reduce((x, y) => x + y, 0) / Math.max(1, a.length); $('#fps').textContent = `${m ? Math.round(1000 / m) : 0} fps${q.name === 'auto' ? `, using ${Q[q.level]}` : ''}`; }
  }
}
const el = (s, r) => r.querySelector(s);
