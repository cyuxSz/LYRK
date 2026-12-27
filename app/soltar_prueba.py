"""Suelta archivos en la ventana real, como el explorador. Uso: python soltar_prueba.py lyrk.exe [carpeta para capturas]

Usa una carpeta de usuario temporal: no toca los lienzos de la cuenta."""
import ctypes, json, struct, tempfile, time
from ctypes import wintypes as w
from pathlib import Path
from imagen_prueba import ROSA, VERDE, foto, hay, hoja
from ventana_prueba import abrir, comprueba, espera, k, u, ventana

CLOSE, DROPFILES = 0x10, 0x233
k.GlobalAlloc.argtypes, k.GlobalAlloc.restype = [w.UINT, ctypes.c_size_t], w.HGLOBAL
k.GlobalLock.argtypes, k.GlobalLock.restype = [w.HGLOBAL], w.LPVOID
k.GlobalUnlock.argtypes = [w.HGLOBAL]


def soltar(h, x, y, *rutas):
    """Un DROPFILES con rutas en UTF-16; Windows lo pasa al otro proceso."""
    datos = struct.pack("<IiiII", 20, x, y, 0, 1) + ("\0".join(map(str, rutas)) + "\0\0").encode("utf-16-le")
    m = k.GlobalAlloc(0x42, len(datos))
    ctypes.memmove(k.GlobalLock(m), datos, len(datos))
    k.GlobalUnlock(m)
    comprueba(u.PostMessageW(h, DROPFILES, m, 0), "se soltaron los archivos")


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as casa:
    lienzo = Path(casa, "Documents", "LYRK", "lienzo.json")
    lienzo.parent.mkdir(parents=True)
    fuera = Path(casa, "Mis cosas")
    fuera.mkdir()
    hoja(fuera / "Año.png", VERDE)
    hoja(fuera / "rosa.png", ROSA)
    (fuera / "ideas.md").write_text("# El viaje\n", "utf-8")
    (fuera / "otro.zip").write_bytes(b"x")
    lienzo.write_text(json.dumps(dict(formato=2, siguiente=2, cables=[], tarjetas=[
        dict(id=1, shape=0, color=0, x=100, y=400, title="Bandera", body="", kind="nota", sheet="", needs=[], sets=[])])), "utf-8")
    tarjetas = lambda: {t["title"]: t for t in json.loads(lienzo.read_text("utf-8"))["tarjetas"]}
    p, h = abrir(casa)
    try:
        soltar(h, 500, 200, fuera / "Año.png", fuera / "ideas.md")
        espera("la imagen soltada", lambda: hay(h, VERDE))
        espera("que se guarden las dos", lambda: len(tarjetas()) == 3)
        t = tarjetas()
        comprueba(t["Año"]["sheet"] == "recursos/Año.png" and t["ideas"]["sheet"] == "recursos/ideas.md", "cada archivo tiene su tarjeta")
        comprueba((abs(t["Año"]["x"] - 390), abs(t["Año"]["y"] - 135)) < (2, 2), "quedan donde se soltaron")
        time.sleep(3)  # Guardada y quieta, la app ya no tiene reloj.
        soltar(h, 200, 460, fuera / "rosa.png")
        espera("la imagen en la tarjeta que ya estaba", lambda: hay(h, ROSA))
        espera("que se guarde", lambda: tarjetas()["Bandera"]["sheet"] == "recursos/rosa.png")
        comprueba(len(tarjetas()) == 3, "sobre una tarjeta no crea otra")
        foto(h, "14-soltados")
        soltar(h, 700, 500, fuera / "otro.zip")
        aviso = espera("el aviso", lambda: ventana(p.pid, "#32770"))
        time.sleep(0.5)
        foto(h, "15-aviso")
        u.PostMessageW(aviso, CLOSE, 0, 0)
        espera("que se cierre el aviso", lambda: not ventana(p.pid, "#32770"))
        u.PostMessageW(h, CLOSE, 0, 0)
        comprueba(p.wait(20) == 0, "cierra bien")
        comprueba(len(tarjetas()) == 3 and (fuera / "rosa.png").exists(), "lo que no sirve no crea nada y los originales siguen ahí")
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()
