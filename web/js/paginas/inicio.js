import { datos, num, ton, delta, mes, esc, tablaPlegable, t } from "../util.js";
import { fotosEspecies, fotoEspecie, calendario } from "../visual.js";
import { lineaMensual, barrasAnuales, colores } from "../graficos.js";
import { crearMapa } from "../mapa.js";

/** Promedio de los 12 meses completos que terminan en cada mes (nulo si falta alguno). */
export function mediaMovil(valores, fechas, incompletos) {
  return valores.map((_, i) => {
    if (i < 11) return null;
    const v = valores.slice(i - 11, i + 1);
    if (v.some((x, j) => x == null || incompletos.includes(fechas[i - 11 + j]))) return null;
    return Math.round(v.reduce((a, b) => a + b, 0) / 12 * 10) / 10;
  });
}

export const ingles = true;

export async function render(main, { meta }) {
  const [series, anual, puertos, pron, res, especies, fotos] = await Promise.all([
    datos("series.json"), datos("anual.json"), datos("puertos.json"), datos("pronostico.json").catch(() => null),
    datos("resumen.json").catch(() => null), datos("especies.json"), fotosEspecies()]);
  const PESQ = [["merluza-hubbsi", "#/merluza", t("Temporada de merluza", "Hake season")], ["langostino", "#/langostino", t("Temporada de langostino", "Shrimp season")],
    ["calamar-illex", "#/calamar", t("Temporada de calamar", "Squid season")]];
  const tarjetas = PESQ.map(([c, u, lab]) => [especies.find((e) => e.codigo === c), u, lab]).filter(([e]) => e);
  const p = meta.portada;
  const hasta = meta.datos_hasta;
  const [aHasta, mHasta] = hasta.split("-").map(Number);
  main.innerHTML = `
  <section class="portada">
    <h1>${t("La pesca marítima argentina, en datos", "Argentina's marine fisheries, in data")}</h1>
    <p class="bajada">${t(`Desembarques por puerto, especie y flota desde 1989, los buques con cuota y su actividad en el mar,
    y pronósticos con el error medido. Todo con fuente, fecha y descarga.`, "Landings by port, species and fleet since 1989, vessels with quotas and their activity at sea, exports, and forecasts with their measured error. Everything with its source, date and download.")}</p>
  </section>
  ${res ? t(`<a class="item aviso-resumen" href="#/resumen"><span class="t">Resumen de ${esc(res.etiqueta)}</span><span class="s">${esc(res.items[0].texto)} <strong>Ver lo que cambió en el mes →</strong></span></a>`, `<a class="item aviso-resumen" href="#/resumen"><span class="t">Monthly summary, ${esc(mes(res.mes, true))}</span><span class="s">What changed in the latest month, in Spanish. <strong>See the summary →</strong></span></a>`) : ""}
  <section class="seccion pesquerias"><h2>${t("Las tres grandes pesquerías", "The three main fisheries")}</h2>
    <p class="nota">${t("Casi nueve de cada diez toneladas desembarcadas. Últimos 12 meses.", "Almost nine in ten tonnes landed. Last 12 months.")}</p>
    <div class="rejilla r3">${tarjetas.map(([e, u, lab]) => `<a class="pesqueria" href="${u}">${fotoEspecie(e, fotos, { credito: false })}
      <span class="txt"><span class="n">${esc(t(e.nombre, e.ingles || e.nombre))}</span><span class="v">${ton(e.t12)}</span>
      <span class="d">${delta(e.var12, "")} · ${num(e.part, 1)}${t(" % del total", "% of the total")}</span>${calendario(e.estacionalidad, { nota: false })}<span class="ir">${lab} →</span></span></a>`).join("")}</div></section>
  <div class="kpis">
    <div class="kpi"><span class="etq">${t("Desembarques, últimos 12 meses", "Landings, last 12 months")}</span><span class="val">${ton(p.t12)}</span><span class="det">${delta(p.var12)}</span></div>
    <div class="kpi"><span class="etq">${t(`${p.anio_actual}, enero a ${mes(hasta, true).split(" ")[0]}`, `${p.anio_actual}, January to ${mes(hasta, true).split(" ")[0]}`)}</span><span class="val">${ton(p.t_anio_actual)}</span><span class="det">${t("año en curso", "current year")}${p.anio_actual === aHasta && mHasta < 12 ? t(", incompleto", ", incomplete") : ""}</span></div>
    <div class="kpi"><span class="etq">${t("Promedio anual 2010-2019", "Annual average 2010-2019")}</span><span class="val">${ton(p.promedio_2010_2019)}</span><span class="det">${t(`pico: ${ton(p.pico.t)} en ${p.pico.anio}`, `peak: ${ton(p.pico.t)} in ${p.pico.anio}`)}</span></div>
    <div class="kpi"><span class="etq">${t("Buques con cuota (CITC 2026)", "Vessels with quota (ITQ 2026)")}</span><span class="val">${num(p.buques_citc)}</span><span class="det"><a href="#/buques">${t("ver el catálogo", "see the catalogue")}</a></span></div>
    <div class="kpi"><span class="etq">${t(`Horas de pesca aparente en la ZEE, ${aHasta - 1}`, `Apparent fishing hours in the EEZ, ${aHasta - 1}`)}</span><span class="val">${num(p.horas_pesca_ultimo_anio)}</span><span class="det">${t(`${num(p.buques_ais)} buques con AIS`, `${num(p.buques_ais)} vessels with AIS`)} · <a href="#/esfuerzo">${t("mapa", "map")}</a></span></div>
  </div>
  <div class="rejilla r2">
    <section class="tarjeta">
      <h2>${t("Desembarques mensuales y pronóstico", "Monthly landings and forecast")}</h2>
      <p class="nota">${t(`Toneladas por mes, total del país, con la media móvil de 12 meses. Pronóstico a 12 meses con intervalo del 80 % (modelo ${esc(pron?.version ?? "—")}). Arrastre la barra inferior para ver desde 2010.`, `Tonnes per month, national total, with the 12-month moving average. 12-month forecast with an 80% interval (model ${esc(pron?.version ?? "—")}). Drag the bottom bar to see back to 2010.`)}</p>
      <div class="grafico alto" id="g-mensual" role="img" aria-label="${t("Línea de desembarques mensuales desde 2010 con el pronóstico de los próximos 12 meses", "Monthly landings since 2010 with the forecast for the next 12 months")}"></div>
      <div id="t-mensual"></div>
    </section>
    <section class="tarjeta">
      <h2>${t("Más de tres décadas de desembarques", "More than three decades of landings")}</h2>
      <p class="nota">${t(`Toneladas por año, 1989-${p.anio_actual}. 2000-2009, del informe impreso de la Subsecretaría 2008-2013; los años parciales se ven atenuados.`, `Tonnes per year, 1989-${p.anio_actual}. 2000-2009 from the printed 2008-2013 report of the Undersecretariat of Fisheries; partial years are shown faded.`)}</p>
      <div class="grafico alto" id="g-anual" role="img" aria-label="${t("Barras de desembarques anuales desde 1989", "Annual landings since 1989")}"></div>
      <div id="t-anual"></div>
    </section>
  </div>
  <section class="tarjeta seccion">
    <h2>${t("Puertos: últimos 12 meses", "Ports: last 12 months")}</h2>
    <p class="nota">${t("Área del círculo proporcional a las toneladas desembarcadas. Toque un puerto para ver su ficha.", "Circle area proportional to tonnes landed. Tap a port to see its page (in Spanish).")}</p>
    <div class="mapa" id="m-puertos" role="region" aria-label="${t("Mapa de puertos pesqueros", "Map of fishing ports")}"></div>
    <div id="t-puertos"></div>
  </section>
  <section class="seccion rejilla r3">
    <a class="item" href="#/buques"><span class="t">${t("Catálogo de buques", "Vessel catalogue")}</span><br><span class="s">${t("Cuotas por especie, titular, eslora, arte y horas de pesca de cada buque.", "Quotas by species, holder, length, gear and fishing hours of each vessel.")}</span></a>
    <a class="item" href="#/especies"><span class="t">${t("Especies", "Species")}</span><br><span class="s">${t("Más de 100 especies con nombre científico, código FAO, estacionalidad y puertos.", "Over 100 species with scientific name, FAO code, seasonality and ports.")}</span></a>
    <a class="item" href="#/calamar"><span class="t">${t("Temporada de calamar", "Squid season")}</span><br><span class="s">${t("Cómo viene el Illex: desembarques frente a otros años, poteros dentro y fuera de la ZEE y pronóstico.", "How the Illex season is going: landings against other years, jiggers inside and outside the EEZ, and forecast.")}</span></a>
    <a class="item" href="#/langostino"><span class="t">${t("Temporada de langostino", "Shrimp season")}</span><br><span class="s">${t("La pesquería más valiosa: desembarques frente a otros años, puertos, flotas, la flota en el mar y exportaciones.", "The most valuable fishery: landings against other years, ports, fleets, the fleet at sea and exports.")}</span></a>
    <a class="item" href="#/milla201"><span class="t">${t("Milla 201", "Mile 201")}</span><br><span class="s">${t("La pesca de otras banderas en la alta mar junto a la ZEE: horas, buques y mapa.", "Fishing by other flags on the high seas next to the EEZ: hours, vessels and map (in Spanish).")}</span></a>
    <a class="item" href="#/exportaciones"><span class="t">${t("Exportaciones", "Exports")}</span><br><span class="s">${t("Qué se vende del mar, a qué precio y a qué países: valor, USD por kilo y destinos por especie.", "What is sold from the sea, at what price and to which countries: value, USD per kilo and destinations by species.")}</span></a>
    <a class="item" href="#/pronostico"><span class="t">${t("Pronósticos evaluados", "Evaluated forecasts")}</span><br><span class="s">${t("26 series con su error contra el pronóstico ingenuo y cobertura real del intervalo.", "26 series with their error against the naive forecast and the actual interval coverage (in Spanish).")}</span></a>
  </section>`;

  // mensual + pronóstico del total
  const tot = series.series.total.Total;
  const f = pron?.series?.["total-total"]?.f ?? null;
  const c0 = colores();
  lineaMensual(main.querySelector("#g-mensual"), {
    fechas: series.fechas, pronostico: f,
    series: [{ nombre: t("Desembarques", "Landings"), valores: tot, color: c0.s1 },
      { nombre: t("Media móvil 12 meses", "12-month moving average"), valores: mediaMovil(tot, series.fechas, series.incompletos), color: c0.s3 }],
    incompletos: series.incompletos, zoomDesde: "2019-01",
  });
  const ult = series.fechas.map((d, i) => [d, tot[i]]).filter((x) => x[1] !== null).slice(-24);
  main.querySelector("#t-mensual").innerHTML = tablaPlegable(
    [t("Mes", "Month"), { t: t("Toneladas", "Tonnes"), num: true }, t("Nota", "Note")],
    [...ult.map(([d, v]) => [mes(d), num(v), series.incompletos.includes(d) ? t("parcial", "partial") : ""]),
      ...(f ?? []).map(([d, v, lo, hi]) => [mes(d), num(v), t(`pronóstico (80 %: ${num(lo)}–${num(hi)})`, `forecast (80%: ${num(lo)}–${num(hi)})`)])]);

  // anual
  const sa = anual.series.total.Total;
  const anios = [];
  for (let a = 1989; a <= p.anio_actual; a++) anios.push(a);
  barrasAnuales(main.querySelector("#g-anual"), { anios, valores: anios.map((a) => sa[a] ?? null), incompletos: anual.incompletos });
  main.querySelector("#t-anual").innerHTML = tablaPlegable([t("Año", "Year"), { t: t("Toneladas", "Tonnes"), num: true }, t("Nota", "Note")],
    anios.filter((a) => sa[a] != null).map((a) => [a, num(sa[a]), anual.incompletos.includes(a) ? t("año incompleto", "incomplete year") : ""]));

  // mapa de puertos
  const c = colores();
  const m = crearMapa(main.querySelector("#m-puertos"), { centro: [-43, -63], zoom: 4 });
  const conDatos = puertos.filter((x) => x.t12 && x.lat);
  const max = Math.max(...conDatos.map((x) => x.t12));
  for (const x of conDatos) {
    L.circleMarker([x.lat, x.lon], {
      radius: 4 + 26 * Math.sqrt(x.t12 / max), color: c.superficie, weight: 2, fillColor: c.s1, fillOpacity: 0.75,
    }).bindTooltip(`<b>${esc(x.nombre)}</b><br>${ton(x.t12)} · ${num(x.part, 1)}${t(" % del total", "% of the total")}`)
      .on("click", () => { location.hash = `#/puertos/${x.codigo}`; }).addTo(m);
  }
  main.querySelector("#t-puertos").innerHTML = tablaPlegable(
    [t("Puerto", "Port"), t("Provincia", "Province"), { t: t("Toneladas 12 meses", "Tonnes, 12 months"), num: true }, { t: t("Participación", "Share"), num: true }],
    [...conDatos].sort((a, b) => b.t12 - a.t12).map((x) => [`<a href="#/puertos/${x.codigo}">${esc(x.nombre)}</a>`, esc(x.provincia), num(x.t12), `${num(x.part, 1)}${t(" %", "%")}`]),
    t("Ver los puertos en una tabla", "Show the ports as a table"));
  return "";
}
