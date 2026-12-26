"""Abre la imagen de una tarjeta con un Aseprite falso, que la cambia. Uso: python aseprite_prueba.py lyrk.exe

Usa carpetas temporales y necesita Clang: no toca los lienzos de la cuenta ni un Aseprite de verdad."""
import ctypes, json, os, subprocess, tempfile, time
from ctypes import wintypes as w
from pathlib import Path
from imagen_prueba import ROSA, VERDE, foto, hay, hoja
from ventana_prueba import abrir, comprueba, espera, u

CLOSE, MOVE, DOWN, UP = 0x10, 0x200, 0x201, 0x202
# Pone «nueva.png», que está junto a él, en lugar de la imagen que recibe.
FALSO = r"""#include <windows.h>
#include <wchar.h>
int wmain(int n, wchar_t **a) {
    wchar_t r[MAX_PATH];
    GetModuleFileNameW(NULL, r, MAX_PATH);
    wcscpy(wcsrchr(r, L'\\') + 1, L"nueva.png");
    return n == 2 && CopyFileW(r, a[1], FALSE) ? 0 : 1;
}
"""


def tocar(h, x, y):
    for m, b in ((MOVE, 0), (DOWN, 1), (UP, 0)):
        u.PostMessageW(h, m, b, y << 16 | x)
        time.sleep(0.1)
    time.sleep(0.6)


def prueba(elegido):
    """`elegido`: está en una carpeta que la persona ya indicó, no donde lo deja su instalador."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as casa:
        programas = Path(casa, "Programas")
        donde = Path(casa, "Mi carpeta ñ") if elegido else programas / "Aseprite"
        donde.mkdir(parents=True)
        (donde / "falso.c").write_text(FALSO, "utf-8")
        subprocess.run(["clang", "-D_CRT_SECURE_NO_WARNINGS", str(donde / "falso.c"), "-o", str(donde / "Aseprite.exe")], check=True)
        hoja(donde / "nueva.png", ROSA)
        lienzo = Path(casa, "Documents", "LYRK", "lienzo.json")
        (lienzo.parent / "recursos").mkdir(parents=True)
        imagen = lienzo.parent / "recursos" / "Año 1.png"
        hoja(imagen, VERDE)
        if elegido:
            (lienzo.parent / "aseprite.txt").write_text((donde / "Aseprite.exe").as_posix(), "utf-8")
        lienzo.write_text(json.dumps(dict(formato=2, siguiente=2, cables=[], tarjetas=[
            dict(id=1, shape=0, color=0, x=300, y=200, title="Lola", body="", kind="nota", sheet="recursos/Año 1.png", needs=[], sets=[])])), "utf-8")
        antes, os.environ["ProgramFiles"] = os.environ["ProgramFiles"], str(programas)
        try:
            p, h = abrir(casa)
        finally:
            os.environ["ProgramFiles"] = antes
        try:
            espera("la imagen", lambda: hay(h, VERDE))
            r = w.RECT()
            u.GetClientRect(h, ctypes.byref(r))
            tocar(h, 490, 215)
            foto(h, "15-aseprite")
            # «Aseprite» es el séptimo de los ocho botones de la izquierda.
            tocar(h, 83, (r.bottom - 316) // 2 + 8 + 6 * 38 + 17)
            espera("la imagen que guardó Aseprite", lambda: hay(h, ROSA))
            comprueba(imagen.read_bytes() == (donde / "nueva.png").read_bytes(), "Aseprite recibe la imagen de la tarjeta" + (", desde la carpeta elegida" if elegido else ""))
            u.PostMessageW(h, CLOSE, 0, 0)
            comprueba(p.wait(20) == 0, "cierra bien")
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()


prueba(False)
prueba(True)
