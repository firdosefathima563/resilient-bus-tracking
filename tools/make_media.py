"""Draws the app's videos, background pictures and icons with code.
They are original artwork, so there are no licence problems.
Needs Pillow and ffmpeg:   python tools/make_media.py
"""
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PUBLIC = Path(__file__).resolve().parent.parent / "frontend" / "public"
W, H, FPS, S = 1280, 720, 24, 2  # S = draw twice as large, then shrink (smooth edges)

INDIGO, VIOLET = (58, 12, 20), (128, 24, 40)          # deep maroon, maroon
TEAL, AMBER, GREEN, ORANGE = (232, 213, 175), (222, 168, 62), (34, 197, 94), (249, 115, 22)  # beige, gold
WHITE = (255, 255, 255)


def font(size):
    for name in ("DejaVuSans-Bold.ttf", "arialbd.ttf", "Arial Bold.ttf"):
        try:
            return ImageFont.truetype(name, size * S)
        except OSError:
            continue
    return ImageFont.load_default(size * S)


def background():
    small = Image.new("RGB", (2, 2))
    small.putdata([INDIGO, (110, 26, 40), (84, 18, 30), (142, 52, 44)])
    return small.resize((W * S, H * S), Image.BILINEAR)


BG = background()
ROUTE = [(80, 560), (260, 470), (420, 520), (590, 380), (760, 420), (930, 270), (1200, 220)]


def smooth(points, steps=60):
    """Catmull-Rom curve through the points."""
    p = [points[0]] + points + [points[-1]]
    out = []
    for i in range(1, len(p) - 2):
        for k in range(steps):
            t = k / steps
            out.append(tuple(0.5 * (2 * p[i][j] + (p[i + 1][j] - p[i - 1][j]) * t
                       + (2 * p[i - 1][j] - 5 * p[i][j] + 4 * p[i + 1][j] - p[i + 2][j]) * t * t
                       + (3 * p[i][j] - p[i - 1][j] - 3 * p[i + 1][j] + p[i + 2][j]) * t ** 3)
                       for j in (0, 1)))
    return out + [points[-1]]


CURVE = smooth(ROUTE)


def sc(*values):
    return [v * S for v in values]


def box(d, x0, y0, x1, y1, r, **kw):
    d.rounded_rectangle(sc(x0, y0, x1, y1), r * S, **kw)


def circle(d, x, y, r, **kw):
    d.ellipse(sc(x - r, y - r, x + r, y + r), **kw)


def text(d, x, y, words, size, fill=WHITE, anchor="mm"):
    d.text((x * S, y * S), words, font=font(size), fill=fill, anchor=anchor)


def draw_bus(d, x, y, k=1.0, ring=GREEN):
    circle(d, x, y, 52 * k, fill=WHITE, outline=ring, width=int(8 * k * S))
    box(d, x - 25 * k, y - 28 * k, x + 25 * k, y + 22 * k, 9 * k, fill=VIOLET)
    box(d, x - 18 * k, y - 20 * k, x + 18 * k, y - 1 * k, 4 * k, fill=(250, 240, 217))
    for dx in (-13, 13):
        circle(d, x + dx * k, y + 11 * k, 4.5 * k, fill=AMBER)
        box(d, x + (dx - 5) * k, y + 20 * k, x + (dx + 5) * k, y + 31 * k, 3 * k, fill=INDIGO)


def scene(progress, lost, clock):
    """The map: buildings, route, stops, tunnel and the moving bus."""
    img = BG.copy()
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(14):  # city blocks
        x = 30 + i * 93
        top = 610 + (i * 37) % 60
        box(d, x, top, x + 70, 730, 8, fill=(255, 255, 255, 22))
        for row in range(3):
            for col in range(3):
                on = (i + row * 2 + col) % 4 == 0
                box(d, x + 10 + col * 19, top + 14 + row * 22, x + 20 + col * 19,
                    top + 26 + row * 22, 2, fill=(251, 191, 36, 150 if on else 35))
    pts = [(a * S, b * S) for a, b in CURVE]
    d.line(pts, fill=(35, 6, 10, 190), width=26 * S, joint="curve")
    d.line(pts, fill=TEAL + (255,), width=10 * S, joint="curve")
    index = int(progress * (len(CURVE) - 1))
    if index > 1:
        d.line(pts[: index + 1], fill=AMBER + (255,), width=10 * S, joint="curve")
    for n in range(1, len(ROUTE) - 1):
        circle(d, *ROUTE[n], 14, fill=WHITE, outline=VIOLET, width=6 * S)
    x, y = CURVE[index]
    if lost:
        for ring in range(3):  # "searching" waves
            phase = (clock * 1.2 + ring / 3) % 1
            circle(d, x, y, 55 + 90 * phase, outline=ORANGE + (int(200 * (1 - phase)),),
                   width=4 * S)
    draw_bus(d, x, y, 1.0, ORANGE if lost else GREEN)
    return img, d


def tunnel(d):
    x, y = CURVE[int(0.58 * (len(CURVE) - 1))]
    box(d, x - 105, y - 62, x + 105, y + 62, 56, fill=(35, 6, 10, 220))
    text(d, x, y + 88, "TUNNEL", 18, (253, 186, 116))


def badge(d, x, y, words, colour):
    half = len(words) * 11 + 28
    box(d, x - half, y - 26, x + half, y + 26, 26, fill=colour)
    text(d, x, y, words, 24)


def encode(name, frames):
    folder = PUBLIC / "videos"
    folder.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow",
         "-crf", "27", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
         str(folder / f"{name}.mp4")], stdin=subprocess.PIPE)
    poster = None
    for n, img in enumerate(frames):
        small = img.resize((W, H), Image.LANCZOS)
        if n == FPS * 3:
            poster = small
        proc.stdin.write(small.tobytes())
    proc.stdin.close()
    if proc.wait():
        raise SystemExit("ffmpeg failed")
    poster.save(folder / f"{name}.jpg", quality=82)


def hero_frames(seconds=10):
    total = seconds * FPS
    for n in range(total):
        p = n / total
        lost = 0.45 < p < 0.70
        img, d = scene(p, lost, n / FPS)
        if 0.48 < p < 0.68:
            tunnel(d)
        badge(d, 1090, 90, "ESTIMATED" if lost else "LIVE", ORANGE if lost else GREEN)
        yield img


CAPTIONS = [
    ("1.  The driver taps Start Trip", "The phone sends its GPS position every 5 seconds"),
    ("2.  The model predicts arrival", "Passengers see the bus and the time to each stop"),
    ("3.  Signal lost? Still tracking", "The position is estimated and confidence falls"),
    ("4.  Signal returns", "Live data replaces the estimate automatically"),
]


def how_frames(per_scene=5):
    total = per_scene * FPS
    spans = [(0.02, 0.22), (0.22, 0.45), (0.45, 0.72), (0.72, 0.97)]
    for number, ((title, line), (a, b)) in enumerate(zip(CAPTIONS, spans)):
        for n in range(total):
            f = n / total
            lost = number == 2
            img, d = scene(a + (b - a) * f, lost, n / FPS)
            if lost:
                tunnel(d)
            box(d, 40, 36, 880, 170, 24, fill=(35, 6, 10, 230))
            text(d, 74, 80, title, 36, anchor="lm")
            text(d, 74, 132, line, 22, (240, 224, 194), anchor="lm")
            if number == 1:
                box(d, 940, 400, 1240, 560, 22, fill=WHITE)
                for i, (stop, eta) in enumerate([("Next stop", "3 min"), ("Then", "6 min"),
                                                 ("Last stop", "11 min")]):
                    text(d, 968, 436 + i * 44, stop, 20, INDIGO, "lm")
                    text(d, 1214, 436 + i * 44, eta, 22, (21, 128, 61), "rm")
            if lost:
                conf = math.exp(-(15 + 90 * f) / 120)
                box(d, 940, 400, 1240, 520, 22, fill=WHITE)
                text(d, 968, 436, f"Confidence {conf * 100:.0f}%", 22, INDIGO, "lm")
                box(d, 968, 470, 1212, 490, 10, fill=(226, 232, 240))
                box(d, 968, 470, 968 + 244 * conf, 490, 10, fill=ORANGE)
            badge(d, 1090, 90, "ESTIMATED" if lost else "LIVE", ORANGE if lost else GREEN)
            yield img


def ridge(d, w, h, base, bumps, colour):
    """A line of hills: `bumps` are (centre, height, width) as fractions."""
    pts = [(0, h)]
    for x in range(0, w + 8, 8):
        u = x / w
        y = base - sum(a * math.exp(-((u - c) / s) ** 2) for c, a, s in bumps)
        y += 0.006 * math.sin(u * 47) + 0.004 * math.sin(u * 113)
        pts.append((x, y * h))
    d.polygon(pts + [(w, h)], fill=colour)


def tree(d, x, y, k, colour):
    d.rectangle((x - 4 * k, y - 30 * k, x + 4 * k, y), fill=(70, 32, 24))
    for dx, dy, r in ((0, -62, 28), (-20, -45, 22), (20, -45, 22)):
        d.ellipse((x + (dx - r) * k, y + (dy - r) * k, x + (dx + r) * k, y + (dy + r) * k), fill=colour)


def landscape(w, h):
    """Evening view: sun, rocky hills, fields, a winding road and a bus."""
    sky = Image.new("RGB", (1, 4))
    sky.putdata([(74, 14, 28), (138, 40, 46), (214, 122, 74), (246, 214, 160)])
    img = sky.resize((w, h), Image.BICUBIC)
    d = ImageDraw.Draw(img, "RGBA")
    sx, sy = w * 0.72, h * 0.40
    for r, a in ((0.20, 25), (0.14, 40), (0.09, 255)):
        d.ellipse((sx - r * h, sy - r * h, sx + r * h, sy + r * h), fill=(255, 224, 160, a))
    ridge(d, w, h, 0.66, [(0.18, 0.20, 0.13), (0.55, 0.13, 0.16), (0.90, 0.22, 0.12)], (150, 70, 62))
    ridge(d, w, h, 0.72, [(0.35, 0.24, 0.10), (0.43, 0.15, 0.06), (0.80, 0.10, 0.14)], (112, 42, 46))
    ridge(d, w, h, 0.76, [(0.05, 0.08, 0.15), (0.65, 0.06, 0.20)], (86, 30, 36))
    ridge(d, w, h, 0.80, [(0.30, 0.03, 0.25)], (116, 92, 48))
    ridge(d, w, h, 0.90, [(0.85, 0.05, 0.25)], (88, 70, 36))
    road = smooth([(-40, h * 0.99), (w * 0.22, h * 0.93), (w * 0.45, h * 0.96),
                   (w * 0.66, h * 0.88), (w * 0.84, h * 0.86), (w * 1.05, h * 0.81)])
    d.line(road, fill=(52, 26, 28), width=int(h * 0.075), joint="curve")
    for i in range(0, len(road) - 12, 24):
        d.line(road[i:i + 12], fill=(246, 222, 166), width=max(2, int(h * 0.006)))
    k = h / 900
    for u, v, size in ((0.06, 0.86, 1.3), (0.11, 0.84, 0.9), (0.36, 0.85, 0.8),
                       (0.55, 0.83, 0.7), (0.93, 0.97, 1.5), (0.77, 0.80, 0.6)):
        tree(d, w * u, h * v, size * k, (60, 66, 34))
    bx, by, b = w * 0.62, h * 0.885, k * 1.15  # the bus
    d.ellipse((bx - 125 * b, by - 6 * b, bx + 125 * b, by + 20 * b), fill=(20, 6, 8, 110))
    d.rounded_rectangle((bx - 115 * b, by - 105 * b, bx + 115 * b, by - 8 * b), 18 * b, fill=(248, 232, 200))
    d.rectangle((bx - 115 * b, by - 46 * b, bx + 115 * b, by - 28 * b), fill=(128, 24, 40))
    for i in range(5):
        x = bx - 102 * b + i * 42 * b
        d.rounded_rectangle((x, by - 91 * b, x + 33 * b, by - 56 * b), 5 * b, fill=(92, 50, 58))
    for x in (bx - 70 * b, bx + 70 * b):
        d.ellipse((x - 20 * b, by - 28 * b, x + 20 * b, by + 12 * b), fill=(32, 14, 16))
        d.ellipse((x - 8 * b, by - 16 * b, x + 8 * b, by), fill=(222, 168, 62))
    return img


def pictures():
    folder = PUBLIC / "images"
    folder.mkdir(parents=True, exist_ok=True)
    landscape(3200, 1800).resize((1600, 900), Image.LANCZOS).save(folder / "hero-bg.jpg", quality=86)


def icons():
    folder = PUBLIC / "icons"
    folder.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (512 * S, 512 * S), VIOLET)
    d = ImageDraw.Draw(img)
    draw_bus(d, 256, 250, 3.6, TEAL)
    for size in (192, 512):
        img.resize((size, size), Image.LANCZOS).save(folder / f"icon-{size}.png")


if __name__ == "__main__":
    pictures()
    icons()
    encode("hero", hero_frames())
    encode("how-it-works", how_frames())
    print("Media written to", PUBLIC)
