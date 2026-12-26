<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.png" />
  <img src="../assets/banner.png" alt="LYRK, escrito con cuatro tarjetas de historia unidas por un cable" width="960" />
</picture>

# LYRK

**Un lienzo de escritorio para planear los personajes, diálogos y decisiones de tu juego, y llevarlos a Unity.**

Escribe tu historia en tarjetas. Únelas con cables. Unity lee ese mismo archivo y lo mantiene al día.

![Estado: en desarrollo](https://img.shields.io/badge/estado-en%20desarrollo-ffd58a?style=flat-square&labelColor=171a36)
![Plataforma: Windows](https://img.shields.io/badge/plataforma-Windows-7fa8ff?style=flat-square&labelColor=171a36)
[![Escrito en Blood 0.0.20](https://img.shields.io/badge/escrito%20en-Blood%200.0.20-f08bb0?style=flat-square&labelColor=171a36)](https://github.com/anomalyco/blood)
![Unity 6000.3](https://img.shields.io/badge/Unity-6000.3-b592f5?style=flat-square&labelColor=171a36)

<sub>[English](../../README.md) · **Español**</sub>

<p>
  <a href="#qué-hace-hoy">Qué hace</a> ·
  <a href="#cómo-funciona">Cómo funciona</a> ·
  <a href="#vista-de-la-app">Vista de la app</a> ·
  <a href="#pruébalo">Pruébalo</a> ·
  <a href="#en-desarrollo">En desarrollo</a>
</p>

</div>

---

## Por qué LYRK

<img src="../assets/logo.png" alt="Logo de LYRK: una ventana con forma de L y un atardecer dentro" width="130" align="right" />

La historia de un juego empieza en notas, y luego alguien la copia a mano en el motor. Con cada cambio hay que copiarla otra vez.

En LYRK la dibujas una sola vez. El lienzo se guarda en un JSON legible, y un paquete de Unity lo convierte en diálogos, opciones y animaciones.

## Qué hace hoy

- **Tarjetas.** Notas, personajes, diálogos y decisiones, con colores, duplicar, deshacer y rehacer.
- **Cables.** Arrastra desde el punto azul de una tarjeta para crear la siguiente.
- **Guardado automático.** Tu lienzo es un JSON legible, con una copia por si se daña.
- **Personajes en pixel art.** Crea hojas de sprites con Antigravity, con tu propia sesión y tu propia cuota. LYRK no lee ni guarda esa sesión.
- **Paquete de Unity.** Cada lienzo se vuelve un recurso con sus diálogos, sus opciones y sus animaciones ya cortadas.

La ventana, las carpetas y el menú de Unity todavía dicen «Taller», su nombre anterior.

## Cómo funciona

```mermaid
flowchart LR
  A["Lienzo de LYRK"] --> B["lienzo.json + sprites"]
  B --> C["Paquete de Unity"]
  C --> D["Tu juego"]
  A --> E["Antigravity"]
  E --> F["Limpieza: fondo, píxeles y paleta"]
  F --> B
```

LYRK solo pasa datos. Nunca escribe en tu proyecto de Unity ni ejecuta tu juego.

| Carpeta | Contenido |
|---|---|
| `app/` | La ventana, el modelo de datos y el guardado |
| `personajes/` | Crea la hoja de sprites y la limpia como pixel art |
| `unity/com.taller.lienzo/` | El paquete de Unity, con su [guía](../../unity/com.taller.lienzo/README.md) |
| `parches/` | Cambios que Blood 0.0.20 necesita en Windows |

## Vista de la app

<div align="center">
  <img src="../assets/ui-preview.png" alt="Lienzo de LYRK con un personaje, diálogos, una decisión, notas y un modelo 3D" width="960" />
  <br />
  <sub>Captura real de la versión en desarrollo, con una historia de ejemplo. El código de <code>main</code> tiene menos funciones.</sub>
</div>

## Pruébalo

Todavía no hay instalador: se compila en Windows. Necesitas:

- [Blood 0.0.20](https://github.com/anomalyco/blood/releases/tag/v0.0.20) junto con su código fuente
- LLVM
- Python con Pillow y NumPy
- Git Bash

```sh
git clone https://github.com/cyuxSz/LYRK && cd LYRK
export BLOOD_DIR=/ruta/a/blood
git -C "$BLOOD_DIR" apply "$PWD/parches/blood-0.0.20-windows.patch"   # una sola vez
./construir.sh probar     # corre las pruebas
./construir.sh compilar   # crea lyrk.exe
```

| Tecla | Qué hace |
|---|---|
| `N` | Tarjeta nueva |
| `Enter` / `Supr` | Edita o borra la tarjeta seleccionada |
| `Ctrl+D` | Duplica |
| `Ctrl+Z` / `Ctrl+Y` | Deshace y rehace |
| `Ctrl+0` | Encuadra todo el lienzo |

## En desarrollo

Estas funciones ya están escritas y en revisión en los [pull requests abiertos](https://github.com/cyuxSz/LYRK/pulls). Todavía no están en `main`.

- Tres temas: constelación, jardín solar y esquema
- Recorrer la historia dentro de la app y encontrar caminos rotos
- Variables y condiciones, como «solo si tienes la llave»
- Historial de versiones, y variantes para probar otro rumbo
- Sprites que se mueven, modelos 3D y documentos en las tarjetas
- Buscador en todo el lienzo

<div align="center">
  <img src="../assets/ui-play.png" alt="Recorrer la historia dentro de LYRK" width="470" />
  <img src="../assets/ui-garden.png" alt="El tema jardín solar" width="470" />
  <br />
  <sub>Recorrer la historia y el tema jardín solar. Capturas reales de la versión en desarrollo.</sub>
</div>

Para probar esa versión usa Git Bash en Windows, con Git, `curl`, Clang (LLVM), las herramientas de C++ de Visual Studio y Python con Pillow y NumPy. El script descarga Blood por ti.

```sh
git fetch origin pull/33/head && git switch --detach FETCH_HEAD
./construir.sh compilar   # crea lyrk.exe
```

**Falta:** probar el paquete dentro del editor de Unity, y que funcione en Linux y macOS.

## Créditos y licencia

El código de terceros y sus licencias están en [AVISOS.md](../../AVISOS.md). LYRK todavía no tiene licencia propia.
