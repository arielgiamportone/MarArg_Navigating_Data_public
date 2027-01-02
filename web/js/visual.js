// Elementos visuales compartidos: fotos de especies con su crédito, ilustraciones de reemplazo por grupo y el
// calendario de temporada.
import { datos, esc, MESES, t } from "./util.js";

let _fotos = null;
export async function fotosEspecies() {
  if (!_fotos) _fotos = await datos("fotos_especies.json").catch(() => ({}));
  return _fotos;
}

// Ilustraciones simples por grupo, para las especies sin foto libre. Usan currentColor: toman el color del texto.
const ICONOS = {
  "Peces óseos": '<path d="M8 32c10-14 30-17 44-8l10-8v32l-10-8C38 49 18 46 8 32z" fill="currentColor" opacity=".85"/><circle cx="20" cy="29" r="2.4" fill="var(--superficie)"/>',
  "Peces cartilaginosos": '<path d="M4 34c14-6 30-8 44-4l6-10 2 12 12 4-12 2-4 8-6-6C32 42 16 40 4 34z" fill="currentColor" opacity=".85"/>',
  Crustáceos: '<path d="M14 40c0-12 14-20 28-18 8 1 14 6 16 12-6-3-10-2-14 2 2 6-2 12-10 12-10 0-20-2-20-8z" fill="currentColor" opacity=".85"/><path d="M18 30 6 18M24 26 18 10M40 24l4-14" stroke="currentColor" stroke-width="2" fill="none"/>',
  Moluscos: '<path d="M32 10c14 0 24 12 24 24H8c0-12 10-24 24-24z" fill="currentColor" opacity=".85"/><path d="M32 12v22M22 15l6 19M42 15l-6 19M14 22l12 12M50 22 38 34" stroke="var(--superficie)" stroke-width="1.5"/><rect x="26" y="34" width="12" height="6" rx="2" fill="currentColor" opacity=".85"/>',
};
ICONOS.Cefalopodos = '<path d="M32 4c8 6 11 16 10 26H22C21 20 24 10 32 4z" fill="currentColor" opacity=".85"/><path d="M22 20l-8 6 8 2M42 20l8 6-8 2" fill="currentColor" opacity=".85"/><path d="M24 30c-2 8-6 14-10 20M29 30c-1 8-2 14-4 22M35 30c1 8 2 14 4 22M40 30c2 8 6 14 10 20" stroke="currentColor" stroke-width="2.5" fill="none" stroke-linecap="round"/>';
/** Ilustración del grupo; a calamares y pulpos les toca la de cefalópodos aunque su grupo sea «Moluscos». */
export function icono(grupo, clase = "icono-grupo", nombre = "") {
  const k = /calamar|pulpo|pulpito|pota/i.test(nombre) ? "Cefalopodos" : grupo;
  return `<svg class="${clase}" viewBox="0 0 64 56" role="img" aria-label="${esc(nombre || grupo || t("Especie", "Species"))} (${t("ilustración, sin foto libre", "illustration, no open-licence photo")})">${ICONOS[k] ?? ICONOS["Peces óseos"]}</svg>`;
}

/** Foto de la especie con el crédito al pie, o la ilustración de su grupo. */
export function fotoEspecie(e, fotos, { credito = true, clase = "foto-especie" } = {}) {
  const f = fotos[e.codigo];
  if (!f) return `<figure class="${clase} sin-foto">${icono(e.grupo, "icono-grupo", e.nombre)}${credito ? `<figcaption>${t("Sin foto con licencia libre todavía.", "No openly licensed photo yet.")}</figcaption>` : ""}</figure>`;
  const genero = f.rango === "genus" ? ` (${t("foto del género", "photo of the genus")} <i>${esc(f.taxon)}</i>)` : "";
  return `<figure class="${clase}"><img src="${f.archivo}" alt="${esc(e.nombre)}${f.taxon ? `, ${esc(f.taxon)}` : ""}" width="${f.ancho}" height="${f.alto}" loading="lazy" decoding="async">
    ${credito ? `<figcaption>${t("Foto", "Photo")}: ${esc(f.autor)} · <a href="${f.licencia_url}" target="_blank" rel="noopener license">${esc(f.licencia)}</a> · <a href="${f.fuente}" target="_blank" rel="noopener">iNaturalist</a>${genero}</figcaption>` : ""}</figure>`;
}

/** Calendario: los 12 meses sombreados según el perfil estacional (efecto de cada mes sobre el nivel típico). */
export function calendario(est, { nota = true } = {}) {
  if (!est?.perfil?.length) return "";
  const p = est.perfil;
  const min = Math.min(...p), max = Math.max(...p);
  const nivel = (v) => (max === min ? 2 : Math.min(4, Math.floor(((v - min) / (max - min)) * 5)));
  const altos = new Set((est.altos ?? []).map((m) => m - 1));
  return `<div class="calendario" role="img" aria-label="${t("Calendario de desembarques: meses más altos", "Landings calendar: peak months")} ${(est.altos ?? []).map((m) => MESES[m - 1]).join(", ")}">
    ${p.map((v, i) => `<span class="mes n${nivel(v)}${altos.has(i) ? " alto" : ""}" title="${MESES[i]}: ${v >= 0 ? t("por encima del nivel típico", "above the typical level") : t("por debajo del nivel típico", "below the typical level")}"><b>${MESES[i]}</b></span>`).join("")}
  </div>${nota ? `<p class="nota">${t("Más oscuro, más se desembarca ese mes (perfil estacional de la serie).", "The darker, the more is landed that month (seasonal profile of the series).")} ${est.fuerza != null ? t(`Fuerza de la estacionalidad: ${Math.round(est.fuerza * 100)} % (0 = pareja todo el año, 100 % = muy concentrada).`, `Seasonal strength: ${Math.round(est.fuerza * 100)}% (0 = even all year, 100% = highly concentrated).`) : ""}</p>` : ""}`;
}

// Siluetas de buques por tipo, vistas de costado con la proa a la derecha, en un viewBox de 200 × 70 (el casco ocupa
// todo el ancho: al escalar la silueta por la eslora, el ancho es la eslora). Son ilustrativas, no el buque real.
const CASCO = '<path d="M2 44h196l-10 14H14z" fill="currentColor"/>';
const NOMBRE_EN = { arrastrero: "trawler", tangonero: "outrigger trawler", potero: "squid jigger", palangrero: "longliner", vieirista: "scallop dredger", costero: "coastal boat" };
const SILUETAS = {
  arrastrero: { nombre: "arrastrero", svg: CASCO + '<path d="M120 44V26h30l8 8v10z" fill="currentColor"/><rect x="128" y="18" width="14" height="8" fill="currentColor"/><path d="M8 44 18 14h4L12 44M30 44 20 14" stroke="currentColor" stroke-width="3" fill="none"/><path d="M18 14h4" stroke="currentColor" stroke-width="3"/><circle cx="60" cy="38" r="6" fill="currentColor"/><path d="M150 18v-10" stroke="currentColor" stroke-width="2"/>' },
  tangonero: { nombre: "tangonero", svg: CASCO + '<path d="M110 44V28h34l6 6v10z" fill="currentColor"/><path d="M90 44V6" stroke="currentColor" stroke-width="3"/><path d="M90 10 40 30M90 10l50 20" stroke="currentColor" stroke-width="2.5"/><path d="M40 30v10M140 30v10" stroke="currentColor" stroke-width="1.5" stroke-dasharray="2 2"/>' },
  potero: { nombre: "potero", svg: CASCO + '<path d="M30 44V24h34l6 6v14z" fill="currentColor"/><path d="M80 20h112M80 20l-6 24M192 20v24" stroke="currentColor" stroke-width="1.5" fill="none"/>' +
    Array.from({ length: 12 }, (_, i) => `<circle cx="${86 + i * 9}" cy="22" r="3" fill="currentColor"/>`).join("") },
  palangrero: { nombre: "palangrero", svg: CASCO + '<path d="M24 44V24h40l6 6v14z" fill="currentColor"/><path d="M160 44V20l18 8" stroke="currentColor" stroke-width="3" fill="none"/><path d="M178 28v16" stroke="currentColor" stroke-width="1.5" stroke-dasharray="2 2"/>' },
  vieirista: { nombre: "vieirista", svg: CASCO + '<path d="M118 44V26h32l8 8v10z" fill="currentColor"/><path d="M80 44V8M80 12 46 34M80 12l34 22" stroke="currentColor" stroke-width="2.5" fill="none"/><rect x="38" y="34" width="14" height="8" rx="1" fill="currentColor"/><rect x="108" y="34" width="14" height="8" rx="1" fill="currentColor"/>' },
  costero: { nombre: "costero", svg: '<path d="M2 46h196l-14 12H16z" fill="currentColor"/><path d="M110 46V30h34l8 6v10z" fill="currentColor"/><path d="M80 46V16M80 18 50 36" stroke="currentColor" stroke-width="2.5" fill="none"/>' },
};
const POR_FLOTA = { Altura: "arrastrero", Arrastreros: "arrastrero", Surimeros: "arrastrero", Tangoneros: "tangonero",
  Poteros: "potero", Palangreros: "palangrero", Tramperos: "costero", Costeros: "costero", "Rada o ría": "costero" };

/** Tipo de silueta de un buque del catálogo: por su arte (AIS) y sus cuotas. */
export function tipoBuque(b) {
  if (b.arte === "Potera") return "potero";
  if (b.cuotas?.some((c) => c.especie === "Vieira patagónica")) return "vieirista";
  if (b.cuotas?.some((c) => c.especie === "Merluza negra") && !b.cuotas.some((c) => c.especie === "Merluza hubbsi")) return "palangrero";
  if (b.arte === "Arrastre") return b.cuotas?.length ? "arrastrero" : "tangonero";
  return b.eslora && b.eslora < 25 ? "costero" : "arrastrero";
}
export const tipoFlota = (nombre) => POR_FLOTA[nombre] ?? "arrastrero";

/** Silueta escalada por la eslora, con una regla en metros, para comparar el tamaño del buque. */
export function silueta(tipo, { eslora = null, maximo = 110, rotulo = true } = {}) {
  const s = SILUETAS[tipo] ?? SILUETAS.arrastrero;
  // sin eslora no hay escala: la silueta ocupa todo el ancho
  const ancho = eslora ? Math.max(6, Math.min(100, (eslora / maximo) * 100)) : 100;
  const marcas = [0, 25, 50, 75, 100].filter((m) => m <= maximo);
  const nom = t(s.nombre, NOMBRE_EN[s.nombre]);
  return `<figure class="silueta">
    <div class="silueta-area"><svg viewBox="0 0 200 60" preserveAspectRatio="xMinYMax meet" style="width:${ancho}%" role="img" aria-label="${t(`Silueta ilustrativa de un ${nom}${eslora ? `, ${Math.round(eslora)} m de eslora` : ""}`, `Illustrative silhouette of a ${nom}${eslora ? `, ${Math.round(eslora)} m long` : ""}`)}">${s.svg}</svg></div>
    ${eslora ? `<div class="regla">${marcas.map((m) => `<span style="left:${(m / maximo) * 100}%">${m} m</span>`).join("")}</div>` : ""}
    ${rotulo ? `<figcaption>${t(`Silueta ilustrativa de un ${nom}${eslora ? `, a escala de su eslora (${Math.round(eslora)} m)` : ""}. No es una foto del buque.`, `Illustrative silhouette of a ${nom}${eslora ? `, to the scale of its length (${Math.round(eslora)} m)` : ""}. Not a photo of the vessel.`)}</figcaption>` : ""}
  </figure>`;
}
