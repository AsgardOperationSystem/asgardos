#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026-present Asgard OS
"""Draws Asgard's own artwork for the systems whose Art Book Next art doesn't fit them: Ports, PC, Tools, Switch and Switch 2.
Original pixel-art scenes, drawn at 152x360 and scaled 3x with hard edges, in the theme's format: 454x1080, with the
theme's slanted-strip alpha (taken from its own ports.png). Home crops a system's art to its middle (the tile's square,
the card's band, the blurred backdrop), so each scene's subject sits in rows ~135-225 of 360, columns ~30-121 of 152.
Also the logos PC, Switch and Switch 2: plain wordmarks in Home's font (Nunito Black, OFL), as paths, so they need no font.
Run on a computer (Pillow, fontTools); its output in ../art is what the image installs:
    asgard-art.py <the theme's _inc/systems folder, for the alpha> [<out folder>]"""
import math
import os
import random
import sys

from PIL import Image

W, H, SCALE = 152, 360, 3
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def hexc(s):
    return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self):
        self.im = Image.new("RGB", (W, H))
        self.px = self.im.load()

    def put(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            self.px[x, y] = c

    def get(self, x, y):
        return self.px[min(max(x, 0), W - 1), min(max(y, 0), H - 1)]

    def gradient(self, y0, y1, stops, x0=0, x1=W):
        """Vertical gradient through colour stops [(t, colour)], ordered-dithered into bands like hand-made pixel art."""
        for y in range(y0, y1):
            t = (y - y0) / max(1, y1 - y0 - 1)
            for i in range(len(stops) - 1):
                if stops[i][0] <= t <= stops[i + 1][0]:
                    a, b = stops[i], stops[i + 1]
                    break
            u = (t - a[0]) / max(1e-6, b[0] - a[0]) * 4   # four bands per stop pair
            band = int(u)
            frac = u - band
            for x in range(x0, x1):
                k = band + (1 if frac * 16 > BAYER[y % 4][x % 4] else 0)
                self.put(x, y, mix(a[1], b[1], min(k, 4) / 4))

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1):
            for x in range(x0, x1):
                self.put(x, y, c)

    def disc(self, cx, cy, r, c, only=None):
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r and (only is None or only(x, y)):
                    self.put(x, y, c)

    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(pts)):
                (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % len(pts)]
                if (ya <= y + 0.5 < yb) or (yb <= y + 0.5 < ya):
                    xs.append(xa + (y + 0.5 - ya) * (xb - xa) / (yb - ya))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for x in range(int(round(xs[i])), int(round(xs[i + 1]))):
                    self.put(x, y, c)

    def line(self, x0, y0, x1, y1, c, w=1):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n + 1):
            x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            self.rect(int(round(x - (w - 1) / 2)), int(round(y - (w - 1) / 2)),
                      int(round(x - (w - 1) / 2)) + w, int(round(y - (w - 1) / 2)) + w, c)

    def tint(self, x0, y0, x1, y1, c, a, falloff=None):
        """Blends colour c over a box, a at full; falloff(x, y) scales it (glows, beams)."""
        for y in range(max(0, y0), min(H, y1)):
            for x in range(max(0, x0), min(W, x1)):
                k = a * (falloff(x, y) if falloff else 1)
                if k > 0:
                    self.px[x, y] = mix(self.px[x, y], c, min(1, k))

    def stars(self, y0, y1, n, seed, colours):
        rnd = random.Random(seed)
        for _ in range(n):
            x, y = rnd.randrange(W), rnd.randrange(y0, y1)
            c = rnd.choice(colours)
            self.put(x, y, c)
            if rnd.random() < 0.12:   # a bright one: a small cross
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    self.put(x + dx, y + dy, mix(c, self.get(x + dx, y + dy), 0.5))


# --- Ports: a harbour at dusk, a lighthouse on the rocks, a sailboat under the setting sun --------------------------------
def ports():
    c = Canvas()
    c.gradient(0, 206, [(0, hexc("#140b2e")), (0.45, hexc("#3b1d5e")), (0.7, hexc("#9c2f6b")), (0.88, hexc("#f06a4a")),
                        (1, hexc("#ffb85c"))])
    c.stars(0, 120, 90, 1, [hexc("#ffffff"), hexc("#ffd9f2"), hexc("#b9c6ff")])
    # the sun, half set, with the retro cut-out stripes
    sun = lambda x, y: y < 206 and not (y > 186 and (y - 186) % 5 in (0, 1) and y - 186 > (206 - y) // 3)
    c.disc(92, 200, 19, hexc("#ffd36b"), sun)
    c.disc(92, 200, 15, hexc("#fff0a0"), lambda x, y: sun(x, y) and y < 190)
    # far hills on the horizon
    for x in range(W):
        h = 4 + 3 * math.sin(x / 9) + 2 * math.sin(x / 4.3 + 1)
        c.rect(x, int(206 - h), x + 1, 206, hexc("#4a1f4f"))
    # the sea, the sun's path on it
    c.gradient(206, H, [(0, hexc("#2a2a6e")), (0.35, hexc("#16204a")), (1, hexc("#070a1c"))])
    rnd = random.Random(7)
    for y in range(207, H, 3):
        for _ in range(9):
            x, n = rnd.randrange(W), rnd.randrange(2, 7)
            c.rect(x, y, x + n, y + 1, hexc("#3c4a9a"))
        spread = 4 + (y - 206) // 4
        x = 92 + rnd.randrange(-spread, spread + 1)
        c.rect(x - 3, y, x + 4, y + 1, hexc("#ffb85c") if y < 240 else hexc("#e8705a"))
    # rocks and the lighthouse
    c.poly([(14, 222), (24, 196), (38, 188), (58, 192), (70, 206), (76, 222)], hexc("#2b2140"))
    c.poly([(24, 196), (38, 188), (52, 190), (40, 198)], hexc("#463760"))
    for i, (y0, y1) in enumerate([(150, 160), (160, 170), (170, 180), (180, 192)]):
        inset = (192 - y1) // 12
        c.rect(38 + inset, y0, 52 - inset, y1, hexc("#f2ece4") if i % 2 == 0 else hexc("#d8344a"))
    for y in range(150, 192):   # shade its right side
        c.put(50 - (192 - y) // 12, y, mix(c.get(50, y), hexc("#2b2140"), 0.35))
    c.rect(36, 147, 54, 150, hexc("#2b2140"))    # gallery
    c.rect(40, 137, 50, 147, hexc("#ffe680"))    # the lamp
    c.rect(41, 139, 49, 145, hexc("#fffbe0"))
    c.poly([(38, 137), (45, 130), (52, 137)], hexc("#d8344a"))   # roof
    c.put(45, 128, hexc("#2b2140")); c.put(45, 129, hexc("#2b2140"))
    # its beam across the sky
    c.tint(50, 112, W, 166, hexc("#fff3b0"), 0.55,
           lambda x, y: max(0, 1 - abs((y - 142) - (x - 50) * -0.18) / (3 + (x - 50) * 0.22)) * max(0, 1 - (x - 50) / 110))
    c.tint(30, 125, 60, 160, hexc("#fff3b0"), 0.5, lambda x, y: max(0, 1 - math.hypot(x - 45, y - 142) / 15))
    # a sailboat
    c.poly([(98, 212), (122, 212), (118, 218), (102, 218)], hexc("#2b2140"))
    c.rect(109, 178, 111, 212, hexc("#2b2140"))
    c.poly([(111, 180), (111, 210), (126, 210)], hexc("#fff6e8"))
    c.poly([(109, 186), (109, 210), (99, 210)], hexc("#ffd0b0"))
    # gulls
    for gx, gy in ((70, 150), (78, 144), (120, 160)):
        for dx, dy in ((-2, -1), (-1, 0), (1, 0), (2, -1)):
            c.put(gx + dx, gy + dy, hexc("#2b2140"))
        c.put(gx, gy + 1, hexc("#2b2140"))
    return c


# --- PC: a desk at night, the monitor glowing with a little platformer of our own -------------------------------------
def pc():
    c = Canvas()
    c.gradient(0, 196, [(0, hexc("#120f24")), (1, hexc("#2a2347"))])
    # a window with the night outside
    c.rect(14, 40, 138, 122, hexc("#3b3160"))
    c.gradient(44, 118, [(0, hexc("#0c1640")), (1, hexc("#2c3f8a"))], 18, 134)
    c.stars(44, 104, 40, 3, [hexc("#ffffff"), hexc("#c8d4ff")])
    c.disc(112, 62, 8, hexc("#fff4cf"))
    c.disc(115, 59, 7, hexc("#1a2660"), lambda x, y: y < 70)
    for x in range(18, 134):   # the city's skyline
        h = [10, 18, 14, 24, 12, 20, 16, 28, 11, 22][(x // 9) % 10]
        c.rect(x, 118 - h, x + 1, 118, hexc("#151a3a"))
        if (x // 3) % 3 == 0 and (x // 9) % 2 == 0:
            for y in range(120 - h, 116, 4):
                c.put(x, y, hexc("#ffd36b"))
    c.rect(75, 40, 77, 122, hexc("#3b3160"))
    c.rect(14, 80, 138, 82, hexc("#3b3160"))
    # the desk
    c.gradient(196, H, [(0, hexc("#8a5a3a")), (0.08, hexc("#6b4329")), (1, hexc("#2a1a12"))])
    c.rect(0, 196, W, 198, hexc("#b07a4f"))
    # the monitor
    c.rect(34, 126, 118, 190, hexc("#1c1c28"))
    c.rect(36, 128, 116, 188, hexc("#2c2c3c"))
    sx0, sy0, sx1, sy1 = 39, 131, 113, 184
    c.gradient(sy0, sy1, [(0, hexc("#5ac8ff")), (0.7, hexc("#b4ecff")), (1, hexc("#d8f6ff"))], sx0, sx1)
    for x in range(sx0, sx1):   # hills inside the screen
        h = 10 + 5 * math.sin(x / 7) + 3 * math.sin(x / 3.1)
        c.rect(x, int(sy1 - h), x + 1, sy1, hexc("#3aa856"))
        c.put(x, int(sy1 - h), hexc("#7fdc6a"))
    c.rect(sx0, sy1 - 6, sx1, sy1, hexc("#7a4a2a"))
    c.rect(sx0, sy1 - 7, sx1, sy1 - 6, hexc("#5fd05a"))
    for bx in (60, 66, 72):     # floating blocks and a coin
        c.rect(bx, 152, bx + 6, 158, hexc("#e8a33a"))
        c.rect(bx, 152, bx + 6, 153, hexc("#ffd36b"))
        c.put(bx + 5, 157, hexc("#9a5a20"))
    c.disc(87, 146, 2.2, hexc("#ffd84a"))
    # the hero: a round little creature of our own, mid-jump
    c.disc(52, 165, 4.5, hexc("#ff5d8f"))
    c.put(51, 163, hexc("#ffffff")); c.put(54, 163, hexc("#ffffff"))
    c.put(51, 164, hexc("#202030")); c.put(54, 164, hexc("#202030"))
    c.rect(49, 169, 52, 171, hexc("#c43a6a")); c.rect(53, 169, 56, 171, hexc("#c43a6a"))
    c.disc(100, 175, 3, hexc("#7a5ad8"))      # a foe
    c.put(99, 174, hexc("#ffffff")); c.put(101, 174, hexc("#ffffff"))
    c.tint(sx0, sy0, sx1, sy0 + 10, hexc("#ffffff"), 0.18)   # the glass
    # stand, keyboard, mouse, mug
    c.rect(70, 190, 82, 196, hexc("#2c2c3c"))
    c.rect(62, 196, 90, 198, hexc("#1c1c28"))
    c.poly([(30, 214), (36, 204), (112, 204), (118, 214)], hexc("#d9d6e4"))
    for row, y in enumerate((206, 209, 212)):
        for x in range(36 - row * 2, 114 + row * 2, 4):
            c.rect(x, y, x + 3, y + 2, hexc("#a9a5ba"))
    c.disc(128, 210, 3.5, hexc("#d9d6e4")); c.rect(127, 206, 129, 209, hexc("#a9a5ba"))
    c.rect(14, 198, 24, 212, hexc("#d8344a")); c.rect(24, 201, 27, 208, hexc("#d8344a"))
    c.rect(15, 198, 23, 200, hexc("#3a1a10"))
    for i, y in enumerate(range(184, 197, 2)):   # steam
        c.put(18 + (i % 3) - 1, y, hexc("#8a86a8"))
    # the screen's glow on the wall and desk
    c.tint(14, 110, 138, 230, hexc("#7fd8ff"), 0.28,
           lambda x, y: max(0, 1 - math.hypot((x - 76) / 1.3, y - 160) / 62))
    return c


# --- Tools: a workshop pegboard -----------------------------------------------------------------------------------------
def tools():
    c = Canvas()
    c.gradient(0, H, [(0, hexc("#8a4a24")), (0.35, hexc("#d98a4a")), (0.6, hexc("#e8a060")), (1, hexc("#7a3e1c"))])
    for y in range(3, 230, 7):
        for x in range(3 + (y // 7 % 2) * 3, W, 7):
            c.put(x, y, hexc("#5a2c12")); c.put(x + 1, y, hexc("#6b3618"))
    # the bench
    c.gradient(228, H, [(0, hexc("#5a3a2a")), (0.1, hexc("#3a2418")), (1, hexc("#120a08"))])
    c.rect(0, 226, W, 229, hexc("#8a6248"))
    shadow = hexc("#7a3e1c")

    def hang(px, py):
        c.disc(px, py, 1.4, hexc("#3a3a44"))

    # wrench, diagonal
    def wrench(dx, dy, col, hi):
        c.line(48 + dx, 188 + dy, 92 + dx, 140 + dy, col, 6)
        c.disc(48 + dx, 188 + dy, 7, col)
        c.disc(92 + dx, 140 + dy, 8, col)
        if not dx:
            c.disc(95, 137, 4, hexc("#d98a4a"))
            c.poly([(95, 130), (103, 138), (99, 142), (91, 134)], hexc("#d98a4a"))
            c.disc(48, 188, 3, hexc("#d98a4a"))
            c.line(52, 182, 88, 143, hi, 1)
    wrench(2, 2, shadow, None)
    wrench(0, 0, hexc("#c6ccd8"), hexc("#eef2fa"))
    # hammer, left
    c.rect(28, 140, 32, 182, shadow)
    c.rect(26, 138, 30, 180, hexc("#a0602a")); c.rect(26, 138, 27, 180, hexc("#c88040"))
    c.rect(18, 132, 40, 141, hexc("#5a5f6e")); c.rect(18, 132, 40, 134, hexc("#9aa0b0"))
    c.poly([(40, 132), (46, 130), (44, 136), (40, 141)], hexc("#5a5f6e"))
    hang(28, 128)
    # screwdriver, right
    c.rect(118, 132, 126, 156, shadow)
    c.rect(116, 130, 124, 154, hexc("#d8344a")); c.rect(117, 131, 119, 153, hexc("#ff6a6a"))
    c.rect(119, 154, 121, 186, hexc("#c6ccd8")); c.rect(119, 186, 121, 190, hexc("#5a5f6e"))
    hang(120, 126)
    # gears
    def gear(cx, cy, r, teeth, col, hub):
        for i in range(teeth):
            a = i * 2 * math.pi / teeth
            c.disc(cx + math.cos(a) * r, cy + math.sin(a) * r, r * 0.28, col)
        c.disc(cx, cy, r * 0.92, col)
        c.disc(cx, cy, r * 0.38, hub)
    gear(106, 202, 11, 8, shadow, shadow)
    gear(104, 200, 11, 8, hexc("#2fb7a6"), hexc("#d98a4a"))
    gear(124, 212, 7, 6, hexc("#1f8f86"), hexc("#d98a4a"))
    # a tape measure on the bench edge, and a toolbox
    c.rect(20, 208, 46, 226, hexc("#d8344a")); c.rect(20, 208, 46, 211, hexc("#ff6a6a"))
    c.rect(28, 203, 38, 205, hexc("#3a3a44")); c.rect(28, 203, 30, 208, hexc("#3a3a44")); c.rect(36, 203, 38, 208, hexc("#3a3a44"))
    c.rect(31, 214, 35, 218, hexc("#ffd36b"))
    c.disc(64, 219, 7, hexc("#ffd84a")); c.disc(64, 219, 3, hexc("#3a3a44")); c.rect(64, 224, 78, 226, hexc("#ffd84a"))
    # a work lamp's warm light from above
    c.tint(0, 0, W, 230, hexc("#fff0c8"), 0.35, lambda x, y: max(0, 1 - math.hypot(x - 76, (y - 150) * 0.8) / 90))
    return c


# --- Switch 2: a floating island at a red sunrise, a waterfall pouring off it into the lake below -----------------------
def switch2():
    c = Canvas()
    c.gradient(0, 214, [(0, hexc("#1a0618")), (0.35, hexc("#5a0f2e")), (0.62, hexc("#c8203c")), (0.84, hexc("#ff7a4a")),
                        (1, hexc("#ffd08a"))])
    c.stars(0, 90, 50, 5, [hexc("#ffffff"), hexc("#ffc8d8")])
    c.disc(76, 214, 26, hexc("#ffe0a0"), lambda x, y: y < 214)
    c.disc(76, 214, 20, hexc("#fff4d0"), lambda x, y: y < 214)
    # far mountains
    for x in range(W):
        h1 = 26 + 10 * math.sin(x / 13 + 0.5) + 6 * math.sin(x / 5.7)
        c.rect(x, int(214 - h1), x + 1, 214, hexc("#7a1a3c"))
        h2 = 12 + 6 * math.sin(x / 8 + 2) + 3 * math.sin(x / 3.3)
        c.rect(x, int(214 - h2), x + 1, 214, hexc("#4a0f2c"))
    # clouds, lit from below
    rnd = random.Random(11)
    for cx, cy, n in ((26, 118, 6), (128, 104, 5), (60, 92, 4), (120, 176, 5), (20, 190, 4)):
        for i in range(n):
            x, y, r = cx + rnd.randrange(-9, 10), cy + rnd.randrange(-3, 4), rnd.randrange(4, 8)
            c.disc(x, y, r, hexc("#ff9a7a"))
            c.disc(x, y - 1, r - 1, hexc("#ffc8a8"))
    # the island
    top = 150
    c.poly([(42, top), (110, top), (104, top + 10), (92, top + 26), (78, top + 40), (70, top + 30), (56, top + 16)],
           hexc("#4a2a3a"))
    c.poly([(42, top), (110, top), (104, top + 10), (76, top + 12), (56, top + 9)], hexc("#6a3a4a"))
    c.rect(40, top - 3, 112, top + 1, hexc("#3aa86a"))
    c.rect(40, top - 4, 112, top - 3, hexc("#7fe08a"))
    for x in range(42, 110, 5):
        c.put(x, top + 1, hexc("#2f8a56")); c.put(x + 2, top + 2, hexc("#2f8a56"))
    # a tree
    c.rect(55, top - 18, 58, top - 3, hexc("#4a2a3a"))
    c.disc(56, top - 22, 7, hexc("#2f8a56")); c.disc(54, top - 24, 5, hexc("#5fc878")); c.disc(59, top - 20, 4, hexc("#3aa86a"))
    # a small shrine of our own: a red gate
    c.rect(86, top - 14, 88, top - 3, hexc("#d8344a")); c.rect(96, top - 14, 98, top - 3, hexc("#d8344a"))
    c.rect(83, top - 16, 101, top - 14, hexc("#d8344a")); c.rect(85, top - 11, 99, top - 10, hexc("#d8344a"))
    # the waterfall and the lake
    c.rect(104, top + 4, 108, 214, hexc("#bfe8ff"))
    for y in range(top + 4, 214, 3):
        c.put(105 + (y // 3) % 3, y, hexc("#ffffff"))
    c.gradient(214, H, [(0, hexc("#ff8a5a")), (0.15, hexc("#8a2042")), (1, hexc("#1a0618"))])
    for y in range(215, 290, 3):
        for _ in range(6):
            x, n = rnd.randrange(W), rnd.randrange(2, 6)
            c.rect(x, y, x + n, y + 1, hexc("#ffb08a") if y < 240 else hexc("#b03a5a"))
    c.disc(106, 216, 5, hexc("#ffffff"), lambda x, y: y >= 214)
    c.tint(0, 120, W, 214, hexc("#ffd08a"), 0.3, lambda x, y: max(0, 1 - math.hypot(x - 76, y - 214) / 90))
    return c


# --- Switch: a bright day over rolling hills, a path winding up to a windmill -------------------------------------------
def switch():
    c = Canvas()
    c.gradient(0, 200, [(0, hexc("#2a6fdb")), (0.55, hexc("#5aa8f0")), (1, hexc("#bfe6ff"))])
    c.disc(118, 92, 11, hexc("#fff6c8"))
    c.disc(118, 92, 8, hexc("#ffffff"))
    c.tint(80, 50, W, 140, hexc("#ffffff"), 0.35, lambda x, y: max(0, 1 - math.hypot(x - 118, y - 92) / 40))
    rnd = random.Random(21)
    for cx, cy, n in ((30, 70, 6), (96, 130, 5), (20, 150, 4), (70, 40, 4), (140, 160, 4)):   # clouds
        for i in range(n):
            x, y, r = cx + rnd.randrange(-10, 11), cy + rnd.randrange(-2, 3), rnd.randrange(4, 8)
            c.disc(x, y + 1, r, hexc("#cfe6fa"))
            c.disc(x, y, r, hexc("#ffffff"))
    # far blue hills, then three green ridges, lighter at their crests
    for x in range(W):
        h = 22 + 8 * math.sin(x / 11 + 1) + 4 * math.sin(x / 5)
        c.rect(x, int(200 - h), x + 1, 200, hexc("#7fa8d8"))
    ridges = ((196, 14, 17, 0.0, "#5fbf5a", "#8ee070"), (212, 12, 13, 2.0, "#3fa24e", "#6fd060"),
              (230, 10, 9, 4.0, "#2a8240", "#4fb052"))
    for base, amp, per, ph, col, hi in ridges:
        for x in range(W):
            top = int(base - amp * (0.6 + 0.4 * math.sin(x / per + ph)))
            c.rect(x, top, x + 1, H, hexc(col))
            c.put(x, top, hexc(hi))
            if (x * 7 + base) % 11 == 0:   # tufts of grass
                c.put(x, top + 3, hexc(hi))
    # the path, winding from the front up the middle ridge
    for y in range(206, H):
        t = (y - 206) / (H - 206)
        cx = 76 + 18 * math.sin(t * 5.5)
        half = 2 + t * 16
        c.rect(int(cx - half), y, int(cx + half) + 1, y + 1, hexc("#e8d49a"))
        c.put(int(cx - half), y, hexc("#c8b070")); c.put(int(cx + half), y, hexc("#c8b070"))
    # the windmill on the ridge
    c.poly([(98, 196), (102, 168), (110, 168), (114, 196)], hexc("#f2ece4"))
    c.poly([(108, 168), (110, 168), (114, 196), (111, 196)], hexc("#d0c8bc"))
    c.poly([(99, 168), (106, 160), (113, 168)], hexc("#d8344a"))
    c.rect(104, 186, 108, 196, hexc("#7a4a2a"))
    for a in (0.35, 0.35 + math.pi / 2, 0.35 + math.pi, 0.35 + 3 * math.pi / 2):   # its sails
        ex, ey = 106 + math.cos(a) * 17, 166 + math.sin(a) * 17
        c.line(106, 166, ex, ey, hexc("#7a4a2a"), 1)
        px, py = -math.sin(a) * 3, math.cos(a) * 3
        c.poly([(106 + math.cos(a) * 5, 166 + math.sin(a) * 5), (ex, ey), (ex + px, ey + py),
                (106 + math.cos(a) * 5 + px, 166 + math.sin(a) * 5 + py)], hexc("#fff6e8"))
    c.disc(106, 166, 1.5, hexc("#3a2a20"))
    # trees on the near ridges
    for tx, ty in ((34, 204), (42, 208), (126, 222), (20, 226)):
        c.rect(tx, ty, tx + 2, ty + 6, hexc("#5a3a2a"))
        c.disc(tx + 1, ty - 3, 5, hexc("#2a7a3c")); c.disc(tx, ty - 5, 3.5, hexc("#4fb052"))
    # flowers in the front grass
    for _ in range(60):
        x, y = rnd.randrange(W), rnd.randrange(236, H)
        if c.get(x, y) not in (hexc("#e8d49a"), hexc("#c8b070")):
            c.put(x, y, rnd.choice([hexc("#ffffff"), hexc("#ffd84a"), hexc("#ff6a8a")]))
    return c


def save(canvas, alpha, path):
    big = canvas.im.resize((W * SCALE, H * SCALE), Image.NEAREST).crop((1, 0, 455, 1080))
    out = big.convert("RGBA")
    out.putalpha(alpha)
    out.save(path, optimize=True)


def wordmark(text, path):
    """text in Nunito Black as paths, white, in a viewBox like the theme's logos (wide, its height the letters')."""
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.ttLib import TTFont
    font = TTFont(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "../../../../asgard-home/src/qml/fonts/Nunito-Black.ttf"))
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    cap = font["OS/2"].sCapHeight
    pen, x = SVGPathPen(glyphs), 0
    for ch in text:
        g = cmap[ord(ch)]
        if ch != " ":
            glyphs[g].draw(TransformPen(pen, (1, 0, 0, -1, x, cap)))
        x += glyphs[g].width - 20
    width = x + 20
    # A tile fits its logo into a wide box: a short word fills it by its height. The same room above every word makes
    # their letters stand the same height (a long one, SWITCH 2, fills it by its width and stands a little lower).
    top = cap * 0.7
    with open(path, "w") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n'
                f'<svg version="1.1" viewBox="-10 {-top:.0f} {width + 20} {cap + top + 10:.0f}" xmlns="http://www.w3.org/2000/svg">\n'
                f'  <path d="{pen.getCommands()}" style="fill: rgb(255, 255, 255);"/>\n</svg>\n')


def main():
    systems = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "../art")
    alpha = Image.open(os.path.join(systems, "artwork-default/ports.png")).split()[3]
    os.makedirs(os.path.join(out, "artwork-default"), exist_ok=True)
    os.makedirs(os.path.join(out, "logos"), exist_ok=True)
    for name, draw in (("ports", ports), ("pc", pc), ("tools", tools), ("switch", switch), ("switch2", switch2)):
        save(draw(), alpha, os.path.join(out, "artwork-default", name + ".png"))
    for name, text in (("pc", "PC"), ("switch", "SWITCH"), ("switch2", "SWITCH 2")):
        wordmark(text, os.path.join(out, "logos", name + ".svg"))


if __name__ == "__main__":
    main()
