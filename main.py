#!/usr/bin/env python3
"""Night Shift Operator: a retro-futuristic mission patch, drawn from scratch.

Pure standard library. The emblem is rasterised at twice final size and
box-downsampled, which gives clean anti-aliased edges without any font or
imaging dependency. Every letter is a hand-drawn vector stroke glyph, so the
lettering is identical on every machine. No clock, no randomness, no network.
"""
import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
W = 1024 * SS
H = 1024 * SS

# ---- palette: mid-century screen print, five inks plus ground -------------
INK = (16, 24, 54)        # deep navy ink
FIELD = (18, 38, 84)      # patch field navy
DEEP = (8, 13, 34)        # sleeve ground
CREAM = (246, 234, 205)   # warm cream
ORANGE = (238, 104, 38)   # signal orange
TEAL = (36, 178, 170)     # visor teal
GOLD = (244, 183, 64)     # beacon gold
VISOR = (7, 20, 38)       # near-black visor glass

buf = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def span(y, x0, x1, c):
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    row = bytes(c) * (x1 - x0 + 1)
    buf[i:i + len(row)] = row


def s(v):
    return v * SS


def circle(cx, cy, r, c):
    cx, cy, r = s(cx), s(cy), s(r)
    for y in range(int(cy - r), int(cy + r) + 1):
        dy = y - cy
        dx = math.sqrt(max(0.0, r * r - dy * dy))
        span(y, int(cx - dx), int(cx + dx), c)


def ring(cx, cy, r, thick, c):
    circle(cx, cy, r + thick / 2, c)
    # punch the middle back out is caller-dependent; draw as sampled dots
    # instead when used over art. This helper is only used on flat ground.


def poly(points, c):
    pts = [(s(x), s(y)) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, int(xs[i]), int(xs[i + 1]), c)


def rect(x0, y0, x1, y1, c):
    poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], c)


def disc_dots(cx, cy, r, thick, c, a0=0.0, a1=math.tau, steps=None):
    """A ring / arc drawn as overlapping discs, safe over existing art."""
    if steps is None:
        steps = max(24, int(abs(a1 - a0) * r / max(1.0, thick * 0.35)))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        circle(cx + r * math.cos(a), cy + r * math.sin(a), thick / 2, c)


def line(x0, y0, x1, y1, thick, c):
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(2, int(dist / max(1.0, thick * 0.3)))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, thick / 2, c)


def polyline(points, thick, c):
    for i in range(len(points) - 1):
        line(points[i][0], points[i][1], points[i + 1][0],
             points[i + 1][1], thick, c)


def rounded_rect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


def clipped_band(cx, cy, r, y0, y1, c):
    """Horizontal band clipped inside a circle (retro horizon stripes)."""
    for yy in range(int(s(y0)), int(s(y1)) + 1):
        y = yy / SS
        dy = y - cy
        if abs(dy) >= r:
            continue
        dx = math.sqrt(r * r - dy * dy)
        span(yy, int(s(cx - dx)), int(s(cx + dx)), c)


def star(cx, cy, r, c):
    """Four-point sparkle star."""
    poly([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22),
          (cx + r, cy), (cx + r * 0.22, cy + r * 0.22),
          (cx, cy + r), (cx - r * 0.22, cy + r * 0.22),
          (cx - r, cy), (cx - r * 0.22, cy - r * 0.22)], c)


# ---- hand-drawn stroke glyphs on a 4 x 6 grid, y pointing down ------------
GLYPHS = {
    "A": [[(0, 6), (2, 0), (4, 6)], [(0.9, 4), (3.1, 4)]],
    "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
    "F": [[(4, 0), (0, 0), (0, 6)], [(0, 3), (3, 3)]],
    "G": [[(4, 1.2), (3, 0), (1, 0), (0, 1.2), (0, 4.8), (1, 6),
           (3, 6), (4, 4.8), (4, 3.2), (2.4, 3.2)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(2, 0), (2, 6)], [(0.6, 0), (3.4, 0)], [(0.6, 6), (3.4, 6)]],
    "M": [[(0, 6), (0, 0), (2, 3), (4, 0), (4, 6)]],
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "O": [[(1, 0), (3, 0), (4, 1.2), (4, 4.8), (3, 6), (1, 6),
           (0, 4.8), (0, 1.2), (1, 0)]],
    "P": [[(0, 6), (0, 0), (3, 0), (4, 1.1), (4, 2.6), (3, 3.6), (0, 3.6)]],
    "R": [[(0, 6), (0, 0), (3, 0), (4, 1.1), (4, 2.6), (3, 3.6), (0, 3.6)],
          [(2.2, 3.6), (4, 6)]],
    "S": [[(4, 1.2), (3, 0), (1, 0), (0, 1.2), (0, 2.4), (1, 3.1),
           (3, 3.7), (4, 4.6), (4, 5.2), (3, 6), (1, 6), (0, 4.9)]],
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "U": [[(0, 0), (0, 4.8), (1, 6), (3, 6), (4, 4.8), (4, 0)]],
    "0": [[(1, 0), (3, 0), (4, 1.2), (4, 4.8), (3, 6), (1, 6),
           (0, 4.8), (0, 1.2), (1, 0)]],
    "3": [[(0.2, 1.1), (1.2, 0), (2.9, 0), (4, 1.1), (4, 2.1),
           (2.9, 3), (1.6, 3)],
          [(2.9, 3), (4, 4), (4, 5), (2.9, 6), (1.1, 6), (0.1, 5)]],
    "7": [[(0, 0), (4, 0), (1.8, 6)]],
    "-": [[(0.4, 3), (3.6, 3)]],
    " ": [],
}


def draw_glyph(ch, place, thick, c):
    """place(gx, gy) maps glyph-grid coords to canvas coords."""
    if ch == ":":
        for gy in (1.6, 4.4):
            x, y = place(2, gy)
            circle(x, y, thick * 0.62, c)
        return
    if ch == ".":
        x, y = place(2, 5.7)
        circle(x, y, thick * 0.62, c)
        return
    for stroke in GLYPHS.get(ch, []):
        polyline([place(gx, gy) for gx, gy in stroke], thick, c)


def arc_text(text, cx, cy, radius, centre_deg, size, thick, c, flip=False):
    """Lettering along a circular arc, upright relative to the patch rim."""
    advance = size * 0.92
    total = advance * (len(text) - 1)
    for idx, ch in enumerate(text):
        offset = -total / 2 + idx * advance
        if flip:
            offset = -offset
        ang = math.radians(centre_deg) + offset / radius
        ca, sa = math.cos(ang), math.sin(ang)
        # local axes: u = tangent (reading direction), v = inward radial
        if flip:
            ux, uy = sa, -ca
            vx, vy = ca, sa
        else:
            ux, uy = -sa, ca
            vx, vy = -ca, -sa
        ox = cx + radius * ca
        oy = cy + radius * sa
        scale = size / 6.0

        def place(gx, gy, ox=ox, oy=oy, ux=ux, uy=uy, vx=vx, vy=vy):
            lx = (gx - 2) * scale
            ly = (gy - 3) * scale
            return (ox + ux * lx + vx * ly, oy + uy * lx + vy * ly)

        draw_glyph(ch, place, thick, c)


def flat_text(text, cx, cy, size, thick, c, tracking=0.92):
    advance = size * tracking
    total = advance * (len(text) - 1)
    scale = size / 6.0
    for idx, ch in enumerate(text):
        ox = cx - total / 2 + idx * advance

        def place(gx, gy, ox=ox):
            return (ox + (gx - 2) * scale, cy + (gy - 3) * scale)

        draw_glyph(ch, place, thick, c)


def draw():
    # ---- sleeve ground: deep navy, faint halftone, corner rays ----------
    rect(0, 0, 1024, 1024, DEEP)
    for gy in range(24, 1024, 44):
        for gx in range(24 + (22 if (gy // 44) % 2 else 0), 1024, 44):
            if math.hypot(gx - 512, gy - 512) > 478:
                circle(gx, gy, 3.2, (24, 34, 74))
    for (x, y, r) in ((86, 120, 13), (940, 96, 16), (70, 900, 15),
                      (952, 884, 12), (128, 512, 10), (902, 540, 10)):
        star(x, y, r, (52, 70, 128))

    cx = cy = 512

    # ---- patch body ------------------------------------------------------
    circle(cx, cy, 468, ORANGE)          # outer merrowed edge
    circle(cx, cy, 452, CREAM)           # lettering ring
    # stitched seam: navy dashes just inside the orange edge
    for i in range(72):
        a = math.tau * i / 72
        x0 = cx + 438 * math.cos(a)
        y0 = cy + 438 * math.sin(a)
        a2 = a + math.tau / 72 * 0.55
        line(x0, y0, cx + 438 * math.cos(a2), cy + 438 * math.sin(a2),
             5, INK)
    circle(cx, cy, 362, INK)             # keyline
    circle(cx, cy, 352, FIELD)           # inner field

    # ---- inner sky: retro horizon bands low in the field ----------------
    clipped_band(cx, cy, 352, 812, 832, TEAL)
    clipped_band(cx, cy, 352, 842, 858, ORANGE)
    # stars in the field (fixed, hand-placed)
    for (x, y, r) in ((252, 300, 15), (330, 228, 11), (700, 222, 12),
                      (786, 330, 15), (214, 470, 11), (818, 500, 11),
                      (282, 620, 10), (748, 628, 10), (512, 196, 12)):
        star(x, y, r, CREAM)
    for (x, y) in ((300, 390), (724, 420), (398, 252), (636, 286),
                   (238, 560), (792, 592)):
        circle(x, y, 6, GOLD)

    # crescent moon, upper right of the field
    circle(726, 300, 46, GOLD)
    circle(752, 282, 40, FIELD)

    # ---- orbit ring behind the operator ----------------------------------
    tilt = math.radians(-16)
    for i in range(241):
        t = math.tau * i / 240
        ex, ey = 372 * math.cos(t), 118 * math.sin(t)
        x = cx + ex * math.cos(tilt) - ey * math.sin(tilt)
        y = 492 + ex * math.sin(tilt) + ey * math.cos(tilt)
        if math.hypot(x - cx, y - cy) < 344:
            circle(x, y, 9, ORANGE)

    # ---- the operator ----------------------------------------------------
    # shoulders / suit torso
    poly([(330, 800), (362, 668), (438, 622), (586, 622), (662, 668),
          (694, 800)], CREAM)
    poly([(330, 800), (362, 668), (438, 622), (586, 622), (662, 668),
          (694, 800)], CREAM)
    # suit shading: teal side panels
    poly([(330, 800), (362, 668), (408, 640), (402, 800)], TEAL)
    poly([(694, 800), (662, 668), (616, 640), (622, 800)], TEAL)
    # chest control panel with the shift clock
    rounded_rect(422, 680, 602, 800, 24, INK)
    circle(474, 714, 16, ORANGE)
    circle(512, 714, 16, TEAL)
    circle(550, 714, 16, GOLD)
    flat_text("03:00", 512, 764, 36, 7.5, CREAM, tracking=0.86)
    # collar ring
    poly([(424, 646), (600, 646), (578, 606), (446, 606)], ORANGE)

    # helmet dome
    circle(512, 452, 178, CREAM)
    rounded_rect(334, 440, 690, 626, 64, CREAM)
    # helmet side pods (headset)
    rounded_rect(308, 452, 366, 566, 26, ORANGE)
    rounded_rect(658, 452, 716, 566, 26, ORANGE)
    circle(337, 509, 17, INK)
    circle(687, 509, 17, INK)
    # dome stripe, retro racing line over the crown
    disc_dots(512, 452, 158, 20, TEAL, math.radians(205),
              math.radians(335))
    # antenna with beacon
    line(512, 282, 512, 214, 13, CREAM)
    circle(512, 196, 26, ORANGE)
    circle(512, 196, 13, GOLD)

    # visor: one wide dark shield, the face of the machine
    rounded_rect(384, 398, 640, 574, 84, VISOR)
    disc_dots(512, 486, 128, 10, TEAL, math.radians(18),
              math.radians(162))
    # visor glass slash highlight, kept clear of the eyes
    poly([(402, 548), (452, 414), (482, 414), (432, 548)], (28, 58, 96))
    # glowing eyes: two calm operator lights
    circle(458, 476, 27, TEAL)
    circle(566, 476, 27, TEAL)
    circle(458, 476, 12, CREAM)
    circle(566, 476, 12, CREAM)
    # small crescent reflected in the visor, lower right
    circle(588, 532, 17, GOLD)
    circle(598, 524, 14, VISOR)
    # mouth grille: three short slots
    for i, yy in enumerate((528, 546)):
        line(478, yy, 546, yy, 9, TEAL)
    # front span of the orbit, sweeping under the chin only
    for i in range(241):
        t = math.tau * i / 240
        ex, ey = 372 * math.cos(t), 118 * math.sin(t)
        x = cx + ex * math.cos(tilt) - ey * math.sin(tilt)
        y = 492 + ex * math.sin(tilt) + ey * math.cos(tilt)
        if y > 596 and math.hypot(x - cx, y - cy) < 344:
            circle(x, y, 9, ORANGE)
    # satellite riding the orbit, upper left, inside the field
    sx, sy = 266, 362
    circle(sx, sy, 21, GOLD)
    poly([(sx - 66, sy - 16), (sx - 24, sy - 26), (sx - 24, sy + 8),
          (sx - 66, sy + 18)], TEAL)
    poly([(sx + 66, sy + 16), (sx + 24, sy + 26), (sx + 24, sy - 8),
          (sx + 66, sy - 18)], TEAL)
    circle(sx, sy, 9, INK)

    # ---- lettering ring ----------------------------------------------------
    arc_text("NIGHT SHIFT", cx, cy, 404, -90, 66, 11.5, INK)
    arc_text("OPERATOR", cx, cy, 404, 90, 66, 11.5, INK, flip=True)
    # separator stars at nine and three o'clock on the ring
    star(cx - 404, cy, 24, ORANGE)
    star(cx + 404, cy, 24, ORANGE)

    # unit number stamped on the left chest
    flat_text("07", 382, 726, 30, 6.5, INK)


def png_bytes():
    # box downsample SS x SS -> 1024 x 1024
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        for x in range(1024):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * W + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            n = SS * SS
            o = (y * 1024 + x) * 3
            out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
    raw = bytearray()
    stride = 1024 * 3
    for y in range(1024):
        raw.append(0)
        raw += out[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    draw()
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as fh:
        fh.write(png_bytes())


if __name__ == "__main__":
    main()
