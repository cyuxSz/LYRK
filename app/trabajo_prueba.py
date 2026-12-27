"""Formas de perder trabajo con la ventana real: la app se cae a media frase, otro programa cambia el lienzo o su carpeta desaparece.
Uso: python trabajo_prueba.py lyrk.exe

Usa carpetas de usuario temporales: no toca los lienzos de la cuenta."""
import json, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from ctypes import wintypes as w
from ventana_prueba import COMMAND, KEYDOWN, abrir, comprueba, escribir, espera, k, u, ventana

CLOSE, ESCAPE = 0x10, 27


def terminar(p):
    """Cierra el campo de texto como con Escape."""
    campo = u.FindWindowExW(ventana(p.pid, "TallerTexto"), None, "EDIT", None)
    u.PostMessageW(campo, KEYDOWN, ESCAPE, 1)
    espera("que se cierre el campo", lambda: not ventana(p.pid, "TallerTexto"))


def leer(ruta):
    try:
        return ruta.read_text("utf-8")
    except OSError:
        return ""


def aceptar(p, s):
    """Cierra el aviso si aparece antes de `s` segundos."""
    fin = time.time() + s
    while time.time() < fin:
        if aviso := ventana(p.pid, "#32770"):
            u.PostMessageW(aviso, CLOSE, 0, 0)
            espera("que se cierre el aviso", lambda: not ventana(p.pid, "#32770"))
            # Deja de verse un instante antes de soltar la app. Una tecla enviada justo ahí se pierde; con el teclado no pasa, porque la
            # ventana está desactivada mientras hay un aviso.
            time.sleep(0.5)
            return True
        time.sleep(0.05)
    return False


def a_media_frase(casa, lienzo):
    p, h = abrir(casa)
    try:
        escribir(p.pid, h, "Sin terminar")
        time.sleep(8)
        comprueba(ventana(p.pid, "TallerTexto"), "el campo sigue abierto")
        p.kill()
        p.wait()
        comprueba("Sin terminar" in leer(lienzo), "si la app se cae a media frase, lo escrito ya estaba en el disco")

        # Borrar lo que se escribió también llega al disco, aunque la tarjeta quede como al principio.
        p, h = abrir(casa)
        escribir(p.pid, h, "x")
        time.sleep(7)
        campo = u.FindWindowExW(ventana(p.pid, "TallerTexto"), None, "EDIT", None)
        u.PostMessageW(campo, 0x102, 8, 1)
        time.sleep(0.3)
        terminar(p)
        espera("que se guarde sin la x", lambda: [t["title"] for t in json.loads(leer(lienzo) or '{"tarjetas":[]}')["tarjetas"]] == ["Sin terminar", ""])
        comprueba(True, "si se borra lo escrito, el disco también queda sin eso")
        u.PostMessageW(h, CLOSE, 0, 0)
        comprueba(p.wait(20) == 0, "cierra bien")
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()


# En cuanto nace el aviso, aunque todavía no se vea, le manda mensajes a su app sin parar. Antes no, para no estorbarle a lo demás.
INUNDA = """
import ctypes, sys
from ctypes import wintypes as w
u, pid, app, d, h = ctypes.WinDLL("user32"), int(sys.argv[1]), w.HWND(int(sys.argv[2])), w.DWORD(), None
u.FindWindowExW.argtypes, u.FindWindowExW.restype = [w.HWND, w.HWND, w.LPCWSTR, w.LPCWSTR], w.HWND
u.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
u.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
print("listo", flush=True)
while d.value != pid:
    h = u.FindWindowExW(None, h, "#32770", None)
    d.value = 0
    if h: u.GetWindowThreadProcessId(h, ctypes.byref(d))
while True: u.PostMessageW(app, 0, 0, 0)
"""


def aviso_con_prisa(casa, lienzo):
    """Aunque a la ventana no le dejen de llegar mensajes, el aviso se ve. Antes a veces quedaba oculto y la app, bloqueada."""
    p, h = abrir(casa)
    ruido = []
    try:
        escribir(p.pid, h, "Primera")
        terminar(p)
        espera("el primer guardado", lambda: "Primera" in leer(lienzo))
        time.sleep(1)
        for vuelta in range(3):
            shutil.rmtree(lienzo.parent)
            escribir(p.pid, h, "Otra")
            ruido = [subprocess.Popen([sys.executable, "-c", INUNDA, str(p.pid), str(h)], stdout=subprocess.PIPE) for _ in range(3)]
            for r in ruido:
                r.stdout.readline()
            terminar(p)
            fin = time.time() + 5
            while not (visto := ventana(p.pid, "#32770")) and time.time() < fin:
                time.sleep(0.02)
            for r in ruido:
                r.kill()
            comprueba(visto, "el aviso se ve aunque no paren de llegar mensajes")
            comprueba(aceptar(p, 5), "y se puede cerrar")
            espera("que se guarde", lambda: leer(lienzo).count("Otra") == vuelta + 1)
            time.sleep(1)
        u.PostMessageW(h, CLOSE, 0, 0)
        comprueba(p.wait(20) == 0, "cierra bien")
    finally:
        for r in ruido:
            r.kill()
        if p.poll() is None:
            p.kill()
            p.wait()


def otro_programa(casa, lienzo):
    p, h = abrir(casa)
    try:
        escribir(p.pid, h, "Primera")
        terminar(p)
        espera("el primer guardado", lambda: "Primera" in leer(lienzo))
        time.sleep(1)
        ajeno = json.loads(leer(lienzo))
        ajeno["tarjetas"][0]["title"] = "Escrito desde fuera"
        lienzo.write_text(json.dumps(ajeno), "utf-8")
        for texto in ("Segunda", "Tercera"):
            escribir(p.pid, h, texto)
            comprueba(not ventana(p.pid, "#32770"), "ningún aviso interrumpe lo que se escribe")
            terminar(p)
            comprueba(aceptar(p, 5 if texto == "Segunda" else 2) == (texto == "Segunda"), "avisa del otro programa una sola vez")
            espera("que se guarde", lambda: texto in leer(lienzo))
        u.PostMessageW(h, CLOSE, 0, 0)
        comprueba(p.wait(20) == 0, "cierra bien")
        comprueba("Primera" in leer(lienzo) and "Tercera" in leer(lienzo), "lo de la app queda guardado")
        queda = [f.relative_to(lienzo.parent).as_posix() for f in lienzo.parent.rglob("*") if f.is_file() and b"Escrito desde fuera" in f.read_bytes()]
        comprueba(queda, f"lo que escribió otro programa no se pierde: {queda}")
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()


def sin_carpeta(casa, lienzo):
    p, h = abrir(casa)
    try:
        escribir(p.pid, h, "Primera")
        terminar(p)
        espera("el primer guardado", lambda: "Primera" in leer(lienzo))
        shutil.move(lienzo.parent, Path(casa, "otra"))
        escribir(p.pid, h, "Segunda")
        terminar(p)
        comprueba(aceptar(p, 5), "avisa que la carpeta ya no estaba")
        # Lo último que se escribió se guarda un momento después del aviso.
        espera("que se guarde en la carpeta nueva", lambda: "Primera" in leer(lienzo) and "Segunda" in leer(lienzo))
        comprueba(True, "si la carpeta ya no está, se crea otra vez y se guarda")
        u.PostMessageW(h, CLOSE, 0, 0)
        comprueba(p.wait(20) == 0, "cierra bien")
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()


def sin_poder_guardar(casa, lienzo):
    p, h = abrir(casa)
    preso = None
    try:
        escribir(p.pid, h, "Primera")
        terminar(p)
        espera("el primer guardado", lambda: "Primera" in leer(lienzo))
        time.sleep(1)
        preso = k.CreateFileW(str(lienzo), 0x80000000, 0, None, 3, 0, None)
        comprueba(preso != w.HANDLE(-1).value, "lienzo bloqueado por otro programa")
        escribir(p.pid, h, "Segunda")
        u.PostMessageW(h, CLOSE, 0, 0)
        aviso = espera("la pregunta", lambda: ventana(p.pid, "#32770"))
        u.PostMessageW(aviso, COMMAND, 7, 0)
        espera("que se cierre la pregunta", lambda: ventana(p.pid, "#32770") != aviso)
        aceptar(p, 5)
        comprueba(p.wait(20) == 0, "«No» cierra")
        copias = [f for f in lienzo.parent.glob("*rescatado*.json") if "Primera" in leer(f) and "Segunda" in leer(f)]
        comprueba(copias, "al cerrar sin poder guardar queda una copia completa")
    finally:
        if preso:
            k.CloseHandle(preso)
        if p.poll() is None:
            p.kill()
            p.wait()


if __name__ == "__main__":
    malas = 0
    for prueba in (a_media_frase, otro_programa, aviso_con_prisa, sin_carpeta, sin_poder_guardar):
        print("--", prueba.__name__, flush=True)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as casa:
            lienzo = Path(casa, "Documents", "LYRK", "lienzo.json")
            lienzo.parent.mkdir(parents=True)
            try:
                prueba(casa, lienzo)
            except SystemExit as e:
                print(e, flush=True)
                malas += 1
    sys.exit(1 if malas else 0)
