// Piezas compartidas por las fichas de puerto, especie y flota.
import { datos, num, ton, delta, mes, esc, tablaPlegable, descargarCSV, MESES_LARGOS, t } from "../util.js";
import { lineaMensual, perfilEstacional, barrasRanking, barrasAnuales } from "../graficos.js";

export const SECCION = { puerto: "puertos", especie: "especies", flota: "flotas" };
/** Por puerto y flota no hay desglose publicado de 2000 a 2007; por especie, sí (informe de la SSPyA 2008-2013). */
export const HUECO_DESGLOSE = { hueco: [2000, 2007], get textoHueco() { return t("Sin desglose\npublicado\n2000-2007", "No breakdown\npublished\n2000-2007"); } };
/** El hueco que corresponde a cada dimensión en la serie anual: ninguno en el total y las especies. */
export const huecoDe = (dim) => (dim === "puerto" || dim === "flota" ? HUECO_DESGLOSE : {});

export function codigoDe(meta, dim, nombre) {
  return (meta.codigos.serie[`${dim}|${nombre}`] || "").replace(`${dim}-`, "");
}

export function enlace(meta, dim, nombre) {
  const c = codigoDe(meta, dim, nombre);
  return c ? `<a href="#/${SECCION[dim]}/${c}">${esc(nombre)}</a>` : esc(nombre);
}

export function kpisFicha(x, extra = "") {
  return `<div class="kpis">
    <div class="kpi"><span class="etq">${t("Últimos 12 meses", "Last 12 months")}</span><span class="val">${ton(x.t12)}</span><span class="det">${delta(x.var12)}</span></div>
    <div class="kpi"><span class="etq">${t("Participación en el total", "Share of the total")}</span><span class="val">${x.part == null ? "—" : `${num(x.part, x.part < 1 ? 2 : 1)}${t(" %", "%")}`}</span><span class="det">${t("del país, mismos 12 meses", "of the country, same 12 months")}</span></div>
    ${x.estacionalidad ? `<div class="kpi"><span class="etq">${t("Meses más altos", "Peak months")}</span><span class="val" style="font-size:1.15rem">${x.estacionalidad.altos.map((m) => MESES_LARGOS[m - 1]).join(", ")}</span><span class="det">${t("fuerza estacional", "seasonal strength")} ${num(x.estacionalidad.fuerza, 2)} (${t("0 a 1", "0 to 1")})</span></div>` : ""}
    ${extra}
  </div>`;
}

/** Serie mensual con pronóstico, estacionalidad y serie anual de una dimensión. */
export async function bloquesSerie(main, meta, dim, nombre, est = null, etiqueta = nombre) {
  const [series, pron, anual] = await Promise.all([datos("series.json"), datos("pronostico.json").catch(() => null), datos("anual.json")]);
  const valores = series.series[dim]?.[nombre];
  const clave = meta.codigos.serie[`${dim}|${nombre}`];
  const pr = pron?.series?.[clave] ?? null;
  const contenedor = main.querySelector("#bloques-serie");
  if (!valores) {
    contenedor.innerHTML = `<p class="nota">${t(`Sin serie mensual para esta ${dim}.`, "No monthly series.")}</p>`;
    return;
  }
  const sa = anual.series[dim]?.[nombre];
  contenedor.innerHTML = `
    <section class="tarjeta">
      <h2>${t(`Desembarques mensuales${pr ? " y pronóstico" : ""}`, `Monthly landings${pr ? " and forecast" : ""}`)}</h2>
      <p class="nota">${t("Toneladas por mes.", "Tonnes per month.")}${pr ? t(` Pronóstico del modelo ${esc(pr.nombre_modelo)}, con intervalo del 80 %: <a href="#/pronostico/${clave}">cómo se evaluó</a>.`, ` Forecast from a ${esc(pr.nombre_modelo)} model with an 80% interval: <a href="#/pronostico/${clave}">how it was evaluated</a> (in Spanish).`) : ""}</p>
      <div class="grafico alto" id="g-mensual" role="img" aria-label="${t("Línea de desembarques mensuales", "Monthly landings line")}"></div>
      <div id="t-mensual"></div>
      <p><button class="boton" type="button" id="csv-mensual">${t("Descargar la serie mensual (CSV)", "Download the monthly series (CSV)")}</button></p>
    </section>
    <div class="rejilla r2 seccion">
      <section class="tarjeta" id="b-estacional"><h2>${t("Estacionalidad", "Seasonality")}</h2><div class="grafico bajo" id="g-estacional" role="img" aria-label="${t("Efecto de cada mes respecto de un mes típico", "Effect of each month against a typical month")}"></div><div id="t-estacional"></div></section>
      <section class="tarjeta" id="b-anual"><h2>${t("Por año", "By year")}</h2><p class="nota">${dim === "especie" ? t("1989-1999 del Ministerio; 2000-2013, del informe impreso de la Subsecretaría «Evolución de los desembarques 2008-2013»; desde 2014, de sus tablas.", "1989-1999 from the Ministry; 2000-2013 from the printed report «Evolución de los desembarques 2008-2013» of the Undersecretariat of Fisheries; from 2014, its tables.") : t("1989-1999 del Ministerio; 2008-2013, del informe impreso de la Subsecretaría; desde 2014, de sus tablas. De 2000 a 2007 no hay un desglose por puerto ni por flota publicado.", "1989-1999 from the Ministry; 2008-2013 from the printed report of the Undersecretariat of Fisheries; from 2014, its tables. There is no published breakdown by port or fleet for 2000-2007.")}</p><div class="grafico bajo" id="g-anual" role="img" aria-label="${t("Barras anuales", "Annual bars")}"></div></section>
    </div>`;
  lineaMensual(contenedor.querySelector("#g-mensual"), {
    fechas: series.fechas, series: [{ nombre: etiqueta, valores }], pronostico: pr?.f ?? null, incompletos: series.incompletos, zoomDesde: "2019-01",
  });
  const filas = series.fechas.map((f, i) => [f, valores[i]]).filter((x) => x[1] !== null);
  contenedor.querySelector("#t-mensual").innerHTML = tablaPlegable([t("Mes", "Month"), { t: t("Toneladas", "Tonnes"), num: true }],
    [...filas.slice(-24).map(([f, v]) => [mes(f), num(v, 1)]), ...(pr?.f ?? []).map(([f, v, lo, hi]) => [`${mes(f)} (${t("pronóstico", "forecast")})`, `${num(v)} [${num(lo)}–${num(hi)}]`])]);
  contenedor.querySelector("#csv-mensual").addEventListener("click", () =>
    descargarCSV(`mararg_${clave}.csv`, filas.map(([f, v]) => ({ mes: f, [dim]: nombre, toneladas: v, parcial: series.incompletos.includes(f) }))));
  if (est) {
    perfilEstacional(contenedor.querySelector("#g-estacional"), est.perfil);
    contenedor.querySelector("#t-estacional").innerHTML = `<p class="nota">${t("Barra azul: el mes suele estar por encima de un mes típico; roja: por debajo. Componente estacional (STL) de la serie en logaritmos.", "Blue bar: the month is usually above a typical month; red: below. Seasonal component (STL) of the log series.")}</p>` +
      tablaPlegable([t("Mes", "Month"), { t: t("Efecto", "Effect"), num: true }], est.perfil.map((v, i) => [MESES_LARGOS[i], `${v > 0 ? "+" : ""}${num((Math.exp(v) - 1) * 100, 1)}${t(" %", "%")}`]));
  } else {
    contenedor.querySelector("#g-estacional").remove();
    contenedor.querySelector("#b-estacional").insertAdjacentHTML("beforeend", `<p class="nota">${t("La serie es demasiado corta o tiene demasiados meses sin desembarques para estimar un perfil fiable.", "The series is too short or has too many months without landings to estimate a reliable profile.")}</p>`);
  }
  if (sa) {
    const anios = [];
    for (let a = 1989; a <= meta.portada.anio_actual; a++) anios.push(a);
    barrasAnuales(contenedor.querySelector("#g-anual"), { anios, valores: anios.map((a) => sa[a] ?? null), incompletos: anual.incompletos, ...huecoDe(dim) });
  } else contenedor.querySelector("#b-anual").remove();
}

export function ranking(el, { items, dim, meta, titulo, nota = "", traducir = (n) => n }) {
  if (!items?.length) { el.innerHTML = `<h3>${titulo}</h3><p class="nota">${t("Sin desglose publicado.", "No published breakdown.")}</p>`; return; }
  el.innerHTML = `<h3>${titulo}</h3>${nota ? `<p class="nota">${nota}</p>` : ""}<div></div>` +
    tablaPlegable([dim === "especie" ? t("Especie", "Species") : dim === "puerto" ? t("Puerto", "Port") : t("Flota", "Fleet"), { t: t("Toneladas", "Tonnes"), num: true }], items.map(([k, v]) => [enlace(meta, dim, k), num(v, 1)]));
  barrasRanking(el.querySelector("div"), {
    items: items.map(([k, v]) => [traducir(k), v]),
    alEnlace: (n) => { const k = items.find(([x]) => traducir(x) === n)?.[0] ?? n; const c = codigoDe(meta, dim, k); if (c) location.hash = `#/${SECCION[dim]}/${c}`; },
  });
}

export function noEncontrado(main, seccion, texto) {
  main.innerHTML = `<p class="migas"><a href="#/${seccion}">${texto}</a></p><h1>${t("No encontrado", "Not found")}</h1><p>${t("No hay una ficha con ese código.", "There is no page with that code.")} <a href="#/${seccion}">${t("Ver el listado", "See the list")}</a>.</p>`;
  return t("No encontrado", "Not found");
}

/**
 * Comparador: hasta 4 especies o flotas en un mismo gráfico, mensual (desde 2008) o anual (desde 1989).
 * Cada entidad toma el primer color libre y lo conserva mientras está elegida (el color sigue a la entidad).
 */
export async function comparador(el, { dim, meta, nombres, defecto }) {
  const [series, anual] = await Promise.all([datos("series.json"), datos("anual.json")]);
  const { lineas, colores } = await import("../graficos.js");
  const MAX = 4;
  const plural = dim === "especie" ? t("especies", "species") : t("flotas", "fleets");
  let vista = "anual";
  const elegidos = new Map(); // nombre → índice de color
  el.innerHTML = `<h2>${t(`Comparar ${plural}`, `Compare ${plural}`)}</h2>
    <p class="nota">${dim === "especie" ? t(`Hasta ${MAX} a la vez. Anual: desde 1989; mensual: desde 2008.`, `Up to ${MAX} at a time. Annual: since 1989; monthly: since 2008.`) : t(`Hasta ${MAX} a la vez. Anual: desde 1989 (sin 2000-2007 por ${dim}); mensual: desde 2008.`, `Up to ${MAX} at a time. Annual: since 1989 (no 2000-2007 breakdown); monthly: since 2008.`)}</p>
    <div class="filtros"><label>${t("Agregar", "Add")}<select><option value="">${t("Elegí…", "Choose…")}</option>${nombres.map((n) => `<option>${esc(n)}</option>`).join("")}</select></label><span class="vista"></span></div>
    <div class="chips" aria-live="polite"></div>
    <div class="grafico alto" role="img" aria-label="${t("Comparación de", "Comparison of")} ${plural}"></div><div class="tabla"></div>`;
  const sel = el.querySelector("select");
  const chips = el.querySelector(".chips");
  const g = el.querySelector(".grafico");
  const { segmentado } = await import("../util.js");
  el.querySelector(".vista").append(segmentado([["anual", t("Por año", "By year")], ["mensual", t("Por mes", "By month")]], vista, (v) => { vista = v; pintar(); }, t("Vista", "View")));
  let grafico = null;
  function agregar(n) {
    if (!n || elegidos.has(n) || elegidos.size >= MAX) return;
    const usados = new Set(elegidos.values());
    elegidos.set(n, [0, 1, 2, 3].find((i) => !usados.has(i)));
  }
  function pintar() {
    const c = colores();
    chips.innerHTML = [...elegidos].map(([n, i]) => `<span class="chip"><i style="background:${c.cat[i]}"></i>${esc(n)}<button type="button" aria-label="${t("Quitar", "Remove")} ${esc(n)}" data-n="${esc(n)}">×</button></span>`).join("")
      || `<span class="nota">${t("Elegí al menos una.", "Choose at least one.")}</span>`;
    chips.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => { elegidos.delete(b.dataset.n); pintar(); }));
    sel.disabled = elegidos.size >= MAX;
    grafico?.dispose();
    let x, filas;
    if (vista === "anual") {
      x = []; for (let a = 1989; a <= meta.portada.anio_actual; a++) x.push(String(a));
      filas = [...elegidos].map(([n, i]) => ({ nombre: n, color: c.cat[i], valores: x.map((a) => (dim !== "especie" && Number(a) >= 2000 && Number(a) <= 2007) ? null : (anual.series[dim]?.[n]?.[a] ?? null)) }));
    } else {
      const desde = Math.max(0, series.fechas.indexOf("2008-01"));
      x = series.fechas.slice(desde);
      filas = [...elegidos].map(([n, i]) => ({ nombre: n, color: c.cat[i], valores: (series.series[dim]?.[n] ?? []).slice(desde).map((v, j) => (series.incompletos.includes(x[j]) ? null : v)) }));
    }
    grafico = filas.length ? lineas(g, { x, series: filas, formatoX: vista === "anual" ? (v) => v : (v) => (v.endsWith("-01") ? v.slice(0, 4) : ""), etiquetaX: vista === "anual" ? (v) => v : (v) => mes(v, true) }) : null;
    el.querySelector(".tabla").innerHTML = filas.length ? tablaPlegable([vista === "anual" ? t("Año", "Year") : t("Mes", "Month"), ...filas.map((f) => ({ t: f.nombre, num: true }))],
      x.map((a, j) => [vista === "anual" ? a : mes(a), ...filas.map((f) => num(f.valores[j]))]).filter((r) => r.slice(1).some((v) => v !== "—"))) : "";
  }
  sel.addEventListener("change", () => { agregar(sel.value); sel.value = ""; pintar(); });
  defecto.forEach(agregar);
  pintar();
}
