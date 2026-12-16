#!/usr/bin/env python3
"""First day. Totally not melting.

A pure-standard-library editorial cartoon: a proud snowman in a
seller's cap and apron works an ice-cream cart on a sunny beach,
giving a brave thumbs-up while his carrot nose droops, sweat flies,
steam curls off his head, the cone in his other hand drips, and his
whole lower half quietly becomes a puddle a crab is staring at.

The scene is drawn with a small scanline rasterizer at twice the
final size, box-downsampled to 1024x1024, and written as a PNG
with zlib/struct.  No Pillow, no fonts, no assets, no randomness:
two runs produce byte-identical output.
"""

import math
import os
import struct
import zlib

SIZE = 1024
SS = 2
W = SIZE * SS
H = SIZE * SS
PIX = bytearray(W * H * 3)

# Palette -----------------------------------------------------------------
INK = (31, 45, 74)          # deep navy outline
SKY_TOP = (84, 183, 240)
SKY_LOW = (191, 238, 252)
SEA_TOP = (24, 164, 196)
SEA_LOW = (72, 205, 205)
SAND_TOP = (252, 226, 160)
SAND_LOW = (247, 196, 116)
SUN = (255, 201, 54)
SUN_DEEP = (249, 158, 43)
CLOUD = (255, 255, 255)
SNOW = (252, 254, 255)
SNOW_SHADE = (196, 226, 245)
SNOW_DEEP = (150, 198, 232)
PUDDLE = (139, 211, 240)
CARROT = (245, 124, 32)
CARROT_DEEP = (214, 88, 20)
PINK = (244, 96, 140)
PINK_DEEP = (219, 62, 112)
PINK_SOFT = (255, 183, 205)
CREAM = (255, 246, 224)
MINT = (126, 224, 178)
CHOCO = (122, 74, 48)
LEMON = (255, 224, 102)
TEAL = (20, 150, 160)
TEAL_DEEP = (13, 110, 128)
WOOD = (146, 96, 58)
WOOD_DEEP = (104, 64, 36)
RED = (226, 66, 66)
GREEN = (64, 178, 110)
CRAB = (238, 92, 70)
CRAB_DEEP = (199, 60, 48)
GREY = (150, 163, 178)


def s(v):
    return v * SS


def span(y, x1, x2, color):
    """Fill one horizontal run on supersampled row y."""
    if y < 0 or y >= H:
        return
    x1 = max(0, int(x1))
    x2 = min(W - 1, int(x2))
    if x2 < x1:
        return
    row = y * W * 3
    r, g, b = color
    for x in range(x1, x2 + 1):
        i = row + x * 3
        PIX[i] = r
        PIX[i + 1] = g
        PIX[i + 2] = b


def ellipse(cx, cy, rx, ry, color):
    cx, cy, rx, ry = s(cx), s(cy), s(rx), s(ry)
    y0 = int(cy - ry)
    y1 = int(cy + ry)
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry if ry else 0.0
        if abs(t) > 1.0:
            continue
        dx = rx * math.sqrt(max(0.0, 1.0 - t * t))
        span(y, cx - dx, cx + dx, color)


def ellipse_out(cx, cy, rx, ry, color, width=5):
    ellipse(cx, cy, rx + width, ry + width, INK)
    ellipse(cx, cy, rx, ry, color)


def polygon(points, color):
    pts = [(s(x), s(y)) for x, y in points]
    ys = [p[1] for p in pts]
    y0 = int(min(ys))
    y1 = int(max(ys))
    n = len(pts)
    for y in range(y0, y1 + 1):
        hits = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if yy1 == yy2:
                continue
            if min(yy1, yy2) <= y < max(yy1, yy2):
                hits.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
        hits.sort()
        for i in range(0, len(hits) - 1, 2):
            span(y, hits[i], hits[i + 1], color)


def rect(x1, y1, x2, y2, color):
    polygon([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], color)


def rrect(x1, y1, x2, y2, rad, color):
    rect(x1 + rad, y1, x2 - rad, y2, color)
    rect(x1, y1 + rad, x2, y2 - rad, color)
    for cx, cy in ((x1 + rad, y1 + rad), (x2 - rad, y1 + rad),
                   (x1 + rad, y2 - rad), (x2 - rad, y2 - rad)):
        ellipse(cx, cy, rad, rad, color)


def line(x1, y1, x2, y2, width, color):
    """Thick segment stamped with circles along its length."""
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist / max(2.0, width * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                width / 2, width / 2, color)


def polyline(points, width, color):
    for i in range(len(points) - 1):
        line(points[i][0], points[i][1], points[i + 1][0],
             points[i + 1][1], width, color)


def poly_out(points, color, width=9):
    polyline(points + [points[0]], width, INK)
    polygon(points, color)


def arc(cx, cy, rx, ry, a1, a2, width, color):
    steps = 48
    pts = []
    for i in range(steps + 1):
        a = math.radians(a1 + (a2 - a1) * i / steps)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    polyline(pts, width, color)


def gradient(y1, y2, top, low):
    for y in range(int(y1), int(y2) + 1):
        t = (y - y1) / max(1.0, y2 - y1)
        c = tuple(int(top[i] + (low[i] - top[i]) * t) for i in range(3))
        for yy in range(s(y), s(y) + SS):
            span(yy, 0, W - 1, c)


def drop(cx, cy, r, color):
    """A teardrop: round bottom, pointed top."""
    polygon([(cx, cy - r * 2.1), (cx - r * 0.82, cy + r * 0.25),
             (cx + r * 0.82, cy + r * 0.25)], color)
    ellipse(cx, cy + r * 0.35, r, r, color)


def cone(cx, cy, scale, scoop, drip=True):
    """An ice-cream cone held point-down, scoop centred at (cx, cy)."""
    w = 46 * scale
    tip_y = cy + 118 * scale
    poly_out([(cx - w, cy + 22 * scale), (cx + w, cy + 22 * scale),
              (cx, tip_y)], (232, 176, 102), 8)
    # Waffle cross-hatch.
    for t in (-0.55, -0.18, 0.18, 0.55):
        line(cx + t * w, cy + 26 * scale,
             cx + t * w * 0.25, cy + 92 * scale, 5, (190, 130, 66))
    line(cx - w * 0.82, cy + 52 * scale, cx + w * 0.82,
         cy + 52 * scale, 5, (190, 130, 66))
    line(cx - w * 0.55, cy + 80 * scale, cx + w * 0.55,
         cy + 80 * scale, 5, (190, 130, 66))
    # Scoop with a wavy melting skirt.
    ellipse_out(cx, cy, 52 * scale, 48 * scale, scoop, 5)
    for dx, r in ((-38, 17), (-13, 20), (13, 18), (37, 15)):
        ellipse(cx + dx * scale, cy + 34 * scale, r * scale, r * scale, scoop)
    ellipse(cx - 18 * scale, cy - 18 * scale, 16 * scale, 11 * scale,
            (255, 255, 255))
    if drip:
        drop(cx + 34 * scale, cy + 78 * scale, 10 * scale, scoop)
        drop(cx - 30 * scale, cy + 104 * scale, 8 * scale, scoop)


def cloud(cx, cy, scale):
    for dx, dy, rx, ry in ((-70, 12, 62, 30), (0, -12, 78, 42),
                           (72, 14, 58, 28), (0, 20, 92, 30)):
        ellipse(cx + dx * scale, cy + dy * scale, rx * scale,
                 ry * scale, CLOUD)


def gull(cx, cy, scale, flip=1):
    arc(cx - 26 * scale * flip, cy, 28 * scale, 16 * scale,
        200, 345, 6, INK)
    arc(cx + 26 * scale * flip, cy, 28 * scale, 16 * scale,
        195, 340, 6, INK)


def starfish(cx, cy, r, color):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.48
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    poly_out(pts, color, 6)
    ellipse(cx, cy, r * 0.16, r * 0.16, CREAM)


# Scene -------------------------------------------------------------------

def background():
    gradient(0, 470, SKY_TOP, SKY_LOW)
    # Sun, top right, grinning at its victim.
    for i in range(12):
        a = i * math.pi / 6 + 0.26
        x1 = 858 + 104 * math.cos(a)
        y1 = 148 + 104 * math.sin(a)
        x2 = 858 + 148 * math.cos(a)
        y2 = 148 + 148 * math.sin(a)
        line(x1, y1, x2, y2, 17, SUN_DEEP)
    ellipse_out(858, 148, 96, 96, SUN, 6)
    ellipse(828, 132, 10, 14, INK)
    ellipse(884, 132, 10, 14, INK)
    arc(856, 158, 34, 26, 18, 162, 8, INK)
    ellipse(806, 166, 17, 11, (255, 166, 88))
    ellipse(906, 166, 17, 11, (255, 166, 88))
    # Heat shimmer rings around the sun.
    arc(858, 148, 168, 168, -58, 38, 7, (255, 214, 110))
    arc(858, 148, 196, 196, 128, 224, 7, (255, 214, 110))
    cloud(190, 128, 1.0)
    cloud(520, 84, 0.72)
    cloud(112, 286, 0.62)
    gull(352, 196, 0.85)
    gull(548, 262, 0.65, -1)
    gull(648, 128, 0.8)
    # Sea.
    gradient(452, 668, SEA_TOP, SEA_LOW)
    for row, (wy, amp, col) in enumerate(
            ((492, 9, (170, 240, 248)), (548, 11, (140, 228, 240)),
             (606, 10, (205, 248, 248)))):
        pts = []
        for x in range(-20, 1060, 36):
            pts.append((x, wy + amp * math.sin(x / 74.0 + row * 1.7)))
        polyline(pts, 8, col)
    # Sand with a curved shoreline.
    shore = [(x, 646 + 26 * math.sin(x / 210.0 + 0.6))
             for x in range(-20, 1060, 40)]
    polygon(shore + [(1044, 1044), (-20, 1044)], SAND_TOP)
    gradient(880, 1024, SAND_TOP, SAND_LOW)
    polyline(shore, 13, (255, 252, 238))
    # Sand speckle, shells and a starfish (fixed positions).
    dots = [(70, 760), (150, 884), (96, 962), (238, 806), (660, 952),
             (820, 918), (936, 852), (972, 966), (560, 980), (330, 966),
             (724, 838), (44, 852), (618, 884), (896, 764)]
    for x, y in dots:
        ellipse(x, y, 9, 4, (232, 178, 96))
    starfish(128, 918, 42, (250, 146, 84))
    starfish(590, 884, 27, PINK)
    ellipse_out(226, 938, 26, 18, PINK_SOFT, 4)
    arc(226, 940, 17, 11, 180, 360, 4, PINK_DEEP)
    arc(226, 940, 9, 6, 180, 360, 4, PINK_DEEP)


def cart():
    """Ice-cream cart on the right; the snowman's new workplace."""
    # Ground shadow.
    ellipse(796, 884, 218, 34, (226, 170, 92))
    # Canopy poles.
    line(676, 470, 676, 700, 13, WOOD_DEEP)
    line(924, 470, 924, 700, 13, WOOD_DEEP)
    # Striped canopy with a scalloped edge.
    canopy = [(632, 486), (676, 372), (924, 372), (968, 486)]
    poly_out(canopy, CREAM, 9)
    for i in range(4):
        x1 = 676 + i * 62
        polygon([(x1, 372), (x1 + 31, 372),
                 (x1 + 46, 486), (x1 - 15, 486)], PINK)
    polyline([(632, 486), (968, 486)], 10, INK)
    for i in range(8):
        cx = 654 + i * 42
        ellipse(cx, 490, 22, 17, PINK if i % 2 else CREAM)
        arc(cx, 490, 22, 17, 0, 180, 5, INK)
    # A seagull supervisor wearing sunglasses, on the canopy.
    ellipse_out(800, 344, 44, 27, CLOUD, 5)
    ellipse_out(842, 322, 24, 22, CLOUD, 5)
    polygon([(862, 322), (896, 330), (862, 338)], SUN_DEEP)
    ellipse(836, 318, 15, 11, INK)
    ellipse(858, 318, 13, 11, INK)
    line(824, 314, 800, 306, 5, INK)
    arc(792, 344, 30, 16, 15, 165, 6, GREY)
    line(788, 368, 784, 384, 6, SUN_DEEP)
    line(812, 368, 816, 384, 6, SUN_DEEP)
    # Cart body.
    rrect(648, 664, 952, 852, 26, INK)
    rrect(656, 672, 944, 844, 22, TEAL)
    rrect(656, 672, 944, 724, 22, CREAM)
    rect(656, 700, 944, 724, CREAM)
    # Flavour tubs along the counter.
    for i, col in enumerate((PINK, MINT, LEMON, CHOCO, PINK_SOFT)):
        cx = 700 + i * 52
        ellipse_out(cx, 684, 27, 19, col, 4)
        ellipse(cx - 8, 676, 9, 6, (255, 255, 255))
    # Big painted cone emblem on the cart front (no lettering).
    cone(800, 756, 0.62, PINK, drip=False)
    # Handle and wheel.
    polyline([(648, 716), (606, 690), (606, 742)], 13, WOOD_DEEP)
    ellipse_out(800, 866, 54, 54, WOOD, 6)
    ellipse(800, 866, 34, 34, CREAM)
    for i in range(6):
        a = i * math.pi / 3
        line(800, 866, 800 + 32 * math.cos(a), 866 + 32 * math.sin(a),
             7, WOOD_DEEP)
    ellipse_out(800, 866, 13, 13, RED, 4)
    line(690, 844, 676, 892, 12, WOOD_DEEP)
    line(910, 844, 924, 892, 12, WOOD_DEEP)


def snowman():
    cx = 392
    # The puddle he is bravely not noticing, with a wobbly rim.
    ellipse(392, 914, 252, 62, (226, 170, 92))
    ellipse_out(392, 902, 238, 58, PUDDLE, 5)
    ellipse(330, 892, 120, 30, (178, 228, 250))
    arc(392, 902, 196, 42, 12, 168, 6, (235, 250, 255))
    arc(392, 902, 150, 30, 20, 160, 5, (235, 250, 255))
    # His reflected face in the puddle, still smiling.
    ellipse(392, 908, 52, 20, SNOW)
    ellipse(374, 904, 5, 4, INK)
    ellipse(410, 904, 5, 4, INK)
    arc(392, 906, 20, 9, 15, 165, 4, INK)
    polygon([(392, 908), (430, 912), (392, 916)], CARROT)
    # Stick arms first (behind the body): left arm raised with a cone,
    # right arm out toward the cart in a thumbs-up mitten.
    polyline([(300, 640), (196, 560), (150, 452)], 17, WOOD_DEEP)
    polyline([(150, 452), (112, 402)], 11, WOOD_DEEP)
    polyline([(150, 452), (182, 404)], 11, WOOD_DEEP)
    polyline([(486, 636), (580, 584), (632, 512)], 17, WOOD_DEEP)
    # Lower body: a slumping, melting mound rather than a ball.
    ellipse_out(cx, 772, 168, 132, SNOW, 6)
    ellipse(cx + 92, 800, 76, 92, SNOW_SHADE)
    ellipse(cx - 96, 742, 58, 74, (255, 255, 255))
    # Melt drips running down the mound into the puddle.
    for dx, length, r in ((-128, 74, 17), (-58, 96, 15), (36, 84, 16),
                          (118, 66, 18), (152, 44, 14)):
        rrect(cx + dx - r, 800, cx + dx + r, 800 + length, r, SNOW)
        arc(cx + dx, 800 + length, r, r, 0, 180, 5, SNOW_DEEP)
        drop(cx + dx, 812 + length, r * 0.62, SNOW)
    # Middle body.
    ellipse_out(cx, 610, 132, 118, SNOW, 6)
    ellipse(cx + 74, 632, 56, 82, SNOW_SHADE)
    ellipse(cx - 72, 572, 44, 58, (255, 255, 255))
    # Seller's apron over the middle, with a pocket and a spare cone.
    poly_out([(322, 548), (462, 548), (492, 724), (292, 724)], TEAL, 8)
    polyline([(322, 548), (356, 486)], 13, TEAL_DEEP)
    polyline([(462, 548), (428, 486)], 13, TEAL_DEEP)
    polyline([(306, 606), (478, 606)], 8, TEAL_DEEP)
    rrect(348, 636, 436, 710, 12, TEAL_DEEP)
    rrect(356, 644, 428, 702, 10, TEAL)
    cone(392, 650, 0.36, MINT, drip=False)
    # Buttons peeking above the apron.
    ellipse(392, 522, 11, 11, INK)
    # Head, tilted a little as it softens.
    ellipse_out(402, 402, 118, 110, SNOW, 6)
    ellipse(472, 430, 52, 76, SNOW_SHADE)
    ellipse(342, 356, 42, 52, (255, 255, 255))
    # A long melt drip sliding off one cheek.
    rrect(492, 420, 522, 540, 15, SNOW)
    drop(507, 556, 13, SNOW)
    rrect(292, 448, 316, 528, 12, SNOW)
    drop(304, 542, 10, SNOW)
    # Seller's cap, sliding sideways, with a scoop emblem.
    polygon([(306, 338), (330, 262), (452, 246), (512, 322),
             (470, 352), (338, 366)], INK)
    polygon([(314, 334), (336, 270), (448, 254), (502, 318),
             (466, 344), (342, 358)], PINK)
    polygon([(448, 254), (502, 318), (466, 344), (430, 262)], PINK_DEEP)
    ellipse_out(404, 300, 34, 30, CREAM, 4)
    polygon([(388, 318), (420, 318), (404, 344)], (232, 176, 102))
    ellipse(404, 292, 22, 19, PINK)
    # Cap brim sticking out to the right.
    ellipse_out(522, 340, 58, 17, PINK_DEEP, 5)
    # Steam curls rising off the cap.
    for x0, phase in ((330, 0.0), (404, 1.4), (472, 2.6)):
        pts = [(x0 + 20 * math.sin(phase + t * 2.4), 238 - t * 86)
               for t in (i / 20 for i in range(21))]
        polyline(pts, 9, (255, 255, 255))
    # Face: brave grin, raised brows, side-eye toward the sun.
    ellipse(356, 398, 15, 20, INK)
    ellipse(448, 398, 15, 20, INK)
    ellipse(361, 390, 5, 7, (255, 255, 255))
    ellipse(453, 390, 5, 7, (255, 255, 255))
    arc(356, 372, 26, 15, 195, 330, 8, INK)
    arc(448, 366, 26, 15, 210, 345, 8, INK)
    # Drooping carrot nose, wilting in the heat.
    poly_out([(398, 412), (406, 448), (470, 474), (526, 486),
              (500, 458), (430, 404)], CARROT, 7)
    line(442, 432, 436, 450, 6, CARROT_DEEP)
    line(478, 452, 470, 468, 6, CARROT_DEEP)
    drop(524, 500, 9, PUDDLE)
    # Wide grin with one visible tooth.
    arc(402, 452, 52, 40, 12, 168, 10, INK)
    polygon([(378, 486), (402, 492), (400, 510), (380, 504)], CLOUD)
    polyline([(378, 486), (380, 504), (400, 510), (402, 492)], 4, INK)
    # Rosy, overheated cheeks.
    ellipse(318, 458, 26, 16, PINK_SOFT)
    ellipse(492, 466, 23, 15, PINK_SOFT)
    # Sweat drops flying off both sides of the head.
    for x, y, r in ((258, 352, 15), (238, 428, 12), (282, 292, 11),
                    (548, 398, 13), (566, 322, 10)):
        drop(x, y, r, PUDDLE)
        ellipse(x - r * 0.3, y + r * 0.2, r * 0.28, r * 0.4,
                (255, 255, 255))
    # Bow tie under the chin.
    polygon([(392, 514), (340, 490), (340, 538)], RED)
    polygon([(392, 514), (444, 490), (444, 538)], RED)
    ellipse_out(392, 514, 15, 15, PINK_DEEP, 4)
    # The cone he is proudly offering, melting fast.
    cone(150, 356, 1.12, PINK)
    # Thumbs-up mitten at the end of the right stick arm: a fat thumb
    # capsule rising from a rounded fist with finger grooves.
    rrect(614, 376, 662, 508, 24, INK)
    rrect(621, 383, 655, 508, 19, SNOW)
    ellipse_out(652, 514, 48, 42, SNOW, 5)
    arc(632, 504, 19, 23, 190, 320, 6, SNOW_DEEP)
    arc(658, 508, 19, 23, 190, 320, 6, SNOW_DEEP)
    arc(682, 504, 15, 21, 190, 320, 6, SNOW_DEEP)
    drop(694, 564, 10, SNOW)


def foreground():
    # A crab at the puddle's edge, alarmed on his behalf.
    for dx in (-58, -34, 34, 58):
        polyline([(150 + dx, 902), (150 + dx * 1.7, 928),
                   (150 + dx * 1.9, 952)], 10, CRAB_DEEP)
    ellipse_out(150, 884, 62, 40, CRAB, 5)
    ellipse(150, 872, 40, 24, (255, 150, 120))
    line(128, 852, 120, 818, 8, CRAB_DEEP)
    line(172, 852, 180, 818, 8, CRAB_DEEP)
    ellipse_out(118, 810, 17, 17, CLOUD, 4)
    ellipse_out(182, 810, 17, 17, CLOUD, 4)
    ellipse(124, 806, 6, 6, INK)
    ellipse(188, 806, 6, 6, INK)
    ellipse(150, 900, 13, 16, INK)  # open shocked mouth
    # Big claws raised.
    ellipse_out(66, 838, 34, 27, CRAB, 5)
    polygon([(44, 820), (18, 796), (52, 800)], CRAB)
    ellipse_out(234, 838, 34, 27, CRAB, 5)
    polygon([(256, 820), (282, 796), (248, 800)], CRAB)
    # Bucket and spade, abandoned for the new job.
    poly_out([(856, 928), (948, 928), (934, 1006), (870, 1006)], RED, 7)
    arc(902, 930, 46, 34, 180, 360, 7, INK)
    ellipse(902, 928, 46, 13, SAND_TOP)
    polyline([(952, 1000), (986, 946)], 12, GREEN)
    ellipse_out(992, 934, 20, 27, GREEN, 5)
    # A dropped scoop on the sand, already a puddle with a cherry.
    ellipse(640, 964, 58, 20, PINK_SOFT)
    ellipse(640, 952, 34, 18, PINK)
    ellipse_out(640, 934, 13, 13, RED, 4)
    arc(640, 922, 16, 14, 250, 350, 5, WOOD_DEEP)


def downsample():
    out = bytearray(SIZE * SIZE * 3)
    for y in range(SIZE):
        for x in range(SIZE):
            acc_r = acc_g = acc_b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * W + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    acc_r += PIX[i]
                    acc_g += PIX[i + 1]
                    acc_b += PIX[i + 2]
            o = (y * SIZE + x) * 3
            n = SS * SS
            out[o] = acc_r // n
            out[o + 1] = acc_g // n
            out[o + 2] = acc_b // n
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw.extend(pixels[y * stride:(y + 1) * stride])

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2,
                                      0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    background()
    cart()
    snowman()
    foreground()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
