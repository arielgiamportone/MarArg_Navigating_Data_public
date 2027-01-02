// Bloque de la ficha de especie: dónde se registró la especie según GBIF (presencia por celda de 0,25°).
import { datos, num, esc } from "../util.js";
import { crearMapa } from "../mapa.js";

export async function bloqueDistribucion(el, especie) {
  const indice = await datos("distribucion/indice.json").catch(() => ({}));
  if (!indice[especie.codigo]) return;
  const [d, zee] = await Promise.all([datos(`distribucion/${especie.codigo}.json`), datos("zee_contorno.json").catch(() => null)]);
  if (!d.celdas?.length) return;
  const sesgo = d.conjunto_principal_pct >= 50;
  el.innerHTML = `<section class="tarjeta seccion"><h2>Dónde se la registró</h2>
    <p class="nota">Celdas de ${num(d.celda_grados, 2)}° (unos 25 km) con al menos un registro de <i>${esc(d.taxon)}</i> en GBIF, la red mundial de datos de biodiversidad, entre 30° y 60° S. Son observaciones: buceo, colecciones de museo, campañas de investigación y observadores a bordo. Muestran dónde se la vio, no dónde se la pesca ni cuánta hay. Por eso cada celda se pinta igual, tenga uno o mil registros.</p>
    <div class="mapa" id="m-dist" role="region" aria-label="Mapa de presencia registrada de ${esc(especie.nombre)}"></div>
    <p class="nota">${num(d.registros_usados)} registros${d.registros_caja > d.registros_usados ? ` de ${num(d.registros_caja)}` : ""}, de ${num(d.conjuntos)} conjunto${d.conjuntos === 1 ? "" : "s"} de datos${d.anios ? `, de ${d.anios[0]} a ${d.anios[1]}` : ""}.
    ${sesgo ? `<strong>Un solo conjunto aporta el ${num(d.conjunto_principal_pct, 0)} %</strong>, así que el mapa refleja sobre todo dónde muestreó ese programa.` : ""}
    Línea: límite de la ZEE argentina. Fuente: <a href="${esc(d.gbif)}" target="_blank" rel="noopener">GBIF.org, búsqueda de ocurrencias</a>, consultada el ${esc(d.consultado)}; cada registro conserva la licencia de su conjunto de datos.</p></section>`;
  const m = crearMapa(el.querySelector("#m-dist"), { centro: [-45, -60], zoom: 4, extra: ' · Registros: <a href="https://www.gbif.org">GBIF</a>' });
  const cs = getComputedStyle(document.documentElement);
  const color = cs.getPropertyValue("--seq-550").trim();
  if (zee) for (const anillo of zee.anillos) L.polyline(anillo.map(([lon, lat]) => [lat, lon]), { color: cs.getPropertyValue("--texto").trim(), weight: 1.2, opacity: 0.7, interactive: false }).addTo(m);
  const c = d.celda_grados;
  L.layerGroup(d.celdas.map(([la, lo]) => L.rectangle([[la, lo], [la + c, lo + c]], { stroke: false, fillColor: color, fillOpacity: 0.75, interactive: false }))).addTo(m);
  const b = d.celdas.reduce((acc, [la, lo]) => [Math.min(acc[0], la), Math.min(acc[1], lo), Math.max(acc[2], la + c), Math.max(acc[3], lo + c)], [90, 180, -90, -180]);
  m.fitBounds([[b[0], b[1]], [b[2], b[3]]], { padding: [20, 20], maxZoom: 6 });
}
