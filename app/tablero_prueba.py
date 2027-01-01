"""Usa el tablero de tareas con la ventana real: lo abre con su tecla y lleva una tarea de pendiente a hecha
con sus botones, y otra arrastrándola.
También mide la memoria con 10,000 tareas: abrir y cerrar el tablero no debe costar.
Uso: python tablero_prueba.py lyrk.exe

Usa una carpeta de usuario temporal: no toca los lienzos de la cuenta."""
import ctypes, json, statistics, tempfile, time
from pathlib import Path
from textura_prueba import MB, Memoria, medir
from ventana_prueba import KEYDOWN, abrir, comprueba, espera, u

CLOSE, MOVE, DOWN, UP = 0x10, 0x200, 0x201, 0x202
EMPEZAR, TERMINAR = (275, 159), (583, 159)


def tocar(h, x, y):
    for m, b in ((MOVE, 0), (DOWN, 1), (UP, 0)):
        u.PostMessageW(h, m, b, y << 16 | x)
        time.sleep(0.1)


def arrastrar(h, desde, hasta):
    """Un botón presionado que se mueve en ocho pasos, como lo manda Windows."""
    (x0, y0), (x1, y1) = desde, hasta
    u.PostMessageW(h, MOVE, 0, y0 << 16 | x0)
    u.PostMessageW(h, DOWN, 1, y0 << 16 | x0)
    for n in range(1, 9):
        u.PostMessageW(h, MOVE, 1, (y0 + (y1 - y0) * n // 8) << 16 | (x0 + (x1 - x0) * n // 8))
        time.sleep(0.03)
    u.PostMessageW(h, UP, 0, y1 << 16 | x1)


def memoria(p):
    m, vistas = Memoria(cb=ctypes.sizeof(Memoria)), []
    time.sleep(2)
    for _ in range(20):
        if not medir(int(p._handle), ctypes.byref(m), m.cb):
            raise SystemExit("prueba: no se pudo medir la memoria")
        vistas.append(m.privada)
        time.sleep(0.05)
    return statistics.median(vistas) / MB


def tecla_t(h):
    u.PostMessageW(h, KEYDOWN, ord("T"), 0x140001)
    time.sleep(0.6)


def muchas(casa):
    lienzo = Path(casa, "Documents", "LYRK", "lienzo.json")
    lienzo.parent.mkdir(parents=True)
    lienzo.write_text(json.dumps(dict(formato=3, siguiente=501, cables=[], tarjetas=[
        dict(id=n + 1, shape=0, color=1, x=n % 25 * 300, y=n // 25 * 200, title=f"Tarjeta {n}", kind="nota", sheet="", needs=[], sets=[],
             body="\n".join(f"[{' /x'[k % 3]}] tarea {k} de la tarjeta {n}" for k in range(20))) for n in range(500)])), "utf-8")
    p, h = abrir(casa)
    try:
        antes = memoria(p)
        tecla_t(h)
        abierto = memoria(p)
        for _ in range(20):
            tecla_t(h)
        # Quedó abierto otra vez; una más lo cierra.
        tecla_t(h)
        cerrado = memoria(p)
        print(f"10,000 tareas: {antes:.2f} MB antes, {abierto:.2f} con el tablero, {cerrado:.2f} tras cerrarlo 11 veces", flush=True)
        comprueba(abierto - antes <= 8 and cerrado - antes <= 8, "el tablero cuesta hasta 8 MB y no se acumula")
        u.PostMessageW(h, CLOSE, 0, 0)
        comprueba(p.wait(20) == 0, "cierra bien")
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as casa:
        muchas(casa)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as casa:
        lienzo = Path(casa, "Documents", "LYRK", "lienzo.json")
        lienzo.parent.mkdir(parents=True)
        lienzo.write_text(json.dumps(dict(formato=3, siguiente=2, cables=[], tarjetas=[
            dict(id=1, shape=0, color=1, x=0, y=0, title="Puerta", body="[ ] dibujar\n[ ] animar", kind="nota", sheet="", needs=[], sets=[])])), "utf-8")
        texto = lambda: json.loads(lienzo.read_text("utf-8"))["tarjetas"][0]["body"]
        p, h = abrir(casa)
        try:
            u.PostMessageW(h, KEYDOWN, ord("T"), 0x140001)
            time.sleep(0.6)
            for boton, queda in ((EMPEZAR, "[/] dibujar\n[ ] animar"), (TERMINAR, "[x] dibujar\n[ ] animar")):
                tocar(h, *boton)
                espera(f"que se guarde {queda!r}", lambda: texto() == queda)
            comprueba(True, "la tarea pasa a en curso y a hecha, y queda guardada en su tarjeta")
            # «animar» quedó arriba en la primera columna.
            for desde, hasta, queda in (((100, 135), (420, 300), "[x] dibujar\n[/] animar"), ((420, 135), (100, 400), "[x] dibujar\n[ ] animar")):
                arrastrar(h, desde, hasta)
                espera(f"que al arrastrar se guarde {queda!r}", lambda: texto() == queda)
            comprueba(True, "arrastrar una tarea la pasa de columna y también queda guardada")
            u.PostMessageW(h, CLOSE, 0, 0)
            comprueba(p.wait(20) == 0, "cierra bien")
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
