"""Generates the stage 2 scenery: Kurayama Temple, a mountain shrine at night.

Run from the repo root:  python tools/gen_temple.py
Writes assets/images/temple/background_wide.png (1504x576: the 1024-wide arena plus 240 px of scenery each side) and assets/images/temple/lantern.png
(6-frame stone lantern with a flickering flame).

The scene is painted at half resolution (512x288) with ordered dithering, then scaled 2x,
so it sits alongside the stage 1 forest. The fighters stand on y=241 (482 on screen).
"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw

W, H = 512, 288
# Extra scenery on each side (half-res px) so the stage can fill wide screens: the scene is
# painted in the same coordinates as before (0..W is the arena) on a canvas OX wider each side.
OX = 120
WF = W + 2 * OX
GROUND = 241
OUT = os.path.join('assets', 'images', 'temple')
rng = np.random.default_rng(7)

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float)


class FillDraw:
    """ImageDraw wrapper whose shapes default to filled white (masks). Coordinates are scene
    coordinates; they are shifted by OX into the wider canvas."""
    def __init__(self, img):
        self.d = ImageDraw.Draw(img)

    def __getattr__(self, name):
        fn = getattr(self.d, name)

        def call(xy, *args, **kw):
            kw.setdefault('fill', 255)
            return fn(shift_xy(xy), *args, **kw)
        return call


def shift_xy(a):
    """move x coordinates (every even entry of a flat list, or the x of each point) by OX"""
    if isinstance(a, (list, tuple)):
        if a and all(isinstance(v, (int, float, np.integer, np.floating)) for v in a):
            return type(a)(v + OX if i % 2 == 0 else v for i, v in enumerate(a))
        return type(a)(shift_xy(v) for v in a)
    return a


class Canvas:
    def __init__(self):
        self.a = np.zeros((H, WF, 3), dtype=float)
        ys, xs = np.mgrid[0:H, 0:WF]
        self.ys, self.xs = ys, xs - OX   # scene x (negative in the left margin)
        self.col = xs                    # canvas column, for indexing per-column arrays
        self.th = BAYER[ys % 4, xs % 4]

    def px(self, y, x, color):
        if -OX <= x < W + OX:
            self.a[y, x + OX] = color

    def mask_from(self, draw_fn):
        m = Image.new('L', (WF, H), 0)
        draw_fn(FillDraw(m))
        return np.array(m) > 0

    def fill(self, mask, color):
        self.a[mask] = hexc(color) if isinstance(color, str) else color

    def blend(self, mask, color, alpha):
        """dithered blend: a pixel takes the colour where alpha beats the Bayer threshold"""
        c = hexc(color)
        sel = mask & (alpha > self.th)
        self.a[sel] = c

    def gradient(self, y0, y1, colors, mask=None):
        """vertical dithered gradient through a list of colours"""
        cols = [hexc(c) for c in colors]
        n = len(cols) - 1
        t = np.clip((self.ys - y0) / max(1, (y1 - y0)), 0, 1) * n
        idx = np.floor(t).astype(int)
        frac = t - idx
        idx2 = np.where(frac > self.th, np.minimum(idx + 1, n), idx)
        out = np.stack(cols)[idx2]
        sel = (self.ys >= y0) & (self.ys < y1)
        if mask is not None:
            sel &= mask
        self.a[sel] = out[sel]


cv = Canvas()

# ---------------------------------------------------------------- sky
cv.gradient(0, 230, ['#1f1a33', '#2a2442', '#3a3156', '#4d416c', '#615283', '#76669a'])
# stars
for _ in range(130):
    x, y = rng.integers(-OX, W + OX), rng.integers(0, 130)
    b = rng.choice(['#8f86b8', '#b6b0d8', '#e6e2f6'], p=[0.55, 0.3, 0.15])
    cv.px(y, x, hexc(b))

# moon with a dithered halo
MX, MY, MR = 256, 74, 30
d = np.hypot(cv.xs - MX, cv.ys - MY)
for r, col, a in ((MR + 34, '#6f6294', 0.5), (MR + 20, '#83769f', 0.55), (MR + 9, '#9b90b6', 0.6)):
    cv.blend(d < r, col, np.full(d.shape, a) * np.clip((r - d) / 12, 0, 1))
cv.fill(d < MR, '#efe7d2')
cv.fill((d < MR) & (cv.xs - MX + cv.ys - MY > MR * 0.9), '#d9cfb8')     # terminator shading
for cx, cy, cr in ((-9, -8, 6), (8, 5, 8), (-6, 12, 4), (12, -12, 3), (-16, 4, 3)):
    cv.fill(np.hypot(cv.xs - MX - cx, cv.ys - MY - cy) < cr, '#d2c7b0')
# a thin cloud drifting across the moon
for y0, x0, x1 in ((80, 196, 330), (84, 212, 300), (60, 300, 380), (64, 310, 352)):
    cv.fill((cv.ys >= y0) & (cv.ys < y0 + 3) & (cv.xs >= x0) & (cv.xs < x1), '#8c7fab')
    cv.fill((cv.ys == y0) & (cv.xs >= x0 + 6) & (cv.xs < x1 - 6), '#a79cc2')


# ---------------------------------------------------------------- mountains
def ridge(base, amp, seed, rough):
    r = np.random.default_rng(seed)
    xs = np.arange(WF) - OX
    y = np.full(WF, float(base))
    for k, f in enumerate((1 / 170, 1 / 83, 1 / 37, 1 / 15)):
        y -= amp * (0.55 ** k) * np.sin(xs * f * 2 * math.pi + r.uniform(0, 6.28))
    y += r.normal(0, rough, WF).cumsum() * 0.0
    jag = r.integers(-1, 2, WF).cumsum()
    jag = jag - np.convolve(jag, np.ones(9) / 9, mode='same')
    return y + jag * rough


far = ridge(150, 26, 1, 1.0)
cv.fill(cv.ys > far[cv.col], '#5a4f7e')
# snow on the far peaks
cv.fill((cv.ys > far[cv.col]) & (cv.ys < far[cv.col] + 5) & (far[cv.col] < 140), '#8d84b0')
mid = ridge(178, 18, 2, 1.0)
cv.fill(cv.ys > mid[cv.col], '#463d66')
cv.fill((cv.ys > mid[cv.col]) & (cv.ys < mid[cv.col] + 2), '#5d5383')
# cedar forest line on the near slope
cedar = np.full(WF, 205.0)
for x0 in range(-OX - 6, W + OX + 6, 5):
    h = rng.uniform(10, 22)
    for x in range(max(-OX, x0 - 4), min(W + OX, x0 + 5)):
        cedar[x + OX] = min(cedar[x + OX], 205 - h + abs(x - x0) * h / 4.5)
cv.fill(cv.ys > cedar[cv.col], '#352d50')
# mist bands
fog = (cv.ys > 170) & (cv.ys < 215)
cv.blend(fog, '#8f8bc0', np.clip(1 - np.abs(cv.ys - 196) / 22, 0, 1) * 0.6)
fog2 = (cv.ys > 130) & (cv.ys < 175)
cv.blend(fog2, '#7d74a6', np.clip(1 - np.abs(cv.ys - 160) / 16, 0, 1) * 0.45)


# ---------------------------------------------------------------- pagoda (left, mid distance)
def pagoda(cx, base):
    body, roof, edge, glow = '#30284a', '#241d38', '#6d5f93', '#e0a85a'
    y = base
    for i in range(5):
        bw = 30 - i * 4
        bh = 13 - i
        rw = bw + 22 - i * 2
        cv.fill(cv.mask_from(lambda d: d.rectangle([cx - bw // 2, y - bh, cx + bw // 2, y])), body)
        if i < 3:
            cv.fill(cv.mask_from(lambda d: d.rectangle([cx - 2, y - bh + 4, cx + 1, y - 3])), glow)
        y -= bh
        # roof with upturned eaves
        rm = cv.mask_from(lambda d: d.polygon([(cx - rw // 2 - 2, y - 4), (cx - rw // 2 + 4, y + 1),
                                               (cx + rw // 2 - 4, y + 1), (cx + rw // 2 + 2, y - 4),
                                               (cx + bw // 2 - 2, y - 8), (cx - bw // 2 + 2, y - 8)]))
        cv.fill(rm, roof)
        cv.fill(cv.mask_from(lambda d: d.line([(cx - rw // 2 - 2, y - 4), (cx - bw // 2 + 2, y - 8)], width=1)), edge)
        cv.fill(cv.mask_from(lambda d: d.line([(cx - rw // 2 + 4, y + 1), (cx + rw // 2 - 4, y + 1)], width=1)), '#18132a')
        y -= 8
    # spire with rings
    cv.fill(cv.mask_from(lambda d: d.rectangle([cx - 1, y - 24, cx, y])), '#3f3560')
    for k in range(6):
        cv.fill(cv.mask_from(lambda d: d.rectangle([cx - 3, y - 6 - k * 3, cx + 2, y - 6 - k * 3])), '#6d5f93')
    cv.fill(cv.mask_from(lambda d: d.ellipse([cx - 2, y - 28, cx + 1, y - 24])), '#8a7cb0')


pagoda(108, 222)


# ---------------------------------------------------------------- temple hall (right)
def hall():
    x0, x1, base = 352, 640, 228   # runs off the right edge of the widest screens
    top = 186
    # building body
    cv.fill(cv.mask_from(lambda d: d.rectangle([x0, top, x1, base])), '#2c2338')
    # glowing shoji screens between vermilion pillars
    for px in range(x0 + 4, x1, 24):
        cv.fill(cv.mask_from(lambda d: d.rectangle([px + 5, top + 8, px + 20, base - 4])), '#d59a52')
        for gy in range(top + 12, base - 4, 6):
            cv.fill(cv.mask_from(lambda d: d.line([(px + 5, gy), (px + 20, gy)])), '#9a6532')
        cv.fill(cv.mask_from(lambda d: d.line([(px + 12, top + 8), (px + 12, base - 4)])), '#9a6532')
        cv.fill(cv.mask_from(lambda d: d.rectangle([px, top, px + 4, base])), '#8f2c35')
        cv.fill(cv.mask_from(lambda d: d.line([(px, top), (px, base)])), '#b8484a')
    # veranda
    cv.fill(cv.mask_from(lambda d: d.rectangle([x0 - 6, base - 2, x1, base + 2])), '#3a2c3c')
    cv.fill(cv.mask_from(lambda d: d.line([(x0 - 6, base - 2), (x1, base - 2)])), '#5e4a5e')
    # great curved roof
    pts = [(x0 - 26, top + 2)]
    for i in range(11):
        t = i / 10
        pts.append((x0 - 18 + t * 70, top - 4 - 38 * (t ** 0.75)))
    pts += [(x1 + 10, top - 46), (x1 + 10, top + 2)]
    roof = cv.mask_from(lambda d: d.polygon(pts))
    cv.fill(roof, '#231c33')
    for k in range(5, 46, 5):  # tile courses
        cv.fill(roof & (cv.ys == top - k) & (cv.xs > x0 - 10 + k * 0.9), '#2f2645')
    cv.fill(cv.mask_from(lambda d: d.line(pts[:12], width=2)), '#6a5a8e')   # moonlit edge
    cv.fill(cv.mask_from(lambda d: d.line([(x0 - 26, top + 2), (x1 + 10, top + 2)], width=2)), '#16111f')
    # ridge ornament
    cv.fill(cv.mask_from(lambda d: d.polygon([(x0 + 48, top - 46), (x0 + 52, top - 56), (x0 + 58, top - 46)])), '#231c33')
    # warm light spilling on the veranda
    spill = (cv.ys > base - 3) & (cv.ys < base + 12) & (cv.xs > x0) & (cv.xs < W + OX)
    cv.blend(spill, '#7a5a5a', np.clip(1 - (cv.ys - base) / 12, 0, 1) * 0.5)


hall()


# ---------------------------------------------------------------- torii gate framing the moon
def torii(cx, base):
    red, shade, lit, black = '#a8343c', '#6c1f2c', '#cf5a54', '#1d1626'
    half = 50
    for px in (cx - half, cx + half):
        cv.fill(cv.mask_from(lambda d: d.polygon([(px - 4, base), (px + 4, base), (px + 3, base - 96), (px - 3, base - 96)])), red)
        cv.fill(cv.mask_from(lambda d: d.polygon([(px + 1, base), (px + 4, base), (px + 3, base - 96), (px + 1, base - 96)])), shade)
        cv.fill(cv.mask_from(lambda d: d.line([(px - 3, base - 2), (px - 3, base - 94)])), lit)
        cv.fill(cv.mask_from(lambda d: d.rectangle([px - 6, base - 6, px + 6, base])), black)   # stone footings
    # nuki (tie beam)
    cv.fill(cv.mask_from(lambda d: d.rectangle([cx - half - 10, base - 80, cx + half + 10, base - 75])), red)
    cv.fill(cv.mask_from(lambda d: d.line([(cx - half - 10, base - 75), (cx + half + 10, base - 75)])), shade)
    # name plaque
    cv.fill(cv.mask_from(lambda d: d.rectangle([cx - 6, base - 94, cx + 6, base - 81])), black)
    cv.fill(cv.mask_from(lambda d: d.rectangle([cx - 4, base - 92, cx + 4, base - 83])), '#c9a24a')
    # kasagi (curved top beam) with black cap
    pts_top, pts_bot = [], []
    for i in range(21):
        t = i / 20
        x = cx - half - 22 + t * (2 * half + 44)
        lift = 9 * (abs(t - 0.5) * 2) ** 3
        pts_top.append((x, base - 104 - lift))
        pts_bot.append((x, base - 97 - lift * 0.7))
    cv.fill(cv.mask_from(lambda d: d.polygon(pts_top + pts_bot[::-1])), red)
    cv.fill(cv.mask_from(lambda d: d.line(pts_bot, width=1)), shade)
    cap = [(x, y - 4) for x, y in pts_top]
    cv.fill(cv.mask_from(lambda d: d.polygon(cap + pts_top[::-1])), black)
    cv.fill(cv.mask_from(lambda d: d.line(cap, width=1)), '#4a3e5c')


# ---------------------------------------------------------------- tamagaki (sacred fence)
def fence(x0, x1, base):
    red, shade, dark = '#8d2d36', '#5e1d29', '#1d1626'
    cv.fill(cv.mask_from(lambda d: d.rectangle([x0, base - 17, x1, base - 14])), red)
    cv.fill(cv.mask_from(lambda d: d.line([(x0, base - 14), (x1, base - 14)])), shade)
    cv.fill(cv.mask_from(lambda d: d.rectangle([x0, base - 7, x1, base - 5])), red)
    for px in range(x0, x1 + 1, 4):
        cv.fill(cv.mask_from(lambda d: d.rectangle([px, base - 13, px + 1, base])), '#5c4a5c' if px % 8 else '#463848')
    for px in range(x0, x1 + 1, 32):
        cv.fill(cv.mask_from(lambda d: d.polygon([(px - 2, base), (px + 2, base), (px + 2, base - 20), (px, base - 22), (px - 2, base - 20)])), red)
        cv.fill(cv.mask_from(lambda d: d.line([(px - 2, base - 20), (px, base - 22)])), dark)


fence(150, 196, 233)
fence(316, 348, 233)
fence(-112, -36, 233)
torii(256, 233)


# ---------------------------------------------------------------- sakura tree (left foreground)
def sakura():
    trunk = cv.mask_from(lambda d: (
        d.polygon([(22, GROUND), (44, GROUND), (40, 200), (46, 150), (40, 120), (32, 122), (36, 150), (28, 200)]),
        d.line([(40, 130), (70, 96), (96, 86)], width=5),
        d.line([(36, 140), (14, 104), (4, 92)], width=4),
        d.line([(44, 120), (52, 70)], width=4),
        d.line([(66, 100), (80, 120)], width=3),
    ))
    cv.fill(trunk, '#3b2a3a')
    cv.fill(trunk & ~np.roll(trunk, -2, axis=1), '#5a4252')   # lit side
    cv.fill(trunk & ~np.roll(trunk, 2, axis=1), '#271b29')
    blobs = [(10, 80, 22), (40, 58, 26), (72, 70, 24), (100, 80, 18), (24, 100, 14), (60, 40, 18),
             (88, 104, 12), (-6, 104, 16), (118, 92, 10), (34, 30, 14), (82, 46, 14)]
    shades = ['#5e3560', '#8e4f80', '#c27aab', '#e2a6cf', '#f4cde4']
    for bx, by, br in blobs:
        d = np.hypot(cv.xs - bx, (cv.ys - by) * 1.15)
        n = rng.normal(0, 1.4, d.shape)
        body = d + n < br
        cv.fill(body, shades[0])
        # light from the moon (upper right): shift the bright core toward it
        d2 = np.hypot(cv.xs - bx - br * 0.25, (cv.ys - by + br * 0.3) * 1.15)
        for k, s in enumerate(shades[1:], start=1):
            core = body & (d2 + n * 1.3 < br * (1 - k * 0.2))
            cv.fill(core, s)
    # little clumps hanging below the canopy
    for _ in range(40):
        x, y = rng.integers(-4, 128), rng.integers(92, 128)
        if rng.random() < 0.6:
            cv.fill(np.hypot(cv.xs - x, cv.ys - y) < rng.uniform(1.5, 3), rng.choice(shades[1:4]))


sakura()


# ---------------------------------------------------------------- courtyard ground
cv.gradient(228, GROUND - 1, ['#5b5372', '#6e6688', '#7d7598'])     # raked gravel
for y in range(230, GROUND - 1, 3):                                   # rake lines
    cv.fill((cv.ys == y) & ((cv.xs + y * 3) % 11 < 8), '#8b84a6')
# stone curb (fighters stand on its top edge)
cv.fill((cv.ys >= GROUND - 1) & (cv.ys < GROUND + 7), '#3c3448')
x = -OX
while x < W + OX:
    w = int(rng.integers(9, 18))
    cv.fill(cv.mask_from(lambda d: d.rounded_rectangle([x + 1, GROUND - 1, x + w - 1, GROUND + 5], radius=2)), '#9f97b2')
    cv.fill(cv.mask_from(lambda d: d.line([(x + 2, GROUND - 1), (x + w - 3, GROUND - 1)])), '#c4bed2')
    cv.fill(cv.mask_from(lambda d: d.line([(x + 2, GROUND + 5), (x + w - 2, GROUND + 5)])), '#6e6684')
    x += w
# packed earth
cv.gradient(GROUND + 7, H, ['#2e2232', '#251b29', '#1b1420'])
for _ in range(380):
    x, y = rng.integers(-OX, W + OX), rng.integers(GROUND + 9, H)
    cv.px(y, x, hexc(rng.choice(['#3a2c3e', '#16101a', '#433446'])))
# fallen petals on the gravel
for _ in range(70):
    x, y = rng.integers(0, 260), rng.integers(229, GROUND - 1)
    if rng.random() < 0.8 - x / 400:
        cv.px(y, x, hexc(rng.choice(['#e2a6cf', '#c27aab', '#f4cde4'])))


# ---------------------------------------------------------------- write out
os.makedirs(OUT, exist_ok=True)
img = Image.fromarray(np.clip(cv.a, 0, 255).astype(np.uint8), 'RGB')
img.resize((WF * 2, H * 2), Image.NEAREST).save(os.path.join(OUT, 'background_wide.png'))


# ---------------------------------------------------------------- stone lantern (toro), 6 frames
def lantern_frame(i):
    fw, fh = 40, 64
    a = np.zeros((fh, fw, 4), dtype=np.uint8)
    im = Image.fromarray(a, 'RGBA')
    d = ImageDraw.Draw(im)
    cx = fw // 2
    flick = [0, 1, 2, 1, 0, -1][i]
    # glow halo (drawn first, soft dithered)
    ys, xs = np.mgrid[0:fh, 0:fw]
    dist = np.hypot(xs - cx, (ys - 30) * 1.1)
    r = 17 + flick
    glow = (dist < r) & (BAYER[ys % 4, xs % 4] < np.clip((r - dist) / r, 0, 1) * 0.55)
    arr = np.array(im)
    arr[glow] = (255, 178, 92, 90)
    im = Image.fromarray(arr, 'RGBA')
    d = ImageDraw.Draw(im)
    stone, dark, lit, line = (112, 104, 130, 255), (70, 64, 88, 255), (150, 144, 170, 255), (24, 18, 30, 255)
    # pedestal & post
    d.rectangle([cx - 9, fh - 5, cx + 9, fh - 1], fill=stone, outline=line)
    d.rectangle([cx - 3, fh - 22, cx + 3, fh - 5], fill=stone, outline=line)
    d.line([(cx + 2, fh - 21), (cx + 2, fh - 6)], fill=dark)
    d.rectangle([cx - 8, fh - 26, cx + 8, fh - 22], fill=stone, outline=line)
    # fire box with lit window
    d.rectangle([cx - 7, fh - 38, cx + 7, fh - 26], fill=stone, outline=line)
    d.rectangle([cx - 4, fh - 36, cx + 4, fh - 28], fill=(255, 196, 96, 255) if flick >= 0 else (240, 170, 80, 255))
    d.rectangle([cx - 2, fh - 34 - max(0, flick), cx + 1, fh - 29], fill=(255, 240, 180, 255))
    d.line([(cx, fh - 36), (cx, fh - 28)], fill=line)
    # kasa roof with upturned corners
    d.polygon([(cx - 13, fh - 38), (cx + 13, fh - 38), (cx + 9, fh - 42), (cx + 3, fh - 48), (cx - 3, fh - 48), (cx - 9, fh - 42)],
              fill=stone, outline=line)
    d.line([(cx - 11, fh - 39), (cx + 11, fh - 39)], fill=dark)
    d.line([(cx - 8, fh - 42), (cx - 3, fh - 47)], fill=lit)
    # hoju finial
    d.ellipse([cx - 3, fh - 54, cx + 3, fh - 48], fill=stone, outline=line)
    d.point([(cx - 1, fh - 52)], fill=lit)
    # warm light on the stone below the window
    d.line([(cx - 6, fh - 25), (cx + 6, fh - 25)], fill=(186, 140, 120, 255))
    return im


frames = [lantern_frame(i) for i in range(6)]
sheet = Image.new('RGBA', (40 * 6, 64), (0, 0, 0, 0))
for i, f in enumerate(frames):
    sheet.paste(f, (i * 40, 0))
sheet.save(os.path.join(OUT, 'lantern.png'))
print('ok')
