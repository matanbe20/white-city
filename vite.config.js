import { defineConfig } from 'vite';
// SITE_BASE: folder the site is served from. A published site leaves public/ out: tools/publish.mjs adds the open-data tiles instead.
const site = process.env.SITE_BASE, open = { name: 'open-data-credits', transformIndexHtml: h => site ? h.replace(' Tel Aviv-Yafo Municipality GIS,', '').replace('Some heights outside Tel Aviv are estimates.', 'Many heights are estimates.') : h };
export default defineConfig(() => ({ base: site || '/', plugins: [open], server: { port: 5179, strictPort: true, watch: { ignored: ['**/data/**', '**/public/tiles/**', '**/.venv/**', '**/shots/**', '**/dist/**'] } }, preview: { port: 5180, strictPort: true }, build: { target: 'esnext', chunkSizeWarningLimit: 4000, copyPublicDir: !site }, worker: { format: 'es' } }));
