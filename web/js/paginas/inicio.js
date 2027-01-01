import { datos, num, ton, delta, mes, esc, tablaPlegable } from "../util.js";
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

export async function render(main, { meta }) {
  const [series, anual, puertos, pron, res, especies, fotos] = await Promise.all([
    datos("series.json"), datos("anual.json"), datos("puertos.json"), datos("pronostico.json").catch(() => null),
    datos("resumen.json").catch(() => null), datos("especies.json"), fotosEspecies()]);
  const PESQ = [["merluza-hubbsi", "#/especies/merluza-hubbsi", "Ficha de la especie"], ["langostino", "#/langostino", "Temporada de langostino"],
    ["calamar-illex", "#/calamar", "Temporada de calamar"]];
  const tarjetas = PESQ.map(([c, u, t]) => [especies.find((e) => e.codigo === c), u, t]).filter(([e]) => e);
  const p = meta.portada;
  const hasta = meta.datos_hasta;
  const [aHasta, mHasta] = hasta.split("-").map(Number);
  main.innerHTML = `
  <section class="portada">
    <h1>La pesca marítima argentina, en datos</h1>
    <p class="bajada">Desembarques por puerto, especie y flota desde 1989, los buques con cuota y su actividad en el mar,
    y pronósticos con el error medido. Todo con fuente, fecha y descarga.</p>
  </section>
  ${res ? `<a class="item aviso-resumen" href="#/resumen"><span class="t">Resumen de ${esc(res.etiqueta)}</span><span class="s">${esc(res.items[0].texto)} <strong>Ver lo que cambió en el mes →</strong></span></a>` : ""}
  <section class="seccion pesquerias"><h2>Las tres grandes pesquerías</h2>
    <p class="nota">Casi nueve de cada diez toneladas desembarcadas. Últimos 12 meses.</p>
    <div class="rejilla r3">${tarjetas.map(([e, u, t]) => `<a class="pesqueria" href="${u}">${fotoEspecie(e, fotos, { credito: false })}
      <span class="txt"><span class="n">${esc(e.nombre)}</span><span class="v">${ton(e.t12)}</span>
      <span class="d">${delta(e.var12, "")} · ${num(e.part, 1)} % del total</span>${calendario(e.estacionalidad, { nota: false })}<span class="ir">${t} →</span></span></a>`).join("")}</div></section>
  <div class="kpis">
    <div class="kpi"><span class="etq">Desembarques, últimos 12 meses</span><span class="val">${ton(p.t12)}</span><span class="det">${delta(p.var12)}</span></div>
    <div class="kpi"><span class="etq">${p.anio_actual}, enero a ${mes(hasta, true).split(" ")[0]}</span><span class="val">${ton(p.t_anio_actual)}</span><span class="det">año en curso${p.anio_actual === aHasta && mHasta < 12 ? ", incompleto" : ""}</span></div>
    <div class="kpi"><span class="etq">Promedio anual 2010-2019</span><span class="val">${ton(p.promedio_2010_2019)}</span><span class="det">pico: ${ton(p.pico.t)} en ${p.pico.anio}</span></div>
    <div class="kpi"><span class="etq">Buques con cuota (CITC 2026)</span><span class="val">${num(p.buques_citc)}</span><span class="det"><a href="#/buques">ver el catálogo</a></span></div>
    <div class="kpi"><span class="etq">Horas de pesca aparente en la ZEE, ${aHasta - 1}</span><span class="val">${num(p.horas_pesca_ultimo_anio)}</span><span class="det">${num(p.buques_ais)} buques con AIS · <a href="#/esfuerzo">mapa</a></span></div>
  </div>
  <div class="rejilla r2">
    <section class="tarjeta">
      <h2>Desembarques mensuales y pronóstico</h2>
      <p class="nota">Toneladas por mes, total del país, con la media móvil de 12 meses. Pronóstico a 12 meses con intervalo del 80 % (modelo ${esc(pron?.version ?? "—")}). Arrastre la barra inferior para ver desde 2010.</p>
      <div class="grafico alto" id="g-mensual" role="img" aria-label="Línea de desembarques mensuales desde 2010 con el pronóstico de los próximos 12 meses"></div>
      <div id="t-mensual"></div>
    </section>
    <section class="tarjeta">
      <h2>Más de tres décadas de desembarques</h2>
      <p class="nota">Toneladas por año, 1989-${p.anio_actual}. El Ministerio no publica datos de 2000 a 2009; los años parciales se ven atenuados.</p>
      <div class="grafico alto" id="g-anual" role="img" aria-label="Barras de desembarques anuales desde 1989"></div>
      <div id="t-anual"></div>
    </section>
  </div>
  <section class="tarjeta seccion">
    <h2>Puertos: últimos 12 meses</h2>
    <p class="nota">Área del círculo proporcional a las toneladas desembarcadas. Toque un puerto para ver su ficha.</p>
    <div class="mapa" id="m-puertos" role="region" aria-label="Mapa de puertos pesqueros"></div>
    <div id="t-puertos"></div>
  </section>
  <section class="seccion rejilla r3">
    <a class="item" href="#/buques"><span class="t">Catálogo de buques</span><br><span class="s">Cuotas por especie, titular, eslora, arte y horas de pesca de cada buque.</span></a>
    <a class="item" href="#/especies"><span class="t">Especies</span><br><span class="s">Más de 100 especies con nombre científico, código FAO, estacionalidad y puertos.</span></a>
    <a class="item" href="#/calamar"><span class="t">Temporada de calamar</span><br><span class="s">Cómo viene el Illex: desembarques frente a otros años, poteros dentro y fuera de la ZEE y pronóstico.</span></a>
    <a class="item" href="#/langostino"><span class="t">Temporada de langostino</span><br><span class="s">La pesquería más valiosa: desembarques frente a otros años, puertos, flotas, la flota en el mar y exportaciones.</span></a>
    <a class="item" href="#/milla201"><span class="t">Milla 201</span><br><span class="s">La pesca de otras banderas en la alta mar junto a la ZEE: horas, buques y mapa.</span></a>
    <a class="item" href="#/exportaciones"><span class="t">Exportaciones</span><br><span class="s">Qué se vende del mar, a qué precio y a qué países: valor, USD por kilo y destinos por especie.</span></a>
    <a class="item" href="#/pronostico"><span class="t">Pronósticos evaluados</span><br><span class="s">26 series con su error contra el pronóstico ingenuo y cobertura real del intervalo.</span></a>
  </section>`;

  // mensual + pronóstico del total
  const tot = series.series.total.Total;
  const f = pron?.series?.["total-total"]?.f ?? null;
  const c0 = colores();
  lineaMensual(main.querySelector("#g-mensual"), {
    fechas: series.fechas, pronostico: f,
    series: [{ nombre: "Desembarques", valores: tot, color: c0.s1 },
      { nombre: "Media móvil 12 meses", valores: mediaMovil(tot, series.fechas, series.incompletos), color: c0.s3 }],
    incompletos: series.incompletos, zoomDesde: "2019-01",
  });
  const ult = series.fechas.map((d, i) => [d, tot[i]]).filter((x) => x[1] !== null).slice(-24);
  main.querySelector("#t-mensual").innerHTML = tablaPlegable(
    ["Mes", { t: "Toneladas", num: true }, "Nota"],
    [...ult.map(([d, v]) => [mes(d), num(v), series.incompletos.includes(d) ? "parcial" : ""]),
      ...(f ?? []).map(([d, v, lo, hi]) => [mes(d), num(v), `pronóstico (80 %: ${num(lo)}–${num(hi)})`])]);

  // anual con hueco
  const sa = anual.series.total.Total;
  const anios = [];
  for (let a = 1989; a <= p.anio_actual; a++) anios.push(a);
  barrasAnuales(main.querySelector("#g-anual"), { anios, valores: anios.map((a) => sa[a] ?? null), incompletos: anual.incompletos });
  main.querySelector("#t-anual").innerHTML = tablaPlegable(["Año", { t: "Toneladas", num: true }, "Nota"],
    anios.filter((a) => sa[a] != null).map((a) => [a, num(sa[a]), anual.incompletos.includes(a) ? "año incompleto" : ""]));

  // mapa de puertos
  const c = colores();
  const m = crearMapa(main.querySelector("#m-puertos"), { centro: [-43, -63], zoom: 4 });
  const conDatos = puertos.filter((x) => x.t12 && x.lat);
  const max = Math.max(...conDatos.map((x) => x.t12));
  for (const x of conDatos) {
    L.circleMarker([x.lat, x.lon], {
      radius: 4 + 26 * Math.sqrt(x.t12 / max), color: c.superficie, weight: 2, fillColor: c.s1, fillOpacity: 0.75,
    }).bindTooltip(`<b>${esc(x.nombre)}</b><br>${ton(x.t12)} · ${num(x.part, 1)} % del total`)
      .on("click", () => { location.hash = `#/puertos/${x.codigo}`; }).addTo(m);
  }
  main.querySelector("#t-puertos").innerHTML = tablaPlegable(
    ["Puerto", "Provincia", { t: "Toneladas 12 meses", num: true }, { t: "Participación", num: true }],
    [...conDatos].sort((a, b) => b.t12 - a.t12).map((x) => [`<a href="#/puertos/${x.codigo}">${esc(x.nombre)}</a>`, esc(x.provincia), num(x.t12), `${num(x.part, 1)} %`]),
    "Ver los puertos en una tabla");
  return "";
}
