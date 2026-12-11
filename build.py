"""Builds the site from content/*.md.  Run:  pip install markdown && python build.py"""
import html, json, random, re
from pathlib import Path
import markdown
import art

ROOT = Path(__file__).parent
SITE = "אנטומיה בתנועה"

def read(name):
    text = (ROOT / "content" / f"{name}.md").read_text(encoding="utf-8")
    title, body = text.split("\n", 1)
    return title.lstrip("# ").strip(), body

def table_rows(name):
    _, body = read(name)
    rows = [[c.strip() for c in l.strip().strip("|").split("|")]
            for l in body.splitlines() if l.startswith("|")]
    return rows[2:]

def md(text):
    out = markdown.markdown(text, extensions=["tables", "sane_lists"])
    out = out.replace('<a href="http', '<a target="_blank" rel="noopener" href="http')
    out = out.replace("<table>", '<div class="table"><table>').replace("</table>", "</table></div>")
    out = out.replace("<p><strong>נסו בעצמכם:</strong>", '<p class="try"><strong>נסו בעצמכם:</strong>')
    return out

def videos(out):
    """Put an embedded player after every paragraph that links to a YouTube video."""
    def embed(m):
        found = re.findall(r'href="https://(?:youtu\.be/|www\.youtube\.com/watch\?v=)([\w-]{11})"[^>]*>(.*?)</a>', m[0])
        players = "".join(
            f'<figure><iframe src="https://www.youtube-nocookie.com/embed/{v}" title="{html.escape(t)}" '
            f'loading="lazy" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>'
            f'<figcaption>{t}</figcaption></figure>' for v, t in found)
        return m[0] + (f'<div class="videos">{players}</div>' if players else "")
    return re.sub(r"<p[ >].*?</p>", embed, out, flags=re.S)

META = json.loads((ROOT / "content" / "units.json").read_text(encoding="utf-8"))
UNITS = [(i, META[i - 1]["title"], read(f"unit-{i:02}")[1]) for i in range(1, 11)]
EXPLORE = {r[0].split()[0]: r for r in table_rows("explorations")}
QUESTIONS = table_rows("questions")

def quiz(number):
    items = "".join(f"<details><summary>{q}</summary><p>{a}</p></details>"
                    for n, q, a in QUESTIONS if n == str(number))
    return f'<section class="quiz"><h2>בדקו את עצמכם</h2>{items}</section>'

COLORS = [("#d6336c", "#ffe3ee"), ("#0a7d8c", "#d8f6fa"), ("#2563eb", "#e0ebff"), ("#7c3aed", "#eee5ff"), ("#15803d", "#dcf7e3"),
          ("#a15c00", "#fff0c2"), ("#c1121f", "#ffe2e2"), ("#0369a1", "#dbf0ff"), ("#4338ca", "#e5e4ff"), ("#a21caf", "#fbe3fd")]
MEDIA = json.loads((ROOT / "content" / "media.json").read_text(encoding="utf-8"))
PRACTICE = json.loads((ROOT / "content" / "practice.json").read_text(encoding="utf-8"))

def paint(i):
    return f"--c:{COLORS[i - 1][0]};--t:{COLORS[i - 1][1]}"

def bank():
    """50 questions per unit: 10 written ones, plus every concept in facts.txt asked in both directions.
    Each question is [question, right answer, wrong, wrong]."""
    rng = random.Random(7)
    out = {}
    text = (ROOT / "content" / "facts.txt").read_text(encoding="utf-8")
    for section in re.split(r"^## ", text, flags=re.M)[1:]:
        number, body = section.split("\n", 1)
        questions = list(PRACTICE["quiz"][number])
        for group in body.strip().split("\n\n"):
            facts = [line.split("|") for line in group.splitlines()]
            for term, meaning in facts:
                others = [f for f in facts if f[0] != term]
                questions.append([f"איזה מושג מתאים לתיאור: \u201c{meaning}\u201d?", term] + [f[0] for f in rng.sample(others, 2)])
                questions.append([f"מה נכון לגבי \u201c{term}\u201d?", meaning] + [f[1] for f in rng.sample(others, 2)])
        assert len(questions) == 50, (number, len(questions))
        out[number] = questions
    return out

BANK = bank()

def media(i, text):
    """Videos already linked in the unit text are embedded there, so they are skipped here."""
    m = MEDIA[i - 1]
    videos_ = "".join(
        f'<figure><iframe src="https://www.youtube-nocookie.com/embed/{v["id"]}" title="{html.escape(v["title"])}" loading="lazy" '
        f'allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe><figcaption><strong>{v["title"]}</strong> · {v["credit"]} · '
        f'<a target="_blank" rel="noopener" href="https://www.youtube.com/watch?v={v["id"]}">לצפייה ביוטיוב</a></figcaption></figure>'
        for v in m["videos"] if v["id"] not in text)
    models = "".join(
        f'<div class="model"><button type="button" class="load3d" data-model="{d["model"]}">{d["title"]}<small>להצגת המודל בתלת מימד</small></button>'
        f'<a target="_blank" rel="noopener" href="https://caskanatomy.info/open3dviewer/?model={d["model"]}">לפתיחה בחלון מלא</a></div>'
        for d in m["models"])
    watch = f'<h2>צופים</h2><div class="videos">{videos_}</div>' if videos_ else ""
    return (f'<section class="media" id="media">{watch}<h2>מסובבים בתלת מימד</h2><div class="models">{models}</div>'
            '<p class="note">המודלים: Open 3D Model, ברישיון CC BY-SA. אם מודל לא נטען כאן, פותחים אותו בחלון מלא.</p></section>')

def practice(i):
    return (f'<section class="practice" id="practice"><h2>מתרגלים</h2>'
            f'<div class="game" data-quiz="{i}" data-size="10"><h3>חידון: 10 שאלות מתוך 50</h3></div>'
            f'<div class="game" data-match="{i}"><h3>משחק התאמה</h3></div>'
            f'<div class="game" data-cards="{i}"><h3>כרטיסיות</h3></div></section>')

def page(path, title, main, home=False, color=None, scripts=False):
    up = "../" if "/" in path else ""
    links = [("index.html#units", "יחידות"), ("start.html", "מתחילים כאן"),
             ("questions.html", "שאלות"), ("explorations.html", "תנועה"), ("about.html", "אודות")]
    links.insert(2, ("practice.html", "תרגול"))
    nav = "".join(f'<a class="ana-button" href="{up}{h}"' + (' aria-current="page"' if h == path else "") + f'>{l}</a>'
                  for h, l in links)
    body = main if home else f'<article class="ana-page">{main}</article>'
    style = f' style="{paint(color)}"' if color else ""
    js = f'<script src="{up}assets/data.js"></script>\n<script src="{up}assets/app.js"></script>\n' if scripts else ""
    (ROOT / path).write_text(f"""<!doctype html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | {SITE}</title>
<link rel="stylesheet" href="{up}assets/skeleton.css">
<link rel="stylesheet" href="{up}assets/style.css">
</head>
<body>
<div class="ana-room"{style}>
<nav class="ana-nav" aria-label="ניווט בחדר הלימוד"><a class="ana-home" href="{up}index.html">חדר הלימוד</a><div class="ana-navlinks">{nav}</div></nav>
<main>
{body}
</main>
<footer class="ana-footer">אתר לימוד עצמאי. <a href="{up}about.html">על האתר והמקורות</a></footer>
</div>
{js}</body>
</html>
""", encoding="utf-8")

KNEE_CHECK = """<section class="ana-quiz" id="knee"><p class="ana-kicker">בדיקת הבנה</p>
<h3>אילו שתי עצמות יוצרות את המגע העיקרי במפרק הברך בזמן כפיפה ויישור?</h3>
<div class="ana-choices">
<button type="button" class="ana-button" data-ok="1">עצם הירך והשוקה</button>
<button type="button" class="ana-button">פיקת הברך והשוקית</button>
<button type="button" class="ana-button">עצם הירך ועצם הקרסול</button></div>
<p role="status"></p>
<p><a target="_blank" rel="noopener" href="https://openstax.org/books/anatomy-and-physiology-2e/pages/9-6-anatomy-of-selected-synovial-joints">מקור אנטומי: OpenStax, פרק 9.6</a></p></section>
<script>
const buttons = document.querySelectorAll("#knee .ana-choices button");
buttons.forEach(b => b.addEventListener("click", () => {
  buttons.forEach(x => x.setAttribute("aria-pressed", x === b));
  document.querySelector("#knee [role=status]").textContent = (b.dataset.ok ? "נכון. " : "לא בדיוק. ") +
    "משטחי עצם הירך והשוקה נפגשים ונעים זה ביחס לזה. הפיקה נעה מול עצם הירך.";
}));
</script>"""

(ROOT / "units").mkdir(exist_ok=True)
for i, title, body in UNITS:
    _, idea, move = EXPLORE[str(i)]
    prev = f'<a href="unit-{i-1:02}.html">→ יחידה {i-1}</a>' if i > 1 else "<span></span>"
    nxt = f'<a href="unit-{i+1:02}.html">יחידה {i+1} ←</a>' if i < 10 else '<a href="../questions.html">לבנק השאלות ←</a>'
    page(f"units/unit-{i:02}.html", title,
         f'<header class="banner"><p class="kicker">יחידה {i} מתוך 10</p><h1>{title}</h1>'
         f'<img src="../assets/art/unit-{i:02}.svg" alt="ציור סכמטי: {title}" width="360" height="280"></header>'
         f'<nav class="jump"><a href="#read">קוראים</a><a href="#more">הרחבה</a><a href="#media">צופים ותלת מימד</a><a href="#practice">מתרגלים</a></nav>'
         f'<div id="read">{videos(md(body))}</div>'
         f'<section class="more" id="more"><h2>הרחבה: טבלאות וסיכום</h2>{md((ROOT / "content" / f"more-{i:02}.md").read_text(encoding="utf-8"))}</section>'
         f'<section class="explore"><h2>חקירה בתנועה</h2><p><strong>{idea}.</strong> {move}.</p>'
         f'<p class="note">לאט, בטווח קטן ובלי כאב.</p></section>'
         f'{media(i, body)}{KNEE_CHECK if i == 3 else ""}{practice(i)}{quiz(i)}<nav class="pager">{prev}{nxt}</nav>',
         color=i, scripts=True)

for name in ["start", "about", "explorations"]:
    title, body = read(name)
    page(f"{name}.html", title, f"<h1>{title}</h1>{md(body)}")

def listing(i, title):
    items = "".join(f"<details><summary>{q[0]}</summary><p>{q[1]}</p></details>" for q in BANK[str(i)])
    return f'<details class="unitbank" style="{paint(i)}"><summary>יחידה {i}: {title} · 50 שאלות</summary><div class="quiz">{items}</div></details>'

page("questions.html", "מאגר 500 שאלות", "<h1>מאגר 500 שאלות</h1><p>50 שאלות בכל יחידה. פותחים יחידה, ולוחצים על שאלה כדי לראות את התשובה. "
     'לתרגול עם ניקוד עוברים ל<a href="practice.html">תרגול</a>.</p>' + "".join(listing(i, t) for i, t, _ in UNITS))

options = '<option value="all">כל היחידות</option>' + "".join(f'<option value="{i}">יחידה {i}: {t}</option>' for i, t, _ in UNITS)
page("practice.html", "תרגול", f"""<h1>תרגול</h1><p>בוחרים נושא ומספר שאלות. השאלות נשלפות באקראי ממאגר של 500.</p>
<div class="picker"><label>נושא <select id="topic">{options}</select></label>
<label>שאלות <select id="size"><option>10</option><option selected>20</option><option>50</option></select></label></div>
<div class="game" id="exam" data-quiz="all" data-size="20"><h3>מבחן</h3></div>""", scripts=True)

(ROOT / "assets" / "data.js").write_text("window.BANK=" + json.dumps(BANK, ensure_ascii=False) + ";\nwindow.CARDS="
    + json.dumps(PRACTICE["cards"], ensure_ascii=False) + ";\n", encoding="utf-8")
art.write(ROOT / "assets" / "art")

def plain(text):
    text = re.sub(r"\]\([^)]*\)", "]", text)
    return " ".join(re.sub(r"[#*|\[\]]", " ", text).split())

cards = "".join(
    f'<article class="ana-unit" style="{paint(i)}" data-unit="{i}" data-search="{html.escape(" ".join([t, META[i-1]["summary"], META[i-1]["keywords"], plain(body), plain((ROOT / "content" / f"more-{i:02}.md").read_text(encoding="utf-8"))]))}">'
    f'<img src="assets/art/unit-{i:02}.svg" alt="" width="360" height="280" loading="lazy"><div class="ana-unit-meta"><span dir="ltr">{i:02}</span><span class="best"></span></div>'
    f'<h3><a href="units/unit-{i:02}.html">{t}</a></h3><p>{META[i-1]["summary"]}</p></article>'
    for i, t, body in UNITS)

page("index.html", "חדר הלימוד", f"""<header class="ana-hero">
<p class="ana-kicker">חדר לימוד עצמאי</p>
<div class="ana-stamp">10<br>יחידות</div>
<h1><span>אנטומיה</span><span class="ana-outline">בתנועה</span></h1>
<img class="heroart" src="assets/art/hero.svg" alt="" width="360" height="280">
<p class="ana-intro">להבין איך הגוף בנוי, ואז לראות את זה בתנועה. בוחרים נושא, לומדים מאפס ומתרגלים.</p>
<div class="ana-search" role="search"><input id="q" aria-label="חיפוש בנושא לימוד" placeholder="מה לחפש? למשל ברך או נשימה">
<button type="button" class="ana-button ana-search-button" id="go">חיפוש</button></div>
</header>
<a class="bigpractice" href="practice.html">500 שאלות לתרגול ←</a>
<section class="ana-section" id="units">
<div class="ana-section-head"><h2>יחידות הלימוד</h2><span role="status" id="count">10 נושאים</span></div>
<div class="ana-grid">{cards}</div>
</section>
<script>
const q = document.getElementById("q");
function search() {{
  const words = q.value.trim().split(/\\s+/).filter(Boolean);
  let shown = 0;
  document.querySelectorAll(".ana-unit").forEach(u => {{
    u.hidden = !words.every(w => u.dataset.search.includes(w));
    if (!u.hidden) shown++;
  }});
  document.getElementById("count").textContent = words.length ? "תוצאות: " + shown : "10 נושאים";
}}
q.addEventListener("input", search);
document.getElementById("go").addEventListener("click", () => {{ search(); document.getElementById("units").scrollIntoView(); }});
</script>""", home=True, scripts=True)
