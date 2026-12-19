"""Wake the Cat -- a hopeless alarm clock versus an unimpressed orange cat.

The entry draws one caption-free cartoon: a tiny alarm clock giving the
performance of its life while an impossibly sleepy cat refuses to notice.
Everything here is standard-library Python: a small scanline polygon
rasteriser (4x vertical supersampling plus fractional horizontal coverage)
paints flat shapes in painter's order, and zlib packs the pixels into a
1024x1024 PNG at $MAKEFUN_OUTPUT_DIR/entry.png (default /output).

Run it on your machine with:

    MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024
SS = 4  # vertical sub-scanlines per pixel row


# ---------------------------------------------------------------- rasteriser


class Canvas:
    """RGB canvas that flat-filled polygons are blended into."""

    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    # -- low level ---------------------------------------------------------

    def set_row(self, y, color, x0=0, x1=None):
        """Paint one whole row span with an opaque color, fast."""
        if x1 is None:
            x1 = self.w
        stride = self.w * 3
        self.px[y * stride + x0 * 3:y * stride + x1 * 3] = bytes(color) * (x1 - x0)

    def blend_pixel(self, x, y, color, cov):
        if cov <= 0.0 or x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        if cov > 1.0:
            cov = 1.0
        i = (y * self.w + x) * 3
        inv = 1.0 - cov
        px = self.px
        px[i] = int(px[i] * inv + color[0] * cov + 0.5)
        px[i + 1] = int(px[i + 1] * inv + color[1] * cov + 0.5)
        px[i + 2] = int(px[i + 2] * inv + color[2] * cov + 0.5)

    # -- polygon fill ------------------------------------------------------

    def fill_polygon(self, pts, color, alpha=1.0):
        """Fill a closed polygon with fractional-coverage anti-aliasing."""
        n = len(pts)
        if n < 3:
            return
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.floor(min(ys))))
        y1 = min(self.h - 1, int(math.ceil(max(ys))))
        if y1 < y0:
            return
        edges = []
        for i in range(n):
            x1, ya = pts[i]
            x2, yb = pts[(i + 1) % n]
            if ya != yb:
                edges.append((x1, ya, x2, yb))
        if not edges:
            return
        scale = alpha / SS
        for y in range(y0, y1 + 1):
            # accumulate coverage per x for this row
            spans = []
            for s in range(SS):
                sy = y + (s + 0.5) / SS
                xs = []
                for x1, ya, x2, yb in edges:
                    lo, hi = (ya, yb) if ya < yb else (yb, ya)
                    if lo <= sy < hi:
                        t = (sy - ya) / (yb - ya)
                        xs.append(x1 + t * (x2 - x1))
                if len(xs) < 2:
                    continue
                xs.sort()
                for k in range(0, len(xs) - 1, 2):
                    spans.append((xs[k], xs[k + 1]))
            if not spans:
                continue
            row = {}
            for xa, xb in spans:
                if xb <= xa:
                    continue
                ia = int(math.floor(xa))
                ib = int(math.floor(xb))
                if ia == ib:
                    row[ia] = row.get(ia, 0.0) + (xb - xa) * scale
                    continue
                row[ia] = row.get(ia, 0.0) + (ia + 1 - xa) * scale
                for x in range(ia + 1, ib):
                    row[x] = row.get(x, 0.0) + scale
                if ib < self.w:
                    row[ib] = row.get(ib, 0.0) + (xb - ib) * scale
            if alpha >= 1.0:
                # opaque: fully covered runs are a straight byte copy
                full = [x for x, c in row.items() if c >= 1.0]
                if full:
                    full.sort()
                    run_start = prev = full[0]
                    for x in full[1:] + [None]:
                        if x is not None and x == prev + 1:
                            prev = x
                            continue
                        stride = self.w * 3
                        o = y * stride + run_start * 3
                        self.px[o:o + (prev - run_start + 1) * 3] = bytes(color) * (prev - run_start + 1)
                        if x is not None:
                            run_start = prev = x
                for x, c in row.items():
                    if c < 1.0:
                        self.blend_pixel(x, y, color, c)
            else:
                for x, c in row.items():
                    self.blend_pixel(x, y, color, c)

    # -- shape helpers -----------------------------------------------------

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0, rot=0.0, steps=None):
        if steps is None:
            steps = max(12, min(96, int((rx + ry) / 3)))
        pts = []
        cos_r = math.cos(rot)
        sin_r = math.sin(rot)
        for i in range(steps):
            a = 2 * math.pi * i / steps
            x = math.cos(a) * rx
            y = math.sin(a) * ry
            pts.append((cx + x * cos_r - y * sin_r, cy + x * sin_r + y * cos_r))
        self.fill_polygon(pts, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0, steps=None):
        self.ellipse(cx, cy, r, r, color, alpha, steps=steps)

    def ring(self, cx, cy, r, width, color, alpha=1.0, steps=None):
        """An annulus drawn as an outer disc minus an inner disc."""
        outer = max(r, r + width)
        self.circle(cx, cy, outer, color, alpha, steps)
        self.circle(cx, cy, outer - width, color, alpha, steps)

    def thick_line(self, x1, y1, x2, y2, width, color, alpha=1.0):
        dx = x2 - x1
        dy = y2 - y1
        ln = math.hypot(dx, dy)
        if ln == 0:
            self.circle(x1, y1, width / 2, color, alpha)
            return
        nx = -dy / ln * width / 2
        ny = dx / ln * width / 2
        self.fill_polygon(
            [(x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)],
            color,
            alpha,
        )
        self.circle(x1, y1, width / 2, color, alpha)
        self.circle(x2, y2, width / 2, color, alpha)

    def polyline(self, pts, width, color, alpha=1.0):
        for i in range(len(pts) - 1):
            self.thick_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], width, color, alpha)


# ---------------------------------------------------------------- primitives


def rot(pts, angle, cx, cy):
    """Rotate points by angle radians about (cx, cy)."""
    c = math.cos(angle)
    s = math.sin(angle)
    out = []
    for x, y in pts:
        dx = x - cx
        dy = y - cy
        out.append((cx + dx * c - dy * s, cy + dx * s + dy * c))
    return out


def scale_about(pts, cx, cy, k):
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in pts]


def blob(cx, cy, rx, ry, wobble=0.06, lobes=7, phase=0.0, steps=72):
    """A closed wobbly ellipse -- an organic silhouette to draw over."""
    pts = []
    for i in range(steps):
        a = 2 * math.pi * i / steps
        r = 1.0 + wobble * math.sin(lobes * a + phase)
        pts.append((cx + math.cos(a) * rx * r, cy + math.sin(a) * ry * r))
    return pts


def arc(c, cx, cy, r, a0, a1, width, color, alpha=1.0, steps=20):
    """Stroke a circular arc from angle a0 to a1 radians."""
    pts = []
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    c.polyline(pts, width, color, alpha)


def teardrop(c, x, y, r, length, color, angle=0.0, alpha=1.0):
    """A sweat drop: a round bead with a pointed tail, rotated by angle."""
    pts = []
    for i in range(16):
        a = 2 * math.pi * i / 16
        pts.append((x + math.cos(a) * r, y + math.sin(a) * r))
    tip = (x, y - length)
    pts = [(x + (px - x) * 0.55, y + (py - y) * 0.55) for px, py in pts]
    left = pts[12:16] + pts[0:4]
    shape = left + [tip]
    c.fill_polygon(rot(shape, angle, x, y), color, alpha)
    c.circle(x, y, r * 0.62, color, alpha)


# ---------------------------------------------------------------- the scene


# A calm night palette: the room is quiet, the clock is not.
NIGHT_TOP = (18, 24, 48)
NIGHT_BOTTOM = (44, 34, 66)
LAMP_GLOW = (86, 62, 96)

CAT_ORANGE = (238, 138, 58)
CAT_DARK = (196, 100, 34)
CAT_LIGHT = (255, 196, 132)
CAT_CREAM = (255, 236, 210)
CAT_OUTLINE = (92, 44, 18)

CLOCK_BODY = (248, 240, 224)
CLOCK_SHADE = (206, 192, 170)
CLOCK_RED = (228, 74, 52)
CLOCK_RED_DARK = (176, 44, 30)
CLOCK_INK = (40, 32, 36)

PILLOW = (246, 228, 198)
PILLOW_SHADE = (214, 190, 158)

BED = (58, 66, 100)
BED_DARK = (40, 46, 74)
BLANKET = (74, 96, 130)
WOOD = (96, 62, 44)
WOOD_DARK = (66, 42, 30)

MOON_WHITE = (250, 246, 226)


def draw_background(c):
    # wall gradient
    for y in range(H):
        t = y / (H - 1)
        r = int(NIGHT_TOP[0] + (NIGHT_BOTTOM[0] - NIGHT_TOP[0]) * t)
        g = int(NIGHT_TOP[1] + (NIGHT_BOTTOM[1] - NIGHT_TOP[1]) * t)
        b = int(NIGHT_TOP[2] + (NIGHT_BOTTOM[2] - NIGHT_TOP[2]) * t)
        c.set_row(y, (r, g, b))
    # a soft warm glow behind the sleeper
    for i in range(6):
        c.circle(700, 420, 420 - i * 60, LAMP_GLOW, alpha=0.035)
    # a little moon in the window corner?  Keep the wall plain: no clutter.


def draw_bed(c):
    # headboard
    c.fill_polygon([(380, 260), (1024, 260), (1024, 720), (380, 720)], BED_DARK)
    c.fill_polygon([(410, 292), (1024, 292), (1024, 700), (410, 700)], BED)
    # mattress
    c.fill_polygon([(120, 700), (1024, 700), (1024, 900), (120, 900)], (86, 92, 128))
    # blanket covering the lower half
    c.fill_polygon([(120, 790), (1024, 790), (1024, 940), (120, 940)], BLANKET)
    c.polyline([(150, 812), (420, 800), (700, 816), (1010, 804)], 5, (52, 70, 98), alpha=0.6)
    # pillow under the cat
    c.ellipse(760, 690, 320, 118, PILLOW_SHADE)
    c.ellipse(760, 672, 320, 118, PILLOW)


def draw_cat(c):
    # body: a huge orange mound sunk into the bed
    c.ellipse(790, 640, 260, 170, CAT_ORANGE)
    # head
    c.circle(790, 430, 200, CAT_ORANGE)
    # ears
    c.fill_polygon([(630, 320), (690, 190), (750, 300)], CAT_ORANGE)
    c.fill_polygon([(870, 290), (930, 170), (980, 310)], CAT_ORANGE)
    c.fill_polygon([(650, 310), (690, 230), (725, 300)], (250, 170, 140))
    c.fill_polygon([(890, 290), (930, 210), (955, 305)], (250, 170, 140))
    # foam earplugs, joined by a cord: the reason nothing gets through
    for ex, ey, ang in [(704, 292, -0.5), (932, 288, 0.4)]:
        c.ellipse(ex, ey, 13, 20, (126, 226, 196), rot=ang)
        c.ellipse(ex, ey, 13, 20, (72, 168, 140), alpha=0.35, rot=ang)
        c.thick_line(ex, ey - 14, ex + 7 * math.sin(ang), ey - 34, 5, (126, 226, 196))
    c.polyline([(704, 288), (760, 232), (820, 214), (880, 232), (932, 284)], 4, (126, 226, 196), alpha=0.9)
    # stripes
    for sx, sy, wdt, hgt in [
        (680, 260, 16, 60),
        (730, 235, 16, 55),
        (780, 225, 16, 50),
        (830, 235, 16, 55),
        (880, 260, 16, 60),
    ]:
        c.ellipse(sx, sy, wdt, hgt, CAT_DARK, alpha=0.85)
    # muzzle
    c.ellipse(810, 520, 110, 70, CAT_CREAM)
    # nose
    c.fill_polygon([(790, 495), (830, 495), (810, 520)], (232, 122, 132))
    # closed, blissful eyes: two heavy lids
    c.polyline([(680, 420), (710, 440), (740, 420)], 12, CAT_OUTLINE)
    c.polyline([(850, 415), (880, 435), (910, 415)], 12, CAT_OUTLINE)
    # mouth: a small open snore
    c.ellipse(810, 555, 26, 20, (120, 60, 60))
    c.ellipse(810, 562, 18, 10, (200, 110, 120))
    # cheek blush
    c.ellipse(690, 505, 38, 22, (250, 160, 130), alpha=0.6)
    c.ellipse(920, 500, 38, 22, (250, 160, 130), alpha=0.6)
    # snot bubble: the universal sign of a hopelessly deep sleep
    c.circle(868, 545, 34, (220, 240, 255), alpha=0.45)
    c.circle(868, 545, 34, (255, 255, 255), alpha=0.10)
    c.circle(856, 533, 9, (255, 255, 255), alpha=0.7)
    # a paw hugging the pillow edge: rounded toes, no glyph-like strokes
    c.ellipse(1000, 694, 74, 48, CAT_LIGHT)
    c.ellipse(958, 674, 20, 16, CAT_LIGHT)
    c.ellipse(996, 668, 21, 17, CAT_LIGHT)
    c.ellipse(1034, 674, 20, 16, CAT_LIGHT)
    c.ellipse(958, 680, 20, 12, CAT_DARK, alpha=0.30)
    c.ellipse(996, 674, 21, 12, CAT_DARK, alpha=0.30)
    c.ellipse(1034, 680, 20, 12, CAT_DARK, alpha=0.30)


def draw_clock(c):
    cx, cy = 300, 590
    # legs, planted wide like it is bracing itself
    c.thick_line(cx - 44, cy + 96, cx - 66, cy + 146, 18, CLOCK_INK)
    c.thick_line(cx + 44, cy + 96, cx + 66, cy + 146, 18, CLOCK_INK)
    c.ellipse(cx - 70, cy + 152, 28, 14, CLOCK_INK)
    c.ellipse(cx + 70, cy + 152, 28, 14, CLOCK_INK)
    # bells on top
    for side in (-1, 1):
        bx = cx + side * 58
        by = cy - 108
        c.circle(bx, by, 44, CLOCK_RED_DARK)
        c.circle(bx, by, 36, CLOCK_RED)
        c.ellipse(bx - 8, by - 10, 14, 10, (255, 150, 130), alpha=0.8)
    # hammer between the bells
    c.thick_line(cx, cy - 118, cx, cy - 150, 10, CLOCK_INK)
    c.circle(cx, cy - 156, 14, CLOCK_INK)
    # body
    c.circle(cx, cy, 118, CLOCK_INK)
    c.circle(cx, cy, 110, CLOCK_BODY)
    c.ellipse(cx - 26, cy + 46, 94, 58, CLOCK_SHADE, alpha=0.5)
    # face
    c.circle(cx, cy, 84, (255, 252, 244))
    for i in range(12):
        a = math.pi * 2 * i / 12
        x1 = cx + math.cos(a) * 66
        y1 = cy + math.sin(a) * 66
        x2 = cx + math.cos(a) * 76
        y2 = cy + math.sin(a) * 76
        c.thick_line(x1, y1, x2, y2, 5 if i % 3 == 0 else 3, CLOCK_INK)
    # hands, caught mid-spin
    c.thick_line(cx, cy, cx + 26, cy - 40, 7, CLOCK_INK)
    c.thick_line(cx, cy, cx - 44, cy + 14, 6, CLOCK_INK)
    c.circle(cx, cy, 10, CLOCK_RED)
    # frantic eyes with worried brows
    for side in (-1, 1):
        ex = cx + side * 34
        c.ellipse(ex, cy - 16, 24, 26, (255, 255, 255))
        c.circle(ex + 6, cy - 12, 11, CLOCK_INK)
        c.circle(ex + 9, cy - 16, 4, (255, 255, 255))
        c.thick_line(ex - 20, cy - 48, ex + 16, cy - 38, 6, CLOCK_INK)
    # shouting mouth, tongue out
    c.ellipse(cx, cy + 36, 28, 22, CLOCK_INK)
    c.ellipse(cx, cy + 46, 16, 10, (214, 96, 96))
    # arms flung out: one shakes the mallet, one waves for help
    c.thick_line(cx - 96, cy + 8, cx - 156, cy - 46, 14, CLOCK_INK)
    c.circle(cx - 160, cy - 50, 12, CLOCK_INK)
    c.thick_line(cx + 96, cy + 8, cx + 158, cy - 34, 14, CLOCK_INK)
    c.circle(cx + 162, cy - 38, 12, CLOCK_INK)
    # mallet in the right hand
    c.thick_line(cx + 162, cy - 38, cx + 214, cy - 88, 12, WOOD)
    c.ellipse(cx + 228, cy - 102, 36, 26, WOOD, rot=-0.6)
    c.ellipse(cx + 228, cy - 102, 36, 26, WOOD_DARK, alpha=0.0)
    # sound arcs hugging each bell (strokes, never chevrons)
    for side in (-1, 1):
        bx = cx + side * 58
        by = cy - 108
        a0 = -0.85 if side > 0 else math.pi - 0.85
        a1 = 0.85 if side > 0 else math.pi + 0.85
        for k in range(3):
            arc(c, bx, by, 54 + k * 17, a0, a1, 7, MOON_WHITE, alpha=0.9 - k * 0.22)
    # sweat drops and stress lines: it is giving this everything
    teardrop(c, cx - 128, cy - 78, 16, 34, (176, 224, 250), angle=-0.7)
    teardrop(c, cx + 132, cy - 158, 14, 30, (176, 224, 250), angle=0.6)
    teardrop(c, cx - 162, cy + 46, 12, 26, (176, 224, 250), angle=-1.1)
    for i in range(5):
        a = -2.4 + i * 0.42
        r0 = 150
        r1 = 178
        c.thick_line(
            cx + math.cos(a) * r0,
            cy - 60 + math.sin(a) * r0,
            cx + math.cos(a) * r1,
            cy - 60 + math.sin(a) * r1,
            5,
            MOON_WHITE,
            alpha=0.75,
        )


def draw_nightstand(c):
    c.fill_polygon([(70, 720), (380, 720), (380, 960), (70, 960)], WOOD_DARK)
    c.fill_polygon([(90, 740), (360, 740), (360, 950), (90, 950)], WOOD)
    c.fill_polygon([(106, 762), (344, 762), (344, 818), (106, 818)], WOOD_DARK)
    c.circle(225, 790, 10, (200, 170, 120))


def draw(c):
    draw_background(c)
    draw_bed(c)
    draw_cat(c)
    draw_nightstand(c)
    draw_clock(c)


# ---------------------------------------------------------------- png output


def write_png(path, canvas):
    stride = canvas.w * 3
    raw = bytearray()
    for y in range(canvas.h):
        raw.append(0)
        raw += canvas.px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    canvas = Canvas(W, H)
    draw(canvas)
    path = os.path.join(out_dir, "entry.png")
    write_png(path, canvas)
    size = os.path.getsize(path)
    print(f"wrote {path} ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
