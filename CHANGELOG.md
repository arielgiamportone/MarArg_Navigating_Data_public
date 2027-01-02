# Cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/); versiones según
[SemVer](https://semver.org/lang/es/). La versión del paquete (`pyproject.toml`), la de `CITATION.cff` y la de
`portal.yaml` se cambian juntas. La API tiene su propia versión (`api/main.py`), que sube de mayor solo si un
endpoint estable cambia de forma incompatible. Las actualizaciones mensuales de datos y modelos no cambian la
versión: se identifican por `datos_hasta` y el commit que devuelve `/health`.

## [Sin publicar]

### Añadido
- **Desembarques mensuales por especie, puerto y flota desde 2008** (antes, desde 2014; el total, desde 2010), de las
  tablas de cada año del informe impreso de la Subsecretaría 2008-2013: especie × mes, puerto × mes, flota × mes,
  especie × flota y puerto × flota, los mismos cruces que el sitio (especie × puerto no se usa: el informe cambia los
  puertos cada año). `informes.tablas_2008_2013` las lee del texto del PDF; cada fila suma su total, cada columna el de
  la tabla, y puertos, especies y flotas suman el mismo total mes a mes. Corrige de paso las erratas de maquetación del
  informe (celdas sin decimales o sin separador de miles, una celda de más en algunas filas de 2012). Las series, las
  fichas, las temporadas, Historia y el comparador muestran 2008-2013; el hueco de puertos y flotas queda en 2000-2007.
  Los pronósticos se siguen entrenando desde 2014 (el total, desde 2010) hasta evaluar si sumar 2008-2013 los mejora.
- **Desembarques 2000-2013 por especie y total 2000-2009**, del informe impreso de la Subsecretaría «Estadísticas de la
  pesca marina en la Argentina. Evolución de los desembarques 2008-2013» (Navarro, Rozycki y Monsalvo; MAGyP, 2014),
  que no está en datos abiertos: la serie anual total queda continua desde 1989 y las especies tienen 2000-2013 (en las
  fichas, en Historia y en el comparador anual). `informes.py` lee la tabla por especie del texto del PDF (guardado en
  `data/raw/sspya_informes`, reproducción no comercial con cita) y falla si las especies no suman el total que publica
  la tabla. Control independiente: las especies principales coinciden con lo que la Argentina informa a la FAO
  (FishStat, `scripts/fao_capturas.py`, CC BY 4.0) con menos de 4 % de diferencia (`tests/test_informes.py`). Por
  puerto y por flota sigue sin haber dato de 2000 a 2013, y ese hueco se muestra.

## [2.4.0] - 2027-01-02

Archivada en Zenodo: DOI [10.5281/zenodo.25898353](https://doi.org/10.5281/zenodo.25898353).

### Añadido
- **Versión en inglés** de la portada, las especies (lista y ficha), las exportaciones y las temporadas de calamar,
  langostino y merluza: botón EN/ES en la cabecera (se recuerda la elección), menú, pie, gráficos, tablas, mapas y
  bloques compartidos (estimación satelital, distribución GBIF, exportaciones) en los dos idiomas. Nombres de especie en
  inglés según la FAO, grupos y flotas traducidos, países de destino por su código ISO, números y meses con el formato
  de cada idioma. Las páginas que todavía no están traducidas lo dicen con un aviso. Sin cambios en los datos.
- **Dónde se la registró** (fichas de especie, 86 especies): celdas de 0,25° con al menos un registro de presencia
  en GBIF entre 30° y 60° S, sobre el mapa con la ZEE. Se muestra solo presencia, no cantidad, porque los registros se
  concentran donde hubo más muestreo; la ficha dice cuántos conjuntos de datos aportan y, si uno domina, qué parte
  (en merluza y centolla, el programa de observadores a bordo de Chubut). `scripts/distribucion_gbif.py` se corre a
  mano.
- **Canal RSS del resumen del mes** (`web/datos/resumen.xml`, enlazado desde la página Resumen y anunciado en la
  cabecera de la web): un ítem por mes con todos los puntos del resumen, generado con cada actualización; se puede
  seguir con un lector de RSS o recibir por correo con un servicio de RSS a correo, sin servidor propio.
- **Temporada de merluza hubbsi** (página propia, en el menú, la portada y la ficha): acumulado frente a otros años
  (récord: 1996), desembarque por stock, el acumulado del stock Sur del 41° frente a la suma de las CITC del año
  (como referencia: la CMP incluye reservas que no son CITC), puertos, flotas, horas de los buques con cuota en el mar,
  pronóstico, exportaciones y los buques con cuota con más horas.
- **Fotos de especies** (81 de 90 con nombre científico): de iNaturalist con licencias libres, cada una con autor,
  licencia y enlace a la original en la ficha y en la página Método; `scripts/fotos_especies.py` las baja y achica. En
  Especies, una galería de las 12 que más se desembarcan y miniaturas en la tabla; en cada ficha, la foto, los datos
  clave (puertos, flotas, cuota) y un **calendario de temporada** con los 12 meses sombreados por el perfil estacional.
  Las especies sin foto libre muestran una ilustración de su grupo.
- **Siluetas de buques y flotas**: cada ficha de buque muestra la silueta de su tipo (arrastrero, tangonero, potero,
  vieirista, palangrero o costero, según su arte AIS y sus cuotas) a escala de su eslora, con una regla en metros; cada
  flota, la suya. Son ilustrativas y la página lo dice: no hay fotos libres de los buques.
- **Menú por grupos y buscador**: el menú pasa de 12 enlaces sueltos a Pesquerías, Flota y Mercado (en el teléfono,
  abiertos como títulos), más Resumen del mes y Método; suma las páginas que solo tenían enlace desde otras (temporada
  de langostino, cuota y actividad). Buscador global (botón o tecla «/») de especies, buques (por nombre, matrícula,
  MMSI o titular), puertos, flotas y secciones.
- **Portada**: tarjetas de las tres grandes pesquerías (merluza hubbsi, langostino y calamar Illex) con foto, toneladas
  de 12 meses, variación, parte del total, calendario de temporada y enlace a su temporada o ficha.

## [2.3.0] - 2027-01-01

Archivada en Zenodo: DOI [10.5281/zenodo.25873703](https://doi.org/10.5281/zenodo.25873703).

### Añadido
- **Temporada de langostino** (página propia, enlazada desde la portada y la ficha): desembarques acumulados frente a
  otros años (récord: 2018), puertos y tipos de flota por año, horas de la flota langostinera en el mar, estimación
  satelital, pronóstico, exportaciones y buques con más horas.
- **Precio y volumen** (página Exportaciones): para langostino, calamar y merluza, el desembarque de cada año frente al
  precio medio de exportación y la variación anual del valor exportado separada en volumen y precio. Con 8 años no se
  ve que el precio baje cuando se desembarca más (correlación de rangos: langostino 0,19, calamar 0,45, merluza −0,19);
  en la mayoría de los años el volumen movió el valor más que el precio.
- **Resumen del mes** (página Resumen, con un aviso en la portada): lo que cambió en el último mes completo,
  generado solo con cada actualización. Desembarques y acumulado del año, especies y puertos que más cambiaron,
  temporada de calamar, estimación satelital frente al dato declarado, Milla 201, buques con cuota sin pesca,
  exportaciones y pronóstico del mes siguiente. Se guarda un resumen por mes en `web/datos/resumenes/`.
- **Exportaciones pesqueras** (`mararg comex`, página Exportaciones y bloque en las fichas de especie): la base de
  comercio exterior del INDEC (mes × NCM × país, USD FOB y kg) reducida a pescados y mariscos desde 2018, agrupada por
  especie. Valor, volumen, precio medio (USD por kg) y destinos. En los últimos 12 meses, USD 2.219 millones; el
  langostino es la mitad. El valor sin país por secreto estadístico se muestra como tal; la vieira queda casi toda en
  los códigos de resguardo y no aparece. Se actualiza en el flujo mensual.
- **Estimación satelital del mes** (ficha de calamar Illex y de langostino): los desembarques de cada mes estimados
  con las horas de pesca AIS de la flota que pesca la especie, evaluados mes a mes desde 2022 sin ver el dato. Error
  medio frente al ingenuo estacional: calamar −43 %, langostino −55 %; frente al SARIMA a un mes: −23 % y −51 %. Da una
  cifra del mes recién terminado antes del dato oficial y sirve de control cruzado. Solo se publica mientras le gane a
  los dos; la merluza hubbsi se evalúa igual y hoy queda descartada (no mejora al SARIMA). El intervalo del 80 % cubre
  entre el 70 % y el 77 % y la página lo dice. Las horas con dos o más meses de desfase no anticipan los desembarques:
  el pronóstico a 12 meses no cambia.
- **Cuota y actividad (merluza hubbsi)**: la CITC de cada buque para el año frente a sus horas de pesca aparente
  (AIS), y lo mismo por titular, con un índice de pesca proporcional a la cuota. En 2026, 26 buques con cuota no
  registran pesca (12,5 % de la cuota), 8 de ellos desde 2023 o antes. La página advierte que horas no son capturas
  y que la cuota es transferible.

### Corregido
- **Auditoría de la web** (`docs/auditoria-2027-01.md`, `scripts/auditar_web.js`): 20 páginas en escritorio claro,
  escritorio oscuro y teléfono, con axe-core. Corregidos el contraste del calendario de temporada, las superficies
  táctiles de los encabezados de tabla (21 → 32 px) y de las casillas, un desborde en la ficha de flota en el teléfono y
  el peso de la tabla de Especies (miniaturas de 4 KB en lugar de fotos de 60 KB). Queda sin violaciones de axe ni
  errores de consola.
- La portada mostraba en «año, enero a <mes>» también el mes en curso, todavía parcial (836,4 mil t en lugar de
  817,0 mil t de enero a noviembre de 2026). Ahora suma solo los meses completos.
- A principios de año la SSPyA todavía no publica las tablas del año nuevo (responde 404): la descarga las anota como
  «sin publicar» y sigue, en lugar de cortar toda la actualización mensual. Un 404 de un año ya cerrado sigue siendo
  un error.
- En los anexos de cuotas, el texto «SINIESTRADO-TRANSFERENCIA…» de la columna del titular pasa a una columna
  `estado`: no es una empresa y ya no cuenta en la concentración de la cuota por titular.
- **Temporada de calamar Illex**: desembarques acumulados de cada año frente al anterior, al promedio 2014-2025 y al
  récord (1997); horas de los poteros argentinos en la ZEE y de los poteros de todas las banderas en la Milla 201; mapa
  de poteros dentro y fuera de la ZEE; pronóstico a 12 meses y buques con más horas. La descarga de la Milla 201
  suma las horas por arte (por mes y en grilla) para separar a los poteros.
- **Milla 201**: la pesca de todas las banderas en la alta mar al este de la ZEE argentina (38,5°S-47,5°S, hasta
  50°O), con datos de Global Fishing Watch desde 2020: horas por bandera y mes, buques, artes y una grilla de 0,1°.
  En 2025, 666.736 horas de pesca aparente de 579 buques de 16 banderas; el 59 % de bandera china. Página nueva en la
  web, con el límite de la ZEE dibujado también en el mapa de esfuerzo. La franja se calcula una vez con
  `scripts/franja_milla201.py` (`referencia/milla201.geojson`); `mararg buques` la descarga y la procesa cada mes.

### Cambiado
- **Flota del langostino** en la estimación satelital: pasa de «arrastreros sin cuota de merluza» a «arrastreros sin
  ninguna cuota individual», porque la definición anterior incluía a los vieiristas (arrastreros con cuota de vieira).
  El error medio baja de 3.770 t a 3.651 t (−57 % frente al ingenuo), con la misma cobertura del intervalo.
- **Intervalo de la estimación satelital**: pasa a ser conformal adaptativo (cuantil corregido por tamaño de muestra y
  nivel que se ajusta mes a mes). La cobertura medida del intervalo del 80 % sube del 77 % al 83 % en calamar y del
  70 % al 81 % en langostino. Calibrarlo por temporada alta y baja se probó y no mejoró (en langostino bajaba al 63 %).
- **Mapas sin rótulos ni teselas externas**: la tierra firme y los límites se dibujan con Natural Earth (dominio
  público, `web/datos/costa.json`, generado con `scripts/fondo_mapas.py`), coloreados con el tema claro u oscuro.
  Ningún servidor externo decide qué nombres se muestran.

## [2.2.0] - 2026-12-31

Primera versión publicada como release de GitHub y archivada en Zenodo: DOI [10.5281/zenodo.25835598](https://doi.org/10.5281/zenodo.25835598).

### Cambiado
- **La web en GitHub Pages reemplaza a la app de Streamlit.** La web suma lo que solo tenía la app: comparar
  varias especies o flotas en un gráfico (por año desde 1989 o por mes desde 2014), la media móvil de 12 meses, las
  flotas de cada puerto año por año y la descarga de todas las series mensuales en un CSV. mararg.streamlit.app
  queda como una redirección a la web; el paquete ya no depende de Streamlit, Plotly ni pydeck.

### Añadido
- **Web propia** en GitHub Pages (`web/`): inicio, historia 1989-hoy, fichas de puertos, especies y flotas,
  catálogo de buques, mapa de esfuerzo pesquero, pronóstico (en vivo desde la API, con respaldo) y datos y método.
  Descargas en CSV, tabla de datos bajo cada gráfico, modo claro y oscuro, uso en el celular. `mararg web`
  regenera sus JSON; `web.yml` la publica y el workflow mensual la actualiza.
- **Desembarques 1989-1999** del MAGyP y serie anual 1989-hoy, con el hueco 2000-2009 explícito.
- **Catálogo de buques** (`mararg buques`): cuotas CITC 2026 por buque y titular (Disposición SSPyA 1/2026,
  controladas contra los totales de cada anexo) cruzadas con la actividad AIS de Global Fishing Watch en la ZEE
  (horas de pesca por buque y mes, grilla de 0,1° por arte). Necesita el secreto `GFW_API_KEY`.
- `portal.yaml`: manifiesto que leen el Portal de datos pesqueros y los demás proyectos (versión, estado,
  interfaces, relaciones). Una prueba comprueba que coincide con el código.
- Este registro de cambios.

### Corregido
- **El desglose por puerto, especie y flota de 2010-2019 venía cruzado entre filas** en el archivo del MAGyP
  (totales anuales correctos; p. ej. 45.000 t de langostino en 2017 frente a 243.000 t). Ahora sale de las tablas
  de la SSPyA desde 2014; de 2010-2013 solo se usa el total. 2019 queda completo, sin imputación. Las series de
  puertos, especies y flotas empiezan en 2014 y los modelos y la evaluación se recalcularon.

## [2.1.0] - 2026-12-13

### Añadido
- Metadatos para archivar cada release en Zenodo con DOI (`.zenodo.json`); `CITATION.cff` con las fuentes de
  datos como referencias; sección «Cómo citar».
- Catálogo común de especies (nombre científico y código Alfa-3 de la FAO), puertos y flotas, con
  equivalencias hacia Trawl Design Lab y CFP Audit Intelligence. Endpoint `/catalog` (API 1.2.0).

### Cambiado
- El intervalo del 80 % se calibra con el origen móvil y se elige por serie (cobertura medida, no supuesta).
- La API corre en Render (`mararg-api-dogx`) en lugar de un Space de Hugging Face.

## [2.0.0] - 2026-12-11

### Añadido
- Datos oficiales 2010-2026 reproducibles desde las fuentes, indicadores y pronóstico a 12 meses con
  validación temporal (MASE frente al ingenuo estacional).
- Circuito MLOps: actualización y reentreno mensual en GitHub Actions, registro de modelos en Hugging Face,
  API FastAPI y monitoreo del error frente a lo observado.
- App en Streamlit Community Cloud.

### Eliminado
- El proyecto académico original (2010-2019, cuadernos y modelos serializados) queda en el historial.

[Sin publicar]: https://github.com/arielgiamportone/MarArg_Navigating_Data_public/compare/v2.1.0...HEAD
[2.1.0]: https://github.com/arielgiamportone/MarArg_Navigating_Data_public/releases/tag/v2.1.0
[2.0.0]: https://github.com/arielgiamportone/MarArg_Navigating_Data_public/commit/020fed3
