#!/bin/sh
# Copia la app al árbol de Blood y la revisa, prueba o compila. La primera vez prepara Blood.
# Uso: ./construir.sh [revisar|probar|compilar|medir]   (BLOOD_DIR es opcional: usa otro Blood 0.0.24)
set -e
AQUI="$(cd "$(dirname "$0")" && pwd)"
case "$1" in revisar | probar | compilar | medir) ;; *) echo "Uso: ./construir.sh [revisar|probar|compilar|medir]" >&2; exit 2 ;; esac
if [ -z "$BLOOD_DIR" ]; then "$AQUI/preparar.sh"; BLOOD_DIR="$AQUI/blood"; rm -rf "$BLOOD_DIR/apps/taller" "$BLOOD_DIR/apps/versiones"; fi
BLOOD_DIR="$(cd "$BLOOD_DIR" && pwd)"
ruta() { if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s' "$1"; fi; }
BLOOD="$BLOOD_DIR/blood"; EXE=; if [ -x "$BLOOD.exe" ]; then BLOOD="$BLOOD.exe" EXE=.exe; fi
# Usa este compilador y no otro que haya instalado en la cuenta.
export BLOOD_TOOLCHAIN=local BLOOD_TOOLCHAIN_AUTO=0
if [ -d "$BLOOD_DIR/std-store" ]; then BLOOD_STD_STORE="$(ruta "$BLOOD_DIR/std-store")"; export BLOOD_STD_STORE; fi
mkdir -p "$BLOOD_DIR/apps/taller/c" "$BLOOD_DIR/apps/versiones"
cp "$AQUI"/app/*.blood "$BLOOD_DIR/apps/taller/"
cp "$AQUI"/app/c/* "$BLOOD_DIR/apps/taller/c/"
cp "$AQUI"/versiones/*.blood "$BLOOD_DIR/apps/versiones/"
cd "$BLOOD_DIR"
case "$1" in
  revisar) "$BLOOD" check --all-errors apps/versiones/ && "$BLOOD" check --all-errors apps/taller/ ;;
  probar) "$BLOOD" test apps/versiones/ && "$BLOOD" test apps/taller/ ;;
  medir)
    # Solo la entrada de un paquete puede usar el reloj y la consola, así que aquí la app arranca midiendo.
    printf '%s\n' 'namespace taller' '' 'fn main() -> u8 {' '    provide { std.sys.SystemStdio, std.sys.Clock.Live, std.sys.SystemFs } { return taller.medir.run() }' '}' > apps/taller/main.blood
    "$BLOOD" build --release --lto=full taller.main -o "$(ruta "$BLOOD_DIR")/medir$EXE"
    "$BLOOD_DIR/medir$EXE" ;;
  compilar)
    "$BLOOD" build --release --lto=full taller.main -o "$(ruta "$AQUI")/lyrk$EXE"
    [ -z "$EXE" ] || python "$(ruta "$AQUI")/app/icono/acabado.py" "$(ruta "$AQUI")/lyrk.exe" ;;
esac
