# Memoria del proyecto (sistema anti-compactación)

Las sesiones de Claude se compactan: el resumen pierde detalle. Este directorio es la **memoria durable** del
proyecto. Lo que no está aquí (o en el código, el CHANGELOG o un issue) se da por perdido.

| Archivo | Qué guarda | Cómo se edita |
|---|---|---|
| [`ESTADO.md`](ESTADO.md) | Foto actual: estado, frentes abiertos, pendientes, IDs y URL | Se **reescribe** para que diga siempre la verdad de hoy (fecha arriba) |
| [`bitacora/AAAA-MM.md`](bitacora/) | Qué se hizo, día a día, con commits, PR e issues | **Solo se añade**; nunca se borra ni se reescribe una entrada pasada. Un archivo por mes |
| [`decisiones.md`](decisiones.md) | Decisiones de Ariel con fecha, motivo y alcance | **Solo se añade**. Si una decisión cambia, se añade otra que cita la anterior |

## Protocolo

1. **Al arrancar una sesión o tras una compactación:** leer el estado y la última entrada de la bitácora del mes. Si
   el resumen de la compactación los contradice, mandan los archivos.
2. **Al cerrar cada bloque de trabajo** (PR fusionado, release, decisión, frente que cambia): una entrada en la
   bitácora y el estado al día, en el mismo PR o commit que el trabajo.
3. **Cada decisión de Ariel** va a `decisiones.md` con su fecha.
4. **Datos para volver a consultar** (IDs, URL, versiones, cifras verificadas) se escriben aquí o en el documento del
   tema, nunca solo en el chat. Nada de secretos.

La memoria del perfil profesional (web, CV, perfiles externos) está en el repo `cv-perfil-profesional`,
`docs/memoria/`.

Formato de una entrada de bitácora:

```
## AAAA-MM-DD · Título corto
- Qué se hizo (commit `abc1234`, PR #n, issue #n).
- Qué quedó pendiente / a quién le toca.
```
