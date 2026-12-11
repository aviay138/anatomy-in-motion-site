"""The turning 3D body on the home page, and the logo, app icons and share card, all from the scan.
Same environment variables as make.py. Run: python3 -B tools/render/brand.py"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ideas import View, whole, every, BONES, ALL_M, SKELETON, DISC, IVORY

ASSETS = Path(__file__).resolve().parents[2] / "assets"

def turntable():
    parts = whole(SKELETON, IVORY) + whole([DISC, r"costal cartilage"], (.62, .78, .85))
    for pattern, colour in ALL_M:
        parts += whole([pattern], colour)
    pts_ = every(parts)
    # one scale for all angles: the widest view decides it
    frames = []
    for k in range(30):
        v = View(k * 12, pts_, 340, 640, 8, 8)
        v.s = 624 / (pts_[:, 2].max() - pts_[:, 2].min())
        frames.append(v.render(parts))
    frames[0].save(ASSETS / "art" / "spin.webp", save_all=True, append_images=frames[1:], duration=150, loop=0, quality=74, method=4)
    print("spin", (ASSETS / "art" / "spin.webp").stat().st_size // 1024, "KB")

def rounded(im, size, radius):
    im = im.convert("RGBA").resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size * 4 - 1, size * 4 - 1], radius * 4, fill=255)
    im.putalpha(mask.resize((size, size), Image.LANCZOS))
    return im

def logos():
    pose = Image.open(ASSETS / "art" / "yoga-warrior.webp").convert("RGB")
    w, h = pose.size
    box = pose.crop(((w - h) // 2, 0, (w + h) // 2, h))
    rounded(box, 138, 34).save(ASSETS / "art" / "logo.webp", quality=90)
    for name in ("icon-192.png", "icon-512.png", "icon-maskable.png", "apple-touch-icon.png"):
        icon = Image.open(ASSETS / name).convert("RGBA")
        n = icon.width
        title_top = int(n * (.545 if name == "icon-maskable.png" else .59))
        field = icon.getpixel((n // 2, 2))
        if field[3] == 0:
            field = icon.getpixel((n // 2, n // 20))
        ImageDraw.Draw(icon).rectangle([n // 8, n // 40, n - n // 8, title_top - 1], fill=field)
        size = int(n * (.38 if name == "icon-maskable.png" else .50))
        art = rounded(box, size, size // 5)
        icon.alpha_composite(art, ((n - size) // 2, title_top - size - n // 50))
        icon.save(ASSETS / name)
    card = Image.open(ASSETS / "share.png").convert("RGBA")
    ImageDraw.Draw(card).rectangle([30, 90, 500, 540], fill=card.getpixel((5, 5)))
    card.alpha_composite(rounded(box, 400, 60), (70, 115))
    card.convert("RGB").save(ASSETS / "share.png")

if __name__ == "__main__":
    turntable()
    logos()
