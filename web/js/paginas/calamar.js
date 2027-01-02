// Temporada de calamar Illex: desembarques acumulados por año, poteros dentro de la ZEE y en la alta mar, mapa,
// pronóstico y buques.
import { datos, num, ton, pct, esc, tablaPlegable, segmentado, mes, MESES, t } from "../util.js";
import { colores, lineas, lineaMensual } from "../graficos.js";
import { crearMapa, oscuro } from "../mapa.js";

const horas = (v) => (v == null ? "—" : `${num(v)} h`);

export const ingles = true;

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
  <section class="portada"><h1>${t("Temporada de calamar Illex", "Argentine shortfin squid season")}</h1>
  <p class="bajada">${t(`Cómo viene la pesquería de calamar: lo que se desembarca mes a mes frente a otros años, cuánto pescan los
  poteros dentro de la ZEE y en la alta mar, dónde, y qué cabe esperar en los próximos meses.`, "How the squid fishery is doing: monthly landings against other years, how much squid jiggers fish inside the EEZ and on the high seas, where, and what to expect in the coming months.")}</p></section>
  <div class="kpis">
    <div class="kpi"><span class="etq">${t(`Desembarcado en ${actual}, enero a ${mes(c0.datos_hasta, true).split(" ")[0]}`, `Landed in ${actual}, January to ${mes(c0.datos_hasta, true).split(" ")[0]}`)}</span><span class="val">${ton(tActual)}</span>
      <span class="det">${tPrevio ? `${pct((tActual / tPrevio - 1) * 100)} ${t(`frente a ${previo} en los mismos meses`, `vs. ${previo}, same months`)}` : ""}</span></div>
    <div class="kpi"><span class="etq">${t(`Mes más alto de ${actual}`, `Peak month of ${actual}`)}</span><span class="val" style="font-size:1.2rem">${mes(`${actual}-${String(pico + 1).padStart(2, "0")}`, true)}</span><span class="det">${ton(d[actual][pico])}</span></div>
    <div class="kpi"><span class="etq">${t(`Poteros argentinos en la ZEE, ${actual}`, `Argentine jiggers in the EEZ, ${actual}`)}</span><span class="val">${num(anioE(e.zee_argentina, actual))} h</span><span class="det">${t("de pesca aparente (AIS)", "of apparent fishing (AIS)")}</span></div>
    <div class="kpi"><span class="etq">${t(`Poteros en la Milla 201, ${actual}`, `Jiggers at Mile 201, ${actual}`)}</span><span class="val">${num(anioE(e.alta_mar, actual))} h</span><span class="det">${t("todas las banderas, alta mar", "all flags, high seas")} · <a href="#/milla201">${t("ver", "see")}</a></span></div>
  </div>
  <div class="rejilla r2">
    <section class="tarjeta"><h2>${t("La temporada, acumulada", "The season, cumulative")}</h2>
      <p class="nota">${t(`Toneladas desembarcadas acumuladas de enero a diciembre. Promedio de ${recientes[0]}-${recientes.at(-1)}; récord de la serie: ${record} (${ton(suma(d[record]))}).`, `Cumulative tonnes landed from January to December. Average of ${recientes[0]}-${recientes.at(-1)}; series record: ${record} (${ton(suma(d[record]))}).`)}</p>
      <div class="grafico alto" id="g-acum" role="img" aria-label="${t("Curvas de desembarque acumulado por año", "Cumulative landings by year")}"></div><div id="t-acum"></div></section>
    <section class="tarjeta"><h2>${t("Poteros dentro y fuera de la ZEE", "Jiggers inside and outside the EEZ")}</h2>
      <p class="nota">${t("Horas de pesca aparente por mes: poteros de bandera argentina en la ZEE y poteros de todas las banderas en la alta mar junto a la ZEE (Milla 201).", "Apparent fishing hours per month: Argentine-flagged jiggers in the EEZ and jiggers of all flags on the high seas next to the EEZ (Mile 201).")}</p>
      <div class="grafico alto" id="g-esf" role="img" aria-label="${t("Líneas de horas de pesca de poteros por mes", "Monthly fishing hours of squid jiggers")}"></div><div id="t-esf"></div></section>
  </div>
  <section class="tarjeta seccion"><h2>${t("Dónde pescan los poteros", "Where the jiggers fish")}</h2>
    <div class="filtros" id="f-mapa"></div>
    <div class="mapa alto" id="mapa" role="region" aria-label="${t("Mapa de horas de pesca de poteros", "Map of squid jigger fishing hours")}"></div>
    <div class="leyenda" id="leyenda"></div>
    <p class="nota" id="hover" aria-live="polite">${t("Línea continua: límite de la ZEE argentina. Pase el cursor o toque una celda.", "Solid line: Argentine EEZ boundary. Hover over or tap a cell.")}</p>
  </section>
  ${pron?.series?.["especie-calamar-illex"] ? `<section class="tarjeta seccion"><h2>${t("Lo que viene: pronóstico a 12 meses", "What comes next: 12-month forecast")}</h2>
    <p class="nota">${t(`Modelo ${esc(pron.series["especie-calamar-illex"].nombre_modelo)}, con intervalo del 80 %. Como toda la pesquería, depende de las aperturas y cierres que decide el Consejo Federal Pesquero, que el modelo no conoce. <a href="#/pronostico/especie-calamar-illex">Cómo se evaluó</a>.`, `${esc(pron.series["especie-calamar-illex"].nombre_modelo)} model with an 80% interval. Like the whole fishery, it depends on openings and closures decided by the Federal Fisheries Council, which the model does not know. <a href="#/pronostico/especie-calamar-illex">How it was evaluated</a> (in Spanish).`)}</p>
    <div class="grafico alto" id="g-pron" role="img" aria-label="${t("Serie mensual con pronóstico", "Monthly series with forecast")}"></div></section>` : ""}
  <div class="rejilla r2 seccion">
    <section class="tarjeta"><h2>${t(`Poteros argentinos con más horas, ${c0.anio_referencia}`, `Argentine jiggers with the most hours, ${c0.anio_referencia}`)}</h2>
      <p class="nota">${t("Varios conservan nombres chinos, pero son de matrícula argentina (MMSI 701, señal distintiva LW). El calamar no tiene cuota individual.", "Several keep Chinese names but are Argentine-registered (MMSI 701, call sign LW). Squid has no individual quota.")}</p><div id="t-arg"></div></section>
    <section class="tarjeta"><h2>${t(`Poteros con más horas en la alta mar, ${c0.anio_referencia}`, `Jiggers with the most hours on the high seas, ${c0.anio_referencia}`)}</h2>
      <p class="nota">${t("Todas las banderas, en la franja de la Milla 201.", "All flags, in the Mile 201 strip.")}</p><div id="t-alta"></div></section>
  </div>`;

  const c = colores();
  // acumulado
  const acum = (v) => { let s = 0; return v.map((x) => (x == null ? null : (s += x))); };
  const sActual = acum(d[actual].map((x, i) => (i < mHasta ? x : null)));
  const curvas = [
    { nombre: actual, valores: sActual, color: c.s1 },
    { nombre: previo, valores: acum(d[previo]), color: c.s2 },
    { nombre: t(`Promedio ${recientes[0]}-${recientes.at(-1)}`, `Average ${recientes[0]}-${recientes.at(-1)}`), valores: acum(promedio).map((x) => Math.round(x)), color: c.s3, punteada: true },
  ];
  if (record !== previo) curvas.push({ nombre: `${record} (${t("récord", "record")})`, valores: acum(d[record]), color: c.cat[3] });
  lineas(main.querySelector("#g-acum"), { x: MESES, series: curvas });
  main.querySelector("#t-acum").innerHTML = tablaPlegable([t("Mes", "Month"), ...curvas.map((s) => ({ t: s.nombre, num: true }))],
    MESES.map((m, i) => [m, ...curvas.map((s) => num(s.valores[i]))]));
  // esfuerzo
  const sE = [];
  if (e.zee_argentina) sE.push({ nombre: t("Poteros argentinos en la ZEE", "Argentine jiggers in the EEZ"), valores: e.zee_argentina, color: c.s1 });
  if (e.alta_mar) sE.push({ nombre: t("Poteros en la Milla 201", "Jiggers at Mile 201"), valores: e.alta_mar, color: c.s2 });
  const graf = lineas(main.querySelector("#g-esf"), { x: e.fechas, series: sE, formatoX: (v) => (v.endsWith("-01") ? v.slice(0, 4) : ""), etiquetaX: (v) => mes(v, true) });
  graf.setOption({ yAxis: { axisLabel: { formatter: (v) => (v >= 1000 ? `${num(v / 1000)} ${t("mil h", "k h")}` : `${num(v)} h`) } },
    tooltip: { formatter: (ps) => `<b>${mes(ps[0].axisValue, true)}</b><br>` + ps.map((p) => `${p.marker} ${esc(p.seriesName)}: <b>${horas(p.value)}</b>`).join("<br>") } });
  const anios = [...new Set(e.fechas.map((f) => f.slice(0, 4)))];
  main.querySelector("#t-esf").innerHTML = tablaPlegable([t("Año", "Year"), { t: t("Desembarque (t)", "Landings (t)"), num: true }, ...sE.map((s) => ({ t: s.nombre, num: true }))],
    anios.map((a) => [a, num(suma(d[a])), ...sE.map((s) => num(anioE(s.valores, a)))]));
  // mapa
  const rampa = oscuro() ? [...c.seq].reverse() : c.seq;
  const mapa = crearMapa(main.querySelector("#mapa"), { centro: [-45, -61], zoom: 5, extra: ` · ${t("Pesca aparente", "Apparent fishing")}: <a href="https://globalfishingwatch.org">Global Fishing Watch</a> (CC BY-NC 4.0) · ${t("ZEE", "EEZ")}: MarineRegions` });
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
    main.querySelector("#leyenda").innerHTML = `<span>${t(`Horas de poteros por celda, ${anioG}:`, `Jigger hours per cell, ${anioG}:`)}</span>` + ["< 1", "1–10", "10–100", `100–${num(1000)}`, `≥ ${num(1000)}`].map((r, i) => `<span><i style="background:${rampa[i]}"></i>${r}</span>`).join("");
  }
  const buscar = (ll) => {
    const k = `${(Math.floor(ll.lat * 10 + 1e-9) / 10).toFixed(1)},${(Math.floor(ll.lng * 10 + 1e-9) / 10).toFixed(1)}`;
    const x = indice.get(k);
    hover.textContent = x ? t(`Celda ${Math.abs(x.lat).toFixed(1)}° S, ${Math.abs(x.lon).toFixed(1)}° O (${x.r === 0 ? "ZEE, poteros argentinos" : "alta mar, todas las banderas"}): ${num(x.horas, 1)} horas, hasta ${num(x.buques)} buques.`, `Cell ${Math.abs(x.lat).toFixed(1)}° S, ${Math.abs(x.lon).toFixed(1)}° W (${x.r === 0 ? "EEZ, Argentine jiggers" : "high seas, all flags"}): ${num(x.horas, 1)} hours, up to ${num(x.buques)} vessels.`) : t("Sin poteros registrados en esa celda.", "No jiggers recorded in that cell.");
  };
  mapa.on("mousemove", (ev) => buscar(ev.latlng));
  mapa.on("click", (ev) => buscar(ev.latlng));
  const f = main.querySelector("#f-mapa");
  if (aniosG.length > 1) f.append(segmentado(aniosG.map((a) => [a, a]), anioG, (v) => { anioG = v; pintar(); }, t("Año", "Year")));
  f.append(segmentado([[-1, t("Dentro y fuera", "Inside and outside")], [0, t("ZEE (bandera argentina)", "EEZ (Argentine flag)")], [1, t("Alta mar (todas)", "High seas (all)")]], region, (v) => { region = v; pintar(); }, t("Zona", "Area")));
  pintar();
  // pronóstico
  const pr = pron?.series?.["especie-calamar-illex"];
  if (pr) {
    const obs = series.series.especie["Calamar Illex"].filter((x) => x != null);
    const tope = Math.max(...obs, ...pr.f.map((x) => x[1])) * 1.6;
    const maxSup = Math.max(...pr.f.map((x) => x[3]));
    const g = lineaMensual(main.querySelector("#g-pron"), { fechas: series.fechas, series: [{ nombre: t("Calamar Illex", "Argentine shortfin squid"), valores: series.series.especie["Calamar Illex"] }], pronostico: pr.f, incompletos: series.incompletos, zoomDesde: "2022-01" });
    if (maxSup > tope) {
      // el intervalo del pico es muy ancho: se corta la escala para que se lea la serie y se dice hasta dónde llega
      g.setOption({ yAxis: { max: Math.ceil(tope / 10000) * 10000 } });
      main.querySelector("#g-pron").insertAdjacentHTML("afterend", `<p class="nota">${t(`El intervalo del 80 % llega hasta ${ton(maxSup)} en el mes más alto: la escala se corta en ${ton(Math.ceil(tope / 10000) * 10000)} para que se lea la serie. Tan ancho porque la intensidad de cada temporada varía mucho de un año a otro. Los valores completos están en el tooltip y en la página de pronóstico.`, `The 80% interval reaches ${ton(maxSup)} in the peak month: the scale is cut at ${ton(Math.ceil(tope / 10000) * 10000)} so the series can be read. It is that wide because the strength of each season varies greatly from year to year. The full values are in the tooltip and on the forecast page.`)}</p>`);
    }
  }
  // tablas de buques
  main.querySelector("#t-arg").innerHTML = `<div class="envoltura"><table><thead><tr><th>${t("Buque", "Vessel")}</th><th class="num">${t("Eslora (m)", "Length (m)")}</th><th class="num">${t("Horas", "Hours")}</th></tr></thead><tbody>${
    c0.poteros_argentinos.map((b) => `<tr><td><a href="#/buques/${encodeURIComponent(b.id)}">${esc(b.nombre)}</a></td><td class="num">${num(b.eslora, 1)}</td><td class="num">${num(b.horas)}</td></tr>`).join("")}</tbody></table></div>`;
  main.querySelector("#t-alta").innerHTML = `<div class="envoltura"><table><thead><tr><th>${t("Buque", "Vessel")}</th><th>${t("Bandera", "Flag")}</th><th class="num">${t("Horas", "Hours")}</th></tr></thead><tbody>${
    c0.poteros_alta_mar.map((b) => `<tr><td><a href="https://globalfishingwatch.org/map/vessel/${encodeURIComponent(b.gfw)}" target="_blank" rel="noopener">${esc(b.nombre ?? t("Sin nombre", "Unnamed"))}</a></td><td>${esc(b.pais)}</td><td class="num">${num(b.horas)}</td></tr>`).join("")}</tbody></table></div>`;
  return t("Temporada de calamar", "Squid season");
}
