"""Usa el historial de Lyrk en Windows como una persona. Uso: python historial_prueba.py lyrk.exe [carpeta para capturas]

Usa una carpeta de usuario temporal: no toca los lienzos de la cuenta."""
import ctypes, json, sys, tempfile, time
from ctypes import wintypes as w
from pathlib import Path
from PIL import ImageGrab
from ventana_prueba import CHAR, KEYDOWN, abrir, comprueba, escribir, espera, u, ventana

CLOSE, MOVE, DOWN, UP = 0x10, 0x200, 0x201, 0x202
HISTORIAL, GUARDAR = (435, 20), (520, 107)
PRINCIPAL, VARIANTES = (520, 150), (516, 71)
UNIR, BORRAR, TRAER = (631, 198), (689, 198), (520, 193)  # Con una sola variante.
FILA = 150  # Centro de la primera versión; las demás van cada 48.
VOLVER = (470, 295)  # Con dos versiones y una tarjeta de diferencia.


def tocar(h, x, y):
    p = y << 16 | x
    for m, b in ((MOVE, 0), (DOWN, 1), (UP, 0)):
        u.PostMessageW(h, m, b, p)
        time.sleep(0.1)
    time.sleep(0.6)


def foto(h, nombre):
    time.sleep(0.5)
    r = w.RECT()
    u.GetWindowRect(h, ctypes.byref(r))
    imagen = ImageGrab.grab((r.left, r.top, r.right, r.bottom)).convert("RGB")
    if len(sys.argv) > 2:
        Path(sys.argv[2]).mkdir(parents=True, exist_ok=True)
        imagen.save(Path(sys.argv[2], nombre + ".png"))
    return imagen


def cerrar(p, h):
    u.PostMessageW(h, CLOSE, 0, 0)
    comprueba(p.wait(20) == 0, "cierra bien")


def tarjeta(id, x, y, titulo, tipo="dialogo", forma=0, color=1):
    return dict(id=id, shape=forma, color=color, x=x, y=y, title=titulo, body="", kind=tipo, sheet="", needs=[], sets=[])


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as casa:
    lienzo = Path(casa, "Documents", "LYRK", "lienzo.json")
    lienzo.parent.mkdir(parents=True)
    lienzo.write_text(json.dumps(dict(formato=2, siguiente=5, cables=[dict(a=1, b=2), dict(a=2, b=3), dict(a=2, b=4)], tarjetas=[
        tarjeta(1, 0, 200, "¿Nos abren?"), tarjeta(2, 300, 200, "La puerta", "decision", 0, 3), tarjeta(3, 600, 80, "Tocar"), tarjeta(4, 600, 320, "Irse")])), "utf-8")
    guardadas = lambda: sorted(int(f.stem) for f in lienzo.parent.glob(".historial/lienzo/*.version"))
    titulos = lambda: [t["title"] for t in json.loads(lienzo.read_text("utf-8"))["tarjetas"]]

    p, h = abrir(casa)
    try:
        comprueba(guardadas() == [], "abrir no guarda versiones")
        escribir(p.pid, h, "Alguien canta")
        cerrar(p, h)
        comprueba(guardadas() == [1, 2], "guarda cómo estaba y cómo quedó")

        p, h = abrir(casa)
        tocar(h, *HISTORIAL)
        tocar(h, *GUARDAR)
        caja = espera("el campo del nombre", lambda: ventana(p.pid, "TallerTexto"))
        campo = u.FindWindowExW(caja, None, "EDIT", None)
        for c in "Con música":
            u.PostMessageW(campo, CHAR, ord(c), 1)
        time.sleep(0.5)
        foto(h, "1-nombre")
        u.PostMessageW(campo, KEYDOWN, 13, 1)
        espera("que se cierre el campo", lambda: not ventana(p.pid, "TallerTexto"))
        time.sleep(1)
        comprueba(guardadas() == [1, 2] and b"Con m\xc3\xbasica" in Path(lienzo.parent, ".historial/lienzo/2.version").read_bytes(), "Enter pone el nombre sin repetir la versión")
        lista = foto(h, "2-lista")
        comprueba(len({lista.getpixel((x, 52)) for x in range(425, 726)}) == 1, "el fondo de la lista cubre todo su ancho")
        tocar(h, 520, FILA + 48)
        foto(h, "3-comparar")
        comprueba(len(titulos()) == 5, "comparar no cambia nada")
        tocar(h, *VOLVER)
        espera("que se guarde", lambda: titulos() == ["¿Nos abren?", "La puerta", "Tocar", "Irse"])
        comprueba(guardadas() == [1, 2], "vuelve a la primera y la de antes sigue en la lista")
        foto(h, "4-despues")
        cerrar(p, h)
        comprueba(guardadas() == [1, 2, 3], "al cerrar guarda cómo quedó")

        # Una variante avanza sin tocar el principal y se puede volver a él.
        p, h = abrir(casa)
        antes = lienzo.read_bytes()
        tocar(h, *HISTORIAL)
        tocar(h, *VARIANTES)
        tocar(h, *GUARDAR)
        caja = espera("el campo del nombre", lambda: ventana(p.pid, "TallerTexto"))
        campo = u.FindWindowExW(caja, None, "EDIT", None)
        for c in "Final triste":
            u.PostMessageW(campo, CHAR, ord(c), 1)
        u.PostMessageW(campo, KEYDOWN, 13, 1)
        variante = Path(lienzo.parent, ".variantes/lienzo/Final triste.json")
        espera("que se cree la variante", variante.exists)
        time.sleep(1)
        foto(h, "6-variante")
        tocar(h, *HISTORIAL)  # Cierra la lista para escribir en el lienzo.
        escribir(p.pid, h, "Solo aquí")  # Se cambia de lienzo con el texto aún abierto.
        tocar(h, *HISTORIAL)
        tocar(h, *VARIANTES)
        tocar(h, *PRINCIPAL)
        espera("que se guarde la variante", lambda: "Solo aquí" in variante.read_text("utf-8"))
        time.sleep(1)
        foto(h, "7-principal")
        cerrar(p, h)
        comprueba(lienzo.read_bytes() == antes, "lo de la variante no toca el principal")
        comprueba(Path(lienzo.parent, "ultimo.txt").read_text("utf-8").endswith("LYRK/lienzo.json"), "vuelve al principal")

        # Se une al principal, se borra y se trae de vuelta.
        tenia, suyo = titulos(), variante.read_bytes()
        p, h = abrir(casa)
        tocar(h, *HISTORIAL)
        tocar(h, *VARIANTES)
        time.sleep(0.5)
        tocar(h, *UNIR)
        espera("que se una", lambda: any("Solo aquí" in t for t in titulos()))
        comprueba(titulos()[:len(tenia)] == tenia and variante.read_bytes() == suyo, "unir solo agrega, y no toca la otra")
        foto(h, "8-unida")
        tocar(h, *BORRAR)
        espera("que se borre", lambda: not variante.exists())
        comprueba(Path(variante.parent, ".borradas/Final triste/lienzo.json").read_bytes() == suyo, "la borrada sigue en el disco")
        time.sleep(0.5)
        foto(h, "9-borrada")
        tocar(h, *TRAER)
        espera("que vuelva", variante.exists)
        comprueba(variante.read_bytes() == suyo, "vuelve igual")
        cerrar(p, h)

        # Un doble clic en «Borrar» no se lleva también la que sube a ese lugar.
        otra = Path(variante.parent, "Otro final.json")
        otra.write_bytes(suyo)
        p, h = abrir(casa)
        tocar(h, *HISTORIAL)
        tocar(h, *VARIANTES)
        time.sleep(0.5)
        for _ in range(2):
            for m, b in ((DOWN, 1), (UP, 0)):
                u.PostMessageW(h, m, b, BORRAR[1] << 16 | BORRAR[0])
                time.sleep(0.1)
        espera("que se borre con doble clic", lambda: not variante.exists())
        time.sleep(1)
        foto(h, "10-doble-clic")
        cerrar(p, h)
        comprueba(otra.read_bytes() == suyo, "un doble clic borra solo una")

        # Una versión dañada no estorba.
        Path(lienzo.parent, ".historial/lienzo/2.version").write_bytes(b"roto")
        habia = guardadas(), lienzo.read_bytes()
        p, h = abrir(casa)
        tocar(h, *HISTORIAL)
        foto(h, "5-danada")
        cerrar(p, h)
        comprueba((guardadas(), lienzo.read_bytes()) == habia, "con una dañada abre y no toca nada")
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()
