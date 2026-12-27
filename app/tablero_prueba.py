"""Usa el tablero de tareas con la ventana real: lo abre con su tecla y lleva una tarea de pendiente a hecha.
Uso: python tablero_prueba.py lyrk.exe

Usa una carpeta de usuario temporal: no toca los lienzos de la cuenta."""
import json, tempfile, time
from pathlib import Path
from ventana_prueba import KEYDOWN, abrir, comprueba, espera, u

CLOSE, MOVE, DOWN, UP = 0x10, 0x200, 0x201, 0x202
EMPEZAR, TERMINAR = (275, 159), (583, 159)


def tocar(h, x, y):
    for m, b in ((MOVE, 0), (DOWN, 1), (UP, 0)):
        u.PostMessageW(h, m, b, y << 16 | x)
        time.sleep(0.1)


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
        u.PostMessageW(h, CLOSE, 0, 0)
        comprueba(p.wait(20) == 0, "cierra bien")
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()
