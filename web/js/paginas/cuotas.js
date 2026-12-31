// Cuota frente a actividad: la CITC de merluza hubbsi de cada buque y titular frente a sus horas de pesca aparente.
import { datos, num, esc, h, normal, tablaOrdenable, descargarCSV, segmentado } from "../util.js";
import { dispersion } from "../graficos.js";

const SITUACION = {
  activo: "Con pesca", inactivo: "Sin pesca en el año", sin_ais: "Sin AIS identificado", siniestrado: "Siniestrado (cuota en transferencia)",
};

export async function render(main, { meta }) {
  const d = await datos("cuotas.json");
  const a = d.anio;
  const r = d.resumen;
  const pctT = (t) => (t / d.total_t) * 100;
  const largos = d.buques.filter((b) => b.situacion === "inactivo" && (b.ultimo_anio_pesca ?? 0) <= a - 3);
  const tLargos = largos.reduce((s, b) => s + b.t, 0);

  main.innerHTML = `
  <p class="migas"><a href="#/buques">Buques</a> › Cuota y actividad</p>
  <section class="portada"><h1>Cuota y actividad: merluza hubbsi</h1>
  <p class="bajada">La cuota individual de merluza hubbsi de cada buque para ${a} (Disposición SSPyA 1/${a}) frente a las horas que
  pescó ese año según su señal AIS. Por buque y por titular, porque la cuota es transferible entre buques.</p></section>
  <div class="aviso info"><strong>Cómo leerlo.</strong>Las horas de pesca no son toneladas capturadas: un buque más grande o más
  eficiente pesca más por hora, y un buque con cuota de merluza también puede pescar otras especies. La cuota es transferible:
  una empresa puede pescar con un buque la cuota asignada a otro. Un buque «sin pesca» puede estar en reparación, amarrado,
  reemplazado o con el AIS apagado. Esto describe; no mide cumplimiento.</div>
  <div class="kpis">
    <div class="kpi"><span class="etq">Buques con cuota de merluza, ${a}</span><span class="val">${num(d.buques.length)}</span><span class="det">${num(d.total_t)} t asignadas</span></div>
    <div class="kpi"><span class="etq">Con pesca registrada en ${a}</span><span class="val">${num(r.activo.buques)}</span><span class="det">${num(pctT(r.activo.t), 1)} % de la cuota</span></div>
    <div class="kpi"><span class="etq">Sin pesca registrada en ${a}</span><span class="val">${num(r.inactivo.buques)}</span><span class="det">${num(r.inactivo.t)} t · ${num(pctT(r.inactivo.t), 1)} % de la cuota</span></div>
    <div class="kpi"><span class="etq">Sin pesca desde ${a - 3} o antes (o nunca)</span><span class="val">${num(largos.length)}</span><span class="det">${num(tLargos)} t · ${num(pctT(tLargos), 1)} % de la cuota</span></div>
  </div>
  <section class="tarjeta"><h2>Cuota frente a horas de pesca, ${a}</h2>
    <p class="nota">Cada punto es un buque con identidad AIS. La línea punteada es la pesca proporcional a la cuota (índice 1: ${num(d.horas_por_tonelada_total, 2)} horas por tonelada): arriba, buques que pescan más horas de lo que les tocaría por su cuota; abajo, menos. Los buques grandes suelen quedar abajo porque capturan más por hora. La asociación entre cuota y horas es ${d.spearman >= 0.5 ? "clara" : "moderada"} (correlación de rangos ${num(d.spearman, 2)}). Toque un punto para abrir la ficha del buque.</p>
    <div class="grafico alto" id="g" role="img" aria-label="Dispersión de cuota y horas de pesca por buque"></div></section>
  <section class="tarjeta seccion"><h2>Por buque</h2>
    <div class="filtros" id="f"><label>Buscar<input type="search" id="q" placeholder="Buque o titular"></label></div>
    <div id="t-buques"></div>
    <p><button class="boton" type="button" id="csv">Descargar (CSV)</button></p>
    <p class="nota">Índice: parte de las horas sobre parte de la cuota, entre los buques con AIS. 1 = pesca en proporción a su cuota; 0,5 = la mitad; 2 = el doble.</p>
  </section>
  <section class="tarjeta seccion"><h2>Por titular</h2>
    <p class="nota">La cuota y las horas de todos los buques de cada titular. Es la comparación más justa, porque la cuota se mueve entre buques de la misma empresa.</p>
    <div id="t-tit"></div>
  </section>
  <section class="tarjeta seccion"><h2>De dónde sale</h2>
    <p><strong>Cuota:</strong> anexo I de la <a href="${meta.buques.cuotas.url}">${esc(meta.buques.cuotas.norma)}</a>, CITC de merluza hubbsi por buque y titular. <strong>Horas:</strong> pesca aparente de Global Fishing Watch (CC BY-NC 4.0) dentro de la ZEE, del 1 de enero de ${a} hasta ${esc(meta.buques.gfw.descargado)}. Se considera «sin pesca» a un buque con menos de ${num(d.umbral_inactivo_h)} horas en el año. El cruce entre la norma y la señal AIS se hace por nombre y MMSI (ver <a href="#/datos">Datos y método</a>).</p>
  </section>`;

  const conAis = d.buques.filter((b) => b.situacion === "activo" || b.situacion === "inactivo");
  dispersion(main.querySelector("#g"), {
    grupos: [
      { nombre: `Con pesca en ${a}`, puntos: conAis.filter((b) => b.situacion === "activo").map((b) => ({ x: b.t, y: b.horas, etiqueta: `${b.buque} · ${b.titular ?? ""}`, id: b.id })) },
      { nombre: `Sin pesca en ${a}`, puntos: conAis.filter((b) => b.situacion === "inactivo").map((b) => ({ x: b.t, y: b.horas, etiqueta: `${b.buque} · última pesca ${b.ultimo_anio_pesca ?? "—"}`, id: b.id })) },
    ],
    etiquetaX: "Cuota de merluza (t, escala logarítmica)", etiquetaY: `Horas de pesca ${a}`, logX: true,
    referencia: { nombre: "Proporcional a la cuota (índice 1)", pendiente: d.horas_por_tonelada_total },
    alClic: (id) => { location.hash = `#/buques/${encodeURIComponent(id)}`; },
  });

  let sit = "", actuales = d.buques;
  const t = tablaOrdenable([
    { clave: "buque", t: "Buque", fmt: (v, f) => `<a href="#/buques/${encodeURIComponent(f.id)}">${esc(v)}</a>` },
    { clave: "titular", t: "Titular", fmt: (v, f) => esc(v ?? f.estado ?? "—") },
    { clave: "t", t: "Cuota (t)", num: true, fmt: (v) => num(v) },
    { clave: "horas", t: `Horas ${a}`, num: true, fmt: (v) => num(v) },
    { clave: "horas_prev", t: `Horas ${a - 1}`, num: true, fmt: (v) => num(v) },
    { clave: "indice", t: "Índice", num: true, fmt: (v) => (v == null ? "—" : num(v, 2)) },
    { clave: "situacion", t: "Situación", fmt: (v, f) => esc(SITUACION[v]) + (v === "inactivo" && f.ultimo_anio_pesca ? ` <span class="nota">(última pesca ${f.ultimo_anio_pesca})</span>` : "") },
  ], { orden: "t", porPagina: 25, leyenda: "Cuota y actividad por buque" });
  main.querySelector("#t-buques").append(t.el);
  const q = main.querySelector("#q");
  const filtrar = () => {
    const s = normal(q.value.trim());
    actuales = d.buques.filter((b) => (!sit || b.situacion === sit) && (!s || normal(`${b.buque} ${b.titular ?? ""}`).includes(s)));
    t.actualizar(actuales);
  };
  main.querySelector("#f").append(segmentado([["", "Todos"], ...Object.entries(SITUACION).filter(([k]) => r[k]?.buques)], sit, (v) => { sit = v; filtrar(); }, "Situación"));
  q.addEventListener("input", filtrar);
  filtrar();
  main.querySelector("#csv").addEventListener("click", () => descargarCSV(`mararg_cuota_actividad_merluza_${a}.csv`, actuales.map((b) => ({
    buque: b.buque, matricula: b.id.slice(1), titular: b.titular ?? "", estado: b.estado ?? "", cuota_t: b.t, citc_pct: b.pct,
    [`horas_${a}`]: b.horas, [`horas_${a - 1}`]: b.horas_prev, indice: b.indice, situacion: SITUACION[b.situacion],
    ultimo_anio_con_pesca: b.ultimo_anio_pesca, eslora_m: b.eslora,
    fuentes: `${meta.buques.cuotas.norma}; Global Fishing Watch (CC BY-NC 4.0)` }))));

  const tt = tablaOrdenable([
    { clave: "titular", t: "Titular", fmt: (v) => esc(v) },
    { clave: "buques", t: "Buques", num: true, fmt: (v) => num(v) },
    { clave: "pct_cuota", t: "Cuota", num: true, fmt: (v) => `${num(v, 2)} %` },
    { clave: "pct_horas", t: "Horas", num: true, fmt: (v) => (v == null ? "—" : `${num(v, 2)} %`) },
    { clave: "indice", t: "Índice", num: true, fmt: (v) => (v == null ? "—" : num(v, 2)) },
    { clave: "inactivos", t: "Buques sin pesca", num: true, fmt: (v) => num(v) },
  ], { orden: "pct_cuota", porPagina: 20, leyenda: "Cuota y actividad por titular" });
  main.querySelector("#t-tit").append(tt.el);
  tt.actualizar(d.titulares);
  return "Cuota y actividad";
}
