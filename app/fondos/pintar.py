"""Pinta los fondos de los temas en pixel art. Uso: python pintar.py (deja los PNG en app/c)."""
import math
import pathlib
import random

import numpy as np
from PIL import Image, ImageDraw

W, H = 480, 300
OUT = pathlib.Path(__file__).resolve().parent.parent / "c"
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def noise(seed, cell):
    """Ruido suave entre 0 y 1 con manchas de `cell` píxeles."""
    r = np.random.default_rng(seed)
    g = r.random((H // cell + 3, W // cell + 3))
    y, x = np.mgrid[0:H, 0:W] / cell
    i, j = y.astype(int), x.astype(int)
    v, u = y - i, x - j
    v, u = v * v * (3 - 2 * v), u * u * (3 - 2 * u)
    return (g[i, j] * (1 - u) + g[i, j + 1] * u) * (1 - v) + (g[i + 1, j] * (1 - u) + g[i + 1, j + 1] * u) * v


def steps(value, colors):
    """Convierte 0..1 en una paleta corta; entre dos colores intercala píxeles."""
    y, x = np.mgrid[0:H, 0:W]
    at = np.clip(value, 0, 0.999) * (len(colors) - 1)
    k = at.astype(int) + ((at % 1) > BAYER[y % 4, x % 4])
    return Image.fromarray(np.array([rgb(c) for c in colors], np.uint8)[k])


def edges():
    """0 en el centro y 1 en las esquinas: el dibujo no estorba a las tarjetas."""
    y, x = np.mgrid[0:H, 0:W]
    return np.clip(np.hypot((x - W / 2) / (W / 2), (y - H / 2) / (H / 2)) - 0.42, 0, 1)


def star(d, x, y, n, color, core):
    d.line((x - n, y, x + n, y), fill=color)
    d.line((x, y - n, x, y + n), fill=color)
    d.rectangle((x - n // 3, y - n // 3, x + n // 3, y + n // 3), fill=core)


def sky():
    cloud = noise(4, 90) * 0.55 + noise(5, 38) * 0.3 + noise(6, 14) * 0.15
    im = steps(np.clip((cloud - 0.36) * 2.6, 0, 1) * np.clip(edges() * 1.9, 0, 1), ["11122e", "11122e", "1a1a40", "262251", "352a63", "47336f"])
    d = ImageDraw.Draw(im)
    r = random.Random(8)
    for _ in range(150):
        im.putpixel((r.randrange(W), r.randrange(H)), rgb(r.choice(["59609a", "59609a", "8b93c9", "d5dafa"])))
    for cx, cy, a, b, turn in [(104, 62, 27, 9, -0.5), (74, 226, 15, 7, -0.45), (398, 236, 19, 8, 0.4)]:
        for i in range(420):
            t = r.random() ** 0.7
            w = t * 5.5 + (i % 2) * math.pi + r.gauss(0, 0.16)
            u, v = math.cos(w) * a * t, math.sin(w) * b * t
            x, y = cx + u * math.cos(turn) - v * math.sin(turn), cy + u * math.sin(turn) + v * math.cos(turn)
            im.putpixel((int(x) % W, int(y) % H), rgb("f3d9b0" if t < 0.25 else "a98bd0" if t < 0.6 else "6a5aa8"))
    for x, y, n, c in [(38, 26, 5, "9a8fe0"), (452, 44, 4, "c39bea"), (42, 262, 5, "f0c98a"), (300, 20, 3, "9fc3ff"), (440, 158, 3, "9fc3ff"), (190, 282, 3, "c39bea"), (24, 128, 2, "9fc3ff")]:
        star(d, x, y, n, rgb(c), rgb("fff4dc"))
    return im


def garden():
    y, x = np.mgrid[0:H, 0:W]
    im = steps(np.clip(0.15 + 0.55 * y / H + 0.35 * noise(3, 150) - 0.25 * (1 - x / W), 0, 1), ["e4f1cd", "d3e9c0", "c2e0b5", "b0d6ab"])
    d = ImageDraw.Draw(im)
    r = random.Random(5)
    dark, mid, light = rgb("2f5a35"), rgb("4f8a48"), rgb("86b95d")

    def leaf(px, py, a, n):
        for fat, color in ((1.0, dark), (0.72, mid)):
            side = []
            for s in (1, -1):
                ts = [i / 8 for i in range(9)]
                part = [(px + math.cos(a) * n * t - math.sin(a) * s * math.sin(math.pi * t) * n * 0.3 * fat, py + math.sin(a) * n * t + math.cos(a) * s * math.sin(math.pi * t) * n * 0.3 * fat) for t in ts]
                side += part if s == 1 else part[::-1]
            d.polygon(side, fill=color)
        d.line((px, py, px + math.cos(a) * n * 0.8, py + math.sin(a) * n * 0.8), fill=light)

    def flower(px, py, color):
        for k in range(5):
            a = k * math.tau / 5 - 1.57
            ex, ey = px + math.cos(a) * 3.4, py + math.sin(a) * 3.4
            d.ellipse((ex - 2.6, ey - 2.6, ex + 2.6, ey + 2.6), fill=rgb(color), outline=rgb("5b4a63"))
        d.rectangle((px - 1, py - 1, px + 1, py + 1), fill=rgb("f0b440"))

    def vine(p0, p1, p2, p3, fat, every, blooms=()):
        pts = []
        for i in range(161):
            t, u = i / 160, 1 - i / 160
            pts.append(tuple(u ** 3 * p0[k] + 3 * u * u * t * p1[k] + 3 * u * t * t * p2[k] + t ** 3 * p3[k] for k in (0, 1)))
        for i in range(every, 158, every):
            (ax, ay), (bx, by) = pts[i - 1], pts[i + 1]
            leaf(*pts[i], math.atan2(by - ay, bx - ax) + (0.95 if (i // every) % 2 else -0.95), r.uniform(12, 17))
        for grow, color, shift in ((1.0, dark, 0), (0.62, mid, 0), (0.24, light, -0.25)):
            for i, (px, py) in enumerate(pts):
                n = max(fat * (1 - 0.7 * i / 160) * grow, 0.5)
                d.ellipse((px - n, py - n + shift * fat, px + n, py + n + shift * fat), fill=color)
        for i, color in blooms:
            flower(*pts[i], color)

    vine((-6, 86), (50, 80), (52, 24), (76, -8), 5, 24)
    vine((-6, 50), (60, 70), (100, 40), (148, 6), 3.6, 20, [(118, "dfe6ff")])
    vine((20, 72), (44, 100), (6, 126), (16, 158), 2.6, 26, [(150, "dfe6ff")])
    vine((486, 78), (440, 70), (446, 26), (420, -8), 5, 24, [(70, "dfe6ff")])
    vine((484, 40), (430, 52), (400, 34), (366, 6), 3.4, 22, [(130, "d9b3ea")])
    vine((462, 66), (440, 96), (476, 116), (462, 146), 2.6, 26, [(150, "f2a08c")])
    vine((-6, 210), (40, 230), (30, 280), (66, 308), 5.4, 24, [(60, "d9b3ea")])
    vine((-6, 268), (60, 292), (100, 262), (150, 292), 3.8, 20, [(96, "dfe6ff"), (152, "f2a08c")])
    vine((486, 196), (442, 216), (470, 262), (416, 308), 5.2, 24, [(60, "f2a08c")])
    vine((484, 262), (436, 250), (410, 296), (360, 290), 3.6, 20, [(120, "f0b440")])
    for lx, ly, a in [(196, 34, 0.6), (300, 26, 2.4), (402, 92, 0.9), (96, 196, 2.2), (246, 284, 0.4)]:
        leaf(lx, ly, a, 10)
    for _ in range(16):
        star(d, r.randrange(20, W - 20), r.randrange(20, H - 20), r.choice([1, 1, 2]), rgb("f7fbdc"), rgb("ffffff"))
    return im


def circuit():
    im = steps(np.clip(edges() * 0.8, 0, 1), ["12122b", "141231", "1b1238"])
    d = ImageDraw.Draw(im)
    teal, rose, chip = rgb("1f5c74"), rgb("7a2c66"), rgb("1b3350")

    def trace(points, color, end=True):
        d.line(points, fill=color)
        if end:
            x, y = points[-1]
            d.rectangle((x - 2, y - 2, x + 2, y + 2), outline=color, fill=rgb("12122b"))

    d.rectangle((44, 30, 68, 54), fill=chip, outline=rgb("2f7f96"))
    d.rectangle((48, 34, 64, 50), outline=teal)
    for k in range(4):
        n = 34 + k * 5
        trace([(44, n), (30 - k * 4, n), (18 - k * 4, n + 12), (-2, n + 12)], teal, False)
        trace([(68, n), (82 + k * 6, n), (92 + k * 6, n + 10), (118 + k * 12, n + 10)], teal)
        trace([(48 + k * 5, 54), (48 + k * 5, 66 + k * 7), (40 + k * 5, 74 + k * 7), (40 + k * 5, 92 + k * 9)], rose if k == 2 else teal)
    for k in range(4):
        trace([(482, 262 - k * 7), (440 - k * 6, 262 - k * 7), (424 - k * 6, 278 - k * 7), (392 - k * 14, 278 - k * 7)], rose if k == 1 else teal)
        trace([(-2, 292 - k * 7), (40 + k * 6, 292 - k * 7), (54 + k * 6, 278 - k * 7), (78 + k * 14, 278 - k * 7)], rose if k == 3 else teal)
        if k < 3:
            trace([(410 + k * 8, -2), (410 + k * 8, 18 + k * 5), (422 + k * 8, 30 + k * 5), (450 + k * 7, 30 + k * 5)], rose if k == 0 else teal)
    return im


def dots():
    im = Image.new("RGB", (416, 416), rgb("f3f4f6"))
    d = ImageDraw.Draw(im)
    for y in range(26, 416, 52):
        for x in range(26, 416, 52):
            d.ellipse((x - 2, y - 2, x + 1, y + 1), fill=rgb("b9bdc7"))
    return im


if __name__ == "__main__":
    for n, paint in enumerate((sky, garden, circuit, dots)):
        paint().quantize(64, dither=Image.Dither.NONE).convert("RGB").save(OUT / f"fondo{n}.png", optimize=True)
