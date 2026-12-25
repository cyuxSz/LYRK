"""Abre Lyrk en Windows, escribe y le avisa que la sesión se va a cerrar. Uso: python cierre_prueba.py lyrk.exe

Usa una carpeta de usuario temporal: no toca los lienzos de la cuenta."""
import ctypes, sys, tempfile, time
from ctypes import wintypes as w
from pathlib import Path
from ventana_prueba import COMMAND, QUERY, abrir, comprueba, escribir, espera, k, u, ventana


def apagar(h):
    r = ctypes.c_size_t(99)
    comprueba(u.SendMessageTimeoutW(h, QUERY, 0, 0, 2, 5000, ctypes.byref(r)), "contesta a Windows en menos de 5 segundos")
    return r.value


def motivo(h):
    n, b = w.DWORD(300), ctypes.create_unicode_buffer(300)
    return b.value if u.ShutdownBlockReasonQuery(h, b, ctypes.byref(n)) else ""


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as casa:
    lienzo = Path(casa, "Documents", "LYRK", "lienzo.json")
    lienzo.parent.mkdir(parents=True)

    p, h = abrir(casa)
    try:
        comprueba(apagar(h) == 1, "sin nada pendiente deja apagar")
        escribir(p.pid, h, "A medias")
        comprueba(apagar(h) == 0, "a media frase pide esperar")
        comprueba(p.wait(20) == 0, "guarda y termina sola")
        comprueba("A medias" in lienzo.read_text("utf-8"), "lo que se estaba escribiendo quedó guardado")

        p, h = abrir(casa)
        escribir(p.pid, h, "Segunda")
        # Nadie más puede abrir el lienzo mientras esto siga abierto.
        preso = k.CreateFileW(str(lienzo), 0x80000000, 0, None, 3, 0, None)
        comprueba(preso != w.HANDLE(-1).value, "lienzo bloqueado por otro programa")
        comprueba(apagar(h) == 0, "si no puede guardar pide esperar")
        aviso = espera("el aviso", lambda: ventana(p.pid, "#32770"))
        comprueba("No se pudo guardar" in motivo(h), "Windows muestra el motivo")
        comprueba(apagar(h) == 0 and "No se pudo guardar" in motivo(h), "con el aviso abierto sigue pidiendo esperar")
        u.PostMessageW(aviso, COMMAND, 2, 0)
        espera("que se cierre el aviso", lambda: not ventana(p.pid, "#32770"))
        time.sleep(1)
        comprueba(p.poll() is None and motivo(h) == "", "«Cancelar» vuelve al lienzo y deja de bloquear")
        comprueba(apagar(h) == 0, "sigue pendiente")
        aviso = espera("el aviso", lambda: ventana(p.pid, "#32770"))
        k.CloseHandle(preso)
        u.PostMessageW(aviso, COMMAND, 6, 0)
        comprueba(p.wait(20) == 0, "«Sí» guarda y termina")
        texto = lienzo.read_text("utf-8")
        comprueba("A medias" in texto and "Segunda" in texto, "no se perdió nada")
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()
