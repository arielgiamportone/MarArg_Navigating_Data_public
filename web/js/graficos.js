// Gráficos con ECharts siguiendo las reglas de la guía de visualización:
// un solo eje Y, marcas finas (líneas de 2 px, barras con extremo redondeado de 4 px), grilla tenue,
// tooltip por defecto, colores por rol leídos de las variables CSS (claro u oscuro según el tema).
import { num, ton, mes, esc, t, MESES } from "./util.js";

const instancias = new Set();

export function colores() {
  const cs = getComputedStyle(document.documentElement);
  const v = (n) => cs.getPropertyValue(n).trim();
  return {
    texto: v("--texto"), texto2: v("--texto-2"), grilla: v("--grilla"), eje: v("--eje"), superficie: v("--superficie"),
    borde: v("--borde"), s1: v("--s1"), s2: v("--s2"), s3: v("--s3"), pos: v("--div-pos"), neg: v("--div-neg"),
    cat: [1, 2, 3, 4, 5, 6, 7, 8].map((i) => v(`--s${i}`)),
    seq: [v("--seq-100"), v("--seq-250"), v("--seq-400"), v("--seq-550"), v("--seq-700")],
  };
}

export function liberar() {
  for (const g of instancias) g.dispose();
  instancias.clear();
}

const observador = new ResizeObserver((entradas) => {
  for (const e of entradas) echarts.getInstanceByDom(e.target)?.resize();
});

function base(c) {
  return {
    animationDuration: 300,
    textStyle: { fontFamily: getComputedStyle(document.body).fontFamily, color: c.texto2 },
    grid: { left: 8, right: 16, top: 28, bottom: 8, containLabel: true },
    tooltip: {
      backgroundColor: c.superficie, borderColor: c.borde, textStyle: { color: c.texto, fontSize: 13 },
      extraCssText: "box-shadow:0 4px 12px rgba(0,0,0,.15);border-radius:8px;",
    },
  };
}

function eje(c, extra = {}) {
  return {
    axisLine: { lineStyle: { color: c.eje } }, axisTick: { show: false },
    axisLabel: { color: c.texto2, fontSize: 12 }, splitLine: { lineStyle: { color: c.grilla } }, ...extra,
  };
}

export function crear(el, opcion) {
  const g = echarts.init(el, null, { renderer: "canvas" });
  g.setOption(opcion);
  instancias.add(g);
  observador.observe(el);
  return g;
}

const ejeTon = (c) => eje(c, { type: "value", axisLabel: { color: c.texto2, formatter: (v) => ton(v, true) }, splitNumber: 4 });

/**
 * Serie mensual (y, opcional, pronóstico con banda del 80 %).
 * series: [{nombre, valores, color}] alineadas con fechas ("YYYY-MM").
 */
export function lineaMensual(el, { fechas, series, pronostico = null, incompletos = [], zoomDesde = null, nombrePronostico = t("Pronóstico", "Forecast") }) {
  const c = colores();
  const ejeX = [...fechas];
  if (pronostico) for (const f of pronostico) if (!ejeX.includes(f[0])) ejeX.push(f[0]);
  const idx = new Map(ejeX.map((f, i) => [f, i]));
  const opc = {
    ...base(c),
    legend: series.length > 1 || pronostico ? { top: 0, left: 0, textStyle: { color: c.texto2 }, itemWidth: 16, itemHeight: 3 } : undefined,
    grid: { left: 8, right: 16, top: series.length > 1 || pronostico ? 34 : 16, bottom: zoomDesde ? 48 : 8, containLabel: true },
    xAxis: eje(c, { type: "category", data: ejeX, boundaryGap: false, splitLine: { show: false }, axisLabel: { color: c.texto2, formatter: (v) => (v.endsWith("-01") ? v.slice(0, 4) : ""), interval: 0, hideOverlap: true } }),
    yAxis: ejeTon(c),
    tooltip: {
      ...base(c).tooltip, trigger: "axis", axisPointer: { type: "line", lineStyle: { color: c.eje } },
      formatter: (ps) => {
        const f = ps[0].axisValue;
        const filas = ps.filter((p) => p.seriesName !== "_banda" && p.value !== null && p.value !== undefined && p.value !== "-")
          .map((p) => {
            const v = Array.isArray(p.value) ? p.value[1] : p.value;
            return `${p.marker} ${esc(p.seriesName)}: <b>${ton(v)}</b>`;
          });
        if (pronostico) {
          const pr = pronostico.find((x) => x[0] === f);
          if (pr) filas.push(`<span class="nota">${t("Intervalo 80 %", "80% interval")}: ${ton(pr[2])} – ${ton(pr[3])}</span>`);
        }
        if (incompletos.includes(f)) filas.push(`<span class="nota">${t("Mes en curso: datos parciales, no se grafican", "Current month: partial data, not plotted")}</span>`);
        return `<b>${mes(f, true)}</b><br>${filas.join("<br>")}`;
      },
    },
    series: series.map((s) => ({
      // los meses parciales (el mes en curso) no se dibujan: parecerían una caída
      name: s.nombre, type: "line", data: [...s.valores.map((v, i) => (incompletos.includes(fechas[i]) ? null : v)), ...Array(ejeX.length - fechas.length).fill(null)],
      showSymbol: false, symbolSize: 8, lineStyle: { width: 2, color: s.color || c.s1 }, itemStyle: { color: s.color || c.s1 },
      connectNulls: false, emphasis: { focus: "series" },
    })),
  };
  if (pronostico) {
    const banda = Array(ejeX.length).fill(null), alto = Array(ejeX.length).fill(null), centro = Array(ejeX.length).fill(null);
    for (const [f, p, lo, hi] of pronostico) {
      const i = idx.get(f);
      banda[i] = lo;
      alto[i] = hi - lo;
      centro[i] = p;
    }
    // la línea del pronóstico arranca en el último dato observado completo para no dejar un salto
    const obs = opc.series[0].data;
    const prim = idx.get(pronostico[0][0]);
    if (prim > 0 && obs[prim - 1] != null) centro[prim - 1] = obs[prim - 1];
    opc.series.push(
      { name: "_banda", type: "line", data: banda, stack: "banda", lineStyle: { opacity: 0 }, showSymbol: false, silent: true, tooltip: { show: false } },
      { name: t("Intervalo 80 %", "80% interval"), type: "line", data: alto, stack: "banda", lineStyle: { opacity: 0 }, showSymbol: false, silent: true, areaStyle: { color: c.s2, opacity: 0.18 }, itemStyle: { color: c.s2 }, tooltip: { show: false } },
      { name: nombrePronostico, type: "line", data: centro, showSymbol: false, lineStyle: { width: 2, type: [6, 4], color: c.s2 }, itemStyle: { color: c.s2 } },
    );
    opc.legend.data = [...series.map((s) => s.nombre), nombrePronostico, t("Intervalo 80 %", "80% interval")];
  }
  if (zoomDesde) {
    const i = Math.max(0, ejeX.indexOf(zoomDesde));
    opc.dataZoom = [
      { type: "slider", startValue: i, endValue: ejeX.length - 1, height: 22, bottom: 6, borderColor: c.borde, textStyle: { color: c.texto2 }, labelFormatter: (_, v) => mes(v), brushSelect: false },
      { type: "inside", startValue: i, endValue: ejeX.length - 1, zoomOnMouseWheel: false, moveOnMouseMove: false, moveOnMouseWheel: false },
    ];
  }
  return crear(el, opc);
}

/** Barras anuales 1989-hoy con el hueco 2000-2009 marcado y los años parciales atenuados. */
export function barrasAnuales(el, { anios, valores, incompletos = [], hueco = [2000, 2009], textoHueco = t("Sin datos\npublicados\n2000-2009", "No data\npublished\n2000-2009"), color }) {
  const c = colores();
  const col = color || c.s1;
  const datos = anios.map((a, i) => ({
    value: valores[i],
    itemStyle: incompletos.includes(a) ? { color: col, opacity: 0.4, decal: { symbol: "rect", dashArrayX: [1, 0], dashArrayY: [3, 3], rotation: Math.PI / 4, color: "rgba(255,255,255,.5)" } } : undefined,
  }));
  const opc = {
    ...base(c),
    xAxis: eje(c, { type: "category", data: anios.map(String), splitLine: { show: false }, axisLabel: { color: c.texto2, interval: (i, v) => Number(v) % 5 === 0, hideOverlap: true } }),
    yAxis: ejeTon(c),
    tooltip: {
      ...base(c).tooltip, trigger: "axis", axisPointer: { type: "shadow" },
      formatter: (ps) => {
        const a = Number(ps[0].axisValue);
        if (hueco && a >= hueco[0] && a <= hueco[1]) return `<b>${a}</b><br>${textoHueco.replace(/\n/g, " ")}`;
        return `<b>${a}</b><br>${ton(ps[0].value)}${incompletos.includes(a) ? `<br><span class="nota">${t("Año incompleto", "Incomplete year")}</span>` : ""}`;
      },
    },
    series: [{
      type: "bar", data: datos, barMaxWidth: 22, barCategoryGap: "22%", itemStyle: { color: col, borderRadius: [4, 4, 0, 0] },
      markArea: hueco ? {
        silent: true, itemStyle: { color: c.grilla, opacity: 0.6 },
        label: { show: true, position: "inside", color: c.texto2, fontSize: 12, formatter: textoHueco },
        data: [[{ xAxis: String(hueco[0]) }, { xAxis: String(hueco[1]) }]],
      } : undefined,
    }],
  };
  return crear(el, opc);
}

/** Barras horizontales de ranking (un color: la identidad la da la etiqueta). */
export function barrasRanking(el, { items, color, formato = ton, alEnlace = null }) {
  const c = colores();
  const datos = [...items].reverse();
  el.style.height = `${Math.max(160, datos.length * 30 + 40)}px`;
  const g = crear(el, {
    ...base(c),
    grid: { left: 8, right: 70, top: 8, bottom: 8, containLabel: true },
    xAxis: eje(c, { type: "value", axisLabel: { show: false }, splitLine: { show: false }, axisLine: { show: false } }),
    yAxis: eje(c, { type: "category", data: datos.map((d) => d[0]), axisLine: { show: false }, axisLabel: { color: c.texto, fontSize: 12, width: Math.min(220, el.clientWidth * 0.42), overflow: "truncate" } }),
    tooltip: { ...base(c).tooltip, trigger: "item", formatter: (p) => `${esc(p.name)}<br><b>${formato(p.value)}</b>` },
    series: [{
      type: "bar", data: datos.map((d) => d[1]), barMaxWidth: 18, itemStyle: { color: color || c.s1, borderRadius: [0, 4, 4, 0] },
      label: { show: true, position: "right", color: c.texto2, fontSize: 12, formatter: (p) => formato(p.value) },
      cursor: alEnlace ? "pointer" : "default",
    }],
  });
  if (alEnlace) g.on("click", (p) => alEnlace(p.name));
  return g;
}

/** Perfil estacional: efecto de cada mes sobre el nivel típico (divergente azul↔rojo). */
export function perfilEstacional(el, perfil) {
  const c = colores();
  const meses = MESES;
  const efecto = perfil.map((v) => Math.round((Math.exp(v) - 1) * 1000) / 10);
  return crear(el, {
    ...base(c),
    grid: { left: 8, right: 8, top: 16, bottom: 8, containLabel: true },
    xAxis: eje(c, { type: "category", data: meses, splitLine: { show: false } }),
    yAxis: eje(c, { type: "value", axisLabel: { color: c.texto2, formatter: (v) => `${v > 0 ? "+" : ""}${num(v)}${t(" %", "%")}` }, splitNumber: 4 }),
    tooltip: { ...base(c).tooltip, trigger: "axis", axisPointer: { type: "shadow" }, formatter: (ps) => `<b>${ps[0].name}</b><br>${ps[0].value > 0 ? "+" : ""}${num(ps[0].value, 1)}${t(" % respecto de un mes típico", "% vs. a typical month")}` },
    series: [{
      type: "bar", barMaxWidth: 22,
      data: efecto.map((v) => ({ value: v, itemStyle: { color: v >= 0 ? c.pos : c.neg, borderRadius: v >= 0 ? [4, 4, 0, 0] : [0, 0, 4, 4] } })),
    }],
  });
}

/** Barras verticales simples (p. ej. horas por año). */
export function barrasSimples(el, { categorias, valores, color, formato = (v) => num(v), etiqueta = "" }) {
  const c = colores();
  return crear(el, {
    ...base(c),
    grid: { left: 8, right: 8, top: 16, bottom: 8, containLabel: true },
    xAxis: eje(c, { type: "category", data: categorias, splitLine: { show: false } }),
    yAxis: eje(c, { type: "value", splitNumber: 4, axisLabel: { color: c.texto2, formatter: (v) => num(v) } }),
    tooltip: { ...base(c).tooltip, trigger: "axis", axisPointer: { type: "shadow" }, formatter: (ps) => `<b>${ps[0].name}</b><br>${formato(ps[0].value)} ${etiqueta}` },
    series: [{ type: "bar", data: valores, barMaxWidth: 26, itemStyle: { color: color || c.s1, borderRadius: [4, 4, 0, 0] } }],
  });
}

/** Varias series sobre un eje de categorías (meses o años), una línea y un color por entidad, con leyenda. */
export function lineas(el, { x, series, formatoX = (v) => v, etiquetaX = (v) => v, nulosComoHueco = true, formato = null }) {
  const c = colores();
  return crear(el, {
    ...base(c),
    legend: { top: 0, left: 0, textStyle: { color: c.texto2 }, itemWidth: 16, itemHeight: 3 },
    grid: { left: 8, right: 16, top: 34, bottom: 8, containLabel: true },
    xAxis: eje(c, { type: "category", data: x, boundaryGap: false, splitLine: { show: false }, axisLabel: { color: c.texto2, formatter: formatoX, hideOverlap: true } }),
    yAxis: formato ? eje(c, { type: "value", splitNumber: 4, axisLabel: { color: c.texto2, formatter: (v) => formato(v) } }) : ejeTon(c),
    tooltip: {
      ...base(c).tooltip, trigger: "axis", axisPointer: { type: "line", lineStyle: { color: c.eje } },
      formatter: (ps) => `<b>${esc(etiquetaX(ps[0].axisValue))}</b><br>` + ps.filter((p) => p.value != null)
        .sort((a, b) => b.value - a.value).map((p) => `${p.marker} ${esc(p.seriesName)}: <b>${(formato || ton)(p.value)}</b>`).join("<br>"),
    },
    series: series.map((s) => ({ name: s.nombre, type: "line", data: s.valores, showSymbol: false, symbolSize: 8, connectNulls: !nulosComoHueco,
      lineStyle: { width: 2, color: s.color, type: s.punteada ? [6, 4] : "solid" }, itemStyle: { color: s.color }, emphasis: { focus: "series" } })),
  });
}

/** Barras apiladas por año (2 px de superficie entre segmentos), con leyenda. */
export function barrasApiladas(el, { categorias, series, formato = ton }) {
  const c = colores();
  return crear(el, {
    ...base(c),
    legend: { top: 0, left: 0, textStyle: { color: c.texto2 }, itemWidth: 12, itemHeight: 12 },
    grid: { left: 8, right: 16, top: 56, bottom: 8, containLabel: true },
    xAxis: eje(c, { type: "category", data: categorias, splitLine: { show: false } }),
    yAxis: eje(c, { type: "value", splitNumber: 4, axisLabel: { color: c.texto2, formatter: (v) => formato(v, true) } }),
    tooltip: {
      ...base(c).tooltip, trigger: "axis", axisPointer: { type: "shadow" },
      formatter: (ps) => `<b>${ps[0].axisValue}</b><br>` + ps.filter((p) => p.value).reverse()
        .map((p) => `${p.marker} ${esc(p.seriesName)}: <b>${formato(p.value)}</b>`).join("<br>"),
    },
    series: series.map((s, i) => ({ name: s.nombre, type: "bar", stack: "t", data: s.valores, barMaxWidth: 26,
      itemStyle: { color: s.color, borderColor: c.superficie, borderWidth: 1, borderRadius: i === series.length - 1 ? [4, 4, 0, 0] : 0 } })),
  });
}

/**
 * Dispersión con eje X logarítmico opcional, hasta 3 grupos (colores validados para todos los pares) y una recta de
 * referencia opcional (y = pendiente · x). puntos: {nombre, x, y, etiqueta}.
 */
export function dispersion(el, { grupos, etiquetaX, etiquetaY, formatoX = (v) => num(v), formatoY = (v) => num(v), logX = false, referencia = null, alClic = null, rotulos = false, escala = false }) {
  const c = colores();
  const series = grupos.map((g, i) => ({
    name: g.nombre, type: "scatter", symbolSize: 9, itemStyle: { color: [c.s1, c.s2, c.s3][i], borderColor: c.superficie, borderWidth: 1 },
    data: g.puntos.map((p) => ({ value: [p.x, p.y], nombre: p.etiqueta, id: p.id })), emphasis: { scale: 1.6 },
    label: rotulos ? { show: true, position: "right", color: c.texto2, fontSize: 12, formatter: (p) => p.data.nombre } : undefined,
  }));
  if (referencia) {
    const xs = grupos.flatMap((g) => g.puntos.map((p) => p.x)).filter((v) => v > 0);
    const [a, b] = [Math.min(...xs), Math.max(...xs)];
    // en escala logarítmica la recta y = k·x es una curva: se dibuja con muchos puntos, espaciados en log
    const n = 60, puntos = Array.from({ length: n + 1 }, (_, i) => (logX ? a * (b / a) ** (i / n) : a + (b - a) * (i / n)));
    series.push({ name: referencia.nombre, type: "line", data: puntos.map((x) => [x, x * referencia.pendiente]), smooth: false,
      showSymbol: false, silent: true, lineStyle: { color: c.eje, width: 1.5, type: [6, 4] }, itemStyle: { color: c.eje }, tooltip: { show: false } });
  }
  const g = crear(el, {
    ...base(c),
    legend: grupos.length > 1 || referencia ? { top: 0, left: 0, textStyle: { color: c.texto2 } } : undefined,
    grid: { left: 50, right: 48, top: 40, bottom: 28, containLabel: true },
    xAxis: eje(c, { type: logX ? "log" : "value", scale: escala, name: etiquetaX, nameLocation: "middle", nameGap: 28, nameTextStyle: { color: c.texto2 }, axisLabel: { color: c.texto2, formatter: (v) => formatoX(v) } }),
    yAxis: eje(c, { type: "value", scale: escala, name: etiquetaY, nameLocation: "middle", nameRotate: 90, nameGap: 66, nameTextStyle: { color: c.texto2 }, axisLabel: { color: c.texto2, formatter: (v) => formatoY(v) } }),
    tooltip: { ...base(c).tooltip, trigger: "item", formatter: (p) => `<b>${esc(p.data.nombre ?? "")}</b><br>${esc(etiquetaX)}: ${formatoX(p.value[0])}<br>${esc(etiquetaY)}: ${formatoY(p.value[1])}` },
    series,
  });
  if (alClic) g.on("click", (p) => p.data?.id && alClic(p.data.id));
  return g;
}
