import { datos, num, ton, esc, h, tablaPlegable, descargarCSV, segmentado } from "../util.js";
import { barrasAnuales, barrasRanking, liberar } from "../graficos.js";
import { huecoDe } from "./comun.js";

const NOMBRES = { total: "Total del país", especie: "Especie", puerto: "Puerto", flota: "Flota" };

export async function render(main, { meta }) {
  const anual = await datos("anual.json");
  const ultimo = meta.portada.anio_actual;
  const anios = [];
  for (let a = 1989; a <= ultimo; a++) anios.push(a);
  main.innerHTML = `
  <section class="portada">
    <h1>Historia: 1989 a hoy</h1>
    <p class="bajada">Los desembarques de cada año, en total o por especie, puerto o flota. 1989-1999 y el total 2010-2013
    son del Ministerio de Agricultura, Ganadería y Pesca; 2000-2013 por especie y el total 2000-2009, de un informe
    impreso de la Subsecretaría de Pesca y Acuicultura; desde 2014, de sus tablas.</p>
  </section>
  <div class="aviso"><strong>Fuentes y huecos.</strong>2000-2013 por especie y el total 2000-2009 salen del informe
  impreso de la Subsecretaría «Evolución de los desembarques 2008-2013» (MAGyP, 2014), que no está en datos abiertos.
  Por puerto y por flota no hay desglose publicado de 2000 a 2013: el archivo del Ministerio 2010-2013 lo trae con las
  toneladas cruzadas entre filas (<a href="#/datos">detalle</a>). Esos huecos se ven vacíos y marcados: no se interpola.</div>
  <section class="tarjeta">
    <div class="filtros" id="filtros"></div>
    <h2 id="titulo-serie"></h2>
    <div class="grafico alto" id="g-serie" role="img" aria-label="Barras anuales de la serie elegida"></div>
    <div id="t-serie"></div>
    <p><button class="boton" type="button" id="csv">Descargar la serie (CSV)</button></p>
  </section>
  <section class="tarjeta seccion">
    <div class="filtros" id="filtros-anio"></div>
    <h2 id="titulo-ranking"></h2>
    <p class="nota">Las diez mayores del año elegido. Los nombres de flotas y puertos cambian de una fuente a otra.</p>
    <div id="g-ranking" role="img" aria-label="Ranking del año"></div>
  </section>`;

  let dim = "total", valor = "Total", dimRank = "especie", anioRank = ultimo - 1;
  const f = main.querySelector("#filtros");
  const sel = h(`<label>Serie<select></select></label>`);
  f.append(segmentado(Object.entries(NOMBRES), dim, (d) => { dim = d; llenar(); pintar(); }, "Dimensión"), sel);
  const select = sel.querySelector("select");
  function llenar() {
    const vals = Object.keys(anual.series[dim]);
    const total = (v) => Object.values(anual.series[dim][v]).reduce((a, b) => a + (b || 0), 0);
    vals.sort((a, b) => total(b) - total(a));
    select.innerHTML = vals.map((v) => `<option>${esc(v)}</option>`).join("");
    valor = vals[0];
    sel.hidden = dim === "total";
  }
  select.addEventListener("change", () => { valor = select.value; pintar(); });
  function pintar() {
    liberar();
    const s = anual.series[dim][valor];
    main.querySelector("#titulo-serie").textContent = dim === "total" ? "Total del país" : `${NOMBRES[dim]}: ${valor}`;
    barrasAnuales(main.querySelector("#g-serie"), { anios, valores: anios.map((a) => s[a] ?? null), incompletos: anual.incompletos, ...huecoDe(dim) });
    main.querySelector("#t-serie").innerHTML = tablaPlegable(["Año", { t: "Toneladas", num: true }],
      anios.filter((a) => s[a] != null).map((a) => [a + (anual.incompletos.includes(a) ? " (incompleto)" : ""), num(s[a], 1)]));
    pintarRanking();
  }
  main.querySelector("#csv").addEventListener("click", () => {
    const s = anual.series[dim][valor];
    descargarCSV(`mararg_anual_${dim}_${valor}.csv`.replace(/\s+/g, "_"),
      anios.filter((a) => s[a] != null).map((a) => ({ anio: a, dimension: dim, valor, toneladas: s[a], completo: !anual.incompletos.includes(a) })));
  });

  const fa = main.querySelector("#filtros-anio");
  const disponibles = anios.filter((a) => anual.series.total.Total[a] != null).reverse();
  const selAnio = h(`<label>Año<select>${disponibles.map((a) => `<option ${a === anioRank ? "selected" : ""}>${a}</option>`).join("")}</select></label>`);
  fa.append(segmentado([["especie", "Especies"], ["puerto", "Puertos"], ["flota", "Flotas"]], dimRank, (d) => { dimRank = d; pintar(); }, "Ranking por"), selAnio);
  selAnio.querySelector("select").addEventListener("change", (e) => { anioRank = Number(e.target.value); pintar(); });
  function pintarRanking() {
    const items = Object.entries(anual.series[dimRank]).map(([k, v]) => [k, v[anioRank] ?? 0]).filter((x) => x[1] > 0)
      .sort((a, b) => b[1] - a[1]).slice(0, 10);
    main.querySelector("#titulo-ranking").textContent = `${{ especie: "Especies", puerto: "Puertos", flota: "Flotas" }[dimRank]} con más desembarques en ${anioRank}${anual.incompletos.includes(anioRank) ? " (año incompleto)" : ""}`;
    const enlace = { especie: "especies", puerto: "puertos", flota: "flotas" }[dimRank];
    barrasRanking(main.querySelector("#g-ranking"), {
      items, alEnlace: (n) => { const cod = (meta.codigos.serie[`${dimRank}|${n}`] || "").replace(`${dimRank}-`, ""); if (cod) location.hash = `#/${enlace}/${cod}`; },
    });
  }
  llenar();
  pintar();
  return "Historia 1989-hoy";
}
