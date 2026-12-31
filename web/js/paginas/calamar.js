// Temporada de calamar Illex: desembarques acumulados por año, poteros dentro de la ZEE y en la alta mar, mapa,
// pronóstico y buques.
import { datos, num, ton, pct, esc, tablaPlegable, segmentado, mes, MESES } from "../util.js";
import { colores, lineas, lineaMensual } from "../graficos.js";
import { crearMapa, oscuro } from "../mapa.js";

const horas = (v) => (v == null ? "—" : `${num(v)} h`);

export async function render(main, { meta }) {
  const [c0, zee, series, pron] = await Promise.all([datos("calamar.json"), datos("zee_contorno.json"), datos("series.json"),
    datos("pronostico.json").catch(() => null)]);
  const d = c0.desembarques;
  const [aHasta, mHasta] = c0.datos_hasta.split("-").map(Number);
  const actual = String(aHasta), previo = String(aHasta - 1);
  const suma = (v, hasta = 12) => (v ?? []).slice(0, hasta).reduce((s, x) => s + (x ?? 0), 0);
  const tActual = suma(d[actual], mHasta), tPrevio = suma(d[previo], mHasta);
  const recientes = Object.keys(d).filter((a) => Number(a) >= 2014 && Number(a) < aHasta && d[a].every((x) => x != null));
  const promedio = MESES.map((_, i) => recientes.reduce((s, a) => s + d[a][i], 0) / recientes.length);
  const completos = Object.keys(d).filter((a) => d[a].every((x) => x != null));
  const record = completos.reduce((m, a) => (suma(d[a]) > suma(d[m]) ? a : m), completos[0]);
  const pico = d[actual].slice(0, mHasta).reduce((m, x, i, v) => ((x ?? 0) > (v[m] ?? 0) ? i : m), 0);
  const e = c0.esfuerzo;
  const anioE = (lista, a) => e.fechas.reduce((s, f, i) => s + (f.startsWith(a) ? (lista?.[i] ?? 0) : 0), 0);

  main.innerHTML = `
  <section class="portada"><h1>Temporada de calamar Illex</h1>
  <p class="bajada">Cómo viene la pesquería de calamar: lo que se desembarca mes a mes frente a otros años, cuánto pescan los
  poteros dentro de la ZEE y en la alta mar, dónde, y qué cabe esperar en los próximos meses.</p></section>
  <div class="kpis">
    <div class="kpi"><span class="etq">Desembarcado en ${actual}, enero a ${mes(c0.datos_hasta, true).split(" ")[0]}</span><span class="val">${ton(tActual)}</span>
      <span class="det">${tPrevio ? `${pct((tActual / tPrevio - 1) * 100)} frente a ${previo} en los mismos meses` : ""}</span></div>
    <div class="kpi"><span class="etq">Mes más alto de ${actual}</span><span class="val" style="font-size:1.2rem">${mes(`${actual}-${String(pico + 1).padStart(2, "0")}`, true)}</span><span class="det">${ton(d[actual][pico])}</span></div>
    <div class="kpi"><span class="etq">Poteros argentinos en la ZEE, ${actual}</span><span class="val">${num(anioE(e.zee_argentina, actual))} h</span><span class="det">de pesca aparente (AIS)</span></div>
    <div class="kpi"><span class="etq">Poteros en la Milla 201, ${actual}</span><span class="val">${num(anioE(e.alta_mar, actual))} h</span><span class="det">todas las banderas, alta mar · <a href="#/milla201">ver</a></span></div>
  </div>
  <div class="rejilla r2">
    <section class="tarjeta"><h2>La temporada, acumulada</h2>
      <p class="nota">Toneladas desembarcadas acumuladas de enero a diciembre. Promedio de ${recientes[0]}-${recientes.at(-1)}; récord de la serie: ${record} (${ton(suma(d[record]))}).</p>
      <div class="grafico alto" id="g-acum" role="img" aria-label="Curvas de desembarque acumulado por año"></div><div id="t-acum"></div></section>
    <section class="tarjeta"><h2>Poteros dentro y fuera de la ZEE</h2>
      <p class="nota">Horas de pesca aparente por mes: poteros de bandera argentina en la ZEE y poteros de todas las banderas en la alta mar junto a la ZEE (Milla 201).</p>
      <div class="grafico alto" id="g-esf" role="img" aria-label="Líneas de horas de pesca de poteros por mes"></div><div id="t-esf"></div></section>
  </div>
  <section class="tarjeta seccion"><h2>Dónde pescan los poteros</h2>
    <div class="filtros" id="f-mapa"></div>
    <div class="mapa alto" id="mapa" role="region" aria-label="Mapa de horas de pesca de poteros"></div>
    <div class="leyenda" id="leyenda"></div>
    <p class="nota" id="hover" aria-live="polite">Línea continua: límite de la ZEE argentina. Pase el cursor o toque una celda.</p>
  </section>
  ${pron?.series?.["especie-calamar-illex"] ? `<section class="tarjeta seccion"><h2>Lo que viene: pronóstico a 12 meses</h2>
    <p class="nota">Modelo ${esc(pron.series["especie-calamar-illex"].nombre_modelo)}, con intervalo del 80 %. Como toda la pesquería, depende de las aperturas y cierres que decide el Consejo Federal Pesquero, que el modelo no conoce. <a href="#/pronostico/especie-calamar-illex">Cómo se evaluó</a>.</p>
    <div class="grafico alto" id="g-pron" role="img" aria-label="Serie mensual con pronóstico"></div></section>` : ""}
  <div class="rejilla r2 seccion">
    <section class="tarjeta"><h2>Poteros argentinos con más horas, ${c0.anio_referencia}</h2>
      <p class="nota">Varios conservan nombres chinos, pero son de matrícula argentina (MMSI 701, señal distintiva LW). El calamar no tiene cuota individual.</p><div id="t-arg"></div></section>
    <section class="tarjeta"><h2>Poteros con más horas en la alta mar, ${c0.anio_referencia}</h2>
      <p class="nota">Todas las banderas, en la franja de la Milla 201.</p><div id="t-alta"></div></section>
  </div>`;

  const c = colores();
  // acumulado
  const acum = (v) => { let s = 0; return v.map((x) => (x == null ? null : (s += x))); };
  const sActual = acum(d[actual].map((x, i) => (i < mHasta ? x : null)));
  const curvas = [
    { nombre: actual, valores: sActual, color: c.s1 },
    { nombre: previo, valores: acum(d[previo]), color: c.s2 },
    { nombre: `Promedio ${recientes[0]}-${recientes.at(-1)}`, valores: acum(promedio).map((x) => Math.round(x)), color: c.s3, punteada: true },
  ];
  if (record !== previo) curvas.push({ nombre: `${record} (récord)`, valores: acum(d[record]), color: c.cat[3] });
  lineas(main.querySelector("#g-acum"), { x: MESES, series: curvas });
  main.querySelector("#t-acum").innerHTML = tablaPlegable(["Mes", ...curvas.map((s) => ({ t: s.nombre, num: true }))],
    MESES.map((m, i) => [m, ...curvas.map((s) => num(s.valores[i]))]));
  // esfuerzo
  const sE = [];
  if (e.zee_argentina) sE.push({ nombre: "Poteros argentinos en la ZEE", valores: e.zee_argentina, color: c.s1 });
  if (e.alta_mar) sE.push({ nombre: "Poteros en la Milla 201", valores: e.alta_mar, color: c.s2 });
  const graf = lineas(main.querySelector("#g-esf"), { x: e.fechas, series: sE, formatoX: (v) => (v.endsWith("-01") ? v.slice(0, 4) : ""), etiquetaX: (v) => mes(v, true) });
  graf.setOption({ yAxis: { axisLabel: { formatter: (v) => (v >= 1000 ? `${num(v / 1000)} mil h` : `${num(v)} h`) } },
    tooltip: { formatter: (ps) => `<b>${mes(ps[0].axisValue, true)}</b><br>` + ps.map((p) => `${p.marker} ${esc(p.seriesName)}: <b>${horas(p.value)}</b>`).join("<br>") } });
  const anios = [...new Set(e.fechas.map((f) => f.slice(0, 4)))];
  main.querySelector("#t-esf").innerHTML = tablaPlegable(["Año", { t: "Desembarque (t)", num: true }, ...sE.map((s) => ({ t: s.nombre, num: true }))],
    anios.map((a) => [a, num(suma(d[a])), ...sE.map((s) => num(anioE(s.valores, a)))]));
  // mapa
  const rampa = oscuro() ? [...c.seq].reverse() : c.seq;
  const mapa = crearMapa(main.querySelector("#mapa"), { centro: [-45, -61], zoom: 5, extra: ' · Pesca aparente: <a href="https://globalfishingwatch.org">Global Fishing Watch</a> (CC BY-NC 4.0) · ZEE: MarineRegions' });
  for (const anillo of zee.anillos) L.polyline(anillo.map(([lon, lat]) => [lat, lon]), { color: c.texto, weight: 1.5, opacity: 0.8, interactive: false }).addTo(mapa);
  const aniosG = Object.keys(c0.grillas);
  let anioG = aniosG.includes(String(c0.anio_referencia)) ? String(c0.anio_referencia) : aniosG.at(-1), region = -1, capa = null, indice = new Map();
  const hover = main.querySelector("#hover");
  function pintar() {
    const celdas = new Map();
    for (const [lat, lon, r, hs, b] of c0.grillas[anioG] ?? []) {
      if (region >= 0 && r !== region) continue;
      const k = `${lat.toFixed(1)},${lon.toFixed(1)}`;
      const x = celdas.get(k) ?? { lat, lon, horas: 0, buques: 0, r };
      x.horas += hs; x.buques = Math.max(x.buques, b); celdas.set(k, x);
    }
    const cortes = [1, 10, 100, 1000];
    const color = (v) => { const i = cortes.findIndex((k) => v < k); return rampa[i === -1 ? 4 : i]; };
    capa?.remove();
    capa = L.layerGroup([...celdas.values()].map((x) => L.rectangle([[x.lat, x.lon], [x.lat + 0.1, x.lon + 0.1]], { stroke: false, fillColor: color(x.horas), fillOpacity: 0.85, interactive: false }))).addTo(mapa);
    indice = celdas;
    main.querySelector("#leyenda").innerHTML = `<span>Horas de poteros por celda, ${anioG}:</span>` + ["< 1", "1–10", "10–100", "100–1.000", "≥ 1.000"].map((t, i) => `<span><i style="background:${rampa[i]}"></i>${t}</span>`).join("");
  }
  const buscar = (ll) => {
    const k = `${(Math.floor(ll.lat * 10 + 1e-9) / 10).toFixed(1)},${(Math.floor(ll.lng * 10 + 1e-9) / 10).toFixed(1)}`;
    const x = indice.get(k);
    hover.textContent = x ? `Celda ${Math.abs(x.lat).toFixed(1)}° S, ${Math.abs(x.lon).toFixed(1)}° O (${x.r === 0 ? "ZEE, poteros argentinos" : "alta mar, todas las banderas"}): ${num(x.horas, 1)} horas, hasta ${num(x.buques)} buques.` : "Sin poteros registrados en esa celda.";
  };
  mapa.on("mousemove", (ev) => buscar(ev.latlng));
  mapa.on("click", (ev) => buscar(ev.latlng));
  const f = main.querySelector("#f-mapa");
  if (aniosG.length > 1) f.append(segmentado(aniosG.map((a) => [a, a]), anioG, (v) => { anioG = v; pintar(); }, "Año"));
  f.append(segmentado([[-1, "Dentro y fuera"], [0, "ZEE (bandera argentina)"], [1, "Alta mar (todas)"]], region, (v) => { region = v; pintar(); }, "Zona"));
  pintar();
  // pronóstico
  const pr = pron?.series?.["especie-calamar-illex"];
  if (pr) {
    const obs = series.series.especie["Calamar Illex"].filter((x) => x != null);
    const tope = Math.max(...obs, ...pr.f.map((x) => x[1])) * 1.6;
    const maxSup = Math.max(...pr.f.map((x) => x[3]));
    const g = lineaMensual(main.querySelector("#g-pron"), { fechas: series.fechas, series: [{ nombre: "Calamar Illex", valores: series.series.especie["Calamar Illex"] }], pronostico: pr.f, incompletos: series.incompletos, zoomDesde: "2022-01" });
    if (maxSup > tope) {
      // el intervalo del pico es muy ancho: se corta la escala para que se lea la serie y se dice hasta dónde llega
      g.setOption({ yAxis: { max: Math.ceil(tope / 10000) * 10000 } });
      main.querySelector("#g-pron").insertAdjacentHTML("afterend", `<p class="nota">El intervalo del 80 % llega hasta ${ton(maxSup)} en el mes más alto: la escala se corta en ${ton(Math.ceil(tope / 10000) * 10000)} para que se lea la serie. Tan ancho porque la intensidad de cada temporada varía mucho de un año a otro. Los valores completos están en el tooltip y en la página de pronóstico.</p>`);
    }
  }
  // tablas de buques
  main.querySelector("#t-arg").innerHTML = `<div class="envoltura"><table><thead><tr><th>Buque</th><th class="num">Eslora (m)</th><th class="num">Horas</th></tr></thead><tbody>${
    c0.poteros_argentinos.map((b) => `<tr><td><a href="#/buques/${encodeURIComponent(b.id)}">${esc(b.nombre)}</a></td><td class="num">${num(b.eslora, 1)}</td><td class="num">${num(b.horas)}</td></tr>`).join("")}</tbody></table></div>`;
  main.querySelector("#t-alta").innerHTML = `<div class="envoltura"><table><thead><tr><th>Buque</th><th>Bandera</th><th class="num">Horas</th></tr></thead><tbody>${
    c0.poteros_alta_mar.map((b) => `<tr><td><a href="https://globalfishingwatch.org/map/vessel/${encodeURIComponent(b.gfw)}" target="_blank" rel="noopener">${esc(b.nombre ?? "Sin nombre")}</a></td><td>${esc(b.pais)}</td><td class="num">${num(b.horas)}</td></tr>`).join("")}</tbody></table></div>`;
  return "Temporada de calamar";
}
