#!/usr/bin/env python3
"""Brewed to Perfection - a sleepy owl barista's first latte art.

Stdlib-only hand-rolled renderer: scanline polygon/ellipse fills, thick
polylines and a tiny bitmap font, supersampled 2x and box-downsampled,
encoded as PNG with zlib+struct. Writes one 1024x1024 picture to
/output/entry.png (falling back to ./output/entry.png).
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2

# Cozy morning-cafe palette.
WALL = (250, 231, 205)
WALL_D = (243, 214, 176)
WOOD = (146, 94, 58)
WOOD_D = (116, 71, 42)
OWL = (146, 104, 72)
OWL_D = (110, 76, 50)
OWL_L = (196, 152, 108)
CREAM = (255, 246, 226)
APRON = (64, 145, 140)
APRON_D = (46, 112, 108)
CORAL = (224, 102, 80)
COFFEE = (94, 58, 36)
COFFEE_L = (140, 92, 56)
MILK = (255, 252, 244)
STEEL = (176, 188, 196)
STEEL_D = (128, 142, 152)
INK = (58, 40, 30)
PINK = (244, 168, 150)
AMBER = (244, 178, 84)


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        row = y * self.w * 3
        self.px[row + x0 * 3: row + (x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * SS), int(y1 * SS) + 1):
            self._span(y, x0 * SS, x1 * SS, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for y in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            t = (y / SS - cy) / ry
            if abs(t) >= 1:
                continue
            half = rx * math.sqrt(1 - t * t)
            self._span(y, (cx - half) * SS, (cx + half) * SS, color)

    def ring(self, cx, cy, rx, ry, thick, color):
        irx, iry = rx - thick, ry - thick
        for y in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            dy = y / SS - cy
            t = dy / ry
            if abs(t) >= 1:
                continue
            half = rx * math.sqrt(1 - t * t)
            ti = dy / iry if iry > 0 else 2
            if abs(ti) < 1:
                ihalf = irx * math.sqrt(1 - ti * ti)
                self._span(y, (cx - half) * SS, (cx - ihalf) * SS, color)
                self._span(y, (cx + ihalf) * SS, (cx + half) * SS, color)
            else:
                self._span(y, (cx - half) * SS, (cx + half) * SS, color)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            dy = y / SS
            nodes = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= dy < y1) or (y1 <= dy < y0):
                    nodes.append(x0 + (dy - y0) / (y1 - y0) * (x1 - x0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(y, nodes[i] * SS, nodes[i + 1] * SS, color)

    def line(self, x0, y0, x1, y1, width, color):
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                      (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color)
        self.ellipse(x0, y0, width / 2, width / 2, color)
        self.ellipse(x1, y1, width / 2, width / 2, color)

    def polyline(self, pts, width, color):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], width, color)

    def downsample(self):
        out = bytearray(W * H * 3)
        sw = self.w
        for y in range(H):
            for x in range(W):
                acc = [0, 0, 0]
                for yy in (2 * y, 2 * y + 1):
                    base = (yy * sw + 2 * x) * 3
                    for xx in (0, 1):
                        i = base + xx * 3
                        acc[0] += self.px[i]
                        acc[1] += self.px[i + 1]
                        acc[2] += self.px[i + 2]
                o = (y * W + x) * 3
                out[o] = acc[0] // 4
                out[o + 1] = acc[1] // 4
                out[o + 2] = acc[2] // 4
        return bytes(out)


def heart_points(cx, cy, scale, tilt=0.0, squash=1.0, lopsided=0.0):
    """Parametric heart outline; lopsided shifts one lobe for the gag."""
    pts = []
    for i in range(73):
        t = i / 72 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        if x > 0:
            x *= 1.0 + lopsided
            y += lopsided * 6
        x, y = x * scale, -y * scale * squash
        ca, sa = math.cos(tilt), math.sin(tilt)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts


def steam_curl(cv, x, y, height, color, width=9):
    pts = []
    for i in range(25):
        t = i / 24
        pts.append((x + 26 * math.sin(t * math.pi * 1.6), y - height * t))
    cv.polyline(pts, width, color)


# Only the sleepy letter is needed.
Z_GLYPH = ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"]


def draw_z(cv, cx, cy, cell, color):
    for r, row in enumerate(Z_GLYPH):
        for c, bit in enumerate(row):
            if bit == '#':
                x = cx + (c - 2) * cell
                y = cy + (r - 3) * cell
                cv.rect(x - cell * 0.52, y - cell * 0.52,
                        x + cell * 0.52, y + cell * 0.52, color)


def draw_cafe(cv):
    # Wall with a soft morning glow behind the lamp.
    cv.rect(0, 0, 1024, 1024, WALL)
    cv.ellipse(560, 170, 190, 170, (253, 238, 208))
    cv.rect(0, 700, 1024, 800, WALL_D)

    # Arched window, left: sunrise over little hills.
    cv.rect(70, 236, 330, 574, WOOD_D)
    cv.ellipse(200, 236, 130, 130, WOOD_D)
    cv.rect(88, 248, 312, 556, (255, 228, 178))
    cv.ellipse(200, 248, 112, 112, (255, 228, 178))
    cv.ellipse(258, 312, 44, 44, AMBER)
    for cxh, cyh, rxh, ryh, col in ((170, 552, 110, 58, (168, 190, 140)),
                                     (292, 566, 84, 46, (140, 172, 122))):
        hill = []
        for i in range(25):
            a = math.pi + math.pi * i / 24
            hill.append((min(312, max(88, cxh + rxh * math.cos(a))),
                         cyh + ryh * math.sin(a)))
        hill += [(312, 556), (88, 556)]
        cv.polygon(hill, col)
    cv.rect(194, 140, 206, 556, WOOD_D)
    cv.rect(88, 392, 312, 404, WOOD_D)
    # Curtain swags.
    cv.polygon([(88, 150), (170, 150), (120, 300), (88, 330)], CORAL)
    cv.polygon([(312, 150), (230, 150), (280, 300), (312, 330)], CORAL)

    # Bunting across the top-left.
    rope = [(x, 58 + 46 * math.sin(math.pi * x / 660)) for x in range(0, 661, 30)]
    cv.polyline(rope, 5, WOOD_D)
    flag_cols = (CORAL, APRON, AMBER, PINK)
    for i in range(9):
        x = 36 + i * 72
        y = 58 + 46 * math.sin(math.pi * (x + 24) / 660)
        cv.polygon([(x, y), (x + 48, y + 4), (x + 24, y + 58)], flag_cols[i % 4])

    # Hanging sign with a heart, top right.
    cv.line(806, 0, 838, 96, 5, WOOD_D)
    cv.line(944, 0, 912, 96, 5, WOOD_D)
    cv.rect(782, 96, 968, 204, WOOD_D)
    cv.rect(794, 108, 956, 192, WOOD)
    cv.polygon(heart_points(875, 152, 2.6), CREAM)

    # Shelf with jars and cups, right.
    cv.rect(688, 292, 964, 312, WOOD_D)
    for x, w, h, col in ((716, 52, 74, APRON), (786, 44, 58, CORAL),
                         (848, 56, 84, AMBER), (920, 40, 52, PINK)):
        cv.rect(x, 292 - h, x + w, 292, col)
        cv.rect(x - 3, 292 - h - 12, x + w + 3, 292 - h, WOOD_D)
        cv.ellipse(x + w / 2, 292 - h / 2, 10, 13, CREAM)
    for x in (736, 816, 896):
        cv.line(x, 312, x, 330, 4, WOOD_D)
        cv.polygon([(x - 22, 330), (x + 22, 330), (x + 16, 366), (x - 16, 366)], CREAM)
        cv.ring(x + 26, 348, 11, 13, 5, CREAM)

    # Pendant lamp.
    cv.line(560, 0, 560, 96, 6, INK)
    cv.polygon([(492, 168), (628, 168), (588, 96), (532, 96)], CORAL)
    cv.ellipse(560, 178, 30, 20, AMBER)

    # Counter: top surface and planked front.
    cv.rect(0, 800, 1024, 1024, WOOD_D)
    cv.rect(0, 800, 1024, 838, WOOD)
    cv.rect(0, 800, 1024, 812, (178, 126, 82))
    for x in range(64, 1024, 128):
        cv.rect(x, 852, x + 6, 1010, (96, 58, 34))
    cv.rect(0, 852, 1024, 860, (96, 58, 34))


def draw_owl(cv):
    # Ear tufts and ruffled head feathers.
    cv.polygon([(248, 348), (282, 238), (330, 330)], OWL_D)
    cv.polygon([(462, 348), (428, 238), (380, 330)], OWL_D)
    cv.polygon([(262, 340), (290, 272), (318, 332)], OWL)
    cv.polygon([(448, 340), (420, 272), (392, 332)], OWL)

    # Body and belly.
    cv.ellipse(355, 575, 158, 208, OWL)
    cv.ellipse(355, 650, 108, 138, OWL_L)
    # Left wing resting at her side, with feather grooves.
    cv.ellipse(218, 612, 40, 100, OWL_D)
    for i in range(3):
        cv.line(206 + i * 14, 552, 200 + i * 14, 664, 5, OWL)
    # Ruffle spikes down the left cheek.
    for i, y in enumerate((392, 436, 480)):
        cv.polygon([(232, y), (196, y + 22), (238, y + 40)], OWL_D)

    # Face disc, rimmed in brown so it reads against the pale wall.
    cv.ellipse(355, 428, 130, 114, OWL)
    cv.ellipse(355, 428, 120, 104, CREAM)
    cv.ellipse(310, 412, 62, 66, (255, 250, 236))
    cv.ellipse(400, 412, 62, 66, (255, 250, 236))
    # Wide-awake left eye.
    cv.ellipse(308, 428, 35, 40, (255, 255, 255))
    cv.ellipse(314, 434, 16, 19, INK)
    cv.ellipse(308, 424, 6, 7, (255, 255, 255))
    # Half-shut right eye: heavy lid, lash line, pupil peeking out.
    cv.ellipse(402, 440, 34, 24, (255, 255, 255))
    cv.ellipse(404, 450, 13, 10, INK)
    cv.polygon([(366, 414), (438, 414), (436, 446), (368, 446)], OWL_L)
    lid = [(368 + i * 6, 446 - 7 * math.sin(math.pi * i / 11)) for i in range(12)]
    cv.polyline(lid, 8, INK)
    cv.line(436, 442, 452, 452, 6, INK)  # one sleepy lash
    # Brow raised on the awake side, drooping on the sleepy side.
    cv.line(278, 376, 336, 364, 9, OWL_D)
    cv.line(374, 392, 432, 404, 9, OWL_D)
    # Beak, slightly open with effort.
    cv.polygon([(332, 466), (378, 466), (355, 498)], AMBER)
    cv.line(340, 480, 370, 480, 5, (196, 128, 52))
    # Blush.
    cv.ellipse(258, 490, 22, 13, PINK)
    cv.ellipse(452, 490, 22, 13, PINK)

    # Apron: bib below the beak, straps to the cheeks, skirt, pocket heart.
    cv.line(316, 524, 294, 480, 13, APRON_D)
    cv.line(394, 524, 416, 480, 13, APRON_D)
    cv.polygon([(312, 518), (398, 518), (420, 580), (290, 580)], APRON)
    cv.polygon([(290, 580), (420, 580), (448, 792), (262, 792)], APRON)
    cv.rect(262, 764, 448, 792, APRON_D)
    cv.line(290, 580, 420, 580, 8, APRON_D)
    cv.rect(316, 656, 396, 736, APRON_D)
    cv.rect(324, 664, 388, 728, APRON)
    cv.polygon(heart_points(356, 698, 1.15), CREAM)
    # Feet peeking under the apron hem.
    cv.ellipse(296, 798, 34, 13, AMBER)
    cv.ellipse(416, 798, 34, 13, AMBER)

    # Right wing stretched out, gripping the pitcher handle.
    cv.line(468, 596, 578, 502, 46, OWL)
    cv.line(468, 596, 578, 502, 46, OWL)
    for i in range(3):
        cv.line(500 + i * 26, 572 - i * 24, 522 + i * 26, 596 - i * 24, 5, OWL_D)
    cv.ellipse(562, 500, 26, 22, OWL_D)

    # Sleepy Zzz drifting up toward the lamp, growing as they float away.
    draw_z(cv, 488, 332, 6, APRON_D)
    draw_z(cv, 518, 280, 8.5, APRON)
    draw_z(cv, 548, 224, 11, CORAL)


def draw_pitcher_and_mug(cv):
    # Big ceramic mug on a saucer, right of the owl.
    cv.ellipse(748, 808, 196, 30, CREAM)
    cv.ellipse(748, 802, 168, 24, (238, 220, 196))
    cv.ring(916, 712, 52, 66, 26, CORAL)  # handle
    cv.polygon([(596, 624), (900, 624), (884, 792), (612, 792)], CORAL)
    cv.ellipse(748, 792, 136, 22, CORAL)
    cv.polygon([(596, 624), (648, 624), (640, 792), (612, 792)], (232, 128, 106))
    cv.ellipse(748, 624, 152, 44, (244, 226, 204))       # rim
    cv.ellipse(748, 624, 138, 38, COFFEE)                # coffee surface
    cv.ellipse(700, 614, 62, 16, COFFEE_L)
    # The hilariously crooked heart: one fat lobe, tilted, off-centre.
    cv.polygon(heart_points(752, 614, 3.9, tilt=0.20, squash=0.64,
                            lopsided=0.34), MILK)
    for x, y, r in ((646, 640, 9), (668, 652, 6), (848, 612, 8), (826, 648, 6)):
        cv.ellipse(x, y, r, r * 0.55, MILK)
    # A drip escaping down the mug's side.
    cv.ellipse(642, 692, 7, 22, MILK)

    # Steel milk pitcher, tipped toward the mug, wing gripping its handle.
    cv.polyline([(566, 452), (532, 486), (548, 534), (588, 548)], 13, STEEL_D)
    cv.polygon([(574, 424), (662, 452), (640, 556), (552, 528)], STEEL)
    cv.polygon([(574, 424), (606, 434), (588, 540), (552, 528)], (198, 210, 218))
    cv.polygon([(662, 452), (712, 486), (650, 500)], STEEL)   # spout
    cv.ellipse(618, 438, 50, 17, STEEL_D)                     # opening
    cv.ellipse(626, 442, 40, 12, MILK)                        # milk inside
    cv.ellipse(552, 502, 24, 20, OWL_D)                       # wing tip on handle

    # The careful stream of steamed milk, landing just off the heart.
    cv.polygon([(700, 490), (712, 494), (708, 556), (706, 618),
                (696, 618), (698, 556)], MILK)
    for x, y, r in ((688, 612, 6), (722, 606, 5)):
        cv.ellipse(x, y, r, r, MILK)

    # Steam curls rising on the far side of the mug.
    steam_curl(cv, 812, 598, 142, (232, 214, 192), 10)
    steam_curl(cv, 878, 600, 112, (232, 214, 192), 9)


def draw_counter_props(cv):
    # Croissant on a plate, far left.
    cv.ellipse(148, 808, 102, 22, CREAM)
    for x, y, rx, ry, col in ((92, 788, 34, 24, (206, 140, 76)),
                              (148, 776, 44, 30, (222, 158, 88)),
                              (204, 788, 34, 24, (206, 140, 76))):
        cv.ellipse(x, y, rx, ry, col)
    for x in (118, 148, 178):
        cv.line(x, 758, x - 6, 796, 6, (176, 112, 58))
    # Scattered coffee beans.
    for x, y in ((520, 820), (566, 806), (958, 822), (492, 842)):
        cv.ellipse(x, y, 15, 10, COFFEE)
        cv.line(x - 9, y, x + 9, y, 4, COFFEE_L)
    # Spoon resting by the saucer.
    cv.line(560, 852, 640, 884, 9, STEEL)
    cv.ellipse(552, 848, 20, 13, STEEL)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3] for y in range(H))

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(
            ">I", zlib.crc32(body) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)
    return len(png)


def main():
    cv = Canvas(W * SS, H * SS, WALL)
    draw_cafe(cv)
    draw_owl(cv)
    draw_pitcher_and_mug(cv)
    draw_counter_props(cv)
    rgb = cv.downsample()
    out_dir = "/output" if os.path.isdir("/output") and os.access("/output", os.W_OK) else "output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, rgb)
    print(f"wrote {path}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
