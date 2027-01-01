import { datos, num, esc, h, normal, tablaOrdenable, descargarCSV, tablaPlegable, segmentado, mes } from "../util.js";
import { barrasSimples, barrasRanking } from "../graficos.js";
import { noEncontrado } from "./comun.js";
import { silueta, tipoBuque } from "../visual.js";

const CORTA = { "Merluza hubbsi": "Merluza", "Merluza de cola": "M. de cola", "Merluza negra": "M. negra", Polaca: "Polaca", "Vieira patagónica": "Vieira" };

function parametros() {
  const q = location.hash.split("?")[1] ?? "";
  return Object.fromEntries(new URLSearchParams(q));
}

export async function render(main, { meta, params }) {
  const buques = await datos("buques.json");
  if (params[0]) return ficha(main, meta, buques, params[0]);
  const esf = await datos("buques_esfuerzo.json");
  const anios = esf.anios;
  const anioRef = anios.includes(meta.portada.anio_actual - 1) ? meta.portada.anio_actual - 1 : anios.at(-1);
  const iRef = anios.indexOf(anioRef);
  const filas = buques.map((b) => ({
    ...b, horas_ref: b.horas ? b.horas[iRef] : null,
    especies_txt: b.cuotas.map((c) => c.especie).join(", "),
  }));
  const artes = [...new Set(buques.map((b) => b.arte).filter(Boolean))].sort();
  const especiesCuota = Object.values(meta.buques.cuotas.anexos);
  const p = parametros();
  let fuente = p.especie ? "cuota" : (p.fuente ?? "cuota"), especie = p.especie ?? "", arte = p.arte ?? "";
  const conCuota = buques.filter((b) => b.cuotas.length);
  const conAis = buques.filter((b) => b.gfw);
  const ambos = conCuota.filter((b) => b.gfw);

  main.innerHTML = `
  <section class="portada"><h1>Catálogo de buques</h1>
  <p class="bajada">Cada buque con cuota de captura asignada para 2026 y cada buque de bandera argentina con actividad pesquera aparente
  en la Zona Económica Exclusiva según su señal AIS. Dos fuentes públicas cruzadas por nombre y MMSI.</p></section>
  <div class="kpis">
    <div class="kpi"><span class="etq">Buques con cuota (CITC 2026)</span><span class="val">${num(conCuota.length)}</span><span class="det">${esc(meta.buques.cuotas.norma)}</span></div>
    <div class="kpi"><span class="etq">Con actividad AIS identificada</span><span class="val">${num(ambos.length)}</span><span class="det">de los ${num(conCuota.length)} con cuota</span></div>
    <div class="kpi"><span class="etq">Buques con AIS en la ZEE</span><span class="val">${num(conAis.length)}</span><span class="det">desde 2020 · Global Fishing Watch</span></div>
  </div>
  <section class="tarjeta">
    <div class="filtros" id="filtros"><label>Buscar<input type="search" id="q" placeholder="Nombre, matrícula, titular o MMSI"></label></div>
    <div id="tabla"></div>
    <p><button class="boton" type="button" id="csv">Descargar lo filtrado (CSV)</button></p>
    <p class="nota">Horas de pesca aparente: tiempo que el algoritmo de Global Fishing Watch clasifica como pesca dentro de la ZEE argentina. Un buque sin AIS o con el transpondedor apagado no aparece; no equivale a esfuerzo declarado.</p>
  </section>
  <div class="rejilla r2 seccion">
    <section class="tarjeta" id="b-titulares"></section>
    <section class="tarjeta" id="b-horas"></section>
  </div>`;

  const f = main.querySelector("#filtros");
  f.append(segmentado([["cuota", "Con cuota"], ["ais", "Solo AIS"], ["", "Todos"]], fuente, (v) => { fuente = v; filtrar(); }, "Origen"));
  const selEsp = h(`<label>Especie con cuota<select><option value="">Todas</option>${especiesCuota.map((e) => `<option ${e === especie ? "selected" : ""}>${esc(e)}</option>`).join("")}</select></label>`);
  const selArte = h(`<label>Arte (AIS)<select><option value="">Todas</option>${artes.map((a) => `<option ${a === arte ? "selected" : ""}>${esc(a)}</option>`).join("")}</select></label>`);
  f.append(selEsp, selArte);
  selEsp.querySelector("select").addEventListener("change", (e) => { especie = e.target.value; filtrar(); });
  selArte.querySelector("select").addEventListener("change", (e) => { arte = e.target.value; filtrar(); });

  const t = tablaOrdenable([
    { clave: "nombre", t: "Buque", fmt: (v, r) => `<a href="#/buques/${r.id}">${esc(v)}</a>` },
    { clave: "matricula", t: "Matrícula", fmt: (v) => esc(v ?? "—") },
    { clave: "titular", t: "Titular", fmt: (v) => esc(v ?? "—") },
    { clave: "especies_txt", t: "Cuota", fmt: (v, r) => r.cuotas.map((c) => `<span class="etiqueta cuota" title="${esc(c.especie)}: ${num(c.pct, 3)} %">${esc(CORTA[c.especie] ?? c.especie)}</span>`).join(" ") || "—" },
    { clave: "t_citc", t: "t CITC 2026", num: true, fmt: (v) => num(v) },
    { clave: "arte", t: "Arte", fmt: (v) => esc(v ?? "—") },
    { clave: "eslora", t: "Eslora (m)", num: true, fmt: (v) => num(v, 1) },
    { clave: "horas_ref", t: `Horas ${anioRef}`, num: true, fmt: (v) => num(v) },
  ], { orden: "t_citc", porPagina: 25, leyenda: "Catálogo de buques" });
  main.querySelector("#tabla").append(t.el);
  const q = main.querySelector("#q");
  let actuales = filas;
  function filtrar() {
    const s = normal(q.value.trim());
    actuales = filas.filter((b) => (fuente !== "cuota" || b.cuotas.length) && (fuente !== "ais" || (!b.cuotas.length && b.gfw))
      && (!especie || b.cuotas.some((c) => c.especie === especie)) && (!arte || b.arte === arte)
      && (!s || normal(`${b.nombre} ${b.nombre_ais ?? ""} ${b.matricula ?? ""} ${b.titular ?? ""} ${b.mmsi ?? ""}`).includes(s)));
    t.actualizar(actuales);
    const qs = new URLSearchParams(Object.entries({ fuente, especie, arte }).filter(([, v]) => v)).toString();
    history.replaceState({ scroll: true }, "", `#/buques${qs ? `?${qs}` : ""}`);
  }
  q.addEventListener("input", filtrar);
  filtrar();
  main.querySelector("#csv").addEventListener("click", () => descargarCSV("mararg_buques.csv", actuales.map((b) => ({
    id: b.id, buque: b.nombre, matricula: b.matricula, titular: b.titular, toneladas_citc_2026: b.t_citc,
    ...Object.fromEntries(especiesCuota.map((e) => [`citc_pct_${e}`, b.cuotas.find((c) => c.especie === e)?.pct ?? null])),
    nombre_ais: b.nombre_ais, mmsi: b.mmsi, imo: b.imo, indicativo: b.indicativo, arte: b.arte, eslora_m: b.eslora, arqueo_gt: b.gt,
    ...Object.fromEntries(anios.map((a, i) => [`horas_pesca_${a}`, b.horas ? b.horas[i] : null])), ultima_ais: b.ultima_ais,
    fuente_cuotas: b.cuotas.length ? meta.buques.cuotas.norma : "", fuente_ais: b.gfw ? "Global Fishing Watch (CC BY-NC 4.0)" : "" }))));

  // concentración de la cuota de merluza por titular
  const porTitular = new Map();
  for (const b of conCuota) for (const c of b.cuotas) if (c.especie === "Merluza hubbsi" && b.titular) porTitular.set(b.titular, (porTitular.get(b.titular) ?? 0) + c.pct);
  const tit = [...porTitular.entries()].sort((a, b) => b[1] - a[1]);
  const total = tit.reduce((s, x) => s + x[1], 0);
  const top10 = tit.slice(0, 10).reduce((s, x) => s + x[1], 0);
  const bt = main.querySelector("#b-titulares");
  bt.innerHTML = `<h2>Quién tiene la cuota de merluza</h2><p class="nota">Porcentaje de la CITC de merluza hubbsi por titular, sumando sus buques. ${num(tit.length)} titulares; los 10 primeros reúnen el ${num(top10 / total * 100, 1)} % de lo asignado.</p><div></div>` +
    tablaPlegable(["Titular", { t: "CITC %", num: true }], tit.map(([k, v]) => [esc(k), num(v, 3)]), "Ver todos los titulares") +
    `<p><a class="boton" href="#/cuotas">Cuota frente a actividad: quién pesca su cuota</a></p>`;
  barrasRanking(bt.querySelector("div"), { items: tit.slice(0, 10).map(([k, v]) => [k, Math.round(v * 1000) / 1000]), formato: (v) => `${num(v, 2)} %` });

  // horas de pesca por año, todos los buques argentinos con AIS
  const tot = anios.map((_, i) => buques.reduce((s, b) => s + (b.horas ? b.horas[i] : 0), 0));
  const bh = main.querySelector("#b-horas");
  bh.innerHTML = `<h2>Horas de pesca aparente por año</h2><p class="nota">Suma de los buques del catálogo con AIS en la ZEE argentina. ${anios.at(-1)} llega hasta el ${esc(meta.buques.gfw.descargado)}.</p><div class="grafico" id="g-horas" role="img" aria-label="Horas de pesca por año"></div>` +
    tablaPlegable(["Año", { t: "Horas", num: true }], anios.map((a, i) => [a, num(tot[i])]));
  barrasSimples(bh.querySelector("#g-horas"), { categorias: anios.map(String), valores: tot.map(Math.round), etiqueta: "horas" });
  return "Catálogo de buques";
}

async function ficha(main, meta, buques, id) {
  const b = buques.find((x) => x.id === id);
  if (!b) return noEncontrado(main, "buques", "Buques");
  const esf = await datos("buques_esfuerzo.json");
  const vieira = (c) => c.especie === "Vieira patagónica";
  const url = b.gfw ? `https://globalfishingwatch.org/map/vessel/${encodeURIComponent(b.gfw)}` : null;
  main.innerHTML = `
  <p class="migas"><a href="#/buques">Buques</a>${b.arte ? ` › ${esc(b.arte)}` : ""}</p>
  <div class="ficha-cab"><h1>${esc(b.nombre)}</h1>${b.matricula ? `<span class="etiqueta">Matrícula ${esc(b.matricula)}</span>` : ""}
  ${b.cuotas.length ? `<span class="etiqueta cuota">Con cuota 2026</span>` : `<span class="etiqueta">Sin cuota CITC</span>`}
  ${b.gfw ? `<span class="etiqueta">AIS</span>` : `<span class="etiqueta">Sin AIS identificado</span>`}</div>
  <section class="tarjeta seccion">${silueta(tipoBuque(b), { eslora: b.eslora })}</section>
  <div class="rejilla r2 seccion">
    <section class="tarjeta"><h2>Identidad</h2><dl class="datos">
      ${b.titular ? `<dt>Titular de la cuota</dt><dd>${esc(b.titular)}</dd>` : ""}
      ${b.estado ? `<dt>Estado (según la norma)</dt><dd>${esc(b.estado)}</dd>` : ""}
      ${b.matricula ? `<dt>Matrícula</dt><dd>${esc(b.matricula)}</dd>` : ""}
      ${b.nombre_ais && b.nombre_ais !== b.nombre ? `<dt>Nombre en AIS</dt><dd>${esc(b.nombre_ais)}</dd>` : ""}
      ${b.mmsi ? `<dt>MMSI</dt><dd>${esc(b.mmsi)}</dd>` : ""}
      ${b.imo ? `<dt>IMO</dt><dd>${esc(b.imo)}</dd>` : ""}
      ${b.indicativo ? `<dt>Señal distintiva</dt><dd>${esc(b.indicativo)}</dd>` : ""}
      ${b.arte ? `<dt>Arte (según AIS)</dt><dd>${esc(b.arte)}</dd>` : ""}
      ${b.eslora ? `<dt>Eslora</dt><dd>${num(b.eslora, 1)} m</dd>` : ""}
      ${b.gt ? `<dt>Arqueo</dt><dd>${num(b.gt)} GT</dd>` : ""}
      ${b.ultima_ais ? `<dt>Última pesca aparente</dt><dd>${esc(b.ultima_ais)}</dd>` : ""}
    </dl>
    ${url ? `<p class="seccion"><a class="boton" href="${url}" target="_blank" rel="noopener">Ver su recorrido en Global Fishing Watch</a></p>` : ""}
    ${!b.gfw && b.cuotas.length ? `<p class="nota">No se encontró una identidad AIS para este buque en la ZEE desde 2020: puede estar fuera de servicio, en transferencia o sin transpondedor.</p>` : ""}
    </section>
    <section class="tarjeta"><h2>Cuotas 2026</h2>${b.cuotas.length ? `
      <div class="envoltura"><table><thead><tr><th>Especie</th><th class="num">CITC %</th><th class="num">Toneladas</th></tr></thead><tbody>
      ${b.cuotas.map((c) => `<tr><td><a href="#/especies/${{ "Merluza hubbsi": "merluza-hubbsi", "Merluza de cola": "merluza-de-cola", "Merluza negra": "merluza-negra", Polaca: "polaca", "Vieira patagónica": "vieira-callos" }[c.especie] ?? ""}">${esc(c.especie)}</a></td><td class="num">${num(c.pct, vieira(c) ? 2 : 5)}${vieira(c) ? " (por unidad de manejo)" : ""}</td><td class="num">${vieira(c) ? "—" : num(c.t, 1)}</td></tr>`).join("")}
      </tbody></table></div>
      <p class="nota">Fuente: <a href="${meta.buques.cuotas.url}">${esc(meta.buques.cuotas.norma)}</a>, anexos ${[...new Set(b.cuotas.map((c) => Object.entries(meta.buques.cuotas.anexos).find(([, v]) => v === c.especie)?.[0]))].join(", ")}.</p>`
      : `<p class="nota">Este buque no figura en los anexos de la ${esc(meta.buques.cuotas.norma)}. Puede pescar especies sin régimen de cuota individual (langostino, calamar, variado costero, entre otras).</p>`}
    </section>
  </div>
  ${b.gfw ? `<div class="rejilla r2 seccion">
    <section class="tarjeta"><h2>Horas de pesca aparente por año</h2><div class="grafico bajo" id="g-anual" role="img" aria-label="Horas de pesca por año"></div><div id="t-anual"></div></section>
    <section class="tarjeta"><h2>Por mes</h2><div class="grafico bajo" id="g-mes" role="img" aria-label="Horas de pesca por mes"></div><div id="t-mes"></div></section>
  </div>
  <p class="nota">Actividad pesquera aparente en la ZEE argentina, Global Fishing Watch (CC BY-NC 4.0), descargada el ${esc(meta.buques.gfw.descargado)}.</p>` : ""}`;
  if (b.gfw) {
    barrasSimples(main.querySelector("#g-anual"), { categorias: esf.anios.map(String), valores: b.horas, etiqueta: "horas" });
    main.querySelector("#t-anual").innerHTML = tablaPlegable(["Año", { t: "Horas", num: true }], esf.anios.map((a, i) => [a, num(b.horas[i])]));
    const m = esf.por_buque[b.gfw] ?? esf.fechas.map(() => 0);
    barrasSimples(main.querySelector("#g-mes"), { categorias: esf.fechas, valores: m, etiqueta: "horas" });
    main.querySelector("#t-mes").innerHTML = tablaPlegable(["Mes", { t: "Horas", num: true }], esf.fechas.map((f, i) => [mes(f), num(m[i])]).filter((x) => x[1] !== "0"));
  }
  return b.nombre;
}
