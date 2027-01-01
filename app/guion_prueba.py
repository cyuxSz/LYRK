"""Usa la revisión del guion con la ventana real: cambia el nombre de una variable, crea el documento para leer y nota un archivo que falta.
Uso: python guion_prueba.py lyrk.exe

Usa una carpeta de usuario temporal: no toca los lienzos de la cuenta."""
import json, sys, tempfile, time
from pathlib import Path
from PIL import Image
from ventana_prueba import CHAR, KEYDOWN, abrir, comprueba, espera, u, ventana

CLOSE, MOVE, DOWN, UP, SETSEL = 0x10, 0x200, 0x201, 0x202, 0xB1
REVISAR, GUION, VARIABLES, RENOMBRAR = (303, 20), (331, 71), (423, 71), (549, 150)
LEER = 186  # Sin problemas en la lista; cada uno lo baja 48.


def tocar(h, x, y):
    for m, b in ((MOVE, 0), (DOWN, 1), (UP, 0)):
        u.PostMessageW(h, m, b, y << 16 | x)
        time.sleep(0.1)
    time.sleep(0.6)


def tarjeta(id, x, y, titulo, tipo="dialogo", hoja="", pide=(), cambia=()):
    regla = lambda r: dict(v=r[0], op=r[1], n=r[2])
    return dict(id=id, shape=0, color=1, x=x, y=y, title=titulo, body="", kind=tipo, sheet=hoja, needs=[regla(r) for r in pide], sets=[regla(r) for r in cambia])


def leer_guion(p, h, y, documento):
    tocar(h, 435, y)
    aviso = espera("el aviso del documento", lambda: ventana(p.pid, "#32770"))
    u.PostMessageW(aviso, CLOSE, 0, 0)
    espera("que se cierre el aviso", lambda: not ventana(p.pid, "#32770"))
    time.sleep(0.5)
    return documento.read_text("utf-8")


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as casa:
    lienzo = Path(casa, "Documents", "LYRK", "lienzo.json")
    lienzo.parent.mkdir(parents=True)
    lienzo.write_text(json.dumps(dict(formato=3, siguiente=6, cables=[dict(a=1, b=2), dict(a=2, b=3), dict(a=2, b=4)], tarjetas=[
        tarjeta(1, 0, 400, "¿Nos abren?", cambia=[("oro", "=", 10)]), tarjeta(2, 300, 400, "La puerta", "decision"),
        tarjeta(3, 600, 300, "Pagar", pide=[("oro", ">=", 5)], cambia=[("oro", "-", 5)]), tarjeta(4, 600, 500, "Irse"),
        tarjeta(5, 0, 600, "Mapa", "nota", "recursos/mapa.png")])), "utf-8")
    documento = lienzo.with_name("lienzo.guion.md")
    reglas = lambda: [r["v"] for t in json.loads(lienzo.read_text("utf-8"))["tarjetas"] for r in t["needs"] + t["sets"]]
    p, h = abrir(casa)
    try:
        tocar(h, *REVISAR)
        # El archivo que falta es el único problema: por eso el botón está un renglón más abajo.
        texto = leer_guion(p, h, LEER + 48, documento)
        comprueba("## La puerta" in texto and "- Opción: [Pagar](#t3), si oro \\>= 5" in texto and "[Irse](#t4)" in texto, "el documento trae la historia y sus condiciones")

        tocar(h, *REVISAR)  # Crear el documento cierra la lista.
        tocar(h, *VARIABLES)
        tocar(h, *RENOMBRAR)
        campo = u.FindWindowExW(espera("el campo del nombre", lambda: ventana(p.pid, "TallerTexto")), None, "EDIT", None)
        u.PostMessageW(campo, SETSEL, 0, -1)
        for c in "monedas":
            u.PostMessageW(campo, CHAR, ord(c), 1)
        time.sleep(0.5)
        u.PostMessageW(campo, KEYDOWN, 13, 1)
        espera("que se guarde el nombre nuevo", lambda: reglas() == ["monedas"] * 3)
        comprueba(True, "la variable cambia de nombre en todas las tarjetas")

        # Al aparecer el archivo, la lista se queda sin problemas y el botón sube.
        lienzo.with_name("recursos").mkdir()
        Image.new("RGBA", (16, 16), (0, 200, 0, 255)).save(lienzo.with_name("recursos") / "mapa.png")
        time.sleep(3)
        documento.unlink()
        tocar(h, *GUION)
        texto = leer_guion(p, h, LEER, documento)
        comprueba("| monedas |" in texto and "oro" not in texto, "la lista nota que el archivo ya está, y el documento usa el nombre nuevo")
        u.PostMessageW(h, CLOSE, 0, 0)
        comprueba(p.wait(20) == 0, "cierra bien")
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()
