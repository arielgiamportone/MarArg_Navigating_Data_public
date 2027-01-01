// Temporada de langostino: desembarques acumulados por año, puertos y flotas, horas de la flota langostinera,
// estimación satelital, pronóstico y exportaciones.
import { datos, num, ton, pct, esc, tablaPlegable, mes, MESES } from "../util.js";
import { colores, lineas, lineaMensual, barrasApiladas } from "../graficos.js";
import { bloqueSatelital } from "./satelital.js";
import { bloqueExportaciones } from "./exportaciones.js";

export async function render(main) {
  const [l, series, pron] = await Promise.all([datos("langostino.json"), datos("series.json"), datos("pronostico.json").catch(() => null)]);
  const d = l.desembarques;
  const [aHasta, mHasta] = l.datos_hasta.split("-").map(Number);
  const actual = String(aHasta), previo = String(aHasta - 1);
  const suma = (v, hasta = 12) => (v ?? []).slice(0, hasta).reduce((s, x) => s + (x ?? 0), 0);
  const tActual = suma(d[actual], mHasta), tPrevio = suma(d[previo], mHasta);
  const recientes = Object.keys(d).filter((a) => Number(a) >= 2014 && Number(a) < aHasta && d[a].every((x) => x != null));
  const promedio = MESES.map((_, i) => recientes.reduce((s, a) => s + d[a][i], 0) / recientes.length);
  const completos = Object.keys(d).filter((a) => d[a].every((x) => x != null));
  const record = completos.reduce((m, a) => (suma(d[a]) > suma(d[m]) ? a : m), completos[0]);
  const pico = d[actual].slice(0, mHasta).reduce((m, x, i, v) => ((x ?? 0) > (v[m] ?? 0) ? i : m), 0);
  const e = l.esfuerzo;
  const horasAnio = (a) => (e ? e.fechas.reduce((s, f, i) => s + (f.startsWith(a) ? e.horas[i] ?? 0 : 0), 0) : null);
  const mesesE = e ? e.fechas.filter((f) => f.startsWith(actual)).length : 0;
  const hPrevMismos = e ? e.fechas.reduce((s, f, i) => s + (f.startsWith(previo) && Number(f.slice(5)) <= mesesE ? e.horas[i] ?? 0 : 0), 0) : null;
  const pr = pron?.series?.["especie-langostino"];

  main.innerHTML = `
  <p class="migas"><a href="#/especies/langostino">Langostino</a> › Temporada</p>
  <section class="portada"><h1>Temporada de langostino</h1>
  <p class="bajada">Cómo viene la pesquería más valiosa del país: lo que se desembarca mes a mes frente a otros años, en qué puertos
  y con qué flotas, cuánto pesca la flota en el mar, qué se estima antes del dato oficial y cuánto se exporta.</p></section>
  <div class="kpis">
    <div class="kpi"><span class="etq">Desembarcado en ${actual}, enero a ${mes(l.datos_hasta, true).split(" ")[0]}</span><span class="val">${ton(tActual)}</span>
      <span class="det">${tPrevio ? `${pct((tActual / tPrevio - 1) * 100)} frente a ${previo} en los mismos meses` : ""}</span></div>
    <div class="kpi"><span class="etq">Mes más alto de ${actual}</span><span class="val" style="font-size:1.2rem">${mes(`${actual}-${String(pico + 1).padStart(2, "0")}`, true)}</span><span class="det">${ton(d[actual][pico])}</span></div>
    ${e ? `<div class="kpi"><span class="etq">Flota langostinera en el mar, ${actual}</span><span class="val">${num(horasAnio(actual) / 1000, 0)} mil h</span><span class="det">${hPrevMismos ? `${pct((horasAnio(actual) / hPrevMismos - 1) * 100)} frente a ${previo} en los mismos meses` : "de pesca aparente (AIS)"}</span></div>` : ""}
    <div class="kpi"><span class="etq">Récord de la serie</span><span class="val">${record}</span><span class="det">${ton(suma(d[record]))} en el año</span></div>
  </div>
  <div class="rejilla r2">
    <section class="tarjeta"><h2>La temporada, acumulada</h2>
      <p class="nota">Toneladas desembarcadas acumuladas de enero a diciembre. Promedio de ${recientes[0]}-${recientes.at(-1)}. La serie tiene dos picos: el verano (diciembre a febrero) y el invierno (junio a agosto).</p>
      <div class="grafico alto" id="g-acum" role="img" aria-label="Curvas de desembarque acumulado por año"></div><div id="t-acum"></div></section>
    <section class="tarjeta"><h2>La flota en el mar</h2>
      <p class="nota">Horas de pesca aparente por mes de la flota langostinera: arrastreros de bandera argentina sin cuota individual (quedan fuera los de merluza y los vieiristas). ${l.buques_con_pesca ? `${num(l.buques_con_pesca)} buques pescaron al menos 50 horas en ${l.anio_referencia}.` : ""}</p>
      <div class="grafico alto" id="g-esf" role="img" aria-label="Horas de pesca de la flota langostinera por mes"></div><div id="t-esf"></div></section>
  </div>
  <div class="rejilla r2 seccion">
    <section class="tarjeta"><h2>En qué puertos</h2><p class="nota">Toneladas por año y puerto de desembarque (Subsecretaría, desde 2014).${l.anios_desglose.at(-1) === aHasta ? ` ${actual} es parcial.` : ""}</p>
      <div class="grafico alto" id="g-puertos" role="img" aria-label="Desembarque por puerto y año"></div></section>
    <section class="tarjeta"><h2>Con qué flotas</h2><p class="nota">Toneladas por año y tipo de flota. En general, los tangoneros congeladores pescan en aguas nacionales y la flota costera y la de rada o ría, en aguas de Chubut.</p>
      <div class="grafico alto" id="g-flotas" role="img" aria-label="Desembarque por flota y año"></div></section>
  </div>
  <div id="b-sat"></div>
  ${pr ? `<section class="tarjeta seccion"><h2>Lo que viene: pronóstico a 12 meses</h2>
    <p class="nota">Modelo ${esc(pr.nombre_modelo)}, con intervalo del 80 %. Depende de las aperturas y cierres de zonas que deciden la autoridad nacional y la de Chubut, que el modelo no conoce. <a href="#/pronostico/especie-langostino">Cómo se evaluó</a>.</p>
    <div class="grafico alto" id="g-pron" role="img" aria-label="Serie mensual con pronóstico"></div></section>` : ""}
  <div id="b-expo"></div>
  ${l.flota_buques?.length ? `<section class="tarjeta seccion"><h2>Buques de la flota langostinera con más horas, ${l.anio_referencia}</h2>
    <p class="nota">Arrastreros de bandera argentina sin cuota individual, por horas de pesca aparente en la ZEE. El langostino no tiene cuota individual por buque.</p><div id="t-flota"></div></section>` : ""}`;

  const c = colores();
  const acum = (v) => { let s = 0; return v.map((x) => (x == null ? null : (s += x))); };
  const curvas = [
    { nombre: actual, valores: acum(d[actual].map((x, i) => (i < mHasta ? x : null))), color: c.s1 },
    { nombre: previo, valores: acum(d[previo]), color: c.s2 },
    { nombre: `Promedio ${recientes[0]}-${recientes.at(-1)}`, valores: acum(promedio).map((x) => Math.round(x)), color: c.s3, punteada: true },
  ];
  if (record !== previo && record !== actual) curvas.push({ nombre: `${record} (récord)`, valores: acum(d[record]), color: c.cat[3] });
  lineas(main.querySelector("#g-acum"), { x: MESES, series: curvas });
  main.querySelector("#t-acum").innerHTML = tablaPlegable(["Mes", ...curvas.map((s) => ({ t: s.nombre, num: true }))],
    MESES.map((m, i) => [m, ...curvas.map((s) => num(s.valores[i]))]));

  if (e) {
    const g = lineas(main.querySelector("#g-esf"), { x: e.fechas, series: [{ nombre: "Flota langostinera", valores: e.horas, color: c.s1 }],
      formatoX: (v) => (v.endsWith("-01") ? v.slice(0, 4) : ""), etiquetaX: (v) => mes(v, true), formato: (v) => (v >= 1000 ? `${num(v / 1000)} mil h` : `${num(v)} h`) });
    g.setOption({ legend: { show: false } });
    const anios = [...new Set(e.fechas.map((f) => f.slice(0, 4)))];
    main.querySelector("#t-esf").innerHTML = tablaPlegable(["Año", { t: "Desembarque (t)", num: true }, { t: "Horas de la flota", num: true }],
      anios.map((a) => [a, num(suma(d[a])), num(horasAnio(a))]));
  }

  const apilado = (el, dim) => {
    const anios = Object.keys(dim.anios);
    const col = (i, n) => (n === "Otros" ? c.eje : c.cat[i]);
    barrasApiladas(el, { categorias: anios.map((a) => (Number(a) === aHasta && mHasta < 12 ? `${a}*` : a)),
      series: dim.nombres.map((n, i) => ({ nombre: n, color: col(i, n), valores: anios.map((a) => dim.anios[a][n] ?? 0) })) });
  };
  apilado(main.querySelector("#g-puertos"), l.puertos);
  apilado(main.querySelector("#g-flotas"), l.flotas);

  await bloqueSatelital(main.querySelector("#b-sat"), "Langostino");
  if (pr) lineaMensual(main.querySelector("#g-pron"), { fechas: series.fechas, series: [{ nombre: "Langostino", valores: series.series.especie.Langostino }], pronostico: pr.f, incompletos: series.incompletos, zoomDesde: "2022-01" });
  await bloqueExportaciones(main.querySelector("#b-expo"), "langostino");
  const be = main.querySelector("#b-expo p.nota");
  if (be) be.insertAdjacentHTML("beforeend", ' También: <a href="#/exportaciones">precio y volumen</a>, año por año.');
  if (l.flota_buques?.length) main.querySelector("#t-flota").innerHTML = `<div class="envoltura"><table><thead><tr><th>Buque</th><th class="num">Eslora (m)</th><th class="num">Horas</th></tr></thead><tbody>${
    l.flota_buques.map((b) => `<tr><td><a href="#/buques/${encodeURIComponent(b.id)}">${esc(b.nombre)}</a></td><td class="num">${num(b.eslora, 1)}</td><td class="num">${num(b.horas)}</td></tr>`).join("")}</tbody></table></div>`;
  return "Temporada de langostino";
}
