"""Convierte una hoja generada (píxeles 'dibujados', fondo liso) en pixel art real: PNG transparente + JSON.
Uso: python limpiar.py entrada.jpg salida [--cuadros 4] [--colores 24] [--accion espera] [--ms 160]"""
import argparse, json, pathlib
import numpy as np
from PIL import Image

def paso_rejilla(a, solido):
    """Tamaño del píxel dibujado: el paso cuyos bordes coinciden mejor con los cambios de color de la imagen."""
    pasos = []
    for eje in (0, 1):
        d = np.abs(np.diff(a.astype(int), axis=eje)).sum(2) * np.minimum(solido, np.roll(solido, -1, eje))[tuple(slice(0, -1) if e == eje else slice(None) for e in (0, 1))]
        p = d.sum(1 - eje).astype(float); p -= p.mean(); n = len(p); x = np.arange(n)
        mejor = max(np.arange(3, 24, 0.02), key=lambda t: abs((p * np.exp(2j * np.pi * x / t)).sum()) * (1 if t >= 4 else .8))
        fase = (np.angle((p * np.exp(2j * np.pi * x / mejor)).sum()) / (2 * np.pi) * mejor + 1) % mejor
        pasos.append((mejor, fase))
    return pasos

def reducir(p, n):
    """Junta de dos en dos los colores más parecidos. Los detalles pequeños y distintos (ojos, hebillas) sobreviven."""
    grupos, donde = np.unique(p // 8, axis=0, return_inverse=True); donde = donde.ravel()
    peso = np.bincount(donde).astype(float); col = np.stack([np.bincount(donde, p[:, k]) / peso for k in range(3)], 1)
    quien = np.arange(len(col)); vivos = list(range(len(col))); k = np.array([.55, .77, .33])
    while len(vivos) > n:
        c = col[vivos] * k; w = peso[vivos]; d = ((c[:, None] - c[None]) ** 2).sum(2) * np.sqrt(np.minimum(w[:, None], w[None]))
        np.fill_diagonal(d, np.inf); i, j = np.unravel_index(d.argmin(), d.shape); a, b = vivos[i], vivos[j]
        col[a] = (col[a] * peso[a] + col[b] * peso[b]) / (peso[a] + peso[b]); peso[a] += peso[b]; quien[quien == b] = a; vivos.pop(j)
    return np.rint(col[quien[donde]]).astype(np.uint8)

def main():
    q = argparse.ArgumentParser(); q.add_argument("entrada"); q.add_argument("salida")
    q.add_argument("--cuadros", type=int, default=4); q.add_argument("--colores", type=int, default=24)
    q.add_argument("--accion", default="espera"); q.add_argument("--ms", type=int, default=160); o = q.parse_args()
    a = np.asarray(Image.open(o.entrada).convert("RGB")); alto, ancho = a.shape[:2]
    esquinas = np.array([a[2, 2], a[2, -3], a[-3, 2], a[-3, -3]]).astype(int)
    if np.ptp(esquinas, axis=0).max() > 40: raise SystemExit("El fondo no es liso: vuelve a generar la imagen.")
    fondo = np.median(esquinas, axis=0); solido = np.abs(a - fondo).sum(2) > 150
    (py, fy), (px, fx) = paso_rejilla(a, solido)
    if abs(py - px) > .35: raise SystemExit(f"Rejilla dudosa ({px:.2f} x {py:.2f}): vuelve a generar la imagen.")
    # Si el lienzo entero mide un número exacto de píxeles dibujados (256x144, por ejemplo), esa es la rejilla.
    nx, ny = round(ancho / px), round(alto / py)
    if abs(ancho / nx - px) < .04 and abs(alto / ny - py) < .04: px, py, fx, fy = ancho / nx, alto / ny, 0, 0
    ys, xs = fy + py * np.arange(int((alto - fy) / py + .01)), fx + px * np.arange(int((ancho - fx) / px + .01))
    # Mediana del centro de cada celda: evita los bordes borrosos del JPG.
    c = np.zeros((len(ys), len(xs), 3), int); m = np.zeros((len(ys), len(xs)), bool)
    for i, y in enumerate(ys):
        for j, x in enumerate(xs):
            s = (slice(int(round(y + py * .25)), max(int(round(y + py * .75)), int(round(y + py * .25)) + 1)), slice(int(round(x + px * .25)), max(int(round(x + px * .75)), int(round(x + px * .25)) + 1)))
            c[i, j] = np.median(a[s].reshape(-1, 3), axis=0); m[i, j] = solido[s].mean() > .5
    # Celdas del borde teñidas por el fondo magenta: toman el color de su vecina más oscura.
    tinte = m & (np.minimum(c[..., 0], c[..., 2]) - c[..., 1] > 60) & (c[..., 2] > c[..., 0] * .55)
    for i, j in zip(*np.nonzero(tinte)):
        v = [(y, x) for y in range(max(0, i - 1), min(m.shape[0], i + 2)) for x in range(max(0, j - 1), min(m.shape[1], j + 2)) if m[y, x] and not tinte[y, x]]
        if v: c[i, j] = c[min(v, key=lambda q: c[q].sum())]
        else: m[i, j] = False
    # Cuadros: huecos verticales vacíos entre figuras.
    llenas = m.any(0); cortes = np.flatnonzero(np.diff(np.r_[0, llenas.astype(int), 0])); tramos = [list(t) for t in cortes.reshape(-1, 2)]
    while len(tramos) > o.cuadros:
        k = min(range(len(tramos) - 1), key=lambda i: tramos[i + 1][0] - tramos[i][1]); tramos[k][1] = tramos.pop(k + 1)[1]
    if len(tramos) != o.cuadros: raise SystemExit(f"Se pidieron {o.cuadros} cuadros y se ven {len(tramos)}.")
    filas = np.flatnonzero(m.any(1)); y0, y1 = filas[0], filas[-1] + 1
    # Ancla: centro de los pies, para que el cuerpo no salte entre cuadros.
    def pies(t):
        z = m[y0:y1, t[0]:t[1]]; b = np.flatnonzero(z.any(1))[-1]; p = np.flatnonzero(z[max(0, b - 2):b + 1].any(0)); return t[0] + (p[0] + p[-1] + 1) // 2
    anclas = [pies(t) for t in tramos]
    izq = max(x - t[0] for x, t in zip(anclas, tramos)) + 1; der = max(t[1] - x for x, t in zip(anclas, tramos)) + 1
    w, h = int(izq + der), int(y1 - y0 + 2)
    hoja = np.zeros((h, w * o.cuadros, 4), np.uint8)
    for n, (t, x) in enumerate(zip(tramos, anclas)):
        d = n * w + izq - (x - t[0]); z = m[y0:y1, t[0]:t[1]]; b = np.flatnonzero(z.any(1))[-1] + 1; yb = h - 1 - b
        hoja[yb:yb + b, d:d + z.shape[1], :3] = c[y0:y0 + b, t[0]:t[1]]; hoja[yb:yb + b, d:d + z.shape[1], 3] = z[:b] * 255
    op = hoja[..., 3] > 0
    hoja[op, :3] = reducir(hoja[op][:, :3], o.colores); hoja[~op] = 0
    s = pathlib.Path(o.salida); Image.fromarray(hoja).save(s.with_suffix(".png"))
    datos = {"version": 1, "imagen": s.with_suffix(".png").name, "cuadro": {"ancho": w, "alto": h}, "ancla": {"x": int(izq), "y": 1},
             "acciones": [{"nombre": o.accion, "desde": 0, "cuadros": o.cuadros, "ms": o.ms, "repetir": True}],
             "paleta": sorted({"#%02x%02x%02x" % tuple(p[:3]) for p in hoja[op]})}
    s.with_suffix(".json").write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"rejilla {px:.2f} x {py:.2f} · {o.cuadros} cuadros de {w}x{h} · {len(datos['paleta'])} colores")
if __name__ == "__main__": main()
