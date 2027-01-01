# Auditoría de la web, enero de 2027

Se revisaron 20 páginas en tres modos: escritorio claro, escritorio oscuro y teléfono (390 px, táctil). En total fueron
60 revisiones, con `scripts/auditar_web.js`.

En cada una se midió:
- accesibilidad con axe-core 4 (WCAG 2.1 A y AA y buenas prácticas);
- errores de consola;
- desborde horizontal en el teléfono;
- superficies táctiles de menos de 24 px;
- peso y pedidos por página;
- que haya un único `h1`.

## Lo que se encontró y se corrigió

| Hallazgo | Dónde | Corrección |
|---|---|---|
| Contraste insuficiente (texto blanco sobre azul medio) | Calendario de temporada, 51 elementos en 2 páginas | El tono medio del calendario pasa a un azul más oscuro: contraste de 5,9 a 1 |
| Superficies táctiles de 21 px | Encabezados ordenables de todas las tablas | Altura mínima de 32 px |
| Casillas de 13 px | Filtros de Especies | 20 px; la etiqueta, de 40 px de alto, también es táctil |
| Desborde horizontal de 35 px | Ficha de flota en el teléfono | El encabezado pasa a una columna por debajo de 720 px |
| La tabla de Especies cargaba la foto completa (~60 KB) para una miniatura de 44 px | Especies y buscador | Miniaturas propias de 96 × 72 px (~4 KB): unos 400 KB menos en Especies |

## Lo que quedó bien

- **axe-core:** sin violaciones después de las correcciones.
- **Consola:** sin errores en ninguna página ni modo.
- **Títulos:** cada página tiene un único `h1`.
- **Teléfono:** sin desborde horizontal.

## Lo que se deja como está

- **ECharts:** la librería de gráficos pesa unos 330 KB comprimidos (1 MB sin comprimir). Se carga desde un CDN con SRI y el navegador la guarda en caché. Armar una versión propia recortada ahorraría peso, pero complica las actualizaciones.
- **`costa.json` (254 KB):** los polígonos de Natural Earth del fondo de los mapas, sin rótulos. Es el costo de no usar teselas de terceros.
