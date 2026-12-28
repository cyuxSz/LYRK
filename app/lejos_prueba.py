"""Comprueba que las imágenes que no se ven no ocupan memoria y que llegan al acercarse. Uso: python lejos_prueba.py lyrk.exe

Usa una carpeta de usuario temporal: no toca los lienzos de la cuenta."""
import json, sys, tempfile, time
from pathlib import Path
from PIL import Image
from imagen_prueba import CLOSE, ROSA, VERDE, hay
from tablero_prueba import arrastrar, memoria
from ventana_prueba import abrir, comprueba, espera, u

LEJOS = 60


def caso(lejos):
    """Una hoja a la vista y `lejos` más a unas pantallas de distancia. Devuelve los MB en reposo, antes y después de ir a verlas."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as casa:
        lienzo = Path(casa, "Documents", "LYRK", "lienzo.json")
        arte = lienzo.parent / "recursos"
        arte.mkdir(parents=True)
        Image.new("RGB", (480, 480), VERDE).save(arte / "a.png")
        ficha = lambda id, x, y, hoja: dict(id=id, shape=0, color=0, x=x, y=y, title=f"H{id}", body="", kind="nota", sheet=f"recursos/{hoja}.png", needs=[], sets=[])
        tarjetas = [ficha(1, 300, 200, "a")]
        for n in range(lejos):
            Image.new("RGB", (480, 480), ROSA).save(arte / f"b{n}.png")
            tarjetas.append(ficha(n + 2, 6000 + n % 10 * 250, 100 + n // 10 * 170, f"b{n}"))
        lienzo.write_text(json.dumps(dict(formato=2, siguiente=lejos + 2, cables=[], tarjetas=tarjetas)), "utf-8")
        p, h = abrir(casa)
        try:
            espera("la hoja que se ve", lambda: hay(h, VERDE))
            antes = despues = memoria(p)
            if lejos:
                # Del fondo vacío, hacia la izquierda.
                for _ in range(7):
                    arrastrar(h, (1150, 700), (300, 700))
                    time.sleep(0.3)
                espera("las hojas que estaban lejos", lambda: hay(h, ROSA))
                comprueba(not hay(h, VERDE), "la primera quedó fuera de la vista")
                despues = memoria(p)
                for _ in range(7):
                    arrastrar(h, (300, 700), (1150, 700))
                    time.sleep(0.3)
                espera("la primera al regresar", lambda: hay(h, VERDE))
            u.PostMessageW(h, CLOSE, 0, 0)
            comprueba(p.wait(20) == 0, "cierra bien")
            return antes, despues
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()


if __name__ == "__main__":
    sola, _ = caso(0)
    antes, despues = caso(LEJOS)
    print(f"Una hoja {sola:.1f} MB; con {LEJOS} más lejos {antes:.1f} MB; al verlas {despues:.1f} MB", flush=True)
    # Cada una ocupa cerca de 1 MB ya abierta.
    comprueba(antes - sola <= 12, "las hojas que no se ven no ocupan memoria")
    comprueba(despues - antes >= 20, "la prueba sí distingue cuándo se leen")
