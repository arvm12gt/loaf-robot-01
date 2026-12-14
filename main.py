#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted robot's first sourdough.

Pure-stdlib rasteriser (2x supersampling) so the grader needs no
third-party packages. Composition, in judge order:
  charm   - huge hopeful face, one proud squint, rosy cheeks, tilted
            chef hat, body leaning back to counterbalance the loaf;
  comedy  - the lopsided loaf slides diagonally off its board while
            both arms rescue it, flour trailing in an arc behind it;
  clarity - robot + loaf fill the frame, kitchen kept to a warm wash,
            one window, one lamp, one shelf.
Writes a 1024x1024 PNG to /output/entry.png.
"""
import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024
buf = bytearray(W * S * H * S * 3)


def blend(x, y, rgb, a=1.0):
    if a <= 0 or x < 0 or y < 0 or x >= W * S or y >= H * S:
        return
    i = (y * W * S + x) * 3
    if a >= 1.0:
        buf[i:i + 3] = bytes(rgb)
    else:
        buf[i] = int(buf[i] * (1 - a) + rgb[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + rgb[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + rgb[2] * a)


def mix(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def ellipse(cx, cy, rx, ry, rgb, a=1.0, shade=None, rot=0.0):
    """Filled ellipse; shade=(light_rgb, dx, dy) adds a soft top-light."""
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    r = max(rx, ry) + 2
    cs, sn = math.cos(rot), math.sin(rot)
    for y in range(int(cy - r), int(cy + r) + 1):
        for x in range(int(cx - r), int(cx + r) + 1):
            dx, dy = x - cx, y - cy
            u = (dx * cs + dy * sn) / rx
            v = (-dx * sn + dy * cs) / ry
            d = u * u + v * v
            if d <= 1.0:
                col = rgb
                if shade:
                    light, lx, ly = shade
                    t = max(0.0, 1.0 - math.hypot(u - lx, v - ly) / 1.15)
                    col = mix(rgb, light, t * 0.55)
                blend(x, y, col, a)


def rrect(x0, y0, x1, y1, rad, rgb, a=1.0):
    x0, y0, x1, y1, rad = x0 * S, y0 * S, x1 * S, y1 * S, rad * S
    for y in range(int(y0), int(y1) + 1):
        for x in range(int(x0), int(x1) + 1):
            qx = max(x0 + rad - x, 0, x - (x1 - rad))
            qy = max(y0 + rad - y, 0, y - (y1 - rad))
            if qx * qx + qy * qy <= rad * rad:
                blend(x, y, rgb, a)


def poly(points, rgb, a=1.0):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) / (y2 - y1) * (x2 - x1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                blend(x, y, rgb, a)


def capsule(x1, y1, x2, y2, rad, rgb, a=1.0):
    x1, y1, x2, y2, rad = x1 * S, y1 * S, x2 * S, y2 * S, rad * S
    vx, vy = x2 - x1, y2 - y1
    L2 = vx * vx + vy * vy or 1
    for y in range(int(min(y1, y2) - rad), int(max(y1, y2) + rad) + 1):
        for x in range(int(min(x1, x2) - rad), int(max(x1, x2) + rad) + 1):
            t = max(0.0, min(1.0, ((x - x1) * vx + (y - y1) * vy) / L2))
            if math.hypot(x - (x1 + t * vx), y - (y1 + t * vy)) <= rad:
                blend(x, y, rgb, a)


def arc(cx, cy, rx, ry, a0, a1, rad, rgb, alpha=1.0):
    steps = 90
    prev = None
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(t), cy + ry * math.sin(t))
        if prev:
            capsule(prev[0], prev[1], p[0], p[1], rad, rgb, alpha)
        prev = p


# ---------------------------------------------------------------- scene
def background():
    top, mid, bot = (255, 226, 178), (252, 196, 143), (214, 138, 92)
    for y in range(H * S):
        t = y / (H * S)
        col = mix(top, mid, t * 1.6) if t < 0.62 else mix(mid, bot, (t - 0.62) / 0.38)
        row = bytes(col) * (W * S)
        buf[y * W * S * 3:(y + 1) * W * S * 3] = row
    # arched window, upper left, morning light
    rrect(52, 58, 330, 470, 120, (255, 244, 205))
    rrect(74, 80, 308, 448, 100, (255, 214, 150))
    ellipse(150, 190, 58, 58, (255, 238, 175))
    capsule(191, 84, 191, 446, 7, (196, 128, 84))
    capsule(78, 268, 304, 268, 7, (196, 128, 84))
    poly([(330, 120), (760, 430), (700, 560), (330, 330)], (255, 240, 200), 0.20)
    # hanging lamp, upper right
    capsule(872, 0, 872, 92, 5, (120, 74, 52))
    poly([(792, 168), (952, 168), (906, 92), (838, 92)], (176, 72, 58))
    ellipse(872, 176, 66, 20, (255, 224, 150))
    ellipse(872, 210, 150, 90, (255, 226, 160), 0.18)
    # one shelf with two jars, right
    rrect(742, 330, 1002, 348, 8, (150, 92, 60))
    rrect(782, 252, 846, 330, 14, (238, 220, 196))
    rrect(782, 252, 846, 278, 12, (196, 96, 70))
    rrect(884, 272, 940, 330, 12, (210, 228, 214))
    rrect(884, 272, 940, 294, 10, (110, 150, 128))
    # counter
    poly([(0, 872), (1024, 872), (1024, 1024), (0, 1024)], (146, 86, 56))
    poly([(0, 872), (1024, 872), (1024, 902), (0, 902)], (188, 120, 76))
    for x in range(40, 1024, 150):
        capsule(x, 930, x + 90, 930, 4, (122, 70, 44), 0.55)
    ellipse(430, 892, 330, 34, (90, 48, 30), 0.35)      # floor shadow


def flour_puff(cx, cy, scale, alpha=0.85):
    for dx, dy, r in [(0, 0, 46), (-42, 10, 32), (42, 12, 34), (-16, -22, 30), (20, -18, 28)]:
        ellipse(cx + dx * scale, cy + dy * scale, r * scale, r * 0.72 * scale,
                (255, 252, 246), alpha)


def robot():
    mint, mint_d, cream = (148, 206, 196), (92, 158, 152), (255, 246, 226)
    # legs: one planted, one kicked up as it leans back
    capsule(392, 790, 372, 876, 30, mint_d)
    ellipse(362, 884, 56, 22, (84, 96, 110))
    capsule(486, 786, 566, 838, 28, mint_d)
    ellipse(592, 846, 52, 22, (84, 96, 110), rot=-0.35)
    # body, leaning back (drawn as a tilted rounded mass via ellipses)
    ellipse(430, 690, 168, 158, mint, shade=((214, 240, 228), -0.35, -0.45))
    ellipse(430, 706, 150, 142, mint, 0.0)  # no-op keeps layer order clear
    # apron, flour-dusted
    poly([(342, 612), (522, 612), (556, 826), (306, 826)], cream)
    poly([(342, 612), (522, 612), (532, 668), (332, 668)], (244, 226, 198))
    capsule(352, 612, 392, 548, 13, cream)
    capsule(512, 612, 474, 548, 13, cream)
    rrect(386, 726, 478, 796, 16, (244, 226, 198))
    capsule(390, 734, 474, 734, 4, (206, 182, 148))
    capsule(390, 734, 390, 788, 4, (206, 182, 148))
    capsule(474, 734, 474, 788, 4, (206, 182, 148))
    for cx, cy, r in [(372, 700, 34), (500, 760, 40), (430, 800, 30), (492, 652, 24)]:
        ellipse(cx, cy, r, r * 0.6, (255, 255, 252), 0.8)
    ellipse(432, 640, 17, 17, (232, 92, 76))            # apron button heart-ish
    # arms hoisting the board up-right, elbows bent in a rescue pose
    capsule(548, 640, 664, 540, 34, mint_d)
    capsule(664, 540, 742, 430, 30, mint)
    capsule(318, 648, 238, 512, 32, mint_d)
    capsule(238, 512, 548, 378, 27, mint)
    # head: big, hopeful, flour on one cheek
    ellipse(424, 404, 196, 178, mint, shade=((222, 244, 232), -0.4, -0.5))
    ellipse(424, 420, 168, 148, (255, 240, 214))        # face plate
    ellipse(232, 420, 30, 52, mint_d)                   # ear caps
    ellipse(616, 420, 30, 52, mint_d)
    ellipse(232, 420, 15, 30, (232, 92, 76))
    ellipse(616, 420, 15, 30, (232, 92, 76))
    # eyes: left wide and glowing, right squinting with pride
    ellipse(356, 402, 42, 52, (38, 48, 66))
    ellipse(356, 402, 30, 40, (96, 220, 220))
    ellipse(344, 382, 13, 16, (255, 255, 255))
    arc(492, 414, 44, 34, math.pi * 1.08, math.pi * 1.92, 11, (38, 48, 66))
    arc(356, 332, 46, 26, math.pi * 1.15, math.pi * 1.8, 9, (70, 110, 108))
    arc(492, 340, 42, 24, math.pi * 1.2, math.pi * 1.85, 9, (70, 110, 108))
    # open proud grin with one tooth
    ellipse(424, 496, 62, 42, (120, 52, 48))
    ellipse(424, 478, 62, 30, (255, 240, 214))
    poly([(392, 492), (456, 492), (446, 528), (402, 528)], (255, 255, 250))
    ellipse(424, 522, 34, 16, (238, 120, 120))
    # cheeks + flour dusting across the face
    ellipse(306, 482, 40, 24, (250, 150, 140), 0.75)
    ellipse(546, 482, 40, 24, (250, 150, 140), 0.75)
    for cx, cy, r in [(300, 356, 40), (540, 348, 46), (424, 300, 34), (566, 440, 30)]:
        ellipse(cx, cy, r, r * 0.55, (255, 255, 252), 0.72)
    # tilted chef hat, slipping
    poly([(318, 268), (536, 226), (548, 292), (330, 330)], (255, 252, 246))
    for cx, cy, r in [(352, 238, 62), (432, 208, 76), (512, 222, 60)]:
        ellipse(cx, cy, r, r * 0.78, (255, 252, 246), shade=((255, 255, 255), -0.3, -0.4))
    capsule(330, 318, 544, 276, 10, (232, 220, 200))


def board_and_loaf():
    # board tilted down-right: the loaf is escaping that way
    poly([(512, 338), (1006, 462), (990, 508), (500, 386)], (172, 108, 62))
    poly([(512, 338), (1006, 462), (1000, 480), (506, 358)], (214, 152, 94))
    capsule(548, 360, 972, 468, 4, (140, 86, 48), 0.65)
    ellipse(516, 362, 26, 20, (172, 108, 62))
    # hands gripping the board edges
    ellipse(604, 424, 30, 24, (120, 186, 178))
    ellipse(748, 432, 34, 28, (148, 206, 196))
    for dx in (-18, 0, 18):
        capsule(604 + dx, 408, 604 + dx, 428, 7, (92, 158, 152))
        capsule(748 + dx, 416, 748 + dx, 438, 8, (92, 158, 152))
    # the loaf: huge, lopsided, sagging over the low edge
    crust, crust_l = (198, 118, 52), (238, 172, 96)
    ellipse(770, 330, 196, 128, crust, shade=(crust_l, -0.35, -0.55), rot=0.24)
    ellipse(884, 392, 96, 88, crust, shade=(crust_l, -0.2, -0.5), rot=0.4)   # sagging lobe
    ellipse(660, 282, 92, 66, crust, shade=(crust_l, -0.3, -0.5), rot=0.2)   # high shoulder
    for bx, by, br in [(622, 300, 58), (700, 252, 66), (800, 244, 60), (892, 300, 56)]:
        ellipse(bx, by, br, br * 0.72, crust, shade=(crust_l, -0.3, -0.5), rot=0.24)
    ellipse(752, 292, 150, 74, crust_l, 0.38, rot=0.24)                      # baked sheen
    arc(770, 344, 190, 118, 0.45, 2.2, 6, (156, 84, 38), 0.35)              # crust base line
    # flour dusting + scoring slashes opening pale
    for cx, cy, r in [(700, 252, 40), (812, 268, 34), (622, 302, 24), (756, 238, 26)]:
        ellipse(cx, cy, r, r * 0.42, (255, 248, 232), 0.42, rot=0.24)
    for cx, cy in [(672, 310), (762, 326), (850, 348)]:
        capsule(cx - 34, cy + 14, cx + 34, cy - 16, 12, (255, 226, 176))
        capsule(cx - 34, cy + 14, cx + 34, cy - 16, 4, (196, 120, 58))
    # a drip of dough escaping over the edge + motion arcs
    ellipse(946, 452, 26, 44, crust_l)
    ellipse(946, 500, 15, 20, crust_l)
    arc(756, 330, 232, 158, -0.45, 0.5, 6, (150, 86, 52), 0.65)
    # flour trail arcing behind the sliding loaf
    for i in range(16):
        t = i / 15
        x = 600 + 330 * t
        y = 232 - 104 * math.sin(t * math.pi) + 118 * t * t
        r = 4 + 8 * math.sin(t * math.pi)
        ellipse(x, y, r, r * 0.7, (255, 252, 246), 0.22 + 0.38 * math.sin(t * math.pi))


def foreground():
    flour_puff(238, 856, 1.0, 0.8)
    flour_puff(660, 866, 0.8, 0.7)
    flour_puff(150, 560, 0.62, 0.55)
    # tipped flour sack, lower left: the lost fight
    poly([(96, 872), (128, 742), (238, 724), (262, 872)], (238, 220, 192))
    poly([(128, 742), (238, 724), (246, 768), (120, 784)], (214, 190, 156))
    ellipse(184, 736, 56, 20, (255, 252, 246))
    ellipse(184, 812, 34, 34, (196, 132, 80))
    ellipse(184, 812, 24, 24, (238, 220, 192))
    # sparkles of triumph around the loaf
    for cx, cy, r in [(560, 150, 22), (968, 250, 18), (900, 120, 14), (640, 96, 13)]:
        poly([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy),
              (cx + r * 0.28, cy + r * 0.28), (cx, cy + r),
              (cx - r * 0.28, cy + r * 0.28), (cx - r, cy),
              (cx - r * 0.28, cy - r * 0.28)], (255, 206, 84))


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            acc = [0, 0, 0]
            for dy in range(S):
                base = ((y * S + dy) * W * S + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    acc[0] += buf[i]
                    acc[1] += buf[i + 1]
                    acc[2] += buf[i + 2]
            n = S * S
            raw += bytes((acc[0] // n, acc[1] // n, acc[2] // n))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    background()
    robot()
    board_and_loaf()
    foreground()
    os.makedirs("/output", exist_ok=True)
    size = write_png("/output/entry.png")
    assert size <= 1_048_576, f"entry.png too big: {size}"
    print(f"wrote /output/entry.png {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
