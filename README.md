# Lyrk

Lienzo para planear juegos: personajes, diálogos y decisiones en tarjetas unidas por cables, que Unity lee y actualiza
solo. Es una app de escritorio ligera escrita en [Blood](https://github.com/anomalyco/blood) 0.0.21. Está en desarrollo
y por ahora solo funciona en Windows.

## Qué hace hoy

- **Tarjetas** de nota, personaje, diálogo y decisión, con colores, copiar, deshacer y rehacer.
- **Cuatro temas:** constelación, jardín solar, ciudad de neón y esquema. Cambian el fondo, los colores y el dibujo de los
  cables, y no modifican el archivo del lienzo.
- **Letra propia:** Unbounded en los títulos y Nunito Sans en el resto. También trae Inter, Poppins, Montserrat, Literata y
  JetBrains Mono, sin instalar nada.
- **Cables:** arrastra desde el punto del borde de una tarjeta para crear la siguiente.
- **Guardado automático** en un JSON legible dentro de `Documentos/LYRK`, con copia por si el archivo se daña. Los lienzos
  de `Documentos/Taller`, el nombre anterior, se siguen abriendo desde ahí.
- **Personajes en pixel art:** crea sus hojas de sprites con Antigravity, usando tu propia sesión y tu propia cuota.
  Lyrk no lee ni guarda esa sesión.
- **Unity:** un paquete convierte cada lienzo en un recurso con diálogos, opciones y animaciones ya cortadas.

## Cómo funciona

```
app (lienzo) ──▶ lienzo.json + personajes/*.png ──▶ paquete de Unity ──▶ tu juego
     └──▶ personajes/generar.py ──▶ Antigravity ──▶ limpiar.py (fondo, píxeles y paleta)
```

| Carpeta | Contenido |
|---|---|
| `app/` | La ventana, el modelo de datos y el guardado. `app/c/` tiene lo que Blood aún no ofrece en Windows |
| `fuentes/` | Las letras de la app. Debe ir junto a `lyrk.exe` |
| `personajes/` | Genera la hoja y la convierte en pixel art con transparencia |
| `unity/com.taller.lienzo/` | Paquete para Unity 6000.3. Su [guía](unity/com.taller.lienzo/README.md) explica cómo usarlo |
| `parches/` | Cambios que Blood 0.0.21 necesita para la ventana en Windows |

El lienzo solo pasa datos: nunca escribe en tu proyecto de Unity ni ejecuta el juego.

## Compilar

Necesitas Blood 0.0.21 con su código fuente, LLVM y Python con Pillow y NumPy.

```sh
export BLOOD_DIR=/ruta/a/blood
git -C "$BLOOD_DIR" apply "$PWD/parches/blood-0.0.21-windows.patch"   # una sola vez
./construir.sh revisar    # revisa el código
./construir.sh probar     # pruebas
./construir.sh compilar   # crea lyrk.exe
```

## Falta

- Probar el paquete dentro del editor de Unity.
- Linux y macOS.

El código de terceros y sus licencias están en [AVISOS.md](AVISOS.md).
