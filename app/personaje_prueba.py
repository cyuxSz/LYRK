"""Cerrar Lyrk mientras se crea un personaje, con un generador falso: no usa Antigravity ni gasta cuota.
Uso: python personaje_prueba.py lyrk.exe

Usa carpetas temporales: no toca los lienzos de la cuenta."""
import ctypes, json, shutil, sys, tempfile, time
from ctypes import wintypes as w
from pathlib import Path
from ventana_prueba import COMMAND, QUERY, abrir, comprueba, espera, u, ventana

CLOSE, MOVE, DOWN, UP = 0x10, 0x200, 0x201, 0x202
SI, NO = 6, 7
# Late cada décima mientras vive y termina cuando aparece el archivo «termina».
FALSO = '''import json, pathlib, sys, time
from PIL import Image
d = pathlib.Path(sys.argv[2]); d.mkdir(parents=True, exist_ok=True)
accion = sys.argv[sys.argv.index("--accion") + 1]
casa = d.parent.parent
while not (casa / "termina").exists():
    (casa / "late").write_text(str(time.time()))
    time.sleep(0.1)
Image.new("RGBA", (64, 24), (0, 200, 0, 255)).save(d / f"{accion}.png")
(d / f"{accion}.json").write_text(json.dumps({"cuadro": {"ancho": 16, "alto": 24}, "acciones": [{"nombre": accion, "desde": 0, "cuadros": 4, "ms": 160, "repetir": True}]}))
'''


def crear(p, h, lienzo):
    """Selecciona el personaje y toca «Crear con IA», el quinto botón de la izquierda."""
    r = w.RECT()
    u.GetClientRect(h, ctypes.byref(r))
    for x, y in ((460, 300), (83, (r.bottom - 202) // 2 + 8 + 4 * 38 + 17)):
        for m, b in ((MOVE, 0), (DOWN, 1), (UP, 0)):
            u.PostMessageW(h, m, b, y << 16 | x)
            time.sleep(0.1)
        time.sleep(0.6)
    espera("que empiece el generador", lambda: (lienzo.parent / "late").exists())


def vive(lienzo):
    antes = (lienzo.parent / "late").read_text()
    time.sleep(1)
    return (lienzo.parent / "late").read_text() != antes


def pregunta(p):
    return espera("la pregunta", lambda: p.poll() is not None and sys.exit("MAL: se cerró sin preguntar") or ventana(p.pid, "#32770"), 10)


def contestar(p, aviso, que):
    u.PostMessageW(aviso, COMMAND, que, 0)
    espera("que se cierre la pregunta", lambda: p.poll() is not None or not ventana(p.pid, "#32770"))


def esperar(p, h, lienzo):
    crear(p, h, lienzo)
    u.PostMessageW(h, CLOSE, 0, 0)
    contestar(p, pregunta(p), NO)
    time.sleep(1)
    comprueba(p.poll() is None and vive(lienzo), "«No» deja la app abierta y el personaje sigue")
    (lienzo.parent / "termina").touch()
    espera("que el personaje llegue a su tarjeta", lambda: "personajes/" in lienzo.read_text("utf-8"))
    u.PostMessageW(h, CLOSE, 0, 0)
    comprueba(p.wait(20) == 0, "cuando ya terminó, cierra sin preguntar")


def cerrar(p, h, lienzo):
    crear(p, h, lienzo)
    u.PostMessageW(h, CLOSE, 0, 0)
    contestar(p, pregunta(p), SI)
    comprueba(p.wait(20) == 0, "«Sí» cierra")
    comprueba(not vive(lienzo), "y cancela el generador")


def termina_mientras(p, h, lienzo):
    crear(p, h, lienzo)
    u.PostMessageW(h, CLOSE, 0, 0)
    aviso = pregunta(p)
    (lienzo.parent / "termina").touch()
    time.sleep(3)
    contestar(p, aviso, SI)
    comprueba(p.wait(20) == 0, "cierra")
    comprueba("personajes/" in lienzo.read_text("utf-8"), "si terminó mientras se preguntaba, el personaje no se pierde")


def apagar(p, h, lienzo):
    crear(p, h, lienzo)
    r = ctypes.c_size_t(99)
    comprueba(u.SendMessageTimeoutW(h, QUERY, 0, 0, 2, 5000, ctypes.byref(r)) and r.value == 0, "al apagar Windows pide esperar")
    contestar(p, pregunta(p), SI)
    comprueba(p.wait(20) == 0, "y al contestar cierra")


malas = 0
for prueba in (esperar, cerrar, termina_mientras, apagar):
    print("--", prueba.__name__, flush=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as casa:
        # La app busca el generador junto a ella: aquí va el falso.
        app = Path(casa, "app")
        (app / "personajes").mkdir(parents=True)
        (app / "personajes" / "generar.py").write_text(FALSO, "utf-8")
        shutil.copy(sys.argv[1], app / "lyrk.exe")
        lienzo = Path(casa, "Documents", "LYRK", "lienzo.json")
        lienzo.parent.mkdir(parents=True)
        lienzo.write_text(json.dumps(dict(formato=2, siguiente=2, cables=[], tarjetas=[
            dict(id=1, shape=0, color=6, x=300, y=200, title="Lola", body="capa roja", kind="personaje", sheet="", needs=[], sets=[])])), "utf-8")
        antes, sys.argv[1] = sys.argv[1], str(app / "lyrk.exe")
        p = None
        try:
            p, h = abrir(casa)
            prueba(p, h, lienzo)
        except SystemExit as e:
            print(e, flush=True)
            malas += 1
        finally:
            sys.argv[1] = antes
            if p and p.poll() is None:
                p.kill()
                p.wait()
sys.exit(1 if malas else 0)
