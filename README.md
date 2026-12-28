# Lyrk

Lienzo para planear juegos: personajes, diálogos y decisiones en tarjetas unidas por cables, que Unity lee y actualiza
solo. Es una app de escritorio ligera escrita en [Blood](https://github.com/anomalyco/blood) 0.0.24. Está en desarrollo
y por ahora solo funciona en Windows.

## Qué hace hoy

- **Tarjetas** de nota, personaje, diálogo y decisión, con colores, copiar, deshacer y rehacer.
- **Tres temas:** constelación, jardín solar y esquema. Cambian el fondo, los colores y el dibujo de los
  cables, y no modifican el archivo del lienzo. Los avisos usan también sus colores y su letra.
- **Letra propia:** Unbounded en los títulos y Nunito Sans en el resto. También trae Inter, Poppins, Montserrat, Literata y
  JetBrains Mono, sin instalar nada.
- **Cables:** arrastra desde el punto del borde de una tarjeta para crear la siguiente. Los que regresan rodean sus tarjetas.
- **Al abrir** se ve todo el lienzo o, si es tan grande que no se leería, donde empieza la historia. Las tarjetas nuevas buscan un lugar libre a la
  vista, y los botones de abajo dicen su nombre y su tecla al pasar el ratón.
- **Revisar el guion:** cuenta inicios y finales, y lista los caminos rotos: decisiones sin opciones, diálogos sueltos,
  vueltas sin salida o salidas que Unity no usaría. También las tarjetas cuyo archivo ya no está. Al tocar uno, el lienzo va a su tarjeta.
- **Traducir:** «Revisar» → «Textos para traducir» crea una tabla CSV con lo que ve quien juega, para abrirla en Excel. Al volver a
  crearla conserva las traducciones y señala lo que falta o cambió. Unity la lee.
- **Tareas:** en una nota o un personaje, un renglón que empieza con `[ ]` es un pendiente y con `[x]` ya está hecho. «Revisar» muestra
  cuántas van y las que faltan: al tocar la casilla se marca, y al tocar el texto el lienzo va a su tarjeta.
- **Tablero:** las tareas de todo el lienzo en tres columnas: pendiente, en curso y hecho. Tecla T, o «Revisar» → «Tablero». Lo que
  está en curso se escribe `[/]`. Para cambiar una de columna, arrástrala o usa sus botones; tocarla lleva a su tarjeta.
- **Variables:** en un diálogo o una decisión escribe reglas entre corchetes, una por renglón. `[oro = 10]`, `[oro + 5]` y
  `[oro - 5]` cambian una variable al llegar a la tarjeta. `[si oro >= 5]`, `[si llave]` y `[si no llave]` ponen una
  condición para pasar por ella: en una decisión esconden la opción, y en un diálogo eligen la salida. Son números enteros
  y empiezan en 0. La revisión avisa si una condición puede dejar la historia sin salida o si,
  probando todos los caminos, nunca se cumple. En una nota o un personaje, los corchetes son texto normal.
  «Revisar» → «Variables» dice en cuántas tarjetas cambia y se pide cada una, te lleva por ellas y le cambia el nombre en todas a la vez.
- **Guion para leer:** «Revisar» → «Guion para leer» crea `<lienzo>.guion.md` con la historia en orden, enlaces entre sus caminos,
  las palabras de cada personaje y las variables. Sirve para imprimirla o mandarla a quien no tiene la app. Se vuelve a crear completo.
- **Recorrer el guion:** muestra la historia como la verá quien juegue, con quién habla y qué se puede elegir. Empieza en la
  tarjeta seleccionada o en el inicio, y el lienzo sigue el camino. Tecla R; Enter o los números para avanzar.
- **Guardado automático** en un JSON legible dentro de `Documentos/LYRK`, con copia por si el archivo se daña. Los lienzos
  de `Documentos/Taller`, el nombre anterior, se siguen abriendo desde ahí. Lo que escribes en una tarjeta llega al disco cada cinco
  segundos, aunque no la hayas cerrado. Si otro programa cambia el lienzo mientras lo tienes abierto, lo suyo queda como una variante;
  si la carpeta ya no está, se crea otra vez; y si al cerrar no se puede guardar, queda una copia en `Documentos/LYRK`.
- **Historial:** el botón de la barra lista las versiones guardadas con su fecha y lo que cambió («3 tarjetas nuevas, 1 cable
  borrado»). Se guardan solas al empezar a cambiar un lienzo, cada diez minutos de trabajo y al cerrarlo; también puedes guardar una
  con nombre. Al tocar una dice qué cambió desde entonces y deja volver a ella: antes guarda cómo estaba y se puede deshacer.
  Quedan en `.historial/`, junto al lienzo, hasta 64 MB y 100 versiones. Al pasarse se borran las más viejas, nunca una con nombre.
  No guarda las imágenes de los personajes.
- **Variantes:** en el mismo botón, crea una copia con nombre para probar otro rumbo. Cada variante y el lienzo principal avanzan
  por separado, con su propio historial, y se cambia de una a otra con un toque. Quedan en `.variantes/`; Unity sigue viendo solo
  el principal. «Unir» agrega al lienzo abierto lo que otra tiene y ahí falta, sin cambiar ni quitar nada: si una tarjeta dice otra
  cosa en las dos, quedan ambas, y Ctrl+Z lo deshace. «Borrar» la quita de la lista y se puede traer de vuelta con su historial
  mientras la app siga abierta, con un número si ya hay otra que se llama igual; sus archivos quedan en
  `.variantes/<lienzo>/.borradas/`.
- **Imágenes y sprites:** una tarjeta puede llevar una PNG o una hoja de sprites, que se mueve en el lienzo. Si la editas en otro
  programa, la tarjeta se actualiza sola en un segundo. Al elegir una de otra carpeta se copia a `recursos/`; «Ver archivo» muestra
  la que hay que editar.
- **Aseprite:** puedes elegir o soltar un `.aseprite` o `.ase` para animar su primera etiqueta o, si no tiene, todos sus cuadros,
  con sus capas, grupos, mezclas y mapas de tiles.
  Para personajes, Unity solo recibe hojas PNG. El botón «Aseprite» abre la imagen de la tarjeta y al guardarla se actualiza. Encuentra el de su
  instalador y el de Steam; si lo tienes en otra carpeta, pregunta una vez dónde está. Aseprite no viene con Lyrk.
- **Modelos 3D:** un `.glb` gira dentro de su tarjeta con el color base y las texturas PNG o JPEG incluidas en el archivo.
  Si falta una textura o supera los límites, se ve el color liso. No muestra animaciones ni abre mallas comprimidas.
  Entre imágenes y modelos caben 240 cuadros a la vez, unos seis modelos; los demás se ven quietos hasta que
  haya lugar.
- **Documentos:** una tarjeta puede llevar un archivo `.md` o `.txt`; muestra el principio y se actualiza igual que las imágenes.
  Entiende UTF-8, UTF-16 con marca y Windows-1252, y nunca cambia el archivo.
- **Soltar archivos:** arrastra PNG, ASE, ASEPRITE, GLB, MD o TXT desde el explorador. En un lugar vacío, cada uno crea su tarjeta; uno solo sobre una
  tarjeta queda en ella. Se copian igual que al elegirlos, hasta 40 a la vez, y Ctrl+Z quita las tarjetas.
- **Buscar:** Ctrl+F o la lupa. Busca en nombres, textos y documentos, sin importar mayúsculas ni acentos, y te lleva a la tarjeta.
- **Personajes en pixel art:** crea sus hojas de sprites con Antigravity, usando tu propia sesión y tu propia cuota.
  Lyrk no lee ni guarda esa sesión. Si cierras la app mientras crea uno, antes pregunta si quieres esperarlo. Si pides otra caminata, la que había se queda igual y la nueva es `caminar2`, también en Unity.
- **Unity:** un paquete convierte cada lienzo en un recurso con diálogos, opciones y animaciones ya cortadas.

## Cómo funciona

```
app (lienzo) ──▶ lienzo.json + sus imágenes ──▶ paquete de Unity ──▶ tu juego
     └──▶ personajes/generar.py ──▶ Antigravity ──▶ limpiar.py (fondo, píxeles y paleta)
```

| Carpeta | Contenido |
|---|---|
| `app/` | La ventana, el modelo de datos y el guardado. `app/c/` tiene lo que Blood aún no ofrece en Windows |
| `versiones/` | Guarda versiones de cualquier archivo. No sabe de lienzos, así que otra app puede copiar la carpeta tal cual |
| `fuentes/` | Las letras de la app. Debe ir junto a `lyrk.exe` |
| `personajes/` | Genera la hoja y la convierte en pixel art con transparencia |
| `unity/com.taller.lienzo/` | Paquete para Unity 6000.3. Su [guía](unity/com.taller.lienzo/README.md) explica cómo usarlo |
| `parches/` | Cambios que Blood 0.0.24 necesita para la ventana en Windows |

El lienzo solo pasa datos: nunca escribe en tu proyecto de Unity ni ejecuta el juego.

## Compilar

Necesitas Git, `curl` y Clang (LLVM). En Windows usa Git Bash y ten también las herramientas de C++ de Visual Studio y
Python con Pillow y NumPy.

```sh
./construir.sh revisar    # revisa el código
./construir.sh probar     # pruebas
./construir.sh compilar   # crea lyrk.exe
./construir.sh medir      # cuánto tarda con 5,000 tarjetas, sin ventana
```

La primera vez, `preparar.sh` descarga Blood 0.0.24 a `blood/`, comprueba que sea exactamente la versión esperada y le
aplica los parches. Pesa unos 120 MB. Para usar otro Blood 0.0.24 ya preparado, indica su carpeta en `BLOOD_DIR`.

En Linux se puede revisar, probar y compilar, pero faltan partes de la ventana y crear personajes.

## Falta

- Probar el paquete dentro del editor de Unity.
- La ventana completa en Linux, y macOS.

El código de terceros y sus licencias están en [AVISOS.md](AVISOS.md).
