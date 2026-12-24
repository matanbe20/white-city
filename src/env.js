// Shared uniforms: time, sun, weather. Every material reads these.
import { uniform } from 'three/tsl'; import { Vector3, Color } from 'three/webgpu';
export const U = {
  time: uniform(0), sun: uniform(new Vector3(0, 1, 0)), sunCol: uniform(new Color(1, 1, 1)), night: uniform(0), wet: uniform(0), rain: uniform(0), veil: uniform(0), haze: uniform(0.00006), skyBlue: uniform(1), skyCloud: uniform(1), skySat: uniform(1), con: uniform(1.3), sat: uniform(1.4), hazeH: uniform(420),
  horizon: uniform(new Color(.6, .7, .8)), glow: uniform(new Color(1, .7, .4)), hour: uniform(12), leaf: uniform(1), bloom: uniform(0), autumn: uniform(0), pick: uniform(-1), pickA: uniform(0), zenith: uniform(new Color(.2, .4, .8)),
};
export const BASE = import.meta.env.BASE_URL; // '/' in development, or the site's folder when built
