// Utilidades: datos, formato y DOM.

const cache = new Map();

/** Lee un JSON de web/datos una sola vez por sesión. */
export function datos(nombre) {
  if (!cache.has(nombre)) {
    cache.set(nombre, fetch(`datos/${nombre}`).then((r) => {
      if (!r.ok) throw new Error(`${nombre}: ${r.status}`);
      return r.json();
    }));
  }
  return cache.get(nombre);
}

const nf = (d) => new Intl.NumberFormat("es-AR", { maximumFractionDigits: d, minimumFractionDigits: 0 });
const NF0 = nf(0), NF1 = nf(1), NF2 = nf(2);

/** Número con separadores argentinos. */
export function num(v, dec = 0) {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  return (dec === 0 ? NF0 : dec === 1 ? NF1 : dec === 2 ? NF2 : nf(dec)).format(v);
}

/** Toneladas con escala legible: 881.868 t → «881,9 mil t». */
export function ton(v, corto = false) {
  if (v === null || v === undefined) return "—";
  const a = Math.abs(v);
  if (a >= 1e6) return `${num(v / 1e6, 2)} M t`;
  if (a >= 1e4) return `${num(v / 1e3, 1)} mil t`;
  return `${num(v, a < 10 ? 1 : 0)}${corto ? "" : " t"}`;
}

export function pct(v, dec = 1, signo = true) {
  if (v === null || v === undefined) return "—";
  return `${signo && v > 0 ? "+" : ""}${num(v, dec)} %`;
}

/** Variación con flecha y texto: el color nunca va solo. */
export function delta(v, sufijo = "vs. 12 meses anteriores") {
  if (v === null || v === undefined) return `<span class="delta">sin comparación</span>`;
  const clase = v > 0.5 ? "sube" : v < -0.5 ? "baja" : "";
  const flecha = v > 0.5 ? "▲" : v < -0.5 ? "▼" : "▬";
  return `<span class="delta ${clase}"><span aria-hidden="true">${flecha}</span> ${pct(v)}</span> <span class="nota">${sufijo}</span>`;
}

const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
const MESES_LARGOS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
  "octubre", "noviembre", "diciembre"];
export { MESES, MESES_LARGOS };

/** «2026-11» → «nov 2026». */
export function mes(ym, largo = false) {
  if (!ym) return "—";
  const [a, m] = ym.split("-").map(Number);
  return `${(largo ? MESES_LARGOS : MESES)[m - 1]} ${a}`;
}

export function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

/** Quita acentos y pasa a minúsculas para buscar. */
export function normal(s) {
  return String(s ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
}

export function h(html) {
  const t = document.createElement("template");
  t.innerHTML = html.trim();
  return t.content.firstElementChild;
}

/** Tabla de datos plegable debajo de un gráfico (la vista accesible de cada gráfico). */
export function tablaPlegable(cabeceras, filas, resumen = "Ver los datos en una tabla") {
  const th = cabeceras.map((c) => `<th scope="col" class="${c.num ? "num" : ""}">${esc(c.t ?? c)}</th>`).join("");
  const tr = filas.map((f) => `<tr>${f.map((v, i) => `<td class="${cabeceras[i].num ? "num" : ""}">${v}</td>`).join("")}</tr>`).join("");
  return `<details class="tabla-datos"><summary>${resumen}</summary><div class="envoltura"><table><thead><tr>${th}</tr></thead><tbody>${tr}</tbody></table></div></details>`;
}

/** Descarga un arreglo de objetos como CSV (UTF-8 con BOM para que Excel respete los acentos). */
export function descargarCSV(nombre, filas) {
  if (!filas.length) return;
  const cols = Object.keys(filas[0]);
  const celda = (v) => {
    if (v === null || v === undefined) return "";
    const s = String(v);
    return /[",;\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  const csv = [cols.join(","), ...filas.map((f) => cols.map((c) => celda(f[c])).join(","))].join("\n");
  const url = URL.createObjectURL(new Blob(["﻿" + csv], { type: "text/csv;charset=utf-8" }));
  const a = Object.assign(document.createElement("a"), { href: url, download: nombre });
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/**
 * Tabla ordenable y paginada. columnas: [{clave, t, num, fmt(v, fila), ancho}]
 * Devuelve {el, actualizar(filas)}.
 */
export function tablaOrdenable(columnas, { porPagina = 25, orden = null, desc = true, leyenda = "" } = {}) {
  const el = h(`<div><div class="envoltura"><table class="tabla-tarjetas"><caption class="visually-hidden">${esc(leyenda)}</caption><thead><tr></tr></thead><tbody></tbody></table></div><div class="paginas"></div></div>`);
  const trh = el.querySelector("thead tr");
  const tbody = el.querySelector("tbody");
  const pag = el.querySelector(".paginas");
  let filas = [];
  let pagina = 0;
  let clave = orden;
  let descendente = desc;
  columnas.forEach((c) => {
    const th = h(`<th scope="col" class="${c.num ? "num" : ""}"><button type="button">${esc(c.t)}</button></th>`);
    th.querySelector("button").addEventListener("click", () => {
      descendente = clave === c.clave ? !descendente : !!c.num;
      clave = c.clave;
      pagina = 0;
      pintar();
    });
    c.th = th;
    trh.append(th);
  });
  function ordenadas() {
    if (!clave) return filas;
    const f = [...filas];
    f.sort((a, b) => {
      const x = a[clave], y = b[clave];
      if (x === null || x === undefined) return 1;
      if (y === null || y === undefined) return -1;
      const r = typeof x === "number" ? x - y : String(x).localeCompare(String(y), "es");
      return descendente ? -r : r;
    });
    return f;
  }
  function pintar() {
    columnas.forEach((c) => c.th.setAttribute("aria-sort", c.clave === clave ? (descendente ? "descending" : "ascending") : "none"));
    const f = ordenadas();
    const n = Math.max(1, Math.ceil(f.length / porPagina));
    pagina = Math.min(pagina, n - 1);
    const trozo = f.slice(pagina * porPagina, (pagina + 1) * porPagina);
    tbody.innerHTML = trozo.map((r) => `<tr>${columnas.map((c) => `<td class="${c.num ? "num" : ""}" data-etq="${esc(c.t)}">${c.fmt ? c.fmt(r[c.clave], r) : esc(r[c.clave] ?? "—")}</td>`).join("")}</tr>`).join("")
      || `<tr><td colspan="${columnas.length}">Sin resultados.</td></tr>`;
    pag.innerHTML = n > 1
      ? `<button class="boton" type="button" data-p="-1" ${pagina === 0 ? "disabled" : ""}>Anterior</button><span>Página ${pagina + 1} de ${n} · ${num(f.length)} filas</span><button class="boton" type="button" data-p="1" ${pagina >= n - 1 ? "disabled" : ""}>Siguiente</button>`
      : `<span>${num(f.length)} filas</span>`;
    pag.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => { pagina += Number(b.dataset.p); pintar(); }));
  }
  return { el, actualizar(nuevas) { filas = nuevas; pagina = 0; pintar(); } };
}

/** Botones segmentados (un solo valor activo). */
export function segmentado(opciones, activo, alCambiar, etiqueta) {
  const el = h(`<div class="segmentado" role="group" aria-label="${esc(etiqueta)}"></div>`);
  for (const [valor, texto] of opciones) {
    const b = h(`<button type="button" aria-pressed="${valor === activo}">${esc(texto)}</button>`);
    b.addEventListener("click", () => {
      el.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", "false"));
      b.setAttribute("aria-pressed", "true");
      alCambiar(valor);
    });
    el.append(b);
  }
  return el;
}
