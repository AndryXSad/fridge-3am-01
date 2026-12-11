#!/usr/bin/env python3
"""The Fridge at 3 A.M. — one frame, one joke.

Design description (written before the code):
Inside a dark fridge, a milk carton detective has caught the birthday
cake in a flashlight beam. The cake has a huge bite missing, frosting
smeared on its own face, sweat flying, eyes sliding sideways — while
it tries to hide the bitten slice behind its back. Three eggs in a
carton watch like witnesses; a wall clock says exactly 3:00.
No words: the interrogation has to read at thumbnail size.

Stdlib only. Renders at 2x and box-downsamples for clean edges,
then writes a 1024x1024 PNG with a hand-rolled encoder.
Output goes to $MAKEFUN_OUTPUT_DIR/entry.png when set, else
/output/entry.png, else ./entry.png as a local fallback.
"""
import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024
PW, PH = W * S, H * S
buf = bytearray(PW * PH * 3)


def put(x, y, c):
    if 0 <= x < PW and 0 <= y < PH:
        i = (y * PW + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def blend(x, y, c, a):
    if 0 <= x < PW and 0 <= y < PH:
        i = (y * PW + x) * 3
        buf[i] = int(buf[i] * (1 - a) + c[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + c[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + c[2] * a)


def rect(x0, y0, x1, y1, c, a=1.0):
    x0, y0, x1, y1 = (int(v * S) for v in (x0, y0, x1, y1))
    for y in range(max(0, y0), min(PH, y1)):
        base = y * PW * 3
        for x in range(max(0, x0), min(PW, x1)):
            i = base + x * 3
            if a >= 1.0:
                buf[i], buf[i + 1], buf[i + 2] = c
            else:
                buf[i] = int(buf[i] * (1 - a) + c[0] * a)
                buf[i + 1] = int(buf[i + 1] * (1 - a) + c[1] * a)
                buf[i + 2] = int(buf[i + 2] * (1 - a) + c[2] * a)


def ellipse(cx, cy, rx, ry, c, a=1.0):
    x0, x1 = int((cx - rx) * S), int((cx + rx) * S) + 1
    y0, y1 = int((cy - ry) * S), int((cy + ry) * S) + 1
    for y in range(max(0, y0), min(PH, y1)):
        dy = (y / S - cy) / ry
        if abs(dy) > 1:
            continue
        span = rx * math.sqrt(1 - dy * dy)
        xa, xb = int((cx - span) * S), int((cx + span) * S)
        for x in range(max(0, xa), min(PW, xb)):
            if a >= 1.0:
                put(x, y, c)
            else:
                blend(x, y, c, a)


def circle(cx, cy, r, c, a=1.0):
    ellipse(cx, cy, r, r, c, a)


def ring(cx, cy, r, thick, c):
    x0, x1 = int((cx - r - thick) * S), int((cx + r + thick) * S) + 1
    y0, y1 = int((cy - r - thick) * S), int((cy + r + thick) * S) + 1
    for y in range(max(0, y0), min(PH, y1)):
        for x in range(max(0, x0), min(PW, x1)):
            d = math.hypot(x / S - cx, y / S - cy)
            if r - thick / 2 <= d <= r + thick / 2:
                put(x, y, c)


def poly(points, c, a=1.0):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(PH, int(max(ys)) + 1)):
        nodes = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(max(0, int(nodes[i])), min(PW, int(nodes[i + 1]))):
                if a >= 1.0:
                    put(x, y, c)
                else:
                    blend(x, y, c, a)


def line(x1, y1, x2, y2, thick, c, a=1.0):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * S))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, thick / 2, c, a)


def arc(cx, cy, r, a0, a1, thick, c):
    steps = max(8, int(abs(a1 - a0) * r * S / 4))
    prev = None
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        p = (cx + r * math.cos(t), cy + r * math.sin(t))
        if prev:
            line(prev[0], prev[1], p[0], p[1], thick, c)
        prev = p


# ---- palette -------------------------------------------------------------
INK = (24, 22, 46)
WALL = (27, 42, 82)
WALL2 = (20, 32, 66)
SHELF = (44, 92, 110)
SHELF_D = (30, 66, 82)
CREAM = (255, 243, 214)
PINK = (244, 114, 182)
PINK_D = (219, 72, 143)
SPONGE = (255, 214, 140)
RED = (220, 38, 60)
WHITE = (250, 250, 247)
MILK_BLUE = (56, 140, 220)
YELLOW = (255, 214, 64)
EGG = (255, 238, 205)
TEAL = (45, 190, 175)


def fridge():
    rect(0, 0, W, H, WALL2)
    # back wall panel with a soft vignette feel
    rect(56, 40, 968, 900, WALL)
    ellipse(512, 430, 470, 400, (36, 56, 104))
    # fridge door frame
    rect(0, 0, 56, H, (14, 22, 48))
    rect(968, 0, W, H, (14, 22, 48))
    rect(0, 0, W, 40, (14, 22, 48))
    # little fridge light, top centre
    rect(452, 52, 572, 86, (255, 236, 160))
    rect(452, 52, 572, 62, (255, 250, 210))
    ellipse(512, 130, 300, 90, (255, 230, 150), a=0.10)
    # back shelves (dim silhouettes, kept quiet so the joke pops)
    for sy in (300, 520):
        rect(90, sy, 934, sy + 14, SHELF_D)
    # dim jars on the top shelf
    for jx, jc in ((120, (70, 110, 90)), (205, (120, 80, 60)),
                   (800, (90, 80, 130)), (880, (70, 110, 90))):
        rect(jx, 218, jx + 58, 300, jc)
        rect(jx - 4, 206, jx + 62, 222, (40, 48, 80))
    # main shelf the cast stands on
    rect(56, 836, 968, 900, SHELF)
    rect(56, 836, 968, 852, (86, 150, 165))
    rect(56, 900, 968, H, (16, 34, 58))
    # crisper drawer hint below
    rect(120, 930, 904, 1006, (24, 52, 76))
    rect(430, 952, 594, 968, (60, 110, 130))


def clock():
    cx, cy, r = 862, 158, 74
    circle(cx, cy, r + 10, INK)
    circle(cx, cy, r, CREAM)
    for k in range(12):
        t = k * math.pi / 6
        line(cx + (r - 16) * math.cos(t), cy + (r - 16) * math.sin(t),
             cx + (r - 6) * math.cos(t), cy + (r - 6) * math.sin(t), 6, INK)
    line(cx, cy, cx, cy - 46, 11, INK)          # minute hand up
    line(cx, cy, cx + 44, cy, 13, RED)          # hour hand on 3
    circle(cx, cy, 10, INK)


def milk_detective():
    # body: tall carton, left side, leaning toward the cake
    poly([(128, 836), (140, 470), (300, 470), (312, 836)], WHITE)
    poly([(140, 470), (220, 392), (300, 470)], (226, 238, 250))   # gable
    poly([(220, 392), (300, 470), (140, 470)], (240, 247, 253))
    rect(196, 376, 244, 404, MILK_BLUE)                            # cap
    poly([(128, 700), (312, 700), (312, 836), (128, 836)], MILK_BLUE)
    circle(220, 768, 42, WHITE)                                    # label blob
    circle(220, 768, 30, (170, 216, 250))
    # outline hints
    line(140, 470, 128, 836, 7, INK)
    line(300, 470, 312, 836, 7, INK)
    # stern face
    circle(182, 560, 17, INK)
    circle(258, 560, 17, INK)
    circle(188, 554, 6, WHITE)
    circle(264, 554, 6, WHITE)
    line(152, 522, 206, 542, 13, INK)     # angry brows
    line(288, 522, 234, 542, 13, INK)
    arc(220, 648, 30, math.radians(200), math.radians(340), 9, INK)  # frown
    # arm pointing the flashlight at the cake
    line(300, 640, 392, 612, 30, WHITE)
    line(300, 640, 392, 612, 30, INK, a=0.0)
    circle(398, 610, 20, WHITE)
    # flashlight
    poly([(398, 584), (452, 596), (452, 636), (398, 640)], (52, 58, 84))
    rect(446, 592, 466, 640, YELLOW)
    # other arm on hip
    line(140, 650, 92, 724, 28, WHITE)
    line(92, 724, 150, 756, 28, WHITE)
    # feet
    ellipse(168, 846, 42, 14, INK)
    ellipse(272, 846, 42, 14, INK)


def cake():
    cx = 588
    # plate
    ellipse(cx, 838, 252, 34, (200, 224, 238))
    ellipse(cx, 830, 252, 34, WHITE)
    ellipse(cx, 828, 196, 24, (214, 233, 245))
    # hidden slice peeking behind, lower right (the evidence)
    poly([(812, 812), (918, 760), (918, 828)], SPONGE)
    poly([(812, 812), (918, 760), (918, 788), (846, 824)], PINK)
    circle(906, 756, 17, RED)
    # layers
    rect(cx - 208, 690, cx + 208, 824, PINK_D)
    rect(cx - 208, 690, cx + 208, 716, SPONGE)
    rect(cx - 182, 572, cx + 182, 696, PINK)
    rect(cx - 182, 572, cx + 182, 598, SPONGE)
    rect(cx - 150, 466, cx + 150, 578, PINK_D)
    # frosting cap with drips
    ellipse(cx, 466, 158, 44, CREAM)
    rect(cx - 150, 452, cx + 150, 486, CREAM)
    for dx, dl in ((-128, 58), (-72, 84), (-8, 52), (58, 92), (118, 60)):
        ellipse(cx + dx, 486 + dl / 2, 24, dl / 2 + 12, CREAM)
    # cherries
    for dx in (-104, -34, 38, 104):
        circle(cx + dx, 438, 23, RED)
        circle(cx + dx - 7, 430, 7, (255, 170, 180))
        line(cx + dx, 418, cx + dx + 12, 398, 6, (90, 60, 40))
    # sprinkles on the middle layer
    sprinkles = [(-140, 640, TEAL), (-96, 668, YELLOW), (120, 652, TEAL),
                 (150, 626, YELLOW), (-160, 612, WHITE), (86, 676, WHITE)]
    for dx, dy, c in sprinkles:
        line(cx + dx, dy, cx + dx + 20, dy - 8, 9, c)
    # THE BITE: scalloped chunk gone from the upper right. Each scallop
    # is a sponge disc with a wall-coloured disc offset outward, leaving
    # a pale crescent of exposed sponge along the bitten edge.
    for bx, by, br in ((cx + 150, 498, 62), (cx + 178, 562, 54),
                       (cx + 132, 440, 48)):
        circle(bx, by, br, SPONGE)
    for bx, by, br in ((cx + 150, 498, 62), (cx + 178, 562, 54),
                       (cx + 132, 440, 48)):
        circle(bx + 24, by, br - 8, (36, 56, 104))
    # crumbs where the bite fell
    for dx, dy, r in ((196, 806, 13), (238, 824, 10), (158, 826, 9),
                      (268, 806, 8), (120, 812, 7)):
        circle(cx + dx, dy, r, SPONGE)
    # guilty face on the middle layer
    circle(cx - 74, 632, 26, WHITE)
    circle(cx + 30, 632, 26, WHITE)
    circle(cx - 88, 632, 12, INK)       # pupils slid away from the milk
    circle(cx + 16, 632, 12, INK)
    line(cx - 104, 592, cx - 52, 604, 11, INK)   # worried brows
    line(cx + 2, 604, cx + 54, 592, 11, INK)
    # wavy guilty mouth
    pts = [(cx - 52 + i * 16, 688 + (10 if i % 2 else -10)) for i in range(7)]
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], 9, INK)
    # frosting smeared on its cheek — caught red-handed
    ellipse(cx + 92, 676, 34, 20, CREAM)
    ellipse(cx + 108, 660, 20, 14, CREAM)
    # sweat drops flying
    for dx, dy in ((-196, 520), (-226, 576), (-180, 452)):
        poly([(cx + dx, dy - 26), (cx + dx - 15, dy + 12),
              (cx + dx + 15, dy + 12)], (140, 210, 255))
        circle(cx + dx, dy + 12, 15, (140, 210, 255))
    # little arms: one raised in surrender, one hiding the slice
    line(cx - 196, 730, cx - 268, 648, 26, PINK_D)
    circle(cx - 272, 642, 20, CREAM)
    line(cx + 196, 756, cx + 258, 800, 26, PINK_D)
    circle(cx + 262, 804, 19, CREAM)
    # feet
    ellipse(cx - 110, 852, 46, 14, INK)
    ellipse(cx + 110, 852, 46, 14, INK)


def egg_witnesses():
    # carton of three eggs, far right, staring at the cake
    rect(852, 742, 972, 836, (196, 150, 96))
    rect(852, 742, 972, 766, (172, 128, 78))
    for i, ex in enumerate((884, 912, 944)):
        ey = 712 - (10 if i == 1 else 0)
        ellipse(ex, ey, 27, 36, EGG)
        circle(ex - 12, ey - 4, 6, INK)     # eyes locked on the cake
        circle(ex + 6, ey - 4, 6, INK)
        circle(ex - 3, ey + 16, 7, (120, 80, 60))   # shocked O mouth
    # one egg points a wing at the suspect
    line(862, 726, 824, 700, 13, EGG)
    circle(820, 698, 11, EGG)


def beam():
    # flashlight cone over the cake, drawn last so it lights the scene
    poly([(466, 596), (466, 636), (892, 842), (742, 372)], YELLOW, a=0.15)
    poly([(466, 604), (466, 630), (838, 796), (700, 428)], (255, 240, 170), a=0.13)
    ellipse(672, 620, 240, 230, (255, 236, 160), a=0.10)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(S):
                base = ((y * S + dy) * PW + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            o = (y * W + x) * 3
            n = S * S
            out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    fridge()
    clock()
    egg_witnesses()
    cake()
    milk_detective()
    beam()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
        write_png(path, downsample())
    except OSError:
        write_png("entry.png", downsample())


if __name__ == "__main__":
    main()
