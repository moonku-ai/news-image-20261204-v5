#!/usr/bin/env python3
"""news-image-20261204 v5 "Ink Ledger" - Friday 4 December 2026 front page.

Pure Python stdlib. Draws a 1024x1024 newspaper front page with a
hand-written single-stroke vector font, supersampled 2x (2048 canvas
downsampled to 1024) and a hand-rolled PNG encoder. Deterministic:
no time, no randomness, no network, no files read.
"""
import os
import struct
import sys
import zlib

SS = 2            # supersample factor
W, H = 1024, 1024

# ---------------------------------------------------------------- palette
INK = (23, 21, 18)        # masthead, near-black
PAPER = (251, 246, 233)   # warm cream paper
PAPER2 = (244, 237, 218)  # slightly deeper cream for strips
CHAR = (27, 23, 18)       # body ink
AMBER = (233, 163, 25)    # accent
BRICK = (179, 55, 43)     # badges / date-check
TEAL = (31, 111, 92)      # confirmed chips
GREY = (110, 104, 90)     # muted text
RULE = (214, 203, 178)    # hairlines on paper
WHITE = (255, 255, 255)
CREAMTXT = (247, 240, 224)
SKY = (196, 214, 226)
SEA = (38, 84, 110)


# ---------------------------------------------------------------- canvas
class Img:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, int(x)), max(0, int(y))
        x1, y1 = min(self.w, int(x + w)), min(self.h, int(y + h))
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def disc(self, cx, cy, r, c):
        r = int(r)
        for yy in range(int(cy) - r, int(cy) + r + 1):
            for xx in range(int(cx) - r, int(cx) + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def line(self, x0, y0, x1, y1, w, c):
        dx, dy = x1 - x0, y1 - y0
        n = int(max(abs(dx), abs(dy)) * 1.2) + 1
        r = max(1.0, w / 2.0)
        for k in range(n + 1):
            t = k / n
            self.disc(x0 + dx * t, y0 + dy * t, r, c)

    def poly(self, pts, c):
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys))
        for yy in range(y0, y1 + 1):
            xs = []
            n = len(pts)
            for k in range(n):
                ax, ay = pts[k]
                bx, by = pts[(k + 1) % n]
                if (ay <= yy < by) or (by <= yy < ay):
                    t = (yy - ay) / (by - ay)
                    xs.append(ax + t * (bx - ax))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                for xx in range(int(xs[j]), int(xs[j + 1]) + 1):
                    self.set(xx, yy, c)

    def circle(self, cx, cy, r, c):
        self.disc(cx, cy, r, c)


def downsample(src):
    out = Img(W, H)
    for yy in range(H):
        for xx in range(W):
            r = g = b = 0
            for dy in range(SS):
                for dx in range(SS):
                    i = ((yy * SS + dy) * src.w + (xx * SS + dx)) * 3
                    r += src.px[i]
                    g += src.px[i + 1]
                    b += src.px[i + 2]
            i = (yy * W + xx) * 3
            out.px[i] = r // 4
            out.px[i + 1] = g // 4
            out.px[i + 2] = b // 4
    return out


def png_bytes(img):
    raw = bytearray()
    for yy in range(img.h):
        raw.append(0)
        raw += img.px[yy * img.w * 3:(yy + 1) * img.w * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        c = struct.pack(">I", len(data)) + typ + data
        return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", img.w, img.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


# ---------------------------------------------------------------- font
# Single-stroke sans, hand-drawn on a 7-wide x 10-tall grid.
# Each glyph: list of polylines; each point (x, y), y=0 top, y=8 baseline.
EN = chr(0x2013)   # en dash
EM = chr(0x2014)   # em dash
EURO = chr(0x20AC)
DEG = chr(0xB0)
MID = chr(0xB7)    # middle dot
BUL = chr(0x2022)  # bullet
RSQ = chr(0x2019)  # right single quote
FONT = {}


def _f(ch, strokes):
    FONT[ch] = strokes


# --- uppercase
_f("A", [[(0.5, 8), (3.5, 0.5), (6.5, 8)], [(1.8, 5.2), (5.2, 5.2)]])
_f("B", [[(0.8, 0.5), (0.8, 8)], [(0.8, 0.5), (4.8, 0.5), (6, 2), (5, 4)],
       [(0.8, 4), (5.2, 4), (6.2, 6), (4.8, 8), (0.8, 8)]])
_f("C", [[(6, 1.8), (4.5, 0.5), (2, 0.5), (0.8, 2), (0.8, 6), (2, 7.8),
          (4.5, 7.8), (6, 6.4)]])
_f("D", [[(0.8, 0.5), (0.8, 8)], [(0.8, 0.5), (4.5, 0.5), (6.2, 2.5),
          (6.2, 6), (4.5, 8), (0.8, 8)]])
_f("E", [[(0.8, 0.5), (0.8, 8), (6, 8)], [(0.8, 0.5), (5.6, 0.5)],
       [(0.8, 4.2), (5, 4.2)]])
_f("F", [[(0.8, 0.5), (0.8, 8)], [(0.8, 0.5), (6, 0.5)], [(0.8, 4.2), (5, 4.2)]])
_f("G", [[(6, 1.8), (4.5, 0.5), (2, 0.5), (0.8, 2), (0.8, 6), (2, 7.8),
          (4.5, 7.8), (6, 6.4), (6, 4.5), (4, 4.5)]])
_f("H", [[(0.8, 0.5), (0.8, 8)], [(6.2, 0.5), (6.2, 8)], [(0.8, 4.2), (6.2, 4.2)]])
_f("I", [[(3.5, 0.5), (3.5, 8)], [(1.5, 0.5), (5.5, 0.5)], [(1.5, 8), (5.5, 8)]])
_f("J", [[(5.8, 0.5), (5.8, 6), (4.2, 7.8), (2, 7.8), (0.8, 6)],
       [(2.2, 0.5), (5.8, 0.5)]])
_f("K", [[(0.8, 0.5), (0.8, 8)], [(6, 0.5), (0.8, 4.4)], [(2.6, 3.2), (6.2, 8)]])
_f("L", [[(0.8, 0.5), (0.8, 8), (6, 8)]])
_f("M", [[(0.8, 8), (0.8, 0.5), (3.5, 5), (6.2, 0.5), (6.2, 8)]])
_f("N", [[(0.8, 8), (0.8, 0.5), (6.2, 8), (6.2, 0.5)]])
_f("O", [[(2, 0.5), (4.8, 0.5), (6.2, 2.2), (6.2, 6), (4.8, 7.8), (2, 7.8),
          (0.8, 6), (0.8, 2.2), (2, 0.5)]])
_f("P", [[(0.8, 8), (0.8, 0.5), (4.8, 0.5), (6, 2), (5, 4.2), (0.8, 4.2)]])
_f("Q", [[(2, 0.5), (4.8, 0.5), (6.2, 2.2), (6.2, 6), (4.8, 7.8), (2, 7.8),
          (0.8, 6), (0.8, 2.2), (2, 0.5)], [(4.5, 5.8), (6.8, 8.2)]])
_f("R", [[(0.8, 8), (0.8, 0.5), (4.8, 0.5), (6, 2), (5, 4.2), (0.8, 4.2)],
       [(3.4, 4.2), (6.4, 8)]])
_f("S", [[(6, 1.6), (4.5, 0.5), (2.2, 0.5), (0.9, 1.8), (0.9, 3.2),
          (2, 4.2), (5, 4.2), (6.2, 5.4), (6.2, 6.6), (4.8, 7.8),
          (2.2, 7.8), (0.9, 6.6)]])
_f("T", [[(3.5, 0.5), (3.5, 8)], [(0.6, 0.5), (6.4, 0.5)]])
_f("U", [[(0.8, 0.5), (0.8, 6), (2, 7.8), (5, 7.8), (6.2, 6), (6.2, 0.5)]])
_f("V", [[(0.8, 0.5), (3.5, 8), (6.2, 0.5)]])
_f("W", [[(0.8, 0.5), (1.8, 8), (3.5, 3), (5.2, 8), (6.2, 0.5)]])
_f("X", [[(0.8, 0.5), (6.2, 8)], [(6.2, 0.5), (0.8, 8)]])
_f("Y", [[(0.8, 0.5), (3.5, 4.2), (6.2, 0.5)], [(3.5, 4.2), (3.5, 8)]])
_f("Z", [[(0.8, 0.5), (6.2, 0.5), (0.8, 8), (6.2, 8)]])
# --- lowercase (x-height top y=3, baseline y=8, descenders to y=10)
_f("a", [[(0.9, 6.6), (2, 7.8), (4.6, 7.8), (5.8, 6.6), (5.8, 4.6),
          (4.6, 3.4), (2, 3.4), (0.9, 4.6), (0.9, 6.6)], [(5.8, 3.2), (5.8, 8)]])
_f("b", [[(0.9, 0.5), (0.9, 8)],
       [(0.9, 5.6), (3.4, 3.4), (5.4, 4.4), (5.4, 6.4), (3.6, 7.8), (0.9, 7.2)]])
_f("c", [[(5.6, 4), (4.4, 3.2), (2.2, 3.2), (1, 4.6), (1, 6.4), (2.2, 7.8),
          (4.4, 7.8), (5.6, 6.8)]])
_f("d", [[(5.8, 0.5), (5.8, 8)],
       [(5.8, 5.6), (3.4, 3.4), (1.4, 4.4), (1.4, 6.4), (3.4, 7.8), (5.8, 7.2)]])
_f("e", [[(5.6, 5.4), (4.4, 3.4), (2.2, 3.4), (1, 4.8), (1, 6.2), (2.2, 7.8),
          (4.4, 7.8), (5.6, 6.6)], [(1, 5.4), (5.6, 5.4)]])
_f("f", [[(4.8, 2.2), (3.4, 0.8), (2, 1.4), (2, 8)], [(0.8, 3.8), (4.4, 3.8)]])
_f("g", [[(2, 3.4), (4.6, 3.4), (5.8, 4.6), (5.8, 6.6), (4.6, 7.8),
          (2, 7.8), (0.9, 6.6), (0.9, 4.6), (2, 3.4)],
       [(5.8, 6.6), (5.8, 9.4), (3.8, 10.2), (1.6, 9.6)]])
_f("h", [[(0.9, 0.5), (0.9, 8)],
       [(0.9, 5.4), (2.6, 3.4), (4.6, 3.4), (5.8, 4.8), (5.8, 8)]])
_f("i", [[(3.5, 3.4), (3.5, 8)], [(3.5, 0.9), (3.5, 1.9)]])
_f("j", [[(5, 3.4), (5, 8.8), (3.6, 10), (1.8, 9.4)], [(5, 0.9), (5, 1.9)]])
_f("k", [[(0.9, 0.5), (0.9, 8)], [(5.8, 3.4), (0.9, 5.8)], [(2.8, 4.6), (5.8, 8)]])
_f("l", [[(3.5, 0.5), (3.5, 8)]])
_f("m", [[(0.9, 8), (0.9, 3.6), (2.2, 3.4), (3.2, 4.6), (3.2, 8)],
       [(3.2, 3.6), (4.6, 3.4), (5.8, 4.6), (5.8, 8)]])
_f("n", [[(0.9, 8), (0.9, 3.4), (2.6, 3.4), (4.6, 3.4), (5.8, 4.8), (5.8, 8)]])
_f("o", [[(2, 3.4), (4.6, 3.4), (5.8, 4.8), (5.8, 6.4), (4.6, 7.8),
          (2, 7.8), (0.9, 6.4), (0.9, 4.8), (2, 3.4)]])
_f("p", [[(0.9, 3.4), (0.9, 10)],
       [(0.9, 5.6), (3, 3.4), (5, 4.4), (5, 6.4), (3, 7.8), (0.9, 7.2)]])
_f("q", [[(5.8, 3.4), (5.8, 10)],
       [(5.8, 5.6), (3.8, 3.4), (1.8, 4.4), (1.8, 6.4), (3.8, 7.8), (5.8, 7.2)]])
_f("r", [[(0.9, 8), (0.9, 3.4)], [(0.9, 5.2), (2.6, 3.4), (4.4, 3.4), (5.4, 4.2)]])
_f("s", [[(5.6, 4.4), (4.2, 3.4), (2.4, 3.4), (1, 4.6), (1, 5.4), (2.2, 6.2),
          (4.6, 6.2), (5.8, 7), (5.8, 7.4), (4.4, 7.8), (2.4, 7.8), (1, 7)]])
_f("t", [[(3.2, 1.2), (3.2, 8)], [(1, 3.8), (5.4, 3.8)], [(3.2, 8), (4.4, 7.6)]])
_f("u", [[(0.9, 3.4), (0.9, 6.4), (2, 7.8), (4.4, 7.8), (5.8, 6.4), (5.8, 3.4)]])
_f("v", [[(0.9, 3.4), (3.5, 8), (6.1, 3.4)]])
_f("w", [[(0.9, 3.4), (1.9, 8), (3.5, 4.6), (5.1, 8), (6.1, 3.4)]])
_f("x", [[(0.9, 3.4), (6.1, 8)], [(6.1, 3.4), (0.9, 8)]])
_f("y", [[(0.9, 3.4), (3.5, 7.6), (6.1, 3.4)], [(3.5, 7.6), (3.5, 9.8), (2, 10.2)]])
_f("z", [[(0.9, 3.4), (6.1, 3.4), (0.9, 8), (6.1, 8)]])
# --- digits
_f("0", [[(2, 0.5), (4.8, 0.5), (6.2, 2.2), (6.2, 6), (4.8, 7.8), (2, 7.8),
          (0.8, 6), (0.8, 2.2), (2, 0.5)], [(2.2, 5.8), (4.6, 2.4)]])
_f("1", [[(3.8, 0.5), (3.8, 8)], [(1.8, 2.2), (3.8, 0.5)], [(1.8, 8), (5.6, 8)]])
_f("2", [[(0.9, 2), (2, 0.5), (4.6, 0.5), (6, 1.8), (6, 3.4), (4, 5),
          (0.9, 8), (6.1, 8)]])
_f("3", [[(0.9, 1.8), (2, 0.5), (4.6, 0.5), (6, 1.8), (6, 3.4), (4.8, 4.2),
          (6.2, 5.2), (6.2, 6.6), (4.8, 7.8), (2, 7.8), (0.9, 6.6)]])
_f("4", [[(0.9, 5.8), (5.2, 0.5)], [(4.6, 0.5), (4.6, 8)], [(1.4, 5.8), (6, 5.8)]])
_f("5", [[(6, 0.5), (0.9, 0.5), (0.9, 3.8), (4.6, 3.8), (6, 5), (6, 6.4),
          (4.6, 7.8), (2, 7.8), (0.9, 6.6)]])
_f("6", [[(5.8, 1.4), (4.4, 0.5), (2, 0.5), (0.9, 2), (0.9, 6), (2, 7.8),
          (4.4, 7.8), (5.8, 6.4), (5.8, 5), (4.4, 3.8), (2.2, 3.8), (0.9, 5)]])
_f("7", [[(0.9, 0.5), (6.1, 0.5), (3.2, 8)]])
_f("8", [[(2, 0.5), (4.8, 0.5), (6.1, 1.8), (6.1, 3.2), (5, 4.2), (2, 4.2),
          (1, 3.2), (1, 1.8), (2, 0.5)],
       [(2, 4.2), (5, 4.2), (6.1, 5.4), (6.1, 6.6), (4.8, 7.8), (2, 7.8),
        (1, 6.6), (1, 5.4), (2, 4.2)]])
_f("9", [[(0.9, 7), (2.2, 7.8), (4.6, 7.8), (5.8, 6.4), (5.8, 2), (4.6, 0.5),
          (2, 0.5), (0.9, 1.8), (0.9, 3.4), (2.2, 4.6), (4.6, 4.6), (5.8, 3.4)]])
# --- punctuation
_f(".", [[(3.5, 7.4), (3.5, 8)]])
_f(",", [[(3.5, 7.4), (3.5, 8)], [(3.5, 8), (2.4, 9.6)]])
_f(":", [[(3.5, 3.4), (3.5, 4.2)], [(3.5, 7), (3.5, 7.8)]])
_f(";", [[(3.5, 3.4), (3.5, 4.2)], [(3.5, 7), (3.5, 7.8), (2.4, 9.6)]])
_f("'", [[(3.8, 0.5), (3, 2.2)]])
_f('"', [[(2, 0.5), (1.4, 2.2)], [(5, 0.5), (4.4, 2.2)]])
_f("!", [[(3.5, 0.5), (3.5, 5.6)], [(3.5, 7), (3.5, 7.8)]])
_f("?", [[(1.2, 2), (2, 0.7), (4.6, 0.7), (5.8, 1.8), (5.8, 3), (4.6, 4.2),
          (3.5, 4.2)], [(3.5, 7), (3.5, 7.8)]])
_f("-", [[(1, 4.6), (6, 4.6)]])
_f(EN, [[(0.8, 4.6), (6.2, 4.6)]])
_f(EM, [[(0.5, 4.6), (6.5, 4.6)]])
_f("(", [[(5, 0.5), (3, 2), (3, 6.4), (5, 8)]])
_f(")", [[(2, 0.5), (4, 2), (4, 6.4), (2, 8)]])
_f("/", [[(5.8, 0.5), (1.2, 8)]])
_f("%", [[(1, 0.8), (2.6, 0.8), (2.6, 2.4), (1, 2.4), (1, 0.8)],
       [(4.4, 6), (6, 6), (6, 7.6), (4.4, 7.6), (4.4, 6)],
       [(5.8, 0.8), (1.2, 7.8)]])
_f("$", [[(3.5, 0.2), (3.5, 8.4)],
       [(5.8, 1.6), (4.4, 0.6), (2.2, 0.6), (1, 1.8), (1, 3), (2, 4),
        (5, 4), (6.1, 5.2), (6.1, 6.4), (4.8, 7.6), (2.2, 7.6), (1, 6.6)]])
_f(EURO, [[(6, 1.8), (4.4, 0.6), (2, 0.6), (0.9, 2), (0.9, 6.2),
           (2, 7.6), (4.4, 7.6), (6, 6.4)], [(0.5, 3.4), (4.4, 3.4)],
         [(0.5, 5.2), (4.4, 5.2)]])
_f(DEG, [[(2.2, 0.8), (4.8, 0.8), (4.8, 3.2), (2.2, 3.2), (2.2, 0.8)]])
_f(MID, [[(3.5, 4.2), (3.5, 5)]])
_f(BUL, [])
_f("+", [[(3.5, 1), (3.5, 7.6)], [(0.8, 4.2), (6.2, 4.2)]])
_f("=", [[(1, 3), (6, 3)], [(1, 5.6), (6, 5.6)]])
_f("&", [[(5.6, 1.6), (4.4, 0.6), (2.2, 0.6), (1, 1.8), (1, 3.2), (2, 4.4),
          (4.4, 4.4), (5.8, 5.6), (5.8, 6.8), (4.4, 7.8), (2, 7.8), (1, 6.6)],
       [(2, 4.4), (6, 8)]])
_f("#", [[(2.4, 0.5), (1.8, 8)], [(4.6, 0.5), (4, 8)], [(0.6, 3), (6.4, 3)],
       [(0.6, 5.6), (6.4, 5.6)]])
_f("*", [[(3.5, 0.8), (3.5, 7.6)], [(1, 2.4), (6, 6)], [(6, 2.4), (1, 6)]])
_f("~", [[(0.9, 5), (2.2, 3.6), (3.5, 5), (4.8, 3.6), (6.1, 5)]])
_f("[", [[(5.8, 0.5), (1, 0.5), (1, 8), (5.8, 8)]])
_f("]", [[(1.2, 0.5), (6, 0.5), (6, 8), (1.2, 8)]])
_f("_", [[(0.6, 8.4), (6.4, 8.4)]])
_f("|", [[(3.5, 0.5), (3.5, 8)]])
_f("<", [[(5.6, 0.5), (1, 4.2), (5.6, 8)]])
_f(">", [[(1.4, 0.5), (6, 4.2), (1.4, 8)]])
_f(" ", [])
_f(RSQ, [[(3.8, 0.5), (3, 2.2)]])

CHAR_W = 7.0   # advance width in font units


def text_w(s, size, track=0.0):
    """Width in final px of string s at font size (cap height in final px)."""
    u = size / 8.0
    return len(s) * (CHAR_W + track) * u - (track * u if s else 0)


def draw_text(img, x, y, s, size, color, weight=1.0, track=0.0, align="l"):
    """Draw string s at (x, y) = top-left of cap height; size = cap height
    in final px. Coordinates are final-px; internally scaled by SS."""
    if align != "l":
        w = text_w(s, size, track)
        if align == "c":
            x -= w / 2.0
        elif align == "r":
            x -= w
    u = size / 8.0 * SS
    # stroke width in SS px: readable at small sizes, heavy for display type
    if weight >= 2.8:
        sw = max(2.2, 1.6 * u)
    elif weight >= 1.8:
        sw = max(2.2, 1.0 * u)
    else:
        sw = max(1.6, 0.85 * u)
    cx = x * SS
    cy = y * SS
    adv = (CHAR_W + track) * u
    for ch in s:
        if ch == BUL:
            img.disc(cx + 3.5 * u, cy + 4.6 * u, 1.4 * u, color)
        else:
            for stroke in FONT.get(ch, []):
                for k in range(len(stroke) - 1):
                    ax, ay = stroke[k]
                    bx, by = stroke[k + 1]
                    img.line(cx + ax * u, cy + ay * u,
                             cx + bx * u, cy + by * u, sw, color)
        cx += adv


def wrap(s, maxw, size, track=0.0, weight=1.0):
    """Greedy word wrap; returns list of lines fitting maxw final px."""
    words = s.split(" ")
    lines, cur = [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if text_w(trial, size, track) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def fit_size(s, maxw, start, track=0.0):
    """Largest cap-height size <= start whose width fits maxw."""
    size = start
    while size > 4 and text_w(s, size, track) > maxw:
        size -= 0.5
    return size


# ---------------------------------------------------------------- art helpers
# All art functions take final-px coordinates and scale by SS internally.
def R(img, x, y, w, h, c):
    img.rect(x * SS, y * SS, w * SS, h * SS, c)


def Ln(img, x0, y0, x1, y1, w, c):
    img.line(x0 * SS, y0 * SS, x1 * SS, y1 * SS, w * SS, c)


def Dc(img, cx, cy, r, c):
    img.disc(cx * SS, cy * SS, r * SS, c)


def Pg(img, pts, c):
    img.poly([(x * SS, y * SS) for x, y in pts], c)


def sun(img, cx, cy, r, c):
    Dc(img, cx, cy, r, c)
    for k in range(8):
        import math as _m
        a = k * _m.pi / 4
        Ln(img, cx + (r + 2) * _m.cos(a), cy + (r + 2) * _m.sin(a),
           cx + (r + 7) * _m.cos(a), cy + (r + 7) * _m.sin(a), 2, c)


def building(img, x, y, w, h, c, win, lit):
    R(img, x, y, w, h, c)
    wx, wy = x + 4, y + 5
    while wy + 4 < y + h - 2:
        wx = x + 4
        while wx + 4 < x + w - 2:
            R(img, wx, wy, 4, 4, lit if (wx * 7 + wy * 3) % 5 else win)
            wx += 7
        wy += 7


def art_kyiv(img, x, y, w, h):
    # dusk sky, damaged block, flag at half-mast, candles
    R(img, x, y, w, h, (44, 52, 66))
    R(img, x, y + h * 0.62, w, h * 0.38, (30, 34, 46))
    Dc(img, x + w * 0.82, y + h * 0.22, 9, (232, 190, 90))
    building(img, x + w * 0.08, y + h * 0.30, w * 0.30, h * 0.34, (70, 74, 92),
             (60, 62, 78), (240, 200, 90))
    building(img, x + w * 0.44, y + h * 0.22, w * 0.26, h * 0.42, (52, 56, 72),
             (44, 47, 62), (240, 200, 90))
    Pg(img, [(x + w * 0.44, y + h * 0.22), (x + w * 0.57, y + h * 0.10),
             (x + w * 0.70, y + h * 0.22)], (40, 44, 58))
    # flag at half-mast
    Ln(img, x + w * 0.80, y + h * 0.18, x + w * 0.80, y + h * 0.64, 2, (220, 220, 210))
    R(img, x + w * 0.80, y + h * 0.24, 16, 5, (70, 110, 190))
    R(img, x + w * 0.80, y + h * 0.29, 16, 5, (240, 200, 90))
    # candles
    for k in range(3):
        cx = x + w * (0.16 + k * 0.06)
        R(img, cx, y + h * 0.78, 3, 9, (240, 235, 220))
        Dc(img, cx + 1.5, y + h * 0.74, 2, (250, 180, 60))


def art_kim(img, x, y, w, h):
    # dawn sky, mountains, green train crossing
    R(img, x, y, w, h, (246, 176, 96))
    R(img, x, y + h * 0.45, w, h * 0.55, (226, 140, 70))
    Dc(img, x + w * 0.78, y + h * 0.24, 11, (255, 236, 180))
    Pg(img, [(x, y + h * 0.62), (x + w * 0.22, y + h * 0.30),
             (x + w * 0.44, y + h * 0.62)], (52, 96, 66))
    Pg(img, [(x + w * 0.30, y + h * 0.62), (x + w * 0.55, y + h * 0.26),
             (x + w * 0.80, y + h * 0.62)], (38, 78, 54))
    Pg(img, [(x + w * 0.62, y + h * 0.62), (x + w * 0.85, y + h * 0.34),
             (x + w, y + h * 0.62)], (52, 96, 66))
    # train
    R(img, x + w * 0.06, y + h * 0.64, w * 0.88, h * 0.18, (30, 74, 52))
    R(img, x + w * 0.06, y + h * 0.64, w * 0.88, 3, (20, 56, 40))
    for k in range(7):
        R(img, x + w * (0.10 + k * 0.115), y + h * 0.685, w * 0.07, h * 0.09,
          (250, 220, 120))
    Ln(img, x, y + h * 0.86, x + w, y + h * 0.86, 2, (60, 52, 44))


def art_hormuz(img, x, y, w, h):
    # sea, tanker, mine, smoke
    R(img, x, y, w, h, (52, 96, 124))
    Dc(img, x + w * 0.80, y + h * 0.22, 10, (250, 226, 160))
    R(img, x, y + h * 0.55, w, h * 0.45, (28, 66, 96))
    for k in range(4):
        Ln(img, x + w * (0.05 + k * 0.25), y + h * (0.62 + (k % 2) * 0.10),
           x + w * (0.20 + k * 0.25), y + h * (0.62 + (k % 2) * 0.10), 2,
           (120, 170, 200))
    # tanker hull
    Pg(img, [(x + w * 0.10, y + h * 0.52), (x + w * 0.78, y + h * 0.52),
             (x + w * 0.72, y + h * 0.68), (x + w * 0.16, y + h * 0.68)],
        (24, 24, 28))
    R(img, x + w * 0.58, y + h * 0.38, w * 0.12, h * 0.14, (200, 200, 190))
    R(img, x + w * 0.60, y + h * 0.30, 4, h * 0.08, (180, 60, 40))
    # mine
    Dc(img, x + w * 0.86, y + h * 0.72, 6, (20, 20, 22))
    for k in range(6):
        import math as _m
        a = k * _m.pi / 3
        Ln(img, x + w * 0.86 + 6 * _m.cos(a), y + h * 0.72 + 6 * _m.sin(a),
           x + w * 0.86 + 11 * _m.cos(a), y + h * 0.72 + 11 * _m.sin(a), 2,
           (20, 20, 22))
    # smoke puffs
    Dc(img, x + w * 0.30, y + h * 0.30, 7, (200, 200, 196))
    Dc(img, x + w * 0.36, y + h * 0.24, 9, (210, 210, 204))


def art_jobs(img, x, y, w, h):
    # rising bars + clock
    R(img, x, y, w, h, (24, 60, 84))
    bars = [0.30, 0.45, 0.38, 0.62, 0.55, 0.80]
    for k, b in enumerate(bars):
        bx = x + w * (0.08 + k * 0.15)
        R(img, bx, y + h * (0.88 - b), w * 0.10, h * b,
          AMBER if k == len(bars) - 1 else (90, 140, 180))
    Ln(img, x + w * 0.06, y + h * 0.88, x + w * 0.94, y + h * 0.88, 2, (220, 220, 210))
    Dc(img, x + w * 0.82, y + h * 0.24, 13, (250, 246, 236))
    Dc(img, x + w * 0.82, y + h * 0.24, 10, (24, 60, 84))
    Ln(img, x + w * 0.82, y + h * 0.24, x + w * 0.82, y + h * 0.24 - 7, 2, WHITE)
    Ln(img, x + w * 0.82, y + h * 0.24, x + w * 0.82 + 6, y + h * 0.24 + 3, 2, WHITE)


def art_italy(img, x, y, w, h):
    # red train front + strike banner + rails
    R(img, x, y, w, h, (226, 214, 188))
    R(img, x, y + h * 0.66, w, h * 0.34, (120, 108, 88))
    for k in range(5):
        Ln(img, x + w * (0.05 + k * 0.2), y + h * 0.72, x + w * (0.12 + k * 0.2),
           y + h * 0.98, 2, (70, 62, 50))
    # train
    R(img, x + w * 0.22, y + h * 0.18, w * 0.56, h * 0.52, (178, 52, 40))
    R(img, x + w * 0.26, y + h * 0.24, w * 0.48, h * 0.16, (200, 226, 236))
    Dc(img, x + w * 0.34, y + h * 0.56, 5, (250, 226, 120))
    Dc(img, x + w * 0.66, y + h * 0.56, 5, (250, 226, 120))
    R(img, x + w * 0.10, y + h * 0.44, w * 0.80, h * 0.13, (250, 246, 236))
    draw_text(img, x + w * 0.50, y + h * 0.455, "STRIKE", 8, BRICK, 2.0, 0.2, "c")


def art_euro(img, x, y, w, h):
    # coins + down arrow + percent
    R(img, x, y, w, h, (28, 64, 78))
    for k in range(4):
        Dc(img, x + w * (0.22 + k * 0.16), y + h * 0.72, 11, (216, 178, 90))
        Dc(img, x + w * (0.22 + k * 0.16), y + h * 0.72, 8, (240, 205, 120))
    draw_text(img, x + w * 0.30, y + h * 0.10, "%", 34, AMBER, 2.0, 0.0, "l")
    Ln(img, x + w * 0.68, y + h * 0.14, x + w * 0.68, y + h * 0.52, 4, (230, 90, 70))
    Pg(img, [(x + w * 0.60, y + h * 0.44), (x + w * 0.76, y + h * 0.44),
             (x + w * 0.68, y + h * 0.58)], (230, 90, 70))


def art_flu(img, x, y, w, h):
    # hospital cross + beds
    R(img, x, y, w, h, (216, 228, 232))
    R(img, x + w * 0.10, y + h * 0.10, w * 0.30, h * 0.42, WHITE)
    R(img, x + w * 0.19, y + h * 0.14, w * 0.12, h * 0.34, (200, 60, 50))
    R(img, x + w * 0.13, y + h * 0.22, w * 0.24, h * 0.12, (200, 60, 50))
    for k in range(3):
        bx = x + w * (0.50 + k * 0.16)
        R(img, bx, y + h * 0.62, w * 0.13, 3, (90, 110, 130))
        R(img, bx, y + h * 0.55, w * 0.13, h * 0.10, (140, 180, 200))
        Dc(img, bx + w * 0.03, y + h * 0.52, 4, (240, 200, 150))
    Ln(img, x + w * 0.06, y + h * 0.82, x + w * 0.94, y + h * 0.82, 2, (90, 110, 130))


def art_sydney(img, x, y, w, h):
    # blazing sun + thermometer + heat waves
    R(img, x, y, w, h, (250, 176, 92))
    sun(img, x + w * 0.30, y + h * 0.34, 13, (250, 236, 190))
    for k in range(3):
        Ln(img, x + w * (0.60 + k * 0.10), y + h * 0.18,
           x + w * (0.60 + k * 0.10), y + h * 0.62, 3, (200, 90, 50))
    # thermometer
    R(img, x + w * 0.80, y + h * 0.20, 6, h * 0.50, WHITE)
    Dc(img, x + w * 0.80 + 3, y + h * 0.72, 7, (200, 60, 50))
    R(img, x + w * 0.80 + 1, y + h * 0.42, 4, h * 0.28, (200, 60, 50))
    R(img, x, y + h * 0.78, w, h * 0.22, (196, 120, 60))


def art_bolton(img, x, y, w, h):
    # courthouse columns + gavel
    R(img, x, y, w, h, (214, 206, 188))
    Pg(img, [(x + w * 0.08, y + h * 0.30), (x + w * 0.50, y + h * 0.10),
             (x + w * 0.92, y + h * 0.30)], (120, 108, 88))
    for k in range(4):
        R(img, x + w * (0.14 + k * 0.20), y + h * 0.32, w * 0.07, h * 0.42,
          (240, 236, 226))
    R(img, x + w * 0.08, y + h * 0.74, w * 0.84, h * 0.08, (120, 108, 88))
    R(img, x + w * 0.68, y + h * 0.52, w * 0.20, h * 0.08, (90, 70, 50))
    Ln(img, x + w * 0.78, y + h * 0.52, x + w * 0.86, y + h * 0.38, 3, (90, 70, 50))


def art_darfur(img, x, y, w, h):
    # aid house + drone above
    R(img, x, y, w, h, (238, 214, 170))
    Dc(img, x + w * 0.78, y + h * 0.20, 8, (250, 226, 160))
    Pg(img, [(x + w * 0.18, y + h * 0.52), (x + w * 0.42, y + h * 0.34),
             (x + w * 0.66, y + h * 0.52)], (178, 90, 60))
    R(img, x + w * 0.20, y + h * 0.52, w * 0.44, h * 0.30, (250, 244, 230))
    R(img, x + w * 0.38, y + h * 0.60, w * 0.08, h * 0.22, (120, 80, 50))
    R(img, x + w * 0.26, y + h * 0.56, w * 0.08, h * 0.08, (90, 140, 180))
    R(img, x + w * 0.50, y + h * 0.56, w * 0.08, h * 0.08, (90, 140, 180))
    # drone
    R(img, x + w * 0.14, y + h * 0.14, w * 0.22, h * 0.05, (40, 40, 44))
    Dc(img, x + w * 0.14, y + h * 0.14, 4, (40, 40, 44))
    Dc(img, x + w * 0.36, y + h * 0.14, 4, (40, 40, 44))
    Ln(img, x + w * 0.25, y + h * 0.16, x + w * 0.25, y + h * 0.24, 2, (40, 40, 44))


def art_gonzalez(img, x, y, w, h):
    # plane + tricolour bands
    R(img, x, y, w, h, (186, 214, 230))
    R(img, x, y + h * 0.62, w, h * 0.13, (252, 204, 20))
    R(img, x, y + h * 0.75, w, h * 0.12, (0, 60, 140))
    R(img, x, y + h * 0.87, w, h * 0.13, (200, 40, 40))
    # plane silhouette
    Pg(img, [(x + w * 0.14, y + h * 0.30), (x + w * 0.80, y + h * 0.30),
             (x + w * 0.88, y + h * 0.36), (x + w * 0.80, y + h * 0.42),
             (x + w * 0.14, y + h * 0.42)], (30, 34, 44))
    Pg(img, [(x + w * 0.44, y + h * 0.30), (x + w * 0.52, y + h * 0.16),
             (x + w * 0.58, y + h * 0.30)], (30, 34, 44))
    Pg(img, [(x + w * 0.20, y + h * 0.42), (x + w * 0.30, y + h * 0.56),
             (x + w * 0.36, y + h * 0.42)], (30, 34, 44))
    Dc(img, x + w * 0.16, y + h * 0.22, 3, WHITE)
    Dc(img, x + w * 0.24, y + h * 0.16, 2, WHITE)


def art_chess(img, x, y, w, h):
    # checkerboard + king + clock
    R(img, x, y, w, h, (232, 222, 200))
    s = min(w, h) * 0.115
    ox, oy = x + w * 0.06, y + h * 0.10
    for r in range(4):
        for c in range(4):
            if (r + c) % 2 == 0:
                R(img, ox + c * s, oy + r * s, s, s, (30, 30, 34))
    # king
    kx, ky = x + w * 0.74, y + h * 0.30
    R(img, kx - 8, ky - 4, 16, 8, (250, 246, 236))
    Pg(img, [(kx - 7, ky - 4), (kx, ky - 16), (kx + 7, ky - 4)], (250, 246, 236))
    Ln(img, kx, ky - 22, kx, ky - 12, 3, (250, 246, 236))
    Ln(img, kx - 4, ky - 18, kx + 4, ky - 18, 3, (250, 246, 236))
    # clock
    Dc(img, x + w * 0.78, y + h * 0.72, 10, (250, 246, 236))
    Dc(img, x + w * 0.78, y + h * 0.72, 8, (24, 24, 28))
    Ln(img, x + w * 0.78, y + h * 0.72, x + w * 0.78, y + h * 0.72 - 6, 2, WHITE)
    Ln(img, x + w * 0.78, y + h * 0.72, x + w * 0.78 + 5, y + h * 0.72 + 2, 2, WHITE)


def art_elnino(img, x, y, w, h):
    # ocean waves + hot sun + rising thermometer
    R(img, x, y, w, h, (250, 200, 110))
    Dc(img, x + w * 0.24, y + h * 0.26, 12, (250, 120, 60))
    R(img, x, y + h * 0.55, w, h * 0.45, (30, 90, 140))
    for k in range(3):
        yy = y + h * (0.62 + k * 0.12)
        for xx in range(0, int(w), 14):
            Dc(img, x + xx + 7, yy, 5, (90, 150, 200))
    R(img, x + w * 0.78, y + h * 0.18, 6, h * 0.42, WHITE)
    Dc(img, x + w * 0.78 + 3, y + h * 0.62, 7, (200, 60, 50))
    R(img, x + w * 0.78 + 1, y + h * 0.36, 4, h * 0.24, (200, 60, 50))


# ---------------------------------------------------------------- content
# (num, kicker, headline, body, sources, badge, badge_color, art_fn)
FEATURES = [
    (1, "UKRAINE · WAR",
     "Kyiv holds Day of Mourning as Zelenskyy seeks interceptors",
     "Kyiv mourns after 3 days of raids killed 13; flags at half-mast.",
     "BBC · GUARDIAN", "13+ DEAD", BRICK, art_kyiv),
    (2, "EAST ASIA · DIPLOMACY",
     "Kim Jong Un home after China state visit",
     "KCNA: Kim crossed home at dawn by train after Xi talks in Beijing.",
     "KCNA · YONHAP", "DAWN RETURN", TEAL, art_kim),
    (3, "IRAN · STRAIT OF HORMUZ",
     "Tehran claims more tankers hit sea mines in Hormuz",
     "IRGC claims a tanker hit a mine; no ship named, no proof yet.",
     "AL JAZEERA · REUTERS", "CLAIM", BRICK, art_hormuz),
]

MEDIUM = [
    (4, "USA · ECONOMY",
     "Markets await US Nov jobs report ahead of Fed",
     "Payrolls due 13:30 GMT; +92K expected.",
     "BLS", "13:30 UTC", TEAL, art_jobs),
    (5, "ITALY · LABOUR",
     "Italy strike halts rail, transit and schools",
     "Unions halt trains, flights and schools.",
     "US EMBASSY", "24-HR STRIKE", BRICK, art_italy),
    (6, "EUROPE · ECONOMY",
     "Eurozone inflation eases to 3.7% in November",
     "Eurostat flash estimate; core 2.4%.",
     "EUROSTAT", "3.7% NOV", TEAL, art_euro),
    (7, "UNITED KINGDOM · HEALTH",
     "England hits record early-Dec flu admissions",
     "3,834 patients a day; 139 in critical care.",
     "GUARDIAN", "3,834 IN BEDS", TEAL, art_flu),
    (8, "AUSTRALIA · WEATHER",
     "Extreme heatwave bakes western Sydney past 40" + DEG + "C",
     "Peak 41C; fire danger across four states.",
     "BOM", "40-41" + DEG + "C PEAK", BRICK, art_sydney),
    (9, "UNITED STATES · JUSTICE",
     "Ex-NSA chief John Bolton faces sentencing today",
     "Prosecutors seek 5 years in court.",
     "DOJ", "SENTENCING", BRICK, art_bolton),
    (10, "SUDAN · AFRICA / UN",
     "UN condemns Darfur drone strike on aid house",
     "CARE guesthouse in Nyala hit; no one hurt.",
     "UN", "AID SITE HIT", TEAL, art_darfur),
    (11, "VENEZUELA · AMERICAS",
     "Opposition leader Gonzalez returns from exile",
     "Back Thursday after 2+ years in Spain.",
     "AP", "EXILE ENDS", TEAL, art_gonzalez),
    (12, "SWITZERLAND · CHESS",
     "Gukesh trails Sindarov 3-5 entering Game 9",
     "Champion holds White in Geneva; first to 7.5.",
     "FIDE", "GAME 9 TODAY", TEAL, art_chess),
    (13, "GLOBAL · CLIMATE",
     "Strongest El Nino on record to persist into 2027",
     "WMO: Pacific +3.6C; near-100% into March.",
     "WMO", "RECORD HEAT", BRICK, art_elnino),
]

NUMBERS = [
    ("13+", "dead in Kyiv,", "mourning day"),
    ("13:30 UTC", "US Nov jobs", "report due"),
    ("3.7%", "eurozone", "inflation, Nov"),
    ("3,834", "daily flu patients,", "England"),
    ("40-41" + DEG + "C", "western Sydney", "heat peak"),
    ("5-3", "Sindarov leads", "Gukesh, G9"),
]

TIMELINE = [
    ("00:00", "Kyiv mourns"),
    ("07:00", "Shares up"),
    ("12:55", "Falcon 9 up"),
    ("13:30", "Jobs due"),
    ("14:00", "Chess G9"),
    ("14:30", "Bolton court"),
]

# also-on: (num, line1, line2) — each line <= 40 chars at size 8
ALSO_ON = [
    (14, "14 GAZA — UN chief alarmed as", "floods swamp Gaza tents (UN)"),
    (15, "15 US — Trump signs energy law;", "2-year reviews (REUTERS)"),
    (16, "16 AUSTRALIA — Monash IVF hacked;", "health, bank data stolen (ABC)"),
    (17, "17 MARKETS — WLFI token trades", "near a penny, down 97% (REUTERS)"),
    (18, "18 WEST BANK — Israel razes six", "outposts; settlers return (REUTERS)"),
    (19, "19 WASHINGTON — Rubio: Russia", "'not serious' on peace (REUTERS)"),
    (20, "20 CRYPTO — Bitcoin steadies after", "quantum-warning rout (CNBC)"),
    (21, "21 RUSSIA-US — Moscow warns US", "over journalist held by ICE (ST)"),
    (22, "22 US-CHINA — Huang: Nvidia chips", "smuggled into China (BLOOMBERG)"),
    (23, "23 S. KOREA — Seoul shares slightly", "higher on chip gains (YONHAP)"),
    (24, "24 AVIATION — South Korea fines 15", "foreign airlines (YONHAP)"),
    (25, "25 N. ZEALAND — NZ tapped to chair", "UAE talks; CPTPP pact (RNZ)"),
    (26, "26 S. ASIA — Bangladesh urges India", "to start Ganga talks (HINDU)"),
    (27, "27 MAGHREB — UNESCO backs Algeria", "relic mosaic; Morocco row (AJ)"),
    (28, "28 GLOBAL — UNEP: human progress", "stalled to new low (UNDP)"),
    (29, "29 EUROPE — EU widens checks on", "~670 shadow ships (FR DIPL)"),
    (30, "30 NIGERIA — Boko Haram attack kills", "nine travellers (REUTERS)"),
    (31, "31 INDONESIA — Flying-car eVTOL demo", "steals show at Bali forum (ANTARA)"),
    (32, "32 AUSTRALIA — Court: Woolworths ran", "illusory discounts (ABC)"),
    (33, "33 FOOTBALL — Japan faces Colombia", "in U-17 last 16 (FIFA)"),
]

DATECHECK_L1 = ("Kyiv mall " + MID + " Corum quake " + MID + " Nepal 3,915 " + MID
                + " India quota " + MID + " Huang hearing " + MID
                + " Clipper flyby " + MID + " Carney target " + MID
                + " EU Meta " + EM + " all 3 Dec")
DATECHECK_L2 = ("Villa 6-0 Fenerbahce " + EM + " 14 Oct " + MID + " Spain vote "
                + EM + " 29 Nov " + MID + " Gaza floods reported 3 Dec")
CREDIT = ("Every story above happened or was first reported on Friday "
         "4 December 2026. Scenes are editorial illustrations, not photographs.")


# ---------------------------------------------------------------- layout bits
def badge(img, x_right, y, text, color):
    """Badge chip, right edge at x_right, height 13 (feature) / 11 (medium)."""
    size = 8.5
    w = text_w(text, size, 0.2) + 12
    img.rect(int((x_right - w) * SS), int(y * SS), int(w * SS), int(13 * SS), color)
    draw_text(img, x_right - w / 2, y + 2, text, size, WHITE, 2.0, 0.2, "c")


def feature_card(img, x, y, w, h, item):
    num, kicker, headline, body, sources, btext, bcolor, art = item
    art(img, x, y, w, 84)
    # number disc on art
    Dc(img, x + 16, y + 16, 11, BRICK)
    draw_text(img, x + 16, y + 8.5, str(num), 13, WHITE, 2.0, 0.0, "c")
    draw_text(img, x + 2, y + 88, kicker, 9.5, BRICK, 2.0, 0.3)
    lines = wrap(headline, w - 4, 14, 0.0)
    yy = y + 102
    for ln in lines[:3]:
        draw_text(img, x + 2, yy, ln, 14, CHAR, 2.0)
        yy += 17
    blines = wrap(body, w - 4, 10.5)
    for ln in blines[:2]:
        draw_text(img, x + 2, yy, ln, 10.5, CHAR, 1.0)
        yy += 12.5
    draw_text(img, x + 2, y + h - 13, sources, 8.5, GREY, 1.0)
    badge(img, x + w - 2, y + h - 15, btext, bcolor)


def medium_card(img, x, y, w, h, item):
    num, kicker, headline, body, sources, btext, bcolor, art = item
    art(img, x, y, w, 52)
    Dc(img, x + 12, y + 12, 9, BRICK)
    draw_text(img, x + 12, y + 6, str(num), 10, WHITE, 2.0, 0.0, "c")
    draw_text(img, x + 2, y + 56, kicker, 8.5, BRICK, 2.0, 0.2)
    lines = wrap(headline, w - 4, 11.5, 0.0)
    yy = y + 68
    for ln in lines[:3]:
        draw_text(img, x + 2, yy, ln, 11.5, CHAR, 2.0)
        yy += 14
    blines = wrap(body, w - 4, 9)
    for ln in blines[:2]:
        draw_text(img, x + 2, yy, ln, 9, CHAR, 1.0)
        yy += 11
    draw_text(img, x + 2, y + h - 10, sources, 8, GREY, 1.0)
    badge(img, x + w - 2, y + h - 12, btext, bcolor)


def masthead(img):
    R(img, 0, 0, W, 132, INK)
    draw_text(img, 28, 12, "THE WORLD IN ONE DAY", 12, AMBER, 2.0, 0.6)
    draw_text(img, 996, 14, "33 SOURCED STORIES " + MID + " ALL 6 CONTINENTS "
              + MID + " ALL TIMES UTC", 10.5, CREAMTXT, 1.0, 0.3, "r")
    draw_text(img, 28, 30, "Friday 4 December 2026", 49, WHITE, 3.0, 0.1)
    draw_text(img, 28, 94, "Kyiv mourns " + MID + " Hormuz mine claim " + MID
              + " Kim returns " + MID + " US jobs due " + MID + " Italy strike "
              + MID + " Sydney 40" + DEG + "C+", 12, AMBER, 1.0, 0.1)
    R(img, 28, 122, 968, 3, AMBER)


def numbers_strip(img):
    R(img, 14, 136, 996, 44, PAPER2)
    # label cell
    R(img, 14, 136, 110, 44, INK)
    draw_text(img, 69, 142, "FRIDAY", 11, AMBER, 2.0, 0.4, "c")
    draw_text(img, 69, 156, "IN NUMBERS", 11, WHITE, 2.0, 0.4, "c")
    cw = (996 - 110) / 6
    for k, (num, l1, l2) in enumerate(NUMBERS):
        cx = 124 + k * cw + cw / 2
        if k:
            Ln(img, 124 + k * cw, 142, 124 + k * cw, 174, 1, RULE)
        draw_text(img, cx, 139, num, 16, INK, 2.0, 0.0, "c")
        draw_text(img, cx, 160, l1, 8, GREY, 1.0, 0.0, "c")
        draw_text(img, cx, 170, l2, 8, GREY, 1.0, 0.0, "c")


def timeline_strip(img):
    R(img, 14, 388, 996, 22, PAPER2)
    cw = 996 / 6
    for k, (t, label) in enumerate(TIMELINE):
        x = 14 + k * cw
        draw_text(img, x + 8, 394, t, 10, INK, 2.0, 0.0)
        draw_text(img, x + 8 + text_w(t, 10) + 6, 394, label, 10, CHAR, 1.0, 0.0)
        if k:
            Pg(img, [(x - 3, 396), (x + 1, 399), (x - 3, 402), (x - 7, 399)], AMBER)


# ---------------------------------------------------------------- world map
MAP_X, MAP_Y, MAP_W, MAP_H = 14, 738, 400, 196
MAP_BG = (28, 52, 68)
MAP_LAND = (110, 160, 110)


def _mx(lon):
    return MAP_X + (lon + 170) / 360.0 * MAP_W


def _my(lat):
    return MAP_Y + (78 - lat) / 136.0 * MAP_H


CONTINENTS = [
    # North America
    [(-168, 66), (-150, 70), (-135, 69), (-125, 71), (-115, 68), (-105, 68),
     (-95, 69), (-88, 68), (-82, 66), (-78, 62), (-72, 58), (-66, 55),
     (-60, 50), (-65, 45), (-70, 42), (-74, 39), (-76, 35), (-80, 32),
     (-81, 26), (-84, 30), (-89, 29), (-91, 19), (-96, 16), (-102, 18),
     (-106, 22), (-110, 24), (-114, 29), (-118, 33), (-122, 37), (-124, 42),
     (-124, 48), (-128, 52), (-135, 58), (-145, 60), (-155, 58), (-162, 58),
     (-168, 66)],
    # South America
    [(-79, 9), (-75, 11), (-70, 12), (-64, 11), (-58, 8), (-52, 5), (-50, 0),
     (-44, -3), (-38, -6), (-35, -9), (-37, -13), (-39, -18), (-41, -23),
     (-46, -26), (-50, -30), (-55, -34), (-58, -38), (-63, -41), (-66, -45),
     (-68, -50), (-69, -54), (-72, -52), (-73, -46), (-73, -38), (-71, -30),
     (-70, -22), (-72, -16), (-76, -12), (-80, -6), (-81, -1), (-80, 5),
     (-79, 9)],
    # Africa
    [(-17, 15), (-16, 21), (-13, 27), (-9, 31), (-5, 35), (-1, 36), (3, 37),
     (9, 37), (12, 34), (19, 32), (25, 32), (30, 31), (33, 28), (35, 28),
     (37, 24), (39, 20), (41, 15), (43, 12), (48, 11), (51, 12), (48, 6),
     (44, 1), (41, -3), (40, -9), (38, -15), (35, -20), (32, -26), (29, -31),
     (26, -34), (20, -35), (17, -32), (14, -27), (12, -20), (12, -12),
     (9, -1), (9, 4), (5, 6), (-2, 5), (-8, 5), (-12, 8), (-15, 11), (-17, 15)],
    # Europe
    [(-10, 36), (-9, 39), (-9, 43), (-5, 44), (-2, 44), (-1, 46), (-4, 48),
     (-1, 50), (2, 51), (4, 53), (7, 54), (8, 57), (10, 59), (12, 57),
     (18, 56), (21, 55), (23, 57), (24, 59), (27, 60), (30, 61), (30, 64),
     (27, 66), (23, 69), (19, 70), (15, 68), (12, 66), (10, 63), (6, 61),
     (5, 59), (2, 58), (-1, 57), (-4, 53), (-6, 50), (-5, 48), (-8, 44),
     (-9, 38), (-10, 36)],
    # Asia (coarse)
    [(30, 42), (35, 45), (40, 48), (45, 52), (50, 58), (55, 64), (60, 68),
     (70, 70), (80, 72), (90, 73), (100, 74), (110, 74), (120, 72), (130, 71),
     (140, 71), (150, 70), (158, 66), (162, 60), (158, 55), (150, 58),
     (142, 52), (138, 46), (132, 42), (128, 38), (124, 36), (120, 32),
     (116, 28), (112, 24), (108, 20), (105, 16), (102, 12), (100, 8),
     (98, 10), (96, 14), (94, 17), (92, 20), (89, 22), (86, 20), (83, 18),
     (80, 14), (77, 8), (75, 12), (73, 17), (71, 20), (68, 22), (65, 24),
     (62, 25), (59, 25), (56, 26), (53, 27), (50, 29), (47, 30), (44, 29),
     (41, 31), (38, 33), (36, 36), (33, 36), (30, 36), (28, 39)],
    # Australia
    [(113, -22), (114, -28), (115, -33), (118, -35), (122, -34), (126, -32),
     (129, -32), (132, -32), (135, -35), (137, -35), (140, -38), (144, -38),
     (148, -38), (150, -37), (152, -34), (153, -30), (153, -26), (151, -23),
     (149, -20), (146, -19), (143, -17), (142, -14), (142, -11), (140, -12),
     (137, -12), (135, -12), (132, -12), (130, -13), (127, -14), (124, -15),
     (121, -17), (118, -20), (114, -21), (113, -22)],
    # UK
    [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (-1, 51),
     (-3, 50), (-5, 50)],
    # Japan
    [(130, 31), (132, 33), (135, 34), (137, 35), (139, 36), (140, 38),
     (141, 40), (142, 42), (144, 44), (143, 42), (141, 39), (139, 37),
     (137, 35), (134, 34), (131, 32), (130, 31)],
    # New Zealand
    [(167, -45), (169, -43), (171, -41), (173, -39), (175, -38), (177, -38),
     (178, -38), (176, -40), (174, -41), (172, -43), (170, -44), (168, -46),
     (167, -45)],
    # Greenland
    [(-45, 60), (-42, 64), (-38, 66), (-32, 68), (-25, 70), (-20, 73),
     (-22, 76), (-30, 76), (-40, 75), (-50, 74), (-56, 72), (-58, 68),
     (-54, 64), (-50, 61), (-45, 60)],
]

# (num, lon, lat, display dlon, display dlat) — offsets keep crowded pins apart
PINS = [
    (1, 30.5, 50.4, 0, 0),
    (2, 125.8, 39.0, 0, 0),
    (3, 56.5, 26.5, 0, 0),
    (4, -77.0, 38.9, 0, 0),
    (5, 12.5, 41.9, 0, 0),
    (6, 4.4, 50.8, 8, 4),
    (7, -0.1, 51.5, -6, -5),
    (8, 151.2, -33.9, 0, 0),
    (9, -76.8, 39.0, 6, -7),
    (10, 24.9, 12.0, 0, 0),
    (11, -66.9, 10.5, 0, 0),
    (12, 6.1, 46.2, -8, 3),
    (13, -150.0, 0.0, 0, 0),
]


def draw_map(img):
    R(img, MAP_X, MAP_Y, MAP_W, MAP_H, MAP_BG)
    for cont in CONTINENTS:
        Pg(img, [(_mx(lon), _my(lat)) for lon, lat in cont], MAP_LAND)
    for num, lon, lat, dlon, dlat in PINS:
        px, py = _mx(lon), _my(lat)
        dx, dy = _mx(lon + dlon), _my(lat + dlat)
        if dlon or dlat:
            Ln(img, px, py, dx, dy, 1, AMBER)
        Dc(img, dx, dy, 7, AMBER)
        draw_text(img, dx, dy - 4.5, str(num), 8, INK, 2.0, 0.0, "c")


def bottom_section(img):
    draw_text(img, 14, 718, "WHERE IT HAPPENED", 11, INK, 2.0, 0.3)
    draw_text(img, 414, 720, "PINS 1-13", 9, GREY, 1.0, 0.2, "r")
    draw_map(img)
    draw_text(img, 426, 718, "AND ALSO " + EM + " 20 MORE SOURCED BRIEFS",
              11, INK, 2.0, 0.3)
    colw = 286
    for k, (num, l1, l2) in enumerate(ALSO_ON):
        col = k // 10
        row = k % 10
        x = 426 + col * (colw + 12)
        y = 738 + row * 20
        draw_text(img, x, y, l1, 8, CHAR, 2.0, 0.0)
        draw_text(img, x, y + 9.5, l2, 8, CHAR, 1.0, 0.0)


def footer(img):
    R(img, 14, 942, 996, 44, (122, 32, 24))
    draw_text(img, 28, 946, "DATE CHECK " + EM + " NOT 4 DECEMBER, LEFT OUT",
              10.5, AMBER, 2.0, 0.3)
    draw_text(img, 28, 960, DATECHECK_L1, 8.5, CREAMTXT, 1.0, 0.0)
    draw_text(img, 28, 971, DATECHECK_L2, 8.5, CREAMTXT, 1.0, 0.0)
    draw_text(img, 512, 996, CREDIT, 8, GREY, 1.0, 0.0, "c")


# ---------------------------------------------------------------- build
def build():
    img = Img(W * SS, H * SS)
    img.rect(0, 0, W * SS, H * SS, PAPER)
    masthead(img)
    numbers_strip(img)
    # feature row
    fx = [14, 350, 686]
    for x, item in zip(fx, FEATURES):
        feature_card(img, x, 184, 324, 200, item)
    timeline_strip(img)
    # medium grid: 5 cols x 2 rows
    for k, item in enumerate(MEDIUM):
        col, row = k % 5, k // 5
        x = 14 + col * (191 + 10)
        y = 414 + row * (146 + 4)
        medium_card(img, x, y, 191, 146, item)
    bottom_section(img)
    footer(img)
    return downsample(img)


def main():
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "")
    path = os.path.join(out, "entry.png") if out else "/output/entry.png"
    if len(sys.argv) > 1:
        path = sys.argv[1]
    img = build()
    data = png_bytes(img)
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    try:
        os.chmod(path, 0o644)
    except OSError:
        pass
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
