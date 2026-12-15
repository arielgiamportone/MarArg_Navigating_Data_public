// Mapas Leaflet con teselas de OpenStreetMap; en modo oscuro se invierten con un filtro CSS (solo el fondo).
import { registrarMapa } from "./app.js";

export function oscuro() {
  const t = document.documentElement.dataset.theme;
  return t ? t === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
}

export function crearMapa(el, { centro = [-44, -61], zoom = 4, extra = "" } = {}) {
  const m = L.map(el, { scrollWheelZoom: false, preferCanvas: true, attributionControl: true }).setView(centro, zoom);
  el.classList.toggle("mapa-oscuro", oscuro());
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 10,
    attribution: `&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>${extra}`,
  }).addTo(m);
  registrarMapa(m);
  // el mapa se crea dentro de una página recién pintada: recalcular su tamaño cuando ya tiene lugar
  requestAnimationFrame(() => m.invalidateSize());
  return m;
}
