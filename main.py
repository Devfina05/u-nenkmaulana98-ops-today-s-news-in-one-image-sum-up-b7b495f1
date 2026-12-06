#!/usr/bin/env python3
"""Today's News in One Image -- Sunday 6 December 2026.

Writes one 1024x1024 PNG newspaper front page to /output/entry.png:
one lead story plus six smaller stories, each naming its source and
the date 6 December 2026. Pure standard library: no network, no
third-party packages, no external files. The page is drawn with a
small built-in 5x7 bitmap font and a hand-written PNG encoder, so
the program runs identically in any Python 3 sandbox.

Stories (all reported 4-6 December 2026, verified against live
reporting before the page was drawn):
  Lead  - Reuters: China fired a weapon from its Shiyan-33 satellite
          at a missile launched from Earth (first known test).
  TSMC  - Reuters/TSMC: fifth Arizona fab groundbreaking, Trump
          present; US investment raised to $365bn.
  Nvidia- SEC filing: 10-Q deadline missed 4 Dec; material
          weaknesses in controls; shares fell 8%.
  Tariff- Reuters: Trump renewed 300% tariff threat, Reagan Forum.
  Hasan - AP: Nidal Hasan executed by firing squad at Fort Hood,
          first US military execution in 65 years.
  Tunnel- CCTV: Jikeng tunnel truck fire in Fujian killed 26.
  Bitcoin- CoinDesk: fell below $42,000, lowest since Jan 2024.
"""

import math
import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 243, 234)
CARD = (255, 255, 255)
INK = (26, 26, 26)
NAVY = (20, 33, 61)
NAVY2 = (28, 48, 86)
SKY = (16, 24, 48)
RED = (176, 30, 40)
GOLD = (201, 162, 39)
GOLD_LT = (232, 197, 92)
TEAL = (31, 111, 107)
EARTH = (38, 90, 140)
EARTH_LT = (90, 140, 190)
GRAY = (110, 106, 96)
LINE = (200, 192, 175)
WHITE = (255, 255, 255)
GREEN_DK = (12, 60, 38)
GREEN = (28, 110, 66)
ORANGE = (232, 110, 20)
FLAME = (240, 160, 30)
SMOKE = (120, 124, 132)

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits ('1' ink, '0' empty). Baseline is row 5;
# row 6 holds descenders. Drawn at any integer scale.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10000", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "00000", "01111", "10001", "10001", "01111", "00001"),
    "h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "00010", "10010"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "00000", "11110", "10001", "10001", "11110", "10000"),
    "q": ("00000", "00000", "01111", "10001", "10001", "01111", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("00100", "00100", "11110", "00100", "00100", "00100", "00010"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "00000", "10001", "10001", "10001", "01111", "00001"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "*": ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "~": ("00000", "00000", "00000", "01001", "10110", "00000", "00000"),
}


def text_width(text, scale):
    """Pixel width of text at the given scale (6 units per char)."""
    if not text:
        return 0
    return len(text) * 6 * scale - scale


def wrap_text(text, scale, max_width):
    """Greedy word wrap; returns a list of lines that fit max_width."""
    words = text.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))
        self.clip = None  # optional (x0, y0, x1, y1) clip rect

    def _idx(self, x, y):
        return (y * self.w + x) * 3

    def _in_clip(self, x, y):
        if self.clip is None:
            return True
        x0, y0, x1, y1 = self.clip
        return x0 <= x < x1 and y0 <= y < y1

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h and self._in_clip(x, y):
            i = self._idx(x, y)
            self.px[i:i + 3] = bytes(color)

    def fill_rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if self.clip is not None:
            cx0, cy0, cx1, cy1 = self.clip
            x0, y0 = max(x0, cx0), max(y0, cy0)
            x1, y1 = min(x1, cx1), min(y1, cy1)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = self._idx(x0, yy)
            self.px[i:i + len(row)] = row

    def rect(self, x, y, w, h, color, t=1):
        self.fill_rect(x, y, w, t, color)
        self.fill_rect(x, y + h - t, w, t, color)
        self.fill_rect(x, y, t, h, color)
        self.fill_rect(x + w - t, y, t, h, color)

    def hline(self, x, y, length, color, t=1):
        self.fill_rect(x, y, length, t, color)

    def vline(self, x, y, length, color, t=1):
        self.fill_rect(x, y, t, length, color)

    def line(self, x0, y0, x1, y1, color, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err, x, y = dx - dy, x0, y0
        while True:
            self.fill_rect(x - t // 2, y - t // 2, t, t, color)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def dashed_line(self, x0, y0, x1, y1, color, dash=7, gap=5):
        dist = math.hypot(x1 - x0, y1 - y0)
        if dist == 0:
            return
        steps = int(dist)
        on = True
        run = 0
        for s in range(steps + 1):
            x = int(round(x0 + (x1 - x0) * s / dist))
            y = int(round(y0 + (y1 - y0) * s / dist))
            if on:
                self.set(x, y, color)
                self.set(x + 1, y, color)
            run += 1
            if on and run >= dash:
                on, run = False, 0
            elif not on and run >= gap:
                on, run = True, 0

    def filled_circle(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, color)

    def filled_triangle(self, pts, color):
        (x0, y0), (x1, y1), (x2, y2) = pts
        ymin, ymax = min(y0, y1, y2), max(y0, y1, y2)
        for y in range(ymin, ymax + 1):
            xs = []
            for (ax, ay), (bx, by) in (((x0, y0), (x1, y1)),
                                       ((x1, y1), (x2, y2)),
                                       ((x2, y2), (x0, y0))):
                if ay == by:
                    continue
                if min(ay, by) <= y < max(ay, by) or (y == ymax and y == max(ay, by)):
                    xs.append(ax + (bx - ax) * (y - ay) / (by - ay))
            if len(xs) >= 2:
                xa, xb = int(min(xs)), int(max(xs))
                self.fill_rect(xa, y, xb - xa + 1, 1, color)

    def text(self, x, y, s, scale, color):
        """Draw text at top-left (x, y). Unknown chars become '?'."""
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT["?"])
            for row, bits in enumerate(glyph):
                for col, bit in enumerate(bits):
                    if bit == "1":
                        self.fill_rect(cx + col * scale, y + row * scale,
                                       scale, scale, color)
            cx += 6 * scale
        return cx - x

    def text_center(self, cx, y, s, scale, color):
        self.text(cx - text_width(s, scale) // 2, y, s, scale, color)

    def text_right(self, x_right, y, s, scale, color):
        self.text(x_right - text_width(s, scale), y, s, scale, color)

# ------------------------------------------------------------------- scenes
def _stars(cv, x, y, w, h, seed, count):
    """Deterministic starfield inside a panel (tiny LCG, fixed seed)."""
    s = seed
    for _ in range(count):
        s = (1103515245 * s + 12345) & 0x7FFFFFFF
        sx = x + 4 + s % (w - 8)
        s = (1103515245 * s + 12345) & 0x7FFFFFFF
        sy = y + 4 + s % (h - 8)
        cv.set(sx, sy, WHITE)
        if s % 3 == 0:
            cv.set(sx + 1, sy, WHITE)


def scene_lead(cv, x, y, w, h):
    """Space scene: Earth arc, satellite, interceptor beam, rising missile."""
    cv.fill_rect(x, y, w, h, SKY)
    _stars(cv, x, y, w, h, 12345, 46)
    # Earth arc along the bottom (two-tone for atmosphere).
    cv.filled_circle(x + w // 2, y + h + 150, 235, EARTH_LT)
    cv.filled_circle(x + w // 2, y + h + 158, 235, EARTH)
    # Rising missile, lower left, with flame.
    mx, my = x + 78, y + h - 78
    cv.filled_triangle([(mx, my - 26), (mx - 7, my + 2), (mx + 7, my + 2)], WHITE)
    cv.filled_triangle([(mx, my + 2), (mx - 5, my + 16), (mx + 5, my + 16)], ORANGE)
    cv.filled_triangle([(mx, my + 6), (mx - 3, my + 14), (mx + 3, my + 14)], FLAME)
    # Satellite, upper right: body + solar panels + dish.
    sx, sy = x + w - 118, y + 42
    cv.fill_rect(sx - 52, sy + 4, 44, 12, (70, 110, 160))
    cv.fill_rect(sx + 34, sy + 4, 44, 12, (70, 110, 160))
    cv.fill_rect(sx, sy, 34, 20, GOLD)
    cv.fill_rect(sx + 6, sy + 5, 22, 10, GOLD_LT)
    cv.filled_circle(sx + 17, sy + 26, 6, (180, 190, 205))
    # Dashed interceptor beam from satellite down toward the missile.
    cv.dashed_line(sx + 8, sy + 28, mx + 4, my - 30, GOLD_LT, dash=8, gap=6)
    # Small burst where beam meets the missile path.
    cv.filled_circle(mx + 4, my - 32, 4, FLAME)
    cv.filled_circle(mx + 4, my - 32, 2, WHITE)


def scene_tsmc(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (38, 52, 80))
    # Fab buildings with lit windows.
    cv.fill_rect(x + 18, y + 14, 74, h - 14, (120, 140, 170))
    cv.fill_rect(x + 100, y + 24, 52, h - 24, (96, 116, 148))
    for wy in (20, 28, 36):
        for wx in (26, 40, 54, 68, 82):
            cv.fill_rect(x + wx, y + wy, 5, 4, GOLD_LT)
    for wy in (30, 38):
        for wx in (108, 122, 136):
            cv.fill_rect(x + wx, y + wy, 5, 4, GOLD_LT)
    # Crane.
    cv.vline(x + 172, y + 6, h - 6, (200, 205, 215), 2)
    cv.hline(x + 172, y + 8, 62, (200, 205, 215), 2)
    cv.vline(x + 228, y + 8, 12, (200, 205, 215), 1)
    cv.fill_rect(x + 224, y + 20, 9, 7, GOLD)
    # Chip, right.
    cv.fill_rect(x + 252, y + 10, 34, 28, GOLD)
    cv.fill_rect(x + 258, y + 16, 22, 16, NAVY)
    for px in (256, 268, 280):
        cv.fill_rect(x + px, y + 6, 3, 4, GOLD_LT)
        cv.fill_rect(x + px, y + 38, 3, 4, GOLD_LT)


def scene_nvidia(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, GREEN_DK)
    # Big chip, centre-left.
    cv.fill_rect(x + 108, y + 6, 58, h - 12, (16, 90, 52))
    cv.rect(x + 108, y + 6, 58, h - 12, GREEN, 2)
    cv.fill_rect(x + 124, y + 15, 26, 18, (120, 220, 150))
    for px in (116, 132, 148, 160):
        cv.fill_rect(x + px, y + 2, 4, 4, GREEN)
        cv.fill_rect(x + px, y + h - 6, 4, 4, GREEN)
    # Red down arrow, right.
    cv.fill_rect(x + 226, y + 8, 12, 22, RED)
    cv.filled_triangle([(x + 214, y + 30), (x + 244, y + 30), (x + 229, y + 44)], RED)
    # Small falling bars, left.
    for i, bh in enumerate((26, 18, 10)):
        cv.fill_rect(x + 22 + i * 20, y + h - 6 - bh, 12, bh, (90, 180, 120))


def scene_tariff(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, NAVY)
    # Three bars, the tallest red.
    for i, (bh, col) in enumerate(((16, WHITE), (26, GOLD), (38, RED))):
        cv.fill_rect(x + 24 + i * 34, y + h - 6 - bh, 22, bh, col)
    cv.text(x + 140, y + 10, "300%", 3, WHITE)
    cv.text(x + 140, y + 32, "TARIFFS", 2, GOLD_LT)


def scene_hasan(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (120, 130, 145))
    # Courthouse: pediment, columns, steps.
    cv.filled_triangle([(x + 96, y + 4), (x + 44, y + 20), (x + 148, y + 20)], CARD)
    cv.fill_rect(x + 44, y + 20, 104, 3, CARD)
    for cx in (52, 80, 108, 132):
        cv.fill_rect(x + cx, y + 23, 8, h - 30, CARD)
    cv.fill_rect(x + 36, y + h - 7, 120, 3, CARD)
    cv.fill_rect(x + 30, y + h - 4, 132, 3, (90, 98, 110))
    # Flag pole + flag, right.
    cv.vline(x + 232, y + 6, h - 10, INK, 2)
    cv.fill_rect(x + 234, y + 6, 30, 14, RED)
    cv.fill_rect(x + 234, y + 6, 30, 5, WHITE)
    cv.fill_rect(x + 234, y + 15, 30, 5, WHITE)


def scene_tunnel(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (20, 20, 26))
    # Tunnel mouth: dark arch.
    cv.fill_rect(x + 88, y + 8, 136, h - 8, (52, 54, 62))
    cv.filled_circle(x + 156, y + 14, 68, (52, 54, 62))
    cv.fill_rect(x + 88, y + 8, 136, 10, (52, 54, 62))
    # Flames inside the arch.
    cv.filled_triangle([(x + 128, y + 12), (x + 116, y + 40), (x + 140, y + 40)], ORANGE)
    cv.filled_triangle([(x + 152, y + 8), (x + 142, y + 44), (x + 164, y + 44)], FLAME)
    cv.filled_triangle([(x + 176, y + 12), (x + 166, y + 40), (x + 188, y + 40)], ORANGE)
    # Smoke dots above.
    for dx, dy, r in ((120, 4, 3), (150, 2, 4), (182, 4, 3)):
        cv.filled_circle(x + dx, y + dy, r, SMOKE)
    # Road dashes at the bottom.
    for dx in (20, 60, 240, 280):
        cv.fill_rect(x + dx, y + h - 5, 18, 2, (200, 200, 200))


def scene_bitcoin(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (24, 28, 44))
    # Gold coin with B.
    cv.filled_circle(x + 62, y + h // 2, 20, GOLD)
    cv.filled_circle(x + 62, y + h // 2, 16, GOLD_LT)
    cv.text(x + 55, y + h // 2 - 13, "B", 4, (120, 84, 10))
    # Falling red line chart.
    pts = [(x + 100, y + 8), (x + 140, y + 14), (x + 170, y + 10),
           (x + 205, y + 24), (x + 240, y + 30), (x + 275, y + 40)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        cv.line(ax, ay, bx, by, RED, 3)
    cv.filled_triangle([(x + 275, y + 40), (x + 267, y + 34), (x + 283, y + 34)], RED)


SCENES = {
    "tsmc": scene_tsmc,
    "nvidia": scene_nvidia,
    "tariff": scene_tariff,
    "hasan": scene_hasan,
    "tunnel": scene_tunnel,
    "bitcoin": scene_bitcoin,
}

CARDS = [
    dict(key="tsmc", kicker="CHIPS - USA", source="Reuters",
         head=["TSMC'S FIFTH", "ARIZONA FAB"],
         body="Broke ground on 4 Dec on its fifth Arizona fab, with "
              "Trump there. US investment now $365bn."),
    dict(key="nvidia", kicker="MARKETS", source="SEC filing",
         head=["NVIDIA MISSES", "10-Q DEADLINE"],
         body="Missed its 10-Q deadline on 4 Dec, finding material "
              "weaknesses. Shares fell 8%."),
    dict(key="tariff", kicker="TRADE", source="Reuters",
         head=["TRUMP WARNS OF", "300% TARIFFS"],
         body="Warned firms selling in the US without building "
              "factories there face tariffs of up to 300%."),
    dict(key="hasan", kicker="USA", source="AP",
         head=["HASAN EXECUTED", "AT FORT HOOD"],
         body="Executed by firing squad on 5 Dec at Fort Hood, the "
              "first US military execution in 65 years."),
    dict(key="tunnel", kicker="CHINA", source="CCTV",
         head=["26 KILLED IN", "TUNNEL BLAZE"],
         body="A truck fire in the Jikeng tunnel in Fujian killed 26 "
              "people late on 4 Dec, state media said."),
    dict(key="bitcoin", kicker="CRYPTO", source="CoinDesk",
         head=["BITCOIN BELOW", "$42,000"],
         body="Fell below $42,000 late on 4 Dec, its lowest since "
              "January 2024, as $3.9bn of bets unwound."),
]

LEAD_BODY = (
    "Reuters reported on 4 December that China tried to shoot down a "
    "missile launched from Earth with a projectile fired from its "
    "Shiyan-33 satellite. The test was in late October; it is not "
    "known if it hit its target. Admiral Paparo called it brazen "
    "on 5 December."
)

# ------------------------------------------------------------------ layout
MARGIN = 24
CONTENT_W = W - 2 * MARGIN  # 976


def draw_small_card(cv, x, y, w, h, card):
    cv.fill_rect(x, y, w, h, CARD)
    cv.rect(x, y, w, h, INK, 1)
    cv.clip = (x + 1, y + 1, x + w - 1, y + 49)
    SCENES[card["key"]](cv, x + 1, y + 1, w - 2, 48)
    cv.clip = None
    cv.text(x + 12, y + 58, card["kicker"], 2, RED)
    hy = y + 78
    for line in card["head"]:
        cv.text(x + 12, hy, line, 3, INK)
        hy += 21
    lines = wrap_text(card["body"], 2, w - 24)[:4]
    by = y + 126
    for line in lines:
        cv.text(x + 12, by, line, 2, INK)
        by += 16
    cv.text(x + 12, y + 194, "Source: " + card["source"], 2, NAVY)
    cv.text(x + 12, y + 210, "6 December 2026", 2, GRAY)


def build_page():
    cv = Canvas(W, H, PAPER)

    # Masthead.
    cv.fill_rect(MARGIN, MARGIN, CONTENT_W, 94, NAVY)
    cv.text_center(W // 2, 36, "THE SUNDAY EDITION", 6, WHITE)
    cv.fill_rect(W // 2 - 300, 86, 600, 3, GOLD)
    cv.text(MARGIN + 20, 96, "SUNDAY 6 DECEMBER 2026", 2, WHITE)
    cv.text_right(W - MARGIN - 20, 96, "WORLD NEWS IN ONE PAGE", 2, GOLD_LT)
    cv.fill_rect(MARGIN, 122, CONTENT_W, 2, RED)

    # Lead story.
    lx, ly, lw, lh = MARGIN, 132, CONTENT_W, 368
    cv.fill_rect(lx, ly, lw, lh, CARD)
    cv.rect(lx, ly, lw, lh, INK, 1)
    cv.text(lx + 20, ly + 16, "LEAD STORY - SPACE", 2, RED)
    hy = ly + 40
    for line in ("CHINA TESTS", "A SPACE WEAPON"):
        cv.text(lx + 20, hy, line, 4, INK)
        hy += 28
    sub = wrap_text("A satellite fired at a missile launched from Earth "
                    "in the first test of its kind.", 2, 556)
    sy = ly + 104
    for line in sub:
        cv.text(lx + 20, sy, line, 2, NAVY2)
        sy += 16
    body = wrap_text(LEAD_BODY, 2, 556)[:6]
    by = ly + 148
    for line in body:
        cv.text(lx + 20, by, line, 2, INK)
        by += 16
    cv.text(lx + 20, ly + 258, "Source: Reuters - 6 December 2026", 2, NAVY)
    cv.clip = (lx + 596, ly + 18, lx + 596 + 360, ly + 18 + 210)
    scene_lead(cv, lx + 596, ly + 18, 360, 210)
    cv.clip = None
    cv.fill_rect(lx + 20, ly + 308, lw - 40, 2, GOLD)
    cv.text(lx + 20, ly + 322,
            "SHIYAN-33 SATELLITE - LATE OCTOBER - FIRST KNOWN TEST",
            2, GRAY)

    # Divider.
    cv.hline(MARGIN, 516, 400, LINE, 2)
    cv.hline(W - MARGIN - 400, 516, 400, LINE, 2)
    cv.text_center(W // 2, 509, "ALSO TODAY", 2, INK)

    # Six smaller cards, 3 x 2.
    cw = (CONTENT_W - 2 * 16) // 3  # 314
    ch = 228
    for i, card in enumerate(CARDS):
        col, row = i % 3, i // 3
        x = MARGIN + col * (cw + 16)
        y = 530 + row * (ch + 16)
        draw_small_card(cv, x, y, cw, ch, card)

    return cv


# ---------------------------------------------------------------------- PNG
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path, cv):
    raw = bytearray()
    for yy in range(cv.h):
        raw.append(0)  # filter: none
        start = yy * cv.w * 3
        raw += cv.px[start:start + cv.w * 3]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out = "/output/entry.png"
    if len(sys.argv) > 1:
        out = sys.argv[1]
    cv = build_page()
    size = write_png(out, cv)
    print("wrote %s (%dx%d, %d bytes)" % (out, cv.w, cv.h, size))
    assert cv.w <= 1024 and cv.h <= 1024, "image too large"
    assert size <= 1048576, "image over 1 MiB cap"


if __name__ == "__main__":
    main()
