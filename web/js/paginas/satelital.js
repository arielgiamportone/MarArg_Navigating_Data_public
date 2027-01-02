// Estimación satelital del mes: bloque para la ficha de especie (calamar Illex, langostino).
import { datos, num, esc, mes, t } from "../util.js";
import { lineaMensual } from "../graficos.js";

const TITULO = { "Calamar Illex": "calamar", Langostino: "langostino", "Merluza hubbsi": "merluza hubbsi" };

const FLOTA_EN = {
  "poteros de bandera argentina en la ZEE": "Argentine-flagged squid jiggers in the EEZ",
  "arrastreros de bandera argentina sin cuota individual, en la ZEE": "Argentine-flagged trawlers without individual quota, in the EEZ",
  "buques con cuota de merluza hubbsi, en la ZEE": "vessels with Argentine hake quota, in the EEZ",
};
const NOMBRE_EN = { "Calamar Illex": "Argentine shortfin squid", Langostino: "Argentine red shrimp", "Merluza hubbsi": "Argentine hake" };

export async function bloqueSatelital(el, especie) {
  let d;
  try { d = await datos("satelital.json"); } catch { return; }
  const s = d.especies[especie];
  const desc = d.descartadas?.[especie];
  if (!s && desc) {
    const mejora = desc.mae.estimado < desc.mae.ingenuo;
    el.innerHTML = `<section class="tarjeta seccion"><h2>${t("Estimación satelital del mes", "Satellite estimate of the month")}</h2><p class="nota">${t(
      `Se probó estimar los desembarques de ${esc(TITULO[especie] ?? especie)} con las horas de pesca de su flota medidas por satélite. Evaluada en ${num(desc.n)} meses que el modelo no vio, su error medio (${num(desc.mae.estimado)} t) ${mejora ? "mejora al de repetir el mismo mes del año anterior" : "no mejora al de repetir el mismo mes del año anterior"} (${num(desc.mae.ingenuo)} t) pero no al de un modelo de serie temporal (${num(desc.mae.sarima)} t), así que no se publica. La prueba se repite cada mes.`,
      `We tried estimating ${esc(NOMBRE_EN[especie] ?? especie)} landings from its fleet's satellite-measured fishing hours. Tested on ${num(desc.n)} months the model had not seen, its mean error (${num(desc.mae.estimado)} t) ${mejora ? "beats" : "does not beat"} repeating the same month of the previous year (${num(desc.mae.ingenuo)} t) but not a time-series model (${num(desc.mae.sarima)} t), so it is not published. The test is repeated every month.`)}</p></section>`;
    return;
  }
  if (!s) return;
  const conBanda = s.meses.filter((f) => f.inf80 != null);
  const pend = s.pendientes.filter((f) => f.inf80 != null);
  const anios = Object.entries(s.por_anio);
  const fuera = num(100 - s.cobertura80, 0);
  const lectura = Math.abs(s.cobertura80 - 80) <= 5 ? t(", en línea con lo esperado", ", in line with what is expected")
    : s.cobertura80 < 75 ? t(", así que el intervalo todavía es algo angosto", ", so the interval is still somewhat narrow")
      : t(", así que el intervalo es algo conservador", ", so the interval is somewhat conservative");
  el.innerHTML = `<section class="tarjeta seccion"><h2>${t("Estimación satelital del mes", "Satellite estimate of the month")}</h2>
  <p class="nota">${t(`Cuánto se desembarcó en cada mes según las horas de pesca de los ${esc(s.flota)}, medidas por satélite (AIS). No es un pronóstico a futuro: las horas de un mes solo se conocen cuando el mes pasó. Sirve para tener una cifra antes de que la Subsecretaría cierre el mes y como control independiente del dato declarado.`,
    `How much was landed each month according to the fishing hours of ${esc(FLOTA_EN[s.flota] ?? s.flota)}, measured by satellite (AIS). It is not a forecast: a month's hours are only known once the month is over. It gives a figure before the Undersecretariat closes the month and an independent check on the reported figure.`)}</p>
  ${pend.length ? `<div class="kpis">${pend.map((f) => `<div class="kpi"><span class="etq">${t(`Estimación para ${mes(f.mes, true)} (sin dato oficial todavía)`, `Estimate for ${mes(f.mes, true)} (no official figure yet)`)}</span><span class="val">${num(f.estimado)} t</span><span class="det">80${t(" %", "%")}: ${num(f.inf80)} – ${num(f.sup80)} t · ${num(f.horas)} ${t("h de pesca", "fishing hours")}</span></div>`).join("")}</div>` : ""}
  <div class="grafico" id="g-sat" role="img" aria-label="${t("Desembarque declarado y estimación satelital por mes", "Reported landings and satellite estimate by month")}"></div>
  <p class="nota">${t(`Cada punto de la estimación se calculó solo con los meses anteriores, como se habría hecho en su momento. Se espera que 1 de cada 5 meses quede fuera del intervalo del 80 %; en estos datos quedó fuera el ${fuera} % (${num(s.fuera80.length)} de ${num(s.n_intervalo)} meses)${lectura}. El ancho se ajusta solo: si un mes queda fuera, el siguiente intervalo se ensancha.`,
    `Each estimate was computed with earlier months only, as it would have been at the time. One month in five is expected to fall outside the 80% interval; in these data ${fuera}% did (${num(s.fuera80.length)} of ${num(s.n_intervalo)} months)${lectura}. The width adapts: when a month falls outside, the next interval widens.`)}</p>
  <div class="tabla-envoltura"><table class="tabla"><caption>${t("Error medio mensual, evaluado mes a mes desde 2022", "Mean monthly error, evaluated month by month since 2022")}</caption>
  <thead><tr><th>${t("Año", "Year")}</th><th class="num">${t("Estimación satelital", "Satellite estimate")}</th><th class="num">${t("Mismo mes del año anterior", "Same month last year")}</th><th class="num">${t("Serie temporal (SARIMA)", "Time series (SARIMA)")}</th></tr></thead><tbody>
  ${anios.map(([a, v]) => `<tr><td>${a}</td><td class="num">${num(v.estimado)} t</td><td class="num">${num(v.ingenuo)} t</td><td class="num">${num(v.sarima)} t</td></tr>`).join("")}
  <tr><th>${t(`Total (${num(s.n)} meses)`, `Total (${num(s.n)} months)`)}</th><th class="num">${num(s.mae.estimado)} t</th><th class="num">${num(s.mae.ingenuo)} t</th><th class="num">${num(s.mae.sarima)} t</th></tr></tbody></table></div>
  <p class="nota">${t(`Con la estimación satelital el error medio baja ${num(-s.mejora_ingenuo_pct, 0)} % frente a repetir el mismo mes del año anterior y ${num(-s.mejora_sarima_pct, 0)} % frente a la serie temporal. Se publica solo mientras les gane a los dos; la prueba se repite cada mes. Método en <a href="#/datos">Datos y método</a>.`,
    `The satellite estimate cuts the mean error by ${num(-s.mejora_ingenuo_pct, 0)}% against repeating last year's month and by ${num(-s.mejora_sarima_pct, 0)}% against the time series. It is published only while it beats both; the test is repeated every month. Method (in Spanish) in <a href="#/datos">Data and method</a>.`)}</p></section>`;
  const obs = s.meses.filter((f) => f.observado != null);
  lineaMensual(el.querySelector("#g-sat"), {
    fechas: obs.map((f) => f.mes),
    series: [{ nombre: t("Declarado (SSPyA)", "Reported (SSPyA)"), valores: obs.map((f) => f.observado) }],
    pronostico: conBanda.map((f) => [f.mes, f.estimado, f.inf80, f.sup80]),
    nombrePronostico: t("Estimación satelital", "Satellite estimate"),
  });
}
