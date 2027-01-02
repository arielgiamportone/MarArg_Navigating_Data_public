import { bloqueSatelital } from "./satelital.js";
import { bloqueExportaciones } from "./exportaciones.js";
import { bloqueDistribucion } from "./distribucion.js";
import { datos, num, ton, pct, esc, h, normal, tablaOrdenable, descargarCSV, tablaPlegable, segmentado, t } from "../util.js";
import { kpisFicha, bloquesSerie, ranking, noEncontrado, comparador } from "./comun.js";
import { fotosEspecies, fotoEspecie, icono, calendario } from "../visual.js";

export const ingles = true;
export const GRUPO_EN = { "Crustáceos": "Crustaceans", Moluscos: "Molluscs", "Peces cartilaginosos": "Cartilaginous fish", "Peces óseos": "Bony fish" };
export const FLOTA_EN = { Altura: "Offshore fresh-fish", Arrastreros: "Freezer trawlers", Poteros: "Squid jiggers", Costeros: "Coastal",
  Tangoneros: "Outrigger trawlers", "Rada o ría": "Inshore (bays)", Surimeros: "Surimi vessels", Tramperos: "Trap vessels", Palangreros: "Longliners" };
/** Nombre de la especie en el idioma elegido (el inglés de la FAO, si lo hay). */
export const nombreEsp = (e) => t(e.nombre, e.ingles || e.nombre);
const grupoTxt = (g) => t(g, GRUPO_EN[g] ?? g);
const PROYECTOS = {
  "cfp-audit-intelligence": ["CFP Audit Intelligence", "https://github.com/arielgiamportone/cfp-audit-intelligence"],
  "trawl-design-lab": ["Trawl Design Lab", "https://github.com/arielgiamportone/trawl-design-lab"],
};

export async function render(main, { meta, params }) {
  const [especies, fotos] = await Promise.all([datos("especies.json"), fotosEspecies()]);
  if (params[0]) return ficha(main, meta, especies, params[0], fotos);
  const principales = especies.filter((e) => e.t12 && !e.agregado).sort((a, b) => b.t12 - a.t12).slice(0, 12);
  const grupos = [...new Set(especies.map((e) => e.grupo).filter(Boolean))].sort();
  main.innerHTML = `
  <section class="portada"><h1>${t("Especies", "Species")}</h1>
  <p class="bajada">${t(`${especies.length} especies y agrupamientos con nombre científico, código Alfa-3 de la FAO, desembarques recientes,
  estacionalidad y, si tienen cuota, los buques que la tienen.`, `${especies.length} species and groups with scientific name, FAO Alpha-3 code, recent landings, seasonality and, where there is a quota, the vessels that hold it.`)}</p></section>
  <section class="seccion"><h2>${t("Las que más se desembarcan", "The most landed")}</h2>
    <p class="nota">${t("Las 12 especies con más toneladas en los últimos 12 meses. Fotos de iNaturalist con licencia libre; el crédito está en cada ficha.", "The 12 species with the most tonnes in the last 12 months. Openly licensed photos from iNaturalist; credits are on each page.")}</p>
    <div class="galeria">${principales.map((e) => `<a href="#/especies/${e.codigo}">${fotoEspecie(e, fotos, { credito: false })}
      <span class="txt"><span class="n">${esc(nombreEsp(e))}</span>${e.cientifico ? `<span class="c">${esc(e.cientifico)}</span>` : ""}<span class="t">${num(e.t12)} t · ${pct(e.var12)}</span></span></a>`).join("")}</div></section>
  <section class="tarjeta seccion"><h2>${t("Todas", "All")}</h2>
    <div class="filtros" id="filtros"><label>${t("Buscar", "Search")}<input type="search" id="q" placeholder="${t("Nombre común, científico o código FAO", "Common or scientific name, or FAO code")}"></label></div>
    <div id="tabla"></div>
    <p><button class="boton" type="button" id="csv">${t("Descargar el catálogo (CSV)", "Download the catalogue (CSV)")}</button></p>
  </section>
  <section class="tarjeta seccion" id="comparar"></section>`;
  let grupo = "", soloCuota = false, conDatos = true;
  const f = main.querySelector("#filtros");
  f.append(segmentado([["", t("Todos los grupos", "All groups")], ...grupos.map((g) => [g, grupoTxt(g)])], grupo, (g) => { grupo = g; filtrar(); }, t("Grupo", "Group")));
  const chk = h(`<label style="display:flex;gap:.4rem;align-items:center;min-height:40px"><input type="checkbox" checked> ${t("Con desembarques recientes", "With recent landings")}</label>`);
  const chk2 = h(`<label style="display:flex;gap:.4rem;align-items:center;min-height:40px"><input type="checkbox"> ${t("Con cuota (CITC)", "With quota (ITQ)")}</label>`);
  f.append(chk, chk2);
  chk.querySelector("input").addEventListener("change", (e) => { conDatos = e.target.checked; filtrar(); });
  chk2.querySelector("input").addEventListener("change", (e) => { soloCuota = e.target.checked; filtrar(); });
  const tabla = tablaOrdenable([
    { clave: "nombre", t: t("Especie", "Species"), fmt: (v, r) => `${fotos[r.codigo] ? `<img class="miniatura" src="${fotos[r.codigo].mini ?? fotos[r.codigo].archivo}" alt="" loading="lazy" width="44" height="33">` : icono(r.grupo, "miniatura icono-grupo", r.nombre)} <a href="#/especies/${r.codigo}">${esc(nombreEsp(r))}</a>${r.citc ? ' <span class="etiqueta cuota">CITC</span>' : ""}` },
    { clave: "cientifico", t: t("Nombre científico", "Scientific name"), fmt: (v) => (v ? `<i>${esc(v)}</i>` : "—") },
    { clave: "alfa3", t: "FAO", fmt: (v) => esc(v ?? "—") },
    { clave: "grupo", t: t("Grupo", "Group"), fmt: (v) => esc(v ? grupoTxt(v) : "—") },
    { clave: "t12", t: t("Toneladas 12 meses", "Tonnes, 12 months"), num: true, fmt: (v) => num(v) },
    { clave: "var12", t: "Var.", num: true, fmt: (v) => pct(v) },
  ], { orden: "t12", porPagina: 25, leyenda: t("Especies", "Species") });
  main.querySelector("#tabla").append(tabla.el);
  const q = main.querySelector("#q");
  function filtrar() {
    const s = normal(q.value.trim());
    tabla.actualizar(especies.filter((e) => (!grupo || e.grupo === grupo) && (!soloCuota || e.citc) && (!conDatos || e.t12)
      && (!s || normal(`${e.nombre} ${e.cientifico} ${e.alfa3} ${e.ingles}`).includes(s))));
  }
  q.addEventListener("input", filtrar);
  filtrar();
  main.querySelector("#csv").addEventListener("click", () => descargarCSV("mararg_especies.csv", especies.map((e) => ({
    codigo: e.codigo, nombre: e.nombre, nombre_cientifico: e.cientifico, alfa3: e.alfa3, ingles: e.ingles, grupo: e.grupo,
    toneladas_12m: e.t12, variacion_pct: e.var12, participacion_pct: e.part, citc_buques: e.citc?.buques ?? null, citc_toneladas: e.citc?.toneladas ?? null }))));
  const orden = especies.filter((e) => e.t12 && !e.agregado).sort((a, b) => b.t12 - a.t12).map((e) => e.nombre);
  await comparador(main.querySelector("#comparar"), { dim: "especie", meta, nombres: orden, defecto: orden.slice(0, 3) });
  return t("Especies", "Species");
}

async function ficha(main, meta, especies, codigo, fotos) {
  const e = especies.find((x) => x.codigo === codigo);
  if (!e) return noEncontrado(main, "especies", t("Especies", "Species"));
  main.innerHTML = `
  <p class="migas"><a href="#/especies">${t("Especies", "Species")}</a>${e.grupo ? ` › ${esc(grupoTxt(e.grupo))}` : ""}</p>
  <div class="ficha-cab"><h1>${esc(nombreEsp(e))}</h1>${e.cientifico ? `<span><i>${esc(e.cientifico)}</i></span>` : ""}
    ${e.alfa3 ? `<span class="etiqueta" title="${t("Código Alfa-3 de la FAO (ASFIS)", "FAO Alpha-3 code (ASFIS)")}">FAO ${esc(e.alfa3)}</span>` : ""}
    ${t(e.ingles ? `<span class="etiqueta" lang="en">${esc(e.ingles)}</span>` : "", `<span class="etiqueta" lang="es">${esc(e.nombre)}</span>`)}
    ${e.agregado ? `<span class="etiqueta">${t("agrupamiento", "group")}</span>` : ""}</div>
  <div class="ficha-hero">${fotoEspecie(e, fotos)}
    <div class="datos-clave"><dl>
      ${e.grupo ? `<dt>${t("Grupo", "Group")}</dt><dd>${esc(grupoTxt(e.grupo))}</dd>` : ""}
      ${e.puertos?.top?.length ? `<dt>${t("Dónde se desembarca", "Where it is landed")}</dt><dd>${e.puertos.top.filter(([p]) => !p.startsWith("Otros")).slice(0, 3).map(([p]) => esc(p)).join(", ")} <span class="nota">(${e.puertos.anio})</span></dd>` : ""}
      ${e.flotas?.top?.length ? `<dt>${t("Con qué flota", "Main fleets")}</dt><dd>${e.flotas.top.slice(0, 2).map(([f]) => esc(t(f, FLOTA_EN[f] ?? f))).join(t(" y ", " and "))} <span class="nota">(${e.flotas.anio})</span></dd>` : ""}
      ${e.citc ? `<dt>${t("Cuota", "Quota")}</dt><dd>${t(`${num(e.citc.buques)} buques con CITC ${meta.buques?.cuotas?.anio ?? ""}`, `${num(e.citc.buques)} vessels with individual quotas (ITQ) ${meta.buques?.cuotas?.anio ?? ""}`)}</dd>` : ""}
    </dl>${calendario(e.estacionalidad)}</div></div>
  ${kpisFicha(e)}
  <div id="bloque-citc"></div>
  <div id="bloques-serie"></div>
  <div id="bloque-satelital"></div>
  <div id="bloque-expo"></div>
  <div id="bloque-dist"></div>
  <div class="rejilla r2 seccion">
    <section class="tarjeta" id="r-puertos"></section>
    <section class="tarjeta" id="r-flotas"></section>
  </div>
  <div class="rejilla r2 seccion" id="extras"></div>`;
  if (e.citc) await bloqueCitc(main.querySelector("#bloque-citc"), e, meta);
  if (e.codigo === "merluza-hubbsi") main.querySelector("#bloque-citc").insertAdjacentHTML("afterbegin", `<div class="aviso info"><strong>${t("Temporada.", "Season.")}</strong>${t("Esta especie tiene su propia página de seguimiento: acumulado frente a otros años, por stock y frente a la suma de las cuotas, puertos, flotas y la flota con cuota en el mar.", "This species has its own tracking page: cumulative landings against other years, by stock and against the sum of quotas, ports, fleets and the quota fleet at sea.")} <a href="#/merluza">${t("Ver la temporada de merluza", "See the hake season")}</a>.</div>`);
  if (e.codigo === "langostino") main.querySelector("#bloque-citc").innerHTML = `<div class="aviso info"><strong>${t("Temporada.", "Season.")}</strong>${t("Esta especie tiene su propia página de seguimiento: desembarques acumulados frente a otros años, puertos y flotas, la flota en el mar, la estimación satelital, el pronóstico y las exportaciones.", "This species has its own tracking page: cumulative landings against other years, ports and fleets, the fleet at sea, the satellite estimate, the forecast and exports.")} <a href="#/langostino">${t("Ver la temporada de langostino", "See the shrimp season")}</a>.</div>`;
  if (e.codigo === "calamar-illex") main.querySelector("#bloque-citc").innerHTML = `<div class="aviso info"><strong>${t("Temporada.", "Season.")}</strong>${t("Esta especie tiene su propia página de seguimiento: desembarques acumulados frente a otros años, poteros dentro y fuera de la ZEE y pronóstico.", "This species has its own tracking page: cumulative landings against other years, squid jiggers inside and outside the EEZ, and forecast.")} <a href="#/calamar">${t("Ver la temporada de calamar", "See the squid season")}</a>.</div>`;
  await bloquesSerie(main, meta, "especie", e.nombre, e.estacionalidad, nombreEsp(e));
  await bloqueSatelital(main.querySelector("#bloque-satelital"), e.nombre);
  await bloqueExportaciones(main.querySelector("#bloque-expo"), e.codigo);
  await bloqueDistribucion(main.querySelector("#bloque-dist"), e);
  ranking(main.querySelector("#r-puertos"), { items: e.puertos.top, dim: "puerto", meta, titulo: t(`Puertos de desembarque en ${e.puertos.anio}`, `Landing ports in ${e.puertos.anio}`), nota: t("Solo los puertos que la Subsecretaría detalla por especie.", "Only the ports the Undersecretariat breaks down by species."), traducir: (n) => (n === "Otros puertos" ? t(n, "Other ports") : n) });
  ranking(main.querySelector("#r-flotas"), { items: e.flotas.top, dim: "flota", meta, titulo: t(`Flotas en ${e.flotas.anio}`, `Fleets in ${e.flotas.anio}`), traducir: (n) => t(n, FLOTA_EN[n] ?? n) });
  const extras = main.querySelector("#extras");
  if (e.stocks.length) {
    extras.insertAdjacentHTML("beforeend", `<section class="tarjeta"><h2>${t("Stocks o unidades de manejo", "Stocks or management units")}</h2><p class="nota">${t("Toneladas acumuladas desde 2020 según el stock declarado.", "Tonnes since 2020 by reported stock.")}</p>${
      tablaPlegable(["Stock", { t: t("Toneladas", "Tonnes"), num: true }], e.stocks.map(([k, v]) => [esc(k), num(v)]), t("Ver la tabla", "Show the table")).replace("<details", "<details open")}</section>`);
  }
  if (e.otros_proyectos.length) {
    extras.insertAdjacentHTML("beforeend", `<section class="tarjeta"><h2>${t("En otros proyectos", "In other projects")}</h2><p class="nota">${t("La misma especie, con el mismo código común, en los proyectos del ecosistema.", "The same species, with the same shared code, in the other projects of the ecosystem.")}</p><ul>${
      e.otros_proyectos.map((p) => { const [n, u] = PROYECTOS[p.proyecto] ?? [p.proyecto, null]; return `<li>${u ? `<a href="${u}">${esc(n)}</a>` : esc(n)} · <code>${esc(p.id)}</code></li>`; }).join("")}</ul></section>`);
  }
  return nombreEsp(e);
}

async function bloqueCitc(el, e, meta) {
  const buques = await datos("buques.json");
  const lista = buques.flatMap((b) => b.cuotas.filter((c) => c.especie === e.citc.especie).map((c) => ({ ...b, pct: c.pct, t: c.t })))
    .sort((a, b) => b.pct - a.pct);
  const top = lista.slice(0, 10);
  const pctTop = top.reduce((s, x) => s + x.pct, 0);
  const vieira = e.citc.especie === "Vieira patagónica";
  el.innerHTML = `<section class="tarjeta seccion"><h2>${t(`Cuota 2026: ${num(e.citc.buques)} buques`, `2026 quota: ${num(e.citc.buques)} vessels`)}</h2>
  <p class="nota">${t("Cuotas Individuales Transferibles de Captura asignadas por la", "Individual transferable quotas (ITQ) allocated by")} <a href="${meta.buques.cuotas.url}">${esc(meta.buques.cuotas.norma)}</a>.
  ${vieira ? t("La vieira se asigna como porcentaje por unidad de manejo.", "Scallop quota is allocated as a percentage per management unit.") : t(`Los 10 primeros concentran el ${num(pctTop, 1)} % de la CITC; ${num(e.citc.toneladas)} t en total.`, `The top 10 hold ${num(pctTop, 1)}% of the quota; ${num(e.citc.toneladas)} t in total.`)}</p>
  ${e.citc.especie === "Merluza de cola" ? `<div class="aviso"><strong>${t("Aviso sobre la fuente.", "Note on the source.")}</strong>${t("En el anexo de merluza de cola las toneladas por buque no suman el total declarado por la propia norma (los porcentajes sí). Se publican tal como figuran.", "In the hoki annex, the tonnes per vessel do not add up to the total stated by the regulation itself (the percentages do). They are published as they appear.")}</div>` : ""}
  <div class="envoltura"><table><thead><tr><th>${t("Buque", "Vessel")}</th><th>${t("Titular", "Holder")}</th><th class="num">${t("CITC %", "ITQ %")}</th>${vieira ? "" : `<th class="num">${t("Toneladas 2026", "Tonnes 2026")}</th>`}</tr></thead><tbody>
  ${top.map((b) => `<tr><td><a href="#/buques/${b.id}">${esc(b.nombre)}</a></td><td>${esc(b.titular ?? "—")}</td><td class="num">${num(b.pct, 3)}</td>${vieira ? "" : `<td class="num">${num(b.t, 1)}</td>`}</tr>`).join("")}
  </tbody></table></div>
  <p><a class="boton" href="#/buques?especie=${encodeURIComponent(e.citc.especie)}">${t(`Ver los ${num(lista.length)} buques`, `See the ${num(lista.length)} vessels`)}</a>
  ${e.citc.especie === "Merluza hubbsi" ? ` <a class="boton" href="#/cuotas">${t("Cuota frente a actividad", "Quota versus activity")}</a>` : ""}</p></section>`;
}
