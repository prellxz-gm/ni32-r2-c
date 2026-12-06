#!/usr/bin/env python3
"""Build the ni32-r2-c front page: 'The Saturday Mosaic'.

Cinematic news mosaic for Saturday 5 December 2026. One bright hero scene
(Fort Hood, Texas) leads; a UTC timeline spine threads the day from 01:45 to
21:00; fourteen drawn scenes follow the hours; a solid bright world map and a
26-brief ALSO panel close the page. All 40 stories are distinct events, every
figure is sourced, and the date-check strip names what was deliberately left
out.

Drawn with Pillow at build time only. The build is fully deterministic (no
randomness, no time, no network) and fails loudly on any text overflow,
truncation, pin collision or too-dark scene, so a bad page can never be
written silently.
"""

import hashlib
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets", "entry.png")

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
NAVY = (20, 38, 74)
NAVY_DK = (13, 26, 52)
MAROON = (122, 28, 36)
CRIMSON = (178, 34, 34)
GOLD = (198, 158, 74)
GOLD_LT = (232, 205, 130)
PAPER = (250, 246, 236)
CREAM = (255, 253, 246)
INK = (28, 28, 30)
MUTED = (90, 86, 78)
LINE = (176, 164, 132)
CARD_LINE = (150, 138, 108)
BLUE_SKY = (126, 178, 214)
SKY_LT = (186, 214, 235)

FONT_DIR = "/usr/share/fonts/truetype/dejavu"


def fnt(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


F_SERIF_B = lambda s: fnt("DejaVuSerif-Bold.ttf", s)   # noqa: E731
F_B = lambda s: fnt("DejaVuSans-Bold.ttf", s)         # noqa: E731
F_R = lambda s: fnt("DejaVuSans.ttf", s)              # noqa: E731


# ---------------------------------------------------------------- helpers
def vgrad(d, box, top, bottom):
    """Vertical gradient fill inside box (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    h = max(1, y1 - y0)
    for i in range(h):
        t = i / h
        c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
        d.line([(x0, y0 + i), (x1, y0 + i)], fill=c)


def text_w(font, s):
    return font.getlength(s)


def wrap(font, s, max_w):
    """Greedy word wrap; returns list of lines (never splits a word)."""
    lines, cur = [], ""
    for word in s.split(" "):
        trial = word if not cur else cur + " " + word
        if text_w(font, trial) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit_block(d, x, y, max_w, text, size, max_lines, bold=False, color=INK,
              leading=None):
    """Draw wrapped text; shrink one step at a time until it fits.

    Raises RuntimeError if the text still does not fit at the smallest size
    instead of truncating silently.
    """
    lead = leading or int(size * 1.22)
    sz = size
    while sz >= 7:
        font = F_B(sz) if bold else F_R(sz)
        lines = wrap(font, text, max_w)
        if len(lines) <= max_lines:
            for i, ln in enumerate(lines):
                d.text((x, y + i * lead), ln, font=font, fill=color)
            return y + len(lines) * lead
        sz -= 1
    raise RuntimeError("TEXT DOES NOT FIT (%dpt min): %r" % (size, text))


def fit_one_line(d, x, y, max_w, text, size, bold=False, color=INK):
    """Draw a single line; shrink until it fits, else raise."""
    sz = size
    while sz >= 7:
        font = F_B(sz) if bold else F_R(sz)
        if text_w(font, text) <= max_w:
            d.text((x, y), text, font=font, fill=color)
            return sz
        sz -= 1
    raise RuntimeError("LINE TOO LONG (%dpt min): %r" % (size, text))


def badge(d, x, y, text, size=10):
    """Red right-aligned pill badge; x is the right edge."""
    font = F_B(size)
    tw = text_w(font, text)
    pad = 7
    w = tw + pad * 2
    h = size + 9
    d.rounded_rectangle([x - w, y, x, y + h], radius=4, fill=CRIMSON)
    d.text((x - w + pad, y + 4), text, font=font, fill=(255, 255, 255))
    return w


def num_chip(d, cx, cy, n, r=11):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(20, 20, 22),
              outline=(255, 255, 255), width=2)
    f = F_B(11 if len(str(n)) < 2 else 10)
    tw = text_w(f, str(n))
    d.text((cx - tw / 2, cy - 7), str(n), font=f, fill=(255, 255, 255))


def check_dark(img, box, name):
    """Fail if more than 40% of a scene is near-black (the C-final trap)."""
    crop = img.crop(box).convert("RGB")
    px = list(crop.getdata())
    dark = sum(1 for r, g, b in px if max(r, g, b) < 45)
    frac = dark / max(1, len(px))
    print("  dark-check %-10s %.1f%%" % (name, frac * 100))
    if frac > 0.40:
        raise RuntimeError("SCENE TOO DARK: %s %.1f%%" % (name, frac * 100))

# ---------------------------------------------------------------- scenes
# Every scene is drawn bright on purpose: light skies, lit windows, a sun or
# a flame as the focal point. No scene may be a dark field (checked by
# check_dark after the build). No faces, no explosions that did not happen.

def sc_courthouse(d, x, y, w, h):
    """Fort Hood hero: bright courthouse, columns, US flag, morning sun."""
    vgrad(d, (x, y, x + w, y + h), (140, 188, 224), (214, 230, 242))
    d.ellipse([x + w * 0.78, y + h * 0.06, x + w * 0.94, y + h * 0.32],
              fill=(255, 236, 160))
    # courthouse block
    bx0, bx1 = x + w * 0.18, x + w * 0.86
    by0, by1 = y + h * 0.34, y + h * 0.88
    d.rectangle([bx0, by0, bx1, by1], fill=(244, 240, 228))
    d.polygon([(bx0 - 6, by0), (bx1 + 6, by0),
               (x + w * 0.52, y + h * 0.14)], fill=(228, 220, 200))
    d.ellipse([x + w * 0.49, y + h * 0.19, x + w * 0.55, y + h * 0.29],
              fill=(150, 140, 110))
    for i in range(5):
        cx = bx0 + (i + 0.5) * (bx1 - bx0) / 5
        d.rectangle([cx - 7, by0 + 6, cx + 7, by1 - 14], fill=(255, 255, 255),
                    outline=(180, 172, 150))
    d.rectangle([bx0, by1 - 14, bx1, by1], fill=(200, 192, 172))
    # steps + lawn
    d.rectangle([x, y + h * 0.88, x + w, y + h], fill=(110, 168, 96))
    for i in range(3):
        d.rectangle([bx0 - 14 - i * 8, by1 + i * 5, bx1 + 14 + i * 8,
                     by1 + 5 + i * 5], fill=(226, 220, 204))
    # US flag on a pole, left
    px = x + w * 0.08
    d.rectangle([px, y + h * 0.12, px + 3, y + h * 0.92], fill=(90, 80, 60))
    for i in range(5):
        col = (178, 34, 34) if i % 2 == 0 else (255, 255, 255)
        d.rectangle([px + 3, y + h * 0.12 + i * 6, px + 52,
                     y + h * 0.12 + 6 + i * 6], fill=col)
    d.rectangle([px + 3, y + h * 0.12, px + 24, y + h * 0.12 + 14],
                fill=(40, 60, 120))


def sc_gambia(d, x, y, w, h):
    """Gambia: green field, three steel drums, coloured marbles arcing in."""
    vgrad(d, (x, y, x + w, y + h), (150, 196, 228), (220, 236, 244))
    d.ellipse([x + w * 0.82, y + h * 0.05, x + w * 0.95, y + h * 0.28],
              fill=(255, 238, 170))
    d.rectangle([x, y + h * 0.55, x + w, y + h], fill=(96, 176, 96))
    d.rectangle([x, y + h * 0.55, x + w, y + h * 0.60], fill=(70, 150, 74))
    drum_w, drum_h = w * 0.24, h * 0.34
    cols = [(178, 34, 34), (40, 90, 170), (34, 140, 70)]
    for i, col in enumerate(cols):
        dx = x + w * (0.10 + i * 0.30)
        dy = y + h * 0.58
        d.rectangle([dx, dy, dx + drum_w, dy + drum_h],
                    fill=(196, 202, 208), outline=(110, 116, 122))
        d.ellipse([dx, dy - 6, dx + drum_w, dy + 8], fill=(226, 230, 234),
                  outline=(110, 116, 122))
        d.rectangle([dx, dy + drum_h * 0.45, dx + drum_w,
                     dy + drum_h * 0.52], fill=(150, 156, 162))
        d.ellipse([dx + drum_w / 2 - 6, dy - 16, dx + drum_w / 2 + 6, dy - 4],
                  fill=col, outline=(255, 255, 255))
    # marbles in the air
    for (mx, my, col) in [(0.22, 0.22, (178, 34, 34)), (0.48, 0.16, (40, 90, 170)),
                          (0.68, 0.24, (34, 140, 70)), (0.88, 0.18, (220, 160, 30))]:
        d.ellipse([x + w * mx - 6, y + h * my - 6, x + w * mx + 6,
                   y + h * my + 6], fill=col, outline=(255, 255, 255))


def sc_kyiv(d, x, y, w, h):
    """Kyiv at dawn: orange-pink sky, lit skyline, pale smoke, river + dam."""
    vgrad(d, (x, y, x + w, y + h), (240, 170, 110), (244, 214, 170))
    d.ellipse([x + w * 0.70, y + h * 0.08, x + w * 0.88, y + h * 0.34],
              fill=(255, 244, 200))
    # smoke columns, pale grey (not black)
    for sx, sh in [(0.22, 0.42), (0.55, 0.34)]:
        for i in range(3):
            d.ellipse([x + w * sx + i * 7 - 12, y + h * (0.10 + i * 0.10),
                       x + w * sx + i * 7 + 12, y + h * (0.24 + i * 0.10)],
                      fill=(196, 190, 182))
    # skyline, mid-grey with lit windows
    for (bx, bw, bh) in [(0.04, 0.14, 0.42), (0.20, 0.12, 0.52),
                         (0.34, 0.16, 0.38), (0.52, 0.12, 0.48),
                         (0.66, 0.14, 0.40), (0.82, 0.12, 0.50)]:
        d.rectangle([x + w * bx, y + h * (0.62 - bh), x + w * (bx + bw),
                     y + h * 0.62], fill=(120, 118, 128))
        for wy in range(2):
            for wx in range(2):
                d.rectangle([x + w * bx + 4 + wx * 10, y + h * (0.62 - bh) + 6 + wy * 10,
                             x + w * bx + 9 + wx * 10, y + h * (0.62 - bh) + 11 + wy * 10],
                            fill=(255, 220, 120))
    # golden dome
    d.ellipse([x + w * 0.42, y + h * 0.30, x + w * 0.50, y + h * 0.42],
              fill=(220, 170, 40))
    # river + dam gates
    d.rectangle([x, y + h * 0.62, x + w, y + h], fill=(110, 164, 204))
    for i in range(5):
        d.rectangle([x + w * (0.06 + i * 0.19), y + h * 0.66,
                     x + w * (0.12 + i * 0.19), y + h * 0.86],
                    fill=(210, 222, 230), outline=(90, 120, 150))


def sc_reko(d, x, y, w, h):
    """Reko Diq: bright desert, big mine headframe, tents, truck, mountains."""
    vgrad(d, (x, y, x + w, y + h), (246, 190, 120), (250, 224, 170))
    d.ellipse([x + w * 0.76, y + h * 0.06, x + w * 0.92, y + h * 0.30],
              fill=(255, 240, 180))
    d.polygon([(x, y + h * 0.55), (x + w * 0.30, y + h * 0.30),
               (x + w * 0.55, y + h * 0.55)], fill=(176, 140, 170))
    d.polygon([(x + w * 0.45, y + h * 0.55), (x + w * 0.75, y + h * 0.34),
               (x + w, y + h * 0.55)], fill=(160, 126, 158))
    d.rectangle([x, y + h * 0.55, x + w, y + h], fill=(232, 176, 110))
    # headframe: big A-frame with wheel
    hx = x + w * 0.12
    d.polygon([(hx, y + h * 0.92), (hx + 14, y + h * 0.30),
               (hx + 34, y + h * 0.30), (hx + 48, y + h * 0.92)],
              fill=(120, 84, 52))
    d.ellipse([hx + 12, y + h * 0.30, hx + 36, y + h * 0.52],
              fill=(70, 50, 30), outline=(255, 220, 150))
    d.rectangle([hx + 8, y + h * 0.60, hx + 40, y + h * 0.66], fill=(70, 50, 30))
    # tents: proper tents with doors and poles
    for i in range(2):
        tx = x + w * (0.55 + i * 0.22)
        ty = y + h * 0.62
        d.polygon([(tx, ty + 22), (tx + 16, ty), (tx + 32, ty + 22)],
                  fill=(250, 248, 240), outline=(150, 140, 120))
        d.polygon([(tx + 13, ty + 22), (tx + 16, ty + 10),
                   (tx + 19, ty + 22)], fill=(90, 80, 60))
        d.line([(tx + 16, ty - 6), (tx + 16, ty)], fill=(90, 80, 60), width=2)
    # small truck
    d.rectangle([x + w * 0.38, y + h * 0.80, x + w * 0.52, y + h * 0.90],
                fill=(200, 60, 50))
    d.rectangle([x + w * 0.48, y + h * 0.74, x + w * 0.54, y + h * 0.82],
                fill=(230, 230, 230))


def sc_riyadh(d, x, y, w, h):
    """Riyadh night intercept: mid-blue sky, lit skyline, bright trails."""
    vgrad(d, (x, y, x + w, y + h), (58, 82, 130), (110, 138, 178))
    d.ellipse([x + w * 0.80, y + h * 0.06, x + w * 0.93, y + h * 0.26],
              fill=(235, 228, 200))
    # skyline with many lit windows
    for (bx, bw, bh) in [(0.02, 0.16, 0.34), (0.20, 0.12, 0.46),
                         (0.34, 0.18, 0.30), (0.54, 0.12, 0.50),
                         (0.68, 0.14, 0.36), (0.84, 0.13, 0.44)]:
        d.rectangle([x + w * bx, y + h * (0.72 - bh), x + w * (bx + bw),
                     y + h * 0.72], fill=(74, 92, 122))
        for wy in range(3):
            for wx in range(3):
                if (wx + wy) % 2 == 0:
                    d.rectangle([x + w * bx + 3 + wx * 8,
                                 y + h * (0.72 - bh) + 4 + wy * 9,
                                 x + w * bx + 7 + wx * 8,
                                 y + h * (0.72 - bh) + 8 + wy * 9],
                                fill=(255, 214, 110))
    # interceptor trails converging on a bright burst
    cx, cy = x + w * 0.50, y + h * 0.22
    d.line([(x + w * 0.10, y + h * 0.62), (cx, cy)], fill=(255, 240, 180), width=3)
    d.line([(x + w * 0.92, y + h * 0.58), (cx, cy)], fill=(255, 200, 120), width=3)
    for r, col in [(14, (255, 220, 120)), (8, (255, 240, 190)), (4, (255, 255, 255))]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
    d.rectangle([x, y + h * 0.72, x + w, y + h], fill=(52, 74, 110))


def sc_tanker(d, x, y, w, h):
    """Fujairah: sunset sea, tanker, small flame, waves."""
    vgrad(d, (x, y, x + w, y + h), (248, 176, 110), (250, 214, 150))
    d.ellipse([x + w * 0.68, y + h * 0.10, x + w * 0.86, y + h * 0.38],
              fill=(255, 238, 170))
    d.rectangle([x, y + h * 0.58, x + w, y + h], fill=(96, 150, 196))
    for i in range(3):
        d.arc([x + w * (0.05 + i * 0.3), y + h * (0.66 + i * 0.08),
               x + w * (0.35 + i * 0.3), y + h * (0.86 + i * 0.08)],
              0, 180, fill=(220, 235, 245), width=2)
    # tanker hull + superstructure
    d.polygon([(x + w * 0.10, y + h * 0.52), (x + w * 0.88, y + h * 0.52),
               (x + w * 0.80, y + h * 0.66), (x + w * 0.16, y + h * 0.66)],
              fill=(60, 66, 78))
    d.rectangle([x + w * 0.68, y + h * 0.36, x + w * 0.82, y + h * 0.52],
                fill=(240, 240, 236))
    d.rectangle([x + w * 0.72, y + h * 0.30, x + w * 0.76, y + h * 0.36],
                fill=(178, 34, 34))
    d.ellipse([x + w * 0.24, y + h * 0.36, x + w * 0.34, y + h * 0.50],
              fill=(255, 200, 80))
    d.ellipse([x + w * 0.27, y + h * 0.40, x + w * 0.31, y + h * 0.48],
              fill=(255, 240, 160))


def sc_fujian(d, x, y, w, h):
    """Fujian tunnel: lit concrete portal, warm glow inside, bus, hills."""
    vgrad(d, (x, y, x + w, y + h), (150, 196, 150), (210, 228, 190))
    d.polygon([(x, y + h * 0.55), (x + w * 0.25, y + h * 0.25),
               (x + w * 0.45, y + h * 0.55)], fill=(96, 150, 96))
    d.polygon([(x + w * 0.55, y + h * 0.55), (x + w * 0.78, y + h * 0.28),
               (x + w, y + h * 0.55)], fill=(84, 138, 88))
    # portal: light concrete arch, warm orange interior (never black)
    d.rectangle([x + w * 0.22, y + h * 0.22, x + w * 0.78, y + h * 0.92],
                fill=(226, 222, 210))
    d.pieslice([x + w * 0.28, y + h * 0.28, x + w * 0.72, y + h * 0.92],
               180, 360, fill=(248, 170, 80))
    d.pieslice([x + w * 0.34, y + h * 0.42, x + w * 0.66, y + h * 0.92],
               180, 360, fill=(252, 205, 120))
    # bus, light grey with windows, inside the glow
    d.rectangle([x + w * 0.36, y + h * 0.66, x + w * 0.64, y + h * 0.86],
                fill=(220, 226, 232), outline=(120, 120, 120))
    for i in range(3):
        d.rectangle([x + w * (0.39 + i * 0.08), y + h * 0.70,
                     x + w * (0.44 + i * 0.08), y + h * 0.78],
                    fill=(90, 140, 190))
    # emergency lights
    d.ellipse([x + w * 0.30, y + h * 0.80, x + w * 0.34, y + h * 0.86],
              fill=(220, 40, 40))
    d.ellipse([x + w * 0.66, y + h * 0.80, x + w * 0.70, y + h * 0.86],
              fill=(255, 200, 40))
    d.rectangle([x, y + h * 0.92, x + w, y + h], fill=(140, 140, 132))


def sc_worldcup(d, x, y, w, h):
    """World Cup draw: bright stadium bowl, green pitch, big ball, bunting."""
    vgrad(d, (x, y, x + w, y + h), (140, 188, 228), (210, 230, 242))
    d.ellipse([x + w * 0.82, y + h * 0.04, x + w * 0.94, y + h * 0.24],
              fill=(255, 240, 170))
    # stands
    d.ellipse([x - w * 0.10, y + h * 0.30, x + w * 1.10, y + h * 1.05],
              fill=(240, 240, 236), outline=(180, 180, 170))
    d.ellipse([x + w * 0.05, y + h * 0.45, x + w * 0.95, y + h * 1.00],
              fill=(110, 180, 110))
    d.ellipse([x + w * 0.18, y + h * 0.58, x + w * 0.82, y + h * 0.95],
              fill=(70, 160, 80))
    # ball
    cx, cy, r = x + w * 0.50, y + h * 0.62, min(w, h) * 0.20
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255),
              outline=(40, 40, 40))
    d.polygon([(cx, cy - 6), (cx + 6, cy + 2), (cx + 3, cy + 8),
               (cx - 3, cy + 8), (cx - 6, cy + 2)], fill=(40, 40, 40))
    # bunting
    for i, col in enumerate([(178, 34, 34), (255, 200, 40), (40, 90, 170),
                             (34, 140, 70)]):
        bx = x + w * (0.10 + i * 0.22)
        d.polygon([(bx, y + h * 0.30), (bx + 14, y + h * 0.30),
                   (bx + 7, y + h * 0.42)], fill=col)

def sc_spacex(d, x, y, w, h):
    """SpaceX night launch: dark-blue sky kept small; a huge bright flame
    column is the scene, so the frame reads bright, not black."""
    vgrad(d, (x, y, x + w, y + h), (46, 68, 110), (96, 122, 168))
    for (sx, sy) in [(0.15, 0.18), (0.85, 0.14), (0.70, 0.30)]:
        d.ellipse([x + w * sx - 2, y + h * sy - 2, x + w * sx + 2,
                   y + h * sy + 2], fill=(255, 255, 255))
    # flame column
    fx = x + w * 0.50
    d.polygon([(fx - 16, y + h * 0.30), (fx + 16, y + h * 0.30),
               (fx + 8, y + h), (fx - 8, y + h)], fill=(255, 190, 80))
    d.polygon([(fx - 9, y + h * 0.30), (fx + 9, y + h * 0.30),
               (fx + 4, y + h * 0.95), (fx - 4, y + h * 0.95)],
              fill=(255, 240, 170))
    # rocket, white with red tip, rising out of the flame top
    d.rectangle([fx - 7, y + h * 0.08, fx + 7, y + h * 0.34],
                fill=(245, 245, 240), outline=(150, 150, 150))
    d.polygon([(fx - 7, y + h * 0.08), (fx + 7, y + h * 0.08),
               (fx, y - 2)], fill=(178, 34, 34))
    d.rectangle([fx - 12, y + h * 0.30, fx + 12, y + h * 0.36],
                fill=(120, 120, 120))
    # pad + searchlight beams
    d.rectangle([x, y + h * 0.88, x + w, y + h], fill=(90, 96, 104))
    d.polygon([(x + w * 0.10, y + h), (x + w * 0.16, y + h),
               (fx - 14, y + h * 0.42)], fill=(255, 244, 200))
    d.polygon([(x + w * 0.90, y + h), (x + w * 0.84, y + h),
               (fx + 14, y + h * 0.42)], fill=(255, 244, 200))


def sc_gaza(d, x, y, w, h):
    """Gaza floods in daylight: pale sky, flood water, tents on dry ground
    and half-submerged — no dark field."""
    vgrad(d, (x, y, x + w, y + h), (196, 210, 222), (226, 232, 236))
    d.ellipse([x + w * 0.12, y + h * 0.10, x + w * 0.34, y + h * 0.22],
              fill=(255, 255, 255))
    d.ellipse([x + w * 0.60, y + h * 0.06, x + w * 0.86, y + h * 0.20],
              fill=(255, 255, 255))
    # flood water, light blue with wave lines
    d.rectangle([x, y + h * 0.48, x + w, y + h], fill=(140, 184, 214))
    for i in range(3):
        d.arc([x + w * (0.05 + i * 0.3), y + h * (0.56 + i * 0.10),
               x + w * (0.35 + i * 0.3), y + h * (0.76 + i * 0.10)],
              0, 180, fill=(230, 242, 250), width=2)
    # tents: two on dry ground top-left, two half-submerged
    for (tx, ty, s) in [(0.08, 0.30, 1.0), (0.34, 0.34, 0.9),
                        (0.60, 0.52, 1.0), (0.80, 0.58, 0.85)]:
        bx, by = x + w * tx, y + h * ty
        tw = 26 * s
        d.polygon([(bx, by + 16 * s), (bx + tw / 2, by),
                   (bx + tw, by + 16 * s)], fill=(250, 248, 240),
                  outline=(150, 140, 120))
        d.polygon([(bx + tw / 2 - 3, by + 16 * s), (bx + tw / 2, by + 6 * s),
                   (bx + tw / 2 + 3, by + 16 * s)], fill=(90, 80, 60))


def sc_mi6(d, x, y, w, h):
    """MI6 warning: ONE podium only. Bright hall, wooden podium, mic, a
    yellow warning triangle on the wall behind — the single podium motif
    on the whole page."""
    vgrad(d, (x, y, x + w, y + h), (196, 208, 224), (226, 232, 238))
    # wall panel + warning triangle
    d.rectangle([x + w * 0.62, y + h * 0.10, x + w * 0.92, y + h * 0.42],
                fill=(255, 255, 255), outline=(170, 170, 160))
    tx, ty = x + w * 0.77, y + h * 0.26
    d.polygon([(tx, ty - 12), (tx + 12, ty + 8), (tx - 12, ty + 8)],
              fill=(255, 200, 40), outline=(150, 120, 20))
    d.text((tx - 2, ty - 4), "!", font=F_B(10), fill=(40, 40, 40))
    # speaker silhouette (small, dark blue — not black)
    d.ellipse([x + w * 0.30, y + h * 0.30, x + w * 0.40, y + h * 0.44],
              fill=(70, 84, 110))
    d.polygon([(x + w * 0.26, y + h * 0.46), (x + w * 0.44, y + h * 0.46),
               (x + w * 0.40, y + h * 0.62), (x + w * 0.30, y + h * 0.62)],
              fill=(70, 84, 110))
    # podium
    d.polygon([(x + w * 0.22, y + h * 0.62), (x + w * 0.48, y + h * 0.62),
               (x + w * 0.44, y + h), (x + w * 0.26, y + h)],
              fill=(146, 104, 62))
    d.rectangle([x + w * 0.20, y + h * 0.60, x + w * 0.50, y + h * 0.66],
                fill=(120, 84, 48))
    d.line([(x + w * 0.42, y + h * 0.60), (x + w * 0.36, y + h * 0.48)],
           fill=(60, 60, 60), width=2)
    d.ellipse([x + w * 0.345, y + h * 0.44, x + w * 0.375, y + h * 0.49],
              fill=(60, 60, 60))


def sc_greece(d, x, y, w, h):
    """Athens cyberattack: white marble columns, blue sky, laptop with a
    red warning triangle — readable as 'computer trouble in Greece'."""
    vgrad(d, (x, y, x + w, y + h), (150, 190, 226), (216, 232, 242))
    d.ellipse([x + w * 0.80, y + h * 0.06, x + w * 0.93, y + h * 0.26],
              fill=(255, 240, 170))
    # Parthenon-style columns, left
    for i in range(3):
        cx = x + w * (0.10 + i * 0.11)
        d.rectangle([cx - 6, y + h * 0.34, cx + 6, y + h * 0.78],
                    fill=(250, 248, 240), outline=(180, 172, 150))
    d.rectangle([x + w * 0.02, y + h * 0.28, x + w * 0.42, y + h * 0.34],
                fill=(240, 236, 224))
    d.rectangle([x + w * 0.02, y + h * 0.78, x + w * 0.42, y + h * 0.84],
                fill=(226, 220, 204))
    # laptop, right
    lx, ly = x + w * 0.52, y + h * 0.42
    d.polygon([(lx, ly), (lx + 52, ly - 8), (lx + 52, ly + 26),
               (lx, ly + 34)], fill=(70, 84, 110))
    d.polygon([(lx - 6, ly + 34), (lx + 58, ly + 26), (lx + 62, ly + 32),
               (lx - 2, ly + 40)], fill=(150, 156, 162))
    d.polygon([(lx + 22, ly - 2), (lx + 34, ly - 4), (lx + 28, ly + 12)],
              fill=(255, 200, 40), outline=(150, 120, 20))
    d.text((lx + 26, ly + 1), "!", font=F_B(8), fill=(40, 40, 40))


def sc_btc(d, x, y, w, h):
    """Bitcoin crash: bright paper chart — a red line plunges to the low,
    then recovers. The number lives in the badge, not in the art."""
    d.rectangle([x, y, x + w, y + h], fill=(255, 255, 255))
    for i in range(1, 4):
        gy = y + h * i / 4
        d.line([(x + 4, gy), (x + w - 4, gy)], fill=(228, 228, 228))
    pts = [(0.04, 0.30), (0.20, 0.26), (0.34, 0.42), (0.46, 0.60),
           (0.56, 0.78), (0.66, 0.62), (0.80, 0.52), (0.94, 0.46)]
    xy = [(x + w * px, y + h * py) for px, py in pts]
    d.line(xy, fill=(178, 34, 34), width=3)
    lx, ly = xy[4]
    d.ellipse([lx - 5, ly - 5, lx + 5, ly + 5], fill=(178, 34, 34),
              outline=(255, 255, 255), width=2)
    d.ellipse([xy[-1][0] - 4, xy[-1][1] - 4, xy[-1][0] + 4, xy[-1][1] + 4],
              fill=(34, 140, 70), outline=(255, 255, 255), width=2)


def sc_f1(d, x, y, w, h):
    """Hadjar pole: bright sky, grandstand, red-white F1 car, chequered flag."""
    vgrad(d, (x, y, x + w, y + h), (140, 188, 228), (214, 230, 242))
    d.ellipse([x + w * 0.82, y + h * 0.05, x + w * 0.94, y + h * 0.25],
              fill=(255, 240, 170))
    # grandstand
    d.rectangle([x + w * 0.05, y + h * 0.30, x + w * 0.95, y + h * 0.55],
                fill=(220, 224, 228), outline=(170, 170, 165))
    for i in range(8):
        d.rectangle([x + w * (0.08 + i * 0.11), y + h * 0.36,
                     x + w * (0.13 + i * 0.11), y + h * 0.48],
                    fill=(178, 34, 34) if i % 2 else (40, 90, 170))
    # track + car
    d.rectangle([x, y + h * 0.62, x + w, y + h], fill=(96, 96, 100))
    d.line([(x, y + h * 0.80), (x + w, y + h * 0.80)], fill=(255, 255, 255),
           width=2)
    cx, cy = x + w * 0.42, y + h * 0.70
    d.rectangle([cx - 26, cy - 6, cx + 26, cy + 4], fill=(200, 40, 40))
    d.rectangle([cx + 6, cy - 12, cx + 24, cy - 6], fill=(230, 230, 230))
    d.rectangle([cx - 34, cy - 10, cx - 26, cy + 2], fill=(40, 40, 40))
    for wx in (-20, 18):
        d.ellipse([cx + wx - 6, cy - 2, cx + wx + 6, cy + 10], fill=(20, 20, 20))
    # chequered flag
    fx = x + w * 0.86
    d.rectangle([fx, y + h * 0.30, fx + 2, y + h * 0.62], fill=(90, 80, 60))
    for r in range(2):
        for c in range(3):
            col = (20, 20, 20) if (r + c) % 2 == 0 else (255, 255, 255)
            d.rectangle([fx + 2 + c * 7, y + h * 0.30 + r * 7,
                         fx + 9 + c * 7, y + h * 0.30 + 7 + r * 7], fill=col)


# ---------------------------------------------------------------- data
# 40 DISTINCT stories: 14 cards + 26 briefs. One coherent version per event.
# (headline, badge, body, tag, scene, why-or-None)

CARDS = [
    ("Firing squad executes Fort Hood shooter in Texas", "FIRST SINCE 1961",
     "Nidal Hasan, 56, is executed by a 14-soldier firing squad at 13:17 CT "
     "— the first US military execution since 1961. He killed 13 in 2009.",
     "OFFICIAL · US ARMY / AP", sc_courthouse,
     "First military execution in 65 years; the Supreme Court refused a stay on Friday."),
    ("Gambia votes with marbles in 7-way presidential poll", "1.15M VOTERS",
     "1,146,474 voters drop marbles into steel drums; polls 08:00–17:00 GMT. "
     "No result yet.",
     "CONFIRMED · REUTERS", sc_gambia,
     "The world's only marble ballot — and a third-term test for Barrow."),
    ("Russia hits Kyiv and a Dnipro dam in Ukraine", "12 KILLED",
     "Overnight strikes kill 12 across Ukraine; 25 missiles, 123 drones. "
     "Kaniv dam hit and closed.",
     "CONFIRMED · REUTERS", sc_kyiv,
     "Kyiv urges allies to send Patriots as power cuts spread."),
    ("Reko Diq mine siege ends in Pakistan", "8 EXECUTED",
     "BLF gunmen storm the Barrick-run mine; ~30 seized, 8 executed. "
     "Troops kill 7 gunmen; 1,251 evacuated.",
     "CONFIRMED · CNN / AP", sc_reko, None),
    ("Houthi missile at Riyadh shot down", "3RD NIGHT",
     "Saudi defences down a ballistic missile and a drone bound for Riyadh; "
     "a second strike hits Farasan pier, no casualties.",
     "OFFICIAL · SAUDI COALITION", sc_riyadh, None),
    ("Third tanker hit off Fujairah in 24 hours", "3 TANKERS",
     "MT Desh Viraat is struck 18 nautical miles off Fujairah at 04:56 UTC; "
     "fire out, all 33 Indian crew safe.",
     "REPORTED · UKMTO", sc_tanker, None),
    ("Tunnel fire in Fujian kills 26", "26 DEAD",
     "A truck fire traps 58 vehicles in the 2.4 km Jikeng tunnel; 26 bus "
     "passengers die, 10 hurt. Five detained.",
     "CONFIRMED · XINHUA / AFP", sc_fujian, None),
    ("World Cup 2026: 48 teams, 12 groups", "48 TEAMS",
     "First 48-team World Cup drawn in Washington; Mexico–South Africa open "
     "11 June; Trump gets FIFA Peace Prize.",
     "OFFICIAL · FIFA", sc_worldcup, None),
    ("SpaceX launches NROL-132 into orbit", "21:00 UTC",
     "A Falcon 9 lifts off from Vandenberg; booster B1088 lands at sea.",
     "CONFIRMED · SPACEX", sc_spacex, None),
    ("Storm floods 12 Gaza displacement camps", "220,000 HIT",
     "A new overnight storm submerges 103,630 tents; 220,000+ people affected, "
     "authorities say.",
     "REPORTED · GAZA AUTHORITIES", sc_gaza, None),
    ("MI6 chief warns of AI peril in Doha", "AI PERIL",
     "MI6 chief: AI could aid chemical and biological weapons; 2027 will "
     "be 'unpeace'.",
     "OFFICIAL · GOV.UK", sc_mi6, None),
    ("Greece tax portal down after cyberattack", "10:45 UTC",
     "The myAADE portal is taken down for ~3 hours after an attack; "
     "no confirmed data leak.",
     "REPORTED · BBC", sc_greece, None),
    ("Bitcoin hits $40,833, lowest since Jan 2024", "$40,833",
     "Intraday low at 13:09 UTC; recovers to ~$43,300 by 21:08 UTC. "
     "$3.8bn liquidated in 24 hours.",
     "REPORTED · REUTERS", sc_btc, None),
    ("Hadjar takes maiden F1 pole in Abu Dhabi", "1:23.956",
     "Isack Hadjar beats Antonelli by 0.117s in qualifying; the race is Sunday.",
     "OFFICIAL · FIA", sc_f1, None),
]

# (number, place, text) — every brief is a different event from the cards
# and from every other brief; every one is dated 5 December 2026 (UTC).
BRIEFS = [
    (15, "PLATEAU", "62 killed (58 civilians, 4 security), per Berom youth group."),
    (16, "SAN ANTONIO", "ICE victim named Sat: Jose Marcos Izaguirre, 48, stable."),
    (17, "WASHINGTON", "Trump picks Mike Waltz as press secretary, from 1 Jan."),
    (18, "INDIA", "SpiceJet halts flights 5–10 Dec; schedule cut 66 to 20 a day."),
    (19, "DOHA", "Forum opens: 6,750 delegates from 126 nations."),
    (20, "LONDON", "Chelsea beat Liverpool 3–0; Caicedo, Emegha, Estevao net."),
    (21, "HORMUZ", "US probes friendly fire in F-16 loss; Iran claim withdrawn."),
    (22, "OIL", "Brent $91.63 a barrel (Friday close), down from $102+."),
    (23, "KYIV", "Rolling blackouts nationwide from Sunday, operator says."),
    (24, "GAZA", "150,000 aid tents held outside Gaza awaiting clearance."),
    (25, "GAZA", "Ceasefire 'barely holding'; 1,500+ killed since it began."),
    (26, "BEIRUT", "Hezbollah launches 'defend existence' drive; protests day 5."),
    (27, "DOHA", "Lavrov speaks hours after the MI6 chief's warning."),
    (28, "DOHA", "Guterres urges Palestinian state; slams Israeli expansion."),
    (29, "S. CHINA SEA", "China water-cannons Philippine ship; Manila protests."),
    (30, "DR CONGO", "Ebola toll passes 6,000 (WHO: 12,550 cases to 2 Dec)."),
    (31, "BANGLADESH", "KNF video shows 3 hostages; Thu ambush killed 4."),
    (32, "JAPAN", "Kyushu bird flu: ~53,000 culled; first there this season."),
    (33, "NEW ZEALAND", "Wairarapa recount backs Labour win; margin 81–71."),
    (34, "ZAPORIZHZHIA", "IAEA truce lets crews repair grid after 28th blackout."),
    (35, "BRAZIL", "Bolsonaro out of hospital; under house arrest, 27-year term."),
    (36, "LONDON", "England reach Women's World Cup; Iceland qualify first."),
    (37, "DOHA", "Guterres proposes US–Iran ceasefire over Hormuz navigation."),
    (38, "SPACE", "Tianwen-2 grabs first asteroid samples, 03:59 UTC."),
    (39, "VENEZUELA", "Stones hit Machado convoy in Portuguesa; no injuries."),
    (40, "NAURU", "WHO: mandatory HIV tests for travellers 'not effective'."),
]

STATS = [
    ("1,146,474", "GAMBIA REGISTERED VOTERS"),
    ("12", "KILLED ACROSS UKRAINE"),
    ("8", "HOSTAGES EXECUTED, REKO DIQ"),
    ("26", "DEAD, FUJIAN TUNNEL FIRE"),
    ("6,750", "DELEGATES, DOHA FORUM"),
    ("$40,833", "BTC SAT LOW, 13:09 UTC"),
    ("1961", "LAST US MILITARY EXECUTION"),
]

# 9-point UTC spine — Greece fixed to 10:45 UTC (12:45 EET).
TIMELINE = [
    ("01:45", "Kyiv strikes begin"),
    ("03:59", "Tianwen-2 samples asteroid"),
    ("04:56", "Tanker hit off Fujairah"),
    ("08:00", "Gambia polls open"),
    ("10:45", "Greece tax portal offline"),
    ("13:09", "BTC $40,833 low"),
    ("17:00", "World Cup draw"),
    ("19:17", "Fort Hood execution"),
    ("21:00", "SpaceX NROL-132 launch"),
]

DATECHECK = [
    "F-16 crash — 4 Dec", "Sarov blast — 3 Dec", "Putin–Modi Delhi deals — 4 Dec",
    "Papua unrest, 62 dead — 1–2 Dec", "Bolton sentenced — 4 Dec",
    "Yoon sentence cut — 4 Dec", "US payrolls −6,000 — 4 Dec",
    "Cuba leaflets — 4 Dec", "Chess Game 10 — rest day, played 6 Dec",
    "India–US trade 'final' — unverified", "Lagarde to WEF — 4 Dec",
    "Tunisia boat, 23 dead — 4 Dec",
]

# ---------------------------------------------------------------- map
# Solid bright continents (the audit's fix for the dot-grid that dissolved
# at 256px). Rough equirectangular outlines, schematic but recognisable.

def _ll(lon, lat):
    return (22 + (lon + 168), 726 + (70 - lat) * 1.35)


LAND = [
    # North America
    [(-168, 66), (-158, 58), (-140, 60), (-130, 54), (-125, 48), (-124, 40),
     (-117, 33), (-110, 24), (-105, 20), (-97, 16), (-94, 17), (-87, 13),
     (-83, 9), (-79, 9), (-81, 13), (-84, 16), (-87, 21), (-90, 21),
     (-91, 19), (-97, 26), (-93, 30), (-89, 30), (-84, 30), (-81, 26),
     (-80, 32), (-76, 35), (-74, 40), (-70, 42), (-66, 45), (-60, 47),
     (-55, 52), (-60, 55), (-65, 60), (-68, 58), (-75, 62), (-85, 66),
     (-95, 69), (-110, 68), (-125, 70), (-140, 70), (-155, 71)],
    # Greenland
    [(-55, 60), (-45, 60), (-40, 64), (-32, 68), (-22, 70), (-20, 74),
     (-30, 76), (-45, 76), (-58, 74), (-55, 68)],
    # South America
    [(-79, 9), (-77, 4), (-80, -3), (-81, -6), (-77, -12), (-72, -18),
     (-70, -23), (-70, -30), (-72, -37), (-73, -44), (-74, -50), (-70, -54),
     (-66, -55), (-68, -50), (-65, -45), (-62, -41), (-58, -35), (-52, -32),
     (-48, -28), (-41, -23), (-35, -9), (-35, -6), (-40, -3), (-44, -2),
     (-50, 0), (-53, 4), (-58, 6), (-62, 9), (-68, 11), (-72, 12), (-77, 8)],
    # Africa
    [(-17, 15), (-17, 21), (-15, 27), (-10, 31), (-5, 35), (0, 36),
     (10, 37), (11, 34), (20, 32), (30, 31), (32, 31), (35, 28), (37, 22),
     (39, 18), (43, 12), (48, 11), (51, 10), (46, 5), (41, 0), (40, -5),
     (40, -10), (36, -18), (33, -26), (28, -33), (20, -35), (17, -32),
     (15, -27), (12, -18), (12, -6), (9, 4), (4, 6), (-8, 5), (-13, 8),
     (-17, 12)],
    # Eurasia
    [(-10, 36), (-9, 43), (-2, 44), (-1, 46), (-4, 48), (-2, 49), (0, 51),
     (3, 53), (8, 54), (8, 57), (10, 59), (5, 60), (5, 62), (10, 62),
     (18, 64), (25, 70), (30, 70), (40, 68), (50, 69), (60, 69), (70, 72),
     (80, 73), (90, 75), (100, 76), (110, 74), (120, 73), (130, 72),
     (140, 72), (150, 70), (160, 69), (170, 67), (178, 65), (178, 62),
     (170, 60), (162, 60), (158, 56), (162, 52), (156, 51), (150, 59),
     (142, 59), (140, 55), (135, 52), (130, 50), (127, 45), (127, 40),
     (122, 38), (120, 33), (122, 28), (118, 25), (112, 22), (108, 18),
     (105, 10), (103, 8), (100, 8), (98, 12), (95, 16), (92, 21), (89, 22),
     (86, 20), (82, 17), (80, 13), (77, 8), (75, 12), (72, 20), (68, 23),
     (66, 25), (62, 25), (58, 26), (56, 27), (52, 28), (50, 29), (48, 30),
     (44, 29), (40, 28), (38, 24), (35, 28), (34, 31), (30, 36), (27, 36),
     (23, 36), (22, 38), (19, 40), (16, 38), (12, 44), (8, 44), (3, 43),
     (-1, 38), (-6, 36), (-9, 37)],
    # Australia
    [(113, -22), (114, -30), (115, -35), (120, -34), (124, -33), (129, -32),
     (132, -32), (135, -35), (138, -35), (140, -38), (145, -38), (150, -37),
     (153, -32), (153, -27), (150, -23), (146, -19), (142, -15), (142, -11),
     (137, -12), (135, -15), (132, -12), (130, -13), (126, -14), (122, -17),
     (118, -20)],
    # UK, Japan, Indonesia, New Zealand, Madagascar
    [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (1, 51)],
    [(130, 31), (132, 33), (135, 34), (137, 35), (139, 35), (141, 38),
     (141, 41), (140, 44), (143, 44), (145, 44), (141, 42)],
    [(95, 5), (98, 3), (100, 0), (103, -2), (106, -6), (110, -7), (114, -8),
     (118, -9), (120, -10), (122, -9), (125, -8), (128, -6), (131, -3),
     (134, -4), (137, -6), (140, -8), (138, -7), (135, -4)],
    [(167, -45), (170, -43), (173, -41), (175, -38), (178, -37), (176, -40),
     (173, -42), (169, -46)],
    [(44, -16), (47, -15), (50, -16), (49, -20), (47, -24), (44, -25),
     (43, -20)],
]

# (card no, lon, lat, chip_xy-or-None). A chip position is given only where
# the Middle East cluster needs a fanned-out numbered chip with a leader
# line; otherwise the chip sits on its dot. Card 13 (Bitcoin) is global and
# has no pin — the legend says so.
PINS = [
    (1, -97.8, 31.1, None), (2, -16.6, 13.5, None), (3, 30.5, 50.4, None),
    (4, 62.0, 29.0, (278, 798)), (5, 46.7, 24.6, (220, 812)),
    (6, 56.3, 25.1, (252, 820)), (7, 119.3, 26.1, None),
    (8, -77.0, 38.9, None), (9, -120.6, 34.7, None),
    (10, 34.5, 31.5, (202, 794)), (11, 51.5, 25.3, (236, 822)),
    (12, 23.7, 38.0, None), (14, 54.4, 24.5, (266, 810)),
]

MAP_LABELS = [  # (text, x, y) — hand-placed, all measured in build
    ("TEXAS", 62, 800), ("WASH. DC", 118, 756), ("BANJUL", 178, 790),
    ("KYIV", 206, 740), ("ATHENS", 196, 776), ("FUJIAN", 312, 772),
]


def check_pins():
    """Every numbered chip centre must be >=16px from every other."""
    pts = []
    for n, lon, lat, chip in PINS:
        pts.append((n, chip if chip else _ll(lon, lat)))
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            (n1, (x1, y1)), (n2, (x2, y2)) = pts[i], pts[j]
            dist = math.hypot(x1 - x2, y1 - y2)
            if dist < 16:
                raise RuntimeError("PIN OVERLAP: %d-%d = %.1fpx" % (n1, n2, dist))
    print("  pin-check OK, min distance %.1fpx" %
          min(math.hypot(a[1][0] - b[1][0], a[1][1] - b[1][1])
              for i, a in enumerate(pts) for b in pts[i + 1:]))


# ---------------------------------------------------------------- drawing
def draw_card(d, x, y, w, h, idx, art_h, hl_size, body_size, tag_size):
    headline, badge_txt, body, tag, scene, why = CARDS[idx - 1]
    d.rectangle([x, y, x + w, y + h], fill=CREAM, outline=CARD_LINE, width=1)
    layer = Image.new("RGB", (w - 2, art_h), CREAM)
    scene(ImageDraw.Draw(layer), 0, 0, w - 2, art_h)
    d._image.paste(layer, (x + 1, y + 1))
    d.line([(x, y + art_h + 1), (x + w, y + art_h + 1)], fill=CARD_LINE)
    num_chip(d, x + 16, y + 16, idx)
    badge(d, x + w - 6, y + 8, badge_txt,
          size=10 if w > 180 else 9)
    ty = y + art_h + 8
    ty = fit_block(d, x + 7, ty, w - 14, headline, hl_size, 2, bold=True,
                   leading=hl_size + 4)
    ty = fit_block(d, x + 7, ty + 2, w - 14, body, body_size,
                   2 if why else 3, leading=body_size + 3)
    if why:
        why_h = 30
        wy = y + h - why_h - 14
        d.rectangle([x + 7, wy, x + w - 7, wy + why_h],
                    fill=(253, 240, 205), outline=GOLD)
        d.text((x + 11, wy + 2), "WHY IT MATTERS", font=F_B(7),
               fill=MAROON)
        fit_block(d, x + 11, wy + 13, w - 22, why, 8, 2, leading=10)
    fit_one_line(d, x + 7, y + h - 13, w - 14, tag, tag_size, bold=True,
                 color=MUTED)


def draw_map(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(222, 233, 242),
                outline=CARD_LINE, width=1)
    d.text((x + 8, y + 5), "WHERE IT HAPPENED — WORLD MAP", font=F_B(9),
           fill=NAVY)
    d.text((x + w - 8 - text_w(F_R(7), "13 · MARKETS — global, no pin"),
            y + 6), "13 · MARKETS — global, no pin", font=F_R(7), fill=MUTED)
    for poly in LAND:
        d.polygon([_ll(lon, lat) for lon, lat in poly],
                  fill=(238, 226, 192), outline=(178, 162, 118))
    for n, lon, lat, chip in PINS:
        dot = _ll(lon, lat)
        cxy = chip if chip else dot
        if chip:
            d.line([dot, cxy], fill=(120, 120, 120), width=1)
            d.ellipse([dot[0] - 3, dot[1] - 3, dot[0] + 3, dot[1] + 3],
                      fill=CRIMSON, outline=(255, 255, 255))
        num_chip(d, cxy[0], cxy[1], n, r=8)
    for text, tx, ty in MAP_LABELS:
        f = F_B(7)
        if text_w(f, text) > 60:
            raise RuntimeError("MAP LABEL TOO LONG: %r" % text)
        d.text((tx, ty), text, font=f, fill=NAVY)


def draw_also(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=CREAM, outline=CARD_LINE, width=1)
    d.text((x + 8, y + 5), "ALSO TODAY — 26 BRIEFS", font=F_B(9), fill=NAVY)
    d.text((x + w - 8 - text_w(F_R(7), "numbered 15–40"),
            y + 6), "numbered 15–40", font=F_R(7), fill=MUTED)
    col_w = (w - 24) // 2
    row_h = 13
    top = y + 22
    for i, (n, place, text) in enumerate(BRIEFS):
        col = 0 if i < 13 else 1
        row = i % 13
        bx = x + 8 + col * (col_w + 8)
        by = top + row * row_h
        f = F_R(7.5)
        fb = F_B(7.5)
        line = "%d · %s — %s" % (n, place, text)
        # number in bold red, rest regular; measure the whole line first
        if text_w(fb, "%d · " % n) + text_w(f, "%s — %s" % (place, text)) > col_w:
            raise RuntimeError("ALSO BRIEF TOO LONG: %r" % line)
        d.text((bx, by), "%d · " % n, font=fb, fill=CRIMSON)
        d.text((bx + text_w(fb, "%d · " % n), by), "%s — %s" % (place, text),
               font=f, fill=INK)


def build():
    check_pins()
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # ---- masthead
    d.rectangle([10, 10, 1014, 84], fill=NAVY)
    d.rectangle([10, 10, 1014, 84], outline=GOLD, width=1)
    d.text((26, 20), "THE SATURDAY MOSAIC", font=F_SERIF_B(33),
           fill=(255, 255, 255))
    date_txt = "5 DECEMBER 2026"
    d.text((1014 - 16 - text_w(F_SERIF_B(30), date_txt), 22), date_txt,
           font=F_SERIF_B(30), fill=(255, 255, 255))
    d.text((26, 62), "THE WORLD IN ONE DAY", font=F_B(10), fill=GOLD_LT)
    d.text((1014 - 16 - text_w(F_B(10), "SATURDAY"), 62), "SATURDAY",
           font=F_B(10), fill=GOLD_LT)
    d.line([(10, 88), (1014, 88)], fill=GOLD, width=3)

    # ---- kicker
    kick = ("40 DATED STORIES  ·  14 DRAWN SCENES  ·  WORLD MAP  ·  "
            "UTC TIMELINE  ·  DATE CHECK  ·  EVERY FIGURE SOURCED")
    d.text(((W - text_w(F_B(10), kick)) / 2, 94), kick, font=F_B(10),
           fill=NAVY)

    # ---- stats strip
    y0, y1 = 110, 152
    d.rectangle([16, y0, 1008, y1], fill=CREAM, outline=CARD_LINE, width=1)
    cell = 992 / 7
    for i, (num, label) in enumerate(STATS):
        cx = 16 + cell * i
        if i:
            d.line([(cx, y0 + 5), (cx, y1 - 5)], fill=LINE)
        col = CRIMSON if num.startswith("$") else NAVY
        fit_one_line(d, cx + 6, y0 + 4, cell - 12, num, 19, bold=True,
                     color=col)
        fit_block(d, cx + 6, y0 + 26, cell - 12, label, 7, 2, bold=True,
                  color=MUTED, leading=9)

    # ---- UTC timeline spine (title on its own row so it can never
    # collide with a time label — the C-final class of bug)
    ty0, ty1 = 156, 210
    d.text((16, ty0 + 2), "SATURDAY IN UTC — FOLLOW THE DAY",
           font=F_B(9), fill=NAVY)
    line_y = ty0 + 30
    d.line([(24, line_y), (1000, line_y)], fill=NAVY, width=2)
    col = 992 / len(TIMELINE)
    for i, (t, label) in enumerate(TIMELINE):
        cx = 16 + col * i + col / 2
        d.ellipse([cx - 5, line_y - 5, cx + 5, line_y + 5], fill=CRIMSON,
                  outline=(255, 255, 255), width=1)
        tf = F_B(10)
        d.text((cx - text_w(tf, t) / 2, line_y - 18), t, font=tf, fill=NAVY)
        fit_block(d, cx - col / 2 + 4, line_y + 6, col - 8, label, 7, 2,
                  bold=False, color=INK, leading=9)

    # ---- mosaic rows
    # Row A: hero Fort Hood + Gambia + Ukraine
    draw_card(d, 16, 214, 500, 190, 1, 76, 13, 9, 7)
    draw_card(d, 520, 214, 236, 190, 2, 76, 13, 9, 7)
    draw_card(d, 760, 214, 248, 190, 3, 76, 13, 9, 7)
    # Row B: five scenes
    for i, n in enumerate([4, 5, 6, 7, 8]):
        draw_card(d, 16 + i * 200, 408, 192, 146, n, 58, 11, 8, 7)
    # Row C: six scenes
    for i, n in enumerate([9, 10, 11, 12, 13, 14]):
        draw_card(d, 16 + i * 166, 558, 160, 140, n, 52, 11, 8, 7)

    # ---- map + ALSO
    draw_map(d, 16, 704, 368, 202)
    draw_also(d, 392, 704, 616, 202)

    # ---- date check
    dy0, dy1 = 910, 966
    d.rectangle([16, dy0, 1008, dy1], fill=(253, 240, 205),
                outline=CARD_LINE, width=1)
    d.text((24, dy0 + 5), "DATE CHECK — THESE WERE NOT 5 DECEMBER NEWS "
           "(LEFT OUT ON PURPOSE)", font=F_B(9), fill=MAROON)
    dc = "  ·  ".join(DATECHECK)
    lines = wrap(F_R(8), dc, 968)
    if len(lines) > 2:
        raise RuntimeError("DATE CHECK NEEDS >2 LINES: %d" % len(lines))
    for i, ln in enumerate(lines):
        d.text((24, dy0 + 24 + i * 12), ln, font=F_R(8), fill=INK)

    # ---- footer
    d.text((16, 974), "SOURCES: REUTERS · AP · CNN · BBC · FIFA · GOV.UK · "
           "UKMTO · XINHUA · AFP · QNA · CNSA · WHO · ARMY.MIL · SPACEX · FIA",
           font=F_R(8), fill=MUTED)
    d.text((16, 990), "All stories dated Saturday 5 December 2026 (UTC) "
           "unless noted. Artwork drawn for this page; no photographs. "
           "Rendered 6 Dec 2026.", font=F_R(8), fill=MUTED)

    # ---- dark-scene audit (the C-final trap)
    art_boxes = [(16, 214, 516, 290), (520, 214, 756, 290),
                 (760, 214, 1008, 290)]
    for i, n in enumerate([4, 5, 6, 7, 8]):
        art_boxes.append((16 + i * 200, 408, 16 + i * 200 + 192, 466))
    for i, n in enumerate([9, 10, 11, 12, 13, 14]):
        art_boxes.append((16 + i * 166, 558, 16 + i * 166 + 160, 610))
    for box, n in zip(art_boxes, range(1, 15)):
        check_dark(img, box, "card #%d" % n)

    img.save(OUT, optimize=True)
    data = open(OUT, "rb").read()
    print("wrote %s %d bytes sha256 %s" %
          (OUT, len(data), hashlib.sha256(data).hexdigest()))
    if len(data) > 1024 * 1024:
        raise RuntimeError("ENTRY TOO BIG: %d bytes" % len(data))
    return len(data)


if __name__ == "__main__":
    build()
