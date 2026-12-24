"""Abre Lyrk en Windows, escribe y le avisa que la sesión se va a cerrar. Uso: python cierre_prueba.py lyrk.exe

Usa una carpeta de usuario temporal: no toca los lienzos de la cuenta."""
import ctypes, os, subprocess, sys, tempfile, time
from ctypes import wintypes as w
from pathlib import Path

u, k = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32", use_last_error=True)
u.SendMessageTimeoutW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM, w.UINT, w.UINT, ctypes.POINTER(ctypes.c_size_t)]
u.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
u.ShutdownBlockReasonQuery.argtypes = [w.HWND, w.LPWSTR, ctypes.POINTER(w.DWORD)]
u.FindWindowExW.argtypes = [w.HWND, w.HWND, w.LPCWSTR, w.LPCWSTR]
u.FindWindowExW.restype = w.HWND
u.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
u.IsWindowVisible.argtypes = [w.HWND]
k.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]
k.CreateFileW.restype = w.HANDLE
k.CloseHandle.argtypes = [w.HANDLE]
KEYDOWN, CHAR, COMMAND, QUERY = 0x100, 0x102, 0x111, 0x11


def espera(que, f, s=30):
    fin = time.time() + s
    while time.time() < fin:
        if r := f():
            return r
        time.sleep(0.02)
    raise SystemExit(f"cierre: se acabó el tiempo esperando {que}")


def comprueba(ok, que):
    print("bien:" if ok else "MAL:", que, flush=True)
    if not ok:
        raise SystemExit(1)


def ventana(pid, clase):
    h = None
    while h := u.FindWindowExW(None, h, clase, None):
        d = w.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(d))
        if d.value == pid and u.IsWindowVisible(h):
            return h


def apagar(h):
    r = ctypes.c_size_t(99)
    comprueba(u.SendMessageTimeoutW(h, QUERY, 0, 0, 2, 5000, ctypes.byref(r)), "contesta a Windows en menos de 5 segundos")
    return r.value


def motivo(h):
    n, b = w.DWORD(300), ctypes.create_unicode_buffer(300)
    return b.value if u.ShutdownBlockReasonQuery(h, b, ctypes.byref(n)) else ""


def escribir(h, texto):
    """Crea una tarjeta y deja abierto su campo de texto."""
    u.PostMessageW(h, KEYDOWN, ord("N"), 0x310001)
    campo = espera("el campo de texto", lambda: next((c for p in [u.FindWindowExW(h, None, None, None)] if p
                                                    for c in [u.FindWindowExW(p, None, "EDIT", None)] if c), None)
                   or u.FindWindowExW(h, None, "EDIT", None))
    for c in texto:
        u.PostMessageW(campo, CHAR, ord(c), 1)
    n = len(texto)
    espera("lo escrito", lambda: u.GetWindowTextLengthW(w.HWND(campo)) >= n)


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as casa:
    lienzo = Path(casa, "Documents", "LYRK", "lienzo.json")
    lienzo.parent.mkdir(parents=True)

    def abrir():
        p = subprocess.Popen([os.path.abspath(sys.argv[1])], env={**os.environ, "USERPROFILE": casa})
        h = espera("la ventana", lambda: p.poll() is not None and sys.exit(f"cierre: salió con {p.returncode}") or ventana(p.pid, "BloodUiWindowClass"))
        time.sleep(2)
        return p, h

    p, h = abrir()
    try:
        comprueba(apagar(h) == 1, "sin nada pendiente deja apagar")
        escribir(h, "A medias")
        comprueba(apagar(h) == 0, "a media frase pide esperar")
        comprueba(p.wait(20) == 0, "guarda y termina sola")
        comprueba("A medias" in lienzo.read_text("utf-8"), "lo que se estaba escribiendo quedó guardado")

        p, h = abrir()
        escribir(h, "Segunda")
        # Nadie más puede abrir el lienzo mientras esto siga abierto.
        preso = k.CreateFileW(str(lienzo), 0x80000000, 0, None, 3, 0, None)
        comprueba(preso != w.HANDLE(-1).value, "lienzo bloqueado por otro programa")
        comprueba(apagar(h) == 0, "si no puede guardar pide esperar")
        aviso = espera("el aviso", lambda: ventana(p.pid, "#32770"))
        comprueba("No se pudo guardar" in motivo(h), "Windows muestra el motivo")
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
