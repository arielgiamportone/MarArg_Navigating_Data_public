// Estimación satelital del mes: bloque para la ficha de especie (calamar Illex, langostino).
import { datos, num, esc, mes } from "../util.js";
import { lineaMensual } from "../graficos.js";

const TITULO = { "Calamar Illex": "calamar", Langostino: "langostino", "Merluza hubbsi": "merluza hubbsi" };

export async function bloqueSatelital(el, especie) {
  let d;
  try { d = await datos("satelital.json"); } catch { return; }
  const s = d.especies[especie];
  const desc = d.descartadas?.[especie];
  if (!s && desc) {
    el.innerHTML = `<section class="tarjeta seccion"><h2>Estimación satelital del mes</h2><p class="nota">Se probó estimar los desembarques de ${esc(TITULO[especie] ?? especie)} con las horas de pesca de su flota medidas por satélite. Evaluada en ${num(desc.n)} meses que el modelo no vio, su error medio (${num(desc.mae.estimado)} t) ${desc.mae.estimado < desc.mae.ingenuo ? "mejora al de repetir el mismo mes del año anterior" : "no mejora al de repetir el mismo mes del año anterior"} (${num(desc.mae.ingenuo)} t) pero no al de un modelo de serie temporal (${num(desc.mae.sarima)} t), así que no se publica. La prueba se repite cada mes.</p></section>`;
    return;
  }
  if (!s) return;
  const conBanda = s.meses.filter((f) => f.inf80 != null);
  const pend = s.pendientes.filter((f) => f.inf80 != null);
  const anios = Object.entries(s.por_anio);
  el.innerHTML = `<section class="tarjeta seccion"><h2>Estimación satelital del mes</h2>
  <p class="nota">Cuánto se desembarcó en cada mes según las horas de pesca de los ${esc(s.flota)}, medidas por satélite (AIS). No es un pronóstico a futuro: las horas de un mes solo se conocen cuando el mes pasó. Sirve para tener una cifra antes de que la Subsecretaría cierre el mes y como control independiente del dato declarado.</p>
  ${pend.length ? `<div class="kpis">${pend.map((f) => `<div class="kpi"><span class="etq">Estimación para ${mes(f.mes, true)} (sin dato oficial todavía)</span><span class="val">${num(f.estimado)} t</span><span class="det">80 %: ${num(f.inf80)} – ${num(f.sup80)} t · ${num(f.horas)} h de pesca</span></div>`).join("")}</div>` : ""}
  <div class="grafico" id="g-sat" role="img" aria-label="Desembarque declarado y estimación satelital por mes"></div>
  <p class="nota">Cada punto de la estimación se calculó solo con los meses anteriores, como se habría hecho en su momento. Se espera que 1 de cada 5 meses quede fuera del intervalo del 80 %; en estos datos quedó fuera el ${num(100 - s.cobertura80, 0)} % (${num(s.fuera80.length)} de ${num(s.n_intervalo)} meses)${Math.abs(s.cobertura80 - 80) <= 5 ? ", en línea con lo esperado" : s.cobertura80 < 75 ? ", así que el intervalo todavía es algo angosto" : ", así que el intervalo es algo conservador"}. El ancho se ajusta solo: si un mes queda fuera, el siguiente intervalo se ensancha.</p>
  <div class="tabla-envoltura"><table class="tabla"><caption>Error medio mensual, evaluado mes a mes desde 2022</caption>
  <thead><tr><th>Año</th><th class="num">Estimación satelital</th><th class="num">Mismo mes del año anterior</th><th class="num">Serie temporal (SARIMA)</th></tr></thead><tbody>
  ${anios.map(([a, v]) => `<tr><td>${a}</td><td class="num">${num(v.estimado)} t</td><td class="num">${num(v.ingenuo)} t</td><td class="num">${num(v.sarima)} t</td></tr>`).join("")}
  <tr><th>Total (${num(s.n)} meses)</th><th class="num">${num(s.mae.estimado)} t</th><th class="num">${num(s.mae.ingenuo)} t</th><th class="num">${num(s.mae.sarima)} t</th></tr></tbody></table></div>
  <p class="nota">Con la estimación satelital el error medio baja ${num(-s.mejora_ingenuo_pct, 0)} % frente a repetir el mismo mes del año anterior y ${num(-s.mejora_sarima_pct, 0)} % frente a la serie temporal. Se publica solo mientras les gane a los dos; la prueba se repite cada mes. Método en <a href="#/datos">Datos y método</a>.</p></section>`;
  const obs = s.meses.filter((f) => f.observado != null);
  lineaMensual(el.querySelector("#g-sat"), {
    fechas: obs.map((f) => f.mes),
    series: [{ nombre: "Declarado (SSPyA)", valores: obs.map((f) => f.observado) }],
    pronostico: conBanda.map((f) => [f.mes, f.estimado, f.inf80, f.sup80]),
    nombrePronostico: "Estimación satelital",
  });
}
