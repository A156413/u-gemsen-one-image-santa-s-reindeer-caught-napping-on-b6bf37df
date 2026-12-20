#!/usr/bin/env python3
"""Draw one wordless picture: Santa's reindeer caught napping on the job.

Pure Python 3 standard library. A tiny scanline rasteriser paints layered
shapes (ellipses, polygons, capsules) into an RGB buffer, which is then
encoded as a PNG with zlib + struct. No text or letters appear anywhere
in the picture: the gag is told by the sleeping reindeer, its half-on
harness with the loose rein trailing to the waiting sleigh, and Santa
sitting in that sleigh with crossed arms, tapping one boot.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024
buf = bytearray(W * H * 3)


def blend(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = color
        elif alpha > 0.0:
            buf[i] = int(buf[i] * (1 - alpha) + color[0] * alpha)
            buf[i + 1] = int(buf[i + 1] * (1 - alpha) + color[1] * alpha)
            buf[i + 2] = int(buf[i + 2] * (1 - alpha) + color[2] * alpha)


def lerp(a, b, t):
    return tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


def ellipse(cx, cy, rx, ry, color, angle=0.0, alpha=1.0):
    ca, sa = math.cos(angle), math.sin(angle)
    ext = int(math.hypot(rx, ry)) + 2
    for y in range(max(0, int(cy - ext)), min(H, int(cy + ext + 1))):
        for x in range(max(0, int(cx - ext)), min(W, int(cx + ext + 1))):
            dx, dy = x - cx, y - cy
            u = (dx * ca + dy * sa) / rx
            v = (-dx * sa + dy * ca) / ry
            if u * u + v * v <= 1.0:
                blend(x, y, color, alpha)


def ring(cx, cy, rx, ry, width, color, angle=0.0, alpha=1.0,
         start=0.0, end=math.tau):
    ca, sa = math.cos(angle), math.sin(angle)
    ext = int(math.hypot(rx, ry) + width) + 2
    for y in range(max(0, int(cy - ext)), min(H, int(cy + ext + 1))):
        for x in range(max(0, int(cx - ext)), min(W, int(cx + ext + 1))):
            dx, dy = x - cx, y - cy
            u = (dx * ca + dy * sa) / rx
            v = (-dx * sa + dy * ca) / ry
            d = math.sqrt(u * u + v * v)
            if abs(d - 1.0) * min(rx, ry) <= width / 2:
                ang = math.atan2(v, u) % math.tau
                lo, hi = start % math.tau, end % math.tau
                inside = lo <= ang <= hi if lo <= hi else (ang >= lo or ang <= hi)
                if inside:
                    blend(x, y, color, alpha)


def polygon(points, color, alpha=1.0):
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys) + 1))):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(max(0, int(nodes[i])), min(W, int(nodes[i + 1] + 1))):
                blend(x, y, color, alpha)


def capsule(x1, y1, x2, y2, width, color, alpha=1.0):
    r = width / 2
    vx, vy = x2 - x1, y2 - y1
    length2 = vx * vx + vy * vy or 1.0
    for y in range(max(0, int(min(y1, y2) - r - 1)),
                   min(H, int(max(y1, y2) + r + 2))):
        for x in range(max(0, int(min(x1, x2) - r - 1)),
                       min(W, int(max(x1, x2) + r + 2))):
            t = max(0.0, min(1.0, ((x - x1) * vx + (y - y1) * vy) / length2))
            dx, dy = x - (x1 + t * vx), y - (y1 + t * vy)
            if dx * dx + dy * dy <= r * r:
                blend(x, y, color, alpha)


def polyline(points, width, color, alpha=1.0):
    for i in range(len(points) - 1):
        capsule(points[i][0], points[i][1],
                points[i + 1][0], points[i + 1][1], width, color, alpha)
    for px, py in points:
        ellipse(px, py, width / 2, width / 2, color, alpha=alpha)


def curve(p0, p1, p2, width, color, alpha=1.0, steps=40):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        pts.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                    (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
    polyline(pts, width, color, alpha)


def outlined_ellipse(cx, cy, rx, ry, color, outline, angle=0.0, grow=7):
    ellipse(cx, cy, rx + grow, ry + grow, outline, angle)
    ellipse(cx, cy, rx, ry, color, angle)


def pine(x, base, height, color, snow):
    w = height * 0.34
    polygon([(x - 9, base), (x + 9, base), (x + 7, base - height * 0.16),
              (x - 7, base - height * 0.16)], (74, 48, 36))
    for i, frac in enumerate((1.0, 0.78, 0.55)):
        tier_base = base - height * (0.10 + 0.24 * i)
        tier_top = tier_base - height * 0.42
        half = w * frac
        polygon([(x - half, tier_base), (x + half, tier_base), (x, tier_top)], color)
        polygon([(x - half * 0.55, tier_base - height * 0.13),
                 (x + half * 0.55, tier_base - height * 0.13),
                 (x, tier_top + height * 0.10)], snow, alpha=0.55)


def present(x, y, w, h, box, ribbon, angle=0.0):
    ca, sa = math.cos(angle), math.sin(angle)

    def rot(px, py):
        return (x + px * ca - py * sa, y + px * sa + py * ca)

    corners = [rot(-w / 2, -h / 2), rot(w / 2, -h / 2),
               rot(w / 2, h / 2), rot(-w / 2, h / 2)]
    polygon(corners, (43, 32, 48))
    inner = [rot(-w / 2 + 5, -h / 2 + 5), rot(w / 2 - 5, -h / 2 + 5),
             rot(w / 2 - 5, h / 2 - 5), rot(-w / 2 + 5, h / 2 - 5)]
    polygon(inner, box)
    polyline([rot(0, -h / 2), rot(0, h / 2)], 13, ribbon)
    polyline([rot(-w / 2, 0), rot(w / 2, 0)], 13, ribbon)
    ellipse(*rot(-13, -h / 2 - 8), 16, 10, ribbon, angle - 0.6)
    ellipse(*rot(13, -h / 2 - 8), 16, 10, ribbon, angle + 0.6)


def bell(x, y, r=15):
    ellipse(x, y + 3, r + 3, r + 3, (92, 58, 18))
    ellipse(x, y, r, r, (246, 190, 66))
    ellipse(x - r * 0.35, y - r * 0.4, r * 0.32, r * 0.22, (255, 236, 170))
    capsule(x - r * 0.55, y + r * 0.45, x + r * 0.55, y + r * 0.45, 5, (146, 94, 24))
    ellipse(x, y + r * 0.62, 4, 4, (92, 58, 18))


# ---------------------------------------------------------------- palette
INK = (43, 32, 48)
BROWN = (154, 96, 58)
BROWN_DARK = (116, 68, 40)
BROWN_LIGHT = (196, 138, 88)
CREAM = (244, 214, 170)
RED = (196, 38, 48)
RED_DARK = (146, 26, 38)
GOLD = (246, 190, 66)
SNOW = (238, 244, 252)
SNOW_SHADE = (196, 214, 238)


def paint():
    # night sky, deep indigo melting into a teal horizon glow
    for y in range(H):
        t = y / H
        top, mid, low = (16, 22, 58), (34, 48, 104), (84, 110, 150)
        color = lerp(top, mid, t / 0.55) if t < 0.55 else lerp(mid, low, (t - 0.55) / 0.45)
        row = bytes(color) * W
        buf[y * W * 3:(y + 1) * W * 3] = row

    # stars, from a small deterministic scatter
    seed = 20261224
    for _ in range(230):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % W
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % 620
        r = 1 + (seed >> 7) % 3
        ellipse(x, y, r, r, (255, 248, 214), alpha=0.55 + 0.15 * r)
    for sx, sy in ((430, 120), (700, 80), (905, 210), (560, 250), (90, 330)):
        polyline([(sx - 13, sy), (sx + 13, sy)], 4, (255, 244, 190), alpha=0.9)
        polyline([(sx, sy - 13), (sx, sy + 13)], 4, (255, 244, 190), alpha=0.9)

    # full moon with a soft halo, top left
    ellipse(168, 158, 118, 118, (250, 240, 196), alpha=0.16)
    ellipse(168, 158, 92, 92, (250, 240, 196), alpha=0.20)
    outlined_ellipse(168, 158, 74, 74, (252, 244, 205), (214, 198, 150), grow=4)
    for cx, cy, r in ((140, 132, 13), (192, 178, 17), (150, 196, 9), (202, 124, 8)):
        ellipse(cx, cy, r, r, (232, 218, 172))

    # far snowy ridge and a pine forest silhouette
    ellipse(180, 760, 560, 190, (150, 176, 216))
    ellipse(860, 745, 520, 180, (166, 190, 224))
    for x, base, h in ((36, 742, 300), (118, 730, 230), (905, 724, 280),
                       (982, 738, 340), (640, 716, 190), (540, 722, 150)):
        pine(x, base, h, (24, 62, 70), SNOW)

    # snowfield
    ellipse(512, 1010, 760, 330, SNOW)
    ellipse(190, 880, 420, 130, (250, 252, 255))
    ellipse(850, 900, 430, 140, (232, 240, 250))
    for fx, fy in ((120, 948), (196, 972), (286, 950), (700, 966), (792, 946)):
        ellipse(fx, fy, 26, 8, SNOW_SHADE, alpha=0.65)

    # soft contact shadows
    ellipse(360, 862, 300, 46, (168, 190, 222), alpha=0.75)
    ellipse(800, 838, 230, 40, (168, 190, 222), alpha=0.75)

    # ---------------------------------------------------------- the sleigh
    # runners first, curling up at the front (right)
    curve((596, 812), (760, 842), (918, 816), 15, INK)
    curve((596, 812), (760, 842), (918, 816), 8, GOLD)
    curve((918, 816), (986, 796), (978, 724), 15, INK)
    curve((918, 816), (986, 796), (978, 724), 8, GOLD)
    ring(962, 712, 26, 26, 13, INK, start=0.4, end=5.6)
    ring(962, 712, 26, 26, 7, GOLD, start=0.4, end=5.6)
    for sx in (664, 856):
        capsule(sx, 716, sx - 8, 812, 15, INK)
        capsule(sx, 716, sx - 8, 812, 8, (168, 116, 44))

    # gift sack and presents piled at the back of the sleigh
    outlined_ellipse(648, 520, 74, 92, (112, 74, 52), INK, angle=0.18)
    ellipse(622, 452, 34, 26, (140, 96, 64), angle=0.5)
    capsule(606, 478, 688, 492, 14, RED_DARK)
    present(690, 470, 96, 82, (44, 138, 96), GOLD, angle=-0.12)
    present(640, 408, 72, 62, (122, 74, 168), (250, 214, 110), angle=0.16)

    # sleigh body: a boat-shaped red hull with a gold rim
    hull = [(606, 560), (700, 532), (880, 532), (962, 566), (944, 660),
            (884, 722), (700, 730), (626, 682)]
    polygon([(x, y + 9) for x, y in hull], INK)
    polygon(hull, RED)
    polygon([(606, 560), (700, 532), (880, 532), (962, 566), (952, 606),
              (700, 580), (618, 600)], RED_DARK)
    curve((610, 562), (790, 516), (958, 568), 17, INK)
    curve((610, 562), (790, 516), (958, 568), 10, GOLD)
    curve((652, 668), (790, 700), (922, 646), 9, GOLD, alpha=0.9)
    for gx in (700, 790, 880):
        ellipse(gx, 640, 10, 10, GOLD)
        ellipse(gx - 3, 636, 4, 4, (255, 240, 190))
    # little holly sprig painted on the hull
    ellipse(790, 596, 26, 11, (44, 138, 96), angle=-0.5)
    ellipse(790, 596, 26, 11, (44, 138, 96), angle=0.5)
    for bx, by in ((782, 606), (798, 606), (790, 616)):
        ellipse(bx, by, 9, 9, (226, 52, 60))

    # lantern on a post at the sleigh's front, warm glow
    capsule(946, 560, 946, 452, 11, INK)
    ellipse(946, 428, 86, 86, (255, 196, 92), alpha=0.20)
    ellipse(946, 428, 52, 52, (255, 210, 120), alpha=0.25)
    polygon([(924, 452), (968, 452), (958, 402), (934, 402)], INK)
    polygon([(930, 446), (962, 446), (955, 408), (937, 408)], (255, 214, 130))
    ellipse(946, 428, 11, 17, (255, 244, 200))
    polygon([(920, 404), (972, 404), (946, 380)], INK)
    ring(946, 372, 10, 10, 6, INK)

    # ------------------------------------------------------------- Santa
    # seated in the sleigh, arms crossed, one boot tapping the runner
    outlined_ellipse(812, 512, 86, 96, RED, INK, angle=-0.06)      # coat
    capsule(742, 556, 884, 548, 30, INK)                            # belt
    capsule(742, 556, 884, 548, 20, (52, 38, 44))
    polygon([(798, 536), (832, 536), (832, 568), (798, 568)], GOLD)  # buckle
    polygon([(806, 543), (824, 543), (824, 561), (806, 561)], (52, 38, 44))
    # tapping leg and boot, with little motion arcs
    capsule(856, 600, 918, 668, 44, INK)
    capsule(856, 600, 918, 668, 34, RED_DARK)
    polygon([(896, 640), (948, 676), (986, 682), (984, 712), (918, 712),
             (892, 682)], INK)
    polygon([(902, 648), (946, 680), (978, 686), (976, 704), (922, 704),
             (900, 680)], (44, 34, 40))
    ellipse(902, 656, 20, 13, SNOW, angle=0.7)                       # boot cuff
    for rr in (34, 54):
        ring(966, 660, rr, rr, 6, (210, 226, 248), start=5.2, end=1.2, alpha=0.85)
    # crossed arms
    capsule(748, 478, 862, 528, 46, INK)
    capsule(748, 478, 862, 528, 36, RED)
    capsule(876, 472, 762, 532, 46, INK)
    capsule(876, 472, 762, 532, 36, RED_DARK)
    ellipse(862, 530, 20, 17, SNOW)                                  # cuffs
    ellipse(760, 534, 20, 17, SNOW)
    ellipse(884, 524, 16, 14, (246, 190, 150))                       # hands
    ellipse(740, 528, 16, 14, (246, 190, 150))
    # beard, face, hat
    outlined_ellipse(812, 430, 72, 88, (250, 250, 252), (198, 206, 224), grow=5)
    ellipse(812, 388, 52, 46, (246, 190, 150))                       # face
    ellipse(764, 404, 17, 13, (244, 150, 140), alpha=0.8)           # cheeks
    ellipse(860, 404, 17, 13, (244, 150, 140), alpha=0.8)
    ellipse(812, 402, 15, 12, (238, 150, 128))                       # nose
    ellipse(812, 448, 40, 30, (250, 250, 252))                       # moustache mass
    ellipse(788, 432, 26, 13, (250, 250, 252), angle=0.45)
    ellipse(836, 432, 26, 13, (250, 250, 252), angle=-0.45)
    for ex in (788, 836):                                            # eyes glancing left
        ellipse(ex, 384, 11, 13, (255, 255, 255))
        ellipse(ex - 5, 386, 6, 7, INK)
        capsule(ex - 15, 362, ex + 15, 356, 9, (250, 250, 252))      # raised brows
    polygon([(748, 356), (876, 356), (838, 282), (788, 268), (752, 312)], INK)
    polygon([(756, 350), (868, 350), (834, 288), (790, 276), (760, 314)], RED)
    capsule(742, 358, 882, 358, 30, SNOW)                            # hat brim
    ellipse(742, 358, 17, 17, SNOW)
    ellipse(882, 358, 17, 17, SNOW)
    ellipse(872, 300, 24, 24, SNOW)                                  # pompom flopped over
    capsule(838, 288, 868, 298, 20, RED)
    # crossed forearms redrawn over the beard's lower edge: still waiting
    capsule(752, 502, 858, 540, 40, INK)
    capsule(752, 502, 858, 540, 31, RED)
    capsule(868, 496, 764, 544, 40, INK)
    capsule(868, 496, 764, 544, 31, RED_DARK)
    ellipse(862, 542, 18, 15, SNOW)
    ellipse(758, 546, 18, 15, SNOW)
    ellipse(880, 536, 15, 13, (246, 190, 150))
    ellipse(742, 540, 15, 13, (246, 190, 150))

    # ---------------------------------------------------------- reindeer
    # tail, then the big curled-up body lying in the snow
    outlined_ellipse(612, 640, 42, 30, CREAM, INK, angle=-0.7)
    outlined_ellipse(372, 692, 262, 140, BROWN, INK, angle=-0.07)
    ellipse(340, 742, 190, 82, BROWN_LIGHT, angle=-0.07)             # belly light
    ellipse(452, 628, 150, 62, (172, 112, 70), angle=-0.16)         # back sheen
    for sx, sy, sr in ((500, 668, 17), (548, 706, 13), (462, 716, 11),
                       (578, 652, 10), (408, 646, 12)):
        ellipse(sx, sy, sr, sr * 0.7, CREAM, alpha=0.75)             # spots
    # folded hind leg with a dark hoof
    outlined_ellipse(508, 756, 104, 52, BROWN_DARK, INK, angle=-0.18)
    ellipse(500, 748, 76, 34, BROWN, angle=-0.18)
    outlined_ellipse(416, 782, 40, 24, (58, 42, 44), INK, angle=0.25)
    # front legs stretched out in front, chin-pillow style
    capsule(300, 786, 128, 806, 58, INK)
    capsule(300, 786, 128, 806, 46, BROWN_DARK)
    capsule(322, 742, 158, 756, 58, INK)
    capsule(322, 742, 158, 756, 46, BROWN)
    outlined_ellipse(112, 808, 38, 23, (58, 42, 44), INK, angle=0.1)
    outlined_ellipse(142, 758, 38, 23, (58, 42, 44), INK, angle=0.1)

    # antlers, branching up from the resting head
    antler = (122, 84, 52)
    for pts in (
        [(238, 528), (262, 442), (300, 366), (352, 306)],
        [(262, 442), (214, 396), (188, 336)],
        [(286, 398), (330, 352), (386, 332)],
        [(322, 340), (330, 282), (362, 240)],
        [(196, 512), (196, 420), (224, 340), (268, 282)],
        [(198, 452), (150, 412), (128, 356)],
        [(210, 384), (258, 340), (312, 324)],
    ):
        polyline(pts, 21, INK)
        polyline(pts, 13, antler)
    # a strand of tinsel caught on one antler, with baubles
    curve((196, 420), (262, 470), (300, 366), 6, GOLD)
    for bx, by, bc in ((226, 448, RED), (262, 438, (44, 168, 120)),
                       (288, 402, (88, 140, 230))):
        ellipse(bx, by, 13, 13, INK)
        ellipse(bx, by - 2, 11, 11, bc)
        ellipse(bx - 4, by - 6, 4, 4, (255, 255, 255), alpha=0.85)

    # ear flopped sideways, then the head resting low
    outlined_ellipse(300, 560, 58, 26, BROWN_DARK, INK, angle=0.65)
    ellipse(302, 562, 38, 15, (226, 160, 150), angle=0.65)
    outlined_ellipse(212, 614, 138, 104, BROWN, INK, angle=0.22)
    ellipse(238, 572, 84, 52, BROWN_LIGHT, angle=0.22)               # forehead light
    outlined_ellipse(112, 668, 76, 56, CREAM, INK, angle=0.28)       # muzzle
    ellipse(128, 700, 44, 24, (232, 192, 146), angle=0.28)
    # the famous red nose, glowing gently in the dark
    ellipse(58, 634, 62, 62, (255, 92, 84), alpha=0.20)
    ellipse(58, 634, 44, 44, (255, 110, 96), alpha=0.22)
    outlined_ellipse(58, 634, 33, 30, (226, 40, 48), (120, 20, 30), grow=4)
    ellipse(46, 620, 12, 9, (255, 170, 158))
    # closed, contented eye: one curved lash line, plus a sleepy brow
    ring(196, 596, 34, 26, 9, INK, angle=0.15, start=0.25, end=2.85)
    for lx, ly in ((166, 612), (182, 622), (202, 624)):
        capsule(lx, ly, lx - 4, ly + 13, 6, INK)
    capsule(158, 552, 224, 540, 10, BROWN_DARK)
    ellipse(258, 648, 26, 18, (240, 150, 138), alpha=0.75)           # cheek blush
    curve((96, 706), (128, 722), (164, 712), 7, INK)                 # small smile
    # breath puff drifting from the muzzle
    for bx, by, br, ba in ((34, 700, 17, 0.5), (58, 726, 13, 0.4), (88, 742, 9, 0.32)):
        ellipse(bx, by, br, br * 0.72, (240, 248, 255), alpha=ba)

    # Santa hat perched between the antlers, tip drooping over one eye
    polygon([(214, 536), (322, 504), (372, 424), (424, 452), (368, 528),
             (306, 566)], INK)
    polygon([(224, 530), (320, 500), (368, 434), (412, 456), (362, 522),
             (306, 556)], RED)
    capsule(212, 540, 322, 510, 32, SNOW)
    ellipse(212, 540, 18, 18, SNOW)
    ellipse(322, 510, 18, 18, SNOW)
    ellipse(424, 472, 27, 27, SNOW)
    ellipse(416, 462, 10, 8, (255, 255, 255))

    # harness, half on: collar and chest strap with bells...
    curve((300, 560), (352, 660), (330, 780), 40, INK)
    curve((300, 560), (352, 660), (330, 780), 30, RED_DARK)
    curve((300, 560), (352, 660), (330, 780), 8, GOLD)
    capsule(428, 566, 492, 782, 42, INK)
    capsule(428, 566, 492, 782, 32, RED)
    capsule(428, 566, 492, 782, 9, GOLD)
    for bx, by in ((322, 614), (340, 680), (338, 742), (448, 628), (468, 700)):
        bell(bx, by)
    # ...and the loose rein sagging unhitched toward the sleigh,
    # its strap end dangling with the buckle undone
    curve((356, 640), (500, 760), (640, 640), 13, INK)
    curve((356, 640), (500, 760), (640, 640), 7, (146, 96, 54))
    curve((640, 640), (612, 716), (648, 782), 13, INK)
    curve((640, 640), (612, 716), (648, 782), 7, RED_DARK)
    ring(652, 800, 22, 26, 10, INK)
    ring(652, 800, 22, 26, 6, GOLD)
    capsule(640, 800, 664, 800, 6, GOLD)
    bell(500, 742, r=13)

    # a half-eaten cookie on a plate by the muzzle: snack, then nap
    ellipse(196, 848, 74, 20, INK)
    ellipse(196, 844, 70, 18, (240, 244, 250))
    ellipse(196, 842, 46, 12, (206, 220, 238))
    ellipse(182, 826, 34, 30, (196, 138, 78))
    ellipse(182, 822, 30, 26, (214, 158, 94))
    for cx, cy in ((168, 816), (190, 830), (198, 812), (176, 838)):
        ellipse(cx, cy, 5, 5, (92, 56, 34))
    ellipse(212, 806, 17, 15, SNOW)                                  # the bite
    ellipse(224, 822, 13, 12, SNOW)
    for cx, cy in ((240, 852), (258, 842), (148, 856)):
        ellipse(cx, cy, 5, 4, (196, 138, 78))
    # overturned mug of cocoa, marshmallow escaped
    polygon([(66, 872), (128, 872), (120, 824), (74, 824)], INK)
    polygon([(72, 866), (122, 866), (116, 830), (78, 830)], (44, 138, 96))
    ring(132, 846, 17, 15, 9, INK, start=-1.4, end=1.4)
    ellipse(97, 830, 24, 8, (120, 72, 44))
    ellipse(88, 826, 10, 7, (255, 252, 246))
    ellipse(108, 828, 8, 6, (255, 252, 246))
    ellipse(52, 884, 30, 9, (120, 72, 44), alpha=0.8)                # spilled cocoa

    # sleep bubbles rising from the head (shapes only, no letters)
    for bx, by, br in ((300, 452, 15), (348, 398, 21), (408, 330, 29)):
        ellipse(bx, by, br, br, (200, 226, 252), alpha=0.30)
        ring(bx, by, br, br, 5, (226, 240, 255), alpha=0.85)
        ellipse(bx - br * 0.35, by - br * 0.4, br * 0.26, br * 0.16,
                (255, 255, 255), alpha=0.9)

    # falling snow over everything, a few big soft flakes in front
    seed = 987654321
    for _ in range(340):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % W
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % H
        r = 2 + (seed >> 9) % 4
        ellipse(x, y, r, r, (255, 255, 255), alpha=0.5 + 0.11 * r)
    for fx, fy, fr in ((120, 240, 9), (520, 170, 8), (880, 120, 10),
                       (430, 880, 8), (960, 880, 9)):
        ellipse(fx, fy, fr, fr, (255, 255, 255), alpha=0.85)
        ellipse(fx - 3, fy - 3, 3, 3, (255, 255, 255))


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += buf[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    paint()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
