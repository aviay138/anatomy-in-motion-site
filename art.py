"""Original schematic drawings for the site (SVG). Run by build.py."""
from pathlib import Path

INK = "#22223b"
BONE = "#fff4d6"
PINK, BLUE, GREEN, PURPLE, YELLOW, TEAL, RED = "#ff5d8f", "#3a86ff", "#2dc653", "#8338ec", "#ffca3a", "#00b4d8", "#ef476f"

def shape(d, fill, w=3):
    return f'<path d="{d}" fill="{fill}" stroke="{INK}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>'
def line(d, color=INK, w=3, dash=""):
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"{extra}/>'
def limb(d, w, color=BONE):
    return line(d, INK, w + 6) + line(d, color, w)
def circle(x, y, r, fill):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{INK}" stroke-width="3"/>'
def oval(x, y, rx, ry, fill, rot=0):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" transform="rotate({rot} {x} {y})" fill="{fill}" stroke="{INK}" stroke-width="3"/>'
def label(x, y, text, color, tx=None, ty=None):
    """A coloured name tag, with a pointer to (tx, ty)."""
    w = len(text) * 8.4 + 18
    lead = line(f"M{x} {y} L{tx} {ty}", INK, 1.6) + f'<circle cx="{tx}" cy="{ty}" r="3.5" fill="{INK}"/>' if tx is not None else ""
    fg = INK if color in (YELLOW, BONE) else "#fff"
    return (lead + f'<rect x="{x - w / 2}" y="{y - 12}" width="{w}" height="24" rx="12" fill="{color}"/>'
            f'<text x="{x}" y="{y + 5}" text-anchor="middle" font-size="14" font-weight="bold" fill="{fg}">{text}</text>')

def figure(x, y, s, color, arms, legs):
    """A simple moving person: arms and legs are path strings around (0,0) at the neck."""
    return (f'<g transform="translate({x} {y}) scale({s})">' + limb(legs, 13, color) + limb("M0 4 L0 62", 20, color)
            + limb(arms, 10, color) + circle(0, -18, 17, BONE) + "</g>")

def hero():
    out = circle(180, 140, 126, YELLOW) + circle(300, 60, 22, TEAL) + circle(52, 214, 30, PINK) + circle(66, 62, 12, PURPLE)
    return out + figure(180, 92, 1.35, BLUE, "M0 10 L-34 -6 L-62 -34 M0 10 L36 26 L68 6", "M0 62 L-34 78 L-62 62 M0 62 L30 94 L18 122")

def write(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    drawings = {"hero": hero}
    bodies = {name: draw() for name, draw in drawings.items()}
    for name, body in bodies.items():
        (folder / f"{name}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 280" font-family="Arial, sans-serif">{body}</svg>\n', encoding="utf-8")


def dancer():
    """The dancing figure, as inline SVG whose joints are moved by CSS (see .dancer in style.css)."""
    def seg(x, y, w):
        return limb(f"M0 0 L{x} {y}", w, BLUE)
    def two(cls, jx, jy, ux, uy, lx, ly, w):
        return (f'<g transform="translate({jx} {jy})"><g class="{cls}">{seg(ux, uy, w)}'
                f'<g transform="translate({ux} {uy})"><g class="{cls}2">{seg(lx, ly, w)}</g></g></g></g>')
    balls = "".join(f'<g class="ball b{k}">{circle(x, y, r, c)}</g>' for k, (x, y, r, c) in
                    enumerate([(300, 60, 22, TEAL), (52, 214, 30, PINK), (66, 62, 12, PURPLE), (306, 222, 14, BLUE)], 1))
    body = (two("legl", 0, 62, -22, 30, -14, 40, 13) + two("legr", 0, 62, 26, 28, -4, 42, 13) + limb("M0 4 L0 62", 20, BLUE)
            + two("arml", 0, 10, -32, -6, -26, -30, 10) + two("armr", 0, 10, 34, 12, 30, -22, 10)
            + f'<g class="head">{circle(0, -18, 17, BONE)}<path d="M-7 -15 Q0 -8 7 -15" fill="none" stroke="{INK}" stroke-width="2.5" stroke-linecap="round"/>'
            f'<circle cx="-6" cy="-22" r="2.2" fill="{INK}"/><circle cx="6" cy="-22" r="2.2" fill="{INK}"/></g>')
    return (f'<svg class="dancer" viewBox="0 0 360 290" aria-hidden="true">{circle(180, 142, 126, YELLOW)}{balls}'
            f'<g transform="translate(180 96) scale(1.3)"><g class="hop">{body}</g></g></svg>')
