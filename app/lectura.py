import ctypes, json, sys, tempfile, time, struct, math
from ctypes import wintypes as w
from pathlib import Path
from PIL import Image, ImageGrab
from ventana_prueba import abrir, u
MAPA = {'.': None, 'k': (38, 28, 60), 'p': (244, 200, 170), 'h': (232, 122, 92), 'c': (70, 160, 170), 'd': (40, 104, 124), 'y': (255, 213, 138), 'b': (92, 62, 60)}
A = """......kkkk......
....kkhhhhkk....
...khhhhhhhhk...
..khhhhhhhhhhk..
..khhppppppphk..
..khpkpppkpphk..
..khpppppppphk..
...kpppkkpppk...
....kkppppkk....
...kcyyyyyyck...
..kccccyycccck..
.kpkccccccckpk..
.kpkccccccckpk..
..kkddddddddk...
...kddkkkddk....
...kbbk.kbbk....""".splitlines()
def cuadro(n):
    i = Image.new('RGBA', (16, 18))
    for y, f in enumerate(A):
        for x, c in enumerate(f):
            if MAPA[c]: i.putpixel((x, y + (n if y < 13 else 1)), MAPA[c] + (255,))
    if n: 
        for x in range(3, 13):
            if not i.getpixel((x, 13))[3] : pass
    return i
def glb(ruta):
    # Un cristal de ocho caras.
    v = [(0, 1.3, 0), (0, -1.3, 0)] + [(math.cos(a * math.pi / 3) * .7, 0, math.sin(a * math.pi / 3) * .7) for a in range(6)]
    t = []
    for a in range(6): t += [(0, 2 + (a + 1) % 6, 2 + a), (1, 2 + a, 2 + (a + 1) % 6)]
    pos = nor = b''
    for tri in t:
        p = [v[i] for i in tri]; e = [[p[k][j] - p[0][j] for j in range(3)] for k in (1, 2)]
        n = [e[0][1]*e[1][2]-e[0][2]*e[1][1], e[0][2]*e[1][0]-e[0][0]*e[1][2], e[0][0]*e[1][1]-e[0][1]*e[1][0]]; l = math.sqrt(sum(x*x for x in n))
        for q in p: pos += struct.pack('<3f', *q); nor += struct.pack('<3f', *(x / l for x in n))
    c = len(t) * 3
    j = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)], meshes=[dict(primitives=[dict(attributes=dict(POSITION=0, NORMAL=1), material=0)])],
        materials=[dict(pbrMetallicRoughness=dict(baseColorFactor=[1, .72, .3, 1], metallicFactor=0, roughnessFactor=.6))],
        accessors=[dict(bufferView=0, componentType=5126, count=c, type='VEC3', min=[-.7, -1.3, -.7], max=[.7, 1.3, .7]), dict(bufferView=1, componentType=5126, count=c, type='VEC3')],
        bufferViews=[dict(buffer=0, byteOffset=0, byteLength=len(pos)), dict(buffer=0, byteOffset=len(pos), byteLength=len(nor))], buffers=[dict(byteLength=len(pos) + len(nor))])
    s = json.dumps(j).encode(); s += b' ' * (-len(s) % 4); d = pos + nor
    ruta.write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(d)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(d), b'BIN\0') + d)
def t(id, x, y, titulo, texto='', kind='nota', color=0, sheet='', needs=(), sets=()):
    return dict(id=id, shape=0, color=color, x=x, y=y, title=titulo, body=texto, kind=kind, sheet=sheet, needs=list(needs), sets=list(sets))
R = lambda v, op, n: dict(v=v, op=op, n=n)
C0, C1, C2, C3 = 190, 470, 750, 1030
tarjetas = [
    t(1, C0, 70, 'Nara', kind='personaje', color=6, sheet='recursos/nara.png'),
    t(2, C1, 70, '¿Quién cuida el faro?', 'La luz lleva tres noches apagada.', 'dialogo', 1),
    t(3, C2, 70, 'La puerta', 'Está cerrada. ¿Qué hace Nara?', 'decision', 3),
    t(4, C3, 70, 'Abrir', 'La llave gira despacio.', 'dialogo', 2, needs=[R('llave', '>=', 1)]),
    t(5, C3, 270, 'Buscar en la playa', 'Algo brilla entre las rocas.', 'dialogo', 1, sets=[R('llave', '=', 1)]),
    t(6, C2, 470, 'El cristal del faro', '', 'nota', 4, sheet='recursos/cristal.glb'),
    t(7, C1, 300, 'Notas del mundo', '', 'nota', 5, sheet='recursos/mundo.md'),
]
cables = [dict(a=a, b=b) for a, b in ((1, 2), (2, 3), (3, 4), (3, 5))]
def foto(h, n):
    r = w.RECT(); u.GetWindowRect(h, ctypes.byref(r)); d = ctypes.WinDLL('dwmapi')
    d.DwmGetWindowAttribute(h, 9, ctypes.byref(r), 16)
    ImageGrab.grab((r.left, r.top, r.right, r.bottom)).convert('RGB').save(f'fotos/{n}.png'); print('foto', n, r.left, r.top, r.right, r.bottom, flush=True)
def tocar(h, x, y):
    for m, b in ((0x200, 0), (0x201, 1), (0x202, 0)): u.PostMessageW(h, m, b, y << 16 | x); time.sleep(.1)
    time.sleep(1)
Path('fotos').mkdir()
for tema in ('constelacion', 'jardin', 'esquema'):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as casa:
        d = Path(casa, 'Documents', 'LYRK'); (d / 'recursos').mkdir(parents=True)
        hoja = Image.new('RGBA', (32, 18)); hoja.paste(cuadro(0), (0, 0)); hoja.paste(cuadro(1), (16, 0)); hoja.save(d / 'recursos/nara.png')
        (d / 'recursos/nara.json').write_text(json.dumps(dict(cuadro=dict(ancho=16, alto=18), acciones=[dict(nombre='espera', desde=0, cuadros=2, ms=600, repetir=True)])), 'utf-8')
        glb(d / 'recursos/cristal.glb'); (d / 'recursos/mundo.md').write_text('# La isla\n\nUn faro, una playa y un pueblo que ya no enciende velas.\n\nLa marea sube cada noche.\n', 'utf-8')
        (d / 'tema.txt').write_text(tema); (d / 'lienzo.json').write_text(json.dumps(dict(formato=3, siguiente=20, cables=cables, tarjetas=tarjetas)), 'utf-8')
        p, h = abrir(casa)
        try:
            u.SetWindowPos(h, None, 60, 40, 1296, 808, 4); time.sleep(4); foto(h, tema + '-0')
            tocar(h, 305, 20); foto(h, tema + '-revisar'); tocar(h, 305, 20)
            tocar(h, 370, 20); foto(h, tema + '-recorrer')
        finally: p.kill(); p.wait()
