// NOAA solar position. Input: JS Date (UTC instant). Frame: x east, y up, z south.
const R = Math.PI / 180;
export function sunDirection(date, lat = 32.0781, lon = 34.7742) {
  const jd = date.getTime() / 864e5 + 2440587.5, t = (jd - 2451545) / 36525;
  const L = (280.46646 + t * (36000.76983 + t * 3.032e-4)) % 360, M = 357.52911 + t * (35999.05029 - 1.537e-4 * t), e = 0.016708634 - t * 4.2037e-5;
  const C = Math.sin(M * R) * (1.914602 - t * 0.004817) + Math.sin(2 * M * R) * 0.019993 + Math.sin(3 * M * R) * 2.89e-4;
  const om = 125.04 - 1934.136 * t, lam = L + C - 0.00569 - 0.00478 * Math.sin(om * R), eps = 23.439291 - 0.0130042 * t + 0.00256 * Math.cos(om * R);
  const dec = Math.asin(Math.sin(eps * R) * Math.sin(lam * R)), y = Math.tan(eps / 2 * R) ** 2;
  const eq = 4 / R * (y * Math.sin(2 * L * R) - 2 * e * Math.sin(M * R) + 4 * e * y * Math.sin(M * R) * Math.cos(2 * L * R) - .5 * y * y * Math.sin(4 * L * R) - 1.25 * e * e * Math.sin(2 * M * R));
  const min = (date.getUTCHours() * 60 + date.getUTCMinutes() + date.getUTCSeconds() / 60 + eq + 4 * lon + 2880) % 1440, H = (min / 4 - 180) * R, f = lat * R;
  const alt = Math.asin(Math.sin(f) * Math.sin(dec) + Math.cos(f) * Math.cos(dec) * Math.cos(H));
  const az = Math.atan2(Math.sin(H), Math.cos(H) * Math.sin(f) - Math.tan(dec) * Math.cos(f)) + Math.PI; // clockwise from north
  return { alt, az, x: Math.sin(az) * Math.cos(alt), y: Math.sin(alt), z: -Math.cos(az) * Math.cos(alt) };
}
// wall-clock time in Tel Aviv -> UTC instant (handles DST through the Intl database)
export function localDate(y, mo, d, hours) {
  const guess = Date.UTC(y, mo - 1, d, 0, 0, 0) + hours * 36e5; const off = t => { const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: 'Asia/Jerusalem', hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', second: 'numeric' }).formatToParts(t).map(p => [p.type, +p.value])); return Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second) - Math.floor(t / 1000) * 1000; };
  return new Date(guess - off(guess - off(guess)));
}
