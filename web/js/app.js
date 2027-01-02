// MarArg · web estática. Enrutador por hash (#/seccion/codigo): cada ficha tiene su enlace propio.
import { datos, mes, esc, idioma, t, aplicarIdioma } from "./util.js";
import { liberar } from "./graficos.js";
import * as inicio from "./paginas/inicio.js";
import * as historia from "./paginas/historia.js";
import * as puertos from "./paginas/puertos.js";
import * as especies from "./paginas/especies.js";
import * as flotas from "./paginas/flotas.js";
import * as buques from "./paginas/buques.js";
import * as esfuerzo from "./paginas/esfuerzo.js";
import * as milla201 from "./paginas/milla201.js";
import * as calamar from "./paginas/calamar.js";
import * as cuotas from "./paginas/cuotas.js";
import * as exportaciones from "./paginas/exportaciones.js";
import * as resumen from "./paginas/resumen.js";
import { iniciarBuscador } from "./buscador.js";
import * as langostino from "./paginas/langostino.js";
import * as merluza from "./paginas/merluza.js";
import * as pronostico from "./paginas/pronostico.js";
import * as metodo from "./paginas/datos.js";

const RUTAS = { "": inicio, historia, puertos, especies, flotas, buques, esfuerzo, milla201, calamar, cuotas, exportaciones, resumen, langostino, merluza, pronostico, datos: metodo };
const main = document.getElementById("contenido");
let mapas = [];

/** Las páginas registran sus mapas Leaflet para liberarlos al salir. */
export function registrarMapa(m) { mapas.push(m); }

async function ir() {
  const [ruta, ...resto] = location.hash.replace(/^#\/?/, "").split("?")[0].split("/");
  const pagina = RUTAS[ruta] ?? null;
  liberar();
  mapas.forEach((m) => m.remove());
  mapas = [];
  document.querySelectorAll("nav a").forEach((a) => {
    const r = a.getAttribute("href").replace(/^#\/?/, "");
    if (r === ruta) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  });
  document.querySelectorAll(".grupo-btn").forEach((b) => {
    b.classList.toggle("activo", !!b.nextElementSibling.querySelector('[aria-current="page"]'));
    b.setAttribute("aria-expanded", "false");
  });
  document.getElementById("navegacion").classList.remove("abierto");
  document.querySelector(".menu-boton").setAttribute("aria-expanded", "false");
  if (!pagina) {
    main.innerHTML = `<h1>${t("Página no encontrada", "Page not found")}</h1><p><a href="#/">${t("Volver al inicio", "Back to the home page")}</a></p>`;
    return;
  }
  main.innerHTML = `<p class="cargando" role="status">${t("Cargando…", "Loading…")}</p>`;
  try {
    const meta = await datos("meta.json");
    const titulo = await pagina.render(main, { meta, params: resto.map(decodeURIComponent) });
    if (idioma() === "en" && !pagina.ingles) {
      main.insertAdjacentHTML("afterbegin", `<div class="aviso info aviso-idioma" lang="en"><strong>In Spanish only, for now.</strong>This page has not been translated yet. The home page, species, exports and the hake, shrimp and squid seasons are available in English.</div>`);
    }
    document.title = titulo ? `${titulo} · MarArg` : t("MarArg · Pesca marítima argentina en datos", "MarArg · Argentina's marine fisheries in data");
  } catch (e) {
    console.error(e);
    main.innerHTML = `<h1>${t("No se pudo cargar esta sección", "This section could not be loaded")}</h1><p class="nota">${esc(e.message)}</p><p><a href="#/">${t("Volver al inicio", "Back to the home page")}</a></p>`;
  }
  if (!history.state?.scroll) window.scrollTo(0, 0);
  main.focus({ preventScroll: true });
}

// Tema: claro u oscuro elegido; se guarda y los gráficos se vuelven a pintar con sus colores.
const botonTema = document.querySelector(".tema-boton");
function temaActual() {
  const t = document.documentElement.dataset.theme;
  if (t) return t;
  return matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}
function rotularTema() {
  botonTema.setAttribute("aria-label", temaActual() === "dark" ? "Cambiar a modo claro" : "Cambiar a modo oscuro");
}
botonTema.addEventListener("click", () => {
  const nuevo = temaActual() === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = nuevo;
  localStorage.setItem("mararg-tema", nuevo);
  rotularTema();
  ir();
});
rotularTema();

const menu = document.querySelector(".menu-boton");
menu.addEventListener("click", () => {
  const nav = document.getElementById("navegacion");
  const abierto = nav.classList.toggle("abierto");
  menu.setAttribute("aria-expanded", String(abierto));
});

window.addEventListener("hashchange", ir);
function pie() {
  datos("meta.json").then((m) => {
    document.getElementById("pie-fechas").innerHTML =
      `${t("Datos hasta", "Data to")} ${mes(m.datos_hasta, true)} · ${t("actualizado el", "updated")} ${m.generado} · ${t("modelo", "model")} ${esc(m.modelo?.version ?? "—")} · ` +
      `<a href="${m.repositorio}">${t("código", "code")}</a> · <a href="${m.api}/docs">API</a>`;
  }).catch(() => {});
}
pie();
ir();

// Menú por grupos: cada botón abre su submenú; se cierra al elegir, con Escape o al hacer clic afuera.
document.querySelectorAll(".grupo-btn").forEach((b) => b.addEventListener("click", () => {
  const abierto = b.getAttribute("aria-expanded") === "true";
  document.querySelectorAll(".grupo-btn").forEach((o) => o.setAttribute("aria-expanded", "false"));
  b.setAttribute("aria-expanded", String(!abierto));
}));
document.addEventListener("click", (e) => {
  if (!e.target.closest(".grupo")) document.querySelectorAll(".grupo-btn").forEach((o) => o.setAttribute("aria-expanded", "false"));
});
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  const b = document.querySelector('.grupo-btn[aria-expanded="true"]');
  if (b) { b.setAttribute("aria-expanded", "false"); b.focus(); }
});
iniciarBuscador();

// Idioma: el botón alterna castellano e inglés, guarda la elección y vuelve a pintar la página actual.
function etiquetas() {
  const en = idioma() === "en";
  document.querySelectorAll("[data-en]").forEach((el) => {
    if (!el.dataset.es) el.dataset.es = el.textContent;
    el.textContent = en ? el.dataset.en : el.dataset.es;
  });
  const b = document.querySelector(".idioma-boton");
  b.textContent = en ? "ES" : "EN";
  b.setAttribute("aria-label", en ? "Leer en castellano" : "Read in English");
  document.querySelector(".buscar-boton").setAttribute("aria-label", t("Buscar especies, buques y puertos", "Search species, vessels and ports"));
  document.querySelector(".menu-boton").textContent = t("Menú", "Menu");
}
document.querySelector(".idioma-boton").addEventListener("click", () => {
  try { localStorage.setItem("mararg-idioma", idioma() === "en" ? "es" : "en"); } catch { /* sin almacenamiento */ }
  aplicarIdioma();
  etiquetas();
  pie();
  ir();
});
etiquetas();
