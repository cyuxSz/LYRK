"""Lo que comparten las pruebas que manejan Lyrk en Windows desde fuera."""
import ctypes, os, subprocess, sys, time
from ctypes import wintypes as w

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
        try:
            if r := f():
                return r
        except PermissionError:
            pass  # Windows no deja leer un archivo en el instante en que otro toma su lugar.
        time.sleep(0.02)
    raise SystemExit(f"prueba: se acabó el tiempo esperando {que}")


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


def escribir(pid, h, texto):
    """Crea una tarjeta y deja abierto su campo de texto."""
    u.PostMessageW(h, KEYDOWN, ord("N"), 0x310001)
    caja = espera("el campo de texto", lambda: ventana(pid, "TallerTexto"))
    campo = u.FindWindowExW(caja, None, "EDIT", None)
    for c in texto:
        u.PostMessageW(campo, CHAR, ord(c), 1)
    time.sleep(1)


def abrir(casa):
    p = subprocess.Popen([os.path.abspath(sys.argv[1])], env={**os.environ, "USERPROFILE": casa})
    h = espera("la ventana", lambda: p.poll() is not None and sys.exit(f"prueba: salió con {p.returncode}") or ventana(p.pid, "BloodUiWindowClass"))
    time.sleep(2)
    return p, h
