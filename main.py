#!/usr/bin/env python3
"""Sofa Fluff Denial: "Not Me, Your Honor".

Draws one 1024x1024 editorial-cartoon PNG using only the Python standard
library: a hand-rolled framebuffer with flat shape primitives, 2x
supersampling for anti-aliasing, and a manual PNG encoder (zlib + struct).
Fully deterministic -- no network, no randomness, no clock, no PIL.

The scene: a golden retriever sits bolt upright and proud in the crater of
the sofa cushion that has just exploded around him. One front paw is raised
outside his silhouette like a witness taking an oath ("not me"), the other
rests on his chest. His chin is up, his half-closed eyes glance sideways,
and he wears a small smug smirk -- while white stuffing forms a halo around
his head, a tilted crown on top of it, drifts over the armrests and floor,
and a trail of fluffy paw prints leads straight to the sofa. A sprung sofa
spring and a crooked picture frame complete the evidence he is denying.
"""

import math
import os
import struct
import zlib

SIZE = 1024
SS = 2  # supersampling factor; drawn at 2048, averaged down to 1024

# Flat editorial palette: navy-teal sofa, coral cushion, golden dog, white
# fluff -- maximum silhouette contrast so the joke reads at a glance.
INK = (38, 30, 26)
WALL = (250, 226, 184)
WALL_STRIPE = (244, 210, 158)
FLOOR = (176, 112, 64)
FLOOR_LINE = (146, 88, 46)
RUG = (196, 84, 70)
RUG_RING = (226, 140, 108)
SOFA = (26, 84, 102)
SOFA_DARK = (17, 60, 74)
SOFA_LIGHT = (42, 112, 128)
CUSHION = (232, 92, 60)
CUSHION_DARK = (196, 64, 40)
CUSHION_LINING = (250, 184, 142)
CRATER = (74, 40, 34)
DOG = (236, 168, 68)
DOG_LIGHT = (250, 204, 116)
DOG_DARK = (200, 124, 40)
DOG_EAR = (214, 142, 50)
CREAM = (255, 240, 214)
FLUFF = (255, 253, 248)
FLUFF_SHADE = (232, 224, 208)
NOSE = (50, 34, 30)
COLLAR = (198, 44, 44)
TAG = (250, 200, 70)
BLUSH = (246, 170, 130)
TONGUE = (240, 130, 140)
WOOD = (110, 68, 38)
GREY = (128, 134, 140)
FRAME_ART = (168, 206, 214)


class Canvas:
    """RGB framebuffer; all drawing happens in 1024-space coordinates."""

    def __init__(self):
        self.w = SIZE * SS
        self.buf = bytearray(self.w * self.w * 3)

    def span(self, y, x0, x1, color):
        """Fill one device-space row segment [x0, x1)."""
        if y < 0 or y >= self.w:
            return
        x0 = max(0, x0)
        x1 = min(self.w, x1)
        if x1 <= x0:
            return
        i = (y * self.w + x0) * 3
        self.buf[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * SS), int(y1 * SS)):
            self.span(y, int(x0 * SS), int(x1 * SS), color)

    def ellipse(self, cx, cy, rx, ry, color, outline=None, ow=5):
        if outline is not None:
            self.ellipse(cx, cy, rx + ow, ry + ow, outline)
        for row in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            dy = (row / SS - cy) / ry
            if abs(dy) >= 1.0:
                continue
            half = rx * math.sqrt(1.0 - dy * dy)
            self.span(row, int((cx - half) * SS), int((cx + half) * SS), color)

    def rrect(self, x0, y0, x1, y1, r, color, outline=None, ow=5):
        if outline is not None:
            self.rrect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow, outline)
        for row in range(int(y0 * SS), int(y1 * SS) + 1):
            y = row / SS
            inset = 0.0
            if y < y0 + r:
                dy = (y0 + r - y) / r
                inset = r - r * math.sqrt(max(0.0, 1.0 - dy * dy))
            elif y > y1 - r:
                dy = (y - (y1 - r)) / r
                inset = r - r * math.sqrt(max(0.0, 1.0 - dy * dy))
            self.span(row, int((x0 + inset) * SS), int((x1 - inset) * SS), color)

    def poly(self, points, color, outline=None, ow=5):
        if outline is not None:
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                self.capsule(x0, y0, x1, y1, ow, outline)
        ys = [p[1] for p in points]
        n = len(points)
        for row in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            y = row / SS
            nodes = []
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(row, int(nodes[i] * SS), int(nodes[i + 1] * SS), color)

    def capsule(self, x0, y0, x1, y1, r, color, outline=None, ow=5):
        """Thick line segment, stamped from circles along its length."""
        if outline is not None:
            self.capsule(x0, y0, x1, y1, r + ow, outline)
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist / max(2.0, r * 0.4)))
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        """Elliptical arc stroke; angles in degrees, 0 = +x, clockwise."""
        steps = max(8, int(abs(a1 - a0) / 3))
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            self.ellipse(cx + rx * math.cos(a), cy + ry * math.sin(a),
                         width, width, color)

    def rot_ellipse(self, cx, cy, rx, ry, deg, color, outline=None, ow=5):
        a = math.radians(deg)
        pts = []
        for i in range(56):
            t = 2 * math.pi * i / 56
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * math.cos(a) - ey * math.sin(a),
                        cy + ex * math.sin(a) + ey * math.cos(a)))
        self.poly(pts, color, outline, ow)

    def cloud(self, cx, cy, scale, color=FLUFF, shade=True):
        """A puff of stuffing: overlapping circles with an ink rim."""
        bumps = [(-0.62, 0.10, 0.42), (-0.30, -0.22, 0.50), (0.05, -0.34, 0.56),
                 (0.42, -0.18, 0.48), (0.68, 0.12, 0.38), (0.30, 0.24, 0.46),
                 (-0.28, 0.26, 0.46), (0.0, 0.05, 0.58)]
        for dx, dy, r in bumps:
            self.ellipse(cx + dx * scale, cy + dy * scale,
                         r * scale + 4, r * scale + 4, INK)
        for dx, dy, r in bumps:
            self.ellipse(cx + dx * scale, cy + dy * scale,
                         r * scale, r * scale, color)
        if shade:
            self.arc(cx - 0.18 * scale, cy + 0.30 * scale, 0.26 * scale,
                     0.16 * scale, 35, 145, max(2.0, scale * 0.04),
                     FLUFF_SHADE)

    def downsample(self):
        """Average each SSxSS block down to one 1024-space pixel row set."""
        rows = []
        w = self.w
        for y in range(SIZE):
            row = bytearray(SIZE * 3)
            top = (y * SS) * w * 3
            bot = (y * SS + 1) * w * 3
            for x in range(SIZE):
                i = top + x * SS * 3
                j = bot + x * SS * 3
                o = x * 3
                row[o] = (self.buf[i] + self.buf[i + 3] +
                          self.buf[j] + self.buf[j + 3]) >> 2
                row[o + 1] = (self.buf[i + 1] + self.buf[i + 4] +
                              self.buf[j + 1] + self.buf[j + 4]) >> 2
                row[o + 2] = (self.buf[i + 2] + self.buf[i + 5] +
                              self.buf[j + 2] + self.buf[j + 5]) >> 2
            rows.append(bytes(row))
        return rows



def mirror(points):
    """Mirror a point list across the vertical centre line x=512."""
    return [(1024 - x, y) for x, y in reversed(points)]


def polyline(c, points, r, color, outline=None, ow=3):
    """Stroke a chain of capsule segments through the given points."""
    for i in range(len(points) - 1):
        c.capsule(points[i][0], points[i][1], points[i + 1][0],
                  points[i + 1][1], r, color, outline, ow)


def toe_lines(c, xs, y0, y1):
    for x in xs:
        c.capsule(x, y0, x, y1, 4, INK)


def draw_room(c):
    c.rect(0, 0, SIZE, 836, WALL)
    for x in range(40, SIZE, 128):
        c.rect(x, 0, x + 44, 836, WALL_STRIPE)
    # Crooked picture frame, knocked askew by the explosion.
    c.poly([(96, 96), (286, 66), (310, 238), (120, 268)], WOOD, INK, 5)
    c.poly([(118, 114), (270, 88), (288, 220), (138, 246)], FRAME_ART)
    c.ellipse(204, 150, 34, 34, TAG)          # little sun in the picture
    c.poly([(128, 238), (196, 168), (246, 214), (280, 188), (288, 220),
            (138, 246)], SOFA_LIGHT)          # little hills
    # Tilted wall clock on the other side.
    c.ellipse(856, 158, 74, 74, CREAM, INK, 6)
    c.capsule(856, 158, 856, 108, 6, INK)
    c.capsule(856, 158, 894, 178, 6, INK)
    c.ellipse(856, 158, 9, 9, COLLAR)
    # Floor and rug.
    c.rect(0, 836, SIZE, SIZE, FLOOR)
    for y in range(872, SIZE, 52):
        c.rect(0, y, SIZE, y + 5, FLOOR_LINE)
    c.ellipse(512, 946, 430, 86, RUG, INK, 5)
    c.ellipse(512, 946, 356, 64, RUG_RING)
    c.ellipse(512, 946, 356, 64, RUG)


def draw_sofa(c):
    # Legs.
    for x in (150, 838):
        c.rrect(x, 838, x + 36, 892, 8, WOOD, INK, 5)
    # Backrest.
    c.rrect(104, 296, 920, 660, 64, SOFA, INK, 7)
    c.rrect(104, 296, 920, 372, 64, SOFA_LIGHT)
    c.rect(104, 372, 920, 388, SOFA)
    # Surviving side back-cushions, knocked crooked.
    c.poly([(150, 352), (372, 330), (388, 588), (162, 606)], SOFA_LIGHT, INK, 6)
    c.poly([(652, 330), (874, 352), (862, 606), (636, 588)], SOFA_LIGHT, INK, 6)
    c.capsule(178, 392, 360, 374, 5, SOFA_DARK)
    c.capsule(664, 374, 846, 392, 5, SOFA_DARK)
    # The crater where the middle cushion used to be.
    c.ellipse(512, 520, 196, 168, CRATER, INK, 6)
    c.ellipse(512, 520, 158, 132, (96, 54, 44))
    # Torn cushion flaps flaring up like wings behind the dog.
    left_flap = [(400, 660), (286, 500), (196, 320), (300, 392), (252, 244),
                 (386, 372), (368, 252), (456, 440), (466, 640)]
    right_flap = mirror(left_flap)
    c.poly(left_flap, CUSHION, INK, 6)
    c.poly(right_flap, CUSHION, INK, 6)
    c.poly([(404, 622), (318, 500), (262, 388), (344, 452), (322, 352),
            (422, 472), (438, 612)], CUSHION_LINING)
    c.poly([(620, 622), (706, 500), (762, 388), (680, 452), (702, 352),
            (602, 472), (586, 612)], CUSHION_LINING)
    # Coral cushion remnants with jagged torn edges on the seat.
    c.poly([(196, 700), (352, 688), (330, 724), (368, 748), (322, 776),
            (360, 806), (210, 818), (188, 752)], CUSHION, INK, 6)
    c.poly([(828, 700), (672, 688), (694, 724), (656, 748), (702, 776),
            (664, 806), (814, 818), (836, 752)], CUSHION, INK, 6)
    # A sprung sofa spring escaping on the left.
    spring = [(356, 612), (322, 578), (364, 552), (320, 524), (362, 496),
              (330, 462)]
    polyline(c, spring, 7, GREY, INK, 3)
    # Seat base and front.
    c.rrect(128, 636, 896, 852, 42, SOFA, INK, 7)
    c.rrect(128, 636, 896, 706, 42, SOFA_LIGHT)
    c.rect(128, 706, 896, 716, SOFA)
    # Torn seam spilling stuffing down the seat front, left of centre.
    seam = [(300, 716), (330, 748), (306, 778), (338, 806), (316, 840)]
    polyline(c, seam, 6, INK)
    # Armrests.
    c.rrect(64, 508, 224, 852, 58, SOFA, INK, 7)
    c.rrect(800, 508, 960, 852, 58, SOFA, INK, 7)
    c.rrect(64, 508, 224, 592, 58, SOFA_LIGHT)
    c.rect(64, 592, 224, 604, SOFA)
    c.rrect(800, 508, 960, 592, 58, SOFA_LIGHT)
    c.rect(800, 592, 960, 604, SOFA)
    c.ellipse(144, 700, 46, 92, SOFA_DARK)
    c.ellipse(880, 700, 46, 92, SOFA_DARK)


def draw_fluff_field(c):
    # Halo of floating stuffing ringing the dog's head.
    for i in range(12):
        a = math.radians(i * 360 / 12 + 8)
        hx = 512 + 238 * math.cos(a)
        hy = 352 + 218 * math.sin(a)
        if hy > 540:      # keep the lower arc clear of the body
            continue
        c.cloud(hx, hy, 28 + (i % 3) * 8)
    # Drifts on the armrests and seat corners.
    c.cloud(146, 512, 74)
    c.cloud(884, 500, 66)
    c.cloud(238, 660, 62)
    c.cloud(792, 664, 58)
    # Loose floating bits with motion dots.
    for x, y, s in [(176, 330, 30), (852, 318, 36), (118, 452, 26),
                    (912, 442, 28), (262, 176, 30), (770, 168, 26)]:
        c.cloud(x, y, s)


def draw_dog(c):
    # Tail sweeping out on the seat to the viewer's right, fluffy tip.
    c.capsule(648, 792, 792, 756, 34, DOG, INK, 6)
    c.capsule(760, 764, 828, 716, 30, DOG_LIGHT, INK, 6)
    c.cloud(848, 700, 40)
    # Haunches: the wide proud sitting base.
    c.ellipse(512, 756, 196, 128, DOG, INK, 7)
    c.ellipse(392, 788, 86, 74, DOG_DARK, INK, 6)
    c.ellipse(632, 788, 86, 74, DOG_DARK, INK, 6)
    # Hind paws planted at the front.
    c.ellipse(372, 856, 62, 34, DOG_LIGHT, INK, 6)
    c.ellipse(652, 856, 62, 34, DOG_LIGHT, INK, 6)
    toe_lines(c, (348, 372, 396, 628, 652, 676), 844, 862)
    # Chest rising bolt upright from the crater.
    c.poly([(402, 800), (424, 540), (470, 470), (554, 470), (600, 540),
            (622, 800)], DOG, INK, 7)
    c.ellipse(512, 664, 92, 138, CREAM)
    # Left front leg straight down, paw planted on the seat.
    c.capsule(446, 640, 438, 812, 40, DOG, INK, 6)
    c.ellipse(436, 838, 56, 32, DOG_LIGHT, INK, 6)
    toe_lines(c, (414, 436, 458), 822, 846)
    # Right front leg raised outside the silhouette, taking the oath.
    c.capsule(596, 576, 700, 492, 40, DOG, INK, 6)
    c.capsule(700, 492, 738, 408, 36, DOG, INK, 6)
    c.rot_ellipse(752, 378, 52, 66, 18, DOG_LIGHT, INK, 6)
    # Paw pads facing the viewer.
    c.ellipse(752, 398, 26, 20, TONGUE, INK, 4)
    for dx, dy in [(-32, -34), (-11, -46), (12, -46), (33, -32)]:
        c.ellipse(752 + dx, 378 + dy, 11, 14, TONGUE, INK, 3)
    # Collar and tag.
    c.arc(512, 478, 104, 62, 18, 162, 17, COLLAR)
    c.arc(512, 478, 104, 62, 18, 162, 4, INK)
    c.ellipse(512, 552, 24, 24, TAG, INK, 5)
    c.ellipse(512, 552, 9, 9, CUSHION_DARK)
    # Ears: long golden flaps framing the face.
    c.rot_ellipse(372, 384, 68, 118, 16, DOG_EAR, INK, 6)
    c.rot_ellipse(652, 384, 68, 118, -16, DOG_EAR, INK, 6)
    c.rot_ellipse(382, 402, 36, 82, 16, DOG_DARK)
    c.rot_ellipse(642, 402, 36, 82, -16, DOG_DARK)
    # Head, chin up.
    c.ellipse(512, 352, 160, 138, DOG, INK, 7)
    c.arc(512, 268, 96, 58, 200, 340, 10, DOG_LIGHT)
    # Muzzle.
    c.ellipse(512, 428, 88, 62, CREAM, INK, 5)
    c.ellipse(512, 398, 40, 28, NOSE, INK, 4)
    c.ellipse(496, 388, 13, 8, (140, 118, 110))
    c.capsule(512, 424, 512, 444, 5, INK)
    # Smug asymmetric smirk, lifted on the viewer's right.
    c.arc(484, 440, 30, 20, 15, 105, 6, INK)
    c.arc(540, 436, 30, 20, 55, 160, 6, INK)
    c.capsule(566, 428, 580, 416, 6, INK)
    # Half-closed eyes glancing sideways (to the viewer's left).
    for ex in (442, 582):
        c.ellipse(ex, 348, 32, 28, (255, 255, 255), INK, 5)
        c.ellipse(ex - 12, 344, 14, 17, NOSE)
        c.ellipse(ex - 17, 337, 5, 6, (255, 255, 255))
        c.arc(ex, 344, 36, 30, 200, 340, 7, DOG_DARK)   # soft upper lid
    # Innocently raised brows -- one higher than the other.
    c.arc(442, 288, 38, 22, 210, 330, 7, DOG_DARK)
    c.arc(582, 278, 38, 22, 210, 330, 7, DOG_DARK)
    # Blush of pure innocence.
    c.ellipse(398, 420, 30, 17, BLUSH)
    c.ellipse(626, 420, 30, 17, BLUSH)
    # A tell-tale tuft of fluff stuck to the corner of his mouth.
    c.cloud(592, 452, 30)
    # Tilted crown of fluff on top of his head.
    c.cloud(452, 208, 58)
    c.cloud(528, 192, 44)


def draw_foreground_fluff(c):
    # Stuffing spilling over the seat front and pooling on the floor.
    c.cloud(322, 742, 56)
    c.cloud(700, 756, 50)
    c.cloud(512, 884, 78)
    c.cloud(300, 916, 66)
    c.cloud(724, 922, 70)
    c.cloud(150, 884, 52)
    c.cloud(880, 880, 56)


def render():
    c = Canvas()
    draw_room(c)
    draw_sofa(c)
    draw_fluff_field(c)
    draw_dog(c)
    draw_foreground_fluff(c)
    return c.downsample()


def write_png(path, rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), render())


if __name__ == "__main__":
    main()
