"""Moving pictures of muscles: real bone and muscle shapes (BodyParts3D) moved around a joint.
Bones turn rigidly. Each muscle follows a path from where it starts to where it ends (sometimes over a
'via' point that stands for the kneecap or a strap of tissue), and gets thicker as the path gets shorter.
Pink = the path is getting shorter, blue = longer. This is geometry, not a measurement of a living body.
Same environment variables as make.py. Run: python3 -B tools/render/move.py [names]"""
import os, struct, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make import find, mesh

OUT = Path(__file__).resolve().parents[2] / "assets" / "point"
W, H, STEPS = 460, 520, 14
IVORY = (0.88, 0.84, 0.74)
SHORT, LONG, REST = (1.0, 0.16, 0.45), (0.22, 0.45, 1.0), (0.80, 0.34, 0.36)

def pts(*patterns):
    return np.concatenate([mesh(f)[0].reshape(-1, 3) for p in patterns for f in find(p)])

def top(p, mm=25):
    return p[p[:, 2] > p[:, 2].max() - mm].mean(0)

def bottom(p, mm=25):
    return p[p[:, 2] < p[:, 2].min() + mm].mean(0)

def rot(axis, deg):
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    t = np.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K

def turn(p, R, c):
    return (p - c) @ R.T + c

def between(a, b):
    """The smallest rotation that takes direction a to direction b, as (axis, degrees)."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    ax = np.cross(a, b)
    n = np.linalg.norm(ax)
    return (ax if n > 1e-8 else np.array([1.0, 0, 0])), np.degrees(np.arctan2(n, a @ b))

def along(v, path):
    """For each vertex: how far along the path (0..1), the nearest point there, and which piece of it."""
    seg = np.diff(path, axis=0)
    ln = np.linalg.norm(seg, axis=1)
    start = np.concatenate([[0], np.cumsum(ln)])
    best = np.full(len(v), np.inf); t = np.zeros(len(v))
    for i, (s, l) in enumerate(zip(seg, ln)):
        u = np.clip((v - path[i]) @ s / (l * l), 0, 1)
        d = np.linalg.norm(v - (path[i] + u[:, None] * s), axis=1)
        m = d < best
        best[m] = d[m]; t[m] = (start[i] + u[m] * l) / start[-1]
    return t

def point_at(t, path):
    seg = np.diff(path, axis=0)
    ln = np.linalg.norm(seg, axis=1)
    start = np.concatenate([[0], np.cumsum(ln)])
    s = t * start[-1]
    i = np.clip(np.searchsorted(start, s, side="right") - 1, 0, len(seg) - 1)
    return path[i] + ((s - start[i]) / ln[i])[:, None] * seg[i], i, start[-1]

def deform(tri, vn, rest, now):
    v = tri.reshape(-1, 3).astype(float)
    n = vn.reshape(-1, 3).astype(float)
    t = along(v, rest)
    base, i0, L0 = point_at(t, rest)
    new, _, L = point_at(t, now)
    off = v - base
    thick = 1 + (np.clip(np.sqrt(L0 / L), .72, 1.4) - 1) * np.sin(np.pi * np.clip(t, .04, .96))
    outv, outn = np.empty_like(v), np.empty_like(n)
    # the offset from the path turns with the path; hardly at all at the fixed end
    w = np.clip(t * 1.6 - .1, 0, 1)
    w = np.round(w * w * (3 - 2 * w) * 12) / 12
    which = point_at(t, now)[1]
    for i in np.unique(i0):
        axis, deg = between(rest[i + 1] - rest[i], now[i + 1] - now[i])
        for step in np.unique(w[i0 == i]):
            m = (i0 == i) & (w == step)
            R = rot(axis, deg * step)
            outv[m] = new[m] + (off[m] * thick[m][:, None]) @ R.T
            outn[m] = n[m] @ R.T
    return outv.reshape(-1, 3, 3).astype(np.float32), outn.reshape(-1, 3, 3).astype(np.float32), L

def pulled(f, path, place):
    """One muscle, stretched from where it starts to where it ends once the bones have moved."""
    mt, mn = mesh(f)
    v = mt.reshape(-1, 3).astype(float)
    # the two ends are where this very muscle begins and ends; the middle points are given
    full = [(top(v, 14) if path[0][0] is None else path[0][0], path[0][1])] + path[1:-1] + [
        (bottom(v, 14) if path[-1][0] is None else path[-1][0], path[-1][1])]
    rest = np.array([p for p, g in full], float)
    now = np.array([place(np.array([p], float), g)[0] for p, g in full])
    tri, vn, length = deform(mt, mn, rest, now)
    q = tri.reshape(-1, 3).astype(float)
    # right at its two ends the muscle is stuck to the bone and moves exactly with it
    for end, g in (full[0], full[-1]):
        a = np.clip((50 - np.linalg.norm(v - end, axis=1)) / 32, 0, 1)
        a = (a * a * (3 - 2 * a))[:, None]
        q = q * (1 - a) + place(v, g) * a
    return q.reshape(-1, 3, 3).astype(np.float32), vn, length

def draw(parts, azim, lo, hi):
    a = np.radians(azim)
    basis = np.stack([[np.cos(a), np.sin(a), 0], [0, 0, 1], [np.sin(a), -np.cos(a), 0]], axis=1).astype(np.float32)
    P = np.concatenate([p[0] @ basis for p in parts])
    N = np.concatenate([p[1] @ basis for p in parts])
    C = np.concatenate([np.tile(np.array(p[2], np.float32), (len(p[0]), 1)) for p in parts])
    w, h = W * 2, H * 2
    s = min(w * .92 / (hi[0] - lo[0]), h * .92 / (hi[1] - lo[1]))
    S = np.empty_like(P)
    S[..., 0] = (P[..., 0] - (lo[0] + hi[0]) / 2) * s + w / 2
    S[..., 1] = h / 2 - (P[..., 1] - (lo[1] + hi[1]) / 2) * s
    S[..., 2] = (hi[2] - P[..., 2]) * s * .35
    data = np.concatenate([S.reshape(len(S), 9), N.reshape(len(N), 9), C], axis=1).astype(np.float32)
    raw = subprocess.run([os.environ["RENDERER"]], input=struct.pack("<iii", w, h, len(data)) + data.tobytes(), capture_output=True, check=True).stdout
    im = Image.frombytes("RGBA", (w, h), raw).resize((W, H), Image.LANCZOS)
    bg = Image.new("RGBA", (W, H), (246, 244, 252, 255))
    bg.alpha_composite(im)
    return bg.convert("RGB"), basis

def make(name, azim, still, groups, muscles, crop=None):
    """still: [patterns] of bones that do not move. groups: {g: (patterns, axis, centre, degrees)}.
    muscles: [(pattern, [(point, group or None), ...])]"""
    def place(p, g, k):
        if g is None:
            return p
        _, axis, centre, deg = groups[g]
        R = rot(axis, deg * k)
        q = turn(p, R, centre)
        parent = PARENT.get((name, g))
        return place(q, parent, k) if parent else q

    def scene(k):
        parts = []
        for pat in still:
            for f in find(pat):
                parts.append((*mesh(f), IVORY))
        for g, (patterns, axis, centre, deg) in groups.items():
            for pat in patterns:
                for f in find(pat):
                    tri, vn = mesh(f)
                    q = place(tri.reshape(-1, 3).astype(float), g, k).reshape(-1, 3, 3).astype(np.float32)
                    qn = place(vn.reshape(-1, 3).astype(float) + centre, g, k) - place(np.array([centre], float), g, k)
                    parts.append((q, qn.reshape(-1, 3, 3).astype(np.float32), IVORY))
        lengths = []
        for pat, path in muscles:
            total = []
            for f in find(pat):
                q, vn, length = pulled(f, path, lambda p, g: place(p, g, k))
                parts.append((q, vn, REST))
                total.append(length)
            lengths.append(float(np.mean(total)))
        return parts, lengths

    ks = [(1 - np.cos(np.pi * i / STEPS)) / 2 for i in range(STEPS + 1)]
    scenes = [scene(k) for k in ks]
    colours = []
    for j in range(len(muscles)):
        change = scenes[-1][1][j] / scenes[0][1][j] - 1
        colours.append(REST if abs(change) < .025 else (SHORT, LONG) if change < 0 else (LONG, SHORT))
    a = np.radians(azim)
    basis = np.stack([[np.cos(a), np.sin(a), 0], [0, 0, 1], [np.sin(a), -np.cos(a), 0]], axis=1)
    every = np.concatenate([p[0].reshape(-1, 3)[::7] for s in scenes[::3] + scenes[-1:] for p in s[0]]) @ basis
    if crop:
        every = every[(every[:, 1] >= crop[0]) & (every[:, 1] <= crop[1])]
    lo, hi = every.min(0), every.max(0)
    count = [len(find(p)) for p, _ in muscles]

    def frame(i, back):
        parts = list(scenes[i][0])
        at = len(parts) - sum(count)
        for c, n in zip(colours, count):
            for _ in range(n):
                tri, vn, _c = parts[at]
                parts[at] = (tri, vn, c if c is REST else c[1 if back else 0])
                at += 1
        return draw(parts, azim, lo, hi)[0]

    frames = [frame(i, False) for i in range(STEPS + 1)] + [frame(i, True) for i in range(STEPS, -1, -1)]
    times = [80] * len(frames)
    for i in (0, STEPS, STEPS + 1, len(frames) - 1):
        times[i] = 380
    frames[0].save(OUT / f"move-{name}.webp", save_all=True, append_images=frames[1:], duration=times, loop=0, quality=70, method=4)
    print(name, [f"{scenes[-1][1][j] / scenes[0][1][j]:.2f}" for j in range(len(muscles))], (OUT / f"move-{name}.webp").stat().st_size // 1024, "KB", flush=True)
    return frames

PARENT = {}
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
F, B = np.array([0, -1.0, 0]), np.array([0, 1.0, 0])   # forward, back
R_ = np.array([-1.0, 0, 0])                             # to the person's right
UP = np.array([0, 0, 1.0])
HAND_R = r"^(?=.*right).*(metacarpal|phalanx of .*(finger|thumb))|^right (scaphoid|lunate|triquetral|pisiform|trapezium|trapezoid|capitate|hamate)$"
FOOT_R = r"^right (calcaneus|talus)$|^(?=.*right).*(metatarsal|cuneiform bone|navicular bone of|cuboid|phalanx of .*toe)"

def scenes():
    hum, rad, uln, sca = pts(r"^right humerus$"), pts(r"^right radius$"), pts(r"^right ulna$"), pts(r"^right scapula$")
    fem, tib, hip = pts(r"^right femur$"), pts(r"^right tibia$"), pts(r"^right hip bone$")
    elbow, shoulder = bottom(hum, 28), top(hum, 40)
    knee, hipj = bottom(fem, 30), None
    head = top(fem, 45)
    hipj = head + np.array([-22.0, 0, 0]) if False else fem[fem[:, 2] > fem[:, 2].max() - 40]
    hipj = hipj[hipj[:, 0] > np.percentile(hipj[:, 0], 60)].mean(0)
    ankle = pts(r"^right talus$").mean(0)
    A = {}

    biceps_o = top(sca, 30)
    A["elbow"] = dict(azim=270, still=[r"^right (scapula|clavicle|humerus)$"],
        groups={"fore": ([r"^right (radius|ulna)$", HAND_R], X, elbow, -115)},
        muscles=[(r"right biceps brachii", [(None, None), (bottom(pts(r"long head of right biceps brachii"), 14), "fore")]),
                 (r"right brachialis", [(elbow + UP * 160 + F * 8, None), (top(uln, 70) - UP * 20 + F * 12, "fore")]),
                 (r"right triceps brachii", [(shoulder - UP * 35 + B * 28, None), (elbow + B * 24, "fore")])])

    A["knee"] = dict(azim=270, still=[r"^right (hip bone|femur)$"],
        groups={"shin": ([r"^right (tibia|fibula)$", FOOT_R], X, knee, 105), "cap": ([r"^right patella$"], X, knee, 48)},
        muscles=[(r"right (rectus femoris|vastus lateralis|vastus medialis|vastus intermedius)", [(hipj + F * 40, None), (knee + F * 48 + UP * 15, "cap"), (top(tib, 70) + F * 22, "shin")]),
                 (r"(long head of right biceps femoris|right semitendinosus|right semimembranosus)", [(bottom(hip, 30) + B * 12, None), (top(tib, 50) + B * 22, "shin")])])

    heel = pts(r"^right calcaneus$"); heel = heel[heel[:, 1] > np.percentile(heel[:, 1], 94)].mean(0)
    mid = pts(r"^right medial cuneiform|^right .*first metatarsal|medial cuneiform bone of right").mean(0) if False else pts(FOOT_R).mean(0) + F * 15 + UP * 8
    A["ankle"] = dict(azim=270, still=[r"^right (femur|tibia|fibula|patella)$"],
        groups={"foot": ([FOOT_R], X, ankle, 40)},
        muscles=[(r"right gastrocnemius|right calcaneal tendon", [(top(pts(r"right gastrocnemius"), 14), None), (heel, "foot")]),
                 (r"right soleus", [(None, None), (heel, "foot")]),
                 (r"right tibialis anterior", [(top(tib, 60) + F * 10, None), (ankle + F * 42 + UP * 30, None), (mid, "foot")])])

    ssp = pts(r"right supraspinatus")
    ins = hum[(hum[:, 2] > shoulder[2] - 150) & (hum[:, 2] < shoulder[2] - 120)].mean(0)
    acr = sca[sca[:, 0] < np.percentile(sca[:, 0], 3)].mean(0)
    A["shoulder"] = dict(azim=180, still=[r"^(right|left) \w+ rib$", r"thoracic vertebra|cervical vertebra"],
        groups={"blade": ([r"^right (scapula|clavicle)$"], Y, shoulder, 28),
                "arm": ([r"^right (humerus|radius|ulna)$", HAND_R], Y, shoulder, 85)},
        muscles=[(r"right deltoid", [(None, "blade"), (shoulder + R_ * 36, None), (None, "arm")]),
                 (r"right supraspinatus", [(ssp[ssp[:, 0] > np.percentile(ssp[:, 0], 94)].mean(0), "blade"), (ssp[ssp[:, 0] < np.percentile(ssp[:, 0], 6)].mean(0), "arm")])])

    # hip: lifting the thigh forward and back
    A["hip"] = dict(azim=270, still=[r"^right hip bone$", r"lumbar vertebra|^sacrum$"],
        groups={"leg": ([r"^right (femur|patella|tibia|fibula)$", FOOT_R], X, hipj, -70)},
        muscles=[(r"right gluteus maximus", [(top(hip, 90) + B * 55, None), (hipj + B * 55, None), (hipj - UP * 115 + B * 12, "leg")]),
                 (r"right (psoas major|iliacus)", [(None, None), (hipj + F * 40, None), (None, "leg")])])
    return A

if __name__ == "__main__":
    all_ = scenes()
    PARENT[("shoulder", "arm")] = None
    for name, cfg in all_.items():
        if sys.argv[1:] and name not in sys.argv[1:]:
            continue
        frames = make(name, **cfg)
        sheet = Image.new("RGB", (W * 3, H), "white")
        for i, k in enumerate((0, STEPS // 2, STEPS)):
            sheet.paste(frames[k], (W * i, 0))
        sheet.save(f"/tmp/mv/{name}.png")
