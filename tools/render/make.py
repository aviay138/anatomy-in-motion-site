"""Renders the unit pictures from BodyParts3D meshes (CC BY-SA 2.1 JP, Database Center for Life Science).
Usage: clone github.com/Kevin-Mattheus-Moerman/BodyParts3D, then:
  gcc -O3 -ffast-math tools/render/r.c -o /tmp/r -lm
  BODYPARTS=path/to/BodyParts3D RENDERER=/tmp/r python3 -I tools/render/make.py"""
import os, re, struct, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

D = Path(os.environ["BODYPARTS"]) / "assets" / "BodyParts3D_data"
OUT = Path(__file__).resolve().parents[2] / "assets" / "art"
NAMES = {}
for line in open(D / "parts_list_e.txt", encoding="utf-8", errors="ignore"):
    c = line.rstrip("\n").split("\t")
    if (D / "stl" / f"{c[0]}.stl").exists():
        NAMES[c[-1].lower()] = c[0]

def find(pattern):
    got = [fid for name, fid in NAMES.items() if re.search(pattern, name)]
    assert got, pattern
    return got

BONE = r"^(right |left )?(femur|tibia|fibula|hip bone|patella|calcaneus|talus|humerus|scapula|clavicle|radius|ulna|scaphoid|lunate|triquetral|pisiform|trapezium|trapezoid|capitate|hamate)$"
SPINE = r"^(atlas|axis|sacrum|coccyx|\w+ (cervical|thoracic|lumbar) vertebra)$"
DISC = r"^intervertebral disk"
RIBS = r"^(right|left) \w+ rib$|^(right|left) (\w+ )?costal cartilage$|sternum|manubrium|xiphoid"
HEAD = r"^(frontal bone|occipital bone|mandible|(right|left) (parietal bone|temporal bone|zygomatic bone|maxilla|nasal bone))$|sphenoid bone|^vomer$|ethmoid"
FOOT = r"metatarsal|cuneiform bone|navicular bone of|cuboid|phalanx of .*toe"
HAND = r"metacarpal|phalanx of .*(finger|thumb)"
SKELETON = [BONE, SPINE, DISC, RIBS, HEAD, FOOT, HAND]

IVORY, CART = (0.96, 0.88, 0.70), (0.55, 0.80, 0.92)
CORAL, ROSE, PLUM = (0.93, 0.33, 0.34), (0.98, 0.52, 0.45), (0.72, 0.25, 0.45)
GOLD, TEAL, SKY, VIOLET, GREEN = (1.0, .74, .20), (.10, .74, .68), (.35, .58, 1.0), (.64, .45, .96), (.40, .80, .40)

cache = {}
def mesh(fid):
    if fid not in cache:
        raw = (D / "stl" / f"{fid}.stl").read_bytes()
        n = struct.unpack("<I", raw[80:84])[0]
        rec = np.frombuffer(raw, dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]), count=n, offset=84)
        v = rec["v"].reshape(-1, 3).astype(np.float32)
        key = np.round(v * 20).astype(np.int32)
        _, inv = np.unique(key, axis=0, return_inverse=True)
        inv = inv.ravel()
        tri = v.reshape(-1, 3, 3)
        fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        acc = np.zeros((inv.max() + 1, 3), np.float64)
        np.add.at(acc, inv, np.repeat(fn, 3, axis=0))
        vn = acc[inv]
        vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
        cache[fid] = (tri, vn.reshape(-1, 3, 3).astype(np.float32))
    return cache[fid]

def view(layers, azim, W, H, clip=None):
    """layers: [(pattern, colour)]. azim 0 = from the front. Later layers override colour of a part."""
    parts = {}
    for pattern, colour in layers:
        for fid in find(pattern):
            parts[fid] = colour
    a = np.radians(azim)
    right = np.array([np.cos(a), np.sin(a), 0], np.float32)
    toward = np.array([np.sin(a), -np.cos(a), 0], np.float32)   # towards the camera (front is -y)
    basis = np.stack([right, np.array([0, 0, 1], np.float32), toward], axis=1)
    P, N, C = [], [], []
    for fid, colour in parts.items():
        tri, vn = mesh(fid)
        if clip:
            keep = (tri[:, :, 2].mean(1) >= clip[0]) & (tri[:, :, 2].mean(1) <= clip[1])
            tri, vn = tri[keep], vn[keep]
        P.append(tri @ basis); N.append(vn @ basis); C.append(np.tile(np.array(colour, np.float32), (len(tri), 1)))
    P, N, C = np.concatenate(P), np.concatenate(N), np.concatenate(C)
    lo, hi = P.reshape(-1, 3).min(0), P.reshape(-1, 3).max(0)
    s = min(W * .9 / (hi[0] - lo[0]), H * .9 / (hi[1] - lo[1]))
    S = np.empty_like(P)
    S[..., 0] = (P[..., 0] - (lo[0] + hi[0]) / 2) * s + W / 2
    S[..., 1] = H / 2 - (P[..., 1] - (lo[1] + hi[1]) / 2) * s
    S[..., 2] = (hi[2] - P[..., 2]) * s * .35
    data = np.concatenate([S.reshape(len(S), 9), N.reshape(len(N), 9), C], axis=1).astype(np.float32)
    out = subprocess.run([os.environ["RENDERER"]], input=struct.pack("<iii", W, H, len(data)) + data.tobytes(), capture_output=True, check=True).stdout
    return Image.frombytes("RGBA", (W, H), out)

def card(name, colour, views, W=800, H=620):
    """A soft coloured backdrop, a floor shadow, and one or more views side by side."""
    c = np.array([int(colour[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.clip(np.hypot((xx - W / 2) / (W * .75), (yy - H * .42) / (H * .8)), 0, 1)[..., None]
    bg = Image.fromarray(((c * .55 + 255 * .45) * (1 - d) + c * .62 * d).astype(np.uint8)).convert("RGBA")
    widths = [v[2] if len(v) > 2 else 1 for v in views]
    x = 0
    for v, w in zip(views, widths):
        pw = int(W * w / sum(widths))
        im = view(v[0], v[1], pw * 2, H * 2, clip=v[3] if len(v) > 3 else None).resize((pw, H), Image.LANCZOS)
        alpha = im.split()[3]
        shadow = Image.new("RGBA", (pw, H), tuple(int(k * .25) for k in c) + (0,))
        shadow.putalpha(alpha.point(lambda a: int(a * .45)))
        bg.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(12)), (x, 14) if x + pw <= W else (x, 0))
        bg.alpha_composite(im, (x, 0))
        x += pw
    bg.convert("RGB").save(OUT / f"{name}.webp", quality=86, method=6)
    print(name, flush=True)

bones = [(p, IVORY) for p in SKELETON] + [(DISC, CART), (r"costal cartilage", CART)]
def skel(*patterns, colour=IVORY):
    return [(p, colour) for p in patterns]

LEG_M = [(r"gluteus maximus", CORAL), (r"gluteus medius", GOLD), (r"(rectus femoris|vastus lateralis|vastus medialis|vastus intermedius)$", ROSE),
         (r"vastus lateralis", PLUM), (r"sartorius", GOLD), (r"(adductor longus|adductor magnus|gracilis)$", VIOLET),
         (r"(biceps femoris|semitendinosus|semimembranosus)", TEAL), (r"gastrocnemius", CORAL), (r"soleus", PLUM), (r"tibialis anterior", SKY), (r"fibularis longus", GREEN)]
CORE_M = [(r"rectus abdominis", CORAL), (r"external oblique", GOLD), (r"^diaphragm$", VIOLET)]
UPPER_M = [(r"deltoid", GOLD), (r"trapezius", CORAL), (r"pectoralis major", ROSE), (r"latissimus dorsi", TEAL), (r"biceps brachii", VIOLET), (r"triceps brachii", SKY), (r"(infraspinatus|teres major|teres minor)", GREEN)]
ALL_M = LEG_M + CORE_M[:2] + UPPER_M

SCENES = {
    1: ("#06736d", [(bones, 0), (bones, 90), (bones, 180)]),
    2: ("#2b45e8", [(skel(r"^right (tibia|fibula|calcaneus|talus)$", r"^(?=.*right).*(metatarsal|cuneiform bone|navicular bone of|cuboid|phalanx of .*toe)"), 90, 1, (-100, 200)), (skel(r"^right (tibia|fibula|calcaneus|talus)$", r"^(?=.*right).*(metatarsal|cuneiform bone|navicular bone of|cuboid|phalanx of .*toe)"), 20, 1)]),
    3: ("#7a2fd0", [(skel(r"^(right|left) (hip bone|femur|patella|tibia|fibula)$", r"^(sacrum|coccyx)$"), 18, 1, (300, 1150))]),
    4: ("#b0189a", [(skel(SPINE, HEAD) + skel(DISC, colour=CART), 90, 2), (skel(SPINE, RIBS) + skel(DISC, r"costal cartilage", colour=CART), 25, 3)]),
    5: ("#c4164d", [(skel(r"^right (scapula|clavicle|humerus|radius|ulna|scaphoid|lunate|triquetral|pisiform|trapezium|trapezoid|capitate|hamate)$", r"^(?=.*right).*(metacarpal|phalanx of .*(finger|thumb))"), 0, 2),
                    (skel(RIBS, SPINE, r"^(right|left) (scapula|clavicle|humerus)$"), 150, 3)]),
    6: ("#0b6fa4", [(skel(r"^right (scapula|clavicle|humerus|radius|ulna)$") + [(r"right biceps brachii", CORAL), (r"right brachialis", PLUM), (r"right brachioradialis", GOLD)], 10),
                    (skel(r"^right (scapula|clavicle|humerus|radius|ulna)$") + [(r"right triceps brachii", SKY), (r"right deltoid", GOLD)], 150)]),
    7: ("#1f7a2e", [(skel(r"^(right|left) (hip bone|femur|patella|tibia|fibula|calcaneus|talus)$", r"^sacrum$", FOOT) + LEG_M, az) for az in (8, 172)]),
    8: ("#a3206a", [(skel(RIBS, SPINE, r"^(right|left) (hip bone|femur)$") + [(r"rectus abdominis", CORAL), (r"^right external oblique", GOLD)], 8, 1, (800, 1500)), (skel(RIBS, SPINE, r"^(right|left) (hip bone|femur)$") + CORE_M[2:], 0, 1, (800, 1500))]),
    9: ("#4a3fb5", [(skel(RIBS, SPINE, HEAD, r"^(right|left) (scapula|clavicle|humerus)$") + UPPER_M, az) for az in (0, 180)]),
    10: ("#00707f", [(bones + ALL_M, 35), (bones + ALL_M, 100), (bones + ALL_M, 215)]),
}
if __name__ == "__main__":
    only = [int(a) for a in sys.argv[1:]]
    for i, (colour, views) in SCENES.items():
        if not only or i in only:
            card(f"unit-{i:02}", colour, views)
