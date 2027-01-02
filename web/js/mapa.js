// Mapas Leaflet sin teselas ni rótulos: la tierra firme se dibuja con los contornos de Natural Earth (dominio
// público, web/datos/costa.json) y se colorea con el tema. Así ningún servidor externo decide qué nombres se ven.
import { registrarMapa } from "./app.js";
import { datos, t } from "./util.js";

export function oscuro() {
  const t = document.documentElement.dataset.theme;
  return t ? t === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
}

export function crearMapa(el, { centro = [-44, -61], zoom = 4, extra = "" } = {}) {
  const m = L.map(el, { scrollWheelZoom: false, preferCanvas: true, attributionControl: true, maxZoom: 10, minZoom: 3 })
    .setView(centro, zoom);
  m.attributionControl.setPrefix(false);
  m.attributionControl.addAttribution(`${t("Costa y límites", "Coast and borders")}: <a href="https://www.naturalearthdata.com">Natural Earth</a>${extra}`);
  m.createPane("fondo").style.zIndex = 200;
  const cs = getComputedStyle(document.documentElement);
  datos("costa.json").then((c) => {
    L.layerGroup(c.poligonos.map((p) => L.polygon(p.map(([lon, lat]) => [lat, lon]), {
      pane: "fondo", interactive: false, fillColor: cs.getPropertyValue("--tierra").trim(), fillOpacity: 1,
      color: cs.getPropertyValue("--tierra-borde").trim(), weight: 0.8,
    }))).addTo(m);
  }).catch(() => {});
  registrarMapa(m);
  // el mapa se crea dentro de una página recién pintada: recalcular su tamaño cuando ya tiene lugar
  requestAnimationFrame(() => m.invalidateSize());
  return m;
}
