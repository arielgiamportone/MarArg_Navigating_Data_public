// Auditoría de la web: accesibilidad con axe-core (WCAG 2.1 A y AA y buenas prácticas), errores de consola, desborde
// horizontal en el teléfono, superficies táctiles chicas, peso y pedidos por página. Uso, con la web servida en local:
//   (cd web && python3 -m http.server 8765) & npm install axe-core@4 && node scripts/auditar_web.js http://localhost:8765/
// Deja resultado.json en la carpeta actual.
const { chromium } = require('playwright'); const fs = require('fs');
const AXE = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
const RUTAS = ['', 'resumen', 'historia', 'puertos', 'puertos/mar-del-plata', 'especies', 'especies/langostino', 'flotas', 'flotas/poteros',
  'buques', 'buques/m03081', 'cuotas', 'esfuerzo', 'milla201', 'calamar', 'langostino', 'exportaciones', 'pronostico', 'pronostico/total-total', 'datos'];
const BASE = process.argv[2] || 'http://localhost:8765/';
(async () => {
  const b = await chromium.launch(); const out = [];
  for (const [modo, ctxo] of [['escritorio', { viewport: { width: 1280, height: 900 } }], ['celular', { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true }]]) {
    for (const tema of ['light', 'dark']) {
      if (modo === 'celular' && tema === 'dark') continue;
      const ctx = await b.newContext({ ...ctxo, colorScheme: tema });
      for (const r of RUTAS) {
        const p = await ctx.newPage(); const err = []; let bytes = 0, reqs = 0;
        p.on('pageerror', (x) => err.push(x.message)); p.on('console', (m) => m.type() === 'error' && err.push(m.text()));
        p.on('response', async (res) => { reqs++; try { const l = res.headers()['content-length']; bytes += l ? +l : (await res.body()).length; } catch {} });
        const t0 = Date.now(); await p.goto(BASE + '?a=' + Date.now() + '#/' + r, { waitUntil: 'networkidle' }); const t = Date.now() - t0;
        await p.waitForTimeout(800);
        const info = await p.evaluate(() => ({ desborde: document.documentElement.scrollWidth - document.documentElement.clientWidth,
          h1: document.querySelectorAll('h1').length, imgSinAlt: [...document.querySelectorAll('img')].filter((i) => !i.hasAttribute('alt')).length,
          toques: [...document.querySelectorAll('a,button,input,select')].filter((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.height < 24 && getComputedStyle(e).display !== 'inline'; }).length }));
        await p.addScriptTag({ content: AXE });
        const ax = await p.evaluate(async () => { const r = await axe.run(document, { resultTypes: ['violations'], runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'best-practice'] });
          return r.violations.map((v) => ({ id: v.id, impacto: v.impact, n: v.nodes.length, ej: v.nodes.slice(0, 2).map((x) => x.target.join(' ')).join(' | ') })); });
        out.push({ modo, tema, ruta: r || 'inicio', ms: t, kb: Math.round(bytes / 1024), reqs, errores: err, ...info, axe: ax });
        await p.close();
      }
      await ctx.close();
    }
  }
  fs.writeFileSync('resultado.json', JSON.stringify(out, null, 1)); await b.close();
})();
