import { esc, num, mes, datos, descargarCSV, tablaPlegable } from "../util.js";

const ARCHIVOS = [
  ["series.json", "Series mensuales 2008-hoy: total, puertos, especies y flotas"],
  ["anual.json", "Toneladas por año desde 1989 (puertos y flotas sin 2000-2007)"],
  ["puertos.json", "Fichas de puertos: indicadores, especies, flotas, concentración"],
  ["especies.json", "Catálogo de especies: nombre científico, código FAO, indicadores, cuota"],
  ["flotas.json", "Fichas de flotas"],
  ["buques.json", "Catálogo de buques: cuotas CITC 2026 e identidad y horas AIS"],
  ["buques_esfuerzo.json", "Horas de pesca aparente por buque y mes"],
  ["milla201.json", "Milla 201: horas por bandera y mes, buques y grilla en la alta mar junto a la ZEE"],
  ["distribucion/indice.json", "Dónde se registró cada especie (GBIF): índice; cada especie tiene distribucion/<código>.json con sus celdas de 0,25°, la cita y los conjuntos de datos"],
  ["fotos_especies.json", "Fotos de especies: archivo, autor, licencia y enlace a la foto original en iNaturalist"],
  ["resumen.json", "Resumen del último mes completo; resumenes/AAAA-MM.json guarda uno por mes"],
  ["resumen.xml", "Canal RSS con los resúmenes mensuales, para lectores de RSS o servicios de RSS a correo"],
  ["exportaciones.json", "Exportaciones pesqueras (INDEC): valor, toneladas, USD por kg y destinos por especie, desde 2018"],
  ["satelital.json", "Estimación satelital del mes: desembarque estimado con las horas de pesca AIS, evaluación y especies descartadas"],
  ["cuotas.json", "Cuota y actividad: CITC de merluza hubbsi por buque y titular frente a las horas de pesca del año"],
  ["merluza.json", "Temporada de merluza hubbsi: desembarques por año, mes y stock, puertos y flotas, horas de la flota con cuota y el stock Sur frente a la suma de las CITC"],
  ["langostino.json", "Temporada de langostino: desembarques por año y mes, puertos y flotas por año, horas de la flota langostinera y sus buques"],
  ["calamar.json", "Temporada de calamar Illex: desembarques mensuales por año, horas de poteros dentro y fuera de la ZEE, grilla y buques"],
  ["zee_contorno.json", "Contorno de la ZEE argentina (MarineRegions) y de la franja Milla 201"],
  ["costa.json", "Costa y límites de países para el fondo de los mapas (Natural Earth, dominio público)"],
  ["pronostico.json", "Pronóstico vigente y su evaluación"],
  ["meta.json", "Fechas, fuentes, licencias, versión del modelo y códigos"],
];

export async function render(main, { meta }) {
  const repo = meta.repositorio;
  const raw = repo.replace("github.com", "raw.githubusercontent.com") + "/main";
  const obs = meta.buques.cuotas.observaciones ?? [];
  const anio = new Date().getFullYear();
  main.innerHTML = `
  <section class="portada"><h1>Datos y método</h1>
  <p class="bajada">De dónde sale cada número, con qué licencia, cómo se procesa y cómo descargarlo o consultarlo por API.</p></section>
  <div class="kpis">
    <div class="kpi"><span class="etq">Datos de desembarques hasta</span><span class="val" style="font-size:1.2rem">${esc(mes(meta.datos_hasta, true))}</span><span class="det">último mes completo publicado</span></div>
    <div class="kpi"><span class="etq">Web actualizada el</span><span class="val" style="font-size:1.2rem">${esc(meta.generado)}</span><span class="det">se regenera cada mes</span></div>
    <div class="kpi"><span class="etq">Modelo de pronóstico</span><span class="val" style="font-size:1.2rem">${esc(meta.modelo?.version ?? "—")}</span><span class="det"><a href="${meta.registro_modelos}">registro de modelos</a></span></div>
  </div>
  <section class="tarjeta"><h2>Fuentes y licencias</h2>
  <div class="envoltura"><table><thead><tr><th>Fuente</th><th>Licencia</th></tr></thead><tbody>
  ${meta.fuentes.map((f) => `<tr><td><a href="${f.url}">${esc(f.nombre)}</a></td><td>${esc(f.licencia)}</td></tr>`).join("")}
  </tbody></table></div>
  <p class="nota">Los datos de Global Fishing Watch tienen licencia CC BY-NC 4.0: pueden reutilizarse con atribución y sin fines comerciales.
  El código de MarArg tiene licencia MIT. El fondo de los mapas usa los contornos de Natural Earth (dominio público), sin rótulos. En el catálogo de buques solo se muestran los titulares que figuran en la norma oficial de cuotas.</p></section>

  <div class="rejilla r2 seccion">
  <section class="tarjeta"><h2>Descargas</h2>
    <p><button class="boton" type="button" id="csv-todo">Descargar todas las series mensuales (CSV)</button>
    <span class="nota">Formato largo: mes, dimensión, serie, toneladas y si el mes está completo.</span></p>
    <p>Los archivos que usa esta web, en JSON:</p>
    <ul>${ARCHIVOS.map(([a, d]) => `<li><a href="datos/${a}" download>${a}</a> · ${d}</li>`).join("")}
    ${(meta.grillas ?? []).map((a) => `<li><a href="datos/esfuerzo_${a}.json" download>esfuerzo_${a}.json</a> · grilla de horas de pesca ${a}, celdas de 0,1°</li>`).join("")}</ul>
    <p>Las tablas procesadas, en Parquet, en el repositorio: <a href="${repo}/tree/main/data/processed">data/processed</a>
    (por ejemplo <a href="${raw}/data/processed/mensual.parquet">mensual.parquet</a>,
    <a href="${raw}/data/processed/buques.parquet">buques.parquet</a>,
    <a href="${raw}/data/processed/cuotas_citc.parquet">cuotas_citc.parquet</a>). Cada ficha y listado tiene además su botón de descarga en CSV.</p>
  </section>
  <section class="tarjeta"><h2>API</h2>
    <p>Pronósticos y catálogo común de códigos en <a href="${meta.api}/docs">${esc(meta.api)}</a>:</p>
    <ul><li><code>/forecast?serie=puerto-mar-del-plata&amp;h=12</code></li><li><code>/series</code>: las series disponibles</li>
    <li><code>/catalog?tabla=especies</code>: especies con nombre científico y código FAO</li><li><code>/model-card</code>: evaluación de cada modelo</li></ul>
    <p class="nota">Servicio gratuito: si estuvo un rato sin uso, la primera respuesta tarda cerca de un minuto.</p>
  </section>
  </div>

  <section class="tarjeta seccion"><h2>Cómo se arma</h2>
  <ol>
    <li><strong>Descarga.</strong> Cada mes, GitHub Actions baja los archivos oficiales y guarda su huella (SHA-256), tamaño y fecha.</li>
    <li><strong>Armonización.</strong> Nombres de puertos, flotas, especies y stocks se normalizan a un catálogo común con códigos estables, nombre científico y código Alfa-3 de la FAO. La integración continua reconstruye todo desde los archivos originales y falla si el resultado cambia.</li>
    <li><strong>Serie histórica.</strong> 1989-1999 viene del Ministerio (datos.gob.ar); desde 2014, de las tablas del sitio de la Subsecretaría, que no publica años anteriores. Para 2000-2013 se usa el informe impreso de la Subsecretaría «Estadísticas de la pesca marina en la Argentina. Evolución de los desembarques 2008-2013» (Navarro, Rozycki y Monsalvo; MAGyP, 2014), leído del texto del PDF: su tabla por especie 2000-2013 y, para 2008-2013, las tablas de cada año por especie, puerto y flota y por mes (como las del sitio, salvo especie × puerto, que cambia de puertos cada año y no se usa). Cada fila y cada columna suman los totales que publica el propio informe, puertos, especies y flotas suman el mismo total mes a mes, y las especies principales coinciden con lo que la Argentina informa a la FAO (FishStat) con menos de 4 % de diferencia. Por puerto y por flota no hay desglose de 2000 a 2007: ese hueco se muestra, no se rellena. Los pronósticos se siguen entrenando desde 2014 (el total, desde 2010). El mes en curso se marca como parcial.</li>
    <li><strong>Buques.</strong> Las cuotas por buque se leen de los anexos de la ${esc(meta.buques.cuotas.norma)} y se controlan contra los totales de cada anexo. La actividad sale de la API de Global Fishing Watch (pesca aparente de buques de bandera argentina en la ZEE). El cruce es ${esc(meta.buques.cruce)}</li>
    <li><strong>Precio y volumen.</strong> Para langostino, calamar y merluza, por año completo: toneladas desembarcadas (Subsecretaría) frente a kilos, dólares y precio medio exportados (INDEC). La variación del valor se separa en volumen y precio de forma multiplicativa, (1 + valor) = (1 + volumen) × (1 + precio), y se informa la correlación de rangos entre desembarque y precio con su valor p. Con pocos años describe; no prueba causalidad.</li>
    <li><strong>Exportaciones.</strong> Base usuario de comercio exterior del INDEC (exportaciones por mes, NCM a 8 dígitos y país de destino), reducida al capítulo 03, 1504, 1604-1605 y 2301.20. Los productos se agrupan por especie según la descripción NCM, sin los de agua dulce. Desde 2018, porque antes el calamar y la vieira tenían otros códigos. El valor de las celdas con secreto estadístico figura sin país; el que el INDEC agrupa en códigos de resguardo por sección no se puede atribuir a una especie.</li>
    <li><strong>Estimación satelital del mes.</strong> Regresión de log(1 + toneladas) sobre log(1 + horas de pesca AIS) de la flota de cada especie en el mismo mes, con un efecto por mes, ajustada desde 2020. Se evalúa con origen móvil desde 2022 (cada mes se estima solo con lo anterior) frente al mismo mes del año anterior y a un SARIMA a un mes, y se publica solo para las especies en las que les gana a los dos; hoy, calamar Illex (poteros) y langostino (arrastreros sin cuota individual: quedan fuera los de merluza y los vieiristas). El intervalo del 80 % es conformal adaptativo: usa los errores fuera de muestra de los últimos 24 meses con corrección por tamaño de muestra y ajusta su nivel mes a mes según si el dato anterior quedó dentro o fuera (Gibbs y Candès, 2021); su cobertura medida se informa. Separar por temporada alta y baja se probó y no mejoró. Solo se usan meses de AIS cerrados al menos 5 días antes de la descarga.</li>
    <li><strong>Milla 201.</strong> La franja de alta mar al este del límite de la ZEE (contorno de MarineRegions) entre 38,5°S y 47,5°S, hasta 50°O, se calcula una vez y se le pide a Global Fishing Watch la pesca aparente de todas las banderas, por bandera y mes, por buque y en celdas de 0,1°.</li>
    <li><strong>Pronóstico.</strong> Ingenuo estacional, ETS y SARIMA, evaluados con origen móvil y MASE; se elige el mejor por serie y el intervalo del 80 % se calibra si cubría de menos. Los modelos se publican versionados en Hugging Face y se sirven con una API.</li>
  </ol></section>

  <section class="tarjeta seccion"><h2>Inconsistencias encontradas en las fuentes</h2>
  <ul><li><strong>Desembarques 2010-2019 del Ministerio (datos.gob.ar).</strong> Los totales anuales son correctos: coinciden con la Subsecretaría en 2014-2018 con menos de 0,02 % de diferencia. Pero las toneladas están cruzadas entre filas: el archivo da 45.000 t de langostino en 2017 (la Subsecretaría, 243.000 t), 102.000 t en General Lavalle en 2015 o 41.000 t de mero en 2018. Por eso el desglose por especie, puerto y flota se toma de la Subsecretaría desde 2014 y de 2010-2013 solo se usa el total. El archivo de 2019 además corta a mitad de noviembre; la Subsecretaría trae el año completo.</li>
  ${obs.map((o) => `<li><strong>${esc(o.especie)} (anexo ${o.anexo}).</strong> Las toneladas por buque suman ${num(o.suma_filas_t)} t y el total del anexo dice ${num(o.total_declarado_t)} t; los porcentajes sí cierran (${num(o.citc_total_pct, 4)} %). ${esc(o.nota)}</li>`).join("")}</ul></section>

  <section class="tarjeta seccion" id="creditos-fotos"><h2>Fotos de especies</h2>
  <p>Las fotos de las fichas de especie son de <a href="https://www.inaturalist.org">iNaturalist</a>, tomadas por sus autores y publicadas con licencias libres (CC0, dominio público, CC BY, CC BY-SA, CC BY-NC y CC BY-NC-SA; MarArg no es comercial). Se descartan las que no permiten reutilizarlas o modificarlas. Cada ficha muestra el autor, la licencia y el enlace a la foto original; la lista completa está abajo. Las especies sin foto libre muestran una ilustración de su grupo. Wikimedia Commons se probó primero, pero no acepta consultas automáticas desde servidores compartidos.</p>
  <div id="t-fotos"></div></section>
  <section class="tarjeta seccion"><h2>Cómo citar</h2>
  <p class="cita">Giamportone, A. L. (${anio}). MarArg: plataforma de datos de la pesca marítima argentina, 1989-2026 (v2.4.0; datos y modelo ${esc(meta.modelo?.version ?? "")}) [Software]. Zenodo. https://doi.org/10.5281/zenodo.25898353
Fuentes: Ministerio de Agricultura, Ganadería y Pesca (CC BY 4.0); Subsecretaría de Pesca y Acuicultura (tablas e informe «Evolución de los desembarques 2008-2013»); ${esc(meta.buques.cuotas.norma)}; Global Fishing Watch (CC BY-NC 4.0); INDEC (comercio exterior de bienes); GBIF.org (registros de presencia); iNaturalist (fotos).</p>
  <p class="nota">También en formato <a href="${repo}/blob/main/CITATION.cff">CITATION.cff</a>. Proyecto de Ariel Giamportone, investigador y líder del proyecto, en el marco de Pesqueros en IA.</p></section>`;
  const fotos = await datos("fotos_especies.json").catch(() => ({}));
  const nombres = Object.fromEntries((await datos("especies.json").catch(() => [])).map((e) => [e.codigo, e.nombre]));
  main.querySelector("#t-fotos").innerHTML = tablaPlegable(["Especie", "Taxón", "Autor", "Licencia"],
    Object.entries(fotos).map(([c, f]) => [`<a href="#/especies/${c}">${esc(nombres[c] ?? c)}</a>`, `<i>${esc(f.taxon)}</i>`, `<a href="${f.fuente}" target="_blank" rel="noopener">${esc(f.autor)}</a>`, `<a href="${f.licencia_url}" target="_blank" rel="noopener license">${esc(f.licencia)}</a>`]),
    `Ver los créditos de las ${Object.keys(fotos).length} fotos`);
  main.querySelector("#csv-todo").addEventListener("click", async () => {
    const s = await datos("series.json");
    const filas = [];
    for (const [dim, vals] of Object.entries(s.series)) {
      for (const [valor, v] of Object.entries(vals)) {
        v.forEach((t, i) => { if (t != null) filas.push({ mes: s.fechas[i], dimension: dim, serie: valor, toneladas: t, completo: !s.incompletos.includes(s.fechas[i]) }); });
      }
    }
    descargarCSV(`mararg_series_mensuales_${meta.datos_hasta}.csv`, filas);
  });
  return "Datos y método";
}
