#!/usr/bin/env python3
"""Astral Age — generate a 60s vertical 80s New Age space-magic fantasy pilot.

Everything is drawn from scratch with numpy + PIL (no borrowed art, no
stock, no real people): nebula skies, chrome geometry, glowing sigils and
one original character, the hooded traveller, who opens the film on a chrome
ridge and returns for the finale. Audio is synthesised too: slow synth-pad
chords, a pentatonic arpeggio and a soft wind bed.

Usage:
    python3 generate.py            # full 60 s render -> video.mp4 + audio.wav
    python3 generate.py --preview  # a few stills into preview/ for a quick look
    python3 generate.py --still 3.75   # one still at a given second
"""
import argparse
import math
import os
import random
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 720, 1280
FPS = 24
DUR = 60.0
NFRAMES = int(DUR * FPS)
SCENE_LEN = 12.0
N_SCENES = 5

# ---------------------------------------------------------------- palette
INK = (8, 8, 26)          # traveller silhouette
GOLD = (255, 205, 110)
CYAN = (110, 235, 255)
MAGENTA = (255, 110, 205)
VIOLET = (150, 110, 255)
PINK = (255, 150, 190)

# ---------------------------------------------------------------- helpers

def lerp(a, b, t):
    return a + (b - a) * t


def clamp(v, lo=0, hi=255):
    return max(lo, min(hi, int(v)))


def nebula_bg(seed, top, mid, bot, blobs):
    """Airbrushed nebula sky: vertical gradient + soft colour blobs."""
    rng = random.Random(seed)
    sw, sh = 180, 320
    top = np.array(top, dtype=float)
    mid = np.array(mid, dtype=float)
    bot = np.array(bot, dtype=float)
    yy = np.linspace(0, 1, sh)[:, None, None]
    xx = np.linspace(0, 1, sw)[None, :, None]
    base = np.where(yy < 0.5,
                    top + (mid - top) * (yy * 2),
                    mid + (bot - mid) * ((yy - 0.5) * 2))
    # soft horizontal shading so the sky is never flat
    base = base + (np.sin(xx * 6.2831 + seed) * 6)
    ys, xs = np.mgrid[0:sh, 0:sw]
    for (bx, by, br, col, strength) in blobs:
        d2 = ((xs - bx * sw) ** 2 + (ys - by * sh) ** 2) / (br * sw) ** 2
        fall = np.exp(-d2 * 2.2) * strength
        base = base + fall[..., None] * np.array(col, dtype=float)
    base = np.clip(base, 0, 255).astype(np.uint8)
    img = Image.fromarray(base, "RGB").resize((W, H), Image.BICUBIC)
    img = img.filter(ImageFilter.GaussianBlur(1.2))
    return img


def make_stars(seed, n=170):
    rng = random.Random(seed)
    stars = []
    for _ in range(n):
        stars.append((rng.uniform(0, W), rng.uniform(0, H * 0.85),
                      rng.uniform(0.6, 2.2), rng.uniform(0, 6.2831),
                      rng.choice([(255, 255, 255), (200, 225, 255),
                                  (255, 220, 180), (190, 200, 255)])))
    return stars


def draw_stars(img, stars, t, brightness=1.0):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for (x, y, r, ph, col) in stars:
        a = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * 1.7 + ph))
        a = int(235 * a * brightness)
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (a,))
    img.alpha_composite(ov)


def glow_layer():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def apply_glow(img, layer, blur=10):
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur)))


def draw_sigil(d, cx, cy, r, t, col=CYAN, rot=0.0, alpha=255):
    """Concentric rune rings + inner star, drawn on an RGBA layer."""
    for rr, wdt in ((r, 3), (r * 0.78, 2), (r * 0.45, 2)):
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                  outline=col + (alpha,), width=wdt)
    for k in range(12):
        a = rot + k * math.pi / 6
        x1 = cx + math.cos(a) * r * 0.82
        y1 = cy + math.sin(a) * r * 0.82
        x2 = cx + math.cos(a) * r * 0.98
        y2 = cy + math.sin(a) * r * 0.98
        d.line([x1, y1, x2, y2], fill=col + (alpha,), width=3)
    # inner five-point star
    pts = []
    for k in range(10):
        rr = r * 0.42 if k % 2 == 0 else r * 0.18
        a = rot * 0.5 - math.pi / 2 + k * math.pi / 5
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    d.polygon(pts, outline=col + (alpha,), width=2)
    # orbiting dots
    for k in range(3):
        a = rot * 1.6 + k * 2.094
        x = cx + math.cos(a) * r * 0.62
        y = cy + math.sin(a) * r * 0.62
        d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=GOLD + (alpha,))


def draw_traveller(d, x, y, s, rim=CYAN, staff_raise=0.0):
    """Hooded traveller silhouette, standing on (x, y) ground line.

    s: height in px. staff_raise: 0 = staff planted, 1 = raised high.
    """
    # cloak: flowing shape from shoulders to ground
    shoulder_y = y - s * 0.92
    pts = [
        (x - s * 0.06, shoulder_y),
        (x + s * 0.06, shoulder_y),
        (x + s * 0.16, y - s * 0.45),
        (x + s * 0.20, y - s * 0.02),
        (x + s * 0.13, y),
        (x - s * 0.13, y),
        (x - s * 0.20, y - s * 0.02),
        (x - s * 0.16, y - s * 0.45),
    ]
    d.polygon(pts, fill=INK + (255,))
    # hood: pointed head
    hx, hy = x, y - s * 0.97
    hood = [(hx - s * 0.075, hy + s * 0.10), (hx - s * 0.055, hy - s * 0.02),
            (hx, hy - s * 0.075), (hx + s * 0.055, hy - s * 0.02),
            (hx + s * 0.075, hy + s * 0.10), (hx, hy + s * 0.13)]
    d.polygon(hood, fill=INK + (255,))
    # face shadow: a small dark opening under the hood
    d.ellipse([hx - s * 0.028, hy + s * 0.005, hx + s * 0.028, hy + s * 0.06],
              fill=(30, 20, 60, 255))
    # two faint star-eyes
    for dx in (-0.012, 0.012):
        d.ellipse([hx + dx * s - 1.5, hy + s * 0.03 - 1.5,
                   hx + dx * s + 1.5, hy + s * 0.03 + 1.5],
                  fill=(180, 240, 255, 255))
    # staff in the right hand, tip glowing
    ang = lerp(0.12, -0.55, staff_raise)  # leans out, then raised
    sx = x + s * 0.13
    sy = y - s * 0.55
    tx = sx + math.sin(ang) * s * 0.55
    ty = sy - math.cos(ang) * s * 0.55
    d.line([sx, sy + s * 0.30, tx, ty], fill=INK + (255,), width=max(3, int(s * 0.02)))
    return (tx, ty)


def draw_orb(glow, d, x, y, r, t, col=GOLD):
    pulse = 1.0 + 0.18 * math.sin(t * 2.4)
    rr = r * pulse
    d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col + (235,))
    d.ellipse([x - rr * 0.45, y - rr * 0.45, x + rr * 0.45, y + rr * 0.45],
              fill=(255, 255, 240, 255))
    # halo on the glow layer
    gd = ImageDraw.Draw(glow)
    gd.ellipse([x - rr * 2.6, y - rr * 2.6, x + rr * 2.6, y + rr * 2.6],
               fill=col + (70,))


def chrome_poly(d, cx, cy, size, rot, t):
    """A floating chrome crystal: a faceted gem that slowly turns."""
    sway = math.sin(rot * 1.7 + t * 0.4) * size * 0.22
    top = (cx + sway, cy - size)
    right = (cx + size * 0.62, cy)
    bottom = (cx - sway * 0.5, cy + size)
    left = (cx - size * 0.62, cy)
    mid = (cx, cy)
    d.polygon([top, right, mid], fill=(225, 235, 250, 255))
    d.polygon([right, bottom, mid], fill=(105, 115, 150, 255))
    d.polygon([bottom, left, mid], fill=(165, 175, 205, 255))
    d.polygon([left, top, mid], fill=(195, 205, 230, 255))
    d.polygon([top, right, bottom, left], outline=(245, 250, 255, 255))
    d.line([left, right], fill=(240, 245, 255, 255), width=2)
    # glint
    gx = cx + math.cos(rot * 2 + t) * size * 0.25
    gy = cy - size * 0.4 + math.sin(rot * 2 + t) * size * 0.2
    d.ellipse([gx - 3, gy - 3, gx + 3, gy + 3], fill=(255, 255, 255, 255))


def chrome_ridge(d, y, t, col=(70, 80, 115)):
    """A low chrome ridge / horizon with a bright top edge."""
    pts = [(0, H)]
    for x in range(0, W + 1, 40):
        pts.append((x, y + math.sin(x * 0.008 + t * 0.15) * 14
                    + math.sin(x * 0.02) * 7))
    pts.append((W, H))
    d.polygon(pts, fill=col + (255,))
    # bright rim along the top edge
    prev = None
    for x in range(0, W + 1, 20):
        yy = y + math.sin(x * 0.008 + t * 0.15) * 14 + math.sin(x * 0.02) * 7
        if prev is not None:
            d.line([prev, (x, yy)], fill=(200, 220, 255, 255), width=2)
        prev = (x, yy)


def planet(img, glow, cx, cy, r, t):
    """A banded ringed planet, slowly turning, clipped to its disc."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    bands = [(255, 190, 140), (240, 150, 170), (200, 120, 200),
             (160, 110, 220), (120, 90, 200)]
    for i, col in enumerate(bands):
        y0 = cy - r + i * (2 * r / len(bands))
        y1 = y0 + (2 * r / len(bands))
        d.rectangle([cx - r, y0, cx + r, y1], fill=col + (255,))
    # night-side shadow across the disc
    d.ellipse([cx - r * 0.45, cy - r * 1.05, cx + r * 1.35, cy + r * 1.05],
              fill=(10, 8, 40, 150))
    # clip everything to the disc
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    layer.putalpha(Image.composite(layer.split()[3], Image.new("L", (W, H), 0), mask))
    img.alpha_composite(layer)
    # halo + ring on top
    gd = ImageDraw.Draw(glow)
    gd.ellipse([cx - r * 1.25, cy - r * 1.25, cx + r * 1.25, cy + r * 1.25],
               fill=(255, 170, 120, 45))
    d = ImageDraw.Draw(img)
    d.ellipse([cx - r * 1.7, cy - r * 0.28, cx + r * 1.7, cy + r * 0.28],
              outline=(255, 220, 170, 220), width=5)
    d.ellipse([cx - r * 1.55, cy - r * 0.20, cx + r * 1.55, cy + r * 0.20],
              outline=(255, 200, 150, 140), width=3)


# ---------------------------------------------------------------- scenes
BG = {}
STARS = {}


def init_assets():
    BG[0] = nebula_bg(11, (16, 10, 48), (64, 26, 110), (10, 8, 40), [
        (0.22, 0.28, 0.55, (150, 60, 160), 0.75),
        (0.78, 0.18, 0.45, (60, 120, 220), 0.6),
        (0.55, 0.55, 0.5, (220, 90, 140), 0.45),
        (0.85, 0.75, 0.4, (255, 170, 90), 0.35),
    ])
    BG[1] = nebula_bg(23, (12, 14, 55), (48, 30, 120), (8, 10, 44), [
        (0.3, 0.2, 0.5, (90, 60, 200), 0.7),
        (0.7, 0.35, 0.5, (220, 80, 150), 0.55),
        (0.5, 0.7, 0.45, (60, 180, 200), 0.4),
    ])
    BG[2] = nebula_bg(37, (20, 8, 55), (90, 30, 110), (12, 8, 44), [
        (0.5, 0.3, 0.6, (200, 70, 180), 0.8),
        (0.2, 0.6, 0.45, (70, 110, 230), 0.5),
        (0.8, 0.65, 0.4, (255, 150, 100), 0.4),
    ])
    BG[3] = nebula_bg(51, (10, 16, 60), (40, 60, 140), (8, 10, 46), [
        (0.25, 0.25, 0.5, (60, 200, 190), 0.65),
        (0.75, 0.3, 0.5, (150, 80, 230), 0.6),
        (0.5, 0.6, 0.5, (230, 100, 160), 0.5),
    ])
    BG[4] = nebula_bg(67, (24, 10, 60), (110, 40, 120), (14, 8, 48), [
        (0.5, 0.22, 0.62, (255, 170, 90), 0.85),
        (0.2, 0.45, 0.45, (200, 80, 180), 0.55),
        (0.8, 0.5, 0.45, (90, 140, 255), 0.5),
        (0.5, 0.8, 0.4, (255, 120, 150), 0.35),
    ])
    for i in range(N_SCENES):
        STARS[i] = make_stars(100 + i * 7)


def frame_scene0(t):
    """Opening: planet rising, traveller on a chrome ridge, sigil ignites."""
    img = BG[0].convert("RGBA")
    glow = glow_layer()
    draw_stars(img, STARS[0], t)
    planet(img, glow, W * 0.68, H * 0.27 - t * 2.0, 160, t)
    # a distant comet streaks across early on
    if 2.0 < t < 7.0:
        ct = (t - 2.0) / 5.0
        hx = lerp(W * 0.1, W * 0.9, ct)
        hy = lerp(H * 0.12, H * 0.30, ct)
        gd = ImageDraw.Draw(glow)
        for k in range(14):
            kk = k / 14
            gd.ellipse([hx - kk * 130 - 3, hy + kk * 42 - 3,
                        hx - kk * 130 + 3, hy + kk * 42 + 3],
                       fill=(255, 240, 200, int(120 * (1 - kk))))
        d = ImageDraw.Draw(img)
        d.ellipse([hx - 5, hy - 5, hx + 5, hy + 5], fill=(255, 250, 230, 255))
    # the sigil ignites above the ridge early, so the opening grabs
    sig = min(1.0, max(0.0, (t - 1.0) / 3.5))
    if sig > 0:
        gl = glow_layer()
        gd = ImageDraw.Draw(gl)
        draw_sigil(gd, W * 0.5, H * 0.42, 95, t * 0.35, CYAN, alpha=int(230 * sig))
        apply_glow(img, gl, blur=14)
        d = ImageDraw.Draw(img)
        draw_sigil(d, W * 0.5, H * 0.42, 95, t * 0.35, CYAN, alpha=int(230 * sig))
    d = ImageDraw.Draw(img)
    chrome_ridge(d, H * 0.86, t)
    # traveller, small, centre-left, staff planted, rim-lit by the sigil
    tx = W * 0.34
    ty = H * 0.86 + math.sin(tx * 0.008) * 14
    tip = draw_traveller(d, tx, ty, 190, staff_raise=0.0)
    draw_orb(glow, d, tip[0], tip[1], 13, t)
    apply_glow(img, glow, blur=12)
    return img


def frame_scene1(t):
    """The walk: chrome plain, floating polyhedra, a comet overhead."""
    img = BG[1].convert("RGBA")
    glow = glow_layer()
    draw_stars(img, STARS[1], t)
    # three drifting chrome polyhedra
    for (bx, by, sz, sp, ph) in ((0.22, 0.24, 46, 0.22, 0.0),
                                 (0.72, 0.16, 62, 0.16, 2.0),
                                 (0.55, 0.38, 34, 0.28, 4.0)):
        cx = W * bx + math.sin(t * sp + ph) * 26
        cy = H * by + math.sin(t * sp * 1.3 + ph) * 18
        d = ImageDraw.Draw(img)
        chrome_poly(d, cx, cy, sz, t * sp + ph, t)
    # comet
    ct = (t % 8.0) / 8.0
    hx = lerp(W * 0.05, W * 0.95, ct)
    hy = lerp(H * 0.10, H * 0.24, ct)
    gd = ImageDraw.Draw(glow)
    for k in range(16):
        kk = k / 16
        gd.ellipse([hx - kk * 150 - 3, hy + kk * 50 - 3,
                    hx - kk * 150 + 3, hy + kk * 50 + 3],
                   fill=(255, 240, 200, int(170 * (1 - kk))))
    d = ImageDraw.Draw(img)
    d.ellipse([hx - 5, hy - 5, hx + 5, hy + 5], fill=(255, 250, 230, 255))
    # ground + walking traveller, moving left to right across the scene
    chrome_ridge(d, H * 0.88, t)
    wx = lerp(W * 0.18, W * 0.78, t / SCENE_LEN)
    bob = abs(math.sin(t * 3.0)) * 4
    tip = draw_traveller(d, wx, H * 0.88 + 6 - bob, 210, staff_raise=0.15)
    draw_orb(glow, d, tip[0], tip[1], 14, t)
    apply_glow(img, glow, blur=12)
    return img


def frame_scene2(t):
    """The portal: a ring of runes opens, the traveller raises the staff."""
    img = BG[2].convert("RGBA")
    glow = glow_layer()
    draw_stars(img, STARS[2], t)
    # portal ring grows and brightens
    pr = lerp(60, 210, min(1.0, t / 7.0))
    pa = int(lerp(90, 245, min(1.0, t / 7.0)))
    gl = glow_layer()
    gd = ImageDraw.Draw(gl)
    draw_sigil(gd, W * 0.5, H * 0.38, pr, t * 0.25, MAGENTA, alpha=pa)
    draw_sigil(gd, W * 0.5, H * 0.38, pr * 0.55, -t * 0.4, GOLD, alpha=pa)
    apply_glow(img, gl, blur=16)
    d = ImageDraw.Draw(img)
    draw_sigil(d, W * 0.5, H * 0.38, pr, t * 0.25, MAGENTA, alpha=pa)
    draw_sigil(d, W * 0.5, H * 0.38, pr * 0.55, -t * 0.4, GOLD, alpha=pa)
    # light burst as the staff rises
    burst = max(0.0, math.sin(min(1.0, max(0.0, (t - 7.0) / 3.0)) * math.pi))
    if burst > 0:
        flash = Image.new("RGBA", (W, H), (255, 240, 220, int(60 * burst)))
        img.alpha_composite(flash)
    chrome_ridge(d, H * 0.88, t)
    raise_amt = min(1.0, max(0.0, (t - 5.0) / 4.0))
    tip = draw_traveller(d, W * 0.5, H * 0.88 + 6, 230,
                         staff_raise=raise_amt)
    draw_orb(glow, d, tip[0], tip[1], int(lerp(14, 30, raise_amt)), t)
    apply_glow(img, glow, blur=12)
    return img


def frame_scene3(t):
    """The star bridge: aurora ribbons, chrome pyramids, crossing the sky."""
    img = BG[3].convert("RGBA")
    glow = glow_layer()
    draw_stars(img, STARS[3], t)
    # aurora ribbons: drawn on the image and on the glow layer so they read
    gl = glow_layer()
    gd = ImageDraw.Draw(gl)
    d = ImageDraw.Draw(img)
    for (base_y, amp, col, ph) in ((H * 0.22, 46, (90, 230, 200), 0.0),
                                   (H * 0.30, 60, (200, 110, 255), 1.4),
                                   (H * 0.16, 34, (255, 140, 190), 2.6)):
        pts = []
        for x in range(0, W + 1, 24):
            y = base_y + math.sin(x * 0.008 + t * 0.5 + ph) * amp
            pts.append((x, y))
        gd.line(pts, fill=col + (110,), width=18)
        d.line(pts, fill=col + (150,), width=5)
    apply_glow(img, gl, blur=18)
    # chrome pyramids on the far horizon
    d = ImageDraw.Draw(img)
    for (px, ps) in ((0.16, 120), (0.5, 170), (0.84, 100)):
        cx = W * px
        base = H * 0.82
        d.polygon([(cx - ps, base), (cx + ps, base), (cx, base - ps * 1.1)],
                  fill=(150, 160, 195, 255))
        d.polygon([(cx, base - ps * 1.1), (cx + ps, base), (cx, base)],
                  fill=(80, 90, 130, 255))
        d.line([(cx - ps, base), (cx, base - ps * 1.1), (cx + ps, base)],
               fill=(230, 240, 255, 255), width=2)
    # the star bridge: a glowing path with stepping dots, rising across
    prog = min(1.0, t / SCENE_LEN)
    path_pts = [(lerp(W * 0.12, W * 0.88, k / 8),
                 lerp(H * 0.86, H * 0.34, k / 8)) for k in range(9)]
    gd = ImageDraw.Draw(glow)
    gd.line(path_pts, fill=CYAN + (70,), width=10)
    apply_glow(img, glow, blur=10)
    d.line(path_pts, fill=(160, 230, 255, 160), width=3)
    for k in range(9):
        kk = k / 8
        if kk > prog + 0.12:
            break
        bx = lerp(W * 0.12, W * 0.88, kk)
        by = lerp(H * 0.86, H * 0.34, kk)
        r = lerp(16, 7, kk)
        a = int(200 * (0.6 + 0.4 * math.sin(t * 2 + k)))
        gd.ellipse([bx - r * 2.2, by - r * 2.2, bx + r * 2.2, by + r * 2.2],
                   fill=CYAN + (60,))
        d.ellipse([bx - r, by - r, bx + r, by + r], fill=(230, 250, 255, a))
    # traveller mid-crossing, staff forward
    wx = lerp(W * 0.12, W * 0.88, prog)
    wy = lerp(H * 0.86, H * 0.34, prog)
    tip = draw_traveller(d, wx, wy, 170, staff_raise=0.35)
    draw_orb(glow, d, tip[0], tip[1], 13, t)
    apply_glow(img, glow, blur=12)
    return img


def frame_scene4(t):
    """Finale: the great sigil, the rising sun, the traveller remembered."""
    img = BG[4].convert("RGBA")
    glow = glow_layer()
    draw_stars(img, STARS[4], t)
    # rising sun disc behind the great sigil, larger so its golden rim shows
    sun_y = lerp(H * 0.52, H * 0.34, min(1.0, t / 9.0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([W * 0.5 - 210, sun_y - 210, W * 0.5 + 210, sun_y + 210],
               fill=(255, 190, 110, 90))
    d = ImageDraw.Draw(img)
    d.ellipse([W * 0.5 - 185, sun_y - 185, W * 0.5 + 185, sun_y + 185],
              fill=(255, 215, 140, 255))
    d.ellipse([W * 0.5 - 155, sun_y - 155, W * 0.5 + 155, sun_y + 155],
              fill=(255, 240, 190, 255))
    # the great sigil, flaring in magenta and cyan so it reads against the sun
    flare = min(1.0, max(0.0, (t - 4.0) / 5.0))
    gl = glow_layer()
    gd = ImageDraw.Draw(gl)
    draw_sigil(gd, W * 0.5, H * 0.36, 150, t * 0.2, MAGENTA,
               alpha=int(lerp(170, 255, flare)))
    draw_sigil(gd, W * 0.5, H * 0.36, 95, -t * 0.3, CYAN,
               alpha=int(lerp(150, 255, flare)))
    apply_glow(img, gl, blur=16)
    d = ImageDraw.Draw(img)
    draw_sigil(d, W * 0.5, H * 0.36, 150, t * 0.2, MAGENTA,
               alpha=int(lerp(170, 255, flare)))
    draw_sigil(d, W * 0.5, H * 0.36, 95, -t * 0.3, CYAN,
               alpha=int(lerp(150, 255, flare)))
    # golden light wash as the finale lands
    if flare > 0:
        wash = Image.new("RGBA", (W, H), (255, 210, 130, int(26 * flare)))
        img.alpha_composite(wash)
    chrome_ridge(d, H * 0.88, t)
    # the traveller, large in the foreground, staff raised high
    tip = draw_traveller(d, W * 0.5, H * 0.88 + 6, 330, staff_raise=1.0)
    draw_orb(glow, d, tip[0], tip[1], int(lerp(18, 34, flare)), t)
    apply_glow(img, glow, blur=14)
    return img


SCENES = [frame_scene0, frame_scene1, frame_scene2, frame_scene3, frame_scene4]


def render_frame(global_t):
    """One frame at global time t (seconds), with 1 s crossfades."""
    idx = min(N_SCENES - 1, int(global_t // SCENE_LEN))
    local = global_t - idx * SCENE_LEN
    img = SCENES[idx](local)
    # crossfade into the next scene during its first second
    if idx < N_SCENES - 1 and local < 1.0:
        prev = SCENES[idx](SCENE_LEN - 1.0 + local)
        img = Image.blend(prev, img, local)
    # gentle vignette so the frame reads as finished, not flat
    vig = Image.new("L", (W, H), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-W * 0.25, -H * 0.2, W * 1.25, H * 1.2], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(120))
    black = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    img = Image.composite(img, black, vig)
    return img.convert("RGB")


# ---------------------------------------------------------------- audio

def synth_audio(path):
    sr = 44100
    n = int(DUR * sr)
    t = np.arange(n) / sr
    out = np.zeros(n)

    def chord(freqs, start, length):
        seg = np.zeros(n)
        i0 = int(start * sr)
        i1 = min(n, int((start + length) * sr))
        tt = t[i0:i1] - start
        env = np.minimum(1.0, tt / 2.5) * np.minimum(
            1.0, np.maximum(0.0, (length - tt) / 2.5))
        env = env ** 1.5
        sig = np.zeros(i1 - i0)
        for f in freqs:
            sig += (np.sin(2 * np.pi * f * tt)
                    + 0.35 * np.sin(2 * np.pi * f * 2.0 * tt + 0.4)
                    + 0.12 * np.sin(2 * np.pi * f * 3.01 * tt))
            sig += 0.25 * np.sin(2 * np.pi * f * 1.005 * tt)  # slow detune shimmer
        seg[i0:i1] = sig * env * 0.16
        return seg

    # Am9 - Fmaj7 - Cmaj7 - G6, one chord per 15 s
    out += chord([110.0, 130.81, 164.81, 196.0, 246.94], 0, 16)
    out += chord([87.31, 110.0, 130.81, 164.81], 15, 16)
    out += chord([130.81, 164.81, 196.0, 246.94], 30, 16)
    out += chord([98.0, 123.47, 146.83, 164.81, 196.0], 45, 16)
    # low drone
    out += 0.10 * np.sin(2 * np.pi * 55.0 * t) * np.minimum(1, t / 3)
    # pentatonic arpeggio with a simple echo
    scale = [220.0, 261.63, 293.66, 329.63, 392.0, 440.0, 523.25]
    arp = np.zeros(n)
    rng = random.Random(7)
    step = 0
    while step * 0.45 < DUR:
        f = scale[rng.randrange(len(scale))]
        s0 = int(step * 0.45 * sr)
        ln = int(1.4 * sr)
        e = min(n - s0, ln)
        tt = np.arange(e) / sr
        note = (np.sin(2 * np.pi * f * tt)
                + 0.4 * np.sin(2 * np.pi * f * 2 * tt)) * np.exp(-tt * 2.2)
        arp[s0:s0 + e] += note * 0.11
        step += 1
    # two echo taps
    for delay, gain in ((0.45, 0.45), (0.90, 0.2)):
        d = int(delay * sr)
        arp[d:] += arp[:-d] * gain
    out += arp
    # soft wind bed: smoothed noise, slow swell
    rngn = np.random.RandomState(3)
    noise = rngn.randn(n)
    k = 2205
    kernel = np.ones(k) / k
    wind = np.convolve(noise, kernel, mode="same")
    wind = wind / (np.max(np.abs(wind)) + 1e-9)
    out += wind * 0.05 * (0.6 + 0.4 * np.sin(2 * np.pi * t / 30.0))
    # normalise and write stereo
    peak = np.max(np.abs(out)) or 1.0
    out = (out / peak * 0.85)
    pcm = (out * 32767).astype(np.int16)
    stereo = np.repeat(pcm[:, None], 2, axis=1)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(stereo.tobytes())
    return path


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--still", type=float, default=None)
    ap.add_argument("--out", default="video.mp4")
    args = ap.parse_args()

    init_assets()

    if args.still is not None:
        img = render_frame(args.still)
        img.save("preview-still.png")
        print("wrote preview-still.png at t=%.2f" % args.still)
        return

    if args.preview:
        os.makedirs("preview", exist_ok=True)
        for tt in (3.75, 11.25, 18.75, 26.25, 33.75, 41.25, 48.75, 56.25):
            render_frame(tt).save("preview/still-%05.2f.png" % tt)
            print("preview t=%.2f" % tt)
        return

    audio = synth_audio("audio.wav")
    print("audio written:", audio)

    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-i", "audio.wav",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
           "-preset", "medium",
           "-c:a", "aac", "-b:a", "160k",
           "-shortest", args.out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(NFRAMES):
        img = render_frame(f / FPS)
        try:
            proc.stdin.write(img.tobytes())
        except BrokenPipeError:
            break
        if f % 240 == 0:
            print("frame %d/%d (%.0fs)" % (f, NFRAMES, f / FPS), flush=True)
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        sys.exit("ffmpeg failed with code %d" % proc.returncode)
    print("wrote", args.out)


if __name__ == "__main__":
    main()
