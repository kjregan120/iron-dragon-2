"""Generates the sprite sheets for TETSURYU, the Iron Dragon (stage 3 boss).

Run from the repo root:  python tools/gen_tetsuryu.py
Writes assets/images/tetsuryu/*.png  (200x200 frames, feet on y=128, artwork faces right).
Attack2 (the fire breath) uses wider 288x200 frames so the flame fits; the character still
stands at x=100, so the game's sprite offset works for both.

An armored warlord in iron lamellar with red lacing, a kabuto crowned with golden dragon
horns, a dragon-snouted face mask and a long naginata. Built the same way as Onimaru
(tools/gen_onimaru.py): a skeleton per frame, each part drawn as a mask, rim-shaded and
outlined. The geometry helpers are shared with that script.
"""
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_onimaru import vec, add, rot, quad, ik  # noqa: E402

FRAME = 200
FIRE_W = 264
GROUND = 128
CX = 100
OUT = os.path.join('assets', 'images', 'tetsuryu')

OUTLINE = (14, 10, 18, 255)

# palette: (shadow, base, highlight)
IRON = ((24, 26, 38), (48, 52, 70), (92, 98, 124))
IRON_BACK = ((16, 18, 26), (32, 35, 48), (56, 60, 80))
LACE = ((104, 18, 24), (166, 34, 36), (214, 72, 60))
LACE_BACK = ((70, 14, 20), (110, 24, 28), (146, 44, 42))
GOLD = ((132, 90, 28), (204, 152, 48), (248, 210, 112))
GOLD_BACK = ((96, 64, 22), (150, 108, 36), (190, 150, 70))
CLOTH = ((44, 14, 22), (72, 24, 34), (104, 42, 50))
CLOTH_BACK = ((30, 10, 16), (50, 18, 26), (72, 30, 38))
CAPE = ((48, 10, 16), (86, 20, 28), (124, 38, 42))
CAPE_IN = ((26, 6, 10), (40, 10, 16), (58, 16, 22))
POLE = ((28, 18, 16), (52, 34, 28), (86, 60, 46))
BLADE = ((112, 122, 146), (186, 194, 212), (240, 244, 252))
BOOT = ((20, 18, 24), (36, 32, 40), (58, 54, 64))
MENPO = ((40, 20, 24), (74, 34, 38), (120, 60, 58))
EYE = (255, 168, 48)
EYE_HOT = (255, 240, 170)

THIGH, SHIN = 15, 16
UPPER, FORE = 13, 12
POLE_LEN, POLE_BACK, BLADE_LEN = 64, 22, 21
HAND_GAP = 12


class Frame:
    def __init__(self, w=FRAME):
        self.w = w
        self.rgba = np.zeros((FRAME, w, 4), dtype=np.uint8)
        self.mouth = None

    def new_mask(self):
        m = Image.new('L', (self.w, FRAME), 0)
        return m, ImageDraw.Draw(m)

    def put(self, mask_img, colors, outline=True, shade=True):
        m = np.array(mask_img) > 0
        if not m.any():
            return
        if outline:
            d = m.copy()
            d[1:, :] |= m[:-1, :]
            d[:-1, :] |= m[1:, :]
            d[:, 1:] |= m[:, :-1]
            d[:, :-1] |= m[:, 1:]
            self.rgba[d & ~m] = OUTLINE
        shadow, base, hi = colors
        self.rgba[m] = (*base, 255)
        if shade:
            H, W = m.shape

            def shifted(dx, dy):
                s = np.zeros_like(m)
                ys = slice(max(dy, 0), H + min(dy, 0))
                yd = slice(max(-dy, 0), H + min(-dy, 0))
                xs = slice(max(dx, 0), W + min(dx, 0))
                xd = slice(max(-dx, 0), W + min(-dx, 0))
                s[yd, xd] = m[ys, xs]
                return s
            sh = m & (~shifted(2, 0) | ~shifted(0, 2) | ~shifted(2, 2))
            hl = m & (~shifted(-1, 0) | ~shifted(0, -1)) & ~sh
            self.rgba[sh] = (*shadow, 255)
            self.rgba[hl] = (*hi, 255)

    def pixel(self, p, color):
        x, y = int(round(p[0])), int(round(p[1]))
        if 0 <= x < self.w and 0 <= y < FRAME:
            self.rgba[y, x] = (*color, 255) if len(color) == 3 else color

    def paint(self, mask_img, color):
        """flat fill, no outline (fire, glows)"""
        m = np.array(mask_img) > 0
        self.rgba[m] = (*color, 255)

    def image(self):
        return Image.fromarray(self.rgba, 'RGBA')


def lace_lines(fr, P, u0, u1, vs, colors):
    for v in vs:
        m, d = fr.new_mask()
        d.line([P(u0, v), P(u1, v)], fill=255, width=1)
        fr.put(m, colors, outline=False, shade=False)


# ---------------------------------------------------------------------------
# Body parts
# ---------------------------------------------------------------------------
def leg_points(hip_joint, thigh, shin):
    knee = add(hip_joint, vec(thigh, THIGH))
    ankle = add(knee, vec(shin, SHIN))
    return knee, ankle


def draw_leg(fr, hip_joint, thigh, shin, back, foot_dir=1):
    knee, ankle = leg_points(hip_joint, thigh, shin)
    iron = IRON_BACK if back else IRON
    cloth = CLOTH_BACK if back else CLOTH
    gold = GOLD_BACK if back else GOLD
    # armored boot
    m, d = fr.new_mask()
    d.polygon([add(ankle, (-4 * foot_dir, -3)), add(ankle, (4 * foot_dir, -2)), add(ankle, (8 * foot_dir, 2)),
               add(ankle, (-4 * foot_dir, 2))], fill=255)
    fr.put(m, BOOT)
    # shin guard (suneate)
    m, d = fr.new_mask()
    d.polygon(quad(knee, ankle, 10, 8), fill=255)
    fr.put(m, iron)
    m, d = fr.new_mask()
    d.line([add(knee, vec(shin, 6)), add(knee, vec(shin, 12))], fill=255)
    fr.put(m, gold, outline=False, shade=False)
    # thigh: cloth with an iron plate (haidate) over the front
    m, d = fr.new_mask()
    d.polygon(quad(hip_joint, knee, 12, 11), fill=255)
    fr.put(m, cloth)
    m, d = fr.new_mask()
    d.polygon(quad(add(hip_joint, vec(thigh, 3)), knee, 9, 8), fill=255)
    fr.put(m, iron)
    # knee cop
    m, d = fr.new_mask()
    d.ellipse([knee[0] - 3, knee[1] - 3, knee[0] + 3, knee[1] + 3], fill=255)
    fr.put(m, gold)
    return knee, ankle


def draw_sode(fr, shoulder, elbow, back):
    """the big rectangular shoulder guard, hanging from the shoulder toward the elbow"""
    iron = IRON_BACK if back else IRON
    lace = LACE_BACK if back else LACE
    dx, dy = elbow[0] - shoulder[0], elbow[1] - shoulder[1]
    L = math.hypot(dx, dy) or 1
    # mostly hangs down, swings a little with the arm
    ux, uy = 0.35 * dx / L, 0.35 * dy / L + 0.65
    n = math.hypot(ux, uy)
    ux, uy = ux / n, uy / n
    px, py = -uy, ux
    top = add(shoulder, (-ux * 2, -uy * 2))
    bot = add(shoulder, (ux * 12, uy * 12))
    poly = [add(top, (px * 6, py * 6)), add(top, (-px * 6, -py * 6)),
            add(bot, (-px * 8, -py * 8)), add(bot, (px * 8, py * 8))]
    m, d = fr.new_mask()
    d.polygon(poly, fill=255)
    fr.put(m, iron)
    for t in (0.35, 0.65, 0.95):
        a = add(top, (ux * 14 * t, uy * 14 * t))
        w = 6 + 2 * t
        m, d = fr.new_mask()
        d.line([add(a, (px * (w - 1), py * (w - 1))), add(a, (-px * (w - 1), -py * (w - 1)))], fill=255)
        fr.put(m, lace, outline=False, shade=False)


def draw_arm(fr, shoulder, hand, back, bend=1):
    elbow, hand = ik(shoulder, hand, UPPER, FORE, bend)
    iron = IRON_BACK if back else IRON
    cloth = CLOTH_BACK if back else CLOTH
    # forearm guard (kote)
    m, d = fr.new_mask()
    d.polygon(quad(elbow, hand, 7, 6), fill=255)
    fr.put(m, iron)
    # upper arm
    m, d = fr.new_mask()
    d.polygon(quad(shoulder, elbow, 9, 8), fill=255)
    d.ellipse([elbow[0] - 4, elbow[1] - 4, elbow[0] + 4, elbow[1] + 4], fill=255)
    fr.put(m, cloth)
    # gauntlet
    m, d = fr.new_mask()
    d.ellipse([hand[0] - 3, hand[1] - 3, hand[0] + 3, hand[1] + 3], fill=255)
    fr.put(m, BOOT)
    draw_sode(fr, shoulder, elbow, back)
    return hand


def draw_cape(fr, hip, lean, sway=0.0, lift=0.0):
    """a tattered war cloak streaming behind; lift > 0 blows it back (running, jumping)"""
    P = lambda u, v: add(hip, rot((u, v), lean))
    s = math.sin(sway) * 3
    bx = -20 - lift * 16 + s
    by = 26 - lift * 14
    top_b, top_f = P(-13, -27), P(3, -29)
    pts = [top_f, top_b, add(hip, (bx - 6, by - 10)), add(hip, (bx - 4, by)),
           add(hip, (bx + 2, by - 3)), add(hip, (bx + 6, by + 2)), add(hip, (bx + 11, by - 2)),
           add(hip, (bx + 15, by + 1)), P(-4, 4)]
    m, d = fr.new_mask()
    d.polygon(pts, fill=255)
    fr.put(m, CAPE)
    # dark lining showing at the inner edge
    m, d = fr.new_mask()
    d.polygon([P(-4, 4), add(hip, (bx + 15, by + 1)), add(hip, (bx + 18, by - 6)), P(0, -6)], fill=255)
    fr.put(m, CAPE_IN, outline=False)


def draw_torso(fr, hip, lean, breathe=0):
    P = lambda u, v: add(hip, rot((u, v), lean))
    top = -28 - breathe
    # kusazuri: the flared plate skirt
    m, d = fr.new_mask()
    d.polygon([P(-14, -2), P(14, -2), P(18, 14), P(-17, 14)], fill=255)
    fr.put(m, IRON)
    lace_lines(fr, P, -15, 16, (3, 7, 11), LACE)
    for u in (-6, 3, 11):
        m, d = fr.new_mask()
        d.line([P(u, -1), P(u + 1.5, 13)], fill=255)
        fr.put(m, ((0, 0, 0), OUTLINE[:3], (0, 0, 0)), outline=False, shade=False)
    # cuirass (do)
    m, d = fr.new_mask()
    d.polygon([P(-13, 0), P(13, 0), P(16, -14), P(14, top), P(-14, top), P(-16, -12)], fill=255)
    fr.put(m, IRON)
    lace_lines(fr, P, -14, 14, (-5, -10, -15, -20), LACE)
    # gold rim at the collar and a dragon crest on the chest
    m, d = fr.new_mask()
    d.polygon([P(-14, top), P(14, top), P(13, top + 3), P(-13, top + 3)], fill=255)
    fr.put(m, GOLD)
    c = P(6, -17)
    m, d = fr.new_mask()
    d.ellipse([c[0] - 3.5, c[1] - 3.5, c[0] + 3.5, c[1] + 3.5], fill=255)
    fr.put(m, GOLD)
    fr.pixel(c, CLOTH[0])
    # sash
    m, d = fr.new_mask()
    d.polygon([P(-14, -3), P(14, -3), P(14, 1), P(-14, 1)], fill=255)
    fr.put(m, LACE)
    return P(1, top), P


def draw_head(fr, neck, lean, mouth_glow=0):
    hc = add(neck, rot((2, -9), lean * 0.6))
    cx, cy = hc
    # shikoro: flared neck guard of layered plates
    m, d = fr.new_mask()
    d.polygon([(cx - 6, cy - 4), (cx - 15, cy + 6), (cx - 11, cy + 9), (cx + 1, cy + 6), (cx + 2, cy)], fill=255)
    fr.put(m, IRON)
    for k, yy in enumerate((cy + 2, cy + 5)):
        m, d = fr.new_mask()
        d.line([(cx - 9 - k * 3, yy), (cx + 0, yy)], fill=255)
        fr.put(m, LACE, outline=False, shade=False)
    # back horn (darker, behind the bowl)
    m, d = fr.new_mask()
    d.line([(cx + 1, cy - 8), (cx - 3, cy - 15), (cx - 9, cy - 20), (cx - 15, cy - 21)], fill=255, width=3)
    fr.put(m, GOLD_BACK)
    # helmet bowl
    m, d = fr.new_mask()
    d.ellipse([cx - 8, cy - 11, cx + 8, cy + 3], fill=255)
    fr.put(m, IRON)
    m, d = fr.new_mask()
    d.arc([cx - 8, cy - 11, cx + 8, cy + 3], 200, 300, fill=255)
    fr.put(m, GOLD, outline=False, shade=False)
    # face mask (menpo) with a dragon snout
    m, d = fr.new_mask()
    d.polygon([(cx + 1, cy - 1), (cx + 9, cy - 1), (cx + 13, cy + 2), (cx + 12, cy + 5), (cx + 8, cy + 9),
               (cx + 2, cy + 9), (cx, cy + 5)], fill=255)
    fr.put(m, MENPO)
    # visor brim
    m, d = fr.new_mask()
    d.polygon([(cx - 2, cy - 4), (cx + 11, cy - 3), (cx + 12, cy - 1), (cx - 2, cy - 1)], fill=255)
    fr.put(m, IRON)
    # glowing eye under the brim
    fr.pixel((cx + 6, cy + 1), EYE)
    fr.pixel((cx + 7, cy + 1), EYE_HOT)
    fr.pixel((cx + 8, cy + 1), EYE)
    # nostril and gold fangs
    fr.pixel((cx + 11, cy + 3), OUTLINE)
    for fx_ in (cx + 4, cx + 6, cx + 8):
        fr.pixel((fx_, cy + 7), GOLD[2])
    mouth = (cx + 12, cy + 6)
    if mouth_glow:
        m, d = fr.new_mask()
        r = 1 + mouth_glow
        d.ellipse([mouth[0] - r, mouth[1] - r, mouth[0] + r, mouth[1] + r], fill=255)
        fr.paint(m, (255, 150, 40))
        fr.pixel(mouth, EYE_HOT)
    # front horn of the golden dragon crest (maedate), sweeping up and back
    m, d = fr.new_mask()
    d.line([(cx + 5, cy - 9), (cx + 3, cy - 17), (cx - 2, cy - 24), (cx - 9, cy - 28)], fill=255, width=3)
    d.line([(cx - 9, cy - 28), (cx - 13, cy - 29)], fill=255, width=2)
    fr.put(m, GOLD)
    # crest jewel where the horns meet
    m, d = fr.new_mask()
    d.ellipse([cx + 2, cy - 11, cx + 7, cy - 6], fill=255)
    fr.put(m, GOLD)
    fr.pixel((cx + 4, cy - 9), (220, 40, 36))
    fr.pixel((cx + 5, cy - 9), (255, 110, 80))
    fr.mouth = mouth
    return hc


def draw_naginata(fr, grip, angle, back_side=False):
    dx, dy = vec(angle, 1)
    nx, ny = -dy, dx
    butt = (grip[0] - dx * POLE_BACK, grip[1] - dy * POLE_BACK)
    base = (grip[0] + dx * (POLE_LEN - POLE_BACK), grip[1] + dy * (POLE_LEN - POLE_BACK))
    m, d = fr.new_mask()
    d.polygon(quad(butt, base, 4, 4), fill=255)
    fr.put(m, POLE)
    # curved blade: the spine bows to one side as it runs out to the tip
    edge, spine = [], []
    for i in range(9):
        t = i / 8
        bow = 5 * t * t
        w = 5.5 * (1 - t) ** 0.7 + 0.4
        c = (base[0] + dx * BLADE_LEN * t + nx * bow, base[1] + dy * BLADE_LEN * t + ny * bow)
        spine.append((c[0] + nx * w / 2, c[1] + ny * w / 2))
        edge.append((c[0] - nx * w / 2, c[1] - ny * w / 2))
    m, d = fr.new_mask()
    d.polygon(spine + edge[::-1], fill=255)
    fr.put(m, BLADE)
    # gold collar (habaki) and butt cap
    m, d = fr.new_mask()
    d.polygon(quad((base[0] - dx * 4, base[1] - dy * 4), (base[0] + dx, base[1] + dy), 6, 6), fill=255)
    d.polygon(quad(butt, (butt[0] + dx * 4, butt[1] + dy * 4), 5, 5), fill=255)
    fr.put(m, GOLD_BACK if back_side else GOLD)
    # red tassel
    for k in range(3):
        fr.pixel((base[0] - dx * 5 + nx * (2 + k) - dy * k, base[1] - dy * 5 + ny * (2 + k) + dx * k * 0), LACE[1])
    return spine[-1]


def draw_body(pose, width=FRAME):
    """pose keys: hip, lean, legF/legB (thigh, shin), grip (relative to hip), angle (naginata),
    breathe, sway, lift (cape), ground(bool), weapon_behind, head_last, handF/handB (no weapon),
    weapon_free (grip, angle) for a dropped naginata, mouth_glow, fx, white"""
    fr = Frame(width)
    lean = pose.get('lean', 0)
    hip = pose['hip']
    if pose.get('ground', True):
        lows = []
        for side, key in ((4, 'legF'), (-4, 'legB')):
            hj = add(hip, rot((side, 3), lean))
            _, ankle = leg_points(hj, *pose[key])
            lows.append(ankle[1] + 2)
        hip = (hip[0], hip[1] + (GROUND - 1 - max(lows)))
    P = lambda u, v: add(hip, rot((u, v), lean))
    shoulderF, shoulderB = P(7, -25), P(-8, -25)
    grip = add(hip, pose['grip']) if 'grip' in pose else None
    ang = pose.get('angle')

    draw_cape(fr, hip, lean, pose.get('sway', 0), pose.get('lift', 0))
    if 'weapon_free' in pose:
        g, a = pose['weapon_free']
        draw_naginata(fr, g, a)
    if grip is not None and pose.get('weapon_behind'):
        draw_naginata(fr, grip, ang, back_side=True)

    if grip is not None:
        draw_arm(fr, shoulderB, grip, back=True, bend=pose.get('bendB', 1))
    else:
        draw_arm(fr, shoulderB, add(hip, pose.get('handB', (-12, 2))), back=True, bend=pose.get('bendB', 1))
    draw_leg(fr, P(-5, 3), *pose['legB'], back=True, foot_dir=pose.get('footB', 1))
    draw_leg(fr, P(5, 3), *pose['legF'], back=False, foot_dir=pose.get('footF', 1))
    neck, P = draw_torso(fr, hip, lean, pose.get('breathe', 0))
    if not pose.get('head_last'):
        draw_head(fr, neck, lean, pose.get('mouth_glow', 0))
    if grip is not None:
        if not pose.get('weapon_behind'):
            draw_naginata(fr, grip, ang)
        dx, dy = vec(ang, HAND_GAP)
        draw_arm(fr, shoulderF, (grip[0] + dx, grip[1] + dy), back=False, bend=pose.get('bendF', 1))
    else:
        draw_arm(fr, shoulderF, add(hip, pose.get('handF', (12, 4))), back=False, bend=pose.get('bendF', 1))
    if pose.get('head_last'):
        draw_head(fr, neck, lean, pose.get('mouth_glow', 0))
    for fx in pose.get('fx', []):
        fx(fr, hip)
    img = fr.image()
    if pose.get('white'):
        a = np.array(img)
        a[a[:, :, 3] > 0, :3] = 255
        img = Image.fromarray(a, 'RGBA')
    return img


# ---------------------------------------------------------------------------
# Effects
# ---------------------------------------------------------------------------
def slash_arc(a0, a1, r, thick, centre_uv=(2, -24)):
    def fx(fr, hip):
        c = add(hip, centre_uv)
        m, d = fr.new_mask()
        outer, inner = [], []
        n = 28
        for i in range(n + 1):
            t = i / n
            a = a0 + (a1 - a0) * t
            w = thick * math.sin(math.pi * t) ** 0.8
            outer.append(add(c, vec(a, r)))
            inner.append(add(c, vec(a, r - w)))
        d.polygon(outer + inner[::-1], fill=255)
        fr.rgba[np.array(m) > 0] = (250, 248, 255, 255)
    return fx


FIRE = [(150, 28, 18), (232, 92, 28), (255, 180, 56), (255, 238, 170)]


def fire_cone(length, spread, seed, fade=False):
    """a cone of flame from the mask's mouth, angled slightly down so it can be jumped"""
    def fx(fr, hip):
        rng = np.random.default_rng(seed)
        mx, my = fr.mouth
        down = math.radians(9)
        ux, uy = math.cos(down), math.sin(down)
        px, py = -uy, ux
        layers = FIRE[:2] if fade else FIRE
        for li, col in enumerate(layers):
            k = 1 - li * 0.22
            L = length * (1 - li * 0.12)
            S = spread * k
            top, bot = [], []
            n = 14
            for i in range(n + 1):
                t = i / n
                w = S * (t ** 0.75) + 1.5 * k
                j1, j2 = rng.uniform(-2, 2, 2) * t * k
                cx, cy = mx + ux * L * t, my + uy * L * t
                top.append((cx + px * (w + j1), cy + py * (w + j1)))
                bot.append((cx - px * (w + j2), cy - py * (w + j2)))
            m, d = fr.new_mask()
            d.polygon(top + bot[::-1], fill=255)
            # billowing end
            ex, ey = mx + ux * L, my + uy * L
            for _ in range(4):
                r = S * rng.uniform(0.5, 0.95)
                ox, oy = rng.uniform(-r, r * 0.5), rng.uniform(-r, r) * 0.8
                d.ellipse([ex + ox - r, ey + oy - r, ex + ox + r, ey + oy + r], fill=255)
            fr.paint(m, col)
        # sparks flying off the flame
        for _ in range(10 if not fade else 5):
            t = rng.uniform(0.3, 1.05)
            off = rng.uniform(-1.3, 1.3) * spread * t
            fr.pixel((mx + ux * length * t + px * off, my + uy * length * t + py * off - rng.uniform(0, 8)), FIRE[2])
    return fx


def smoke(seed):
    def fx(fr, hip):
        rng = np.random.default_rng(seed)
        mx, my = fr.mouth
        for k in range(5):
            r = rng.uniform(1.5, 3)
            x, y = mx + 3 + k * 4 + rng.uniform(-1, 1), my - k * 2 + rng.uniform(-1, 1)
            m, d = fr.new_mask()
            d.ellipse([x - r, y - r, x + r, y + r], fill=255)
            fr.paint(m, (78, 70, 84) if k % 2 else (104, 96, 110))
    return fx


# ---------------------------------------------------------------------------
# Animations
# ---------------------------------------------------------------------------
H = (CX, 94)
STANCE_F, STANCE_B = (26, 4), (-24, -6)


def idle():
    frames = []
    for i in range(6):
        b = [0, 1, 2, 2, 1, 0][i]
        frames.append(draw_body(dict(
            hip=H, lean=4, legF=(STANCE_F[0] + b, STANCE_F[1] - b), legB=(STANCE_B[0] - b, STANCE_B[1] + b),
            grip=(12, -12 + b), angle=170, breathe=1 - b // 2, sway=i / 6 * 2 * math.pi)))
    return frames


def run():
    frames = []
    for i in range(8):
        p = i / 8 * 2 * math.pi
        tf = 36 * math.sin(p)
        tb = -36 * math.sin(p)
        sf = tf - (12 + 48 * max(0, -math.cos(p)))
        sb = tb - (12 + 48 * max(0, math.cos(p)))
        bob = abs(math.sin(p)) * 2
        frames.append(draw_body(dict(
            hip=(CX, 94 - bob), lean=14, legF=(tf, sf), legB=(tb, sb), grip=(8, -14), angle=124,
            sway=p * 2, lift=0.8)))
    return frames


def jump():
    return [draw_body(dict(hip=(CX, 90), lean=6, ground=False, legF=(70, -10), legB=(10, -60),
                           grip=(8, -20), angle=150, sway=k, lift=-0.4)) for k in range(2)]


def fall():
    return [draw_body(dict(hip=(CX, 90), lean=2, ground=False, legF=(30, 8), legB=(-12, -24),
                           grip=(12, -20), angle=128, sway=2 + k, lift=0.9)) for k in range(2)]


def attack():
    """a wide naginata sweep at chest height; the hit lands on frame 3"""
    poses = [
        # 0 wind-up: draw the blade back over the shoulder
        dict(hip=H, lean=-6, legF=(30, 4), legB=(-28, -8), grip=(-6, -20), angle=-140, weapon_behind=True,
             head_last=True, sway=0, bendF=-1),
        # 1 coil
        dict(hip=H, lean=-10, legF=(34, 4), legB=(-30, -10), grip=(-12, -24), angle=-155, weapon_behind=True,
             head_last=True, sway=0.6, bendF=-1),
        # 2 the sweep begins, blade high
        dict(hip=H, lean=4, legF=(40, 6), legB=(-34, -12), grip=(4, -28), angle=158, sway=1.2,
             fx=[slash_arc(190, 150, 62, 8)]),
        # 3 SWEEP (hit frame): blade level and far forward
        dict(hip=H, lean=16, legF=(50, 4), legB=(-40, -18), grip=(14, -22), angle=96, sway=1.8, lift=0.4,
             fx=[slash_arc(176, 88, 70, 15)]),
        # 4 follow through
        dict(hip=H, lean=18, legF=(52, 4), legB=(-40, -20), grip=(14, -16), angle=62, sway=2.4, lift=0.3,
             fx=[slash_arc(112, 64, 66, 6)]),
        # 5 recover
        dict(hip=H, lean=8, legF=(38, 4), legB=(-30, -10), grip=(10, -16), angle=140, sway=3.0),
    ]
    return [draw_body(p) for p in poses]


def fire_breath():
    """phase 2 only: rear back, inhale, then a long cone of flame. Hit lands on frame 3."""
    base = dict(legF=(36, 4), legB=(-32, -12), grip=(-4, -12), angle=-168, weapon_behind=True)
    poses = [
        dict(base, hip=H, lean=-12, head_last=True, sway=0, mouth_glow=1),
        dict(base, hip=H, lean=-16, head_last=True, sway=0.5, mouth_glow=2, breathe=2),
        dict(base, hip=H, lean=10, sway=1.0, lift=0.3, fx=[fire_cone(46, 7, 1)]),
        dict(base, hip=H, lean=14, sway=1.5, lift=0.5, fx=[fire_cone(116, 16, 2)]),
        dict(base, hip=H, lean=14, sway=2.0, lift=0.6, fx=[fire_cone(128, 18, 3)]),
        dict(base, hip=H, lean=13, sway=2.5, lift=0.6, fx=[fire_cone(122, 17, 4)]),
        dict(base, hip=H, lean=10, sway=3.0, lift=0.4, fx=[fire_cone(84, 11, 5, fade=True)]),
        dict(base, hip=H, lean=4, sway=3.5, fx=[smoke(6)]),
    ]
    return [draw_body(p, width=FIRE_W) for p in poses]


def take_hit():
    poses = [
        dict(hip=H, lean=-14, legF=(28, 4), legB=(-22, -4), grip=(2, -14), angle=176, sway=0, white=True),
        dict(hip=H, lean=-18, legF=(30, 6), legB=(-20, -2), grip=(0, -12), angle=-176, sway=1, lift=-0.3),
        dict(hip=H, lean=-10, legF=(28, 4), legB=(-22, -4), grip=(4, -12), angle=178, sway=2),
        dict(hip=H, lean=0, legF=(26, 4), legB=(-24, -6), grip=(10, -12), angle=172, sway=3),
    ]
    return [draw_body(p) for p in poses]


def toppled(pose, angle, weapon_at=None):
    body = draw_body(pose)
    tipped = body.rotate(-angle, resample=Image.NEAREST, center=(CX, GROUND), expand=False)
    x0, y0, x1, y1 = tipped.getbbox()
    out = Image.new('RGBA', (FRAME, FRAME), (0, 0, 0, 0))
    out.paste(tipped, (CX - (x0 + x1) // 2 + int(angle / 90 * 6), GROUND - y1))
    if weapon_at is not None:
        fr = Frame()
        draw_naginata(fr, weapon_at, 90)
        w = fr.image()
        w.alpha_composite(out)
        out = w
    return out


def death():
    straight = dict(hip=H, lean=0, legF=(6, 0), legB=(-4, 0), handF=(8, 8), handB=(-6, 8), sway=3)
    frames = [draw_body(p) for p in [
        dict(hip=H, lean=-18, legF=(30, 6), legB=(-20, -2), grip=(0, -12), angle=-176, sway=0, lift=-0.3),
        dict(hip=H, lean=-12, legF=(40, 10), legB=(-10, 10), grip=(8, -6), angle=150, sway=1),
        # down on one knee, the naginata falls from his hands
        dict(hip=(CX, 106), lean=8, ground=False, legF=(70, 0), legB=(60, -80), handF=(14, 10), handB=(-4, 12),
             weapon_free=((CX + 4, 112), 118), sway=2),
        dict(hip=(CX, 108), lean=18, ground=False, legF=(72, 0), legB=(62, -82), handF=(18, 14), handB=(4, 14),
             weapon_free=((CX - 12, 124), 92), sway=2.5),
    ]]
    lie = (CX - 18, 124)
    frames.append(toppled(dict(straight, lean=10, legF=(30, -20), legB=(20, -40)), 35, lie))
    frames.append(toppled(straight, 70, lie))
    frames.append(toppled(straight, 90, lie))
    frames.append(toppled(straight, 90, lie))
    return frames


def sheet(frames):
    fw = frames[0].width
    img = Image.new('RGBA', (fw * len(frames), FRAME), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        img.paste(f, (i * fw, 0))
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    sets = {'Idle': idle(), 'Run': run(), 'Jump': jump(), 'Fall': fall(), 'Attack1': attack(),
            'Attack2': fire_breath(), 'Take Hit': take_hit(), 'Death': death()}
    for name, frames in sets.items():
        sheet(frames).save(os.path.join(OUT, name + '.png'))
        print(name, len(frames))


if __name__ == '__main__':
    main()
