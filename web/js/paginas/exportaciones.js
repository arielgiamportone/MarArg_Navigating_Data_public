// Exportaciones pesqueras (INDEC): valor, volumen, precio medio y destinos, por grupo de especie.
import { datos, num, esc, mes, pct, delta, descargarCSV, tablaOrdenable, segmentado } from "../util.js";
import { barrasRanking, barrasApiladas, lineas, colores, dispersion } from "../graficos.js";

export const musd = (v) => (v == null ? "—" : Math.abs(v) >= 1e9 ? `USD ${num(v / 1e9, 2)} mil M` : `USD ${num(v / 1e6, Math.abs(v) < 1e7 ? 1 : 0)} M`);
const ukg = (v) => (v == null ? "—" : `USD ${num(v, 2)}/kg`);

export async function render(main) {
  const d = await datos("exportaciones.json");
  const u = d.ultimos12;
  const c = colores();
  const principales = d.grupos.slice(0, 3).map((g) => g.grupo);
  const periodo = `${mes(u.desde)} – ${mes(u.hasta)}`;
  main.innerHTML = `
  <section class="portada"><h1>Exportaciones pesqueras</h1>
  <p class="bajada">Qué vende la Argentina del mar, a qué precio y a dónde: las exportaciones de pescados y mariscos según el INDEC, por especie y país de destino, desde ${d.desde.slice(0, 4)}.</p></section>
  <div class="kpis">
    <div class="kpi"><span class="etq">Exportado en 12 meses (${periodo})</span><span class="val">${musd(u.usd)}</span><span class="det">${delta(u.var_pct)}</span></div>
    <div class="kpi"><span class="etq">Volumen exportado</span><span class="val">${num(u.t / 1000, 0)} mil t</span><span class="det">peso del producto (filetes, colas, enteros)</span></div>
    <div class="kpi"><span class="etq">Precio medio</span><span class="val">${ukg(u.usd_kg)}</span><span class="det">valor FOB sobre peso neto</span></div>
    <div class="kpi"><span class="etq">Países de destino</span><span class="val">${num(u.paises)}</span><span class="det">${num(u.confidencial_pct, 1)} % del valor sin país (secreto estadístico)</span></div>
  </div>
  <div class="rejilla r2 seccion">
    <section class="tarjeta"><h2>Qué se exporta</h2><p class="nota">Valor de los últimos 12 meses por especie. Toque una barra para ver sus destinos.</p><div class="grafico" id="g-grupos" role="img" aria-label="Valor exportado por especie"></div></section>
    <section class="tarjeta"><h2>A dónde</h2><p class="nota">Los 15 principales destinos de los últimos 12 meses, todas las especies.</p><div class="grafico" id="g-destinos" role="img" aria-label="Valor exportado por país de destino"></div></section>
  </div>
  <section class="tarjeta seccion"><h2>Por especie</h2><div id="t-grupos"></div></section>
  <section class="tarjeta seccion" id="s-destinos"></section>
  <div class="rejilla r2 seccion">
    <section class="tarjeta"><h2>Valor por año</h2><p class="nota">${d.anio_completo < Number(d.hasta.slice(0, 4)) ? `${d.hasta.slice(0, 4)} es parcial (hasta ${mes(d.hasta, true)}).` : ""}</p><div class="grafico" id="g-anual" role="img" aria-label="Valor exportado por año y especie"></div></section>
    <section class="tarjeta"><h2>Precio medio por año</h2><p class="nota">Dólares corrientes por kilo de producto exportado. Mezcla presentaciones (entero, cola, filete), así que un cambio puede ser de precio o de mezcla.</p><div class="grafico" id="g-precio" role="img" aria-label="Precio medio de exportación por año"></div></section>
  </div>
  ${d.precio_volumen ? `<section class="tarjeta seccion" id="s-pv"></section>` : ""}
  <section class="tarjeta seccion"><h2>Cómo leer estos datos</h2><ul>
    <li><strong>Fuente:</strong> base usuario de comercio exterior del INDEC (exportaciones por mes, producto NCM a 8 dígitos y país de destino, en USD FOB corrientes y kg netos). Se agrupan los productos por especie según la descripción NCM; los de agua dulce quedan fuera.</li>
    <li><strong>Secreto estadístico:</strong> cuando pocas empresas exportan un producto a un país, el INDEC no muestra el país: ese valor figura como «sin país» (${num(u.confidencial_pct, 1)} % en los últimos 12 meses). Si tampoco puede mostrar el producto, lo agrupa en códigos de resguardo que no se pueden atribuir a una especie: la vieira, por ejemplo, queda casi entera ahí y no aparece.</li>
    <li><strong>Peso:</strong> es el del producto exportado, no el peso vivo desembarcado. Un kilo de filete de merluza sale de unos tres kilos de pescado entero, así que no se comparan directamente con los desembarques.</li>
    <li><strong>Desde 2018:</strong> antes, el calamar y la vieira tenían otros códigos NCM y las series no serían comparables.</li>
  </ul><p><button class="boton" type="button" id="csv">Descargar por especie y destino (CSV)</button></p></section>`;

  const grupos = d.grupos.filter((g) => g.grupo !== "Otros pescados y mariscos");
  let sel = d.grupos[0].grupo;
  const verDestinos = (g) => {
    sel = g;
    const x = d.grupos.find((y) => y.grupo === g);
    const s = main.querySelector("#s-destinos");
    s.innerHTML = `<h2>Destinos: ${esc(g.toLowerCase())}</h2><div class="filtros" id="f-dest"></div>
    <p class="nota">${musd(x.usd)} en 12 meses, ${ukg(x.usd_kg)}. ${x.confidencial_usd ? `${musd(x.confidencial_usd)} (${num((x.confidencial_usd / x.usd) * 100, 0)} %) sin país por secreto estadístico.` : ""} ${x.ficha ? `<a href="#/especies/${x.ficha}">Ver la ficha de la especie</a>.` : ""}</p>
    <div class="rejilla r2"><div class="grafico" id="g-dest-g" role="img" aria-label="Destinos de ${esc(g)}"></div>
    <div><h3>Productos principales</h3><ul>${x.productos.filter((p) => p.usd > 0).map((p) => `<li>${esc(p.descripcion)} <span class="nota">NCM ${esc(p.ncm)} · ${musd(p.usd)}</span></li>`).join("")}</ul></div></div>`;
    s.querySelector("#f-dest").append(segmentado(d.grupos.map((y) => [y.grupo, y.grupo]), g, verDestinos, "Especie"));
    barrasRanking(s.querySelector("#g-dest-g"), { items: x.destinos.map((y) => [y.pais, y.usd]), formato: musd });
  };
  barrasRanking(main.querySelector("#g-grupos"), { items: d.grupos.map((g) => [g.grupo, g.usd]), formato: musd,
    alEnlace: (g) => { verDestinos(g); main.querySelector("#s-destinos").scrollIntoView({ behavior: "smooth", block: "start" }); } });
  barrasRanking(main.querySelector("#g-destinos"), { items: d.destinos.map((x) => [x.pais, x.usd]), formato: musd });
  verDestinos(sel);

  const t = tablaOrdenable([
    { clave: "grupo", t: "Especie", fmt: (v, f) => (f.ficha ? `<a href="#/especies/${f.ficha}">${esc(v)}</a>` : esc(v)) },
    { clave: "usd", t: "Valor 12 meses", num: true, fmt: musd },
    { clave: "pct", t: "Parte", num: true, fmt: (v) => `${num(v, 1)} %` },
    { clave: "var_pct", t: "Variación", num: true, fmt: (v) => pct(v) },
    { clave: "t", t: "Toneladas", num: true, fmt: (v) => num(v) },
    { clave: "usd_kg", t: "USD/kg", num: true, fmt: (v) => num(v, 2) },
    { clave: "dest1", t: "Destino principal", fmt: (v) => esc(v ?? "—") },
  ], { orden: "usd", porPagina: 20, leyenda: "Exportaciones por especie, últimos 12 meses" });
  main.querySelector("#t-grupos").append(t.el);
  t.actualizar(d.grupos.map((g) => ({ ...g, dest1: g.destinos[0] ? `${g.destinos[0].pais} (${num(g.destinos[0].pct, 0)} %)` : null })));

  const anios = [...new Set(d.anual.map((a) => a.anio))].sort();
  const val = (g, a, k) => d.anual.find((x) => x.grupo === g && x.anio === a)?.[k] ?? null;
  const col = [c.s1, c.s2, c.s3, c.s4];
  const etqA = (a) => (a > d.anio_completo ? `${a}*` : String(a));
  barrasApiladas(main.querySelector("#g-anual"), {
    categorias: anios.map(etqA), formato: (v) => musd(v),
    series: [...principales.map((g, i) => ({ nombre: g, color: col[i], valores: anios.map((a) => val(g, a, "usd")) })),
      { nombre: "Resto", color: col[3], valores: anios.map((a) => d.anual.filter((x) => x.anio === a && !principales.includes(x.grupo)).reduce((s, x) => s + x.usd, 0)) }],
  });
  lineas(main.querySelector("#g-precio"), { x: anios.map(etqA), formato: (v) => `USD ${num(v, 1)}`,
    series: principales.map((g, i) => ({ nombre: g, color: col[i], valores: anios.map((a) => val(g, a, "usd_kg")) })) });

  if (d.precio_volumen) precioVolumen(main.querySelector("#s-pv"), d.precio_volumen);

  main.querySelector("#csv").addEventListener("click", () => descargarCSV(`mararg_exportaciones_${d.hasta}.csv`,
    d.grupos.flatMap((g) => [...g.destinos.map((x) => ({ especie: g.grupo, destino: x.pais, usd_fob: x.usd, pct: x.pct })),
      { especie: g.grupo, destino: "Otros destinos", usd_fob: g.otros_destinos_usd, pct: null },
      { especie: g.grupo, destino: "Sin país (secreto estadístico)", usd_fob: g.confidencial_usd, pct: null }]
      .map((r) => ({ ...r, periodo: `${u.desde} a ${u.hasta}`, fuente: "INDEC, comercio exterior de bienes" })))));
  return "Exportaciones pesqueras";
}

/** Precio frente a volumen: ¿baja el precio de exportación cuando se desembarca más? y de dónde vino cada cambio del valor. */
function precioVolumen(el, pv) {
  const especies = Object.keys(pv);
  const ver = (g) => {
    const x = pv[g];
    const conVar = x.anios.filter((a) => a.var_valor_pct != null);
    const porVolumen = conVar.filter((a) => Math.abs(a.var_volumen_pct) > Math.abs(a.var_precio_pct)).length;
    const clara = x.p_valor != null && x.p_valor < 0.1;
    el.innerHTML = `<h2>Precio y volumen</h2>
    <p class="nota">¿Baja el precio de exportación cuando se desembarca más? Cada punto es un año completo: cuánto se desembarcó de ${esc(x.especie_desembarque[0].toLowerCase() + x.especie_desembarque.slice(1))} y a qué precio medio se exportó.</p>
    <div class="filtros" id="f-pv"></div>
    <div class="rejilla r2"><div class="grafico" id="g-pv" role="img" aria-label="Desembarque y precio de exportación por año"></div>
    <div><p>${clara
      ? `Con ${num(x.n)} años, desembarque y precio se mueven ${x.rho_desembarque_precio > 0 ? "en el mismo sentido" : "en sentido contrario"} (correlación de rangos ${num(x.rho_desembarque_precio, 2)}).`
      : `Con ${num(x.n)} años no se ve una relación clara entre cuánto se desembarca y el precio de exportación (correlación de rangos ${num(x.rho_desembarque_precio, 2)}). El precio lo marca sobre todo el mercado internacional.`}
    En ${num(porVolumen)} de ${num(conVar.length)} años, el volumen exportado movió el valor más que el precio.</p>
    <p class="nota">Es una descripción con pocos años, no una relación de causa. El precio mezcla presentaciones (entero, cola, filete) y destinos.</p></div></div>
    <div id="t-pv"></div>`;
    el.querySelector("#f-pv").append(segmentado(especies.map((k) => [k, k]), g, ver, "Especie"));
    dispersion(el.querySelector("#g-pv"), {
      grupos: [{ nombre: g, puntos: x.anios.map((a) => ({ x: a.t_desembarcadas, y: a.usd_kg, etiqueta: String(a.anio) })) }],
      etiquetaX: "Desembarque (t)", etiquetaY: "Precio de exportación (USD/kg)", formatoX: (v) => num(v), formatoY: (v) => `USD ${num(v, 2)}`, rotulos: true, escala: true,
    });
    const t = tablaOrdenable([
      { clave: "anio", t: "Año", fmt: (v) => String(v) },
      { clave: "t_desembarcadas", t: "Desembarque (t)", num: true, fmt: (v) => num(v) },
      { clave: "usd", t: "Valor exportado", num: true, fmt: musd },
      { clave: "usd_kg", t: "USD/kg", num: true, fmt: (v) => num(v, 2) },
      { clave: "var_valor_pct", t: "Cambio del valor", num: true, fmt: (v) => pct(v) },
      { clave: "var_volumen_pct", t: "por volumen", num: true, fmt: (v) => pct(v) },
      { clave: "var_precio_pct", t: "por precio", num: true, fmt: (v) => pct(v) },
    ], { orden: "anio", porPagina: 20, leyenda: `Valor exportado de ${g.toLowerCase()} por año, separado en volumen y precio` });
    el.querySelector("#t-pv").append(t.el);
    t.actualizar(x.anios);
    el.querySelector("#t-pv").insertAdjacentHTML("beforeend", `<p class="nota">El cambio del valor se separa en volumen y precio: (1 + valor) = (1 + volumen) × (1 + precio). Por ejemplo, ${(() => { const u = conVar.at(-1); return u ? `en ${u.anio} el valor cambió ${pct(u.var_valor_pct)}: ${pct(u.var_volumen_pct)} por volumen y ${pct(u.var_precio_pct)} por precio` : ""; })()}.</p>`);
  };
  ver(especies[0]);
}

/** Bloque para la ficha de especie. */
export async function bloqueExportaciones(el, codigo) {
  let d;
  try { d = await datos("exportaciones.json"); } catch { return; }
  const g = d.grupos.find((x) => x.ficha === codigo);
  if (!g) return;
  el.innerHTML = `<section class="tarjeta seccion"><h2>Exportaciones</h2>
  <p>${musd(g.usd)} en los últimos 12 meses (${pct(g.var_pct)} frente a los 12 anteriores), ${num(g.t)} t de producto a ${ukg(g.usd_kg)}. Principales destinos: ${g.destinos.slice(0, 3).map((x) => `${esc(x.pais)} (${num(x.pct, 0)} %)`).join(", ")}.</p>
  <p class="nota">INDEC, productos NCM ${g.grupo === "Merluza" ? "de merluzas (Merluccius spp.; casi toda hubbsi)" : `de ${esc(g.grupo.toLowerCase())}`}. <a href="#/exportaciones">Ver todas las exportaciones</a>.</p></section>`;
}
