import { datos, num, ton, esc, h, mes, tablaPlegable, descargarCSV } from "../util.js";
import { lineaMensual, liberar } from "../graficos.js";
import { SECCION } from "./comun.js";

const DIM = { total: "Total", puerto: "Puertos", especie: "Especies", flota: "Flotas" };
const MODELO = { ingenuo_estacional: "Ingenuo estacional", ets: "Suavizado exponencial (ETS)", sarima: "SARIMA" };

/** Pide el pronóstico a la API; si no responde a tiempo, la página sigue con el archivo publicado. */
async function enVivo(api, serie, ms = 12000) {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), ms);
  try {
    const r = await fetch(`${api}/forecast?serie=${encodeURIComponent(serie)}&h=12`, { signal: ctl.signal });
    if (!r.ok) return null;
    return await r.json();
  } catch { return null; } finally { clearTimeout(t); }
}

export async function render(main, { meta, params }) {
  const [pron, series] = await Promise.all([datos("pronostico.json"), datos("series.json")]);
  const claves = Object.keys(pron.series);
  let clave = claves.includes(params[0]) ? params[0] : "total-total";
  main.innerHTML = `
  <section class="portada"><h1>Pronóstico</h1>
  <p class="bajada">Doce meses hacia adelante para ${claves.length} series, cada una con el modelo que mejor anduvo en una evaluación honesta:
  pronósticos hechos solo con el pasado, mes a mes, y comparados con lo que después pasó.</p></section>
  <section class="tarjeta">
    <div class="filtros"><label>Serie<select id="sel">${Object.entries(DIM).map(([d, t]) => `<optgroup label="${t}">${claves.filter((k) => pron.series[k].dimension === d).map((k) => `<option value="${k}" ${k === clave ? "selected" : ""}>${esc(pron.series[k].valor)}</option>`).join("")}</optgroup>`).join("")}</select></label>
    <span class="nota" id="estado" role="status"></span></div>
    <h2 id="titulo"></h2>
    <div class="grafico alto" id="g" role="img" aria-label="Serie mensual con pronóstico e intervalo del 80 %"></div>
    <div id="tabla"></div>
    <p><button class="boton" type="button" id="csv">Descargar el pronóstico (CSV)</button></p>
  </section>
  <div class="rejilla r2 seccion">
    <section class="tarjeta" id="metricas"></section>
    <section class="tarjeta"><h2>Cómo se evalúa</h2>
      <p><strong>Origen móvil.</strong> Se simula el pasado: con los datos hasta cada mes se pronostican los 12 siguientes y se mide el error contra lo observado.</p>
      <p><strong>MASE.</strong> Error medio dividido por el error del pronóstico ingenuo estacional («igual que el mismo mes del año pasado»). Menos de 1: el modelo le gana al ingenuo.</p>
      <p><strong>Cobertura del 80 %.</strong> Proporción de meses en que el dato real cayó dentro del intervalo. Lo esperable es cerca de 0,80; si el intervalo del modelo cubría de menos se usa uno calibrado con los errores pasados.</p>
      <p class="nota">Modelos en el <a href="${meta.registro_modelos}">registro de Hugging Face</a>, versión ${esc(pron.version)}, entrenados con datos hasta ${esc(mes(pron.datos_hasta?.slice(0, 7), true))}.</p>
    </section>
  </div>
  <section class="tarjeta seccion"><h2>Usar la API</h2>
    <p>El mismo pronóstico, en JSON, para cualquier aplicación. El servicio gratuito se duerme si nadie lo usa: la primera consulta puede tardar cerca de un minuto.</p>
    <p class="cita">curl "${meta.api}/forecast?serie=<span id="api-serie"></span>&amp;h=12"</p>
    <p><a href="${meta.api}/docs">Documentación interactiva de la API</a></p>
  </section>`;
  const sel = main.querySelector("#sel");
  sel.addEventListener("change", () => { clave = sel.value; history.replaceState({ scroll: true }, "", `#/pronostico/${clave}`); pintar(); });
  let actual = null;
  async function pintar() {
    liberar();
    const s = pron.series[clave];
    actual = { fuente: "archivo", f: s.f, version: pron.version };
    dibujar(s);
    const estado = main.querySelector("#estado");
    estado.textContent = "Consultando la API en vivo…";
    const pedida = clave;
    const r = await enVivo(meta.api, clave);
    if (pedida !== clave) return;
    if (r?.pronostico) {
      actual = { fuente: "api", version: r.version, f: r.pronostico.map((x) => [x.fecha.slice(0, 7), x.pronostico, x.inf80, x.sup80]) };
      estado.innerHTML = `<span aria-hidden="true">●</span> En vivo desde la API · modelo ${esc(r.version)}`;
      liberar();
      dibujar(s);
    } else {
      estado.textContent = `La API no respondió a tiempo: se muestra el pronóstico publicado (modelo ${pron.version}).`;
    }
  }
  function dibujar(s) {
    const valores = series.series[s.dimension]?.[s.valor] ?? [];
    const seccion = SECCION[s.dimension];
    const cod = clave.replace(`${s.dimension}-`, "");
    main.querySelector("#titulo").innerHTML = s.dimension === "total" ? "Total del país" : `${DIM[s.dimension].slice(0, -1)}: <a href="#/${seccion}/${cod}">${esc(s.valor)}</a>`;
    main.querySelector("#api-serie").textContent = clave;
    lineaMensual(main.querySelector("#g"), { fechas: series.fechas, series: [{ nombre: "Observado", valores }], pronostico: actual.f, incompletos: series.incompletos, zoomDesde: "2021-01" });
    main.querySelector("#tabla").innerHTML = tablaPlegable(["Mes", { t: "Pronóstico (t)", num: true }, { t: "Mínimo 80 %", num: true }, { t: "Máximo 80 %", num: true }],
      actual.f.map(([f, p, lo, hi]) => [mes(f), num(p), num(lo), num(hi)]), "Ver el pronóstico en una tabla");
    const filas = Object.keys(MODELO).map((k) => [k, s.mase?.[k], s.cobertura80?.[k]]);
    const ing = s.mase?.ingenuo_estacional;
    main.querySelector("#metricas").innerHTML = `<h2>Qué tan bien anduvo</h2>
      <p>Modelo elegido: <strong>${esc(s.nombre_modelo)}</strong>. ${s.mejora ? `Le gana al ingenuo estacional (MASE ${num(s.mase[s.modelo], 2)} contra ${num(ing, 2)}).` : "No le gana al ingenuo estacional: tómelo como referencia, no como predicción fina."}
      ${s.intervalo === "calibrado" ? "El intervalo del 80 % está calibrado con los errores pasados." : ""}</p>
      <div class="envoltura"><table><thead><tr><th>Modelo</th><th class="num">MASE</th><th class="num">Cobertura 80 %</th></tr></thead><tbody>
      ${filas.map(([k, m, c]) => `<tr${k === s.modelo ? ' style="font-weight:600"' : ""}><td>${MODELO[k]}${k === s.modelo ? " (elegido)" : ""}</td><td class="num">${num(m, 2)}</td><td class="num">${c == null ? "—" : num(c, 2)}</td></tr>`).join("")}
      </tbody></table></div>
      <p class="nota">${num(s.evaluacion_intervalo?.n ?? 0)} pronósticos evaluados (36 orígenes × 12 horizontes).</p>`;
  }
  main.querySelector("#csv").addEventListener("click", () => {
    const s = pron.series[clave];
    descargarCSV(`mararg_pronostico_${clave}.csv`, actual.f.map(([f, p, lo, hi]) => ({ mes: f, serie: clave, dimension: s.dimension, valor: s.valor, modelo: s.nombre_modelo, version: actual.version, pronostico_t: p, inf80_t: lo, sup80_t: hi })));
  });
  pintar();
  return "Pronóstico";
}
