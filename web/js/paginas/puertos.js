import { datos, num, ton, pct, esc, h, tablaOrdenable, descargarCSV, tablaPlegable } from "../util.js";
import { colores, barrasSimples, barrasApiladas } from "../graficos.js";
import { crearMapa } from "../mapa.js";
import { kpisFicha, bloquesSerie, ranking, noEncontrado } from "./comun.js";

export async function render(main, { meta, params }) {
  const puertos = await datos("puertos.json");
  if (params[0]) return ficha(main, meta, puertos, params[0]);
  main.innerHTML = `
  <section class="portada"><h1>Puertos</h1>
  <p class="bajada">${puertos.length} puertos y agrupamientos de la Subsecretaría de Pesca y Acuicultura. Toneladas de los últimos 12 meses y su variación contra los 12 anteriores.</p></section>
  <div class="rejilla r2">
    <section class="tarjeta"><div class="mapa alto" id="mapa" role="region" aria-label="Mapa de puertos"></div>
    <p class="nota">Área del círculo proporcional a las toneladas. Los «otros puertos» no tienen ubicación propia.</p></section>
    <section class="tarjeta"><div class="filtros"><label>Buscar<input type="search" id="q" placeholder="Puerto o provincia"></label>
    <button class="boton" type="button" id="csv">Descargar (CSV)</button></div><div id="tabla"></div></section>
  </div>`;
  const t = tablaOrdenable([
    { clave: "nombre", t: "Puerto", fmt: (v, r) => `<a href="#/puertos/${r.codigo}">${esc(v)}</a>` },
    { clave: "provincia", t: "Provincia" },
    { clave: "t12", t: "Toneladas 12 meses", num: true, fmt: (v) => num(v) },
    { clave: "var12", t: "Var.", num: true, fmt: (v) => pct(v) },
    { clave: "part", t: "Part.", num: true, fmt: (v) => (v == null ? "—" : `${num(v, 1)} %`) },
  ], { orden: "t12", porPagina: 30, leyenda: "Puertos" });
  main.querySelector("#tabla").append(t.el);
  const q = main.querySelector("#q");
  const filtrar = () => {
    const s = q.value.trim().toLowerCase();
    t.actualizar(puertos.filter((p) => !s || `${p.nombre} ${p.provincia}`.toLowerCase().includes(s)));
  };
  q.addEventListener("input", filtrar);
  filtrar();
  main.querySelector("#csv").addEventListener("click", () => descargarCSV("mararg_puertos.csv",
    puertos.map(({ codigo, nombre, provincia, lat, lon, t12, var12, part }) => ({ codigo, nombre, provincia, lat, lon, toneladas_12m: t12, variacion_pct: var12, participacion_pct: part }))));
  const c = colores();
  const m = crearMapa(main.querySelector("#mapa"), { centro: [-44, -63], zoom: 4 });
  const max = Math.max(...puertos.map((x) => x.t12 || 0));
  for (const x of puertos.filter((p) => p.lat && p.t12)) {
    L.circleMarker([x.lat, x.lon], { radius: 4 + 26 * Math.sqrt(x.t12 / max), color: c.superficie, weight: 2, fillColor: c.s1, fillOpacity: 0.75 })
      .bindTooltip(`<b>${esc(x.nombre)}</b><br>${ton(x.t12)}`).on("click", () => { location.hash = `#/puertos/${x.codigo}`; }).addTo(m);
  }
  return "Puertos";
}

async function ficha(main, meta, puertos, codigo) {
  const p = puertos.find((x) => x.codigo === codigo);
  if (!p) return noEncontrado(main, "puertos", "Puertos");
  const ult = p.hhi.at(-1);
  main.innerHTML = `
  <p class="migas"><a href="#/puertos">Puertos</a> › ${esc(p.provincia)}</p>
  <div class="ficha-cab"><h1>${esc(p.nombre)}</h1><span class="etiqueta">${esc(p.provincia)}</span></div>
  ${kpisFicha(p, ult ? `<div class="kpi"><span class="etq">Especie principal ${ult[0]}</span><span class="val" style="font-size:1.15rem">${esc(ult[2])}</span><span class="det">${num(ult[3], 1)} % del puerto · HHI ${num(ult[1])}</span></div>` : "")}
  <div id="bloques-serie"></div>
  <div class="rejilla r2 seccion">
    <section class="tarjeta" id="r-especies"></section>
    <section class="tarjeta" id="r-flotas"></section>
  </div>
  <section class="tarjeta seccion" id="b-flotas-anual"><h2>Flotas que descargan aquí, año por año</h2>
    <p class="nota">Toneladas por tipo de flota desde 2008 (Subsecretaría de Pesca y Acuicultura; 2008-2013, de su informe impreso). Cada flota tiene el mismo color en todos los puertos.</p>
    <div class="grafico alto" id="g-flotas-anual" role="img" aria-label="Barras apiladas de toneladas por flota y año"></div><div id="t-flotas-anual"></div></section>
  <div class="rejilla r2 seccion">
    <section class="tarjeta" id="b-hhi"><h2>Concentración por especie</h2>
    <p class="nota">Índice de Herfindahl-Hirschman (0 a 10.000): cuanto más alto, más depende el puerto de pocas especies. Por encima de 2.500 se considera muy concentrado.</p>
    <div class="grafico bajo" id="g-hhi" role="img" aria-label="Índice de concentración por año"></div><div id="t-hhi"></div></section>
    <section class="tarjeta"><h2>Ubicación</h2><div class="mapa" id="mapa" style="height:300px" role="region" aria-label="Ubicación del puerto"></div></section>
  </div>`;
  await bloquesSerie(main, meta, "puerto", p.nombre, p.estacionalidad);
  ranking(main.querySelector("#r-especies"), { items: p.especies.top, dim: "especie", meta, titulo: `Especies desembarcadas en ${p.especies.anio}`, nota: p.especies.anio === meta.portada.anio_actual ? "Año en curso, hasta el último mes publicado." : "" });
  ranking(main.querySelector("#r-flotas"), { items: p.flotas.top, dim: "flota", meta, titulo: `Flotas en ${p.flotas.anio}` });
  const anios = Object.keys(p.flotas_anual ?? {}).sort();
  if (anios.length) {
    const flotas = await datos("flotas.json");
    const nacional = [...flotas].sort((a, b) => b.t12 - a.t12).map((f) => f.nombre); // orden fijo de colores
    const c = colores();
    const presentes = nacional.filter((f) => anios.some((a) => p.flotas_anual[a][f]));
    const series = presentes.map((f) => ({ nombre: f, color: c.cat[nacional.indexOf(f)] ?? c.eje, valores: anios.map((a) => p.flotas_anual[a][f] ?? 0) }));
    barrasApiladas(main.querySelector("#g-flotas-anual"), { categorias: anios, series });
    main.querySelector("#t-flotas-anual").innerHTML = tablaPlegable(["Año", ...presentes.map((f) => ({ t: f, num: true }))],
      anios.map((a) => [a + (Number(a) === meta.portada.anio_actual ? " (en curso)" : ""), ...presentes.map((f) => num(p.flotas_anual[a][f]))]));
  } else main.querySelector("#b-flotas-anual").remove();
  if (p.hhi.length) {
    barrasSimples(main.querySelector("#g-hhi"), { categorias: p.hhi.map((x) => String(x[0])), valores: p.hhi.map((x) => x[1]), formato: (v) => num(v), etiqueta: "(HHI)" });
    main.querySelector("#t-hhi").innerHTML = tablaPlegable(["Año", { t: "HHI", num: true }, "Especie principal", { t: "Peso", num: true }],
      p.hhi.map((x) => [x[0], num(x[1]), esc(x[2]), `${num(x[3], 1)} %`]));
  } else main.querySelector("#b-hhi").remove();
  if (p.lat) {
    const c = colores();
    const m = crearMapa(main.querySelector("#mapa"), { centro: [p.lat, p.lon], zoom: 7 });
    L.circleMarker([p.lat, p.lon], { radius: 9, color: c.superficie, weight: 2, fillColor: c.s1, fillOpacity: 0.9 }).addTo(m);
  } else main.querySelector("#mapa").outerHTML = `<p class="nota">Agrupamiento sin ubicación propia.</p>`;
  return p.nombre;
}
