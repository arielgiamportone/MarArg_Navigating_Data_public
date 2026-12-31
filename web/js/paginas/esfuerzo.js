import { datos, num, esc, h, tablaPlegable, segmentado } from "../util.js";
import { colores } from "../graficos.js";
import { crearMapa, oscuro } from "../mapa.js";

const GRUPOS = [["", "Todas las artes"], ["Arrastre", "Arrastre"], ["Potera", "Potera (calamar)"], ["otras", "Otras artes"]];

export async function render(main, { meta }) {
  const anios = meta.grillas ?? [];
  if (!anios.length) {
    main.innerHTML = `<h1>Mapa de esfuerzo</h1><p>Sin grilla de esfuerzo disponible.</p>`;
    return "Mapa de esfuerzo";
  }
  let anio = anios.includes(meta.portada.anio_actual - 1) ? meta.portada.anio_actual - 1 : anios.at(-1), grupo = "";
  main.innerHTML = `
  <section class="portada"><h1>Dónde pesca la flota argentina</h1>
  <p class="bajada">Horas de pesca aparente de los buques de bandera argentina en la Zona Económica Exclusiva, en celdas de 0,1° (unos 11 × 8 km),
  según la señal AIS procesada por Global Fishing Watch.</p></section>
  <section class="tarjeta">
    <div class="filtros" id="filtros"></div>
    <div class="mapa alto" id="mapa" role="region" aria-label="Mapa de horas de pesca por celda"></div>
    <div class="leyenda" id="leyenda"></div>
    <p class="nota" id="hover" aria-live="polite">Línea: límite de la ZEE argentina (MarineRegions). Pase el cursor o toque una celda para ver sus horas. La pesca de otras banderas fuera de la ZEE está en <a href="#/milla201">Milla 201</a>.</p>
  </section>
  <div class="rejilla r2 seccion">
    <section class="tarjeta" id="resumen"></section>
    <section class="tarjeta"><h2>Cómo leer este mapa</h2>
    <p>Cada celda suma las horas que el modelo de Global Fishing Watch clasifica como «pesca» a partir del movimiento del buque.
    Es actividad <em>aparente</em>: depende de que el buque transmita AIS, y los buques chicos o con el transpondedor apagado no se ven.</p>
    <p>El color usa una escala logarítmica: cada tono es un rango de horas varias veces mayor que el anterior.</p>
    <p class="nota">Global Fishing Watch, datos bajo licencia CC BY-NC 4.0: uso no comercial y con atribución.</p></section>
  </div>`;
  const f = main.querySelector("#filtros");
  const selA = h(`<label>Año<select>${anios.map((a) => `<option ${a === anio ? "selected" : ""}>${a}</option>`).join("")}</select></label>`);
  f.append(selA, segmentado(GRUPOS, grupo, (g) => { grupo = g; pintar(); }, "Arte de pesca"));
  selA.querySelector("select").addEventListener("change", (e) => { anio = Number(e.target.value); pintar(); });

  const c = colores();
  const rampa = oscuro() ? [...c.seq].reverse() : c.seq;
  const m = crearMapa(main.querySelector("#mapa"), { centro: [-44, -61], zoom: 5, extra: ' · Pesca aparente: <a href="https://globalfishingwatch.org">Global Fishing Watch</a> (CC BY-NC 4.0)' });
  datos("zee_contorno.json").then((zee) => {
    for (const anillo of zee.anillos) L.polyline(anillo.map(([lon, lat]) => [lat, lon]), { color: c.texto, weight: 1.5, opacity: 0.7, interactive: false }).addTo(m);
  }).catch(() => {});
  let capa = null;
  let indice = new Map();
  const hover = main.querySelector("#hover");

  async function pintar() {
    const g = await datos(`esfuerzo_${anio}.json`);
    const idxArte = (a) => g.artes.indexOf(a);
    const celdas = new Map();
    for (const [lat, lon, ia, horas, buques] of g.celdas) {
      const arte = g.artes[ia];
      const ok = grupo === "" || (grupo === "otras" ? !["Arrastre", "Potera"].includes(arte) : idxArte(grupo) === ia);
      if (!ok) continue;
      const k = `${lat},${lon}`;
      const x = celdas.get(k) ?? { lat, lon, horas: 0, buques: 0 };
      x.horas += horas;
      x.buques = Math.max(x.buques, buques);
      celdas.set(k, x);
    }
    const vals = [...celdas.values()].filter((x) => x.horas > 0);
    // cortes logarítmicos: 1, 10, 100, 1000 horas
    const cortes = [1, 10, 100, 1000];
    const color = (v) => rampa[cortes.findIndex((k) => v < k) === -1 ? 4 : cortes.findIndex((k) => v < k)];
    if (capa) capa.remove();
    capa = L.layerGroup(vals.map((x) => L.rectangle([[x.lat, x.lon], [x.lat + 0.1, x.lon + 0.1]], {
      stroke: false, fillColor: color(x.horas), fillOpacity: 0.85, interactive: false,
    }))).addTo(m);
    indice = new Map(vals.map((x) => [`${x.lat.toFixed(1)},${x.lon.toFixed(1)}`, x]));
    main.querySelector("#leyenda").innerHTML = `<span>Horas por celda:</span>` +
      ["< 1", "1–10", "10–100", "100–1.000", "≥ 1.000"].map((t, i) => `<span><i style="background:${rampa[i]}"></i>${t}</span>`).join("");
    // resumen por arte
    const porArte = g.artes.map((a, i) => [a, g.celdas.filter((x) => x[2] === i).reduce((s, x) => s + x[3], 0)]).sort((a, b) => b[1] - a[1]);
    const total = porArte.reduce((s, x) => s + x[1], 0);
    main.querySelector("#resumen").innerHTML = `<h2>${anio}: ${num(total)} horas de pesca</h2>
      <p class="nota">${num(vals.length)} celdas con actividad${grupo ? " para el arte elegido" : ""}.${anio === meta.portada.anio_actual ? " Año en curso." : ""}</p>
      <div class="envoltura"><table><thead><tr><th>Arte</th><th class="num">Horas</th><th class="num">Parte</th></tr></thead><tbody>
      ${porArte.map(([a, v]) => `<tr><td>${esc(a)}</td><td class="num">${num(v)}</td><td class="num">${num(v / total * 100, 1)} %</td></tr>`).join("")}</tbody></table></div>`;
  }
  const buscar = (ll) => {
    const k = `${(Math.floor(ll.lat * 10 + 1e-9) / 10).toFixed(1)},${(Math.floor(ll.lng * 10 + 1e-9) / 10).toFixed(1)}`;
    const x = indice.get(k);
    hover.textContent = x ? `Celda ${Math.abs(x.lat).toFixed(1)}° S, ${Math.abs(x.lon).toFixed(1)}° O: ${num(x.horas, 1)} horas de pesca, hasta ${num(x.buques)} buques.` : "Sin pesca aparente registrada en esa celda.";
  };
  m.on("mousemove", (e) => buscar(e.latlng));
  m.on("click", (e) => buscar(e.latlng));
  await pintar();
  return "Mapa de esfuerzo pesquero";
}
