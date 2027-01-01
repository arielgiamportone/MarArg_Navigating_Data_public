// Resumen del mes: lo que cambió, en frases cortas generadas con cada actualización.
import { datos, esc } from "../util.js";

const ICONO = { sube: "▲", baja: "▼", neutro: "●" };

export async function render(main, { params }) {
  const indice = await datos("resumenes/indice.json").catch(() => []);
  const pedido = params?.[0];
  const d = pedido && indice.includes(pedido) ? await datos(`resumenes/${pedido}.json`) : await datos("resumen.json");
  main.innerHTML = `
  <section class="portada"><h1>Resumen de ${esc(d.etiqueta)}</h1>
  <p class="bajada">Lo que cambió en el último mes con datos completos, armado solo con cada actualización mensual. Describe las cifras; cada punto enlaza a su sección, con el detalle y las advertencias.</p></section>
  ${indice.length > 1 ? `<div class="filtros"><label>Otro mes<select id="sel-mes">${indice.map((m) => `<option value="${m}"${m === d.mes ? " selected" : ""}>${m}</option>`).join("")}</select></label></div>` : ""}
  <div class="resumen">${d.items.map((i) => `
    <a class="item resumen-item" href="${i.enlace}">
      <span class="t"><span class="icono ${i.tono}" aria-hidden="true">${ICONO[i.tono] ?? "●"}</span> ${esc(i.titulo)}</span>
      <span class="val">${esc(i.valor)}</span>
      <span class="s">${esc(i.texto)}</span>
    </a>`).join("")}</div>
  <p class="nota seccion">Los signos ▲ y ▼ indican solo el sentido del cambio frente al mismo mes del año anterior, no si es bueno o malo. Fuentes en <a href="#/datos">Método</a>.</p>`;
  main.querySelector("#sel-mes")?.addEventListener("change", (e) => { location.hash = `#/resumen/${e.target.value}`; });
  return `Resumen de ${d.etiqueta}`;
}
