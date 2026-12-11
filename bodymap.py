"""The tappable body on the home page: rendered pictures (tools/render/pose.py) with a label for each region."""
B, M = "#2b45e8", "#c4164d"

def region(unit, name, text, x, y, tx, ty, color):
    return (f'<a href="units/unit-{unit:02}.html" aria-label="יחידה {unit}: {name}" class="region">'
            f'<circle class="hit" cx="{tx}" cy="{ty}" r="30"/>'
            f'<path d="M{x} {y} L{tx} {ty}" stroke="#fff" stroke-width="1.5"/><circle cx="{tx}" cy="{ty}" r="5" fill="{color}" stroke="#fff" stroke-width="2"/>'
            f'<rect class="pill" x="{x - 50}" y="{y - 17}" width="100" height="34" rx="17" fill="{color}" stroke="#fff" stroke-width="1.5"/>'
            f'<text x="{x}" y="{y + 5}" text-anchor="middle" font-size="15" font-weight="700" fill="#fff">{text}</text></a>')

LAYERS = {
    "bones": [(4, "שדרה וצלעות", "שדרה וצלעות", 304, 150, 190, 168, B), (5, "כתף וזרוע", "כתף וזרוע", 56, 118, 128, 140, B),
              (3, "אגן וברך", "אגן וברך", 304, 300, 205, 268, B), (2, "כף רגל ושוק", "כף רגל", 56, 470, 150, 505, B)],
    "muscles": [(9, "שרירי כתף וזרוע", "כתף וזרוע", 56, 190, 126, 124, M), (8, "שרירי המרכז", "המרכז", 304, 232, 182, 210, M),
                (7, "שרירי הרגליים", "הרגליים", 304, 370, 207, 336, M), (6, "מה זה שריר", "מה זה שריר?", 304, 92, 237, 150, M)],
}

def svg(kind, hidden=False):
    return (f'<svg class="bodymap" data-layer="{kind}" viewBox="0 0 360 544" font-family="AnaPlex, Arial, sans-serif"'
            f'{" hidden" if hidden else ""}><image href="assets/art/body-{kind}.webp" width="360" height="544"/>'
            + "".join(region(*r) for r in LAYERS[kind]) + "</svg>")
