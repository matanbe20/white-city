import * as THREE from 'three/webgpu';
// A picture as a texture, decoded away from the page's own thread, top row first
export async function picture(url) { const r = await fetch(url); if (!r.ok) throw new Error(url + ': ' + r.status); const t = new THREE.Texture(await createImageBitmap(await r.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' })); t.flipY = false; t.needsUpdate = true; return t; }
