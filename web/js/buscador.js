// Buscador global: especies, buques, puertos, flotas y secciones. Se arma al abrirlo por primera vez, con los mismos
// JSON que ya usa la web.
import { datos, esc, normal } from "./util.js";
import { fotosEspecies, icono } from "./visual.js";

const SECCIONES = [
  ["Inicio", "#/"], ["Resumen del mes", "#/resumen"], ["Historia desde 1989", "#/historia"], ["Puertos", "#/puertos"],
  ["Especies", "#/especies"], ["Temporada de calamar", "#/calamar"], ["Temporada de langostino", "#/langostino"], ["Temporada de merluza", "#/merluza"],
  ["Pronóstico", "#/pronostico"], ["Buques", "#/buques"], ["Tipos de flota", "#/flotas"], ["Cuota y actividad", "#/cuotas"],
  ["Esfuerzo en el mar", "#/esfuerzo"], ["Milla 201", "#/milla201"], ["Exportaciones", "#/exportaciones"],
  ["Precio y volumen", "#/exportaciones"], ["Datos y método", "#/datos"],
];
let indice = null;

async function armar() {
  const [esp, buq, pue, flo, fotos] = await Promise.all([datos("especies.json"), datos("buques.json"), datos("puertos.json"),
    datos("flotas.json"), fotosEspecies()]);
  return [
    ...SECCIONES.map(([t, u]) => ({ t, u, tipo: "Sección", k: normal(t) })),
    ...esp.map((e) => ({ t: e.nombre, sub: e.cientifico, u: `#/especies/${e.codigo}`, tipo: "Especie", peso: e.t12 ?? 0,
      img: fotos[e.codigo]?.mini ?? fotos[e.codigo]?.archivo, grupo: e.grupo, k: normal(`${e.nombre} ${e.cientifico ?? ""} ${e.alfa3 ?? ""} ${e.ingles ?? ""}`) })),
    ...(pue.puertos ?? pue).map((p) => ({ t: p.nombre, sub: p.provincia, u: `#/puertos/${p.codigo}`, tipo: "Puerto", peso: p.t12 ?? 0, k: normal(`${p.nombre} ${p.provincia ?? ""}`) })),
    ...flo.map((f) => ({ t: f.nombre, sub: f.tipo, u: `#/flotas/${f.codigo}`, tipo: "Flota", peso: f.t12 ?? 0, k: normal(f.nombre) })),
    ...buq.map((b) => ({ t: b.nombre, sub: [b.titular, b.matricula ? `matrícula ${b.matricula}` : "", b.arte].filter(Boolean).join(" · "),
      u: `#/buques/${encodeURIComponent(b.id)}`, tipo: "Buque", peso: b.t_citc ?? 0, k: normal(`${b.nombre} ${b.nombre_ais ?? ""} ${b.matricula ?? ""} ${b.mmsi ?? ""} ${b.titular ?? ""}`) })),
  ];
}

function buscar(q) {
  const s = normal(q.trim());
  if (!s) return [];
  const orden = { Sección: 0, Especie: 1, Puerto: 2, Flota: 3, Buque: 4 };
  return indice
    .map((x) => ({ x, pos: x.k.indexOf(s) }))
    .filter((r) => r.pos >= 0)
    // primero lo que empieza con lo buscado; después por tipo y por importancia (toneladas o cuota)
    .sort((a, b) => (b.pos === 0) - (a.pos === 0) || orden[a.x.tipo] - orden[b.x.tipo] || (b.x.peso ?? 0) - (a.x.peso ?? 0))
    .slice(0, 14).map((r) => r.x);
}

export function iniciarBuscador() {
  const dlg = document.getElementById("buscador");
  const q = document.getElementById("buscador-q");
  const lista = document.getElementById("buscador-res");
  let res = [], sel = 0;
  const pintar = () => {
    lista.innerHTML = res.length ? res.map((r, i) => `<li><a href="${r.u}" role="option" aria-selected="${i === sel}">
      ${r.tipo === "Especie" ? (r.img ? `<img class="miniatura" src="${r.img}" alt="" width="44" height="33">` : icono(r.grupo, "miniatura icono-grupo", r.t)) : ""}
      <span><b>${esc(r.t)}</b>${r.sub ? `<span class="sub">${esc(r.sub)}</span>` : ""}</span><span class="tipo">${r.tipo}</span></a></li>`).join("")
      : (q.value.trim() ? `<li class="nota">Sin resultados para «${esc(q.value.trim())}».</li>` : "");
  };
  const abrir = async () => {
    if (!dlg.open) dlg.showModal();
    q.select();
    if (!indice) { lista.innerHTML = `<li class="nota">Cargando…</li>`; indice = await armar(); }
    res = buscar(q.value); sel = 0; pintar();
  };
  document.querySelector(".buscar-boton").addEventListener("click", abrir);
  document.addEventListener("keydown", (e) => {
    if (e.key === "/" && !dlg.open && !/input|textarea|select/i.test(document.activeElement?.tagName ?? "")) { e.preventDefault(); abrir(); }
  });
  q.addEventListener("input", () => { if (!indice) return; res = buscar(q.value); sel = 0; pintar(); });
  q.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); sel = (sel + (e.key === "ArrowDown" ? 1 : res.length - 1)) % Math.max(res.length, 1); pintar(); }
    if (e.key === "Enter") { e.preventDefault(); if (res[sel]) { location.hash = res[sel].u; dlg.close(); } }
  });
  lista.addEventListener("click", (e) => { if (e.target.closest("a")) dlg.close(); });
  dlg.addEventListener("click", (e) => { if (e.target === dlg) dlg.close(); });
}
