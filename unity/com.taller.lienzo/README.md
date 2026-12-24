# LYRK para Unity

Lee los lienzos que guardas en LYRK y los actualiza solos. Nunca escribe en la carpeta de la app.

## Usarlo en tu juego
1. En Unity: **Window → Package Manager → + → Install package from disk** y elige el `package.json` de esta carpeta.
2. Los lienzos de `Documentos/LYRK` aparecen en `Assets/LYRK` (o en `Assets/Taller`, si tu proyecto ya los tenía ahí). Para usar otra carpeta: **LYRK → Elegir carpeta…** Si solo tienes lienzos en `Documentos/Taller`, los toma de ahí.
3. Selecciona un lienzo, elige **LYRK → Probar lienzo en la escena** y dale Play.

## Cómo se lee el lienzo
| En LYRK | En Unity |
|---|---|
| Cable de un personaje a un diálogo | Ese personaje habla (`quien`) |
| Cable de un diálogo a otro | Lo que sigue (`salidas[0]`) |
| Cables que salen de una decisión | Las opciones, de arriba abajo; el texto es el título de la tarjeta a la que llegan |
| Hoja PNG de un personaje | `acciones` (espera, caminar…), ya cortadas en cuadros según su JSON |

En tu código: `lienzo.Inicio()` da la primera tarjeta y `lienzo.Buscar(id)` cualquiera. Guarda ids y no tarjetas: el id no cambia al editar o mover.

## Archivos
- `lienzo.json`: `formato`, `tarjetas` (`id`, `kind`, `title`, `body`, `x`, `y`, `sheet`…), `cables` (`a`, `b`) y `siguiente`.
- `personajes/<personaje>/<acción>.png` + `<acción>.json`: una fila de cuadros; `cuadro` es su tamaño y `ancla` los pies, medida desde abajo a la izquierda.
