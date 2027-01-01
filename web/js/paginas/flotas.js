import { datos, num, ton, delta, esc } from "../util.js";
import { silueta, tipoFlota } from "../visual.js";
import { kpisFicha, bloquesSerie, ranking, noEncontrado, comparador } from "./comun.js";

const DESCRIPCION = {
  Altura: "Buques fresqueros de altura: conservan la captura en hielo y operan lejos de la costa, sobre todo sobre merluza.",
  Arrastreros: "Arrastreros congeladores: procesan y congelan a bordo; mareas largas en la plataforma.",
  Poteros: "Poteros: pescan calamar con luces y poteras durante la noche.",
  Costeros: "Fresqueros costeros: mareas cortas cerca de la costa, con especies del variado costero.",
  Tangoneros: "Tangoneros: arrastreros con tangones para langostino.",
  "Rada o ría": "Lanchas de rada o ría: embarcaciones pequeñas que operan en bahías y golfos.",
  Surimeros: "Surimeros: congeladores que elaboran surimi a bordo.",
  Tramperos: "Tramperos: pescan con trampas, sobre todo centolla.",
  Palangreros: "Palangreros: pescan con líneas de anzuelos, sobre todo merluza negra.",
};

export async function render(main, { meta, params }) {
  const flotas = await datos("flotas.json");
  if (params[0]) return ficha(main, meta, flotas, params[0]);
  const grupos = {};
  for (const f of flotas) (grupos[f.tipo || "Otras"] ??= []).push(f);
  main.innerHTML = `
  <section class="portada"><h1>Flotas</h1>
  <p class="bajada">Los tipos de flota de la Subsecretaría de Pesca y Acuicultura, agrupados en fresqueros y congeladores. Toneladas de los últimos 12 meses.</p></section>
  ${Object.entries(grupos).map(([g, fs]) => `<h2>${esc(g)}</h2><div class="lista-fichas">${fs.map((f) => `
    <a class="item" href="#/flotas/${f.codigo}"><span class="sil-mini">${silueta(tipoFlota(f.nombre), { rotulo: false })}</span><span class="t">${esc(f.nombre)}</span><br>
    <span class="val" style="font-size:1.25rem;font-weight:700">${ton(f.t12)}</span><br>
    <span class="s">${delta(f.var12, "")} · ${num(f.part, 1)} % del total</span><br>
    <span class="s">${esc(DESCRIPCION[f.nombre] ?? "")}</span></a>`).join("")}</div>`).join("")}
  <section class="tarjeta seccion" id="comparar"></section>
  <p class="nota seccion">El listado de buques por arte está en el <a href="#/buques">catálogo de buques</a>.</p>`;
  const orden = [...flotas].sort((a, b) => b.t12 - a.t12).map((f) => f.nombre);
  await comparador(main.querySelector("#comparar"), { dim: "flota", meta, nombres: orden, defecto: orden.slice(0, 3) });
  return "Flotas";
}

async function ficha(main, meta, flotas, codigo) {
  const f = flotas.find((x) => x.codigo === codigo);
  if (!f) return noEncontrado(main, "flotas", "Flotas");
  main.innerHTML = `
  <p class="migas"><a href="#/flotas">Flotas</a> › ${esc(f.tipo)}</p>
  <div class="ficha-cab"><h1>${esc(f.nombre)}</h1><span class="etiqueta">${esc(f.tipo)}</span></div>
  <div class="ficha-hero flota-hero"><div>${silueta(tipoFlota(f.nombre), { rotulo: false })}<p class="nota">Silueta ilustrativa de un ${tipoFlota(f.nombre)}.</p></div>
    <p class="bajada">${esc(DESCRIPCION[f.nombre] ?? "")}</p></div>
  ${kpisFicha(f)}
  <div id="bloques-serie"></div>
  <div class="rejilla r2 seccion">
    <section class="tarjeta" id="r-especies"></section>
    <section class="tarjeta" id="r-puertos"></section>
  </div>`;
  await bloquesSerie(main, meta, "flota", f.nombre, f.estacionalidad);
  ranking(main.querySelector("#r-especies"), { items: f.especies.top, dim: "especie", meta, titulo: `Especies en ${f.especies.anio}` });
  ranking(main.querySelector("#r-puertos"), { items: f.puertos.top, dim: "puerto", meta, titulo: `Puertos en ${f.puertos.anio}` });
  return f.nombre;
}
