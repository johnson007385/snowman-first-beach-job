#!/usr/bin/env python3
"""Snowman on his first beach job: the melting ice cream seller.

Deterministic, stdlib-only procedural picture. Renders at 2x and box
downsamples to a 1024x1024 PNG at /output/entry.png (or ./entry.png
when /output is not writable, for local checks).
"""
import math
import os
import struct
import zlib

SS = 2
W = 1024 * SS
H = 1024 * SS
buf = bytearray(W * H * 3)


def _blend(x, y, rgb, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 255:
            buf[i], buf[i + 1], buf[i + 2] = rgb
        else:
            ia = 255 - a
            buf[i] = (rgb[0] * a + buf[i] * ia) // 255
            buf[i + 1] = (rgb[1] * a + buf[i + 1] * ia) // 255
            buf[i + 2] = (rgb[2] * a + buf[i + 2] * ia) // 255


def rect(x0, y0, x1, y1, rgb, a=255):
    X0, Y0, X1, Y1 = int(x0 * SS), int(y0 * SS), int(x1 * SS), int(y1 * SS)
    for y in range(max(0, Y0), min(H, Y1)):
        for x in range(max(0, X0), min(W, X1)):
            _blend(x, y, rgb, a)


def ellipse(cx, cy, rx, ry, rgb, a=255):
    X0, X1 = int((cx - rx) * SS), int((cx + rx) * SS)
    Y0, Y1 = int((cy - ry) * SS), int((cy + ry) * SS)
    for y in range(max(0, Y0), min(H, Y1)):
        dy = ((y / SS) - cy) / ry
        if abs(dy) >= 1:
            continue
        half = rx * math.sqrt(1 - dy * dy)
        xa, xb = int((cx - half) * SS), int((cx + half) * SS)
        for x in range(max(0, xa), min(W, xb)):
            _blend(x, y, rgb, a)


def circle(cx, cy, r, rgb, a=255):
    ellipse(cx, cy, r, r, rgb, a)


def polygon(pts, rgb, a=255):
    ys = [p[1] for p in pts]
    Y0, Y1 = int(min(ys) * SS), int(max(ys) * SS)
    n = len(pts)
    for Y in range(max(0, Y0), min(H, Y1)):
        y = Y / SS
        nodes = []
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) / (y1 - y0) * (x1 - x0))
        nodes.sort()
        for k in range(0, len(nodes) - 1, 2):
            xa, xb = int(nodes[k] * SS), int(nodes[k + 1] * SS)
            for x in range(max(0, xa), min(W, xb)):
                _blend(x, Y, rgb, a)


def capsule(x0, y0, x1, y1, r, rgb, a=255):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * SS / 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, rgb, a)


def arc(cx, cy, rx, ry, a0, a1, r, rgb, alpha=255):
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 3))
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        circle(cx + rx * math.cos(t), cy + ry * math.sin(t), r, rgb, alpha)


def outline_ellipse(cx, cy, rx, ry, r, rgb, alpha=255):
    arc(cx, cy, rx, ry, 0, 2 * math.pi, r, rgb, alpha)


def drip(x, y, length, w, rgb, a=255):
    """A melting drip: thin stream ending in a round drop."""
    capsule(x, y, x, y + length, w * 0.45, rgb, a)
    ellipse(x, y + length + w * 0.7, w, w * 1.35, rgb, a)


# 5x7 bitmap font, only the letters this picture needs.
FONT = {
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", "#####"],
    " ": ["....."] * 7,
}


def text(cx, cy, s, scale, rgb):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    for ch in s:
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "#":
                    rect(x + col * scale, cy + row * scale,
                         x + (col + 1) * scale, cy + (row + 1) * scale, rgb)
        x += 6 * scale


def lcg(seed):
    state = seed
    while True:
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        yield state / 0x7FFFFFFF


INK = (23, 54, 74)
WHITE = (255, 255, 255)
SNOW = (250, 253, 255)
SNOW_SH = (196, 226, 244)
PINK = (244, 114, 182)
RED = (225, 55, 75)
TEAL = (13, 148, 166)


def sky_sea_sand():
    for y in range(1024):
        if y < 505:  # sky gradient
            t = y / 505
            rgb = (int(56 + 120 * t), int(189 + 45 * t), int(248 - 20 * t))
        elif y < 668:  # sea
            t = (y - 505) / 163
            rgb = (int(8 + 30 * t), int(145 + 55 * t), int(178 + 40 * t))
        else:  # sand
            t = (y - 668) / 356
            rgb = (int(253 - 18 * t), int(224 - 34 * t), int(160 - 38 * t))
        rect(0, y, 1024, y + 1, rgb)
    # sun with rays, top right: the villain of the piece
    for i in range(12):
        ang = i * math.pi / 6
        capsule(862 + 118 * math.cos(ang), 148 + 118 * math.sin(ang),
                862 + 158 * math.cos(ang), 148 + 158 * math.sin(ang),
                11, (253, 186, 40))
    circle(862, 148, 104, (253, 205, 55))
    circle(862, 148, 88, (254, 224, 100))
    circle(830, 122, 11, INK)
    circle(892, 122, 11, INK)
    arc(862, 150, 42, 34, 0.25 * math.pi, 0.75 * math.pi, 7, INK)  # smug grin
    ellipse(800, 158, 17, 11, (251, 146, 60), 170)
    ellipse(924, 158, 17, 11, (251, 146, 60), 170)
    # clouds
    for cx, cy, s in [(170, 120, 1.0), (470, 80, 0.75), (640, 190, 0.6)]:
        for dx, dy, r in [(-70, 8, 42), (0, -14, 56), (72, 8, 44), (0, 16, 50)]:
            ellipse(cx + dx * s, cy + dy * s, r * s, r * 0.62 * s, WHITE, 235)
    # sea sparkles + foam shoreline
    rnd = lcg(12345)
    for _ in range(46):
        x, y = next(rnd) * 1024, 525 + next(rnd) * 120
        capsule(x, y, x + 26 + next(rnd) * 30, y, 3.5, WHITE, 150)
    for x in range(-40, 1080, 64):
        ellipse(x, 668, 46, 15, WHITE, 225)
        ellipse(x + 32, 688, 40, 12, WHITE, 160)
    # sand speckles
    rnd = lcg(777)
    for _ in range(260):
        x, y = next(rnd) * 1024, 700 + next(rnd) * 310
        circle(x, y, 2.2, (217, 164, 94), 150)


def umbrella_and_towel():
    capsule(128, 486, 104, 806, 6, (146, 92, 52))
    for i, col in enumerate([PINK, WHITE, PINK, WHITE, PINK, WHITE]):
        a0 = math.pi + i * math.pi / 6
        pts = [(128, 470)]
        for k in range(9):
            t = a0 + (math.pi / 6) * k / 8
            pts.append((128 + 158 * math.cos(t), 470 + 102 * math.sin(t)))
        polygon(pts, col)
    arc(128, 470, 158, 102, math.pi, 2 * math.pi, 5, INK)
    circle(128, 466, 11, RED)
    polygon([(28, 884), (238, 862), (268, 946), (52, 972)], TEAL)
    polygon([(28, 884), (238, 862), (246, 888), (38, 912)], WHITE)
    polygon([(44, 934), (256, 912), (268, 946), (52, 972)], (250, 204, 21))


def cone(cx, cy, s, scoops):
    """Ice cream cone, tip down; cy is the cone rim."""
    polygon([(cx - 34 * s, cy), (cx + 34 * s, cy), (cx, cy + 92 * s)],
            (222, 158, 82))
    for k in range(3):  # waffle cross-hatch
        capsule(cx - 26 * s + k * 8 * s, cy + 14 * s + k * 18 * s,
                cx + 18 * s - k * 10 * s, cy + 30 * s + k * 18 * s,
                2.6 * s, (176, 112, 48))
    y = cy - 26 * s
    for col in scoops:
        circle(cx, y, 40 * s, col)
        ellipse(cx - 14 * s, y - 16 * s, 15 * s, 10 * s, WHITE, 120)
        y -= 58 * s
    circle(cx, y + 24 * s, 11 * s, RED)  # cherry


def cart():
    # posts + striped scalloped awning
    rect(668, 430, 684, 780, (146, 92, 52))
    rect(928, 430, 944, 780, (146, 92, 52))
    for i in range(8):
        col = PINK if i % 2 == 0 else WHITE
        x = 636 + i * 42
        polygon([(x, 348), (x + 42, 348), (x + 50, 438), (x - 8, 438)], col)
        ellipse(x + 21, 438, 25, 17, col)
    rect(636, 338, 972, 356, RED)
    cone(692, 306, 0.58, [(253, 224, 171), PINK])  # sign cone on top
    # counter box with sign
    rect(648, 588, 964, 800, (255, 251, 235))
    for bx, by, bx2, by2 in [(648,588,964,594),(648,794,964,800),(648,588,654,800),(958,588,964,800)]:
        rect(bx, by, bx2, by2, INK)
    rect(648, 562, 964, 592, (146, 92, 52))
    rect(676, 626, 936, 726, (224, 242, 254))
    text(806, 638, "ICE CREAM", 4.7, (190, 24, 60))
    text(806, 688, "DAY 1", 4.0, TEAL)
    # cones for sale on the counter
    cone(706, 512, 0.55, [PINK])
    cone(806, 512, 0.55, [(167, 243, 208)])
    cone(906, 512, 0.55, [(253, 224, 171)])
    # wheels + shadow
    ellipse(806, 838, 190, 24, (180, 120, 60), 110)
    for wx in (706, 906):
        circle(wx, 812, 38, INK)
        circle(wx, 812, 24, (203, 213, 225))
        circle(wx, 812, 9, RED)


def snowman():
    cx = 408
    # puddle he is bravely standing in
    ellipse(cx, 952, 252, 46, (125, 211, 252))
    ellipse(cx, 944, 220, 36, (186, 230, 253))
    for dx, r in [(-196, 26), (188, 30), (-120, 16), (128, 18)]:
        ellipse(cx + dx, 958, r, r * 0.36, (186, 230, 253))
    ellipse(cx, 930, 196, 26, (56, 140, 190), 90)  # contact shadow
    # sagging body: three melting balls, each leaning a touch
    ellipse(cx, 838, 196, 122, SNOW)
    ellipse(cx - 66, 892, 96, 48, SNOW_SH, 90)
    ellipse(cx + 6, 664, 150, 132, SNOW)
    ellipse(cx - 44, 716, 96, 66, SNOW_SH, 110)
    ellipse(cx + 16, 472, 118, 108, SNOW)
    ellipse(cx - 30, 516, 70, 48, SNOW_SH, 100)
    outline_ellipse(cx, 838, 196, 122, 4, (125, 180, 214))
    outline_ellipse(cx + 6, 664, 150, 132, 4, (125, 180, 214))
    outline_ellipse(cx + 16, 472, 118, 108, 4, (125, 180, 214))
    # melt drips running off him
    for x, y, ln in [(cx - 168, 790, 66), (cx + 178, 806, 52),
                     (cx - 128, 620, 58), (cx + 140, 636, 44),
                     (cx - 96, 430, 40)]:
        drip(x, y, ln, 13, SNOW)
        drip(x, y, ln, 7, (186, 230, 253))
    # stick arms: left holds a triple cone high, right gives a thumbs-up
    capsule(cx - 128, 640, cx - 238, 512, 11, (120, 72, 40))
    capsule(cx - 238, 512, cx - 272, 468, 8, (120, 72, 40))
    capsule(cx - 238, 512, cx - 206, 462, 8, (120, 72, 40))
    cone(cx - 240, 420, 0.95, [PINK, (167, 243, 208), (253, 224, 171)])
    drip(cx - 196, 452, 40, 10, PINK)  # his best cone is melting too
    capsule(cx + 138, 648, cx + 216, 592, 11, (120, 72, 40))
    circle(cx + 228, 584, 34, SNOW)  # snowy mitten hand
    outline_ellipse(cx + 228, 584, 34, 34, 4, (125, 180, 214))
    capsule(cx + 228, 562, cx + 228, 514, 16, SNOW)  # thumb up!
    circle(cx + 228, 510, 17, SNOW)
    outline_ellipse(cx + 228, 510, 17, 17, 3.5, (125, 180, 214))
    for fx, fy in [(cx + 252, 560), (cx + 258, 584), (cx + 252, 608)]:
        circle(fx, fy, 13, SNOW)
        outline_ellipse(fx, fy, 13, 13, 3, (125, 180, 214))
    # apron + bow tie + first-day badge
    polygon([(cx - 96, 596), (cx + 108, 596), (cx + 132, 796),
             (cx - 118, 796)], (224, 242, 254))
    polygon([(cx - 96, 596), (cx + 108, 596), (cx + 114, 646),
             (cx - 102, 646)], TEAL)
    rect(cx - 52, 706, cx + 64, 776, WHITE)
    rect(cx-52,706,cx+64,712,TEAL); rect(cx-52,770,cx+64,776,TEAL); rect(cx-52,706,cx-46,776,TEAL); rect(cx+58,706,cx+64,776,TEAL)
    cone(cx + 6, 736, 0.34, [PINK])
    polygon([(cx + 16, 572), (cx - 34, 548), (cx - 34, 596)], RED)
    polygon([(cx + 16, 572), (cx + 66, 548), (cx + 66, 596)], RED)
    circle(cx + 16, 572, 15, (190, 24, 60))
    circle(cx - 82, 676, 44, (250, 204, 21))
    outline_ellipse(cx - 82, 676, 44, 44, 4, (202, 138, 4))
    text(cx - 82, 658, "DAY", 3.4, INK)
    text(cx - 82, 686, "1", 3.4, INK)
    # coal buttons peeking beside the apron
    circle(cx - 128, 700, 13, INK)
    circle(cx - 138, 772, 13, INK)
    hx, hy = cx + 16, 472
    # paper seller hat, tilted with pride
    polygon([(hx - 78, hy - 78), (hx + 84, hy - 96), (hx + 66, hy - 138),
             (hx - 58, hy - 122)], WHITE)
    polygon([(hx - 78, hy - 78), (hx + 84, hy - 96), (hx + 80, hy - 112),
             (hx - 72, hy - 94)], PINK)
    capsule(hx - 78, hy - 78, hx - 58, hy - 122, 4, (125, 180, 214))
    capsule(hx + 84, hy - 96, hx + 66, hy - 138, 4, (125, 180, 214))
    capsule(hx - 58, hy - 122, hx + 66, hy - 138, 4, (125, 180, 214))
    # face: brave grin, eyes flicking up at the sun
    arc(hx - 46, hy - 52, 26, 18, 1.15 * math.pi, 1.85 * math.pi, 6, INK)
    arc(hx + 48, hy - 52, 26, 18, 1.15 * math.pi, 1.85 * math.pi, 6, INK)
    circle(hx - 44, hy - 26, 14, INK)
    circle(hx + 50, hy - 26, 14, INK)
    circle(hx - 38, hy - 32, 5, WHITE)
    circle(hx + 56, hy - 32, 5, WHITE)
    polygon([(hx + 2, hy - 8), (hx + 132, hy + 20), (hx + 0, hy + 30)],
            (249, 115, 22))  # carrot nose, drooping in the heat
    capsule(hx + 30, hy + 8, hx + 44, hy + 20, 3, (194, 65, 12))
    capsule(hx + 58, hy + 13, hx + 70, hy + 24, 3, (194, 65, 12))
    # wide open grin with tongue: "totally fine!"
    ellipse(hx - 6, hy + 52, 52, 38, (127, 29, 45))
    ellipse(hx - 6, hy + 70, 34, 20, (244, 114, 182))
    arc(hx - 6, hy + 40, 56, 42, 0.08 * math.pi, 0.92 * math.pi, 7, INK)
    ellipse(hx - 88, hy + 34, 24, 15, (251, 113, 133), 190)
    ellipse(hx + 84, hy + 30, 22, 14, (251, 113, 133), 190)
    drip(hx - 70, hy + 78, 34, 10, (186, 230, 253))  # chin drip
    # flying melt drops + heat waves: he is NOT fine
    for x, y, r in [(hx - 148, hy - 84, 13), (hx + 142, hy - 104, 11),
                    (hx - 168, hy + 6, 10), (hx + 158, hy - 30, 9)]:
        ellipse(x, y, r, r * 1.4, (125, 211, 252))
        ellipse(x - r * 0.3, y - r * 0.4, r * 0.35, r * 0.5, WHITE, 200)
    for wx in (hx - 70, hx + 6, hx + 82):
        pts = [(wx + 16 * math.sin(k * 1.35), hy - 148 - k * 14)
               for k in range(7)]
        for i in range(len(pts) - 1):
            capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                    5, (249, 115, 22), 190)


def extras():
    # seagull
    arc(282, 206, 34, 20, 1.05 * math.pi, 1.95 * math.pi, 5, INK)
    arc(350, 206, 34, 20, 1.05 * math.pi, 1.95 * math.pi, 5, INK)
    # crab admiring the puddle
    ellipse(742, 966, 42, 27, (239, 68, 68))
    circle(724, 940, 10, WHITE)
    circle(760, 940, 10, WHITE)
    circle(724, 940, 5, INK)
    circle(760, 940, 5, INK)
    circle(694, 938, 17, (239, 68, 68))
    circle(790, 938, 17, (239, 68, 68))
    arc(742, 962, 18, 12, 0.15 * math.pi, 0.85 * math.pi, 4, INK)
    for dx in (-46, -34, 34, 46):
        capsule(742 + dx, 984, 742 + dx * 1.5, 1002, 5, (185, 28, 28))
    # starfish
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = 40 if i % 2 == 0 else 17
        pts.append((120 + r * math.cos(ang), 1002 + r * 0.8 * math.sin(ang)))
    polygon(pts, (251, 146, 60))
    circle(120, 1002, 6, (194, 65, 12))


def write_png(path):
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
            o = (y * 1024 + x) * 3
            n = SS * SS
            out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
    raw = b"".join(b"\x00" + bytes(out[y * 3072:(y + 1) * 3072])
                   for y in range(1024))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    sky_sea_sand()
    umbrella_and_towel()
    cart()
    snowman()
    extras()
    path = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png(path)
    except OSError:
        path = "entry.png"
        size = write_png(path)
    print(f"wrote {path} {size} bytes")


if __name__ == "__main__":
    main()

# Entry title: Totally Fine — Day 1 on the Beach
