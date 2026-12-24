// One failed download must not stop the city: this site's own files are asked for again, up to three times, after a server error or a lost connection.
const plain = globalThis.fetch.bind(globalThis), wait = ms => new Promise(r => setTimeout(r, ms));
globalThis.fetch = async (what, how) => {
  const u = new URL(what?.url || what, globalThis.location.href), get = (how?.method || what?.method || 'GET') === 'GET'; if (!get || u.origin !== globalThis.location.origin) return plain(what, how);
  for (let k = 0; ; k++) { let r, e; try { r = await plain(what, how); } catch (x) { e = x; } if (k === 3 || e?.name === 'AbortError' || (r && r.status < 500 && r.status !== 429)) { if (r) return r; throw e; } await wait(400 * 2 ** k * (.75 + Math.random() * .5)); }
};
