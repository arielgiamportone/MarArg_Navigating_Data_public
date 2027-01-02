// Exportaciones pesqueras (INDEC): valor, volumen, precio medio y destinos, por grupo de especie.
import { datos, num, esc, mes, pct, delta, descargarCSV, tablaOrdenable, segmentado, t, idioma } from "../util.js";
import { barrasRanking, barrasApiladas, lineas, colores, dispersion } from "../graficos.js";

export const ingles = true;
export const musd = (v) => (v == null ? "—" : Math.abs(v) >= 1e9 ? t(`USD ${num(v / 1e9, 2)} mil M`, `USD ${num(v / 1e9, 2)} bn`) : `USD ${num(v / 1e6, Math.abs(v) < 1e7 ? 1 : 0)} M`);
const ukg = (v) => (v == null ? "—" : `USD ${num(v, 2)}/kg`);
const GRUPO_EN = { Langostino: "Argentine red shrimp", Calamar: "Squid", Merluza: "Hake", "Merluza negra": "Patagonian toothfish",
  Corvina: "Whitemouth croaker", "Harina y aceite de pescado": "Fish meal and oil", "Centolla y cangrejos": "King crab and crabs",
  "Anchoíta": "Argentine anchovy", "Vieira y otros moluscos": "Scallop and other molluscs", "Otros pescados y mariscos": "Other fish and seafood", Resto: "Other" };
const grupoTxt = (g) => t(g, GRUPO_EN[g] ?? g);
const ESPECIE_EN = { Langostino: "Argentine red shrimp", "Calamar Illex": "Argentine shortfin squid", "Merluza hubbsi": "Argentine hake" };
// países: el INDEC los nombra en castellano; en inglés se usa el nombre del código ISO (o esta lista) cuando se conoce
const PAIS_EN = { Australia: "Australia", "Camerún": "Cameroon", "Canadá": "Canada", Chile: "Chile", Congo: "Congo",
  "Côte d'Ivoire (Costa de Marfil)": "Côte d'Ivoire", Guinea: "Guinea", Marruecos: "Morocco", Nigeria: "Nigeria", Portugal: "Portugal",
  Senegal: "Senegal", "Taiwán": "Taiwan", "Túnez": "Tunisia", Uruguay: "Uruguay" };
let paisEn = (p) => p;
function paises(d) {
  if (idioma() !== "en") { paisEn = (p) => p; return; }
  const iso = Object.fromEntries(d.destinos.filter((x) => x.iso2).map((x) => [x.pais, x.iso2]));
  const dn = new Intl.DisplayNames(["en"], { type: "region" });
  paisEn = (p) => (iso[p] ? dn.of(iso[p]) : PAIS_EN[p] ?? p);
}

export async function render(main) {
  const d = await datos("exportaciones.json");
  paises(d);
  const pais = (p) => paisEn(p);
  const u = d.ultimos12;
  const c = colores();
  const principales = d.grupos.slice(0, 3).map((g) => g.grupo);
  const periodo = `${mes(u.desde)} – ${mes(u.hasta)}`;
  main.innerHTML = `
  <section class="portada"><h1>${t("Exportaciones pesqueras", "Seafood exports")}</h1>
  <p class="bajada">${t(`Qué vende la Argentina del mar, a qué precio y a dónde: las exportaciones de pescados y mariscos según el INDEC, por especie y país de destino, desde ${d.desde.slice(0, 4)}.`,
    `What Argentina sells from the sea, at what price and to whom: fish and seafood exports according to INDEC, by species and destination country, since ${d.desde.slice(0, 4)}.`)}</p></section>
  <div class="kpis">
    <div class="kpi"><span class="etq">${t(`Exportado en 12 meses (${periodo})`, `Exported in 12 months (${periodo})`)}</span><span class="val">${musd(u.usd)}</span><span class="det">${delta(u.var_pct)}</span></div>
    <div class="kpi"><span class="etq">${t("Volumen exportado", "Volume exported")}</span><span class="val">${num(u.t / 1000, 0)} ${t("mil t", "k t")}</span><span class="det">${t("peso del producto (filetes, colas, enteros)", "product weight (fillets, tails, whole)")}</span></div>
    <div class="kpi"><span class="etq">${t("Precio medio", "Average price")}</span><span class="val">${ukg(u.usd_kg)}</span><span class="det">${t("valor FOB sobre peso neto", "FOB value over net weight")}</span></div>
    <div class="kpi"><span class="etq">${t("Países de destino", "Destination countries")}</span><span class="val">${num(u.paises)}</span><span class="det">${t(`${num(u.confidencial_pct, 1)} % del valor sin país (secreto estadístico)`, `${num(u.confidencial_pct, 1)}% of the value without a country (statistical confidentiality)`)}</span></div>
  </div>
  <div class="rejilla r2 seccion">
    <section class="tarjeta"><h2>${t("Qué se exporta", "What is exported")}</h2><p class="nota">${t("Valor de los últimos 12 meses por especie. Toque una barra para ver sus destinos.", "Value over the last 12 months by species. Tap a bar to see its destinations.")}</p><div class="grafico" id="g-grupos" role="img" aria-label="${t("Valor exportado por especie", "Export value by species")}"></div></section>
    <section class="tarjeta"><h2>${t("A dónde", "Where to")}</h2><p class="nota">${t("Los 15 principales destinos de los últimos 12 meses, todas las especies.", "The top 15 destinations over the last 12 months, all species.")}</p><div class="grafico" id="g-destinos" role="img" aria-label="${t("Valor exportado por país de destino", "Export value by destination country")}"></div></section>
  </div>
  <section class="tarjeta seccion"><h2>${t("Por especie", "By species")}</h2><div id="t-grupos"></div></section>
  <section class="tarjeta seccion" id="s-destinos"></section>
  <div class="rejilla r2 seccion">
    <section class="tarjeta"><h2>${t("Valor por año", "Value by year")}</h2><p class="nota">${d.anio_completo < Number(d.hasta.slice(0, 4)) ? t(`${d.hasta.slice(0, 4)} es parcial (hasta ${mes(d.hasta, true)}).`, `${d.hasta.slice(0, 4)} is partial (to ${mes(d.hasta, true)}).`) : ""}</p><div class="grafico" id="g-anual" role="img" aria-label="${t("Valor exportado por año y especie", "Export value by year and species")}"></div></section>
    <section class="tarjeta"><h2>${t("Precio medio por año", "Average price by year")}</h2><p class="nota">${t("Dólares corrientes por kilo de producto exportado. Mezcla presentaciones (entero, cola, filete), así que un cambio puede ser de precio o de mezcla.", "Current dollars per kilo of exported product. It mixes presentations (whole, tails, fillets), so a change may come from price or from the mix.")}</p><div class="grafico" id="g-precio" role="img" aria-label="${t("Precio medio de exportación por año", "Average export price by year")}"></div></section>
  </div>
  ${d.precio_volumen ? `<section class="tarjeta seccion" id="s-pv"></section>` : ""}
  <section class="tarjeta seccion"><h2>${t("Cómo leer estos datos", "How to read these data")}</h2><ul>
    <li>${t("<strong>Fuente:</strong> base usuario de comercio exterior del INDEC (exportaciones por mes, producto NCM a 8 dígitos y país de destino, en USD FOB corrientes y kg netos). Se agrupan los productos por especie según la descripción NCM; los de agua dulce quedan fuera.", "<strong>Source:</strong> INDEC foreign trade microdata (exports by month, 8-digit NCM product and destination country, in current USD FOB and net kg). Products are grouped by species from their NCM description; freshwater products are excluded.")}</li>
    <li>${t(`<strong>Secreto estadístico:</strong> cuando pocas empresas exportan un producto a un país, el INDEC no muestra el país: ese valor figura como «sin país» (${num(u.confidencial_pct, 1)} % en los últimos 12 meses). Si tampoco puede mostrar el producto, lo agrupa en códigos de resguardo que no se pueden atribuir a una especie: la vieira, por ejemplo, queda casi entera ahí y no aparece.`, `<strong>Statistical confidentiality:</strong> when few companies export a product to a country, INDEC does not show the country; that value appears "without a country" (${num(u.confidencial_pct, 1)}% over the last 12 months). When it cannot show the product either, it goes into reserved codes that cannot be assigned to a species: scallop, for example, is almost entirely there and does not appear.`)}</li>
    <li>${t("<strong>Peso:</strong> es el del producto exportado, no el peso vivo desembarcado. Un kilo de filete de merluza sale de unos tres kilos de pescado entero, así que no se comparan directamente con los desembarques.", "<strong>Weight:</strong> it is the weight of the exported product, not the live weight landed. A kilo of hake fillet comes from about three kilos of whole fish, so these are not directly comparable with landings.")}</li>
    <li>${t("<strong>Desde 2018:</strong> antes, el calamar y la vieira tenían otros códigos NCM y las series no serían comparables.", "<strong>Since 2018:</strong> before that, squid and scallop had other NCM codes and the series would not be comparable.")}</li>
  </ul><p><button class="boton" type="button" id="csv">${t("Descargar por especie y destino (CSV)", "Download by species and destination (CSV)")}</button></p></section>`;

  const porTexto = Object.fromEntries(d.grupos.map((g) => [grupoTxt(g.grupo), g.grupo]));
  let sel = d.grupos[0].grupo;
  const verDestinos = (g) => {
    sel = g;
    const x = d.grupos.find((y) => y.grupo === g);
    const s = main.querySelector("#s-destinos");
    s.innerHTML = `<h2>${t("Destinos", "Destinations")}: ${esc(t(g.toLowerCase(), grupoTxt(g)))}</h2><div class="filtros" id="f-dest"></div>
    <p class="nota">${t(`${musd(x.usd)} en 12 meses, ${ukg(x.usd_kg)}.`, `${musd(x.usd)} in 12 months, ${ukg(x.usd_kg)}.`)} ${x.confidencial_usd ? t(`${musd(x.confidencial_usd)} (${num((x.confidencial_usd / x.usd) * 100, 0)} %) sin país por secreto estadístico.`, `${musd(x.confidencial_usd)} (${num((x.confidencial_usd / x.usd) * 100, 0)}%) without a country due to statistical confidentiality.`) : ""} ${x.ficha ? `<a href="#/especies/${x.ficha}">${t("Ver la ficha de la especie", "See the species page")}</a>.` : ""}</p>
    <div class="rejilla r2"><div class="grafico" id="g-dest-g" role="img" aria-label="${t("Destinos de", "Destinations of")} ${esc(grupoTxt(g))}"></div>
    <div><h3>${t("Productos principales", "Main products")}</h3><ul>${x.productos.filter((p) => p.usd > 0).map((p) => `<li>${esc(p.descripcion)} <span class="nota">NCM ${esc(p.ncm)} · ${musd(p.usd)}</span></li>`).join("")}</ul>${idioma() === "en" ? '<p class="nota">Product descriptions are INDEC\'s, in Spanish.</p>' : ""}</div></div>`;
    s.querySelector("#f-dest").append(segmentado(d.grupos.map((y) => [y.grupo, grupoTxt(y.grupo)]), g, verDestinos, t("Especie", "Species")));
    barrasRanking(s.querySelector("#g-dest-g"), { items: x.destinos.map((y) => [pais(y.pais), y.usd]), formato: musd });
  };
  barrasRanking(main.querySelector("#g-grupos"), { items: d.grupos.map((g) => [grupoTxt(g.grupo), g.usd]), formato: musd,
    alEnlace: (n) => { verDestinos(porTexto[n] ?? n); main.querySelector("#s-destinos").scrollIntoView({ behavior: "smooth", block: "start" }); } });
  barrasRanking(main.querySelector("#g-destinos"), { items: d.destinos.map((x) => [pais(x.pais), x.usd]), formato: musd });
  verDestinos(sel);

  const tabla = tablaOrdenable([
    { clave: "grupo", t: t("Especie", "Species"), fmt: (v, f) => (f.ficha ? `<a href="#/especies/${f.ficha}">${esc(grupoTxt(v))}</a>` : esc(grupoTxt(v))) },
    { clave: "usd", t: t("Valor 12 meses", "Value, 12 months"), num: true, fmt: musd },
    { clave: "pct", t: t("Parte", "Share"), num: true, fmt: (v) => `${num(v, 1)}${t(" %", "%")}` },
    { clave: "var_pct", t: t("Variación", "Change"), num: true, fmt: (v) => pct(v) },
    { clave: "t", t: t("Toneladas", "Tonnes"), num: true, fmt: (v) => num(v) },
    { clave: "usd_kg", t: "USD/kg", num: true, fmt: (v) => num(v, 2) },
    { clave: "dest1", t: t("Destino principal", "Main destination"), fmt: (v) => esc(v ?? "—") },
  ], { orden: "usd", porPagina: 20, leyenda: t("Exportaciones por especie, últimos 12 meses", "Exports by species, last 12 months") });
  main.querySelector("#t-grupos").append(tabla.el);
  tabla.actualizar(d.grupos.map((g) => ({ ...g, dest1: g.destinos[0] ? `${pais(g.destinos[0].pais)} (${num(g.destinos[0].pct, 0)}${t(" %", "%")})` : null })));

  const anios = [...new Set(d.anual.map((a) => a.anio))].sort();
  const val = (g, a, k) => d.anual.find((x) => x.grupo === g && x.anio === a)?.[k] ?? null;
  const col = [c.s1, c.s2, c.s3, c.s4];
  const etqA = (a) => (a > d.anio_completo ? `${a}*` : String(a));
  barrasApiladas(main.querySelector("#g-anual"), {
    categorias: anios.map(etqA), formato: (v) => musd(v),
    series: [...principales.map((g, i) => ({ nombre: grupoTxt(g), color: col[i], valores: anios.map((a) => val(g, a, "usd")) })),
      { nombre: grupoTxt("Resto"), color: col[3], valores: anios.map((a) => d.anual.filter((x) => x.anio === a && !principales.includes(x.grupo)).reduce((s, x) => s + x.usd, 0)) }],
  });
  lineas(main.querySelector("#g-precio"), { x: anios.map(etqA), formato: (v) => `USD ${num(v, 1)}`,
    series: principales.map((g, i) => ({ nombre: grupoTxt(g), color: col[i], valores: anios.map((a) => val(g, a, "usd_kg")) })) });

  if (d.precio_volumen) precioVolumen(main.querySelector("#s-pv"), d.precio_volumen);

  main.querySelector("#csv").addEventListener("click", () => descargarCSV(`mararg_exportaciones_${d.hasta}.csv`,
    d.grupos.flatMap((g) => [...g.destinos.map((x) => ({ especie: g.grupo, destino: x.pais, usd_fob: x.usd, pct: x.pct })),
      { especie: g.grupo, destino: "Otros destinos", usd_fob: g.otros_destinos_usd, pct: null },
      { especie: g.grupo, destino: "Sin país (secreto estadístico)", usd_fob: g.confidencial_usd, pct: null }]
      .map((r) => ({ ...r, periodo: `${u.desde} a ${u.hasta}`, fuente: "INDEC, comercio exterior de bienes" })))));
  return t("Exportaciones pesqueras", "Seafood exports");
}

/** Precio frente a volumen: ¿baja el precio de exportación cuando se desembarca más? y de dónde vino cada cambio del valor. */
function precioVolumen(el, pv) {
  const especies = Object.keys(pv);
  const ver = (g) => {
    const x = pv[g];
    const conVar = x.anios.filter((a) => a.var_valor_pct != null);
    const porVolumen = conVar.filter((a) => Math.abs(a.var_volumen_pct) > Math.abs(a.var_precio_pct)).length;
    const clara = x.p_valor != null && x.p_valor < 0.1;
    const esp = t(x.especie_desembarque[0].toLowerCase() + x.especie_desembarque.slice(1), ESPECIE_EN[x.especie_desembarque] ?? x.especie_desembarque);
    const rho = num(x.rho_desembarque_precio, 2);
    el.innerHTML = `<h2>${t("Precio y volumen", "Price and volume")}</h2>
    <p class="nota">${t(`¿Baja el precio de exportación cuando se desembarca más? Cada punto es un año completo: cuánto se desembarcó de ${esc(esp)} y a qué precio medio se exportó.`, `Does the export price fall when more is landed? Each point is a full year: how much ${esc(esp)} was landed and at what average price it was exported.`)}</p>
    <div class="filtros" id="f-pv"></div>
    <div class="rejilla r2"><div class="grafico" id="g-pv" role="img" aria-label="${t("Desembarque y precio de exportación por año", "Landings and export price by year")}"></div>
    <div><p>${clara
      ? t(`Con ${num(x.n)} años, desembarque y precio se mueven ${x.rho_desembarque_precio > 0 ? "en el mismo sentido" : "en sentido contrario"} (correlación de rangos ${rho}).`, `Over ${num(x.n)} years, landings and price move ${x.rho_desembarque_precio > 0 ? "together" : "in opposite directions"} (rank correlation ${rho}).`)
      : t(`Con ${num(x.n)} años no se ve una relación clara entre cuánto se desembarca y el precio de exportación (correlación de rangos ${rho}). El precio lo marca sobre todo el mercado internacional.`, `Over ${num(x.n)} years there is no clear relation between how much is landed and the export price (rank correlation ${rho}). The price is set mostly by the international market.`)}
    ${t(`En ${num(porVolumen)} de ${num(conVar.length)} años, el volumen exportado movió el valor más que el precio.`, `In ${num(porVolumen)} of ${num(conVar.length)} years, exported volume moved the value more than price did.`)}</p>
    <p class="nota">${t("Es una descripción con pocos años, no una relación de causa. El precio mezcla presentaciones (entero, cola, filete) y destinos.", "This describes few years; it is not a causal relation. The price mixes presentations (whole, tails, fillets) and destinations.")}</p></div></div>
    <div id="t-pv"></div>`;
    el.querySelector("#f-pv").append(segmentado(especies.map((k) => [k, grupoTxt(k)]), g, ver, t("Especie", "Species")));
    dispersion(el.querySelector("#g-pv"), {
      grupos: [{ nombre: grupoTxt(g), puntos: x.anios.map((a) => ({ x: a.t_desembarcadas, y: a.usd_kg, etiqueta: String(a.anio) })) }],
      etiquetaX: t("Desembarque (t)", "Landings (t)"), etiquetaY: t("Precio de exportación (USD/kg)", "Export price (USD/kg)"), formatoX: (v) => num(v), formatoY: (v) => `USD ${num(v, 2)}`, rotulos: true, escala: true,
    });
    const tabla = tablaOrdenable([
      { clave: "anio", t: t("Año", "Year"), fmt: (v) => String(v) },
      { clave: "t_desembarcadas", t: t("Desembarque (t)", "Landings (t)"), num: true, fmt: (v) => num(v) },
      { clave: "usd", t: t("Valor exportado", "Export value"), num: true, fmt: musd },
      { clave: "usd_kg", t: "USD/kg", num: true, fmt: (v) => num(v, 2) },
      { clave: "var_valor_pct", t: t("Cambio del valor", "Change in value"), num: true, fmt: (v) => pct(v) },
      { clave: "var_volumen_pct", t: t("por volumen", "from volume"), num: true, fmt: (v) => pct(v) },
      { clave: "var_precio_pct", t: t("por precio", "from price"), num: true, fmt: (v) => pct(v) },
    ], { orden: "anio", porPagina: 20, leyenda: t(`Valor exportado de ${g.toLowerCase()} por año, separado en volumen y precio`, `${grupoTxt(g)} export value by year, split into volume and price`) });
    el.querySelector("#t-pv").append(tabla.el);
    tabla.actualizar(x.anios);
    const u = conVar.at(-1);
    el.querySelector("#t-pv").insertAdjacentHTML("beforeend", `<p class="nota">${t("El cambio del valor se separa en volumen y precio: (1 + valor) = (1 + volumen) × (1 + precio).", "The change in value is split into volume and price: (1 + value) = (1 + volume) × (1 + price).")} ${u ? t(`Por ejemplo, en ${u.anio} el valor cambió ${pct(u.var_valor_pct)}: ${pct(u.var_volumen_pct)} por volumen y ${pct(u.var_precio_pct)} por precio.`, `For example, in ${u.anio} the value changed ${pct(u.var_valor_pct)}: ${pct(u.var_volumen_pct)} from volume and ${pct(u.var_precio_pct)} from price.`) : ""}</p>`);
  };
  ver(especies[0]);
}

/** Bloque para la ficha de especie. */
export async function bloqueExportaciones(el, codigo) {
  let d;
  try { d = await datos("exportaciones.json"); } catch { return; }
  const g = d.grupos.find((x) => x.ficha === codigo);
  if (!g) return;
  paises(d);
  const dest = g.destinos.slice(0, 3).map((x) => `${esc(paisEn(x.pais))} (${num(x.pct, 0)}${t(" %", "%")})`).join(", ");
  el.innerHTML = `<section class="tarjeta seccion"><h2>${t("Exportaciones", "Exports")}</h2>
  <p>${t(`${musd(g.usd)} en los últimos 12 meses (${pct(g.var_pct)} frente a los 12 anteriores), ${num(g.t)} t de producto a ${ukg(g.usd_kg)}. Principales destinos: ${dest}.`, `${musd(g.usd)} over the last 12 months (${pct(g.var_pct)} against the previous 12), ${num(g.t)} t of product at ${ukg(g.usd_kg)}. Main destinations: ${dest}.`)}</p>
  <p class="nota">${t(`INDEC, productos NCM ${g.grupo === "Merluza" ? "de merluzas (Merluccius spp.; casi toda hubbsi)" : `de ${esc(g.grupo.toLowerCase())}`}.`, `INDEC, NCM products of ${g.grupo === "Merluza" ? "hakes (Merluccius spp.; almost all Argentine hake)" : esc(grupoTxt(g.grupo).toLowerCase())}.`)} <a href="#/exportaciones">${t("Ver todas las exportaciones", "See all exports")}</a>.</p></section>`;
}
