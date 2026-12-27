# LYRK para Unity

Lee los lienzos que guardas en LYRK y los actualiza solos. Nunca escribe en la carpeta de la app.

Un cambio llega en un segundo. Si el lienzo sigue cambiando, por ejemplo mientras escribes en una tarjeta, lo demás llega junto a los
7 segundos de que paras; **LYRK → Traer ahora** no espera. Mover tarjetas sin cambiar el orden de las opciones, o su color, no vuelve a importar nada.

## Usarlo en tu juego
1. En Unity: **Window → Package Manager → + → Install package from disk** y elige el `package.json` de esta carpeta.
2. Los lienzos de `Documentos/LYRK` aparecen en `Assets/LYRK`. Si solo tienes lienzos en `Documentos/Taller`, los toma de ahí. Para cambiar el origen, usa **LYRK → Elegir carpeta…**
   Unity solo actualiza `Assets/Taller` si ya contiene archivos `.taller` y `Assets/LYRK` no contiene ninguno. Si ambas carpetas tienen lienzos, solo actualiza `Assets/LYRK`. Las escenas que apuntan a los archivos de `Assets/Taller` dejan de recibir esos cambios.
3. Selecciona un lienzo, elige **LYRK → Probar lienzo en la escena** y dale Play.

## Cómo se lee el lienzo
Escribe cada regla en una línea aparte de una tarjeta de **diálogo o decisión**. En personajes y notas, los corchetes quedan como texto.

| En LYRK | En Unity |
|---|---|
| Cable de un personaje a un diálogo | Ese personaje habla (`quien`) |
| Cable de un diálogo a otro | Lo que sigue (`salidas[0]`) |
| Cables que salen de una decisión | Las opciones, de arriba abajo; el texto es el título de la tarjeta a la que llegan |
| `[oro = 10]` o `[oro - 5]` | Los `cambios` se aplican al llegar a la tarjeta |
| `[si oro >= 5]` | Solo se puede pasar por la tarjeta si se cumplen las `condiciones` |
| Hoja PNG de un personaje | `acciones` (espera, caminar…), ya cortadas en cuadros según su JSON |

En tu código: `lienzo.Inicio()` da la primera tarjeta y `lienzo.Buscar(id)` cualquiera. Guarda ids y no tarjetas: el id no cambia al editar o mover.

Si tu guion usa variables, crea un `Variables` por partida:

```csharp
var variables = new Variables();
variables.Entrar(tarjeta);                            // cada vez que la historia llega a una tarjeta
var salidas = lienzo.Abiertas(tarjeta, variables);    // las que se pueden tomar ahora
int oro = variables["oro"];                           // también puedes leerlas y cambiarlas
```

En una decisión, `salidas` son las opciones que se muestran. En un diálogo la historia sigue por la primera, y si no hay
ninguna, termina. `MostrarDialogo.cs` es un ejemplo completo.

## Traducir los textos
En LYRK, **Revisar → Textos para traducir** crea `<lienzo>.textos.csv` junto al lienzo. Escribe cada traducción en la columna `en`, o
agrega una columna por idioma. Al guardarla llega sola a Unity.

```csharp
Lienzo.Idioma = "en";                     // una de lienzo.Idiomas; vacío es el original
string dice = lienzo.Texto(tarjeta);      // o lienzo.Titulo(tarjeta)
```

Lo que falta por traducir sale en el original. El texto de las opciones de `Abiertas` ya viene en ese idioma; `tarjeta.titulo` y
`tarjeta.texto` siempre son el original. Si un texto cambió después de traducirlo, su `estado` dice `cambió` y se usa la traducción que
hay; borra ese estado cuando la revises. Para quitar las traducciones, borra la tabla también en Unity. El apóstrofo antes de `-`, `=`, `+` o `@` evita que Excel lo tome como fórmula; no sale en el juego.

## Archivos
- `lienzo.json`: `formato`, `tarjetas` (`id`, `kind`, `title`, `body`, `x`, `y`, `sheet`, `needs`, `sets`…), `cables` (`a`, `b`) y `siguiente`.
  Con reglas el formato es 3; sin ellas sigue siendo 2, que también leen las versiones anteriores de este paquete.
- `needs` y `sets`: listas de `v` (la variable), `op` y `n` (un número entero).
- `recursos/<imagen>.png`: solo se traen las de tarjetas que son personajes, con su JSON si lo tienen. Cada una es una sola hoja, sin más acciones en su carpeta.
- `personajes/<personaje>/<acción>.png` + `<acción>.json`: una fila de cuadros; `cuadro` es su tamaño y `ancla` los pies, medida desde abajo a la izquierda.
