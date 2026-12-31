// Milla 201: actividad pesquera aparente de todas las banderas en la alta mar al este de la ZEE argentina.
import { datos, num, pct, esc, h, normal, tablaOrdenable, descargarCSV, tablaPlegable, segmentado, mes } from "../util.js";
import { colores, barrasApiladas } from "../graficos.js";

const horas = (v, corto) => (v >= 1000 ? `${num(v / 1000, v >= 10000 ? 0 : 1)} mil h` : `${num(v)}${corto ? "" : " h"}`);
import { crearMapa, oscuro } from "../mapa.js";

function colorBandera(c, i, total) {
  return i === total - 1 ? c.eje : c.cat[i]; // la última es «Otras banderas», en gris
}

export async function render(main, { meta }) {
  const [m, zee] = await Promise.all([datos("milla201.json"), datos("zee_contorno.json")]);
  const u = String(m.ultimo_completo);
  const ant = String(m.ultimo_completo - 1);
  const tot = m.total.anual[u];
  const var12 = m.total.anual[ant] ? (tot / m.total.anual[ant] - 1) * 100 : null;
  const china = m.banderas.find((b) => b.codigo === "CHN");
  const arg = m.argentina_en_zee?.[u];
  const nb = m.banderas.length;

  main.innerHTML = `
  <section class="portada"><h1>Milla 201</h1>
  <p class="bajada">La pesca en alta mar, del otro lado del límite de la Zona Económica Exclusiva argentina: cuántas horas,
  qué banderas, qué buques y dónde, según la señal AIS que procesa Global Fishing Watch.</p></section>
  <div class="aviso info"><strong>Qué es y qué no es.</strong>Pescar en alta mar, fuera de las 200 millas, está permitido por el
  derecho internacional. Lo que se muestra acá es actividad <em>aparente</em> sobre recursos que se mueven entre la ZEE y la alta
  mar, como el calamar Illex, no una infracción. Un buque que apaga el AIS no aparece.</div>
  <div class="kpis">
    <div class="kpi"><span class="etq">Horas de pesca aparente, ${u}</span><span class="val">${num(tot)}</span><span class="det">${var12 == null ? "" : `<span class="delta ${var12 > 0.5 ? "sube" : var12 < -0.5 ? "baja" : ""}"><span aria-hidden="true">${var12 > 0.5 ? "▲" : var12 < -0.5 ? "▼" : "▬"}</span> ${pct(var12)}</span> <span class="nota">vs. ${ant}</span>`}</span></div>
    <div class="kpi"><span class="etq">Buques distintos, ${u}</span><span class="val">${num(m.total.buques[u])}</span><span class="det">de ${num(m.total.banderas[u])} banderas</span></div>
    <div class="kpi"><span class="etq">Bandera china, ${u}</span><span class="val">${num(china.anual[u] / tot * 100)} %</span><span class="det">de las horas · ${num(china.buques[u])} buques</span></div>
    ${arg ? `<div class="kpi"><span class="etq">Frente a la flota argentina</span><span class="val">${num(tot / arg * 100)} %</span><span class="det">las horas en la franja, sobre las de la flota argentina en toda la ZEE (${num(arg)} h)</span></div>` : ""}
  </div>
  <div class="rejilla r2">
    <section class="tarjeta"><h2>Horas por año y bandera</h2>
      <p class="nota">Horas de pesca aparente en la franja. ${m.anios.at(-1)} llega hasta ${esc(meta.buques?.gfw?.descargado ?? "")}.</p>
      <div class="grafico alto" id="g-anual" role="img" aria-label="Barras apiladas de horas por año y bandera"></div><div id="t-anual"></div></section>
    <section class="tarjeta"><h2>Mes a mes: la temporada</h2>
      <p class="nota">La actividad se concentra en la temporada de calamar (de enero a mayo), con los poteros, y en los arrastreros sobre el talud.</p>
      <div class="grafico alto" id="g-mensual" role="img" aria-label="Barras apiladas de horas por mes y bandera"></div><div id="t-mensual"></div></section>
  </div>
  <section class="tarjeta seccion"><h2>Dónde, en ${m.grilla?.anio ?? u}</h2>
    <div class="filtros" id="f-mapa"></div>
    <div class="mapa alto" id="mapa" role="region" aria-label="Mapa de horas de pesca en la franja"></div>
    <div class="leyenda" id="leyenda"></div>
    <p class="nota" id="hover" aria-live="polite">Línea continua: límite de la ZEE argentina. Línea de puntos: la franja analizada. Pase el cursor o toque una celda.</p>
  </section>
  <section class="tarjeta seccion"><h2>Buques con más horas en ${u}</h2>
    <div class="filtros" id="f-buques"><label>Buscar<input type="search" id="q" placeholder="Nombre, MMSI o IMO"></label></div>
    <div id="t-buques"></div>
    <p><button class="boton" type="button" id="csv">Descargar (CSV)</button></p>
    <p class="nota">Los 100 buques con más horas de pesca aparente en la franja en ${u}. Nombre, bandera y arte según la señal AIS y los registros que cruza Global Fishing Watch.</p>
  </section>
  <div class="rejilla r2 seccion">
    <section class="tarjeta"><h2>Por arte de pesca, ${u}</h2><div id="t-artes"></div></section>
    <section class="tarjeta"><h2>Cómo se calcula</h2>
      <p><strong>La franja.</strong> Alta mar al este del límite de la ZEE argentina (contorno de MarineRegions), entre 38,5°S y 47,5°S y hasta 50°O. Deja afuera la Zona Común de Pesca con Uruguay y el área de Malvinas, para que sea solo alta mar.</p>
      <p><strong>Las horas.</strong> El modelo de Global Fishing Watch clasifica como «pesca» los tramos de la trayectoria AIS con movimiento de pesca. Es una estimación: depende de que el buque transmita.</p>
      <p class="nota">Datos de Global Fishing Watch, CC BY-NC 4.0: uso no comercial y con atribución. Actualización mensual automática.</p>
    </section>
  </div>`;

  const c = colores();
  const series = m.banderas.map((b, i) => ({ nombre: b.nombre, color: colorBandera(c, i, nb), b }));
  barrasApiladas(main.querySelector("#g-anual"), { formato: horas, categorias: m.anios.map(String), series: series.map((s) => ({ nombre: s.nombre, color: s.color, valores: m.anios.map((a) => s.b.anual[a] ?? 0) })) });
  main.querySelector("#t-anual").innerHTML = tablaPlegable(["Año", ...series.map((s) => ({ t: s.nombre, num: true })), { t: "Total", num: true }, { t: "Buques", num: true }],
    m.anios.map((a) => [a, ...series.map((s) => num(s.b.anual[a])), num(m.total.anual[a]), num(m.total.buques[a])]));
  const desde = Math.max(0, m.fechas.indexOf(`${m.ultimo_completo - 2}-01`));
  const fechas = m.fechas.slice(desde);
  barrasApiladas(main.querySelector("#g-mensual"), { formato: horas, categorias: fechas.map((f) => mes(f)), series: series.map((s) => ({ nombre: s.nombre, color: s.color, valores: s.b.mensual.slice(desde) })) });
  main.querySelector("#t-mensual").innerHTML = tablaPlegable(["Mes", ...series.map((s) => ({ t: s.nombre, num: true }))],
    fechas.map((f, j) => [mes(f), ...series.map((s) => num(s.b.mensual[desde + j]))]));

  // mapa
  const rampa = oscuro() ? [...c.seq].reverse() : c.seq;
  const mapa = crearMapa(main.querySelector("#mapa"), { centro: [-43.5, -59], zoom: 5, extra: ' · Pesca aparente: <a href="https://globalfishingwatch.org">Global Fishing Watch</a> (CC BY-NC 4.0) · ZEE: MarineRegions' });
  for (const anillo of zee.anillos) L.polyline(anillo.map(([lon, lat]) => [lat, lon]), { color: c.texto, weight: 1.5, opacity: 0.8, interactive: false }).addTo(mapa);
  L.polyline(zee.franja.map(([lon, lat]) => [lat, lon]), { color: c.texto2, weight: 1.5, dashArray: "2 6", interactive: false }).addTo(mapa);
  let capa = null, filtro = -1, indice = new Map();
  const hover = main.querySelector("#hover");
  function pintarMapa() {
    if (!m.grilla) return;
    const celdas = new Map();
    for (const [lat, lon, ib, horas, buques] of m.grilla.celdas) {
      if (filtro >= 0 && ib !== filtro) continue;
      const k = `${lat.toFixed(1)},${lon.toFixed(1)}`;
      const x = celdas.get(k) ?? { lat, lon, horas: 0, buques: 0, por: {} };
      x.horas += horas; x.buques = Math.max(x.buques, buques); x.por[ib] = (x.por[ib] ?? 0) + horas;
      celdas.set(k, x);
    }
    const cortes = [1, 10, 100, 1000];
    const color = (v) => { const i = cortes.findIndex((k) => v < k); return rampa[i === -1 ? 4 : i]; };
    capa?.remove();
    capa = L.layerGroup([...celdas.values()].map((x) => L.rectangle([[x.lat, x.lon], [x.lat + 0.1, x.lon + 0.1]], { stroke: false, fillColor: color(x.horas), fillOpacity: 0.85, interactive: false }))).addTo(mapa);
    indice = celdas;
    main.querySelector("#leyenda").innerHTML = `<span>Horas por celda:</span>` + ["< 1", "1–10", "10–100", "100–1.000", "≥ 1.000"].map((t, i) => `<span><i style="background:${rampa[i]}"></i>${t}</span>`).join("");
  }
  const buscar = (ll) => {
    const k = `${(Math.floor(ll.lat * 10 + 1e-9) / 10).toFixed(1)},${(Math.floor(ll.lng * 10 + 1e-9) / 10).toFixed(1)}`;
    const x = indice.get(k);
    if (!x) { hover.textContent = "Sin pesca aparente registrada en esa celda."; return; }
    const partes = Object.entries(x.por).sort((a, b) => b[1] - a[1]).map(([i, v]) => `${m.banderas[i].nombre} ${num(v)} h`).join(" · ");
    hover.textContent = `Celda ${Math.abs(x.lat).toFixed(1)}° S, ${Math.abs(x.lon).toFixed(1)}° O: ${num(x.horas, 1)} horas, hasta ${num(x.buques)} buques. ${partes}`;
  };
  mapa.on("mousemove", (e) => buscar(e.latlng));
  mapa.on("click", (e) => buscar(e.latlng));
  main.querySelector("#f-mapa").append(segmentado([[-1, "Todas"], ...m.banderas.map((b, i) => [i, b.nombre])], filtro, (v) => { filtro = v; pintarMapa(); }, "Bandera"));
  pintarMapa();

  // buques
  const filas = m.top_buques;
  const t = tablaOrdenable([
    { clave: "nombre", t: "Buque", fmt: (v, r) => `<a href="https://globalfishingwatch.org/map/vessel/${encodeURIComponent(r.gfw)}" target="_blank" rel="noopener">${esc(v ?? "Sin nombre")}</a>` },
    { clave: "pais", t: "Bandera", fmt: (v) => esc(v) },
    { clave: "arte", t: "Arte", fmt: (v) => esc(v ?? "—") },
    { clave: "mmsi", t: "MMSI", fmt: (v) => esc(v ?? "—") },
    { clave: "horas", t: `Horas ${u}`, num: true, fmt: (v) => num(v) },
  ], { orden: "horas", porPagina: 20, leyenda: "Buques con más horas en la franja" });
  main.querySelector("#t-buques").append(t.el);
  let pais = "";
  const paises = [...new Set(filas.map((f) => f.pais))].sort((a, b) => a.localeCompare(b, "es"));
  const sel = h(`<label>Bandera<select><option value="">Todas</option>${paises.map((p) => `<option>${esc(p)}</option>`).join("")}</select></label>`);
  main.querySelector("#f-buques").append(sel);
  const q = main.querySelector("#q");
  let actuales = filas;
  const filtrar = () => {
    const s = normal(q.value.trim());
    actuales = filas.filter((f) => (!pais || f.pais === pais) && (!s || normal(`${f.nombre} ${f.mmsi} ${f.imo}`).includes(s)));
    t.actualizar(actuales);
  };
  q.addEventListener("input", filtrar);
  sel.querySelector("select").addEventListener("change", (e) => { pais = e.target.value; filtrar(); });
  filtrar();
  main.querySelector("#csv").addEventListener("click", () => descargarCSV(`mararg_milla201_buques_${u}.csv`, actuales.map((f) => ({
    buque: f.nombre, bandera: f.bandera, pais: f.pais, arte: f.arte, mmsi: f.mmsi, imo: f.imo, [`horas_${u}`]: f.horas,
    ...Object.fromEntries(Object.entries(f.por_anio).map(([a, v]) => [`horas_${a}`, v])),
    fuente: "Global Fishing Watch (CC BY-NC 4.0)" }))));
  const ta = m.artes.reduce((s, x) => s + x[1], 0);
  main.querySelector("#t-artes").innerHTML = `<div class="envoltura"><table><thead><tr><th>Arte</th><th class="num">Horas</th><th class="num">Parte</th></tr></thead><tbody>${
    m.artes.map(([a, v]) => `<tr><td>${esc(a)}</td><td class="num">${num(v)}</td><td class="num">${num(v / ta * 100, 1)} %</td></tr>`).join("")}</tbody></table></div>`;
  return "Milla 201";
}
