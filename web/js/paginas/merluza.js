// Temporada de merluza hubbsi: desembarques acumulados por año, por stock y frente a la suma de las CITC, puertos y
// flotas, horas de la flota con cuota, pronóstico y exportaciones.
import { datos, num, ton, pct, esc, tablaPlegable, mes, MESES, t } from "../util.js";
import { FLOTA_EN } from "./especies.js";
import { colores, lineas, lineaMensual, barrasApiladas } from "../graficos.js";
import { bloqueSatelital } from "./satelital.js";
import { bloqueExportaciones } from "./exportaciones.js";

export const ingles = true;

export async function render(main) {
  const [l, series, pron] = await Promise.all([datos("merluza.json"), datos("series.json"), datos("pronostico.json").catch(() => null)]);
  const d = l.desembarques;
  const [aHasta, mHasta] = l.datos_hasta.split("-").map(Number);
  const actual = String(aHasta), previo = String(aHasta - 1);
  const suma = (v, hasta = 12) => (v ?? []).slice(0, hasta).reduce((s, x) => s + (x ?? 0), 0);
  const tActual = suma(d[actual], mHasta), tPrevio = suma(d[previo], mHasta);
  const recientes = Object.keys(d).filter((a) => Number(a) >= 2014 && Number(a) < aHasta && d[a].every((x) => x != null));
  const promedio = MESES.map((_, i) => recientes.reduce((s, a) => s + d[a][i], 0) / recientes.length);
  const completos = Object.keys(d).filter((a) => d[a].every((x) => x != null));
  const record = completos.reduce((m, a) => (suma(d[a]) > suma(d[m]) ? a : m), completos[0]);
  const pico = d[actual].slice(0, mHasta).reduce((m, x, i, v) => ((x ?? 0) > (v[m] ?? 0) ? i : m), 0);
  const e = l.esfuerzo;
  const horasAnio = (a) => (e ? e.fechas.reduce((s, f, i) => s + (f.startsWith(a) ? e.horas[i] ?? 0 : 0), 0) : null);
  const mesesE = e ? e.fechas.filter((f) => f.startsWith(actual)).length : 0;
  const hPrevMismos = e ? e.fechas.reduce((s, f, i) => s + (f.startsWith(previo) && Number(f.slice(5)) <= mesesE ? e.horas[i] ?? 0 : 0), 0) : null;
  const pr = pron?.series?.["especie-merluza-hubbsi"];

  main.innerHTML = `
  <p class="migas"><a href="#/especies/merluza-hubbsi">${t("Merluza hubbsi", "Argentine hake")}</a> › ${t("Temporada", "Season")}</p>
  <section class="portada"><h1>${t("Temporada de merluza hubbsi", "Argentine hake season")}</h1>
  <p class="bajada">${t(`Cómo viene la pesquería que más se desembarca: lo de cada mes frente a otros años, por stock y frente a la suma
  de las cuotas individuales, en qué puertos y con qué flotas, cuánto pesca en el mar la flota con cuota y cuánto se exporta.`, "How the most-landed fishery is doing: each month against other years, by stock and against the sum of individual quotas, ports and fleets, how much the quota fleet fishes at sea, and exports.")}</p></section>
  <div class="kpis">
    <div class="kpi"><span class="etq">${t(`Desembarcado en ${actual}, enero a ${mes(l.datos_hasta, true).split(" ")[0]}`, `Landed in ${actual}, January to ${mes(l.datos_hasta, true).split(" ")[0]}`)}</span><span class="val">${ton(tActual)}</span>
      <span class="det">${tPrevio ? `${pct((tActual / tPrevio - 1) * 100)} ${t(`frente a ${previo} en los mismos meses`, `vs. ${previo}, same months`)}` : ""}</span></div>
    <div class="kpi"><span class="etq">${t(`Mes más alto de ${actual}`, `Peak month of ${actual}`)}</span><span class="val" style="font-size:1.2rem">${mes(`${actual}-${String(pico + 1).padStart(2, "0")}`, true)}</span><span class="det">${ton(d[actual][pico])}</span></div>
    ${e ? `<div class="kpi"><span class="etq">${t(`Flota con cuota de merluza en el mar, ${actual}`, `Hake quota fleet at sea, ${actual}`)}</span><span class="val">${num(horasAnio(actual) / 1000, 0)} ${t("mil h", "k h")}</span><span class="det">${hPrevMismos ? `${pct((horasAnio(actual) / hPrevMismos - 1) * 100)} ${t(`frente a ${previo} en los mismos meses`, `vs. ${previo}, same months`)}` : t("de pesca aparente (AIS)", "of apparent fishing (AIS)")}</span></div>` : ""}
    <div class="kpi"><span class="etq">${t("Récord de la serie", "Series record")}</span><span class="val">${record}</span><span class="det">${ton(suma(d[record]))} ${t("en el año", "in the year")}</span></div>
  </div>
  <div class="rejilla r2">
    <section class="tarjeta"><h2>${t("La temporada, acumulada", "The season, cumulative")}</h2>
      <p class="nota">${t(`Toneladas desembarcadas acumuladas de enero a diciembre. Promedio de ${recientes[0]}-${recientes.at(-1)}. Se desembarca todo el año, con más volumen en la segunda mitad.`, `Cumulative tonnes landed from January to December. Average of ${recientes[0]}-${recientes.at(-1)}. It is landed all year, with more volume in the second half.`)}</p>
      <div class="grafico alto" id="g-acum" role="img" aria-label="${t("Curvas de desembarque acumulado por año", "Cumulative landings by year")}"></div><div id="t-acum"></div></section>
    <section class="tarjeta"><h2>${t("La flota en el mar", "The fleet at sea")}</h2>
      <p class="nota">${t("Horas de pesca aparente por mes de los buques con cuota individual (CITC) de merluza hubbsi. Esos buques también pescan otras especies.", "Apparent fishing hours per month of the vessels with Argentine hake individual quotas (ITQ). These vessels also fish other species.")} ${l.buques_con_pesca ? t(`${num(l.buques_con_pesca)} buques pescaron al menos 50 horas en ${l.anio_referencia}.`, `${num(l.buques_con_pesca)} vessels fished at least 50 hours in ${l.anio_referencia}.`) : ""}</p>
      <div class="grafico alto" id="g-esf" role="img" aria-label="${t("Horas de pesca de la flota con cuota de merluza por mes", "Monthly fishing hours of the hake quota fleet")}"></div><div id="t-esf"></div></section>
  </div>
  <div class="rejilla r2 seccion">
    <section class="tarjeta"><h2>${t("En qué puertos", "Which ports")}</h2><p class="nota">${t("Toneladas por año y puerto de desembarque (Subsecretaría, desde 2014).", "Tonnes by year and landing port (Undersecretariat of Fisheries, since 2014).")}${l.anios_desglose.at(-1) === aHasta ? t(` ${actual} es parcial.`, ` ${actual} is partial.`) : ""}</p>
      <div class="grafico alto" id="g-puertos" role="img" aria-label="${t("Desembarque por puerto y año", "Landings by port and year")}"></div></section>
    <section class="tarjeta"><h2>${t("Con qué flotas", "Which fleets")}</h2><p class="nota">${t("Toneladas por año y tipo de flota.", "Tonnes by year and fleet type.")}${t(" La flota de altura (fresqueros) y los arrastreros congeladores desembarcan casi todo.", " The offshore fresh-fish fleet and the freezer trawlers land almost all of it.")}</p>
      <div class="grafico alto" id="g-flotas" role="img" aria-label="${t("Desembarque por flota y año", "Landings by fleet and year")}"></div></section>
  </div>
  <div class="rejilla r2 seccion">
    <section class="tarjeta"><h2>${t("Por stock", "By stock")}</h2><p class="nota">${t("Toneladas por año y stock de merluza hubbsi (Subsecretaría). El stock Sur del 41° es casi todo lo que se desembarca.", "Tonnes by year and Argentine hake stock (Undersecretariat of Fisheries). The stock south of 41° S is almost everything landed.")}</p>
      <div class="grafico alto" id="g-stocks" role="img" aria-label="${t("Desembarque por stock y año", "Landings by stock and year")}"></div></section>
    <section class="tarjeta"><h2>${t(`Stock Sur frente a las cuotas individuales, ${l.cuota.anio}`, `Southern stock against individual quotas, ${l.cuota.anio}`)}</h2>
      <p class="nota">${t(`Desembarque acumulado del stock Sur del 41° en ${l.cuota.anio} y la suma de las CITC de los ${num(l.cuota.buques)} buques con cuota (${num(l.cuota.citc_t)} t, Disposición SSPyA 1/${l.cuota.anio}). <strong>Es una referencia, no un límite:</strong> la captura máxima permisible del stock incluye reservas que no son CITC (de administración, social y artesanal), así que el desembarque puede superar la suma de las CITC sin que eso sea un exceso.`, `Cumulative landings of the stock south of 41° S in ${l.cuota.anio} against the sum of the individual quotas of the ${num(l.cuota.buques)} quota vessels (${num(l.cuota.citc_t)} t, SSPyA Disposition 1/${l.cuota.anio}). <strong>It is a reference, not a limit:</strong> the total allowable catch of the stock includes reserves that are not individual quotas (administrative, social and artisanal), so landings can exceed the sum of quotas without that being an overrun.`)}</p>
      <div class="grafico alto" id="g-cuota" role="img" aria-label="${t("Desembarque acumulado del stock Sur frente a la suma de las CITC", "Cumulative southern stock landings against the sum of quotas")}"></div><p class="nota" id="n-cuota"></p></section>
  </div>
  <div id="b-sat"></div>
  ${pr ? `<section class="tarjeta seccion"><h2>${t("Lo que viene: pronóstico a 12 meses", "What comes next: 12-month forecast")}</h2>
    <p class="nota">${t(`Modelo ${esc(pr.nombre_modelo)}, con intervalo del 80 %.`, `${esc(pr.nombre_modelo)} model with an 80% interval.`)}${t(` Depende de las vedas y cierres de zonas que decide el Consejo Federal Pesquero, que el modelo no conoce. <a href="#/pronostico/especie-merluza-hubbsi">Cómo se evaluó</a>.`, ` It depends on closures decided by the Federal Fisheries Council, which the model does not know. <a href="#/pronostico/especie-merluza-hubbsi">How it was evaluated</a> (in Spanish).`)}</p>
    <div class="grafico alto" id="g-pron" role="img" aria-label="${t("Serie mensual con pronóstico", "Monthly series with forecast")}"></div></section>` : ""}
  <div id="b-expo"></div>
  ${l.flota_buques?.length ? `<section class="tarjeta seccion"><h2>${t(`Buques con cuota de merluza con más horas, ${l.anio_referencia}`, `Hake quota vessels with the most hours, ${l.anio_referencia}`)}</h2>
    <p class="nota">${t(`Por horas de pesca aparente en la ZEE. La cuota y la actividad de todos, por buque y titular, están en <a href="#/cuotas">Cuota y actividad</a>.`, `By apparent fishing hours in the EEZ. Quota and activity for all of them, by vessel and holder, are in <a href="#/cuotas">Quota and activity</a> (in Spanish).`)}</p><div id="t-flota"></div></section>` : ""}`;

  const c = colores();
  const acum = (v) => { let s = 0; return v.map((x) => (x == null ? null : (s += x))); };
  const curvas = [
    { nombre: actual, valores: acum(d[actual].map((x, i) => (i < mHasta ? x : null))), color: c.s1 },
    { nombre: previo, valores: acum(d[previo]), color: c.s2 },
    { nombre: t(`Promedio ${recientes[0]}-${recientes.at(-1)}`, `Average ${recientes[0]}-${recientes.at(-1)}`), valores: acum(promedio).map((x) => Math.round(x)), color: c.s3, punteada: true },
  ];
  if (record !== previo && record !== actual) curvas.push({ nombre: `${record} (${t("récord", "record")})`, valores: acum(d[record]), color: c.cat[3] });
  lineas(main.querySelector("#g-acum"), { x: MESES, series: curvas });
  main.querySelector("#t-acum").innerHTML = tablaPlegable([t("Mes", "Month"), ...curvas.map((s) => ({ t: s.nombre, num: true }))],
    MESES.map((m, i) => [m, ...curvas.map((s) => num(s.valores[i]))]));

  if (e) {
    const g = lineas(main.querySelector("#g-esf"), { x: e.fechas, series: [{ nombre: t("Flota con cuota de merluza", "Hake quota fleet"), valores: e.horas, color: c.s1 }],
      formatoX: (v) => (v.endsWith("-01") ? v.slice(0, 4) : ""), etiquetaX: (v) => mes(v, true), formato: (v) => (v >= 1000 ? `${num(v / 1000)} ${t("mil h", "k h")}` : `${num(v)} h`) });
    g.setOption({ legend: { show: false } });
    const anios = [...new Set(e.fechas.map((f) => f.slice(0, 4)))];
    main.querySelector("#t-esf").innerHTML = tablaPlegable([t("Año", "Year"), { t: t("Desembarque (t)", "Landings (t)"), num: true }, { t: t("Horas de la flota", "Fleet hours"), num: true }],
      anios.map((a) => [a, num(suma(d[a])), num(horasAnio(a))]));
  }

  const apilado = (el, dim) => {
    const anios = Object.keys(dim.anios);
    const col = (i, n) => (n === "Otros" ? c.eje : c.cat[i]);
    barrasApiladas(el, { categorias: anios.map((a) => (Number(a) === aHasta && mHasta < 12 ? `${a}*` : a)),
      series: dim.nombres.map((n, i) => ({ nombre: n === "Otros" ? t("Otros", "Other") : t(n, FLOTA_EN[n] ?? n), color: col(i, n), valores: anios.map((a) => dim.anios[a][n] ?? 0) })) });
  };
  apilado(main.querySelector("#g-puertos"), l.puertos);
  apilado(main.querySelector("#g-flotas"), l.flotas);

  apilado(main.querySelector("#g-stocks"), l.stocks);
  const sur = l.cuota.sur_acumulado;
  lineas(main.querySelector("#g-cuota"), { x: MESES, series: [
    { nombre: t(`Stock Sur, acumulado ${l.cuota.anio}`, `Southern stock, cumulative ${l.cuota.anio}`), valores: sur, color: c.s1 },
    { nombre: t("Suma de las CITC", "Sum of quotas"), valores: MESES.map(() => l.cuota.citc_t), color: c.eje, punteada: true }] });
  const ult = sur.reduce((k, v, i) => (v != null ? i : k), -1);
  if (ult >= 0) main.querySelector("#n-cuota").textContent = t(`Hasta ${MESES[ult]}: ${num(sur[ult])} t, el ${num((sur[ult] / l.cuota.citc_t) * 100, 0)} % de la suma de las CITC.`, `To ${MESES[ult]}: ${num(sur[ult])} t, ${num((sur[ult] / l.cuota.citc_t) * 100, 0)}% of the sum of quotas.`);
  await bloqueSatelital(main.querySelector("#b-sat"), "Merluza hubbsi");
  if (pr) lineaMensual(main.querySelector("#g-pron"), { fechas: series.fechas, series: [{ nombre: t("Merluza hubbsi", "Argentine hake"), valores: series.series.especie["Merluza hubbsi"] }], pronostico: pr.f, incompletos: series.incompletos, zoomDesde: "2022-01" });
  await bloqueExportaciones(main.querySelector("#b-expo"), "merluza-hubbsi");
  const be = main.querySelector("#b-expo p.nota");
  if (be) be.insertAdjacentHTML("beforeend", t(' También: <a href="#/exportaciones">precio y volumen</a>, año por año.', ' Also: <a href="#/exportaciones">price and volume</a>, year by year.'));
  if (l.flota_buques?.length) main.querySelector("#t-flota").innerHTML = `<div class="envoltura"><table><thead><tr><th>${t("Buque", "Vessel")}</th><th>${t("Titular", "Holder")}</th><th class="num">${t("Eslora (m)", "Length (m)")}</th><th class="num">${t("Horas", "Hours")}</th></tr></thead><tbody>${
    l.flota_buques.map((b) => `<tr><td><a href="#/buques/${encodeURIComponent(b.id)}">${esc(b.nombre)}</a></td><td>${esc(b.titular ?? "—")}</td><td class="num">${num(b.eslora, 1)}</td><td class="num">${num(b.horas)}</td></tr>`).join("")}</tbody></table></div>`;
  return t("Temporada de merluza hubbsi", "Hake season");
}
