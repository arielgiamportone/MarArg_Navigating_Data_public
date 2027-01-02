// Bloque de la ficha de especie: dónde se registró la especie según GBIF (presencia por celda de 0,25°).
import { datos, num, esc, t } from "../util.js";
import { crearMapa } from "../mapa.js";

export async function bloqueDistribucion(el, especie) {
  const indice = await datos("distribucion/indice.json").catch(() => ({}));
  if (!indice[especie.codigo]) return;
  const [d, zee] = await Promise.all([datos(`distribucion/${especie.codigo}.json`), datos("zee_contorno.json").catch(() => null)]);
  if (!d.celdas?.length) return;
  const sesgo = d.conjunto_principal_pct >= 50;
  const reg = `${num(d.registros_usados)}${d.registros_caja > d.registros_usados ? ` ${t("de", "of")} ${num(d.registros_caja)}` : ""}`;
  const anios = d.anios ? t(`, de ${d.anios[0]} a ${d.anios[1]}`, `, from ${d.anios[0]} to ${d.anios[1]}`) : "";
  el.innerHTML = `<section class="tarjeta seccion"><h2>${t("Dónde se la registró", "Where it has been recorded")}</h2>
    <p class="nota">${t(`Celdas de ${num(d.celda_grados, 2)}° (unos 25 km) con al menos un registro de <i>${esc(d.taxon)}</i> en GBIF, la red mundial de datos de biodiversidad, entre 30° y 60° S. Son observaciones: buceo, colecciones de museo, campañas de investigación y observadores a bordo. Muestran dónde se la vio, no dónde se la pesca ni cuánta hay. Por eso cada celda se pinta igual, tenga uno o mil registros.`,
      `Cells of ${num(d.celda_grados, 2)}° (about 25 km) with at least one record of <i>${esc(d.taxon)}</i> in GBIF, the global biodiversity data network, between 30° and 60° S. These are observations: diving, museum collections, research surveys and onboard observers. They show where it was seen, not where it is fished or how much there is, so every cell is drawn the same, whether it has one record or a thousand.`)}</p>
    <div class="mapa" id="m-dist" role="region" aria-label="${t("Mapa de presencia registrada de", "Map of recorded presence of")} ${esc(especie.nombre)}"></div>
    <p class="nota">${t(`${reg} registros, de ${num(d.conjuntos)} conjunto${d.conjuntos === 1 ? "" : "s"} de datos${anios}.`, `${reg} records from ${num(d.conjuntos)} dataset${d.conjuntos === 1 ? "" : "s"}${anios}.`)}
    ${sesgo ? t(`<strong>Un solo conjunto aporta el ${num(d.conjunto_principal_pct, 0)} %</strong>, así que el mapa refleja sobre todo dónde muestreó ese programa.`, `<strong>A single dataset provides ${num(d.conjunto_principal_pct, 0)}%</strong>, so the map mostly reflects where that programme sampled.`) : ""}
    ${t("Línea: límite de la ZEE argentina. Fuente:", "Line: Argentine EEZ boundary. Source:")} <a href="${esc(d.gbif)}" target="_blank" rel="noopener">${t("GBIF.org, búsqueda de ocurrencias", "GBIF.org occurrence search")}</a>, ${t("consultada el", "accessed on")} ${esc(d.consultado)}; ${t("cada registro conserva la licencia de su conjunto de datos.", "each record keeps the licence of its dataset.")}</p></section>`;
  const m = crearMapa(el.querySelector("#m-dist"), { centro: [-45, -60], zoom: 4, extra: ` · ${t("Registros", "Records")}: <a href="https://www.gbif.org">GBIF</a>` });
  const cs = getComputedStyle(document.documentElement);
  const color = cs.getPropertyValue("--seq-550").trim();
  if (zee) for (const anillo of zee.anillos) L.polyline(anillo.map(([lon, lat]) => [lat, lon]), { color: cs.getPropertyValue("--texto").trim(), weight: 1.2, opacity: 0.7, interactive: false }).addTo(m);
  const c = d.celda_grados;
  L.layerGroup(d.celdas.map(([la, lo]) => L.rectangle([[la, lo], [la + c, lo + c]], { stroke: false, fillColor: color, fillOpacity: 0.75, interactive: false }))).addTo(m);
  const b = d.celdas.reduce((acc, [la, lo]) => [Math.min(acc[0], la), Math.min(acc[1], lo), Math.max(acc[2], la + c), Math.max(acc[3], lo + c)], [90, 180, -90, -180]);
  m.fitBounds([[b[0], b[1]], [b[2], b[3]]], { padding: [20, 20], maxZoom: 6 });
}
