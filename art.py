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

def a1():  # planes of the body
    body = (circle(180, 38, 20, BONE) + limb("M180 62 L180 140", 26) + limb("M180 74 L140 110 L132 148 M180 74 L220 110 L228 148", 9)
            + limb("M172 142 L160 192 L158 236 M188 142 L200 192 L202 236", 12))
    planes = (f'<rect x="168" y="8" width="24" height="238" rx="4" fill="{PINK}" opacity=".35"/>'
              f'<ellipse cx="180" cy="120" rx="112" ry="22" fill="{BLUE}" opacity=".35"/>'
              f'<rect x="112" y="30" width="136" height="200" rx="8" fill="{GREEN}" opacity=".16"/>')
    return planes + body + label(285, 40, "סגיטלי", PINK, 192, 30) + label(62, 120, "טרנסוורסלי", BLUE, 74, 120) + label(300, 200, "פרונטלי", GREEN, 246, 190)

def a2():  # foot, side view
    out = limb("M112 20 L120 98", 34) + shape("M92 112 Q118 90 150 112 L148 138 L100 142 Z", PINK)
    out += shape("M60 150 Q66 128 100 138 L140 150 L132 184 Q80 196 58 180 Z", BLUE)
    out += shape("M150 114 L182 122 L180 148 L148 142 Z", YELLOW) + shape("M182 122 L212 134 L206 160 L180 150 Z", GREEN)
    out += limb("M214 148 L274 178", 17, TEAL) + limb("M290 182 L306 184 M318 185 L332 186", 11, PURPLE)
    out += line("M92 188 Q184 142 274 192", RED, 5, "8 7") + line("M30 202 L340 202", INK, 4)
    return out + label(205, 40, "טלוס", PINK, 130, 112) + label(48, 228, "עקב", BLUE, 78, 180) + label(255, 100, "עצמות מסרק", TEAL, 248, 163) + label(312, 140, "גלילים", PURPLE, 322, 180) + label(188, 228, "הקשת", RED, 184, 170)

def a3():  # knee, front view
    out = shape("M148 6 L194 6 L198 84 Q228 92 222 120 Q200 132 182 116 Q172 108 160 116 Q142 132 118 120 Q112 92 144 84 Z", BONE)
    out += shape("M120 140 Q170 130 222 140 L214 164 Q192 172 188 192 L186 252 L154 252 L150 192 Q146 172 126 164 Z", BONE)
    out += limb("M232 168 L228 252", 13) + oval(143, 131, 24, 7, TEAL) + oval(199, 131, 24, 7, TEAL)
    out += line("M158 112 L186 146", RED, 7) + line("M184 112 L156 146", PURPLE, 7)
    out += line("M118 108 L124 166", GREEN, 8) + line("M222 108 L232 168", BLUE, 8)
    out += f'<ellipse cx="171" cy="88" rx="22" ry="25" fill="{YELLOW}" stroke="{INK}" stroke-width="3"/>'
    return out + label(290, 30, "עצם הירך", INK, 194, 36) + label(290, 82, "פיקה", YELLOW, 190, 86) + label(60, 60, "צולבות", RED, 164, 118) + label(52, 130, "מניסקוס", TEAL, 124, 131) + label(60, 220, "שוקה", INK, 156, 214) + label(295, 214, "שוקית", BLUE, 231, 214)

def a4():  # spine, side view
    out, regions = "", [(7, PINK, 15), (12, BLUE, 18), (5, GREEN, 24)]
    xs = [178, 183, 187, 189, 188, 184, 178, 171, 163, 156, 151, 148, 147, 149, 153, 158, 165, 172, 178, 182, 183, 181, 176, 169]
    i, y = 0, 4
    for count, color, w in regions:
        for _ in range(count):
            h = 6 + w * .12
            out += f'<rect x="{xs[i] - w / 2}" y="{y}" width="{w}" height="{h}" rx="3" fill="{color}" stroke="{INK}" stroke-width="2"/>'
            y += h + 1.6
            i += 1
    out += shape(f"M156 {y} L184 {y + 2} Q170 {y + 28} 150 {y + 30} Q146 {y + 14} 156 {y}", YELLOW) + circle(142, y + 36, 5, PURPLE)
    return out + label(270, 40, "צוואר · 7", PINK, 197, 40) + label(78, 100, "חזה · 12", BLUE, 142, 110) + label(278, 190, "מותן · 5", GREEN, 195, 190) + label(76, 228, "עצה", YELLOW, 152, y + 14) + label(255, 250, "זנב", PURPLE, 148, y + 36)

def a5():  # shoulder girdle, front view
    out = "".join(line(f"M178 {88 + i * 24} Q130 {78 + i * 24} 96 {106 + i * 24}", "#d8c690", 9) for i in range(5))
    out += shape("M96 56 L150 70 L120 160 Z", PURPLE) + limb("M180 66 L180 204", 18, YELLOW)
    out += limb("M176 66 Q140 50 96 56", 11, PINK) + circle(80, 78, 20, TEAL) + limb("M72 94 L48 214", 20, BLUE)
    return out + label(142, 20, "בריח", PINK, 138, 55) + label(270, 110, "עצם החזה", YELLOW, 186, 118) + label(228, 180, "שכמה", PURPLE, 119, 122) + label(56, 28, "מפרק הכתף", TEAL, 74, 66) + label(112, 232, "הומרוס", BLUE, 52, 196)

def a6():  # muscle to sarcomere
    out = shape("M16 100 Q80 30 150 100 Q80 170 16 100 Z", RED) + line("M30 100 Q84 66 138 100 M30 100 Q84 134 138 100 M34 100 L134 100", "#fff", 2.5)
    out += circle(206, 100, 40, PINK) + "".join(circle(206 + dx, 100 + dy, 10, YELLOW) for dx, dy in [(0, 0), (-21, 0), (21, 0), (-11, -19), (11, -19), (-11, 19), (11, 19)])
    out += limb("M268 100 L336 100", 22, YELLOW) + line("M284 90 L284 110 M302 90 L302 110 M320 90 L320 110", INK, 2)
    out += f'<rect x="60" y="186" width="240" height="56" rx="8" fill="#fff" stroke="{INK}" stroke-width="3"/>'
    out += line("M72 194 L72 234 M288 194 L288 234", INK, 5) + line("M74 202 L152 202 M74 226 L152 226 M208 202 L286 202 M208 226 L286 226", BLUE, 6) + line("M116 214 L244 214", PURPLE, 11)
    out += line("M150 100 L164 100 M247 100 L262 100", INK, 3)
    return out + label(80, 24, "שריר", RED) + label(206, 40, "צרור", PINK) + label(302, 62, "סיב", YELLOW) + label(180, 168, "סרקומר", INK) + label(110, 262, "אקטין", BLUE) + label(250, 262, "מיוזין", PURPLE)

def a7():  # leg muscles, front
    out = shape("M106 10 Q180 0 254 10 L240 54 Q180 74 120 54 Z", BONE) + limb("M142 52 L152 270", 14) + limb("M218 52 L208 270", 14)
    out += oval(130, 40, 17, 28, PURPLE, 30) + shape("M124 62 Q104 120 142 168 Q168 120 150 64 Z", RED) + shape("M154 66 Q170 100 160 140 Q176 108 180 70 Z", GREEN)
    out += line("M128 48 Q150 100 168 176", YELLOW, 10) + oval(151, 178, 13, 15, BONE) + shape("M146 194 Q128 224 150 260 Q164 224 158 196 Z", BLUE)
    out += shape("M236 62 Q256 120 218 168 Q192 120 210 64 Z", PINK) + shape("M214 194 Q246 214 214 256 Q200 224 214 194 Z", TEAL)
    return out + label(52, 28, "עכוז", PURPLE, 122, 36) + label(48, 110, "ארבע-ראשי", RED, 128, 112) + label(50, 170, "סרטוריוס", YELLOW, 160, 150) + label(298, 74, "מקרבים", GREEN, 169, 94) + label(304, 130, "המסטרינג", PINK, 232, 122) + label(300, 228, "תאומים", TEAL, 224, 224) + label(56, 232, "שוקתי קדמי", BLUE, 144, 228)

def a8():  # the core as a can
    out = f'<rect x="108" y="66" width="144" height="150" fill="#fde2e4"/>'
    out += shape("M108 78 Q180 4 252 78 Q180 56 108 78 Z", PINK) + shape("M108 204 Q180 282 252 204 Q180 228 108 204 Z", PURPLE)
    out += shape("M108 80 Q86 140 108 204 L130 208 Q112 140 130 76 Z", BLUE) + shape("M252 80 Q274 140 252 204 L230 208 Q248 140 230 76 Z", GREEN)
    out += "".join(f'<rect x="{x}" y="{y}" width="20" height="27" rx="6" fill="{YELLOW}" stroke="{INK}" stroke-width="2.5"/>' for x in (138, 161) for y in (92, 123, 154))
    out += "".join(f'<rect x="200" y="{82 + i * 22}" width="22" height="18" rx="4" fill="{BONE}" stroke="{INK}" stroke-width="2.5"/>' for i in range(6))
    return out + label(180, 18, "סרעפת", PINK, 180, 40) + label(180, 266, "רצפת האגן", PURPLE, 180, 244) + label(52, 120, "בטן רוחבית", BLUE, 106, 132) + label(52, 180, "ישר בטני", YELLOW, 140, 168) + label(310, 130, "שרירי הגב", GREEN, 256, 140) + label(310, 190, "חוליות", INK, 222, 180)

def a9():  # arm muscles, side view
    out = limb("M96 62 L168 170", 18) + limb("M170 172 L292 130", 15) + circle(296, 128, 15, BONE) + circle(170, 172, 14, YELLOW)
    out += shape("M72 62 Q96 18 138 54 Q128 94 112 112 Q82 96 72 62 Z", PINK) + shape("M120 82 Q196 76 190 154 Q148 140 120 82 Z", RED)
    out += shape("M96 96 Q82 160 162 184 Q158 142 96 96 Z", BLUE) + shape("M184 154 Q226 126 262 132 Q232 168 182 172 Z", GREEN)
    return out + label(50, 28, "דלתא", PINK, 92, 52) + label(234, 72, "דו-ראשי", RED, 168, 108) + label(54, 180, "תלת-ראשי", BLUE, 112, 146) + label(240, 206, "מכופפי האמה", GREEN, 218, 154) + label(130, 230, "מרפק", YELLOW, 170, 184)

def a10():  # walking, running, jumping
    out = line("M10 222 L350 222", INK, 4)
    out += figure(64, 100, 1.05, BLUE, "M0 10 L-22 40 L-24 62 M0 10 L22 38 L36 52", "M0 62 L-22 90 L-30 112 M0 62 L20 90 L28 112")
    out += figure(180, 82, 1.05, PINK, "M0 10 L-26 28 L-18 52 M0 10 L26 34 L44 18", "M0 62 L-30 82 L-52 74 M0 62 L30 80 L30 112")
    out += figure(298, 62, 1.05, GREEN, "M0 10 L-28 -8 L-36 -34 M0 10 L28 -8 L36 -34", "M0 62 L-24 90 L-12 112 M0 62 L24 90 L12 112")
    out += line("M282 200 L282 214 M298 196 L298 214 M314 200 L314 214", GREEN, 4)
    return out + label(64, 248, "הליכה", BLUE) + label(180, 248, "ריצה", PINK) + label(298, 248, "קפיצה", GREEN)

def hero():
    out = circle(180, 140, 126, YELLOW) + circle(300, 60, 22, TEAL) + circle(52, 214, 30, PINK) + circle(66, 62, 12, PURPLE)
    return out + figure(180, 92, 1.35, BLUE, "M0 10 L-34 -6 L-62 -34 M0 10 L36 26 L68 6", "M0 62 L-34 78 L-62 62 M0 62 L30 94 L18 122")

def write(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    drawings = {f"unit-{i:02}": f for i, f in enumerate([a1, a2, a3, a4, a5, a6, a7, a8, a9, a10], 1)}
    drawings["hero"] = hero
    bodies = {name: draw() for name, draw in drawings.items()}
    bodies.update(yoga())
    for name, body in bodies.items():
        (folder / f"{name}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 280" font-family="Arial, sans-serif">{body}</svg>\n', encoding="utf-8")


def yoga():
    """Simple pose drawings: head (x, y) and limb paths."""
    poses = {
        "mountain": (180, 50, "M180 76 L180 160", "M180 90 L152 130 L148 168 M180 90 L208 130 L212 168", "M180 160 L168 210 L166 256 M180 160 L192 210 L194 256", BLUE),
        "dog": (130, 196, "M190 100 L132 170", "M132 170 L100 212 L70 256", "M190 100 L240 178 L290 256", GREEN),
        "warrior": (180, 62, "M180 86 L180 160", "M180 100 L120 100 L60 100 M180 100 L240 100 L300 100", "M180 160 L112 186 L104 256 M180 160 L240 208 L292 256", RED),
        "tree": (180, 62, "M180 86 L180 168", "M180 96 L148 66 L176 22 M180 96 L212 66 L184 22", "M180 168 L180 214 L180 256 M180 168 L232 190 L186 212", PURPLE),
        "fold": (150, 214, "M190 130 L158 192", "M162 182 L172 220 L178 250", "M190 130 L198 192 L196 256", TEAL),
        "cobra": (92, 130, "M180 236 L108 164", "M112 170 L118 214 L104 252", "M180 236 L250 246 L318 250", PINK),
        "bridge": (66, 234, "M180 176 L96 236", "M100 238 L150 250 L202 252", "M180 176 L248 188 L246 256", BLUE),
        "twist": (176, 78, "M178 102 L182 200", "M178 116 L132 164 L120 232 M178 116 L222 160 L250 232", "M182 200 L116 236 L206 244 M182 200 L228 144 L232 238", GREEN),
        "child": (92, 232, "M222 196 L116 226", "M130 222 L84 250 L36 254", "M222 196 L168 252 L266 252", PURPLE),
        "rest": (58, 232, "M82 240 L190 240", "M96 238 L130 254 L170 256", "M190 240 L250 246 L316 250", TEAL),
    }
    out = {}
    for name, (x, y, trunk, arms, legs, color) in poses.items():
        out["yoga-" + name] = (circle(180, 150, 118, "#fff4c7") + line("M16 266 L344 266", INK, 5)
                               + limb(legs, 14, color) + limb(trunk, 24, color) + limb(arms, 10, color) + circle(x, y, 20, BONE))
    return out
