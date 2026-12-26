"""Abre la imagen de una tarjeta con un Aseprite falso, que la cambia. Uso: python aseprite_prueba.py lyrk.exe

Usa carpetas temporales y necesita Clang: no toca los lienzos de la cuenta ni un Aseprite de verdad. Solo en GitHub Actions prueba también
la carpeta de su instalador: ahí pone el falso, si no hay otro, y al terminar lo quita."""
import ctypes, json, os, shutil, subprocess, tempfile, time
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


def prueba(instalado):
    """`instalado`: está donde lo deja su instalador; si no, en una carpeta que la persona ya indicó."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as casa:
        donde = instalado or Path(casa, "Mi carpeta ñ")
        donde.mkdir()
        (donde / "falso.c").write_text(FALSO, "utf-8")
        subprocess.run(["clang", "-D_CRT_SECURE_NO_WARNINGS", str(donde / "falso.c"), "-o", str(donde / "Aseprite.exe")], check=True)
        hoja(donde / "nueva.png", ROSA)
        lienzo = Path(casa, "Documents", "LYRK", "lienzo.json")
        (lienzo.parent / "recursos").mkdir(parents=True)
        imagen = lienzo.parent / "recursos" / "Año 1.png"
        hoja(imagen, VERDE)
        if not instalado:
            (lienzo.parent / "aseprite.txt").write_text((donde / "Aseprite.exe").as_posix(), "utf-8")
        lienzo.write_text(json.dumps(dict(formato=2, siguiente=2, cables=[], tarjetas=[
            dict(id=1, shape=0, color=0, x=300, y=200, title="Lola", body="", kind="nota", sheet="recursos/Año 1.png", needs=[], sets=[])])), "utf-8")
        p, h = abrir(casa)
        try:
            espera("la imagen", lambda: hay(h, VERDE))
            r = w.RECT()
            u.GetClientRect(h, ctypes.byref(r))
            tocar(h, 490, 215)
            foto(h, "15-aseprite")
            # «Aseprite» es el séptimo de los ocho botones de la izquierda.
            tocar(h, 83, (r.bottom - 316) // 2 + 8 + 6 * 38 + 17)
            espera("la imagen que guardó Aseprite", lambda: hay(h, ROSA))
            comprueba(imagen.read_bytes() == (donde / "nueva.png").read_bytes(), "Aseprite recibe la imagen de la tarjeta" + (", desde donde se instala" if instalado else ", desde la carpeta elegida"))
            u.PostMessageW(h, CLOSE, 0, 0)
            comprueba(p.wait(20) == 0, "cierra bien")
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()


prueba(None)
# Windows no deja cambiarle esta carpeta a la app, así que tiene que ser la de verdad.
instalado = Path(os.environ["ProgramFiles"], "Aseprite")
if os.environ.get("GITHUB_ACTIONS") == "true" and not instalado.exists():
    try:
        prueba(instalado)
    finally:
        shutil.rmtree(instalado, ignore_errors=True)
