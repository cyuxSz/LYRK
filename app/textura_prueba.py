"""Comprueba la textura de un GLB y mide la memoria privada de Lyrk en Windows."""
import ctypes, io, json, os, random, statistics, struct, subprocess, sys, tempfile, threading, time
from ctypes import wintypes as w
from pathlib import Path
from PIL import Image
from imagen_prueba import CLOSE, foto
from ventana_prueba import comprueba, espera, u, ventana

MB = 1024 * 1024


class Memoria(ctypes.Structure):
    # PROCESS_MEMORY_COUNTERS_EX
    _fields_ = [("cb", w.DWORD), ("fallos", w.DWORD)] + [
        (nombre, ctypes.c_size_t) for nombre in (
            "max_residente", "residente", "max_paginada", "paginada",
            "max_fija", "fija", "intercambio", "max_intercambio", "privada")]


medir = ctypes.WinDLL("psapi", use_last_error=True).GetProcessMemoryInfo
medir.argtypes = [w.HANDLE, ctypes.POINTER(Memoria), w.DWORD]
medir.restype = w.BOOL


def modelo(textura):
    datos = struct.pack("<12f6H8f", -1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0,
                        0, 1, 2, 0, 2, 3, 0, 1, 1, 1, 1, 0, 0, 0)
    vistas = [dict(buffer=0, byteOffset=offset, byteLength=largo)
              for offset, largo in [(0, 48), (48, 12), (60, 32)]]
    pintura = dict(baseColorFactor=[1, 1, 0.01, 1])
    cara = dict(attributes=dict(POSITION=0, TEXCOORD_0=2), indices=1, material=0)
    glb = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)],
               meshes=[dict(primitives=[cara])], materials=[dict(pbrMetallicRoughness=pintura)],
               bufferViews=vistas, accessors=[
                   dict(bufferView=0, componentType=5126, count=4, type="VEC3", min=[-1, -1, 0], max=[1, 1, 0]),
                   dict(bufferView=1, componentType=5123, count=6, type="SCALAR"),
                   dict(bufferView=2, componentType=5126, count=4, type="VEC2")])
    if textura:
        imagen = Image.new("RGB", (4096, 4096), (5, 255, 23))
        ruido = random.Random(7).randbytes(4096 * 1024 * 3)
        imagen.paste(Image.frombytes("RGB", (4096, 1024), ruido), (0, 0))
        png = io.BytesIO()
        imagen.save(png, "PNG")
        vistas.append(dict(buffer=0, byteOffset=len(datos), byteLength=png.tell()))
        datos += png.getvalue()
        pintura["baseColorTexture"] = dict(index=0)
        glb.update(textures=[dict(source=0)], images=[dict(bufferView=3, mimeType="image/png")])
    glb["buffers"] = [dict(byteLength=len(datos))]
    texto = json.dumps(glb).encode()
    texto += b" " * (-len(texto) % 4)
    datos += b"\0" * (-len(datos) % 4)
    return (struct.pack("<4sIII4s", b"glTF", 2, 28 + len(texto) + len(datos), len(texto), b"JSON")
            + texto + struct.pack("<I4s", len(datos), b"BIN\0") + datos)


def visible(h, textura):
    # El cuadrado liso es amarillo. La textura lo vuelve verde incluso a la sombra.
    verde = amarillo = 0
    for n, (r, g, b) in foto(h).getcolors(1 << 24):
        if g > 65 and g > 4 * b:
            if g > 5 * r:
                verde += n
            if abs(r - g) < 10:
                amarillo += n
    return verde > 400 if textura else amarillo > 400 and verde <= 400


def caso(textura):
    nombre = "Con textura" if textura else "Sin textura"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as casa:
        lienzo = Path(casa, "Documents", "LYRK", "lienzo.json")
        arte = lienzo.parent / "recursos"
        arte.mkdir(parents=True)
        (arte / "a.glb").write_bytes(modelo(textura))
        tarjeta = dict(id=1, shape=0, color=0, x=300, y=200, title="Modelo", body="", kind="nota",
                       sheet="recursos/a.glb", needs=[], sets=[])
        lienzo.write_text(json.dumps(dict(formato=2, siguiente=2, cables=[], tarjetas=[tarjeta])), "utf-8")
        muestras = []
        fin = threading.Event()

        def muestrear():
            m = Memoria(cb=ctypes.sizeof(Memoria))
            while not fin.is_set():
                if not medir(int(p._handle), ctypes.byref(m), m.cb):
                    muestras.append(None)
                    return
                muestras.append(m.privada)
                fin.wait(0.005)

        hilo = threading.Thread(target=muestrear)
        p = subprocess.Popen([os.path.abspath(sys.argv[1])], env={**os.environ, "USERPROFILE": casa})
        hilo.start()
        try:
            h = espera("la ventana", lambda: ventana(p.pid, "BloodUiWindowClass"), 60)
            espera(nombre, lambda: visible(h, textura), 60)
            foto(h, nombre)
            time.sleep(3)
            inicio = len(muestras)
            time.sleep(1)
            fin.set()
            hilo.join()
            comprueba(None not in muestras and len(muestras) > inicio, "se pudo medir la memoria privada")
            maxima, estable = max(muestras), statistics.median(muestras[inicio:])
            print(f"{nombre}, memoria privada máxima {maxima / MB:.2f} MB, estable {estable / MB:.2f} MB", flush=True)
            u.PostMessageW(h, CLOSE, 0, 0)
            comprueba(p.wait(20) == 0, "cierra bien")
            return maxima, estable
        finally:
            fin.set()
            hilo.join()
            if p.poll() is None:
                p.kill()
                p.wait()


if __name__ == "__main__":
    base, reposo = caso(False)
    # Unos 97 MB sin tarjeta gráfica. Al cambiar de Blood ya subió una vez a 145 sin que nada fallara.
    comprueba(reposo <= 120 * MB, "la app abierta usa hasta 120 MB")
    pico, estable = caso(True)
    comprueba(estable - reposo <= 16 * MB, "la textura añade hasta 16 MB estables")
    comprueba(pico - base <= 160 * MB, "la textura añade hasta 160 MB al máximo")
