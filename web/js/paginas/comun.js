// Piezas compartidas por las fichas de puerto, especie y flota.
import { datos, num, ton, delta, mes, esc, tablaPlegable, descargarCSV, MESES_LARGOS } from "../util.js";
import { lineaMensual, perfilEstacional, barrasRanking, barrasAnuales } from "../graficos.js";

export const SECCION = { puerto: "puertos", especie: "especies", flota: "flotas" };
/** Por puerto, especie y flota no hay desglose confiable de 2000 a 2013 (ver «Datos y método»). */
export const HUECO_DESGLOSE = { hueco: [2000, 2013], textoHueco: "Sin desglose\npublicado\n2000-2013" };

export function codigoDe(meta, dim, nombre) {
  return (meta.codigos.serie[`${dim}|${nombre}`] || "").replace(`${dim}-`, "");
}

export function enlace(meta, dim, nombre) {
  const c = codigoDe(meta, dim, nombre);
  return c ? `<a href="#/${SECCION[dim]}/${c}">${esc(nombre)}</a>` : esc(nombre);
}

export function kpisFicha(x, extra = "") {
  return `<div class="kpis">
    <div class="kpi"><span class="etq">Últimos 12 meses</span><span class="val">${ton(x.t12)}</span><span class="det">${delta(x.var12)}</span></div>
    <div class="kpi"><span class="etq">Participación en el total</span><span class="val">${x.part == null ? "—" : `${num(x.part, x.part < 1 ? 2 : 1)} %`}</span><span class="det">del país, mismos 12 meses</span></div>
    ${x.estacionalidad ? `<div class="kpi"><span class="etq">Meses más altos</span><span class="val" style="font-size:1.15rem">${x.estacionalidad.altos.map((m) => MESES_LARGOS[m - 1]).join(", ")}</span><span class="det">fuerza estacional ${num(x.estacionalidad.fuerza, 2)} (0 a 1)</span></div>` : ""}
    ${extra}
  </div>`;
}

/** Serie mensual con pronóstico, estacionalidad y serie anual de una dimensión. */
export async function bloquesSerie(main, meta, dim, nombre, est = null) {
  const [series, pron, anual] = await Promise.all([datos("series.json"), datos("pronostico.json").catch(() => null), datos("anual.json")]);
  const valores = series.series[dim]?.[nombre];
  const clave = meta.codigos.serie[`${dim}|${nombre}`];
  const pr = pron?.series?.[clave] ?? null;
  const contenedor = main.querySelector("#bloques-serie");
  if (!valores) {
    contenedor.innerHTML = `<p class="nota">Sin serie mensual para esta ${dim}.</p>`;
    return;
  }
  const sa = anual.series[dim]?.[nombre];
  contenedor.innerHTML = `
    <section class="tarjeta">
      <h2>Desembarques mensuales${pr ? " y pronóstico" : ""}</h2>
      <p class="nota">Toneladas por mes.${pr ? ` Pronóstico del modelo ${esc(pr.nombre_modelo)}, con intervalo del 80 %: <a href="#/pronostico/${clave}">cómo se evaluó</a>.` : ""}</p>
      <div class="grafico alto" id="g-mensual" role="img" aria-label="Línea de desembarques mensuales"></div>
      <div id="t-mensual"></div>
      <p><button class="boton" type="button" id="csv-mensual">Descargar la serie mensual (CSV)</button></p>
    </section>
    <div class="rejilla r2 seccion">
      <section class="tarjeta" id="b-estacional"><h2>Estacionalidad</h2><div class="grafico bajo" id="g-estacional" role="img" aria-label="Efecto de cada mes respecto de un mes típico"></div><div id="t-estacional"></div></section>
      <section class="tarjeta" id="b-anual"><h2>Por año</h2><p class="nota">1989-1999 del Ministerio y 2014 en adelante de la Subsecretaría. De 2000 a 2013 no hay un desglose confiable publicado.</p><div class="grafico bajo" id="g-anual" role="img" aria-label="Barras anuales"></div></section>
    </div>`;
  lineaMensual(contenedor.querySelector("#g-mensual"), {
    fechas: series.fechas, series: [{ nombre, valores }], pronostico: pr?.f ?? null, incompletos: series.incompletos, zoomDesde: "2019-01",
  });
  const filas = series.fechas.map((f, i) => [f, valores[i]]).filter((x) => x[1] !== null);
  contenedor.querySelector("#t-mensual").innerHTML = tablaPlegable(["Mes", { t: "Toneladas", num: true }],
    [...filas.slice(-24).map(([f, v]) => [mes(f), num(v, 1)]), ...(pr?.f ?? []).map(([f, v, lo, hi]) => [`${mes(f)} (pronóstico)`, `${num(v)} [${num(lo)}–${num(hi)}]`])]);
  contenedor.querySelector("#csv-mensual").addEventListener("click", () =>
    descargarCSV(`mararg_${clave}.csv`, filas.map(([f, v]) => ({ mes: f, [dim]: nombre, toneladas: v, parcial: series.incompletos.includes(f) }))));
  if (est) {
    perfilEstacional(contenedor.querySelector("#g-estacional"), est.perfil);
    contenedor.querySelector("#t-estacional").innerHTML = `<p class="nota">Barra azul: el mes suele estar por encima de un mes típico; roja: por debajo. Componente estacional (STL) de la serie en logaritmos.</p>` +
      tablaPlegable(["Mes", { t: "Efecto", num: true }], est.perfil.map((v, i) => [MESES_LARGOS[i], `${v > 0 ? "+" : ""}${num((Math.exp(v) - 1) * 100, 1)} %`]));
  } else {
    contenedor.querySelector("#g-estacional").remove();
    contenedor.querySelector("#b-estacional").insertAdjacentHTML("beforeend", `<p class="nota">La serie es demasiado corta o tiene demasiados meses sin desembarques para estimar un perfil fiable.</p>`);
  }
  if (sa) {
    const anios = [];
    for (let a = 1989; a <= meta.portada.anio_actual; a++) anios.push(a);
    barrasAnuales(contenedor.querySelector("#g-anual"), { anios, valores: anios.map((a) => sa[a] ?? null), incompletos: anual.incompletos, ...HUECO_DESGLOSE });
  } else contenedor.querySelector("#b-anual").remove();
}

export function ranking(el, { items, dim, meta, titulo, nota = "" }) {
  if (!items?.length) { el.innerHTML = `<h3>${titulo}</h3><p class="nota">Sin desglose publicado.</p>`; return; }
  el.innerHTML = `<h3>${titulo}</h3>${nota ? `<p class="nota">${nota}</p>` : ""}<div></div>` +
    tablaPlegable([dim === "especie" ? "Especie" : dim === "puerto" ? "Puerto" : "Flota", { t: "Toneladas", num: true }], items.map(([k, v]) => [enlace(meta, dim, k), num(v, 1)]));
  barrasRanking(el.querySelector("div"), {
    items, alEnlace: (n) => { const c = codigoDe(meta, dim, n); if (c) location.hash = `#/${SECCION[dim]}/${c}`; },
  });
}

export function noEncontrado(main, seccion, texto) {
  main.innerHTML = `<p class="migas"><a href="#/${seccion}">${texto}</a></p><h1>No encontrado</h1><p>No hay una ficha con ese código. <a href="#/${seccion}">Ver el listado</a>.</p>`;
  return "No encontrado";
}
