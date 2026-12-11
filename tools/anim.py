"""Small moving drawings for words that describe a movement or an idea. Run: python3 -B tools/anim.py"""
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "assets" / "point"
INK, PINK, BLUE, PALE, GREEN = "#121228", "#ff2175", "#2b45e8", "#d9d4c8", "#0a9b74"

def svg(name, body, css=""):
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 280" width="640" height="560" font-family="Arial, sans-serif" font-weight="700">'
        f'<style>text{{direction:rtl;text-anchor:middle;font-size:20px;fill:{INK}}}.l{{stroke:{INK};stroke-width:16;stroke-linecap:round;stroke-linejoin:round;fill:none}}{css}'
        '@media (prefers-reduced-motion:reduce){*{animation-play-state:paused!important}}</style>'
        f'<rect width="320" height="280" fill="#f6f4fc"/>{body}</svg>', encoding="utf-8")

def line(d, colour=INK, width=16, extra=""):
    return f'<path d="{d}" stroke="{colour}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" fill="none" {extra}/>'

def dot(x, y, r=11, colour=PINK):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{colour}" stroke="#fff" stroke-width="3"/>'

def text(x, y, words, cls="", colour=None):
    return f'<text x="{x}" y="{y}" class="{cls}"' + (f' style="fill:{colour}"' if colour else "") + f'>{words}</text>'

# two captions that take turns, in step with a 3s there-and-back movement
TURNS = ".a{animation:a 4s step-end infinite}.b{animation:b 4s step-end infinite}@keyframes a{0%{opacity:1}50%{opacity:0}}@keyframes b{0%{opacity:0}50%{opacity:1}}"

# bend and straighten at the elbow
svg("flex",
    line("M110 60V165") + f'<g class="m">{line("M110 165H215", BLUE)}{dot(215, 165, 13, BLUE)}</g>' + dot(110, 165) + dot(110, 60, 20, INK)
    + text(160, 250, "כפיפה: הזווית נסגרת", "a", BLUE) + text(160, 250, "יישור: הזווית נפתחת", "b", PINK) + text(70, 195, "מרפק"),
    TURNS + ".m{transform-origin:110px 165px;animation:m 4s ease-in-out infinite}@keyframes m{0%{transform:rotate(40deg)}45%,50%{transform:rotate(-105deg)}95%,100%{transform:rotate(40deg)}}")

# away from the middle and back
svg("abduct",
    line("M160 80V160M160 160L138 225M160 160L182 225") + dot(160, 52, 22, INK) + line("M135 90L120 165")
    + line("M160 20V232", PALE, 3, 'stroke-dasharray="7 7"') + f'<g class="m">{line("M185 90L200 165", BLUE)}</g>' + line("M135 90H185") + dot(185, 90)
    + text(160, 262, "הרחקה: מתרחקים מקו האמצע", "a", BLUE) + text(160, 262, "קירוב: חוזרים אל האמצע", "b", PINK),
    TURNS + ".m{transform-origin:185px 90px;animation:m 4s ease-in-out infinite}@keyframes m{0%{transform:rotate(0)}45%,50%{transform:rotate(-90deg)}95%,100%{transform:rotate(0)}}")

# rotation, seen from above
svg("rotate",
    text(160, 32, "מסתכלים מלמעלה") + line("M90 150H230", INK, 26) + dot(160, 150, 36, INK) + line("M160 112l-8 12h16z", INK, 3)
    + f'<g class="m">{line("M230 150V80", BLUE)}{dot(230, 80, 13, BLUE)}</g>' + dot(230, 150)
    + line("M268 92A66 66 0 0 0 192 92", PINK, 4, 'stroke-dasharray="6 8"')
    + text(160, 230, "רוטציה: הזרוע מסתובבת") + text(160, 256, "סביב עצמה, פנימה והחוצה"),
    ".m{transform-origin:230px 150px;animation:m 4s ease-in-out infinite alternate}@keyframes m{from{transform:rotate(-55deg)}to{transform:rotate(55deg)}}")

# lever: the same bag, near and far
svg("lever",
    line("M95 70V160L80 235M95 160L115 235") + dot(95, 46, 20, INK) + line("M30 240H290", PALE, 6)
    + f'<g class="arm">{line("M95 95H135")}</g><g class="bag"><rect x="122" y="95" width="36" height="34" rx="6" fill="{BLUE}"/></g>'
    + f'<circle class="load" cx="90" cy="125" r="16" fill="{PINK}" opacity=".85"/>'
    + text(160, 268, "קרוב לגוף: קל", "a", GREEN) + text(160, 268, "רחוק מהגוף: הגב עובד קשה", "b", PINK),
    TURNS + ".bag{animation:bag 4s ease-in-out infinite}.arm{transform-origin:95px 95px;animation:arm 4s ease-in-out infinite}.load{transform-origin:90px 125px;animation:load 4s ease-in-out infinite}"
    "@keyframes bag{0%,5%{transform:translateX(0)}45%,55%{transform:translateX(105px)}95%,100%{transform:translateX(0)}}"
    "@keyframes arm{0%,5%{transform:scaleX(1)}45%,55%{transform:scaleX(3.6)}95%,100%{transform:scaleX(1)}}"
    "@keyframes load{0%,5%{transform:scale(.6)}45%,55%{transform:scale(1.9)}95%,100%{transform:scale(.6)}}")

# balance: the weight over the feet or outside them
svg("balance",
    line("M20 232H300", PALE, 6) + f'<rect x="130" y="228" width="60" height="12" rx="6" fill="{GREEN}"/>'
    + f'<g class="m">{line("M160 82V150L142 225M160 150L178 225M130 130L160 90L190 130")}{dot(160, 56, 20, INK)}{line("M160 140V232", PINK, 4, "stroke-dasharray=" + chr(34) + "6 6" + chr(34))}{dot(160, 140)}</g>'
    + text(65, 140, "מרכז הכובד") + text(160, 268, "הנקודה מעל הרגליים: יציבים", "a", GREEN) + text(160, 268, "יצאה מהרגליים: נופלים", "b", PINK),
    TURNS + ".m{transform-origin:160px 228px;animation:m 4s ease-in-out infinite}@keyframes m{0%,10%{transform:rotate(0)}55%,85%{transform:rotate(27deg)}100%{transform:rotate(0)}}")

def person(x, side=False):
    if side:
        return line(f"M{x} 78V150V215H{x + 16}", INK, 12) + line(f"M{x} 90L{x + 8} 150", INK, 9) + dot(x, 56, 17, INK) + dot(x + 17, 56, 4, INK)
    return line(f"M{x} 78V150L{x - 13} 215M{x} 150L{x + 13} 215M{x - 28} 145L{x - 18} 88H{x + 18}L{x + 28} 145", INK, 11) + dot(x, 56, 17, INK)

def plane(d):
    return line(d, PINK, 6, 'stroke-dasharray="10 8"')

svg("planes",
    person(55) + plane("M55 22V235") + person(160, True) + plane("M160 22V235") + person(265) + plane("M222 125H308")
    + text(55, 258, "ימין | שמאל") + text(160, 258, "קדימה | אחורה") + text(265, 258, "למעלה | למטה")
    + text(55, 278, "סגיטלי") + text(160, 278, "פרונטלי") + text(265, 278, "רוחבי"),
    "text{font-size:15px}")

def arrow(x1, y1, x2, y2, colour):
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    wing = " ".join(f"M{x2} {y2}L{x2 - 14 * math.cos(a + s):.0f} {y2 - 14 * math.sin(a + s):.0f}" for s in (-.55, .55))
    return line(f"M{x1} {y1}L{x2} {y2}{wing}", colour, 6)

svg("directions",
    line("M160 82V160L140 230M160 160L180 230M118 175L135 92H185L202 175") + dot(160, 55, 22, INK) + line("M160 18V245", PALE, 3, 'stroke-dasharray="7 7"')
    + f'<g class="p">{arrow(70, 128, 142, 128, BLUE)}{text(60, 110, "מדיאלי", colour=BLUE)}{text(60, 160, "אל האמצע")}</g>'
    + f'<g class="p">{arrow(215, 100, 242, 170, PINK)}{text(268, 195, "דיסטלי", colour=PINK)}{text(262, 220, "רחוק מהגו")}</g>'
    + text(268, 75, "פרוקסימלי", colour=GREEN) + text(266, 98, "קרוב לגו") + arrow(240, 66, 200, 88, GREEN)
    + text(60, 258, "לטרלי: הצידה", colour=PINK),
    "text{font-size:17px}")

# the three kinds of work of a muscle
svg("contract",
    line("M95 55V170") + dot(95, 55, 18, INK) + f'<g class="m">{line("M95 170H195")}<circle cx="212" cy="170" r="24" fill="{BLUE}"/></g>'
    + f'<ellipse class="mu" cx="112" cy="112" rx="13" ry="44" fill="{PINK}"/>' + dot(95, 170)
    + text(160, 245, "עולים: השריר מתקצר", "u", PINK) + text(160, 270, "קונצנטרי", "u")
    + text(160, 245, "מחזיקים: האורך לא משתנה", "h", BLUE) + text(160, 270, "איזומטרי", "h")
    + text(160, 245, "יורדים לאט: מתארך ובולם", "d", GREEN) + text(160, 270, "אקסצנטרי", "d"),
    ".m{transform-origin:95px 170px;animation:m 7s ease-in-out infinite}.mu{transform-origin:112px 112px;animation:mu 7s ease-in-out infinite}"
    ".u{animation:u 7s infinite}.h{animation:h 7s infinite}.d{animation:d 7s infinite}"
    "@keyframes m{0%{transform:rotate(15deg)}30%,55%{transform:rotate(-70deg)}100%{transform:rotate(15deg)}}"
    "@keyframes mu{0%{transform:scale(1,1)}30%,55%{transform:scale(1.8,.74)}100%{transform:scale(1,1)}}"
    "@keyframes u{0%,29%{opacity:1}30%,100%{opacity:0}}@keyframes h{0%,29%{opacity:0}30%,55%{opacity:1}56%,100%{opacity:0}}@keyframes d{0%,55%{opacity:0}56%,100%{opacity:1}}")

# tipping the pelvis
svg("tilt",
    text(160, 30, "האגן מהצד, הפנים ימינה")
    + f'<g class="m"><path d="M110 100H205Q200 175 158 182Q115 175 110 100Z" fill="{PALE}" stroke="{INK}" stroke-width="5"/>{line("M110 100H205", PINK, 10)}</g>'
    + line("M150 55V95", INK, 20) + line("M158 185V240", INK, 20) + dot(158, 165)
    + text(160, 268, "נשפך קדימה", "a", PINK) + text(160, 268, "נשפך אחורה", "b", BLUE),
    TURNS + ".m{transform-origin:158px 150px;animation:m 4s ease-in-out infinite}@keyframes m{0%,5%{transform:rotate(0)}22%,30%{transform:rotate(22deg)}50%,55%{transform:rotate(0)}72%,80%{transform:rotate(-22deg)}100%{transform:rotate(0)}}")

# breathing: the dome under the lungs
svg("breath",
    f'<g class="lung"><ellipse cx="122" cy="112" rx="40" ry="62" fill="#ffc2d6"/><ellipse cx="198" cy="112" rx="40" ry="62" fill="#ffc2d6"/></g>'
    + line("M160 25C80 25 62 120 70 205M160 25C240 25 258 120 250 205", INK, 7)
    + f'<g class="dome">{line("M72 190Q160 120 248 190", PINK, 13)}</g>' + text(160, 222, "הסרעפת", colour=PINK)
    + text(160, 262, "שאיפה: הכיפה יורדת, אוויר נכנס", "a") + text(160, 262, "נשיפה: הכיפה עולה, אוויר יוצא", "b"),
    TURNS + "text{font-size:18px}.dome{animation:dome 4s ease-in-out infinite}.lung{transform-origin:160px 55px;animation:lung 4s ease-in-out infinite}"
    "@keyframes dome{0%{transform:translateY(0)}45%,50%{transform:translateY(22px)}95%,100%{transform:translateY(0)}}"
    "@keyframes lung{0%{transform:scale(.9,.85)}45%,50%{transform:scale(1.05,1.12)}95%,100%{transform:scale(.9,.85)}}")

# bone, ligament, tendon, cartilage, muscle
svg("tissues",
    line("M120 10V105", PALE, 42) + line("M135 158H300", PALE, 36) + line("M112 108Q112 138 138 150", "#5fc8ee", 13)
    + line("M98 98Q88 150 135 175", GREEN, 8) + f'<ellipse cx="170" cy="70" rx="17" ry="46" transform="rotate(-25 170 70)" fill="{PINK}"/>'
    + line("M145 20L153 30M190 108L205 148", BLUE, 7)
    + text(52, 52, "עצם") + arrow(70, 55, 105, 62, INK) + text(255, 50, "שריר", colour=PINK) + arrow(232, 52, 188, 62, PINK)
    + text(262, 128, "גיד", colour=BLUE) + text(262, 178, "שריר לעצם") + arrow(240, 122, 203, 128, BLUE)
    + text(58, 208, "רצועה", colour=GREEN) + text(62, 232, "עצם לעצם") + arrow(70, 190, 100, 158, GREEN)
    + text(222, 222, "סחוס", colour="#1686ad") + text(222, 246, "ריפוד חלק") + arrow(205, 205, 130, 138, "#1686ad"),
    "text{font-size:18px}")
print(len(list(OUT.glob("*.svg"))), "drawings")
