import { bloqueSatelital } from "./satelital.js";
import { bloqueExportaciones } from "./exportaciones.js";
import { bloqueDistribucion } from "./distribucion.js";
import { datos, num, ton, pct, esc, h, normal, tablaOrdenable, descargarCSV, tablaPlegable, segmentado } from "../util.js";
import { kpisFicha, bloquesSerie, ranking, noEncontrado, comparador } from "./comun.js";
import { fotosEspecies, fotoEspecie, icono, calendario } from "../visual.js";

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
  <section class="portada"><h1>Especies</h1>
  <p class="bajada">${especies.length} especies y agrupamientos con nombre científico, código Alfa-3 de la FAO, desembarques recientes,
  estacionalidad y, si tienen cuota, los buques que la tienen.</p></section>
  <section class="seccion"><h2>Las que más se desembarcan</h2>
    <p class="nota">Las 12 especies con más toneladas en los últimos 12 meses. Fotos de iNaturalist con licencia libre; el crédito está en cada ficha.</p>
    <div class="galeria">${principales.map((e) => `<a href="#/especies/${e.codigo}">${fotoEspecie(e, fotos, { credito: false })}
      <span class="txt"><span class="n">${esc(e.nombre)}</span>${e.cientifico ? `<span class="c">${esc(e.cientifico)}</span>` : ""}<span class="t">${num(e.t12)} t · ${pct(e.var12)}</span></span></a>`).join("")}</div></section>
  <section class="tarjeta seccion"><h2>Todas</h2>
    <div class="filtros" id="filtros"><label>Buscar<input type="search" id="q" placeholder="Nombre común, científico o código FAO"></label></div>
    <div id="tabla"></div>
    <p><button class="boton" type="button" id="csv">Descargar el catálogo (CSV)</button></p>
  </section>
  <section class="tarjeta seccion" id="comparar"></section>`;
  let grupo = "", soloCuota = false, conDatos = true;
  const f = main.querySelector("#filtros");
  f.append(segmentado([["", "Todos los grupos"], ...grupos.map((g) => [g, g])], grupo, (g) => { grupo = g; filtrar(); }, "Grupo"));
  const chk = h(`<label style="display:flex;gap:.4rem;align-items:center;min-height:40px"><input type="checkbox" checked> Con desembarques recientes</label>`);
  const chk2 = h(`<label style="display:flex;gap:.4rem;align-items:center;min-height:40px"><input type="checkbox"> Con cuota (CITC)</label>`);
  f.append(chk, chk2);
  chk.querySelector("input").addEventListener("change", (e) => { conDatos = e.target.checked; filtrar(); });
  chk2.querySelector("input").addEventListener("change", (e) => { soloCuota = e.target.checked; filtrar(); });
  const t = tablaOrdenable([
    { clave: "nombre", t: "Especie", fmt: (v, r) => `${fotos[r.codigo] ? `<img class="miniatura" src="${fotos[r.codigo].mini ?? fotos[r.codigo].archivo}" alt="" loading="lazy" width="44" height="33">` : icono(r.grupo, "miniatura icono-grupo", r.nombre)} <a href="#/especies/${r.codigo}">${esc(v)}</a>${r.citc ? ' <span class="etiqueta cuota">CITC</span>' : ""}` },
    { clave: "cientifico", t: "Nombre científico", fmt: (v) => (v ? `<i>${esc(v)}</i>` : "—") },
    { clave: "alfa3", t: "FAO", fmt: (v) => esc(v ?? "—") },
    { clave: "grupo", t: "Grupo", fmt: (v) => esc(v || "—") },
    { clave: "t12", t: "Toneladas 12 meses", num: true, fmt: (v) => num(v) },
    { clave: "var12", t: "Var.", num: true, fmt: (v) => pct(v) },
  ], { orden: "t12", porPagina: 25, leyenda: "Especies" });
  main.querySelector("#tabla").append(t.el);
  const q = main.querySelector("#q");
  function filtrar() {
    const s = normal(q.value.trim());
    t.actualizar(especies.filter((e) => (!grupo || e.grupo === grupo) && (!soloCuota || e.citc) && (!conDatos || e.t12)
      && (!s || normal(`${e.nombre} ${e.cientifico} ${e.alfa3} ${e.ingles}`).includes(s))));
  }
  q.addEventListener("input", filtrar);
  filtrar();
  main.querySelector("#csv").addEventListener("click", () => descargarCSV("mararg_especies.csv", especies.map((e) => ({
    codigo: e.codigo, nombre: e.nombre, nombre_cientifico: e.cientifico, alfa3: e.alfa3, ingles: e.ingles, grupo: e.grupo,
    toneladas_12m: e.t12, variacion_pct: e.var12, participacion_pct: e.part, citc_buques: e.citc?.buques ?? null, citc_toneladas: e.citc?.toneladas ?? null }))));
  const orden = especies.filter((e) => e.t12 && !e.agregado).sort((a, b) => b.t12 - a.t12).map((e) => e.nombre);
  await comparador(main.querySelector("#comparar"), { dim: "especie", meta, nombres: orden, defecto: orden.slice(0, 3) });
  return "Especies";
}

async function ficha(main, meta, especies, codigo, fotos) {
  const e = especies.find((x) => x.codigo === codigo);
  if (!e) return noEncontrado(main, "especies", "Especies");
  main.innerHTML = `
  <p class="migas"><a href="#/especies">Especies</a>${e.grupo ? ` › ${esc(e.grupo)}` : ""}</p>
  <div class="ficha-cab"><h1>${esc(e.nombre)}</h1>${e.cientifico ? `<span><i>${esc(e.cientifico)}</i></span>` : ""}
    ${e.alfa3 ? `<span class="etiqueta" title="Código Alfa-3 de la FAO (ASFIS)">FAO ${esc(e.alfa3)}</span>` : ""}
    ${e.ingles ? `<span class="etiqueta" lang="en">${esc(e.ingles)}</span>` : ""}
    ${e.agregado ? `<span class="etiqueta">agrupamiento</span>` : ""}</div>
  <div class="ficha-hero">${fotoEspecie(e, fotos)}
    <div class="datos-clave"><dl>
      ${e.grupo ? `<dt>Grupo</dt><dd>${esc(e.grupo)}</dd>` : ""}
      ${e.puertos?.top?.length ? `<dt>Dónde se desembarca</dt><dd>${e.puertos.top.filter(([p]) => !p.startsWith("Otros")).slice(0, 3).map(([p]) => esc(p)).join(", ")} <span class="nota">(${e.puertos.anio})</span></dd>` : ""}
      ${e.flotas?.top?.length ? `<dt>Con qué flota</dt><dd>${e.flotas.top.slice(0, 2).map(([f]) => esc(f)).join(" y ")} <span class="nota">(${e.flotas.anio})</span></dd>` : ""}
      ${e.citc ? `<dt>Cuota</dt><dd>${num(e.citc.buques)} buques con CITC ${meta.buques?.cuotas?.anio ?? ""}</dd>` : ""}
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
  if (e.codigo === "merluza-hubbsi") main.querySelector("#bloque-citc").insertAdjacentHTML("afterbegin", `<div class="aviso info"><strong>Temporada.</strong>Esta especie tiene su propia página de seguimiento: acumulado frente a otros años, por stock y frente a la suma de las cuotas, puertos, flotas y la flota con cuota en el mar. <a href="#/merluza">Ver la temporada de merluza</a>.</div>`);
  if (e.codigo === "langostino") main.querySelector("#bloque-citc").innerHTML = `<div class="aviso info"><strong>Temporada.</strong>Esta especie tiene su propia página de seguimiento: desembarques acumulados frente a otros años, puertos y flotas, la flota en el mar, la estimación satelital, el pronóstico y las exportaciones. <a href="#/langostino">Ver la temporada de langostino</a>.</div>`;
  if (e.codigo === "calamar-illex") main.querySelector("#bloque-citc").innerHTML = `<div class="aviso info"><strong>Temporada.</strong>Esta especie tiene su propia página de seguimiento: desembarques acumulados frente a otros años, poteros dentro y fuera de la ZEE y pronóstico. <a href="#/calamar">Ver la temporada de calamar</a>.</div>`;
  await bloquesSerie(main, meta, "especie", e.nombre, e.estacionalidad);
  await bloqueSatelital(main.querySelector("#bloque-satelital"), e.nombre);
  await bloqueExportaciones(main.querySelector("#bloque-expo"), e.codigo);
  await bloqueDistribucion(main.querySelector("#bloque-dist"), e);
  ranking(main.querySelector("#r-puertos"), { items: e.puertos.top, dim: "puerto", meta, titulo: `Puertos de desembarque en ${e.puertos.anio}`, nota: "Solo los puertos que la Subsecretaría detalla por especie." });
  ranking(main.querySelector("#r-flotas"), { items: e.flotas.top, dim: "flota", meta, titulo: `Flotas en ${e.flotas.anio}` });
  const extras = main.querySelector("#extras");
  if (e.stocks.length) {
    extras.insertAdjacentHTML("beforeend", `<section class="tarjeta"><h2>Stocks o unidades de manejo</h2><p class="nota">Toneladas acumuladas desde 2020 según el stock declarado.</p>${
      tablaPlegable(["Stock", { t: "Toneladas", num: true }], e.stocks.map(([k, v]) => [esc(k), num(v)]), "Ver la tabla").replace("<details", "<details open")}</section>`);
  }
  if (e.otros_proyectos.length) {
    extras.insertAdjacentHTML("beforeend", `<section class="tarjeta"><h2>En otros proyectos</h2><p class="nota">La misma especie, con el mismo código común, en los proyectos del ecosistema.</p><ul>${
      e.otros_proyectos.map((p) => { const [n, u] = PROYECTOS[p.proyecto] ?? [p.proyecto, null]; return `<li>${u ? `<a href="${u}">${esc(n)}</a>` : esc(n)} · <code>${esc(p.id)}</code></li>`; }).join("")}</ul></section>`);
  }
  return e.nombre;
}

async function bloqueCitc(el, e, meta) {
  const buques = await datos("buques.json");
  const lista = buques.flatMap((b) => b.cuotas.filter((c) => c.especie === e.citc.especie).map((c) => ({ ...b, pct: c.pct, t: c.t })))
    .sort((a, b) => b.pct - a.pct);
  const top = lista.slice(0, 10);
  const pctTop = top.reduce((s, x) => s + x.pct, 0);
  const vieira = e.citc.especie === "Vieira patagónica";
  el.innerHTML = `<section class="tarjeta seccion"><h2>Cuota 2026: ${num(e.citc.buques)} buques</h2>
  <p class="nota">Cuotas Individuales Transferibles de Captura asignadas por la <a href="${meta.buques.cuotas.url}">${esc(meta.buques.cuotas.norma)}</a>.
  ${vieira ? "La vieira se asigna como porcentaje por unidad de manejo." : `Los 10 primeros concentran el ${num(pctTop, 1)} % de la CITC; ${num(e.citc.toneladas)} t en total.`}</p>
  ${e.citc.especie === "Merluza de cola" ? `<div class="aviso"><strong>Aviso sobre la fuente.</strong>En el anexo de merluza de cola las toneladas por buque no suman el total declarado por la propia norma (los porcentajes sí). Se publican tal como figuran.</div>` : ""}
  <div class="envoltura"><table><thead><tr><th>Buque</th><th>Titular</th><th class="num">CITC %</th>${vieira ? "" : '<th class="num">Toneladas 2026</th>'}</tr></thead><tbody>
  ${top.map((b) => `<tr><td><a href="#/buques/${b.id}">${esc(b.nombre)}</a></td><td>${esc(b.titular ?? "—")}</td><td class="num">${num(b.pct, 3)}</td>${vieira ? "" : `<td class="num">${num(b.t, 1)}</td>`}</tr>`).join("")}
  </tbody></table></div>
  <p><a class="boton" href="#/buques?especie=${encodeURIComponent(e.citc.especie)}">Ver los ${num(lista.length)} buques</a>
  ${e.citc.especie === "Merluza hubbsi" ? ' <a class="boton" href="#/cuotas">Cuota frente a actividad</a>' : ""}</p></section>`;
}
