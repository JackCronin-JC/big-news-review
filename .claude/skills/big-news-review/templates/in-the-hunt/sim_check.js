// Runs the page's own model (the <script id="hunt-model"> and <script id="hunt-data"> blocks) for N draws.
// usage: node sim_check.js <page.html> [N]   -> prints JSON {N, playoff: {nick: percent}}
const fs = require('fs'), vm = require('vm');
const html = fs.readFileSync(process.argv[2], 'utf8');
const N = parseInt(process.argv[3] || '100000', 10);
const grab = id => { const m = html.match(new RegExp('<script[^>]*id="' + id + '"[^>]*>([\\s\\S]*?)</script>')); if (!m) throw new Error('no ' + id); return m[1]; };
const D = JSON.parse(grab('hunt-data'));
const ctx = { Math, Object, JSON }; ctx.globalThis = ctx; vm.createContext(ctx);
vm.runInContext(grab('hunt-model'), ctx);
const model = ctx.HuntModel.make(D);
const made = {}; Object.keys(D.teams).forEach(n => made[n] = 0);
for (let i = 0; i < N; i++) { const w = model.week(Math.random); Object.keys(w.inn).forEach(n => made[n]++); }
const out = {}; Object.keys(made).forEach(n => out[n] = +(100 * made[n] / N).toFixed(2));
console.log(JSON.stringify({ N, playoff: out }));
