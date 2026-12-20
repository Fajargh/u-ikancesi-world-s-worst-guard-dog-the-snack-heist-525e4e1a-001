#!/usr/bin/env python3
"""World's Worst Guard Dog: The Snack Heist.

A wordless comedy picture drawn from scratch with the Python standard
library only: a pixel buffer, hand-rolled shape primitives, and a
zlib/struct PNG encoder. Rendered at 2x and box-downsampled for smooth
cartoon edges. No text appears anywhere in the image.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)


# ---------------------------------------------------------------- primitives
def _span(y, x0, x1, color, alpha=1.0):
    """Fill one horizontal span (supersampled coords) with alpha blending."""
    if y < 0 or y >= SH:
        return
    x0 = max(0, int(x0))
    x1 = min(SW - 1, int(x1))
    if x1 < x0:
        return
    r, g, b = color
    base = (y * SW + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 0.999:
        buf[base:base + n * 3] = bytes((r, g, b)) * n
    else:
        ia = 1.0 - alpha
        for i in range(base, base + n * 3, 3):
            buf[i] = int(r * alpha + buf[i] * ia)
            buf[i + 1] = int(g * alpha + buf[i + 1] * ia)
            buf[i + 2] = int(b * alpha + buf[i + 2] * ia)


def rect(x, y, w, h, color, alpha=1.0):
    for yy in range(int(y * SS), int((y + h) * SS)):
        _span(yy, x * SS, (x + w) * SS - 1, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = ((yy / SS) - cy) / ry
        if abs(t) >= 1.0:
            continue
        dx = rx * math.sqrt(1.0 - t * t)
        _span(yy, (cx - dx) * SS, (cx + dx) * SS, color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def poly(points, color, alpha=1.0):
    """Scanline polygon fill (points in logical coords)."""
    ys = [p[1] for p in points]
    y0, y1 = int(min(ys) * SS), int(max(ys) * SS)
    n = len(points)
    for yy in range(y0, y1 + 1):
        y = yy / SS
        xs = []
        for i in range(n):
            x1, yy1 = points[i]
            x2, yy2 = points[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                xs.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, xs[i] * SS, xs[i + 1] * SS, color, alpha)


def rot_ellipse(cx, cy, rx, ry, deg, color, alpha=1.0):
    a = math.radians(deg)
    pts = []
    for i in range(56):
        t = 2 * math.pi * i / 56
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * math.cos(a) - ey * math.sin(a),
                    cy + ex * math.sin(a) + ey * math.cos(a)))
    poly(pts, color, alpha)


def line(x1, y1, x2, y2, width, color, alpha=1.0):
    """Thick round-capped line, stamped along its length."""
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist / max(1.0, width * 0.22)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color, alpha)


def bezier(p0, p1, p2, p3, width, color, alpha=1.0):
    prev = p0
    for i in range(1, 41):
        t = i / 40
        mt = 1 - t
        x = (mt**3 * p0[0] + 3 * mt * mt * t * p1[0]
             + 3 * mt * t * t * p2[0] + t**3 * p3[0])
        y = (mt**3 * p0[1] + 3 * mt * mt * t * p1[1]
             + 3 * mt * t * t * p2[1] + t**3 * p3[1])
        line(prev[0], prev[1], x, y, width, color, alpha)
        prev = (x, y)


def arc(cx, cy, rx, ry, a0, a1, width, color, alpha=1.0):
    """Elliptical arc; angles in degrees, 0 = east, growing clockwise."""
    steps = max(8, int(abs(a1 - a0) / 3))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, color, alpha)
        prev = p


def ring(cx, cy, rx, ry, width, color, alpha=1.0):
    arc(cx, cy, rx, ry, 0, 360, width, color, alpha)


def rrect(x, y, w, h, rad, color, alpha=1.0):
    rect(x + rad, y, w - 2 * rad, h, color, alpha)
    rect(x, y + rad, w, h - 2 * rad, color, alpha)
    for cx, cy in ((x + rad, y + rad), (x + w - rad, y + rad),
                   (x + rad, y + h - rad), (x + w - rad, y + h - rad)):
        circle(cx, cy, rad, color, alpha)


def heart(cx, cy, s, color, alpha=1.0):
    circle(cx - s * 0.42, cy - s * 0.25, s * 0.48, color, alpha)
    circle(cx + s * 0.42, cy - s * 0.25, s * 0.48, color, alpha)
    poly([(cx - s * 0.86, cy - s * 0.05), (cx + s * 0.86, cy - s * 0.05),
          (cx, cy + s * 1.05)], color, alpha)


def sparkle(cx, cy, s, color, alpha=1.0):
    poly([(cx, cy - s), (cx + s * 0.22, cy - s * 0.22), (cx + s, cy),
          (cx + s * 0.22, cy + s * 0.22), (cx, cy + s),
          (cx - s * 0.22, cy + s * 0.22), (cx - s, cy),
          (cx - s * 0.22, cy - s * 0.22)], color, alpha)


def cookie(cx, cy, r, rot=0.0):
    circle(cx, cy, r, (196, 128, 62))
    circle(cx - r * 0.12, cy - r * 0.14, r * 0.86, (222, 160, 90))
    chips = [(-0.38, -0.3), (0.3, -0.42), (0.05, 0.05),
             (-0.3, 0.38), (0.42, 0.3), (-0.02, -0.62)]
    a = math.radians(rot)
    for dx, dy in chips:
        px = cx + (dx * math.cos(a) - dy * math.sin(a)) * r
        py = cy + (dx * math.sin(a) + dy * math.cos(a)) * r
        circle(px, py, r * 0.16, (92, 52, 30))


# ---------------------------------------------------------------- palette
INK = (58, 38, 34)
DOG = (232, 176, 106)
DOG_DARK = (166, 104, 58)
CREAM = (252, 236, 205)
PINK = (244, 130, 140)
RED = (214, 64, 64)
GOLD = (246, 190, 72)
RAC = (140, 148, 162)
RAC_DARK = (74, 80, 96)
RAC_LIGHT = (222, 226, 234)


def draw_background():
    # Night kitchen wall: deep teal up top warming toward the counter.
    for y in range(H):
        t = y / H
        color = (int(38 + 92 * t), int(84 + 66 * t), int(104 - 8 * t))
        _span(y * SS, 0, SW - 1, color)
        _span(y * SS + 1, 0, SW - 1, color)
    # Subtle wall tiles.
    for x in range(0, W + 1, 128):
        rect(x, 0, 3, 640, (255, 255, 255), 0.06)
    for y in range(0, 641, 128):
        rect(0, y, W, 3, (255, 255, 255), 0.06)

    # Open window, top-left: moon, stars, curtain blowing in.
    rrect(46, 42, 264, 304, 20, (120, 84, 56))
    rrect(58, 54, 240, 280, 14, (24, 42, 74))
    rect(172, 52, 10, 284, (120, 84, 56))
    rect(56, 188, 244, 10, (120, 84, 56))
    circle(238, 118, 34, (250, 238, 190))
    circle(222, 106, 30, (24, 42, 74))
    for sx, sy, ss in ((96, 96, 9), (140, 150, 7), (104, 262, 8),
                       (252, 252, 7), (208, 300, 6)):
        sparkle(sx, sy, ss, (255, 244, 200))
    # Curtain swept aside by the intruder's entrance.
    poly([(52, 48), (128, 48), (96, 200), (120, 340), (52, 340)],
         (226, 110, 104))
    poly([(70, 60), (104, 60), (84, 200), (100, 330), (70, 330)],
         (240, 140, 130))

    # Crooked picture frame with a paw print (no lettering, ever).
    poly([(838, 84), (968, 66), (982, 196), (852, 214)], (120, 84, 56))
    poly([(852, 98), (954, 84), (966, 184), (864, 200)], (250, 240, 216))
    ellipse(912, 158, 24, 19, (196, 140, 96))
    for px, py in ((884, 128), (906, 118), (930, 122), (946, 138)):
        ellipse(px, py, 9, 12, (196, 140, 96))

    # Hanging lamp with a warm pool of light over the counter.
    line(660, 0, 660, 92, 7, INK)
    poly([(596, 156), (724, 156), (688, 88), (632, 88)], (238, 170, 70))
    circle(660, 162, 20, (255, 232, 160))
    ellipse(660, 330, 330, 240, (255, 214, 130), 0.13)
    ellipse(660, 330, 220, 160, (255, 224, 150), 0.13)


def draw_counter():
    # Floor: warm checkerboard.
    rect(0, 896, W, 128, (146, 96, 66))
    for row in range(2):
        for col in range(9):
            if (row + col) % 2 == 0:
                x = col * 128 - (64 if row else 0)
                rect(x, 896 + row * 64, 128, 64, (238, 214, 178))
    # Cabinets under the counter.
    rect(0, 676, W, 224, (44, 104, 110))
    for i in range(4):
        x = 28 + i * 256
        rrect(x, 700, 204, 172, 14, (56, 122, 128))
        rrect(x + 18, 718, 168, 136, 10, (44, 104, 110))
        circle(x + 102, 736, 11, GOLD)
    # Counter top: thick wooden slab.
    rect(0, 632, W, 48, (176, 116, 70))
    rect(0, 632, W, 12, (206, 146, 92))
    rect(0, 668, W, 12, (140, 88, 52))
    for x in range(40, W, 150):
        line(x, 652, x + 90, 652, 4, (150, 96, 58), 0.7)
    # A little potted herb, far left, for kitchen flavour.
    poly([(18, 632), (30, 584), (78, 584), (90, 632)], (206, 102, 78))
    for dx, dy, r in ((36, 566, 22), (56, 548, 26), (76, 568, 20)):
        circle(dx, dy, r, (84, 166, 96))



def draw_dog():
    # Wagging tail low on the left, motion arcs hugging its tip.
    for r, a in ((92, 0.5), (132, 0.32)):
        arc(196, 700, r, r * 0.8, 152, 228, 14, (255, 214, 140), a)
    bezier((262, 780), (150, 772), (92, 700), (104, 606), 56, DOG)
    bezier((262, 780), (150, 772), (92, 700), (104, 606), 56, DOG)
    circle(104, 606, 30, CREAM)

    # Hind legs and big feet planted proudly on the floor.
    rot_ellipse(272, 862, 58, 92, 14, DOG)
    rot_ellipse(470, 862, 58, 92, -14, DOG)
    ellipse(238, 952, 84, 34, DOG)
    ellipse(508, 952, 84, 34, DOG)
    for fx in (196, 238, 280, 466, 508, 550):
        line(fx, 930, fx, 956, 6, DOG_DARK)

    # Body: one big proud pear, belly out.
    ellipse(372, 660, 196, 262, DOG)
    ellipse(392, 712, 132, 196, CREAM)
    ellipse(240, 782, 40, 34, (196, 130, 80))   # a soft spot on the flank
    ellipse(214, 758, 24, 20, (196, 130, 80))

    # Left arm waving a big friendly welcome to the intruder.
    bezier((232, 560), (140, 492), (104, 420), (116, 336), 56, DOG)
    circle(118, 320, 42, DOG)
    for dx, dy in ((-36, -26), (-14, -44), (14, -44), (36, -26)):
        line(118, 320, 118 + dx, 320 + dy, 22, DOG)
        circle(118 + dx, 320 + dy, 13, CREAM)
    ellipse(118, 330, 20, 16, CREAM)

    # Head: huge, dopey, delighted.
    rot_ellipse(214, 356, 62, 138, 18, DOG_DARK)   # floppy ears
    rot_ellipse(566, 356, 62, 138, -18, DOG_DARK)
    rot_ellipse(222, 372, 34, 104, 18, (196, 130, 80))
    rot_ellipse(558, 372, 34, 104, -18, (196, 130, 80))
    ellipse(390, 338, 192, 172, DOG)
    ellipse(390, 252, 120, 62, (240, 194, 130))    # forehead shine

    # Muzzle, wide open grin, tongue lolling out sideways.
    ellipse(428, 424, 122, 86, CREAM)
    poly([(340, 428), (540, 416), (512, 500), (438, 528), (366, 498)],
         (122, 44, 48))
    poly([(356, 434), (524, 424), (516, 452), (366, 460)], (255, 252, 246))
    for tx in (398, 438, 478):
        line(tx, 430, tx - 2, 456, 5, (214, 200, 186))
    rot_ellipse(492, 516, 34, 58, -24, PINK)       # tongue
    line(478, 478, 506, 548, 6, (222, 100, 112))
    ellipse(452, 392, 46, 34, INK)                 # nose
    ellipse(436, 380, 16, 10, (255, 255, 255), 0.75)
    arc(340, 424, 26, 20, 90, 250, 8, INK)         # grin creases
    arc(540, 416, 24, 18, -70, 90, 8, INK)

    # Eyes: big, sparkling, gazing adoringly at the raccoon.
    for ex in (318, 478):
        ellipse(ex, 312, 40, 48, (255, 255, 255))
        circle(ex + 16, 300, 19, INK)
        circle(ex + 23, 292, 7, (255, 255, 255))
        circle(ex + 8, 310, 4, (255, 255, 255))
    arc(318, 252, 44, 26, 195, 335, 11, DOG_DARK)  # raised brows
    arc(478, 252, 44, 26, 205, 345, 11, DOG_DARK)
    ellipse(262, 404, 36, 22, PINK, 0.55)          # blush
    ellipse(548, 396, 32, 20, PINK, 0.55)
    cookie(286, 452, 17, 30)                       # crumb stuck to cheek

    # Guard cap, worn at a hopeless angle, gold badge, no lettering.
    rot_ellipse(352, 176, 128, 62, -14, (44, 62, 110))
    rot_ellipse(352, 196, 132, 30, -14, (34, 48, 88))
    poly([(448, 170), (536, 194), (526, 220), (442, 200)], (30, 42, 78))
    circle(352, 162, 24, GOLD)
    sparkle(352, 162, 15, (255, 240, 190))
    circle(352, 112, 15, GOLD)

    # Red collar with a shiny tag.
    arc(390, 470, 150, 92, 18, 162, 34, RED)
    circle(452, 556, 27, GOLD)
    ring(452, 556, 27, 27, 5, (206, 150, 44))
    sparkle(452, 556, 13, (255, 244, 200))



def draw_jar_and_loot():
    # Open cookie jar on the counter, cookies heaped above the rim.
    rrect(538, 500, 164, 136, 22, (196, 228, 240), 0.92)
    cookie(578, 588, 34, 12)
    cookie(648, 596, 36, 48)
    cookie(612, 548, 33, 80)
    rrect(538, 500, 164, 136, 22, (255, 255, 255), 0.16)
    rect(556, 516, 20, 104, (255, 255, 255), 0.5)
    rrect(528, 486, 184, 30, 14, (96, 160, 196))
    cookie(576, 478, 32, 20)
    cookie(634, 466, 34, 64)
    cookie(668, 492, 27, 110)

    # Cookies arcing through the air from jar to sack, over the raccoon.
    cookie(706, 392, 25, 30)
    cookie(782, 340, 24, 75)
    cookie(858, 366, 25, 15)
    for cx, cy in ((742, 398), (820, 392), (672, 436), (892, 410)):
        circle(cx, cy, 6, (196, 128, 62))
    for cx, cy in ((862, 640), (896, 648), (990, 642), (760, 644)):
        circle(cx, cy, 7, (196, 128, 62))


def draw_dog_arm_and_lid():
    # Foreground arm: the dog gallantly holds the jar lid aloft like a
    # waiter presenting the evening's special. Drawn over the jar so the
    # paw visibly grips the lid.
    bezier((512, 584), (566, 548), (596, 502), (610, 452), 54, DOG)
    ellipse(620, 420, 88, 30, (96, 160, 196))       # the lid
    ellipse(620, 408, 82, 26, (128, 190, 224))
    circle(612, 448, 32, DOG)                        # paw under the lid
    for dx in (-30, -4, 22):
        circle(612 + dx, 430, 13, CREAM)             # toes over the rim
    circle(620, 382, 17, RED)                        # lid knob
    circle(614, 376, 6, (255, 255, 255), 0.8)


def draw_sack():
    # The loot sack in front of the raccoon's tail, bulging with cookies.
    poly([(884, 640), (868, 548), (896, 500), (956, 500), (986, 552),
          (972, 640)], (172, 128, 84))
    poly([(884, 640), (868, 548), (896, 500), (922, 500), (916, 640)],
         (192, 148, 100))
    cookie(906, 494, 28, 40)
    cookie(952, 490, 26, 95)
    rrect(894, 504, 66, 20, 9, (122, 84, 52))
    arc(928, 586, 34, 30, 200, 340, 7, (122, 84, 52))
    circle(902, 560, 10, (150, 108, 66))
    circle(948, 606, 12, (150, 108, 66))
    # The raccoon's paw, caught mid-stuff over the sack's rim.
    bezier((856, 556), (884, 540), (900, 530), (916, 524), 32, RAC)
    circle(920, 522, 19, RAC_DARK)
    cookie(936, 506, 20, 25)


def draw_raccoon():
    # Big striped tail curling up behind, very pleased with itself.
    bezier((862, 596), (958, 584), (992, 478), (946, 382), 58, RAC)
    bezier((862, 596), (958, 584), (992, 478), (946, 382), 58, RAC)
    for t, wdt in ((0.18, 60), (0.42, 60), (0.66, 58), (0.88, 54)):
        # dark bands sampled along the same curve
        mt = 1 - t
        x = (mt**3 * 862 + 3 * mt * mt * t * 958
             + 3 * mt * t * t * 992 + t**3 * 946)
        y = (mt**3 * 596 + 3 * mt * mt * t * 584
             + 3 * mt * t * t * 478 + t**3 * 382)
        circle(x, y, wdt / 2 - 4, RAC_DARK)
    circle(946, 382, 27, RAC_LIGHT)

    # Feet planted on the counter, body round with stolen snacks.
    ellipse(748, 632, 40, 16, RAC_DARK)
    ellipse(838, 632, 40, 16, RAC_DARK)
    ellipse(796, 566, 98, 80, RAC)
    ellipse(788, 588, 62, 52, RAC_LIGHT)

    # One arm stuffing a cookie into the sack, the other waving one
    # triumphantly overhead.
    bezier((862, 552), (896, 530), (910, 522), (924, 516), 34, RAC)
    circle(928, 514, 20, RAC_DARK)
    bezier((724, 540), (680, 496), (666, 450), (674, 408), 34, RAC)
    circle(676, 402, 20, RAC_DARK)
    cookie(668, 362, 30, 55)

    # Head with the classic bandit mask and a smug, eyes-closed grin.
    poly([(724, 420), (706, 356), (762, 386)], RAC)
    poly([(852, 420), (872, 356), (816, 386)], RAC)
    poly([(730, 404), (720, 372), (750, 390)], PINK)
    poly([(846, 404), (858, 372), (828, 390)], PINK)
    ellipse(788, 458, 88, 78, RAC)
    ellipse(788, 500, 52, 38, RAC_LIGHT)           # muzzle
    rot_ellipse(788, 448, 84, 34, -4, RAC_DARK)    # mask
    arc(752, 450, 20, 14, 15, 165, 8, (255, 255, 255))   # smug closed eyes
    arc(826, 450, 20, 14, 15, 165, 8, (255, 255, 255))
    ellipse(788, 486, 17, 12, INK)                 # nose
    arc(788, 492, 34, 24, 25, 155, 7, INK)         # grin
    poly([(776, 512), (800, 512), (788, 530)], (255, 252, 246))  # one fang
    ellipse(716, 492, 20, 13, PINK, 0.6)
    ellipse(862, 492, 20, 13, PINK, 0.6)
    arc(788, 398, 30, 16, 200, 340, 7, RAC_DARK)   # forehead tuft lines


def draw_effects():
    # Hearts floating from the dog toward its new best friend.
    heart(560, 300, 30, PINK)
    heart(636, 248, 22, (244, 160, 170))
    heart(700, 310, 17, PINK)
    heart(196, 238, 20, (244, 160, 170))
    # Sparkles of pure, misplaced pride.
    for sx, sy, ss in ((596, 170, 20), (742, 150, 16), (120, 470, 16),
                       (952, 300, 18), (516, 96, 14)):
        sparkle(sx, sy, ss, (255, 232, 150))
    # Crumbs scattered across counter and floor: evidence everywhere.
    for cx, cy, r in ((470, 640, 6), (520, 646, 5), (716, 642, 6),
                      (640, 950, 7), (700, 976, 6), (330, 990, 6),
                      (820, 958, 7), (120, 966, 6)):
        circle(cx, cy, r, (196, 128, 62))


# ---------------------------------------------------------------- PNG output
def downsample():
    out = bytearray(W * H * 3)
    row = SW * 3
    for y in range(H):
        top = (2 * y) * row
        bot = top + row
        dst = y * W * 3
        for x in range(W):
            i = top + x * 6
            j = bot + x * 6
            o = dst + x * 3
            out[o] = (buf[i] + buf[i + 3] + buf[j] + buf[j + 3]) >> 2
            out[o + 1] = (buf[i + 1] + buf[i + 4] + buf[j + 1] + buf[j + 4]) >> 2
            out[o + 2] = (buf[i + 2] + buf[i + 5] + buf[j + 2] + buf[j + 5]) >> 2
    return bytes(out)


def write_png(path, pixels):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(pixels[y * stride:(y + 1) * stride])
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    draw_background()
    draw_counter()
    draw_dog()
    draw_jar_and_loot()
    draw_dog_arm_and_lid()
    draw_raccoon()
    draw_sack()
    draw_effects()
    pixels = downsample()
    out_dir = "/output" if os.path.isdir("/output") else "output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), pixels)


if __name__ == "__main__":
    main()
