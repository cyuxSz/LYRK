"""Edita desde fuera la imagen de una tarjeta y mira que Lyrk la actualice sola. Uso: python imagen_prueba.py lyrk.exe [carpeta para capturas]

Usa una carpeta de usuario temporal: no toca los lienzos de la cuenta."""
import ctypes, json, sys, tempfile, time
from ctypes import wintypes as w
from pathlib import Path
from PIL import Image, ImageGrab
from ventana_prueba import abrir, comprueba, escribir, espera, k, u, ventana

CLOSE = 0x10
k.WriteFile.argtypes = [w.HANDLE, ctypes.c_char_p, w.DWORD, ctypes.POINTER(w.DWORD), w.LPVOID]
k.FlushFileBuffers.argtypes = [w.HANDLE]


def foto(h, nombre=None):
    r = w.RECT()
    u.GetWindowRect(h, ctypes.byref(r))
    imagen = ImageGrab.grab((r.left, r.top, r.right, r.bottom)).convert("RGB")
    if nombre and len(sys.argv) > 2:
        Path(sys.argv[2]).mkdir(parents=True, exist_ok=True)
        imagen.save(Path(sys.argv[2], nombre + ".png"))
    return imagen


def hay(h, *colores):
    """Se ve una zona de alguno de esos colores exactos, que ningún tema usa. Todos se buscan en la misma foto."""
    return sum(n for n, c in foto(h).getcolors(1 << 24) if c in colores) > 400


def hoja(ruta, *colores):
    """Un cuadro liso por color."""
    imagen = Image.new("RGBA", (16 * len(colores), 24))
    for n, c in enumerate(colores):
        imagen.paste(c + (255,), (16 * n, 0, 16 * n + 16, 24))
    imagen.save(ruta)


def ocupar(ruta, datos):
    """Escribe el archivo y lo deja abierto sin compartirlo, como un programa que aún no termina. Devuelve con qué cerrarlo."""
    # GENERIC_WRITE, sin compartir, CREATE_ALWAYS. La app puede estar leyéndolo justo ahora.
    malo = w.HANDLE(-1).value
    f = espera("poder abrir la imagen", lambda: (f := k.CreateFileW(str(ruta), 0x40000000, 0, None, 2, 0, None)) != malo and f)
    comprueba(k.WriteFile(f, datos, len(datos), ctypes.byref(w.DWORD()), None) and k.FlushFileBuffers(f), "se escribió la imagen")
    return f


VERDE, ROSA, ROJO, AZUL = (0, 255, 0), (255, 0, 255), (255, 0, 0), (0, 0, 255)


def prueba():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as casa:
        lienzo = Path(casa, "Documents", "LYRK", "lienzo.json")
        arte = lienzo.parent / "recursos"
        arte.mkdir(parents=True)
        hoja(arte / "a.png", VERDE, ROSA)
        (arte / "a.json").write_text(json.dumps(dict(cuadro=dict(ancho=16, alto=24), acciones=[dict(nombre="espera", desde=0, cuadros=2, ms=700, repetir=True)])), "utf-8")
        lienzo.write_text(json.dumps(dict(formato=2, siguiente=2, cables=[], tarjetas=[
            dict(id=1, shape=0, color=0, x=300, y=200, title="Bandera", body="", kind="nota", sheet="recursos/a.png", needs=[], sets=[])])), "utf-8")
        p, h = abrir(casa)
        try:
            espera("el primer cuadro", lambda: hay(h, VERDE))
            foto(h, "8-sprite")
            espera("el segundo cuadro", lambda: hay(h, ROSA))
            espera("que vuelva a empezar", lambda: hay(h, VERDE))
            comprueba(True, "el sprite se mueve")
            escribir(p.pid, h, "Hola")
            time.sleep(2.5)
            comprueba(ventana(p.pid, "TallerTexto"), "se puede escribir mientras el sprite se mueve")

            # A medio guardar sigue la anterior.
            entero = (arte / "a.png").read_bytes()
            (arte / "a.png").write_bytes(entero[:40])
            time.sleep(2.5)
            comprueba(hay(h, VERDE, ROSA), "un archivo a medias no borra la imagen")
            hoja(arte / "a.png", ROJO, ROJO)
            espera("la imagen editada", lambda: hay(h, ROJO))
            foto(h, "9-editada")
            comprueba(True, "al editar el archivo la tarjeta se actualiza sola")

            # Otro programa lo tiene abierto: se ve la anterior, y al soltarlo la nueva aunque la fecha ya no cambie.
            hoja(Path(casa, "azul.png"), AZUL, AZUL)
            f = ocupar(arte / "a.png", Path(casa, "azul.png").read_bytes())
            time.sleep(2.5)
            comprueba(hay(h, ROJO), "un archivo ocupado no borra la imagen")
            k.CloseHandle(f)
            espera("la imagen que estaba ocupada", lambda: hay(h, AZUL))
            comprueba(True, "al soltarlo la tarjeta se actualiza sola")
            u.PostMessageW(h, CLOSE, 0, 0)
            comprueba(p.wait(20) == 0, "cierra bien")
            comprueba("Hola" in lienzo.read_text("utf-8"), "lo escrito quedó guardado")
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()


if __name__ == "__main__":
    prueba()
