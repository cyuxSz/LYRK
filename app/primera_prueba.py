"""Mira la ventana como la ve quien abre Lyrk en una pantalla normal, sin escala. Uso: python primera_prueba.py lyrk.exe

La pantalla tiene que ser más grande que la ventana: si no cabe, Windows la achica al crearla y ese caso ya se ve bien.
Usa una carpeta de usuario temporal: no toca los lienzos de la cuenta."""
import ctypes, tempfile
from ctypes import wintypes as w
from ventana_prueba import abrir, comprueba, u

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as casa:
    if u.GetSystemMetrics(0) < 1400 or u.GetSystemMetrics(1) < 900:
        raise SystemExit(f"prueba: la pantalla es de {u.GetSystemMetrics(0)} por {u.GetSystemMetrics(1)} y hace falta una más grande")
    p, h = abrir(casa)
    try:
        r, q = w.RECT(), w.POINT(0, 0)
        u.GetWindowRect(h, ctypes.byref(r))
        u.ClientToScreen(h, ctypes.byref(q))
        comprueba(q.y == r.top, "la única barra de arriba es la de Lyrk")
        u.PostMessageW(h, 0x10, 0, 0)
        comprueba(p.wait(20) == 0, "cierra bien")
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()
