"""'It is here' pictures: the part in pink on a pale skeleton (or on the skin), with an arrow to it.
Same environment variables as make.py. Run: python3 -B tools/render/point.py [keys]"""
import os, struct, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make import find, mesh, SPINE, DISC, RIBS, HEAD, FOOT, HAND, NAMES
RFOOT = r"^(?=.*right).*(metatarsal|cuneiform bone|navicular bone of|cuboid|phalanx of .*toe)"

OUT = Path(__file__).resolve().parents[2] / "assets" / "point"
PALE, PINK = (0.86, 0.83, 0.76), (1.0, 0.13, 0.46)
W, H = 640, 560

LEGB = r"^(right|left) (femur|tibia|fibula|patella|hip bone)$|^(sacrum|coccyx)$"
FEET = r"^right (tibia|fibula|calcaneus|talus)$|^(?=.*right).*(metatarsal|cuneiform bone|navicular bone of|cuboid|phalanx of .*toe)"
ARM = r"^right (scapula|clavicle|humerus|radius|ulna|scaphoid|lunate|triquetral|pisiform|trapezium|trapezoid|capitate|hamate)$|^right .*(metacarpal)|^(?=.*right).*(metacarpal|phalanx of .*(finger|thumb))"
TRUNK = [SPINE, DISC, RIBS, r"^(right|left) (scapula|clavicle|humerus|hip bone)$", HEAD]
LOWTRUNK = [SPINE, DISC, RIBS, r"^(right|left) (hip bone|femur)$"]
WHOLE = [SPINE, DISC, RIBS, HEAD, r"^(right|left) (scapula|clavicle|humerus|radius|ulna|hip bone|femur|patella|tibia|fibula|calcaneus|talus)$", FOOT, HAND]
CARPAL = r"^right (scaphoid|lunate|triquetral|pisiform|trapezium|trapezoid|capitate|hamate)$"
PELVIS = [LEGB]

# key: (context, target, azimuth, height range, point-only)  azimuth 0 = front, 90 = the right side seen from the side, 180 = back
S = {
    "pelvis": ([r"^(right|left) femur$", r"lumbar vertebra"], [r"^(right|left) hip bone$", r"^sacrum$"], 0, (650, 1150)),
    "femur": ([LEGB], [r"^right femur$"], 0, (330, 1050)),
    "knee": ([r"^right (femur|tibia|fibula)$"], [r"^right patella$"], 25, (250, 560)),
    "tibia": ([r"^right (femur|patella|fibula|calcaneus|talus)$", FOOT], [r"^right tibia$"], 15, (-100, 520)),
    "fibula": ([r"^right (femur|patella|tibia|calcaneus|talus)$"], [r"^right fibula$"], 0, (-100, 520)),
    "heel": ([FEET], [r"^right calcaneus$"], 90, (-100, 250)),
    "talus": ([FEET], [r"^right talus$"], 70, (-100, 250)),
    "arch": ([FEET], [r"^(?=.*right).*(cuneiform bone|navicular bone of)", r"^(?=.*right).*metatarsal"], -90, (-100, 150)),
    "spine": ([HEAD, r"^(right|left) hip bone$"], [SPINE], 90, (800, 1800)),
    "neck": (TRUNK, [r"cervical vertebra|^atlas$|^axis$"], 55, (1150, 1800)),
    "chestspine": (LOWTRUNK, [r"thoracic vertebra"], 100, (850, 1500)),
    "lumbar": ([SPINE, r"^(right|left) hip bone$"], [r"lumbar vertebra"], 70, (800, 1300)),
    "disc": ([r"lumbar vertebra|thoracic vertebra"], [r"^intervertebral disk"], 80, (950, 1200)),
    "sacrum": ([r"^(right|left) hip bone$", r"lumbar vertebra"], [r"^(sacrum|coccyx)$"], 180, (700, 1100)),
    "ribs": ([SPINE, r"^(right|left) (scapula|clavicle|humerus)$"], [r"^(right|left) \w+ rib$|costal cartilage"], 20, (950, 1500)),
    "sternum": ([SPINE, r"^(right|left) \w+ rib$|costal cartilage", r"^(right|left) clavicle$"], [r"sternum|manubrium|xiphoid"], 0, (1000, 1450)),
    "scapula": ([SPINE, RIBS, r"^(right|left) (clavicle|humerus)$"], [r"^right scapula$"], 180, (1000, 1500)),
    "clavicle": ([SPINE, RIBS, r"^(right|left) (scapula|humerus)$"], [r"^right clavicle$"], 0, (1050, 1500)),
    "humerus": ([ARM], [r"^right humerus$"], 0, (600, 1500)),
    "forearm": ([ARM], [r"^right (radius|ulna)$"], 0, (600, 1450)),
    "wrist": ([ARM], [CARPAL], 0, (600, 1000)),
    "diaphragm": ([SPINE, RIBS], [r"^diaphragm$"], 0, (900, 1450)),
    "pelvicfloor": ([r"^(right|left) hip bone$", r"^(sacrum|coccyx)$"], [r"levator ani$|coccygeus$|iliococcygeus$|pubococcygeus$"], 0, (650, 1000)),
    "abs": (LOWTRUNK, [r"rectus abdominis"], 0, (750, 1450)),
    "obliques": (LOWTRUNK, [r"^(right|left) external oblique$"], 40, (750, 1450)),
    "transversus": (LOWTRUNK, [r"^(right|left) transversus abdominis$"], 30, (750, 1450)),
    "erectors": (TRUNK, [r"^(right|left) (iliocostalis|longissimus) (thoracis|lumborum)$"], 180, (750, 1550)),
    "glutemax": ([LEGB], [r"^right gluteus maximus$"], 160, (450, 1050)),
    "glutemed": ([LEGB], [r"^right gluteus medius$"], 150, (500, 1100)),
    "psoas": ([SPINE, r"^(right|left) (hip bone|femur)$"], [r"^right (psoas major|iliacus)$"], 0, (600, 1250)),
    "quads": ([LEGB], [r"^right (rectus femoris|vastus lateralis|vastus medialis|vastus intermedius)$"], 5, (330, 1000)),
    "hamstrings": ([LEGB], [r"^right .*(biceps femoris|semitendinosus|semimembranosus)"], 180, (330, 1000)),
    "adductors": ([LEGB], [r"^right (adductor longus|adductor magnus|adductor brevis|gracilis)$"], 0, (330, 1000)),
    "gastroc": ([r"^right (femur|tibia|fibula|calcaneus|talus)$", RFOOT], [r"head of right gastrocnemius"], 180, (-100, 520)),
    "soleus": ([r"^right (femur|tibia|fibula|calcaneus|talus)$", RFOOT], [r"^right soleus$"], 160, (-100, 520)),
    "achilles": ([r"^right (tibia|fibula|calcaneus|talus)$", RFOOT, r"^right soleus$"], [r"^right calcaneal tendon$"], 140, (-100, 400)),
    "deltoid": ([TRUNK[0], RIBS, r"^right (scapula|clavicle|humerus)$"], [r"deltoid"], 30, (1000, 1500)),
    "trapezius": (TRUNK, [r"^(right|left) (\w+ part of )?(right |left )?trapezius$|trapezius"], 180, (950, 1700)),
    "pecs": ([SPINE, RIBS, r"^(right|left) (scapula|clavicle|humerus)$"], [r"pectoralis major"], 0, (950, 1500)),
    "lats": (TRUNK, [r"latissimus dorsi"], 180, (800, 1500)),
    "biceps": ([r"^right (scapula|clavicle|humerus|radius|ulna)$"], [r"right biceps brachii"], 10, (900, 1500)),
    "triceps": ([r"^right (scapula|clavicle|humerus|radius|ulna)$"], [r"right triceps brachii"], 160, (900, 1500)),
    "serratus": ([SPINE, RIBS, r"^right (scapula|clavicle|humerus)$"], [r"^right serratus anterior$"], 65, (950, 1500)),
    "cuff": ([SPINE, RIBS, r"^right (scapula|clavicle|humerus)$"], [r"^right (supraspinatus|infraspinatus|teres minor)$"], 180, (1050, 1500)),
}
# places that are not a part of their own
M = {
    "hipjoint": ([r"^(right|left) (femur|hip bone)$", r"^(sacrum|coccyx)$"], 0, (650, 1050), (-84, -85, 818), None),
    "elbow": ([r"^right (humerus|radius|ulna)$"], 0, (850, 1250), (-213, -68, 1048), None),
    "groin": ([r"^skin$"], 0, (560, 1130), (-66, -150, 866), [(-128, -150, 925), (-96, -150, 895), (-66, -150, 866), (-38, -150, 840), (-14, -150, 822)]),
    "sitbones": ([r"^(right|left) (hip bone|femur)$", r"^(sacrum|coccyx)$"], 180, (650, 1000), (-52, -40, 775), None),
    "gravity": ([r"^skin$"], 0, (-100, 1800), (0, -90, 930), None),
}

def parts_of(patterns):
    out = []
    for p in patterns:
        try:
            out += find(p)
        except AssertionError:
            print("  missing", p)
    return out

def render(layers, azim, clip, mark=None):
    a = np.radians(azim)
    right = np.array([np.cos(a), np.sin(a), 0], np.float32)
    toward = np.array([np.sin(a), -np.cos(a), 0], np.float32)
    basis = np.stack([right, np.array([0, 0, 1], np.float32), toward], axis=1)
    P, N, C = [], [], []
    for fid, colour in layers:
        tri, vn = mesh(fid)
        z = tri[:, :, 2].mean(1)
        keep = (z >= clip[0]) & (z <= clip[1])
        if keep.any():
            P.append(tri[keep] @ basis); N.append(vn[keep] @ basis); C.append(np.tile(np.array(colour, np.float32), (keep.sum(), 1)))
    P, N, C = np.concatenate(P), np.concatenate(N), np.concatenate(C)
    lo, hi = P.reshape(-1, 3).min(0), P.reshape(-1, 3).max(0)
    s = min(W * 2 * .8 / (hi[0] - lo[0]), H * 2 * .9 / (hi[1] - lo[1]))
    def screen(q):
        return np.stack([(q[..., 0] - (lo[0] + hi[0]) / 2) * s + W, H - (q[..., 1] - (lo[1] + hi[1]) / 2) * s, (hi[2] - q[..., 2]) * s * .35], axis=-1)
    Sx = screen(P).astype(np.float32)
    data = np.concatenate([Sx.reshape(len(Sx), 9), N.reshape(len(N), 9), C], axis=1).astype(np.float32)
    out = subprocess.run([os.environ["RENDERER"]], input=struct.pack("<iii", W * 2, H * 2, len(data)) + data.tobytes(), capture_output=True, check=True).stdout
    im = Image.frombytes("RGBA", (W * 2, H * 2), out).resize((W, H), Image.LANCZOS)
    return im, (None if mark is None else screen(np.array(mark, np.float32) @ basis)[..., :2] / 2)

def pointer(canvas, x, y):
    """A ring on the spot and a thick arrow that comes from the nearer free corner."""
    big = Image.new("RGBA", (W * 3, H * 3))
    d = ImageDraw.Draw(big)
    x, y = x * 3, y * 3
    start = np.array([W * 3 * (.93 if x > W * 1.5 else .07), max(H * 3 * .08, y - H * .75)])
    if abs(start[0] - x) < 300:
        start[0] = W * 3 * (.07 if x > W * 1.5 else .93)
    u = np.array([x, y]) - start
    u /= np.linalg.norm(u)
    tip = np.array([x, y]) - u * 70
    n = np.array([-u[1], u[0]])
    for width, colour in ((38, (255, 255, 255, 255)), (22, (18, 18, 40, 255))):
        d.line([tuple(start), tuple(tip - u * 40)], fill=colour, width=width)
        grow = (width - 22) / 2
        d.polygon([tuple(tip + u * grow * 1.5), tuple(tip - u * 80 + n * (44 + grow)), tuple(tip - u * 80 - n * (44 + grow))], fill=colour)
    for width, colour, r in ((26, (255, 255, 255, 255), 60), (12, (18, 18, 40, 255), 53)):
        d.ellipse([x - r, y - r, x + r, y + r], outline=colour, width=width)
    canvas.alpha_composite(big.resize((W, H), Image.LANCZOS))

def save(name, im, spot):
    canvas = Image.new("RGBA", (W, H), (246, 244, 252, 255))
    canvas.alpha_composite(im)
    pointer(canvas, *spot)
    canvas.convert("RGB").save(OUT / f"{name}.webp", quality=82, method=6)
    print(name, flush=True)

def part(name, context, target, azim, clip):
    targets = parts_of(target)
    layers = [(f, PALE) for f in parts_of(context) if f not in targets] + [(f, PINK) for f in targets]
    im, _ = render(layers, azim, clip)
    a = np.asarray(im).astype(int)
    pink = (a[..., 3] > 200) & (a[..., 0] > 90) & (a[..., 0] - a[..., 1] > 70)
    ys, xs = np.nonzero(pink)
    assert len(xs), name
    # a pink pixel close to the middle of the visible part
    k = np.argmin((xs - np.median(xs)) ** 2 + (ys - np.median(ys)) ** 2)
    save(name, im, (xs[k], ys[k]))

def landmark(name, context, azim, clip, point, line=None):
    """A place that is not a part of its own: a point (and maybe a line) in the person's coordinates (x: negative = right, y: negative = front, z: up)."""
    layers = [(f, PALE) for f in parts_of(context)]
    pts = [point] + (line or [])
    shorts = [(-175, -150, 830), (-90, -150, 806), (0, -150, 812), (90, -150, 806), (175, -150, 830), (170, -150, 665), (14, -150, 665), (0, -150, 750), (-14, -150, 665), (-170, -150, 665)]
    dressed = context == [r"^skin$"]
    im, xy = render(layers, azim, clip, mark=pts + (shorts if dressed else []))
    if dressed:   # sports shorts over the model
        cloth = Image.new("RGBA", im.size)
        ImageDraw.Draw(cloth).polygon([tuple(p) for p in xy[len(pts):]], fill=(58, 60, 110, 255))
        cloth.putalpha(Image.composite(cloth.split()[3], Image.new("L", im.size), im.split()[3]))
        im.alpha_composite(cloth)
        xy = xy[:len(pts)]
    if line:
        d = ImageDraw.Draw(im)
        d.line([tuple(p) for p in xy[1:]], fill=(255, 33, 117, 255), width=12, joint="curve")
    save(name, im, xy[0])

if __name__ == "__main__":
    only = sys.argv[1:]
    OUT.mkdir(exist_ok=True)
    for key, (context, target, azim, clip) in S.items():
        if not only or key in only:
            part(key, context, target, azim, clip)
    for key, (context, azim, clip, point, line) in M.items():
        if not only or key in only:
            landmark(key, context, azim, clip, point, line)
