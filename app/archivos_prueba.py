"""Un documento, un modelo 3D y el buscador en la ventana real. Uso: python archivos_prueba.py lyrk.exe [carpeta para capturas]

Usa una carpeta de usuario temporal: no toca los lienzos de la cuenta."""
import json, struct, sys, tempfile, time
from pathlib import Path
from imagen_prueba import foto
from ventana_prueba import CHAR, KEYDOWN, abrir, comprueba, espera, u, ventana

CLOSE, MOVE, DOWN, UP = 0x10, 0x200, 0x201, 0x202


def tocar(h, x, y):
    for m, b in ((MOVE, 0), (DOWN, 1), (UP, 0)):
        u.PostMessageW(h, m, b, y << 16 | x)
        time.sleep(0.1)
    time.sleep(0.6)


def cubo():
    """Un cubo verde en GLB, sin índices."""
    v = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    caras = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    datos = b"".join(struct.pack("<3f", *v[i]) for a, b, c, d in caras for i in (a, b, c, a, c, d))
    texto = json.dumps(dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)],
                            meshes=[dict(primitives=[dict(attributes=dict(POSITION=0), material=0)])], materials=[dict(pbrMetallicRoughness=dict(baseColorFactor=[0, 1, 0, 1]))],
                            accessors=[dict(bufferView=0, componentType=5126, count=36, type="VEC3")], bufferViews=[dict(buffer=0, byteLength=len(datos))], buffers=[dict(byteLength=len(datos))])).encode()
    texto += b" " * (-len(texto) % 4)
    return struct.pack("<3I2I", 0x46546C67, 2, 28 + len(texto) + len(datos), len(texto), 0x4E4F534A) + texto + struct.pack("<2I", len(datos), 0x004E4942) + datos


def verdes(h):
    """Los píxeles verdes puros que se ven: cuántos de cada tono."""
    return {c: n for n, c in foto(h).getcolors(1 << 24) if c[0] == 0 and c[2] == 0 and c[1] > 60}


def cambios(vistas):
    """Cuántas veces una foto salió distinta de la anterior. El cubo se ve igual cada 90°, o sea cada 0.9 segundos: contar vistas distintas
    fallaría aunque gire, porque con una foto cada 0.3 segundos solo hay tres."""
    return sum(a != b for a, b in zip(vistas, vistas[1:]))


def muchos():
    """Ocho modelos piden más cuadros de los que guarda la ventana: seis giran y dos se quedan quietos, pero ninguno desaparece."""
    lugares = [(x, y) for y in (120, 300) for x in (200, 440, 680, 920)]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as casa:
        lienzo = Path(casa, "Documents", "LYRK", "lienzo.json")
        (lienzo.parent / "recursos").mkdir(parents=True)
        for n in range(8):
            (lienzo.parent / "recursos" / f"{n}.glb").write_bytes(cubo())
        lienzo.write_text(json.dumps(dict(formato=2, siguiente=9, cables=[], tarjetas=[
            dict(id=n + 1, shape=0, color=0, x=x, y=y, title=f"M{n}", body="", kind="nota", sheet=f"recursos/{n}.glb", needs=[], sets=[]) for n, (x, y) in enumerate(lugares)])), "utf-8")
        p, h = abrir(casa)
        try:
            def tarjetas():
                imagen = foto(h)
                verde = lambda c: c[0] == 0 and c[2] == 0 and c[1] > 60
                return [tuple(sorted((c, n) for n, c in imagen.crop((x, y, x + 110, y + 130)).getcolors(1 << 24) if verde(c))) for x, y in lugares]
            espera("que giren seis", lambda: sum(a != b for a, b in zip(tarjetas(), time.sleep(0.5) or tarjetas())) >= 6)
            vistas = [time.sleep(0.2) or tarjetas() for _ in range(20)]
            foto(h, "13-muchos")
            comprueba(all(sum(n for _, n in t) > 100 for v in vistas for t in v), "con ocho modelos ninguno desaparece")
            comprueba(sum(cambios([v[n] for v in vistas]) > 3 for n in range(8)) == 6, "seis giran y dos se quedan quietos")
            # Al borrar uno que gira queda lugar para uno de los quietos.
            tocar(h, lugares[0][0] + 160, lugares[0][1] + 100)
            u.PostMessageW(h, KEYDOWN, 0x2E, 1)
            espera("que se borre", lambda: not tarjetas()[0])
            espera("que uno quieto empiece a girar", lambda: sum(a != b for a, b in zip(tarjetas(), time.sleep(0.5) or tarjetas())) >= 6)
            comprueba(True, "al quedar lugar, un modelo quieto vuelve a girar")
            u.PostMessageW(h, CLOSE, 0, 0)
            comprueba(p.wait(20) == 0, "cierra bien")
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()


muchos()
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as casa:
    lienzo = Path(casa, "Documents", "LYRK", "lienzo.json")
    arte = lienzo.parent / "recursos"
    arte.mkdir(parents=True)
    (arte / "cubo.glb").write_bytes(cubo())
    (arte / "ideas.md").write_text("# El viaje\n\nLlegan al pueblo de noche.\nSuena una canción.\n", "utf-8")
    ficha = lambda id, x, titulo, archivo: dict(id=id, shape=0, color=0, x=x, y=300, title=titulo, body="", kind="nota", sheet=archivo, needs=[], sets=[])
    lienzo.write_text(json.dumps(dict(formato=2, siguiente=3, cables=[], tarjetas=[ficha(1, 250, "Casco", "recursos/cubo.glb"), ficha(2, 520, "Ideas", "recursos/ideas.md")])), "utf-8")
    p, h = abrir(casa)
    try:
        espera("el modelo", lambda: sum(verdes(h).values()) > 400)
        vistos = []
        for _ in range(8):
            vistos.append(tuple(sorted(verdes(h).items())))
            time.sleep(0.25)
        comprueba(cambios(vistos) > 3, "el modelo gira en su tarjeta")
        foto(h, "10-archivos")
        tocar(h, 801, 672)  # La lupa.
        caja = espera("el campo del buscador", lambda: ventana(p.pid, "TallerTexto"))
        campo = u.FindWindowExW(caja, None, "EDIT", None)
        for c in "cancion":
            u.PostMessageW(campo, CHAR, ord(c), 1)
        time.sleep(0.3)
        u.PostMessageW(campo, KEYDOWN, 13, 1)
        espera("que se cierre el campo", lambda: not ventana(p.pid, "TallerTexto"))
        time.sleep(0.6)
        foto(h, "11-buscador")
        tocar(h, 520, 140)
        foto(h, "12-encontrada")
        u.PostMessageW(h, CLOSE, 0, 0)
        comprueba(p.wait(20) == 0, "cierra bien")
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()
