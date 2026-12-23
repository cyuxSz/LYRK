"""Pone el icono y marca el ejecutable como app de ventana, sin consola. Uso: python acabado.py taller.exe"""
import ctypes, io, struct, sys
from PIL import Image, ImageDraw

def dibujo(n):
    k = 8; g = Image.new("RGBA", (n * k, n * k)); d = ImageDraw.Draw(g); u = n * k / 32
    d.rounded_rectangle([0, 0, 32 * u - 1, 32 * u - 1], 7 * u, fill="#1d2b45")
    d.line([(12 * u, 11 * u), (20 * u, 21 * u)], fill="#8fa3c2", width=int(2.4 * u))
    d.rounded_rectangle([5 * u, 6 * u, 16 * u, 15 * u], 2.5 * u, fill="#5b8def")
    d.rounded_rectangle([16 * u, 17 * u, 27 * u, 26 * u], 2.5 * u, fill="#d9b44a")
    return g.resize((n, n), Image.LANCZOS)

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.BeginUpdateResourceW.restype = ctypes.c_void_p
k32.UpdateResourceW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint16, ctypes.c_char_p, ctypes.c_uint32]
k32.EndUpdateResourceW.argtypes = [ctypes.c_void_p, ctypes.c_int]
h = k32.BeginUpdateResourceW(sys.argv[1], 0)
if not h: raise ctypes.WinError(ctypes.get_last_error())
tam = (16, 20, 24, 32, 48, 256)
grupo = struct.pack("<HHH", 0, 1, len(tam))
for i, n in enumerate(tam, 1):
    b = io.BytesIO(); dibujo(n).save(b, "PNG"); b = b.getvalue()
    if not k32.UpdateResourceW(h, 3, i, 1033, b, len(b)): raise ctypes.WinError(ctypes.get_last_error())
    grupo += struct.pack("<BBBBHHIH", n % 256, n % 256, 0, 0, 1, 32, len(b), i)
if not k32.UpdateResourceW(h, 14, 1, 1033, grupo, len(grupo)) or not k32.EndUpdateResourceW(h, 0): raise ctypes.WinError(ctypes.get_last_error())

# Blood no deja elegir el subsistema al enlazar: 3 es consola y 2 es ventana.
with open(sys.argv[1], "r+b") as f:
    f.seek(0x3C); campo = struct.unpack("<I", f.read(4))[0] + 0x5C
    f.seek(campo); actual = struct.unpack("<H", f.read(2))[0]
    if actual not in (2, 3): raise SystemExit(f"subsistema inesperado: {actual}")
    f.seek(campo); f.write(struct.pack("<H", 2))
