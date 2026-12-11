"""Poses the BodyParts3D skeleton (rigid bones, spine bending vertebra by vertebra) and renders the yoga pictures,
plus the front views used by the body map. Same environment variables as make.py."""
import json, struct, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make
from make import find, mesh, OUT, IVORY, CART

def v(r, f, u):
    """Directions in the person's own terms (right, forward, up) -> model space."""
    a = np.array([-r, -f, u], float)
    return a / np.linalg.norm(a)

def S(deg):
    """A direction in the side plane: 0 = up, 90 = forward, 180 = down."""
    return v(0, np.sin(np.radians(deg)), np.cos(np.radians(deg)))

def frame(d, ref):
    d = d / np.linalg.norm(d)
    ref = ref - d * np.dot(ref, d)
    ref = ref / np.linalg.norm(ref)
    return np.stack([d, ref, np.cross(d, ref)], axis=1)

def turn(rest_d, rest_ref, d, ref):
    return frame(d, ref) @ frame(rest_d, rest_ref).T

def blend(A, B, t):
    """Rotation part of the way from A to B."""
    R = B @ A.T
    angle = np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))
    if angle < 1e-6:
        return A
    axis = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2 * np.sin(angle))
    K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    a = angle * t
    return (np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K) @ A

UP, FWD, DOWN = v(0, 0, 1), v(0, 1, 0), v(0, 0, -1)
J = {}
for side, sx in (("right", -1), ("left", 1)):
    J[side] = {k: np.array([sx * x, y, z], float) for k, (x, y, z) in
               dict(hip=(85, -85, 815), knee=(74, -66, 405), ankle=(73, -66, 65), shoulder=(170, -70, 1318), elbow=(213, -68, 1048), wrist=(262, -108, 828)).items()}
ORD = "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth".split()
LUMBAR = [f"{ORD[i]} lumbar vertebra" for i in (4, 3, 2, 1, 0)]
NECK = [f"{ORD[i]} cervical vertebra" for i in (6, 5, 4, 3, 2)] + ["axis", "atlas"]

def ids(pattern):
    try:
        return find(pattern)
    except AssertionError:
        return []

def centre(fid):
    return mesh(fid)[0].reshape(-1, 3).mean(0)

def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def skin(fid, chain):
    """chain: [(height, transform)] from low to high. Each vertex mixes the two transforms around its resting height."""
    tri, vn = mesh(fid)
    p, n = tri.reshape(-1, 3).astype(float), vn.reshape(-1, 3).astype(float)
    heights = np.array([h for h, _ in chain], float)
    weights = np.stack([np.interp(p[:, 2], heights, np.eye(len(chain))[k]) for k in range(len(chain))], axis=1)
    out, normals = np.zeros_like(p), np.zeros_like(n)
    for k, (_, (R, rest, new)) in enumerate(chain):
        out += weights[:, [k]] * ((p - rest) @ R.T + new)
        normals += weights[:, [k]] * (n @ R.T)
    return out, normals, p

def muscles(T):
    """Muscles stretched between the posed bones. T holds the transform of every body segment."""
    out = []
    colours = {}
    for pattern, colour in make.ALL_M:
        for fid in find(pattern):
            colours[fid] = (colour, pattern)
    names = {fid: name for name, fid in make.NAMES.items()}
    for fid, (colour, _) in colours.items():
        name = names[fid]
        side = "left" if "left" in name.split() else "right"
        t = T[side]
        if any(w in name for w in ("rectus abdominis", "external oblique")):
            chain = [(930, T["pelvis"]), (1030, T["lumbar"]), (1150, T["chest"])]
        elif any(w in name for w in ("trapezius",)):
            chain = [(1370, T["chest"]), (1520, T["head"])]
        elif any(w in name for w in ("biceps brachii", "triceps brachii")):
            chain = [(1010, t["forearm"]), (1085, t["arm"]), (1270, t["arm"]), (1340, T["chest"])]
        elif "deltoid" in name:
            chain = [(1255, t["arm"]), (1345, T["chest"])]
        elif any(w in name for w in ("pectoralis", "latissimus", "infraspinatus", "teres")):
            chain = [(930, T["pelvis"]), (1060, T["lumbar"]), (1170, T["chest"])]
        else:
            chain = [(40, t["foot"]), (95, t["shin"]), (360, t["shin"]), (455, t["thigh"]), (745, t["thigh"]), (880, T["pelvis"])]
        p, n, rest = skin(fid, chain)
        if any(w in name for w in ("pectoralis", "latissimus", "teres", "infraspinatus")):
            # the outer end rides on the upper arm
            R, r0, new = t["arm"]
            w = (smooth(np.abs(rest[:, 0]), 115, 185) * smooth(rest[:, 2], 1190, 1260))[:, None]
            p = p * (1 - w) + ((rest - r0) @ R.T + new) * w
        out.append((p.reshape(-1, 3, 3).astype(np.float32), n.reshape(-1, 3, 3).astype(np.float32), colour))
    return out

def posed(pose, with_muscles=True):
    """Returns [(triangles, normals, colour)] for skeleton and muscles in the given pose."""
    out, used = [], set()

    def put(fids, R, rest_origin, origin, colour=IVORY):
        for fid in fids:
            if fid in used:
                continue
            used.add(fid)
            tri, vn = mesh(fid)
            moved = (tri.reshape(-1, 3) - rest_origin) @ R.T + origin
            out.append((moved.reshape(-1, 3, 3), (vn.reshape(-1, 3) @ R.T).reshape(-1, 3, 3), colour))

    def body(up, front):
        return turn(UP, FWD, up, front)

    Rp = body(*pose.get("pelvis", (UP, FWD)))
    Rc = body(*pose.get("chest", (UP, FWD)))
    Rh = body(*pose.get("head", (UP, FWD)))
    pelvis0 = np.array([0, -85, 815], float)
    at = lambda p: Rp @ (p - pelvis0)
    put(find(r"^(right|left) hip bone$") + find(r"^(sacrum|coccyx)$") + ids(r"^coccyx"), Rp, pelvis0, np.zeros(3))

    # the spine is a chain: each vertebra carries on from the one below
    prev_rest, prev_new, prev_R = pelvis0, np.zeros(3), Rp
    for k, name in enumerate(LUMBAR):
        fid = find(f"^{name}$")[0]
        c = centre(fid)
        R = blend(Rp, Rc, (k + 1) / 6)
        new = prev_new + prev_R @ (c - prev_rest)
        put([fid], R, c, new)
        put(ids(f"^intervertebral disk of {name}$"), R, c, new, CART)
        prev_rest, prev_new, prev_R = c, new, R
    chest_rest = centre(find("^twelfth thoracic vertebra$")[0])
    chest_new = prev_new + prev_R @ (chest_rest - prev_rest)
    chest = lambda p: chest_new + Rc @ (p - chest_rest)
    put(find(r"thoracic vertebra$"), Rc, chest_rest, chest_new)
    put(ids(r"^intervertebral disk of \w+ thoracic vertebra$"), Rc, chest_rest, chest_new, CART)
    put(find(r"^(right|left) \w+ rib$|sternum|manubrium|xiphoid") + find(r"^(right|left) (scapula|clavicle)$"), Rc, chest_rest, chest_new)
    put(ids(r"costal cartilage"), Rc, chest_rest, chest_new, CART)

    top_rest = centre(find("^first thoracic vertebra$")[0])
    prev_rest, prev_new, prev_R = top_rest, chest(top_rest), Rc
    for k, name in enumerate(NECK):
        fid = find(f"^{name}$")[0]
        c = centre(fid)
        R = blend(Rc, Rh, (k + 1) / 7)
        new = prev_new + prev_R @ (c - prev_rest)
        put([fid], R, c, new)
        put(ids(f"^intervertebral disk of {name}$"), R, c, new, CART)
        prev_rest, prev_new, prev_R = c, new, R
    put(find(make.HEAD), Rh, prev_rest, prev_new)

    points = {}
    lumbar_fid = find("^third lumbar vertebra$")[0]
    T = {"pelvis": (Rp, pelvis0, np.zeros(3)), "chest": (Rc, chest_rest, chest_new), "head": (Rh, prev_rest, prev_new)}
    # where the middle of the lower back went
    walk_rest, walk_new, walk_R = pelvis0, np.zeros(3), Rp
    for k, name in enumerate(LUMBAR[:3]):
        c = centre(find(f"^{name}$")[0])
        walk_new = walk_new + walk_R @ (c - walk_rest)
        walk_rest, walk_R = c, blend(Rp, Rc, (k + 1) / 6)
    T["lumbar"] = (walk_R, walk_rest, walk_new)
    for side in ("right", "left"):
        j, p = J[side], pose.get(side, {})
        # arm
        shoulder = chest(j["shoulder"])
        rest_u, rest_f = j["elbow"] - j["shoulder"], j["wrist"] - j["elbow"]
        Ru = turn(rest_u, FWD, *p["arm"]) if "arm" in p else Rc
        elbow = shoulder + Ru @ rest_u
        Rf = turn(rest_f, FWD, *p["forearm"]) if "forearm" in p else Ru
        wrist = elbow + Rf @ rest_f
        Rw = turn(rest_f, FWD, *p["hand"]) if "hand" in p else Rf
        put(find(f"^{side} humerus$"), Ru, j["shoulder"], shoulder)
        put(find(f"^{side} (radius|ulna)$"), Rf, j["elbow"], elbow)
        put(find(f"^{side} (scaphoid|lunate|triquetral|pisiform|trapezium|trapezoid|capitate|hamate)$")
            + find(rf"^(?=.*{side}).*(metacarpal|phalanx of .*(finger|thumb))"), Rw, j["wrist"], wrist)
        # leg
        hip = at(j["hip"])
        rest_t, rest_s = j["knee"] - j["hip"], j["ankle"] - j["knee"]
        Rt = turn(rest_t, FWD, *p["thigh"]) if "thigh" in p else Rp
        knee = hip + Rt @ rest_t
        Rs = turn(rest_s, FWD, *p["shin"]) if "shin" in p else Rt
        ankle = knee + Rs @ rest_s
        Ro = turn(FWD, UP, *p["foot"]) if "foot" in p else Rs
        put(find(f"^{side} femur$"), Rt, j["hip"], hip)
        put(find(f"^{side} patella$"), blend(Rt, Rs, .35), j["knee"], knee)
        put(find(f"^{side} (tibia|fibula)$"), Rs, j["knee"], knee)
        put(find(f"^{side} (talus|calcaneus)$") + find(rf"^(?=.*{side}).*(metatarsal|cuneiform bone|navicular bone of|cuboid|phalanx of .*toe)"), Ro, j["ankle"], ankle)
        T[side] = {"arm": (Ru, j["shoulder"], shoulder), "forearm": (Rf, j["elbow"], elbow),
                   "thigh": (Rt, j["hip"], hip), "shin": (Rs, j["knee"], knee), "foot": (Ro, j["ankle"], ankle)}
        points[side] = dict(wrist=wrist, ankle=ankle, knee=knee, hip=hip)
    if with_muscles:
        out += muscles(T)
    return out, points

def render(parts, azim, elev, W, H, fill=.86, mat=None):
    """Like make.view, with a camera that can look slightly down, and a yoga mat under the lowest bone."""
    a, e = np.radians(azim), np.radians(elev)
    right = np.array([np.cos(a), np.sin(a), 0])
    flat = np.array([np.sin(a), -np.cos(a), 0])
    toward = flat * np.cos(e) + np.array([0, 0, np.sin(e)])
    up = np.cross(toward, right)
    basis = np.stack([right, up, toward], axis=1).astype(np.float32)
    parts = list(parts)
    if mat is not None:
        allv = np.concatenate([p[0].reshape(-1, 3) for p in parts])
        z = allv[:, 2].min() - 4
        low = allv[allv[:, 2] < z + 260]
        lo, hi = allv[:, :2].min(0), allv[:, :2].max(0)
        mid, size = (lo + hi) / 2, (hi - lo) / 2
        long_y = size[1] >= size[0]
        half = np.array([310, size[1] + 90]) if long_y else np.array([size[0] + 90, 310])
        c = [np.array([mid[0] + sx * half[0], mid[1] + sy * half[1], z]) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        quad = np.array([[c[0], c[1], c[2]], [c[0], c[2], c[3]]], np.float32)
        normals = np.tile(np.array([0, 0, 1], np.float32), (2, 3, 1))
        parts.append((quad, normals, mat))
    P = np.concatenate([p[0].astype(np.float32) @ basis for p in parts])
    N = np.concatenate([p[1].astype(np.float32) @ basis for p in parts])
    C = np.concatenate([np.tile(np.array(p[2], np.float32), (len(p[0]), 1)) for p in parts])
    lo, hi = P.reshape(-1, 3).min(0), P.reshape(-1, 3).max(0)
    s = min(W * fill / (hi[0] - lo[0]), H * fill / (hi[1] - lo[1]))
    shift = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2])
    X = (P[..., 0] - shift[0]) * s + W / 2
    Y = H / 2 - (P[..., 1] - shift[1]) * s
    data = np.concatenate([np.stack([X, Y, (hi[2] - P[..., 2]) * s * .35], axis=2).reshape(len(P), 9), N.reshape(len(N), 9), C], axis=1).astype(np.float32)
    raw = subprocess.run([make.os.environ["RENDERER"]], input=struct.pack("<iii", W, H, len(data)) + data.tobytes(), capture_output=True, check=True).stdout

    def project(point):
        q = point @ basis
        return float((q[0] - shift[0]) * s + W / 2), float(H / 2 - (q[1] - shift[1]) * s)
    return Image.frombytes("RGBA", (W, H), raw), project

def backdrop(colour, W, H):
    c = np.array([int(colour[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.clip(np.hypot((xx - W / 2) / (W * .75), (yy - H * .42) / (H * .8)), 0, 1)[..., None]
    return Image.fromarray(((c * .55 + 255 * .45) * (1 - d) + c * .62 * d).astype(np.uint8)).convert("RGBA")

def both(**kw):
    return dict(right=dict(kw), left=dict(kw))

def side_pose(angle):
    """A limb in the side plane."""
    return (S(angle), S(angle - 90))

def trunk(angle):
    return (S(angle), S(angle + 90))

flat_foot = (FWD, UP)
POSES = {
    "mountain": ({}, 20, 6),
    "dog": (dict(pelvis=trunk(128), chest=trunk(131), head=trunk(150),
                 **both(thigh=side_pose(212), shin=side_pose(212), foot=flat_foot, arm=side_pose(131), forearm=side_pose(131), hand=(S(90), S(0)))), 90, 8),
    "warrior": (dict(right=dict(thigh=(v(.97, 0, -.22), v(0, .2, 1)), shin=(v(.05, 0, -1), v(1, 0, 0)), foot=(v(1, 0, 0), UP),
                                arm=(v(1, 0, 0), v(0, 1, 0)), forearm=(v(1, 0, 0), v(0, 1, 0))),
                     left=dict(thigh=(v(-.82, 0, -.575), FWD), shin=(v(-.82, 0, -.575), FWD), foot=(v(-.2, 1, 0), UP),
                               arm=(v(-1, 0, 0), v(0, 1, 0)), forearm=(v(-1, 0, 0), v(0, 1, 0))),
                     head=(UP, v(1, .35, 0))), 0, 8),
    "tree": (dict(right=dict(thigh=(v(.82, .05, -.57), v(.6, .1, .8)), shin=(v(-.8, .0, -.6), v(.0, 1, 0)), foot=(v(-.2, 0, -1), v(1, 0, 0)),
                             arm=(v(.42, 0, .91), v(0, -1, 0)), forearm=(v(-.52, 0, .85), v(0, -1, 0))),
                  left=dict(arm=(v(-.42, 0, .91), v(0, -1, 0)), forearm=(v(.52, 0, .85), v(0, -1, 0)))), 0, 8),
    "fold": (dict(pelvis=trunk(112), chest=trunk(158), head=trunk(178),
                  **both(thigh=side_pose(180), shin=side_pose(180), foot=flat_foot, arm=(S(180), S(90)), forearm=(S(124), S(34)))), 90, 8),
    "cobra": (dict(pelvis=trunk(88), chest=trunk(38), head=trunk(8),
                   **both(thigh=side_pose(-90), shin=side_pose(-90), foot=(S(-92), S(180)), arm=side_pose(-152), forearm=side_pose(101), hand=(S(90), S(0)))), 90, 10),
    "bridge": (dict(pelvis=trunk(-112), chest=trunk(-118), head=trunk(-88),
                    **both(thigh=side_pose(76), shin=side_pose(176), foot=flat_foot, arm=(S(97), S(7)), forearm=(S(94), S(4)))), 90, 10),
    "twist": (dict(pelvis=(UP, FWD), chest=(UP, v(.85, .52, 0)), head=(UP, v(1, -.15, 0)),
                   right=dict(thigh=(v(-.12, .55, .83), v(0, .83, -.55)), shin=(v(0, .1, -1), FWD), foot=flat_foot,
                              arm=(v(.1, -.55, -.83), v(1, 0, 0)), forearm=(v(0, -.35, -.94), v(1, 0, 0)), hand=(v(0, -1, -.15), UP)),
                   left=dict(thigh=(S(92), UP), shin=(S(90), UP), foot=(UP, v(0, -1, 0)), arm=(v(.45, .6, -.66), UP), forearm=(v(.5, .85, -.1), UP))), 42, 18),
    "child": (dict(pelvis=trunk(70), chest=trunk(103), head=trunk(122),
                   **both(thigh=side_pose(107), shin=side_pose(-89), foot=(S(-92), S(180)), arm=(S(108), S(180)), forearm=(S(92), S(180)), hand=(S(90), S(0)))), 90, 12),
    "rest": (dict(pelvis=trunk(-90), chest=trunk(-90), head=trunk(-90),
                  right=dict(thigh=(v(.12, 1, 0), UP), shin=(v(.1, 1, -.02), UP), foot=(v(.45, 0, 1), v(0, -1, 0)), arm=(v(.28, 1, -.1), UP), forearm=(v(.22, 1, 0), UP)),
                  left=dict(thigh=(v(-.12, 1, 0), UP), shin=(v(-.1, 1, -.02), UP), foot=(v(-.45, 0, 1), v(0, -1, 0)), arm=(v(-.28, 1, -.1), UP), forearm=(v(-.22, 1, 0), UP))), 68, 38),
    "chair": (dict(pelvis=trunk(25), chest=trunk(32), head=trunk(8),
                   **both(thigh=side_pose(102), shin=side_pose(204), foot=flat_foot, arm=side_pose(30), forearm=side_pose(28))), 90, 8),
    "plank": (dict(pelvis=trunk(76), chest=trunk(76), head=trunk(86),
                   **both(thigh=side_pose(256), shin=side_pose(256), foot=(S(170), S(80)), arm=side_pose(180), forearm=side_pose(180), hand=(S(90), S(0)))), 90, 8),
    "warrior1": (dict(right=dict(thigh=side_pose(98), shin=side_pose(180), foot=flat_foot, arm=side_pose(6), forearm=side_pose(4)),
                      left=dict(thigh=side_pose(238), shin=side_pose(238), foot=flat_foot, arm=side_pose(6), forearm=side_pose(4))), 78, 8),
    "boat": (dict(pelvis=trunk(-36), chest=trunk(-28), head=trunk(-4),
                  **both(thigh=side_pose(46), shin=side_pose(46), foot=(S(40), S(-50)), arm=side_pose(90), forearm=side_pose(90))), 90, 10),
    "seated": (dict(pelvis=trunk(42), chest=trunk(74), head=trunk(92),
                    **both(thigh=side_pose(91), shin=side_pose(90), foot=(S(5), S(-85)), arm=side_pose(112), forearm=side_pose(93))), 90, 12),
    "legsup": (dict(pelvis=trunk(-90), chest=trunk(-90), head=trunk(-90),
                    **both(thigh=side_pose(2), shin=side_pose(0), foot=(S(95), S(5)), arm=(S(96), S(6)), forearm=(S(93), S(3)))), 90, 12),
    "camel": (dict(pelvis=trunk(-6), chest=trunk(-48), head=trunk(-74),
                   **both(thigh=side_pose(178), shin=side_pose(270), foot=(S(268), S(0)), arm=side_pose(196), forearm=side_pose(188))), 90, 10),
}

def d(r, f, u):
    """A limb or trunk direction in the person's own terms, with a sensible reference."""
    a = v(r, f, u)
    return (a, FWD if abs(np.dot(a, FWD)) < .9 else UP)

def mirror(**kw):
    """The same limbs on both sides; sideways parts are given for the right side."""
    return dict(right={k: d(*x) for k, x in kw.items()}, left={k: d(-x[0], x[1], x[2]) for k, x in kw.items()})

POSES.update({
    "triangle": (dict(pelvis=d(.8, 0, .6), chest=d(.97, 0, .24), head=d(.97, 0, .24),
                      right=dict(thigh=d(.55, 0, -.83), shin=d(.55, 0, -.83), foot=(v(1, 0, 0), UP), arm=d(0, .05, -1), forearm=d(0, .05, -1)),
                      left=dict(thigh=d(-.55, 0, -.83), shin=d(-.55, 0, -.83), arm=d(0, 0, 1), forearm=d(0, 0, 1))), 0, 8),
    "sideangle": (dict(pelvis=d(.6, 0, .8), chest=d(.82, 0, .57), head=d(.82, 0, .57),
                       right=dict(thigh=d(.97, 0, -.22), shin=d(.05, 0, -1), foot=(v(1, 0, 0), UP), arm=d(0, .15, -1), forearm=d(0, .1, -1)),
                       left=dict(thigh=d(-.82, 0, -.575), shin=d(-.82, 0, -.575), arm=d(.8, 0, .6), forearm=d(.8, 0, .6))), 0, 8),
    "widefold": (dict(pelvis=trunk(115), chest=trunk(165), head=trunk(180),
                      **mirror(thigh=(.5, 0, -.87), shin=(.5, 0, -.87), arm=(0, .15, -1), forearm=(0, .5, -.87))), 22, 10),
    "warrior3": (dict(pelvis=trunk(90), chest=trunk(90), head=trunk(80),
                      left=dict(thigh=side_pose(180), shin=side_pose(180), foot=flat_foot, arm=side_pose(90), forearm=side_pose(90)),
                      right=dict(thigh=side_pose(270), shin=side_pose(270), arm=side_pose(90), forearm=side_pose(90))), 90, 8),
    "halfmoon": (dict(pelvis=d(1, 0, .05), chest=d(1, 0, .08), head=d(1, 0, .1),
                      right=dict(thigh=d(0, 0, -1), shin=d(0, 0, -1), foot=(v(1, 0, 0), UP), arm=d(0, .05, -1), forearm=d(0, .05, -1)),
                      left=dict(thigh=d(-1, 0, .02), shin=d(-1, 0, .02), arm=d(0, 0, 1), forearm=d(0, 0, 1))), 0, 8),
    "eagle": (dict(pelvis=trunk(8), chest=trunk(8), head=trunk(0),
                   left=dict(thigh=d(.05, .5, -.87), shin=d(-.05, -.45, -.89), foot=flat_foot, arm=d(.4, .9, -.1), forearm=d(0, .1, 1)),
                   right=dict(thigh=d(-.25, .62, -.74), shin=d(.4, -.55, -.73), arm=d(-.4, .9, .05), forearm=d(.05, -.1, 1))), 28, 8),
    "headknee": (dict(pelvis=trunk(40), chest=trunk(72), head=trunk(92),
                      right=dict(thigh=side_pose(91), shin=side_pose(90), foot=(S(5), S(-85)), arm=side_pose(112), forearm=side_pose(93)),
                      left=dict(thigh=d(-.9, .43, 0), shin=d(.95, .2, -.05), arm=side_pose(112), forearm=side_pose(93))), 58, 28),
    "squat": (dict(pelvis=trunk(18), chest=trunk(24), head=trunk(4),
                   **mirror(thigh=(.5, .85, .12), shin=(-.18, -.45, -.87), foot=(.35, .93, 0), arm=(.05, .55, -.83), forearm=(-.7, .6, .38))), 38, 12),
    "pigeon": (dict(pelvis=trunk(8), chest=trunk(14), head=trunk(0),
                    right=dict(thigh=d(.45, .89, -.06), shin=d(-.96, .26, 0), arm=side_pose(160), forearm=side_pose(166)),
                    left=dict(thigh=side_pose(262), shin=side_pose(268), foot=(S(270), S(0)), arm=side_pose(160), forearm=side_pose(166))), 62, 18),
    "butterfly": (dict(pelvis=trunk(8), chest=trunk(12), head=trunk(2),
                       **mirror(thigh=(.85, .52, -.08), shin=(-.88, -.47, 0), arm=(.05, .45, -.89), forearm=(-.45, .86, -.25))), 18, 26),
    "lunge": (dict(pelvis=trunk(0), chest=trunk(-8), head=trunk(-10),
                   right=dict(thigh=side_pose(95), shin=side_pose(180), foot=flat_foot, arm=side_pose(2), forearm=side_pose(0)),
                   left=dict(thigh=side_pose(222), shin=side_pose(268), foot=(S(268), S(0)), arm=side_pose(2), forearm=side_pose(0))), 85, 8),
    "locust": (dict(pelvis=trunk(90), chest=trunk(70), head=trunk(55),
                    **both(thigh=side_pose(-103), shin=side_pose(-103), foot=(S(-103), S(170)), arm=side_pose(-82), forearm=side_pose(-84))), 90, 10),
    "updog": (dict(pelvis=trunk(68), chest=trunk(32), head=trunk(6),
                   **both(thigh=side_pose(-97), shin=side_pose(-93), foot=(S(-100), S(170)), arm=side_pose(176), forearm=side_pose(180), hand=(S(90), S(0)))), 90, 8),
    "wheel": (dict(pelvis=trunk(-90), chest=trunk(-128), head=trunk(-170),
                   **both(thigh=side_pose(118), shin=side_pose(186), foot=flat_foot, arm=side_pose(186), forearm=side_pose(178), hand=(S(90), S(180)))), 90, 8),
    "sidebend": (dict(chest=d(.36, 0, .93), head=d(.55, 0, .83),
                      right=dict(arm=d(.12, 0, -1), forearm=d(.05, 0, -1)), left=dict(arm=d(.35, 0, .94), forearm=d(.75, 0, .66))), 0, 8),
    "supinetwist": (dict(pelvis=(S(-90), v(.85, 0, .52)), chest=trunk(-90), head=trunk(-90),
                         right=dict(thigh=d(.9, .42, 0), shin=d(.1, -.99, 0), arm=d(1, 0, 0), forearm=d(1, 0, 0)),
                         left=dict(thigh=d(.8, .6, .05), shin=d(0, -1, 0), arm=d(-1, 0, 0), forearm=d(-1, 0, 0))), 35, 55),
    "sideplank": (dict(pelvis=d(.95, 0, .31), chest=d(.95, 0, .31), head=d(.97, 0, .24),
                       right=dict(thigh=d(-.95, 0, -.31), shin=d(-.95, 0, -.31), arm=d(0, 0, -1), forearm=d(0, 0, -1)),
                       left=dict(thigh=d(-.95, 0, -.31), shin=d(-.95, 0, -.31), arm=d(0, 0, 1), forearm=d(0, 0, 1))), 0, 8),
    "birddog": (dict(pelvis=trunk(90), chest=trunk(90), head=trunk(92),
                     right=dict(thigh=side_pose(180), shin=side_pose(270), foot=(S(270), S(0)), arm=side_pose(90), forearm=side_pose(90)),
                     left=dict(thigh=side_pose(270), shin=side_pose(270), arm=side_pose(180), forearm=side_pose(180), hand=(S(90), S(0)))), 90, 10),
    "dolphin": (dict(pelvis=trunk(126), chest=trunk(132), head=trunk(140),
                     **both(thigh=side_pose(214), shin=side_pose(214), foot=flat_foot, arm=side_pose(158), forearm=side_pose(90), hand=(S(90), S(0)))), 90, 8),
    "chaturanga": (dict(pelvis=trunk(88), chest=trunk(88), head=trunk(84),
                        **both(thigh=side_pose(268), shin=side_pose(268), foot=(S(180), S(90)), arm=side_pose(268), forearm=side_pose(180), hand=(S(90), S(0)))), 90, 8),
    "crow": (dict(pelvis=trunk(66), chest=trunk(82), head=trunk(58),
                  **mirror(thigh=(.34, .85, -.4), shin=(-.14, -.96, .24), arm=(.12, -.35, -.93), forearm=(-.04, .22, -.97), hand=(0, 1, 0))), 76, 6),
    "cat": (dict(pelvis=trunk(68), chest=trunk(104), head=trunk(150),
                 **both(thigh=side_pose(180), shin=side_pose(270), foot=(S(270), S(0)), arm=side_pose(180), forearm=side_pose(180), hand=(S(90), S(0)))), 90, 10),
})
MAT = (.55, .30, .85)

def yoga(names):
    for name in names:
        pose, azim, elev = POSES[name]
        parts, points = posed(pose)
        im, _ = render(parts, azim, elev, 1600, 1240, mat=(1.0, .72, .20))
        bg = backdrop("#6a22d6", 800, 620)
        bg.alpha_composite(im.resize((800, 620), Image.LANCZOS))
        bg.convert("RGB").save(OUT / f"yoga-{name}.webp", quality=86, method=6)
        print(name, {s: (int(p["wrist"][2]), int(p["ankle"][2]), int(p["knee"][2])) for s, p in points.items()}, flush=True)

def bodymaps():
    """Front views for the body map, and where each region sits in them (viewBox 360 x 544)."""
    anchors = {}
    bones = make.bones
    muscles = bones + make.ALL_M
    for kind, layers in (("bones", bones), ("muscles", muscles)):
        parts = {}
        for pattern, colour in layers:
            for fid in find(pattern):
                parts[fid] = colour
        tris = [(*mesh(f), c) for f, c in parts.items()]
        im, project = render(tris, 0, 0, 1440, 2176, fill=.95)
        bg = backdrop("#2b3170", 720, 1088)
        bg.alpha_composite(im.resize((720, 1088), Image.LANCZOS))
        bg.convert("RGB").save(OUT / f"body-{kind}.webp", quality=86, method=6)

        def box(pattern):
            v_ = np.concatenate([mesh(f)[0].reshape(-1, 3) for f in find(pattern)])
            corners = [project(np.array([x, y, z])) for x in (v_[:, 0].min(), v_[:, 0].max()) for y in (v_[:, 1].mean(),) for z in (v_[:, 2].min(), v_[:, 2].max())]
            xs, ys = [c[0] / 4 for c in corners], [c[1] / 4 for c in corners]
            return [round(min(xs)), round(min(ys)), round(max(xs)), round(max(ys))]
        wanted = (dict(spine=r"thoracic vertebra$|lumbar vertebra$|^(right|left) \w+ rib$", arm=r"^right (scapula|humerus|radius|ulna)$",
                       pelvis=r"^left (hip bone|femur|patella)$|^right (hip bone|femur|patella)$", foot=r"^right (tibia|fibula|talus|calcaneus)$|^(?=.*right).*metatarsal")
                  if kind == "bones" else
                  dict(muscle=r"left biceps brachii", shoulder=r"right deltoid", core=r"rectus abdominis", legs=r"(rectus femoris|vastus lateralis|vastus medialis)$"))
        anchors[kind] = {k: box(p) for k, p in wanted.items()}
    (OUT / "body-anchors.json").write_text(json.dumps(anchors), encoding="utf-8")
    print(anchors)

if __name__ == "__main__":
    names = sys.argv[1:] or list(POSES) + ["body"]
    yoga([n for n in names if n in POSES])
    if "body" in names:
        bodymaps()
