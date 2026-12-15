"""Generates the stage 3 scenery: Kurogane Forge, the Iron Dragon's mountain fortress at dusk.

Run from the repo root:  python tools/gen_forge.py
Writes assets/images/forge/background_wide.png (1504x576: the 1024-wide arena plus 240 px of scenery each side), assets/images/forge/brazier.png
(6-frame iron fire basket) and assets/images/forge/furnace.png (6-frame furnace mouth).

Painted the same way as the temple (tools/gen_temple.py): at half resolution (512x288) with
ordered dithering, then scaled 2x. The fighters stand on y=241 (482 on screen).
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
OUT = os.path.join('assets', 'images', 'forge')
rng = np.random.default_rng(11)

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0

# furnace mouth, in half-resolution scene coordinates (the animated sprite is laid over it)
FURNACE = (436, 196, 470, 222)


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

    def mask(self, draw_fn):
        m = Image.new('L', (WF, H), 0)
        draw_fn(FillDraw(m))
        return np.array(m) > 0

    def fill(self, mask, color):
        self.a[mask] = hexc(color) if isinstance(color, str) else color

    def blend(self, mask, color, alpha):
        self.a[mask & (alpha > self.th)] = hexc(color)

    def gradient(self, y0, y1, colors, mask=None):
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

    def glow(self, x, y, r, color, strength=0.6, sy=1.0):
        d = np.hypot(self.xs - x, (self.ys - y) * sy)
        self.blend(d < r, color, np.clip(1 - d / r, 0, 1) * strength)


cv = Canvas()

# ---------------------------------------------------------------- sky: smoke-red dusk
cv.gradient(0, 215, ['#140b12', '#1f0f16', '#2e141a', '#46191c', '#6a2420', '#953724', '#b8522a'])
for _ in range(58):
    x, y = rng.integers(-OX, W + OX), rng.integers(0, 60)
    cv.px(y, x, hexc(rng.choice(['#5e3a44', '#8a6066'])))
# drifting ash clouds
for cy, x0, x1, col in ((40, 30, 210, '#2a1218'), (46, 60, 170, '#22101a'), (70, 260, 470, '#3a171c'),
                        (76, 300, 430, '#311419'), (104, 0, 150, '#4f1d1e'), (110, 20, 120, '#45191c'),
                        (52, -118, -20, '#2a1218'), (64, 520, 630, '#3a171c'), (100, -110, -30, '#4f1d1e')):
    for x in range(x0, x1):
        h = 3 + 3 * math.sin((x - x0) / (x1 - x0) * math.pi) + math.sin(x * 0.3) * 1.2
        cv.fill((cv.xs == x) & (cv.ys > cy - h) & (cv.ys < cy + h * 0.6), col)


# ---------------------------------------------------------------- volcano with lava and a smoke plume
VX, VTOP = 330, 112
cone = cv.mask(lambda d: d.polygon([(VX - 150, 212), (VX - 16, VTOP), (VX + 14, VTOP + 2), (VX + 170, 212)]))
cv.fill(cone, '#2b1418')
cv.fill(cone & (cv.xs > VX + (cv.ys - VTOP) * 0.25), '#22101a')     # shadowed flank
# crater glow
cv.glow(VX, VTOP, 26, '#d8502a', 0.7, sy=1.6)
cv.fill(cv.mask(lambda d: d.ellipse([VX - 14, VTOP - 2, VX + 13, VTOP + 4])), '#ff9a3c')
cv.fill(cv.mask(lambda d: d.ellipse([VX - 8, VTOP - 1, VX + 7, VTOP + 2])), '#ffe08a')
# lava streams down the slope
for x0, wob, end in ((VX - 6, 1.0, 190), (VX + 4, -1.2, 175), (VX - 12, 1.6, 160)):
    pts = []
    for y in range(VTOP + 2, end, 2):
        t = (y - VTOP) / (end - VTOP)
        pts.append((x0 + wob * 26 * t + math.sin(y * 0.25) * 2, y))
    cv.fill(cv.mask(lambda d: d.line(pts, width=2)), '#e2602a')
    cv.fill(cv.mask(lambda d: d.line(pts[:len(pts) // 2], width=1)), '#ffb24a')
# smoke plume: soft puffs rising, then drifting left on the wind
prng = np.random.default_rng(5)
for k in range(11):
    t = k / 10
    px, py, r = VX - 2 - (t ** 1.6) * 80 + prng.uniform(-3, 3), VTOP - 6 - t * 74, 5 + t * 11
    blob = np.hypot(cv.xs - px, (cv.ys - py) * 1.3) + prng.normal(0, 1.2, cv.xs.shape) < r
    cv.blend(blob, '#3e2228', np.full(blob.shape, 0.5 - t * 0.3))


# ---------------------------------------------------------------- far ridges
def ridge(base, amp, seed):
    r = np.random.default_rng(seed)
    xs = np.arange(WF) - OX
    y = np.full(WF, float(base))
    for k, f in enumerate((1 / 190, 1 / 90, 1 / 41, 1 / 17)):
        y -= amp * (0.55 ** k) * np.sin(xs * f * 2 * math.pi + r.uniform(0, 6.28))
    return y


r1 = ridge(196, 14, 3)
cv.fill(cv.ys > r1[cv.col], '#2a121a')
haze = (cv.ys > 180) & (cv.ys < 214)
cv.blend(haze, '#6e2a24', np.clip(1 - np.abs(cv.ys - 204) / 14, 0, 1) * 0.55)


# ---------------------------------------------------------------- castle keep (left) on a stone base
def keep(cx, base):
    # sloped ishigaki stone base
    sb = cv.mask(lambda d: d.polygon([(cx - 62, base), (cx + 62, base), (cx + 48, base - 30), (cx - 48, base - 30)]))
    cv.fill(sb, '#3b262a')
    for y in range(base - 28, base, 5):
        cv.fill(sb & (cv.ys == y), '#2a191e')
        off = (y // 5) % 2 * 6
        cv.fill(sb & (cv.ys > y) & (cv.ys < y + 5) & ((cv.xs + off) % 12 == 0), '#2a191e')
    cv.fill(sb & (cv.xs < cx - 40 + (cv.ys - base + 30) * -0.45 + 4), '#4d3034')   # lit left slope
    y = base - 30
    for i, (bw, bh) in enumerate(((84, 16), (64, 14), (44, 13))):
        rw = bw + 20
        cv.fill(cv.mask(lambda d: d.rectangle([cx - bw // 2, y - bh, cx + bw // 2, y])), '#2a181e')
        for wx in range(cx - bw // 2 + 6, cx + bw // 2 - 4, 10):     # lit windows
            col = '#f2a24a' if (wx + i) % 3 else '#b8622c'
            cv.fill(cv.mask(lambda d: d.rectangle([wx, y - bh + 5, wx + 3, y - 4])), col)
        y -= bh
        roof = cv.mask(lambda d: d.polygon([(cx - rw // 2 - 3, y - 2), (cx - rw // 2 + 4, y + 2), (cx + rw // 2 - 4, y + 2),
                                            (cx + rw // 2 + 3, y - 2), (cx + bw // 2 - 4, y - 9), (cx - bw // 2 + 4, y - 9)]))
        cv.fill(roof, '#170d13')
        cv.fill(cv.mask(lambda d: d.line([(cx - rw // 2 - 3, y - 2), (cx - bw // 2 + 4, y - 9)])), '#7a3a30')
        cv.fill(cv.mask(lambda d: d.line([(cx + bw // 2 - 4, y - 9), (cx + rw // 2 + 3, y - 2)])), '#4a2226')
        y -= 9
    # gilded dragon fins on the ridge
    for sx in (-1, 1):
        x = cx + sx * 15
        cv.fill(cv.mask(lambda d: d.polygon([(x, y + 1), (x + sx * 3, y - 6), (x + sx * 5, y - 4), (x + sx * 2, y + 1)])), '#d8a040')
    cv.fill(cv.mask(lambda d: d.rectangle([cx - 15, y - 1, cx + 15, y + 1])), '#170d13')


keep(118, 214)


# ---------------------------------------------------------------- fortress wall across the back of the yard
WALL_TOP, WALL_BASE = 202, 228
cv.fill((cv.ys >= WALL_TOP) & (cv.ys < WALL_BASE), '#3a272a')
cv.gradient(WALL_TOP + 4, WALL_BASE, ['#4a3234', '#3a272a', '#2e1f23'])
for x in range(-130, W + OX, 26):                                            # timber posts
    cv.fill((cv.xs >= x) & (cv.xs < x + 3) & (cv.ys >= WALL_TOP + 3) & (cv.ys < WALL_BASE), '#22151a')
for x in range(-143, W + OX, 52):                                           # arrow slits
    cv.fill((cv.xs >= x) & (cv.xs < x + 2) & (cv.ys >= WALL_TOP + 9) & (cv.ys < WALL_TOP + 17), '#140b10')
cv.fill((cv.ys >= WALL_TOP - 4) & (cv.ys < WALL_TOP + 3), '#1a1015')      # tiled cap
cv.fill((cv.ys == WALL_TOP - 4), '#6a3430')
for x in range(-OX, W + OX, 4):
    cv.fill((cv.xs == x) & (cv.ys >= WALL_TOP - 3) & (cv.ys < WALL_TOP + 3), '#26161b')


# ---------------------------------------------------------------- war banners (nobori) with a gold dragon mon
def banner(x, top, h=46):
    cv.fill(cv.mask(lambda d: d.rectangle([x, top - 4, x + 1, WALL_BASE])), '#1a1015')
    cv.fill(cv.mask(lambda d: d.rectangle([x + 2, top, x + 14, top + 1])), '#1a1015')
    flag = cv.mask(lambda d: d.polygon([(x + 2, top + 2), (x + 14, top + 2), (x + 14, top + h - 4), (x + 11, top + h),
                                        (x + 8, top + h - 4), (x + 5, top + h), (x + 2, top + h - 4)]))
    cv.fill(flag, '#8a1e24')
    cv.fill(flag & (cv.xs >= x + 12), '#5e141c')
    cv.fill(flag & (cv.xs == x + 3), '#b8343a')
    c = (x + 8, top + 14)
    ring = np.hypot(cv.xs - c[0], cv.ys - c[1])
    cv.fill((ring < 4.5) & (ring > 2.5), '#e0b04a')
    cv.fill(cv.mask(lambda d: d.line([(c[0] - 1, c[1] - 2), (c[0] + 2, c[1] + 1)])), '#e0b04a')
    for k in range(3):
        cv.fill(cv.mask(lambda d: d.rectangle([x + 5, top + 24 + k * 6, x + 11, top + 25 + k * 6])), '#c58a3a')


banner(196, 150)
banner(262, 158)
banner(340, 150)
banner(-84, 156)


# ---------------------------------------------------------------- the forge (right): open timber shed and furnace
def forge():
    x0, x1, base = 392, 650, 230   # runs off the right edge of the widest screens
    top = 168
    # back of the shed in deep shadow, lit from the furnace
    cv.fill(cv.mask(lambda d: d.rectangle([x0, top, x1, base])), '#1c1014')
    cv.glow(453, 210, 70, '#5a2018', 0.8, sy=1.2)
    cv.glow(453, 212, 40, '#8a3420', 0.6, sy=1.3)
    # chimney stack with smoke
    cv.fill(cv.mask(lambda d: d.polygon([(444, top), (462, top), (459, 120), (447, 120)])), '#2e1c1e')
    cv.fill(cv.mask(lambda d: d.rectangle([445, 116, 461, 121])), '#1a1015')
    for k in range(6):
        t = k / 5
        px, py, r = 452 - (t ** 1.5) * 30, 112 - t * 34, 3 + t * 6
        blob = np.hypot(cv.xs - px, (cv.ys - py) * 1.3) < r
        cv.blend(blob, '#3a2228', np.full(blob.shape, 0.55 - t * 0.35))
    # furnace: clay dome on a brick base
    fx0, fy0, fx1, fy1 = FURNACE
    dome = cv.mask(lambda d: d.ellipse([fx0 - 18, fy0 - 24, fx1 + 18, base + 18]))
    cv.fill(dome & (cv.ys < base), '#5a3028')
    cv.fill(dome & (cv.ys < base) & (cv.xs < 446 - (cv.ys - 172) * 0.2), '#74402e')
    cv.fill(dome & (cv.ys < base) & (cv.xs > 466), '#40221e')
    for y in range(fy0 - 16, base, 6):
        cv.fill(dome & (cv.ys == y) & (cv.ys < base), '#3e201c')
    # dark opening where the flame sprite sits
    cv.fill(cv.mask(lambda d: d.rounded_rectangle([fx0, fy0, fx1, fy1], radius=6)), '#2a0c08')
    cv.fill(cv.mask(lambda d: d.rounded_rectangle([fx0 - 2, fy0 - 2, fx1 + 2, fy0 + 1], radius=2)), '#2a1414')
    # bellows on the left side
    cv.fill(cv.mask(lambda d: d.polygon([(400, 212), (418, 206), (420, 228), (400, 228)])), '#3a2420')
    cv.fill(cv.mask(lambda d: d.line([(400, 216), (420, 214)])), '#22141a')
    cv.fill(cv.mask(lambda d: d.line([(400, 222), (420, 221)])), '#22141a')
    # roof and posts framing the shed
    roof = cv.mask(lambda d: d.polygon([(x0 - 14, top + 2), (x0 - 4, top - 12), (x1, top - 18), (x1, top + 2)]))
    cv.fill(roof, '#140a0f')
    cv.fill(cv.mask(lambda d: d.line([(x0 - 14, top + 2), (x0 - 4, top - 12), (x1, top - 18)], width=1)), '#7a3a30')
    for k in range(4, 18, 4):
        cv.fill(roof & (cv.ys == top - k) & (cv.xs > x0 - 6 + k), '#23121a')
    for px in (x0, 560):
        cv.fill(cv.mask(lambda d: d.rectangle([px, top + 2, px + 4, base])), '#2e1a1a')
        cv.fill(cv.mask(lambda d: d.line([(px + 4, top + 2), (px + 4, base)])), '#7a3e2c')   # furnace-lit edge
    cv.fill(cv.mask(lambda d: d.rectangle([x0 - 4, base - 2, x1, base + 1])), '#2a1a1c')


forge()


# ---------------------------------------------------------------- molten iron channel behind the fighters
CH = 232
cv.fill((cv.ys >= CH - 2) & (cv.ys <= CH + 2), '#24161a')
flow = (cv.ys >= CH - 1) & (cv.ys <= CH + 1)
cv.fill(flow, '#d24a1c')
cv.fill(flow & (cv.ys == CH) & ((cv.xs * 7 + 3) % 13 < 7), '#ffa23a')
cv.fill(flow & (cv.ys == CH) & ((cv.xs * 5) % 29 < 3), '#ffe6a0')
cv.blend((cv.ys > CH - 8) & (cv.ys < CH - 2), '#7a2c1e', np.clip(1 - (CH - 2 - cv.ys) / 6, 0, 1) * 0.6)


# ---------------------------------------------------------------- hanging chains (top left)
def chain(x, length):
    for k in range(length // 4):
        y = -2 + k * 4
        if k % 2:
            cv.fill(cv.mask(lambda d: d.ellipse([x - 1, y, x + 1, y + 5])), '#5a4a52')
            cv.fill(cv.mask(lambda d: d.point([(x, y + 2)])), '#140b10')
        else:
            cv.fill(cv.mask(lambda d: d.ellipse([x - 2, y, x + 2, y + 5])), '#6e5c64')
            cv.fill(cv.mask(lambda d: d.line([(x, y + 1), (x, y + 3)])), '#140b10')
    hy = length - 2
    cv.fill(cv.mask(lambda d: d.arc([x - 4, hy - 1, x + 4, hy + 7], 0, 200, width=2)), '#6e5c64')   # hook


cv.fill(cv.mask(lambda d: d.rectangle([-OX - 4, 0, 120, 5])), '#1a1015')            # crossbeam
cv.fill(cv.mask(lambda d: d.line([(-OX - 4, 5), (120, 5)])), '#5a2c28')
for x, L in ((-102, 54), (-64, 92), (-30, 40), (14, 64), (38, 44), (70, 82), (100, 36)):
    chain(x, L)


# ---------------------------------------------------------------- weapon rack and anvil (left foreground)
def rack(x, base):
    cv.fill(cv.mask(lambda d: d.rectangle([x, base - 44, x + 2, base])), '#2e1a1a')
    cv.fill(cv.mask(lambda d: d.rectangle([x + 40, base - 44, x + 42, base])), '#2e1a1a')
    cv.fill(cv.mask(lambda d: d.rectangle([x - 2, base - 40, x + 44, base - 38])), '#3e2622')
    cv.fill(cv.mask(lambda d: d.rectangle([x - 2, base - 12, x + 44, base - 10])), '#3e2622')
    for k, px in enumerate(range(x + 6, x + 40, 7)):
        tip = base - 62 - (k % 2) * 6
        cv.fill(cv.mask(lambda d: d.line([(px, base - 8), (px, tip + 10)])), '#4a2e24')
        cv.fill(cv.mask(lambda d: d.polygon([(px - 1, tip + 10), (px + 1, tip + 10), (px + 2, tip + 3), (px, tip)])), '#a8aec0')
        cv.fill(cv.mask(lambda d: d.point([(px - 1, tip + 6)])), '#e6eaf4')


rack(196, 238)


def anvil(cx, base):
    cv.fill(cv.mask(lambda d: d.polygon([(cx - 8, base), (cx + 8, base), (cx + 6, base - 10), (cx - 6, base - 10)])), '#3a2420')
    cv.fill(cv.mask(lambda d: d.polygon([(cx - 4, base - 10), (cx + 4, base - 10), (cx + 3, base - 14), (cx - 3, base - 14)])), '#26262e')
    top = cv.mask(lambda d: d.polygon([(cx - 16, base - 18), (cx - 6, base - 21), (cx + 12, base - 21), (cx + 12, base - 14),
                                       (cx - 6, base - 14)]))
    cv.fill(top, '#34343e')
    cv.fill(cv.mask(lambda d: d.line([(cx - 6, base - 21), (cx + 12, base - 21)])), '#8a8ea0')
    cv.fill(cv.mask(lambda d: d.line([(cx + 2, base - 20), (cx + 8, base - 20)])), '#e8a050')      # hot bar on top


anvil(160, 238)


# ---------------------------------------------------------------- ground: iron-shod stone yard
cv.gradient(CH + 3, GROUND - 1, ['#3a2a2c', '#46322f', '#523a34'])
for y in range(CH + 4, GROUND - 1, 3):
    cv.fill((cv.ys == y) & ((cv.xs + y * 5) % 17 < 3), '#2e2024')
cv.fill((cv.ys >= GROUND - 1) & (cv.ys < GROUND + 7), '#24181c')
x = -OX
while x < W + OX:
    w = int(rng.integers(14, 24))
    cv.fill(cv.mask(lambda d: d.rectangle([x + 1, GROUND - 1, x + w - 1, GROUND + 5])), '#5a4a4e')
    cv.fill(cv.mask(lambda d: d.line([(x + 1, GROUND - 1), (x + w - 2, GROUND - 1)])), '#8a767a')
    cv.fill(cv.mask(lambda d: d.line([(x + 1, GROUND + 5), (x + w - 1, GROUND + 5)])), '#3a2c30')
    for rx in (x + 3, x + w - 4):                                       # iron rivets
        cv.px(GROUND + 2, rx, hexc('#2a2026'))
    x += w
cv.gradient(GROUND + 7, H, ['#24161a', '#1c1014', '#140a0e'])
for _ in range(320):
    x, y = rng.integers(-OX, W + OX), rng.integers(GROUND + 9, H)
    cv.px(y, x, hexc(rng.choice(['#30202a', '#0e080a', '#3a2228'])))
for _ in range(58):                                                     # glowing cinders in the dirt
    x, y = rng.integers(-OX, W + OX), rng.integers(GROUND + 9, H)
    cv.px(y, x, hexc(rng.choice(['#a8401c', '#e07028'])))
# ash and slag flecks on the yard
for _ in range(116):
    x, y = rng.integers(-OX, W + OX), rng.integers(CH + 4, GROUND - 1)
    cv.px(y, x, hexc(rng.choice(['#6a5254', '#2a1c20', '#8a5040'])))

os.makedirs(OUT, exist_ok=True)
img = Image.fromarray(np.clip(cv.a, 0, 255).astype(np.uint8), 'RGB')
img.resize((WF * 2, H * 2), Image.NEAREST).save(os.path.join(OUT, 'background_wide.png'))


# ---------------------------------------------------------------- iron brazier (fire basket on a tripod), 6 frames
def flame(d, cx, base, h, w, k):
    """a stacked pixel flame that wavers with frame k"""
    sway = [0, 1, 1, 0, -1, -1][k]
    layers = (((182, 52, 22, 255), 1.0), ((240, 120, 34, 255), 0.72), ((255, 196, 70, 255), 0.46), ((255, 244, 190, 255), 0.22))
    for col, s in layers:
        hh, ww = h * s + (k % 2), w * s
        d.polygon([(cx - ww, base), (cx + ww, base), (cx + ww * 0.6 + sway, base - hh * 0.55),
                   (cx + sway * 2, base - hh), (cx - ww * 0.6 + sway, base - hh * 0.55)], fill=col)


def brazier_frame(k):
    fw, fh = 40, 72
    ys, xs = np.mgrid[0:fh, 0:fw]
    a = np.zeros((fh, fw, 4), dtype=np.uint8)
    dist = np.hypot(xs - fw / 2, (ys - 26) * 1.0)
    r = 18 + [0, 1, 2, 1, 0, -1][k]
    glow = (dist < r) & (BAYER[ys % 4, xs % 4] < np.clip((r - dist) / r, 0, 1) * 0.55)
    a[glow] = (255, 140, 60, 80)
    im = Image.fromarray(a, 'RGBA')
    d = ImageDraw.Draw(im)
    cx = fw // 2
    line, iron, lit = (16, 10, 14, 255), (52, 48, 60, 255), (110, 96, 104, 255)
    # tripod legs
    d.line([(cx, 40), (cx - 9, fh - 1)], fill=line, width=3)
    d.line([(cx, 40), (cx + 9, fh - 1)], fill=line, width=3)
    d.line([(cx, 40), (cx - 9, fh - 1)], fill=iron, width=1)
    d.line([(cx, 40), (cx + 9, fh - 1)], fill=iron, width=1)
    d.line([(cx, 40), (cx, fh - 6)], fill=line, width=2)
    # fire
    flame(d, cx, 30, 24, 9, k)
    # the basket: iron bands around glowing coals
    d.polygon([(cx - 11, 28), (cx + 11, 28), (cx + 7, 40), (cx - 7, 40)], fill=line)
    d.polygon([(cx - 10, 29), (cx + 10, 29), (cx + 6, 39), (cx - 6, 39)], fill=(150, 44, 20, 255))
    for bx in range(cx - 8, cx + 9, 4):
        d.line([(bx, 29), (bx + (cx - bx) * 0.35, 39)], fill=line)
    d.line([(cx - 11, 28), (cx + 11, 28)], fill=lit)
    d.line([(cx - 8, 34), (cx + 8, 34)], fill=iron)
    d.point([(cx - 3 + k % 3, 31), (cx + 4 - k % 2, 32)], fill=(255, 220, 120, 255))
    return im


frames = [brazier_frame(k) for k in range(6)]
sheet = Image.new('RGBA', (40 * 6, 72), (0, 0, 0, 0))
for i, f in enumerate(frames):
    sheet.paste(f, (i * 40, 0))
sheet.save(os.path.join(OUT, 'brazier.png'))


# ---------------------------------------------------------------- furnace mouth fire, 6 frames (laid over FURNACE)
def furnace_frame(k):
    fx0, fy0, fx1, fy1 = FURNACE
    fw, fh = fx1 - fx0 + 1, fy1 - fy0 + 1
    im = Image.new('RGBA', (fw, fh), (0, 0, 0, 0))
    m = Image.new('L', (fw, fh), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, fw - 1, fh - 1], radius=6, fill=255)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, fw, fh], fill=(120, 26, 10, 255))
    for i, cx in enumerate(range(3, fw, 7)):
        flame(d, cx, fh, 14 + ((i + k) % 3) * 3, 5, (k + i) % 6)
    # white-hot coal bed
    d.rectangle([0, fh - 4, fw, fh], fill=(255, 210, 110, 255))
    d.line([(2, fh - 4), (fw - 3, fh - 4)], fill=(255, 246, 200, 255))
    a = np.array(im)
    a[np.array(m) == 0] = 0
    return Image.fromarray(a, 'RGBA')


frames = [furnace_frame(k) for k in range(6)]
fw = frames[0].width
sheet = Image.new('RGBA', (fw * 6, frames[0].height), (0, 0, 0, 0))
for i, f in enumerate(frames):
    sheet.paste(f, (i * fw, 0))
sheet.save(os.path.join(OUT, 'furnace.png'))
print('ok, furnace sprite at', FURNACE[0] * 2, FURNACE[1] * 2, 'frame', fw, 'x', frames[0].height)
