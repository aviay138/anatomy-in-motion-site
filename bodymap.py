"""The tappable body on the home page: a bone layer and a muscle layer, each region linking to its unit."""
INK, BONE = "#16143a", "#fff6dc"
B, M = "#2b45e8", "#e0245e"

def line(d, color, w):
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
def bone(d, w):
    return line(d, INK, w + 4) + line(d, BONE, w)
def shape(d, fill):
    return f'<path d="{d}" fill="{fill}" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>'
def both(markup):
    """Draw on one side and mirror to the other."""
    return markup + f'<g transform="translate(360 0) scale(-1 1)">{markup}</g>'

def silhouette():
    return (f'<g opacity=".55">' + both(line("M146 118 L112 186 L96 276", "#d9d6f5", 34) + line("M160 285 L152 396 L150 496", "#d9d6f5", 46))
            + '<path d="M130 100 Q180 82 230 100 L216 200 L228 292 Q180 312 132 292 L144 200 Z" fill="#d9d6f5"/>'
            + '<circle cx="180" cy="50" r="33" fill="#d9d6f5"/></g>')

def tag(unit, text, x, y, tx, ty, color):
    w = 100
    return (f'<path d="M{x} {y} L{tx} {ty}" stroke="{INK}" stroke-width="1.5"/><circle cx="{tx}" cy="{ty}" r="4" fill="{color}" stroke="#fff" stroke-width="1.5"/>'
            f'<rect x="{x - w / 2}" y="{y - 17}" width="{w}" height="34" rx="17" fill="{color}"/>'
            f'<text x="{x}" y="{y + 5}" text-anchor="middle" font-size="15" font-weight="700" fill="#fff">{text}</text>')

def region(unit, name, drawing, label):
    return f'<a href="units/unit-{unit:02}.html" aria-label="יחידה {unit}: {name}" class="region">{drawing}{label}</a>'

def bones():
    skull = bone("M180 46 L180 52", 44)
    spine = "".join(f'<rect x="172" y="{88 + i * 11}" width="16" height="9" rx="3" fill="{BONE}" stroke="{INK}" stroke-width="2"/>' for i in range(17))
    ribs = both("".join(bone(f"M172 {112 + i * 15} Q{136 + i * 3} {108 + i * 15} {146 + i * 3} {136 + i * 14}", 5) for i in range(5)))
    arm = both(bone("M172 102 L140 106", 7) + shape("M142 108 L166 118 L150 150 Z", BONE) + bone("M134 112 L112 184", 11)
               + bone("M108 194 L94 266", 6) + bone("M117 196 L102 268", 6) + bone("M96 280 L90 298 M102 282 L100 302", 4))
    pelvis = both(shape("M178 262 Q150 238 134 262 Q136 288 164 300 L178 292 Z", BONE) + bone("M146 282 L158 296 L154 388", 14)
                  + f'<circle cx="154" cy="397" r="9" fill="{BONE}" stroke="{INK}" stroke-width="2"/>')
    foot = both(bone("M154 412 L151 490", 11) + bone("M142 416 L140 486", 4) + bone("M150 500 L128 520", 11) + bone("M126 522 L116 526", 5))
    return (region(4, "שדרה וצלעות", spine + ribs, tag(4, "שדרה וצלעות", 296, 150, 190, 168, B))
            + region(5, "כתף וזרוע", arm, tag(5, "כתף וזרוע", 62, 118, 126, 140, B))
            + region(3, "אגן וברך", pelvis, tag(3, "אגן וברך", 296, 300, 218, 276, B))
            + region(2, "כף רגל ושוק", foot, tag(2, "כף רגל", 62, 460, 149, 464, B))) + skull

def muscles():
    arm = both(shape("M150 98 Q122 96 118 130 Q130 140 146 122 Z", "#ff7aa2") + shape("M124 134 Q104 152 108 186 Q128 176 134 138 Z", M)
               + shape("M108 192 Q90 220 94 264 Q114 244 118 198 Z", "#ff7aa2")
               + shape("M176 108 Q146 102 138 128 Q152 152 176 142 Z", M))
    core = (both("".join(f'<rect x="164" y="{156 + i * 26}" width="14" height="23" rx="6" fill="#ffc62b" stroke="{INK}" stroke-width="2"/>' for i in range(4))
                 + shape("M160 156 L140 164 L150 244 L168 276 L162 250 Z", "#ffa53d")))
    legs = both(shape("M150 288 Q126 330 148 388 Q168 346 166 296 Z", M) + shape("M170 298 Q184 326 164 372 Q166 330 170 298 Z", "#ff7aa2")
                + shape("M146 406 Q130 440 146 482 Q158 446 156 410 Z", "#ff7aa2") + shape("M160 408 Q172 434 156 466 Z", M))
    head = f'<circle cx="180" cy="50" r="26" fill="#ffc2d4" stroke="{INK}" stroke-width="2"/>'
    return (head + region(9, "שרירי כתף וזרוע", arm, tag(9, "כתף וזרוע", 62, 190, 118, 170, M))
            + region(8, "שרירי המרכז", core, tag(8, "המרכז", 300, 206, 200, 206, M))
            + region(7, "שרירי הרגליים", legs, tag(7, "הרגליים", 300, 370, 216, 346, M))
            + region(6, "מה זה שריר", "", tag(6, "מה זה שריר?", 300, 92, 216, 122, M)))

def svg(kind, hidden=False):
    body = bones() if kind == "bones" else muscles()
    return (f'<svg class="bodymap" data-layer="{kind}" viewBox="0 0 360 544" font-family="AnaPlex, Arial, sans-serif"'
            f'{" hidden" if hidden else ""}>{silhouette()}{body}</svg>')
