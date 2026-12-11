"""The pictures for ideas (planes, directions, breathing, balance...) made from the same body scan.
Same environment variables as make.py. Run: python3 -B tools/render/ideas.py [names]"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make import find, mesh, SKELETON, SPINE, DISC, RIBS, HEAD, FOOT, HAND, ALL_M
import move
from move import pts, top, bottom, rot, turn, pulled, OUT, IVORY, X, Y, Z, UP, HAND_R, FOOT_R

PINK, BLUE, GREEN, GOLD, INK, BG = (1.0, .16, .45), (.22, .45, 1.0), (.04, .66, .46), (.98, .74, .18), (18, 18, 40), (246, 244, 252)
CPINK, CBLUE, CGREEN = (214, 0, 95), (43, 69, 232), (8, 128, 94)
MUSCLE = (.80, .34, .36)
W, H = 640, 680
FONT = next(str(p) for n in ("Heebo*", "Rubik*", "Assistant*", "DejaVuSans-Bold*") for p in Path("/usr/share/fonts").rglob(n + ".ttf") if "Italic" not in p.name)

def font(size):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_axes([700] if len(f.get_variation_axes()) == 1 else [100, 700])
    except OSError:
        pass
    return f

def whole(patterns, colour, fn=None):
    out = []
    for p in patterns:
        for f in find(p):
            tri, vn = mesh(f)
            if fn:
                tri = fn(tri.reshape(-1, 3).astype(float)).reshape(-1, 3, 3).astype(np.float32)
            out.append((tri, vn, colour))
    return out

class View:
    """A camera that stays put, so that every frame of an animation has the same framing."""
    def __init__(self, azim, points, w=W, h=H, top_=90, bottom_=90, elev=0):
        a = np.radians(azim)
        self.azim, self.w, self.h = azim, w, h
        e = np.radians(elev)
        toward, up = np.array([np.sin(a), -np.cos(a), 0]), np.array([0, 0, 1.0])
        self.basis = np.stack([[np.cos(a), np.sin(a), 0], up * np.cos(e) - toward * np.sin(e), toward * np.cos(e) + up * np.sin(e)], axis=1)
        q = points @ self.basis
        lo, hi = q.min(0), q.max(0)
        self.s = min(w * .9 / (hi[0] - lo[0]), (h - top_ - bottom_) / (hi[1] - lo[1]))
        self.mid = (lo + hi) / 2
        self.cy = top_ + (h - top_ - bottom_) / 2
        self.depth = hi[2]

    def at(self, p):
        q = np.asarray(p, float) @ self.basis
        return ((q[0] - self.mid[0]) * self.s + self.w / 2, self.cy - (q[1] - self.mid[1]) * self.s)

    def render(self, parts):
        P = np.concatenate([p[0] @ self.basis.astype(np.float32) for p in parts])
        N = np.concatenate([p[1] @ self.basis.astype(np.float32) for p in parts])
        C = np.concatenate([np.tile(np.array(p[2], np.float32), (len(p[0]), 1)) for p in parts])
        w, h, s = self.w * 2, self.h * 2, self.s * 2
        S = np.empty_like(P)
        S[..., 0] = (P[..., 0] - self.mid[0]) * s + w / 2
        S[..., 1] = self.cy * 2 - (P[..., 1] - self.mid[1]) * s
        S[..., 2] = (self.depth - P[..., 2]) * s * .35 + 10
        data = np.concatenate([S.reshape(len(S), 9), N.reshape(len(N), 9), C], axis=1).astype(np.float32)
        raw = move.subprocess.run([move.os.environ["RENDERER"]], input=move.struct.pack("<iii", w, h, len(data)) + data.tobytes(), capture_output=True, check=True).stdout
        return Image.frombytes("RGBA", (w, h), raw).resize((self.w, self.h), Image.LANCZOS)

    def picture(self, parts):
        bg = Image.new("RGBA", (self.w, self.h), BG + (255,))
        bg.alpha_composite(self.render(parts))
        return bg

def write(im, xy, words, colour=INK, size=30, anchor="mm"):
    ImageDraw.Draw(im).text(xy, words, font=font(size), fill=colour, anchor=anchor, direction="rtl", stroke_width=5, stroke_fill=BG)

def arrow(im, a, b, colour, width=9):
    d = ImageDraw.Draw(im)
    a, b = np.array(a, float), np.array(b, float)
    u = (b - a) / np.linalg.norm(b - a)
    n = np.array([-u[1], u[0]])
    d.line([tuple(a), tuple(b - u * 18)], fill=colour, width=width)
    d.polygon([tuple(b), tuple(b - u * 28 + n * 15), tuple(b - u * 28 - n * 15)], fill=colour)

def save(name, frames, ms=90, hold=()):
    frames = [f.convert("RGB") for f in frames]
    if len(frames) == 1:
        frames[0].save(OUT / f"idea-{name}.webp", quality=85, method=6)
    else:
        times = [ms] * len(frames)
        for i in hold:
            times[i] = 900
        frames[0].save(OUT / f"idea-{name}.webp", save_all=True, append_images=frames[1:], duration=times, loop=0, quality=72, method=4)
    sheet = Image.new("RGB", (frames[0].width * 3, frames[0].height), "white")
    for i, k in enumerate((0, len(frames) // 4, len(frames) // 2)):
        sheet.paste(frames[k], (frames[0].width * i, 0))
    sheet.save(f"/tmp/mv/idea-{name}.png")
    print(name, (OUT / f"idea-{name}.webp").stat().st_size // 1024, "KB", flush=True)

def swing(n=10):
    """0 -> 1 -> 0, easing in and out."""
    ks = [(1 - np.cos(np.pi * i / n)) / 2 for i in range(n + 1)]
    return ks + ks[::-1]

def every(parts):
    return np.concatenate([p[0].reshape(-1, 3)[::5] for p in parts])

BONES = [(p, IVORY) for p in SKELETON]

def body(muscles=True):
    out = []
    for p, c in BONES:
        out += whole([p], IVORY)
    out += whole([DISC, r"costal cartilage"], (.62, .78, .85))
    if muscles:
        for p, _ in ALL_M:
            out += whole([p], MUSCLE)
    return out

def directions():
    parts = body()
    v = View(0, every(parts), top_=30, bottom_=30)
    im = v.picture(parts)
    hum, rad = pts(r"^right humerus$"), pts(r"^right radius$")
    mid = np.array([0, 0, pts(r"^sternum|manubrium").mean(0)[2]])
    c = v.at(mid)
    ImageDraw.Draw(im).line([(v.w / 2, 20), (v.w / 2, v.h - 20)], fill=(120, 120, 140), width=2)
    sh, wr = np.array(v.at(top(hum, 30))), np.array(v.at(bottom(rad, 20)))
    off = np.array([-52, 0])
    m = (sh + wr) / 2
    arrow(im, m + off + (0, -12), sh + off * .7, CGREEN)
    arrow(im, m + off + (0, 12), wr + off, CPINK)
    write(im, (100, sh[1] - 62), "פרוקסימלי", CGREEN, 32); write(im, (100, sh[1] - 28), "קרוב לגו", INK, 23)
    write(im, (100, wr[1] + 34), "דיסטלי", CPINK, 32); write(im, (100, wr[1] + 68), "רחוק מהגו", INK, 23)
    y = c[1] + 40
    arrow(im, (v.w - 70, y), (v.w / 2 + 14, y), CBLUE)
    write(im, (v.w - 95, y - 64), "מדיאלי", CBLUE, 34); write(im, (v.w - 95, y - 30), "אל האמצע", INK, 24)
    arrow(im, (v.w / 2 + 14, y + 140), (v.w - 70, y + 140), CPINK)
    write(im, (v.w - 95, y + 80), "לטרלי", CPINK, 34); write(im, (v.w - 95, y + 114), "אל הצד", INK, 24)
    save("directions", [im])

def planes():
    parts = body(muscles=False)
    all_ = every(parts)
    lo, hi = all_.min(0), all_.max(0)
    centre = np.array([0, (lo[1] + hi[1]) / 2, pts(r"^sacrum$").mean(0)[2]])
    panels = []
    for axis, name, sub, rgb, azim in ((0, "סגיטלי", "ימין | שמאל", (43, 69, 232), 52), (1, "פרונטלי", "קדימה | אחורה", (214, 0, 95), 34),
                                      (2, "טרנסוורסלי", "למעלה | למטה", (8, 128, 94), 28)):
        v = View(azim, all_, 330, 700, 45, 130, elev=20)
        toward = v.basis[:, 2].copy()
        if axis == 2:
            toward = UP
        near = 1 if toward[axis] > 0 else -1
        def side(sign):
            out = []
            for tri, vn, c in parts:
                keep = (tri[:, :, axis].mean(1) - centre[axis]) * sign >= 0
                if keep.any():
                    out.append((tri[keep], vn[keep], c))
            return out
        im = v.picture(side(-near))
        other = [k for k in (0, 1, 2) if k != axis]
        half = {0: 270, 1: 250, 2: None}
        corners = []
        for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            p = centre.copy()
            if axis == 2:
                p[0] += i * 330; p[1] += j * 250
            else:
                p[other[0]] += i * (230 if other[0] == 1 else 360)
                p[2] = lo[2] - 20 if j < 0 else hi[2] + 20
            corners.append(v.at(p))
        sheet = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sheet).polygon(corners, fill=rgb + (70,), outline=rgb + (255,), width=4)
        im.alpha_composite(sheet)
        im.alpha_composite(v.render(side(near)))
        write(im, (165, 636), name, rgb, 34); write(im, (165, 676), sub, INK, 24)
        panels.append(im)
    out = Image.new("RGBA", (990, 700), BG + (255,))
    for k, p in enumerate(panels):
        out.alpha_composite(p, (330 * (2 - k), 0))
    save("planes", [out])

def tissues():
    leg = [r"^right (tibia|fibula)$", FOOT_R]
    shown = (whole(leg, IVORY) + whole([r"right soleus", r"right tibialis posterior"], PINK) + whole([r"right calcaneal tendon"], BLUE)
             + whole([r"^right long plantar ligament$"], GREEN))
    v = View(90, every(shown), 520, 680, 20, 20)
    a = v.picture(shown)
    tendon, lig = pts(r"right calcaneal tendon"), pts(r"^right long plantar ligament$")
    mus, bone = pts(r"right soleus"), pts(r"^right tibia$")
    def tag(im, view, point, to, words, colour, sub):
        p = view.at(point)
        arrow(im, to, p, colour, 6)
        write(im, (to[0], to[1] - 40), words, colour, 32)
        write(im, (to[0], to[1] - 10), sub, INK, 20)
    tag(a, v, mus.mean(0), (465, 150), "שריר", CPINK, "מושך")
    tag(a, v, tendon[tendon[:, 2] < np.percentile(tendon[:, 2], 45)].mean(0), (462, 420), "גיד", CBLUE, "שריר לעצם")
    tag(a, v, bone[abs(bone[:, 2] - np.percentile(bone[:, 2], 50)) < 40].mean(0), (80, 230), "עצם", INK, "נושאת")
    tag(a, v, lig.mean(0), (90, 500), "רצועה", CGREEN, "עצם לעצם")
    ribs = whole([r"^(right|left) \w+ rib$", r"sternum|manubrium|xiphoid", r"thoracic vertebra"], IVORY) + whole([r"costal cartilage"], (.15, .72, .92))
    v2 = View(0, every(ribs), 360, 680, 130, 60)
    b = v2.picture(ribs)
    cart = pts(r"right seventh costal cartilage")
    tag(b, v2, cart.mean(0), (180, 650), "סחוס", (0, 110, 160), "כאן: בין הצלעות לעצם החזה")
    out = Image.new("RGBA", (880, 700), BG + (255,))
    out.alpha_composite(a, (360, 10)); out.alpha_composite(b, (0, 10))
    save("tissues", [out])

def arm_bits():
    hum, rad = pts(r"^right humerus$"), pts(r"^right radius$")
    elbow, shoulder = bottom(hum, 28), top(hum, 40)
    return elbow, shoulder

def contract():
    elbow, _ = arm_bits()
    end = bottom(pts(r"long head of right biceps brachii"), 14)
    still = whole([r"^right (scapula|clavicle|humerus)$"], IVORY)
    def scene(k, colour):
        fore = lambda p: turn(p, rot(X, -100 * k), elbow)
        place = lambda p, g: fore(p) if g else p
        parts = still + whole([r"^right (radius|ulna)$", HAND_R], IVORY, fore)
        for f in find(r"right biceps brachii"):
            q, vn, _ = pulled(f, [(None, None), (end, "fore")], place)
            parts.append((q, vn, colour))
        hand = fore(pts(r"^(?=.*right).*metacarpal")).mean(0)
        return parts + weight(hand, 34)
    v = View(270, np.concatenate([every(scene(k, MUSCLE)) for k in (0, .5, 1)]), top_=20, bottom_=130)
    frames, hold = [], []
    steps = [(1 - np.cos(np.pi * i / 9)) / 2 for i in range(10)]
    phases = ([(k, PINK, CPINK, "מרימים: השריר עובד ומתקצר", "קונצנטרי") for k in steps]
              + [(1, GOLD, (150, 100, 0), "מחזיקים: עובד באותו אורך", "איזומטרי")] * 2
              + [(k, BLUE, CBLUE, "מורידים לאט: עובד ומתארך", "אקסצנטרי") for k in steps[::-1]])
    cache = {}
    for i, (k, c, ink, words, name) in enumerate(phases):
        im = v.picture(scene(k, c))
        write(im, (W / 2, H - 92), words, ink, 36); write(im, (W / 2, H - 42), name, INK, 34)
        frames.append(im)
    save("contract", frames, 130, hold=(9, 10, 11, len(phases) - 1))

def box(centre, size, colour):
    c = np.array(centre, float)
    tri, nor = [], []
    for axis in range(3):
        for s in (-1, 1):
            n = np.zeros(3); n[axis] = s
            a, b = np.eye(3)[(axis + 1) % 3], np.eye(3)[(axis + 2) % 3]
            q = [c + (n + i * a + j * b) * size for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            tri += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
            nor += [[n] * 3] * 2
    return [(np.array(tri, np.float32), np.array(nor, np.float32), colour)]

def weight(centre, r):
    return box(centre, r, (.16, .2, .45))

def lever():
    base = whole([SPINE, DISC, RIBS, HEAD, r"^(right|left) (hip bone|femur|patella|tibia|fibula|calcaneus|talus)$", FOOT,
                  r"^(right|left) (scapula|clavicle)$"], IVORY)
    hum = pts(r"^right humerus$")
    elbow, shoulder = bottom(hum, 28), top(hum, 40)
    def scene(k):
        parts = list(base)
        for sidename, mirror in (("right", 1), ("left", -1)):
            h = pts(rf"^{sidename} humerus$")
            e, s = bottom(h, 28), top(h, 40)
            upper = lambda p: turn(p, rot(X, -82 * k), s)
            lower = lambda p, e=e: upper(turn(p, rot(X, -95 * (1 - k)), e))
            parts += whole([rf"^{sidename} humerus$"], IVORY, upper)
            parts += whole([rf"^{sidename} (radius|ulna)$", rf"^(?=.*{sidename}).*(metacarpal|phalanx of .*(finger|thumb))"], IVORY, lower)
            if mirror == 1:
                hand = lower(pts(r"^(?=.*right).*metacarpal")).mean(0)
        hand = hand.copy(); hand[0] = 0
        tone = tuple(np.array(MUSCLE) * (1 - k) + np.array(PINK) * k)
        parts += whole([r"longissimus|iliocostalis|spinalis"], tone)
        return parts + box(hand + UP * 25, 75, (.22, .35, .85)), hand
    v = View(270, np.concatenate([every(scene(k)[0]) for k in (0, 1)]), top_=20, bottom_=110)
    frames = []
    for k in swing():
        parts, hand = scene(k)
        im = v.picture(parts)
        if k < .5:
            write(im, (W / 2, H - 62), "קרוב לגוף: לגב קל יותר", CGREEN, 36)
        else:
            write(im, (W / 2, H - 62), "רחוק מהגוף: הגב עובד קשה", CPINK, 36)
        frames.append(im)
    save("lever", frames, 110, hold=(0, 10, 11))

def balance():
    parts = body(muscles=True)
    ankle = pts(r"^right talus$").mean(0)
    com = pts(r"^sacrum$").mean(0) + np.array([0, -45.0, 0])
    com[0] = 0
    foot = pts(FOOT_R, r"^right calcaneus$")
    heel, toe = foot[:, 1].max(), foot[:, 1].min()
    floor = foot[:, 2].min()
    footparts = whole([FOOT_R], IVORY) + whole([r"^left (calcaneus|talus)$", r"^(?=.*left).*(metatarsal|cuneiform bone|navicular bone of|cuboid|phalanx of .*toe)"], IVORY)
    footids = {id(p[0]) for p in footparts}
    isfoot = lambda tri: tri[:, :, 2].max() < ankle[2] + 10
    def scene(k):
        R = rot(X, 15 * k)
        return [(tri, vn, c) if isfoot(tri) else (turn(tri.reshape(-1, 3), R, ankle).reshape(-1, 3, 3).astype(np.float32), vn @ R.T.astype(np.float32), c) for tri, vn, c in parts]
    v = View(270, np.concatenate([every(scene(k)) for k in (0, 1)]), top_=20, bottom_=130)
    frames = []
    for k in swing():
        c = turn(com[None], rot(X, 15 * k), ankle)[0]
        im = v.picture(scene(k))
        inside = heel >= c[1] >= toe
        ink = CGREEN if inside else CPINK
        d = ImageDraw.Draw(im)
        x, y = v.at(c)
        fy = v.at([0, heel, floor])[1]
        d.line([v.at([0, heel, floor]), v.at([0, toe, floor])], fill=ink, width=14)
        for yy in range(int(y), int(fy), 20):
            d.line([(x, yy), (x, min(yy + 11, fy))], fill=ink, width=5)
        d.ellipse([x - 15, y - 15, x + 15, y + 15], fill=ink, outline=(255, 255, 255), width=4)
        write(im, (W / 2, H - 82), "מרכז הכובד מעל כפות הרגליים: יציבים" if inside else "מרכז הכובד יצא מהבסיס: נופלים", ink, 32)
        write(im, (W / 2, H - 38), "הפס בתחתית הוא בסיס התמיכה", INK, 22)
        frames.append(im)
    save("balance", frames, 120, hold=(0, 10, 11))

def tilt():
    hipbones = pts(r"^(right|left) hip bone$")
    femur = pts(r"^right femur$")
    h = femur[femur[:, 2] > femur[:, 2].max() - 40]
    joint = h[h[:, 0] > np.percentile(h[:, 0], 60)].mean(0)
    still = whole([r"^(right|left) femur$"], IVORY)
    def scene(k):
        deg = -16 + 32 * k
        parts = list(still)
        parts += whole([r"^(right|left) hip bone$", r"^(sacrum|coccyx)$"], (.99, .78, .36), lambda p: turn(p, rot(X, deg), joint))
        for part, word in enumerate(("fifth", "fourth", "third", "second", "first")):
            parts += whole([rf"^{word} lumbar vertebra"], IVORY, lambda p, f=1 - part * .2: turn(p, rot(X, deg * f), joint))
        return parts
    seen = np.concatenate([every(scene(k)) for k in (0, 1)])
    v = View(270, seen[seen[:, 2] >= joint[2] - 230], top_=20, bottom_=110)
    frames = []
    for k in swing():
        im = v.picture(scene(k))
        ImageDraw.Draw(im).rectangle([0, H - 105, W, H], fill=BG)
        write(im, (W / 2, H - 55), "הטיה קדימה" if k > .66 else "הטיה אחורה" if k < .33 else "אמצע", CPINK if k > .66 else CBLUE if k < .33 else INK, 40)
        frames.append(im)
    save("tilt", frames, 110, hold=(0, 10, 11))

def breath():
    cage = pts(r"^(right|left) \w+ rib$")
    mid = cage.mean(0)
    dia = pts(r"^diaphragm$")
    zlo, zhi = np.percentile(dia[:, 2], 5), dia[:, 2].max()
    def scene(k):
        wide = lambda p: (p - mid) * np.array([1 + .06 * k, 1 + .05 * k, 1]) + mid + UP * 10 * k
        def flat(p):
            w = np.clip((p[:, 2] - zlo) / (zhi - zlo), 0, 1)
            return p - np.outer(w * 38 * k, UP)
        parts = whole([r"thoracic vertebra|lumbar vertebra"], IVORY)
        for tri, vn, c in whole([r"^(right|left) \w+ rib$", r"costal cartilage"], IVORY, wide):
            keep = tri[:, :, 1].mean(1) > mid[1] - 15
            parts.append((tri[keep], vn[keep], c))
        return parts + whole([r"^diaphragm$"], PINK, flat)
    v = View(0, np.concatenate([every(scene(k)) for k in (0, 1)]), top_=20, bottom_=110)
    frames = []
    ks = swing()
    for i, k in enumerate(ks):
        im = v.picture(scene(k))
        inhale = i <= len(ks) // 2 - 1
        write(im, (W / 2, H - 82), "שאיפה: הסרעפת יורדת" if inhale else "נשיפה: הסרעפת עולה", CPINK if inhale else CBLUE, 38)
        write(im, (W / 2, H - 36), "הצלעות הקדמיות הוסרו כדי שיראו פנימה", INK, 22)
        frames.append(im)
    save("breath", frames, 160, hold=(0, 10, 11))

def rotate():
    elbow, shoulder = arm_bits()
    forward = rot(X, -90)
    axis = shoulder - elbow
    still = whole([r"^right (scapula|clavicle)$"], IVORY)
    ends = {}
    for name in (r"right subscapularis", r"right infraspinatus"):
        p = pts(name)
        ends[name] = (p[p[:, 0] > np.percentile(p[:, 0], 90)].mean(0), p[p[:, 0] < np.percentile(p[:, 0], 5)].mean(0))
    def scene(k):
        deg = -55 + 110 * k
        R = rot(axis, deg)
        spin = lambda p: turn(p, R, shoulder)
        parts = still + whole([r"^right humerus$"], IVORY, spin)
        parts += whole([r"^right (radius|ulna)$", HAND_R], IVORY, lambda p: spin(turn(p, forward, elbow)))
        for name, colour in ((r"right subscapularis", GOLD), (r"right infraspinatus", GREEN)):
            for f in find(name):
                q, vn, _ = pulled(f, [(ends[name][0], None), (ends[name][1], "arm")], lambda p, g: spin(p) if g else p)
                parts.append((q, vn, colour))
        return parts
    v = View(325, np.concatenate([every(scene(k)) for k in (0, .5, 1)]), top_=20, bottom_=120)
    frames = []
    ks = swing()
    for i, k in enumerate(ks):
        im = v.picture(scene(k))
        inward = i < len(ks) // 2
        write(im, (W / 2, H - 88), "סיבוב פנימה: עובד התת-שכמתי (צהוב)" if inward else "סיבוב החוצה: עובד האינפרה-ספינטוס (ירוק)",
              (140, 92, 0) if inward else CGREEN, 30)
        write(im, (W / 2, H - 40), "הזרוע מסתובבת סביב עצמה", INK, 28)
        frames.append(im)
    save("rotate", frames, 120, hold=(0, 10, 11))

if __name__ == "__main__":
    for name in sys.argv[1:] or ["directions", "planes", "tissues", "contract", "lever", "balance", "tilt", "breath", "rotate"]:
        globals()[name]()
