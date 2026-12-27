// raw tiles -> vertex-cache optimised, simplified LOD, meshopt-compressed .bin tiles
import { MeshoptEncoder as E, MeshoptSimplifier as S } from 'meshoptimizer';
import fs from 'node:fs'; import path from 'node:path'; import { Worker, isMainThread, workerData, parentPort } from 'node:worker_threads'; import zlib from 'node:zlib';
const OPEN = process.env.TLV_OPEN === '1', JLM = process.env.TLV_CITY === 'jlm' ? 1 : 0, WORK = (OPEN ? 'data/work_open' : 'data/work') + (JLM ? '_jlm' : ''), RAW = WORK + '/raw', OUT = (OPEN ? 'data/site_open/tiles' : 'public/tiles') + (JLM ? '/jlm' : ''); // open: see config.py
const T = { '<i2': Int16Array, int16: Int16Array, int8: Int8Array, uint16: Uint16Array, uint32: Uint32Array, float32: Float32Array };
const bytes = a => new Uint8Array(a.buffer, a.byteOffset, a.byteLength);
function pack(file, far) {
  const b = fs.readFileSync(path.join(far ? WORK + '/raw_far' : RAW, file)), ab = b.buffer.slice(b.byteOffset, b.byteOffset + b.length); const n = new DataView(ab).getUint32(0, true), meta = JSON.parse(new TextDecoder().decode(new Uint8Array(ab, 4, n)));
  let o = 4 + n; const A = {}; for (const [k, [t, c, l]] of Object.entries(meta.a)) { A[k] = new T[t](ab, o, c * l); o += A[k].byteLength; o += (4 - o % 4) % 4; }
  const chunks = [], H = { i: meta.i, j: meta.j, c: meta.c, top: meta.top, lo: meta.lo, hi: meta.hi, graph: meta.graph, walks: meta.walks, far: meta.far, gb: meta.gb, b: {} }; let at = 0;
  const add = (k, u8, info) => { H.b[k] = { o: at, l: u8.length, ...info }; chunks.push(u8); at += u8.length; const p = (4 - at % 4) % 4; if (p) { chunks.push(new Uint8Array(p)); at += p; } };
  const vtx = (k, u8, count, stride) => add(k, E.encodeVertexBuffer(u8, count, stride), { n: count, s: stride });
  const idx = (k, a) => add(k, E.encodeIndexBuffer(bytes(a), a.length, 4), { n: a.length });
  const mesh = (pre, attrs, index, posKey, scale, lods) => {
    const [remap, unique] = E.reorderMesh(index, true, true); const re = (a, c) => { const r = new a.constructor(unique * c); for (let i = 0; i < remap.length; i++) if (remap[i] !== 0xffffffff) for (let k = 0; k < c; k++) r[remap[i] * c + k] = a[i * c + k]; return r; };
    for (const [k, c] of attrs) A[k] = re(A[k], c);
    for (const [k, c] of attrs) vtx(k, bytes(A[k]), unique, c * A[k].BYTES_PER_ELEMENT);
    idx(pre + '0', index); const f = new Float32Array(unique * 3); for (let i = 0; i < unique; i++) for (let c = 0; c < 3; c++) f[i * 3 + c] = A[posKey][i * 4 + c] * scale[c];
    for (const [name, err, ratio, flags] of lods) { const [s] = S.simplify(index, f, 3, Math.floor(index.length * ratio / 3) * 3, err, flags); const c = new Uint32Array(s); if (c.length) E.reorderMesh(c, true, false) && 0; idx(name, new Uint32Array(s)); }
  };
  if (A.bpos) mesh('bi', [['bpos', 4], ['bnor', 4], ['buv', 4]], A.bidx, 'bpos', [1 / 64, 1 / 64, 1 / 64], far ? [] : [['bi1', 1.5, .3, ['ErrorAbsolute', 'Prune']]]);
  if (A.gpos) mesh('gi', [['gpos', 4]], A.gidx, 'gpos', [1 / 64, 1 / 128, 1 / 64], [['gi1', 1.0, .2, ['ErrorAbsolute', 'LockBorder', 'Prune']]]);
  for (const k of ['det', 'props', 'trees', 'lamps', 'sig', 'dem', 'fin']) if (A[k]?.length) add(k, bytes(A[k]), { n: A[k].length, c: meta.a[k][1] });
  const h = new TextEncoder().encode(JSON.stringify(H)), pad = (4 - h.length % 4) % 4, head = new Uint8Array(4 + h.length + pad).fill(32); new DataView(head.buffer).setUint32(0, h.length + pad, true); head.set(h, 4);
  const buf = Buffer.concat([head, ...chunks]); if (far) return buf; const gz = zlib.gzipSync(buf, { level: 7 }); fs.writeFileSync(path.join(OUT, `${meta.i}_${meta.j}.bin`), gz);
  return { k: [meta.i, meta.j], top: meta.top ?? 0, size: gz.length, mem: buf.length, t0: (H.b.bi0?.n ?? 0) / 3, t1: (H.b.bi1?.n ?? 0) / 3, g0: (H.b.gi0?.n ?? 0) / 3, g1: (H.b.gi1?.n ?? 0) / 3 };
}
if (isMainThread) {
  const F = fs.readdirSync(WORK + '/raw_far').map(f => { const [n, i, j] = f.slice(0, -4).split('_'), S = n === 'm' ? 512 : 1024; return { f, x: (+i + .5) * S, y: (+j + .5) * S, kb: fs.statSync(WORK + '/raw_far/' + f).size / 1024, n }; }); // far layer: spatial bundles of ~10 MB raw, nearest to the centre first
  F.sort((a, b) => (a.n < b.n) - (a.n > b.n) || Math.hypot(a.x, a.y) - Math.hypot(b.x, b.y)); const Bn = []; let cur = null; for (const q of F) { if (!cur || cur.kb > 9000) Bn.push(cur = { kb: 0, L: [] }); cur.L.push(q.f); cur.kb += q.kb; }
  fs.mkdirSync(path.join(OUT, 'far'), { recursive: true }); for (const f of fs.readdirSync(path.join(OUT, 'far'))) fs.unlinkSync(path.join(OUT, 'far', f));
  let fkb = 0; await Promise.all(Bn.map((b, n) => new Promise((ok, no) => { const k = new Worker(new URL(import.meta.url), { workerData: { far: b.L, out: path.join(OUT, 'far', n + '.bin') } }); k.on('message', m => { fkb += m; }); k.on('error', no); k.on('exit', ok); }))); fs.writeFileSync(path.join(OUT, 'far.json'), JSON.stringify({ n: Bn.length, cells: F.length })); console.log('far bundles', Bn.length, 'cells', F.length, 'gz MB', (fkb / 1e6).toFixed(1));
  const only = JSON.parse(fs.readFileSync(WORK + '/tiles.json')).map(k => k.join('_') + '.raw'); for (const f of fs.existsSync(OUT) ? fs.readdirSync(OUT) : []) if (/^-?\d+_-?\d+\.bin$/.test(f) && !only.includes(f.replace('.bin', '.raw'))) fs.unlinkSync(path.join(OUT, f)); fs.mkdirSync(OUT, { recursive: true }); const W = Math.min(10, only.length); let done = [];
  await Promise.all(Array.from({ length: W }, (_, w) => new Promise((ok, no) => { const k = new Worker(new URL(import.meta.url), { workerData: only.filter((_, i) => i % W === w) }); k.on('message', m => done.push(...m)); k.on('error', no); k.on('exit', ok); })));
  fs.writeFileSync(path.join(OUT, 'manifest.json'), JSON.stringify({ size: 512, tiles: done.map(d => ({ k: d.k, top: Math.round(d.top), kb: Math.round(d.size / 1024) })) }));
  const s = k => done.reduce((a, d) => a + d[k], 0); console.log('tiles', done.length, 'gz MB', (s('size') / 1e6).toFixed(1), 'bldg tris', s('t0'), '->', s('t1'), 'ground tris', s('g0'), '->', s('g1'));
} else { await E.ready; await S.ready; if (workerData.far) { const P = workerData.far.flatMap(f => { const b = pack(f, true), n = Buffer.alloc(4); n.writeUInt32LE(b.length); return [n, b]; }), z = zlib.gzipSync(Buffer.concat(P), { level: 7 }); fs.writeFileSync(workerData.out, z); parentPort.postMessage(z.length); } else parentPort.postMessage(workerData.map(f => pack(f))); }
