#!/bin/sh
# Copia la app al árbol de Blood y la revisa, prueba o compila.
# Uso: BLOOD_DIR=/ruta/a/blood ./construir.sh [revisar|probar|compilar]
set -e
: "${BLOOD_DIR:?Indica dónde está Blood 0.0.20 con BLOOD_DIR}"
AQUI="$(cd "$(dirname "$0")" && pwd)"
if [ -d "$BLOOD_DIR/std-store" ]; then BLOOD_STD_STORE="$(cygpath -m "$BLOOD_DIR/std-store")"; export BLOOD_STD_STORE; fi
mkdir -p "$BLOOD_DIR/apps/taller/c"
cp "$AQUI"/app/*.blood "$BLOOD_DIR/apps/taller/"
cp "$AQUI"/app/c/* "$BLOOD_DIR/apps/taller/c/"
cd "$BLOOD_DIR"
case "$1" in
  revisar) ./blood.exe check --all-errors apps/taller/ ;;
  probar) ./blood.exe test apps/taller/ ;;
  compilar)
    ./blood.exe build --release taller.main -o "$(cygpath -m "$AQUI")/lyrk.exe"
    python "$(cygpath -m "$AQUI")/app/icono/acabado.py" "$(cygpath -m "$AQUI")/lyrk.exe" ;;
  *) echo "Uso: ./construir.sh [revisar|probar|compilar]" >&2; exit 2 ;;
esac
