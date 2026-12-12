"""Generates the sprite sheets for ONIMARU, the oni-masked warrior monk (stage 2 villain).

Run from the repo root:  python tools/gen_onimaru.py
Writes assets/images/onimaru/*.png  (200x200 frames, feet on y=128, artwork faces right)

The character is built from a simple skeleton per frame. Each body part is drawn as a mask,
then rim-shaded (light from the upper left) and given a 1px dark outline, so that parts
drawn on top get crisp internal outlines like hand-made pixel art.
"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw

FRAME = 200
GROUND = 128
CX = 100
OUT = os.path.join('assets', 'images', 'onimaru')

OUTLINE = (18, 13, 24, 255)

# palette: (shadow, base, highlight)
ROBE = ((36, 31, 52), (58, 52, 82), (86, 80, 120))
ROBE_BACK = ((26, 22, 38), (42, 37, 60), (58, 52, 82))
KESA = ((130, 78, 26), (196, 128, 40), (232, 170, 74))
HAKAMA = ((52, 46, 64), (76, 68, 90), (104, 96, 122))
HAKAMA_BACK = ((38, 34, 48), (54, 48, 66), (72, 66, 88))
WRAP = ((140, 132, 150), (186, 180, 196), (222, 218, 230))
WRAP_BACK = ((110, 102, 120), (146, 140, 158), (176, 170, 188))
HOOD = ((160, 150, 140), (214, 206, 190), (240, 236, 220))
MASK = ((118, 26, 40), (180, 46, 54), (226, 92, 88))
HORN = ((176, 160, 128), (226, 214, 184), (246, 240, 220))
SKIN = ((120, 72, 56), (170, 112, 84), (206, 150, 116))
IRON = ((30, 28, 40), (58, 56, 74), (104, 100, 128))
CORD = ((80, 24, 28), (130, 40, 42), (170, 70, 64))
SANDAL = ((90, 66, 44), (138, 108, 72), (176, 146, 104))
BEAD = ((70, 44, 30), (110, 74, 48), (160, 116, 78))


def vec(angle, length):
    """angle in degrees: 0 = straight down, 90 = forward (right), 180 = up, -90 = back."""
    a = math.radians(angle)
    return (math.sin(a) * length, math.cos(a) * length)


def add(p, q):
    return (p[0] + q[0], p[1] + q[1])


def rot(p, lean):
    """rotate a torso-local point (u, v; v negative = up the spine) by the lean angle."""
    t = math.radians(lean)
    u, v = p
    return (u * math.cos(t) - v * math.sin(t), u * math.sin(t) + v * math.cos(t))


def quad(a, b, wa, wb):
    """polygon for a limb from a to b, width wa at a and wb at b"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    return [(a[0] + nx * wa / 2, a[1] + ny * wa / 2), (b[0] + nx * wb / 2, b[1] + ny * wb / 2),
            (b[0] - nx * wb / 2, b[1] - ny * wb / 2), (a[0] - nx * wa / 2, a[1] - ny * wa / 2)]


def ik(shoulder, hand, l1, l2, bend=1):
    """two-bone IK; returns (elbow, hand). bend chooses which side the elbow goes."""
    dx, dy = hand[0] - shoulder[0], hand[1] - shoulder[1]
    d = math.hypot(dx, dy)
    d = max(min(d, l1 + l2 - 0.01), abs(l1 - l2) + 0.01)
    base = math.atan2(dy, dx)
    cosA = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    A = math.acos(max(-1, min(1, cosA)))
    ang = base + A * bend
    elbow = (shoulder[0] + math.cos(ang) * l1, shoulder[1] + math.sin(ang) * l1)
    real_hand = (shoulder[0] + math.cos(base) * d, shoulder[1] + math.sin(base) * d)
    return elbow, real_hand


class Frame:
    def __init__(self):
        self.rgba = np.zeros((FRAME, FRAME, 4), dtype=np.uint8)

    def new_mask(self):
        m = Image.new('L', (FRAME, FRAME), 0)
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
            ring = d & ~m
            self.rgba[ring] = OUTLINE
        shadow, base, hi = colors
        self.rgba[m] = (*base, 255)
        if shade:
            def shifted(dx, dy):
                s = np.zeros_like(m)
                ys = slice(max(dy, 0), FRAME + min(dy, 0))
                yd = slice(max(-dy, 0), FRAME + min(-dy, 0))
                xs = slice(max(dx, 0), FRAME + min(dx, 0))
                xd = slice(max(-dx, 0), FRAME + min(-dx, 0))
                s[yd, xd] = m[ys, xs]
                return s
            sh = m & (~shifted(2, 0) | ~shifted(0, 2) | ~shifted(2, 2))
            hl = m & (~shifted(-1, 0) | ~shifted(0, -1)) & ~sh
            self.rgba[sh] = (*shadow, 255)
            self.rgba[hl] = (*hi, 255)

    def pixel(self, p, color):
        x, y = int(round(p[0])), int(round(p[1]))
        if 0 <= x < FRAME and 0 <= y < FRAME:
            self.rgba[y, x] = (*color, 255) if len(color) == 3 else color

    def image(self):
        return Image.fromarray(self.rgba, 'RGBA')


# ---------------------------------------------------------------------------
# Body part painters
# ---------------------------------------------------------------------------
THIGH, SHIN = 15, 15
UPPER, FORE = 13, 12
CLUB_LEN = 46


def leg_points(hip_joint, thigh, shin):
    knee = add(hip_joint, vec(thigh, THIGH))
    ankle = add(knee, vec(shin, SHIN))
    return knee, ankle


def draw_leg(fr, hip_joint, thigh, shin, back, foot_dir=1):
    knee, ankle = leg_points(hip_joint, thigh, shin)
    hk = HAKAMA_BACK if back else HAKAMA
    wr = WRAP_BACK if back else WRAP
    # sandal
    m, d = fr.new_mask()
    toe = add(ankle, (6 * foot_dir, 2))
    heel = add(ankle, (-3 * foot_dir, 2))
    d.polygon([add(ankle, (-3 * foot_dir, -2)), add(ankle, (4 * foot_dir, -1)), toe, heel], fill=255)
    fr.put(m, SANDAL)
    # leggings (kyahan) visible between hakama hem and sandal
    m, d = fr.new_mask()
    low = add(ankle, vec(shin + 180, 5))
    d.polygon(quad(low, ankle, 7, 6), fill=255)
    fr.put(m, wr)
    # wide hakama leg, flaring toward the hem
    m, d = fr.new_mask()
    d.polygon(quad(hip_joint, knee, 12, 13), fill=255)
    d.polygon(quad(knee, low, 13, 16), fill=255)
    d.ellipse([knee[0] - 6, knee[1] - 6, knee[0] + 6, knee[1] + 6], fill=255)
    fr.put(m, hk)
    return knee, ankle


def draw_arm(fr, shoulder, hand, back, bend=1):
    elbow, hand = ik(shoulder, hand, UPPER, FORE, bend)
    rb = ROBE_BACK if back else ROBE
    wr = WRAP_BACK if back else WRAP
    # forearm (wrapped)
    m, d = fr.new_mask()
    d.polygon(quad(elbow, hand, 7, 6), fill=255)
    fr.put(m, wr)
    # wide monk sleeve
    m, d = fr.new_mask()
    d.polygon(quad(shoulder, elbow, 10, 12), fill=255)
    d.ellipse([shoulder[0] - 5, shoulder[1] - 5, shoulder[0] + 5, shoulder[1] + 5], fill=255)
    # sleeve flap hanging under the elbow
    flap = add(elbow, (0, 6))
    d.polygon([add(elbow, (-5, -2)), add(elbow, (5, -2)), add(flap, (3, 2)), add(flap, (-4, 1))], fill=255)
    fr.put(m, rb)
    # hand
    m, d = fr.new_mask()
    d.ellipse([hand[0] - 3, hand[1] - 3, hand[0] + 3, hand[1] + 3], fill=255)
    fr.put(m, SKIN)
    return hand


def draw_club(fr, grip, angle, butt_back=6):
    dx, dy = vec(angle, 1)
    butt = (grip[0] - dx * butt_back, grip[1] - dy * butt_back)
    tip = (grip[0] + dx * CLUB_LEN, grip[1] + dy * CLUB_LEN)
    neck = (grip[0] + dx * 14, grip[1] + dy * 14)
    m, d = fr.new_mask()
    d.polygon(quad(butt, neck, 4, 5), fill=255)
    d.polygon(quad(neck, tip, 6, 11), fill=255)
    d.ellipse([tip[0] - 5, tip[1] - 5, tip[0] + 5, tip[1] + 5], fill=255)
    fr.put(m, IRON)
    # cord wrapping on the handle
    m, d = fr.new_mask()
    a = (grip[0] - dx * 3, grip[1] - dy * 3)
    b = (grip[0] + dx * 10, grip[1] + dy * 10)
    d.polygon(quad(a, b, 4, 4), fill=255)
    fr.put(m, CORD, outline=False)
    # iron studs
    nx, ny = -dy, dx
    for i, t in enumerate(range(18, CLUB_LEN + 1, 5)):
        w = 2 + (t - 14) / (CLUB_LEN - 14) * 3
        for side in (-1, 1):
            if (i + (side > 0)) % 2:
                continue
            p = (grip[0] + dx * t + nx * w * side, grip[1] + dy * t + ny * w * side)
            fr.pixel(p, (170, 166, 190))
            fr.pixel(add(p, (1, 1)), (40, 36, 52))
    return tip


def draw_torso(fr, hip, lean, breathe=0):
    P = lambda u, v: add(hip, rot((u, v), lean))
    # hakama waist
    m, d = fr.new_mask()
    d.polygon([P(-13, -3), P(13, -3), P(14, 6), P(-14, 6)], fill=255)
    fr.put(m, HAKAMA)
    # robe body
    m, d = fr.new_mask()
    d.polygon([P(-12, 0), P(12, 0), P(15, -14), P(13, -27 - breathe), P(-14, -27 - breathe), P(-16, -12)], fill=255)
    fr.put(m, ROBE)
    # kesa (monk's sash) across the chest from the back shoulder to the front hip
    m, d = fr.new_mask()
    d.polygon([P(-13, -27 - breathe), P(-5, -27 - breathe), P(12, -2), P(4, 0)], fill=255)
    fr.put(m, KESA)
    # obi belt
    m, d = fr.new_mask()
    d.polygon([P(-13, -4), P(13, -4), P(13, 0), P(-13, 0)], fill=255)
    fr.put(m, ((24, 20, 30), (40, 34, 48), (62, 56, 72)))
    return P(0, -27 - breathe), P


def draw_head(fr, neck, lean, tail_phase=0.0):
    hc = add(neck, rot((2, -8), lean * 0.6))
    cx, cy = hc
    # hood tail flowing behind
    m, d = fr.new_mask()
    sway = math.sin(tail_phase) * 3
    d.polygon([(cx - 4, cy + 2), (cx - 9, cy - 2), (cx - 15 + sway, cy + 9), (cx - 12 + sway, cy + 15), (cx - 6, cy + 9)], fill=255)
    fr.put(m, HOOD)
    # hood
    m, d = fr.new_mask()
    d.ellipse([cx - 9, cy - 9, cx + 7, cy + 8], fill=255)
    fr.put(m, HOOD)
    # horns
    for hx, hh in ((1, 9), (5, 7)):
        m, d = fr.new_mask()
        d.polygon([(cx + hx - 2, cy - 5), (cx + hx + 2, cy - 5), (cx + hx + 3, cy - 5 - hh)], fill=255)
        fr.put(m, HORN, shade=False)
    # oni mask on the face
    m, d = fr.new_mask()
    d.polygon([(cx - 1, cy - 6), (cx + 6, cy - 6), (cx + 10, cy - 1), (cx + 9, cy + 7), (cx + 3, cy + 10), (cx - 1, cy + 6)], fill=255)
    fr.put(m, MASK)
    # brow, glowing eye, fang
    fr.pixel((cx + 4, cy - 3), OUTLINE)
    fr.pixel((cx + 5, cy - 3), OUTLINE)
    fr.pixel((cx + 6, cy - 2), OUTLINE)
    fr.pixel((cx + 5, cy - 1), (255, 214, 64))
    fr.pixel((cx + 6, cy - 1), (255, 240, 160))
    fr.pixel((cx + 4, cy + 4), OUTLINE)
    fr.pixel((cx + 5, cy + 4), OUTLINE)
    fr.pixel((cx + 6, cy + 4), OUTLINE)
    fr.pixel((cx + 7, cy + 4), OUTLINE)
    fr.pixel((cx + 5, cy + 5), (240, 236, 220))
    fr.pixel((cx + 7, cy + 5), (240, 236, 220))
    return hc


def draw_beads(fr, P):
    for i in range(7):
        t = i / 6
        u = -10 + t * 22
        v = -26 + math.sin(t * math.pi) * 9
        p = P(u, v)
        m, d = fr.new_mask()
        d.ellipse([p[0] - 1.5, p[1] - 1.5, p[0] + 1.5, p[1] + 1.5], fill=255)
        fr.put(m, BEAD, outline=False)


def draw_body(pose):
    """pose keys: hip, lean, legF/legB (thigh, shin), grip, club, breathe, tail, ground(bool),
    club_free (grip, angle) for a dropped club, white (silhouette)"""
    fr = Frame()
    lean = pose.get('lean', 0)
    hip = pose['hip']
    if pose.get('ground', True):
        # move the hip so the lowest foot rests on the ground line
        lows = []
        for side, key in ((4, 'legF'), (-4, 'legB')):
            hj = add(hip, rot((side, 3), lean))
            _, ankle = leg_points(hj, *pose[key])
            lows.append(ankle[1] + 2)
        hip = (hip[0], hip[1] + (GROUND - 1 - max(lows)))
    P = lambda u, v: add(hip, rot((u, v), lean))
    shoulderF, shoulderB = P(6, -24), P(-7, -24)
    grip = add(hip, pose['grip']) if 'grip' in pose else None
    club = pose.get('club')

    if 'club_free' in pose:
        g, a = pose['club_free']
        draw_club(fr, g, a)
    if grip is not None and club is not None and pose.get('club_behind'):
        draw_club(fr, grip, club)

    # back limbs
    if grip is not None:
        draw_arm(fr, shoulderB, grip, back=True, bend=pose.get('bendB', 1))
    else:
        draw_arm(fr, shoulderB, add(hip, pose.get('handB', (-12, 2))), back=True, bend=pose.get('bendB', 1))
    draw_leg(fr, P(-4, 3), *pose['legB'], back=True, foot_dir=pose.get('footB', 1))
    draw_leg(fr, P(4, 3), *pose['legF'], back=False, foot_dir=pose.get('footF', 1))
    neck, P = draw_torso(fr, hip, lean, pose.get('breathe', 0))
    draw_beads(fr, P)
    if not pose.get('head_last'):
        draw_head(fr, neck, lean, pose.get('tail', 0))
    if grip is not None:
        if club is not None and not pose.get('club_behind'):
            draw_club(fr, grip, club)
        dx, dy = vec(club, 6) if club is not None else (4, 0)
        draw_arm(fr, shoulderF, (grip[0] + dx, grip[1] + dy), back=False, bend=pose.get('bendF', 1))
    else:
        draw_arm(fr, shoulderF, add(hip, pose.get('handF', (12, 4))), back=False, bend=pose.get('bendF', 1))

    if pose.get('head_last'):
        draw_head(fr, neck, lean, pose.get('tail', 0))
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
def smash_arc(a0, a1, r, thick, centre_uv=(4, -22)):
    def fx(fr, hip):
        c = add(hip, centre_uv)
        m, d = fr.new_mask()
        outer, inner = [], []
        n = 24
        for i in range(n + 1):
            t = i / n
            a = a0 + (a1 - a0) * t
            w = thick * math.sin(math.pi * t) ** 0.8
            outer.append(add(c, vec(a, r)))
            inner.append(add(c, vec(a, r - w)))
        d.polygon(outer + inner[::-1], fill=255)
        mm = np.array(m) > 0
        fr.rgba[mm] = (250, 248, 255, 255)
    return fx


def dust(x_off, size):
    def fx(fr, hip):
        rng = np.random.default_rng(int(x_off * 10 + size))
        for k in range(7):
            px = hip[0] + x_off + rng.uniform(-size, size)
            py = GROUND - rng.uniform(0, size * 0.7)
            r = rng.uniform(2, 2 + size / 4)
            m, d = fr.new_mask()
            d.ellipse([px - r, py - r, px + r, py + r], fill=255)
            mm = (np.array(m) > 0) & (fr.rgba[:, :, 3] == 0)
            fr.rgba[mm] = (196, 186, 214, 255)
    return fx


# ---------------------------------------------------------------------------
# Animations
# ---------------------------------------------------------------------------
H = (CX, 96)
STANCE_F, STANCE_B = (28, 4), (-26, -6)


def idle():
    frames = []
    for i in range(6):
        b = [0, 1, 2, 2, 1, 0][i]
        frames.append(draw_body(dict(
            hip=H, lean=6, legF=(STANCE_F[0] + b * 2, STANCE_F[1] - b), legB=(STANCE_B[0] - b * 2, STANCE_B[1] + b),
            grip=(10, -12 + b), club=208, breathe=1 - b // 2, tail=i / 6 * 2 * math.pi, bendF=1, bendB=1)))
    return frames


def run():
    frames = []
    for i in range(8):
        p = i / 8 * 2 * math.pi
        tf = 38 * math.sin(p)
        tb = -38 * math.sin(p)
        sf = tf - (12 + 50 * max(0, -math.cos(p)))
        sb = tb - (12 + 50 * max(0, math.cos(p)))
        bob = abs(math.sin(p)) * 2
        frames.append(draw_body(dict(
            hip=(CX, 96 - bob), lean=16, legF=(tf, sf), legB=(tb, sb), grip=(12, -14), club=222,
            breathe=0, tail=p * 2)))
    return frames


def jump():
    return [draw_body(dict(hip=(CX, 92), lean=8, ground=False, legF=(70, -10), legB=(10, -60),
                           grip=(8, -22), club=200, tail=0.5 + k)) for k in range(2)]


def fall():
    return [draw_body(dict(hip=(CX, 92), lean=4, ground=False, legF=(30, 8), legB=(-12, -24),
                           grip=(14, -26), club=168, tail=2 + k, footB=1)) for k in range(2)]


def attack():
    poses = [
        # 0 anticipation: sink and draw the club back
        dict(hip=H, lean=-4, legF=(34, 2), legB=(-30, -10), grip=(-4, -26), club=212, tail=0, head_last=True),
        # 1 club raised high over the head
        dict(hip=H, lean=-10, legF=(36, 4), legB=(-32, -10), grip=(-8, -46), club=196, club_behind=True, head_last=True, tail=0.8, bendF=-1, bendB=-1),
        # 2 the swing begins
        dict(hip=H, lean=8, legF=(42, 6), legB=(-34, -12), grip=(12, -42), club=140, tail=1.6, bendF=-1, bendB=-1, head_last=True,
             fx=[smash_arc(200, 140, 46, 9)]),
        # 3 SMASH (hit frame)
        dict(hip=H, lean=22, legF=(52, 4), legB=(-40, -20), grip=(22, -22), club=74, tail=2.4,
             fx=[smash_arc(196, 72, 54, 16), dust(60, 10)]),
        # 4 follow through, club in the dirt
        dict(hip=H, lean=26, legF=(54, 4), legB=(-42, -22), grip=(22, -14), club=50, tail=3.2,
             fx=[smash_arc(120, 58, 54, 7), dust(62, 14)]),
        # 5 recover
        dict(hip=H, lean=14, legF=(40, 4), legB=(-32, -10), grip=(16, -16), club=110, tail=4.0),
    ]
    return [draw_body(p) for p in poses]


def take_hit():
    poses = [
        dict(hip=H, lean=-14, legF=(30, 4), legB=(-22, -4), grip=(2, -16), club=200, tail=0, white=True),
        dict(hip=H, lean=-18, legF=(32, 6), legB=(-20, -2), grip=(0, -14), club=206, tail=1),
        dict(hip=H, lean=-10, legF=(30, 4), legB=(-24, -4), grip=(4, -14), club=206, tail=2),
        dict(hip=H, lean=0, legF=(28, 4), legB=(-26, -6), grip=(8, -13), club=208, tail=3),
    ]
    return [draw_body(p) for p in poses]


def toppled(pose, angle, club_at=None):
    """render an upright pose, tip it over by `angle` degrees (clockwise = falling forward)
    and settle it back onto the ground line; optionally lay the dropped club beside it."""
    body = draw_body(pose)
    tipped = body.rotate(-angle, resample=Image.NEAREST, center=(CX, GROUND), expand=False)
    x0, y0, x1, y1 = tipped.getbbox()
    out = Image.new('RGBA', (FRAME, FRAME), (0, 0, 0, 0))
    shift_x = CX - (x0 + x1) // 2 + int(angle / 90 * 6)
    out.paste(tipped, (shift_x, GROUND - y1))
    if club_at is not None:
        fr = Frame()
        draw_club(fr, club_at, 90)
        club = fr.image()
        club.alpha_composite(out)
        out = club
    return out


def death():
    straight = dict(hip=H, lean=0, legF=(6, 0), legB=(-4, 0), handF=(8, 8), handB=(-6, 8), tail=3)
    frames = [draw_body(p) for p in [
        dict(hip=H, lean=-18, legF=(30, 6), legB=(-20, -2), grip=(0, -14), club=206, tail=0),
        dict(hip=H, lean=-12, legF=(40, 10), legB=(-10, 10), grip=(10, -8), club=150, tail=1),
        # dropped to the knees, club falls
        dict(hip=(CX, 108), lean=6, ground=False, legF=(70, 0), legB=(60, -80), handF=(14, 10), handB=(-4, 12),
             club_free=((CX + 14, 116), 112), tail=2),
        dict(hip=(CX, 110), lean=18, ground=False, legF=(72, 0), legB=(62, -82), handF=(18, 14), handB=(4, 14),
             club_free=((CX + 18, 123), 92), tail=2.5),
    ]]
    club = (CX + 30, 123)
    frames.append(toppled(dict(straight, lean=10, legF=(30, -20), legB=(20, -40)), 35, club))
    frames.append(toppled(straight, 70, club))
    frames.append(toppled(straight, 90, club))
    frames.append(toppled(straight, 90, club))
    return frames


def sheet(frames):
    img = Image.new('RGBA', (FRAME * len(frames), FRAME), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        img.paste(f, (i * FRAME, 0))
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    sets = {'Idle': idle(), 'Run': run(), 'Jump': jump(), 'Fall': fall(),
            'Attack1': attack(), 'Take Hit': take_hit(), 'Death': death()}
    for name, frames in sets.items():
        sheet(frames).save(os.path.join(OUT, name + '.png'))
        print(name, len(frames))


if __name__ == '__main__':
    main()
