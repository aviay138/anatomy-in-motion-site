"""Builds the site from content/*.md.  Run:  pip install markdown && python build.py"""
import datetime, hashlib, html, json, random, re
from pathlib import Path
import markdown
import bodymap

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
N = len(META)  # units of the anatomy course, from content/units.json

def lessons_of(i):
    """Lessons of a unit: unit 4 has a fourth (the neck), every other unit three."""
    return (1, 2, 3, 4) if i == 4 else (1, 2, 3)

LESSON_KEYS = [(i, n) for i in range(1, N + 1) for n in lessons_of(i)]
WORD = {3: "שלושה", 4: "ארבעה"}

def jid(i):
    """Yoga already owns journey, filter and game id 11, so the anatomy unit 11 is 12 there (shown as 11)."""
    return 12 if i == 11 else i

def art(i):
    return f"unit-{i:02}.svg" if i == 11 else f"unit-{i:02}.webp"

UNITS = [(i, META[i - 1]["title"], read(f"unit-{i:02}")[1]) for i in range(1, N + 1)]
EXPLORE = {r[0].split()[0]: r for r in table_rows("explorations")}
QUESTIONS = table_rows("questions")

def quiz(number):
    items = "".join(f"<details><summary>{q}</summary><p>{a}</p></details>"
                    for n, q, a in QUESTIONS if n == str(number))
    return f'<section class="quiz"><h2>בדקו את עצמכם</h2>{items}</section>'

COLORS = [(c,) for c in ("#06736d", "#2b45e8", "#7a2fd0", "#b0189a", "#c4164d", "#0b6fa4", "#1f7a2e", "#a3206a", "#4a3fb5", "#00707f", "#6a22d6")]
MEDIA = json.loads((ROOT / "content" / "media.json").read_text(encoding="utf-8"))
PRACTICE = json.loads((ROOT / "content" / "practice.json").read_text(encoding="utf-8"))

def paint(i):
    return f"--c:{COLORS[(i - 1) % len(COLORS)][0]}"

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
        assert len(questions) == (50 if int(number) <= 10 else 2 * sum(len(g.splitlines()) for g in body.strip().split("\n\n"))), (number, len(questions))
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

def challenge():
    """content/challenge.txt: '## unit-lesson', '> plain words', then question|right|wrong|wrong|wrong|why."""
    intro, hard, key = {}, {}, None
    for line in (ROOT / "content" / "challenge.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            key = tuple(int(x) for x in line[3:].split("-"))
        elif line.startswith("> "):
            intro[key] = line[2:]
        elif line.strip():
            row = line.split("|")
            assert len(row) == 6 and len(set(row[1:5])) == 4, line
            hard.setdefault(key, []).append(row)
    assert len(intro) == len(hard) == len(LESSON_KEYS) and all(len(v) == 4 for v in hard.values())
    return intro, hard

INTRO, HARD = challenge()

def practice(i):
    return (f'<section class="practice" id="practice"><h2>מתרגלים</h2>'
            f'<div class="game" data-quiz="c-{i}" data-size="12"><h3>אתגר היחידה: 12 שאלות</h3></div>'
            f'<div class="game" data-match="{i}"><h3>משחק התאמה</h3></div>'
            f'<div class="game" data-cards="{i}"><h3>כרטיסיות</h3></div></section>')

URL = "https://aviay138.github.io/anatomy-in-motion-site/"
ABOUT = f"לומדים אנטומיה מאפס: {len(LESSON_KEYS)} שיעורים, אנטומיה ביוגה, סרטונים, מודלים בתלת מימד ומאות שאלות."

def head(path, title, description):
    up = "../" if "/" in path else ""
    full = html.escape(f"{title} | {SITE}")
    description = html.escape(description)
    address = URL + ("" if path == "index.html" else path)
    return f"""<meta name="description" content="{description}">
<meta property="og:type" content="website">
<meta property="og:locale" content="he_IL">
<meta property="og:site_name" content="{SITE}">
<meta property="og:title" content="{full}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{address}">
<meta property="og:image" content="{URL}assets/share.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="manifest" href="{up}manifest.webmanifest">
<meta name="theme-color" content="#efeee9">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="אנטומיה בתנועה">
<link rel="icon" href="{up}assets/icon-192.png">
<link rel="apple-touch-icon" href="{up}assets/apple-touch-icon.png">
<script>if ("serviceWorker" in navigator) navigator.serviceWorker.register("{up}sw.js").catch(() => {{}});</script>"""

ICONS = {
    "index.html": ("בית", "M3 11l9-7 9 7M5 10v10h14V10"),
    "learn.html": ("צעדים", "M4 20h4v-4h4v-4h4V8h4V4"),
    "glossary.html": ("מילון", "M4 5a2 2 0 0 1 2-2h13v15H6a2 2 0 0 0-2 2zM4 20a1.5 1.5 0 0 0 1.5 1H19v-3M9 8h6"),
    "practice.html": ("שאלות", "M9 11l3 3 8-8M20 12v7a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1h10"),
    "yoga.html": ("יוגה", "M12 3a2 2 0 1 0 .01 0M12 9v6M4 9l8 3 8-3M5 20l7-5 7 5"),
}

def wordmark():
    """Playful letters for the logo; screen readers get the plain name."""
    first = "".join(f'<i style="--k:{k}">{ch}</i>' for k, ch in enumerate("אנטומיה"))
    return f'<span class="w1" aria-hidden="true">{first}</span><span class="w2" aria-hidden="true">בתנועה</span>'

def page(path, title, main, home=False, color=None, scripts=False, description=ABOUT, back=None):
    up = "../" if "/" in path else ""
    tabs = "".join(
        f'<a href="{up}{h}"' + (' aria-current="page"' if h == path else "") +
        f'><svg viewBox="0 0 24 24" aria-hidden="true"><path d="{icon}"/></svg>{label}</a>' for h, (label, icon) in ICONS.items())
    style = f' style="{paint(color)}"' if color else ""
    js = (f'<script src="{up}assets/data.js"></script>\n' if scripts else "") + f'<script src="{up}assets/app.js"></script>\n'
    back_link = f'<a class="back" href="{up}{back[0]}">{back[1]} ‹</a>' if back else ""
    (ROOT / path).write_text(f"""<!doctype html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title} | {SITE}</title>
{head(path, title, description)}
<script>try{{var t=localStorage.getItem("theme");if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script>
<link rel="stylesheet" href="{up}assets/fonts.css">
<link rel="stylesheet" href="{up}assets/style.css">
<link rel="stylesheet" href="{up}assets/grid.css">
</head>
<body{style} class="{"home" if home else "inner"}">
<a class="skip" href="#content">לדלג לתוכן</a>
<header class="top"><a class="brand" href="{up}index.html"><img src="{up}assets/art/logo.webp" alt="" width="42" height="42"><span>אנטומיה <b>בתנועה</b></span></a><div class="tools">{back_link}<button type="button" class="theme">מצב כהה</button></div></header>
<main class="wrap" id="content">
{main}
</main>
<footer><p class="updated">עודכן לאחרונה: {datetime.date.today():%d.%m.%Y}</p><p class="credit">איורי העצמות והשרירים: <a href="https://github.com/Kevin-Mattheus-Moerman/BodyParts3D">BodyParts3D</a>, © Database Center for Life Science, ברישיון <a href="https://creativecommons.org/licenses/by-sa/2.1/jp/deed.en">CC BY-SA 2.1 JP</a>, בצביעה שלנו.</p><a href="{up}start.html">מתחילים כאן</a><a href="{up}explorations.html">חקירות בתנועה</a><a href="{up}what.html">מה זה אנטומיה בתנועה</a><a href="{up}about.html">על האתר והמקורות</a><a href="{up}legal.html">נגישות, פרטיות ותנאים</a></footer>
<nav class="tabs" aria-label="ניווט ראשי">{tabs}</nav>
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

VIDEOS = {v["id"]: v for m in MEDIA for v in m["videos"]}
MODELS = {d["model"]: d["title"] for m in MEDIA for d in m["models"]}
MODELS.setdefault("zone-hip", "ירך")

def sections(i):
    """The unit's flowing summary, split by its ### headings."""
    parts = re.split(r"^### ", read(f"unit-{i:02}")[1], flags=re.M)
    out = {"_intro": parts[0].strip()} if parts[0].strip() else {}
    for part in parts[1:]:
        heading, text = part.split("\n", 1)
        out[heading.strip()] = f"### {heading.strip()}\n{text}"
    return out

def lesson(i, n):
    text = (ROOT / "content" / "lessons" / f"{i:02}-{n}.md").read_text(encoding="utf-8")
    head, body = text.split("\n---\n", 1)
    title, *fields = head.splitlines()
    meta = {k.strip(): v.strip() for k, _, v in (f.partition(":") for f in fields)}
    questions = re.findall(r"^\?\?\? (.+?) \| (.+)$", body, flags=re.M)
    body = re.sub(r"^\?\?\? .*$", "", body, flags=re.M)
    split = lambda key, sep: [x.strip() for x in meta.get(key, "").split(sep) if x.strip()]
    return {"title": title.lstrip("# "), "body": body, "questions": questions, "sections": split("sections", ";"),
            "videos": split("videos", ","), "models": split("models", ",")}

LESSONS = {(i, n): lesson(i, n) for i, n in LESSON_KEYS}
for key, extra in json.loads((ROOT / "content" / "videos.json").read_text(encoding="utf-8")).items():
    VIDEOS.update({v["id"]: v for v in extra})
    LESSONS[tuple(int(x) for x in key.split("-"))]["videos"] += [v["id"] for v in extra]
for i in range(1, N + 1):  # every section of the summary must land in exactly one lesson
    used = [h for n in lessons_of(i) for h in LESSONS[i, n]["sections"] if h != "_intro" or "_intro" in sections(i)]
    assert sorted(used) == sorted(sections(i)), (i, used, list(sections(i)))

def stories():
    """content/stories.txt: per lesson an opening puzzle (!), its answer (=) and examples from life (* title | text)."""
    out = {}
    for part in (ROOT / "content" / "stories.txt").read_text(encoding="utf-8").split("== ")[1:]:
        key, *lines = part.strip().splitlines()
        out[key] = {"q": lines[0][2:], "a": lines[1][2:], "life": [line[2:].split(" | ", 1) for line in lines[2:]]}
        assert lines[0].startswith("! ") and lines[1].startswith("= ") and all(len(x) == 2 for x in out[key]["life"]), key
    return out

STORIES = stories()

def hook(key):
    story = STORIES[key]
    return (f'<aside class="hook"><h2>נתחיל מחידה</h2><p>{story["q"]}</p>'
            f'<details><summary>יש לי ניחוש, מה התשובה?</summary><p>{story["a"]}</p></details></aside>')

def with_life(key, text, mark):
    """Spread the examples from life between the sections of a lesson, each after the section before it."""
    parts = re.split(rf"^(?={mark} )", text, flags=re.M)
    first = 0 if parts[0].startswith(mark) else 1
    body, sections_ = parts[:first], parts[first:]
    cards = [f'<aside class="life"><strong>מהחיים: {t}</strong><p>{x}</p></aside>' for t, x in STORIES[key]["life"]]
    for k, section in enumerate(sections_):
        lo, hi = k * len(cards) // len(sections_), (k + 1) * len(cards) // len(sections_)
        body.append(section.rstrip() + "\n\n" + "".join(c + "\n\n" for c in cards[lo:hi]))
    return "".join(body)

def term_list():
    """content/terms.txt: picture | name | simple words | the words in a lesson that mean it."""
    out = []
    for row in (ROOT / "content" / "terms.txt").read_text(encoding="utf-8").splitlines():
        picture, name, simple, words = row.split(" | ")
        assert (ROOT / "assets" / "point" / picture).exists(), picture
        out.append((picture, name, simple, re.compile(rf"(?<![א-ת])(?:[ובלמשכד]?ה?|וש|ומה|וכש|כשה)(?:{words})(?![א-ת])")))
    return out

TERMS = term_list()

def sizes(path):
    """width and height of a webp, read from its header."""
    b = path.read_bytes()[:30]
    if b[12:16] == b"VP8X":
        w, h = (int.from_bytes(b[i:i + 3], "little") + 1 for i in (24, 27))
    elif b[12:16] == b"VP8L":
        bits = int.from_bytes(b[21:25], "little")
        w, h = (bits & 0x3FFF) + 1, (bits >> 14 & 0x3FFF) + 1
    else:
        w, h = (int.from_bytes(b[i:i + 2], "little") & 0x3FFF for i in (26, 28))
    return w, h

def figure_of(picture, name, simple, up=""):
    w, h = sizes(ROOT / "assets" / "point" / picture)
    return (f'<figure class="point"><img src="{up}assets/point/{picture}" alt="{html.escape(name)}: תמונת תלת מימד שמראה איפה זה" width="{w}" height="{h}" loading="lazy">'
            f'<figcaption><strong>{name}</strong>{simple}</figcaption></figure>')

def pointing(markup, seen, up=""):
    """After each paragraph, show the words it mentions for the first time: a picture that says 'this is it'."""
    def add(match):
        words = re.sub(r"<[^>]+>", "", match.group(0))
        found = []
        for picture, name, simple, pattern in TERMS:
            hit = pattern.search(words)
            if hit and picture not in seen:
                found.append((hit.start(), picture, name, simple))
        shown = sorted(found)[:3]
        seen.update(f[1] for f in shown)
        return match.group(0) + "".join(figure_of(*f[1:], up) for f in shown)
    parts = re.split(r"(<aside\b.*?</aside>)", markup, flags=re.S)
    return "".join(part if part.startswith("<aside") else re.sub(r"<(p|ul|ol|table)\b[^>]*>.*?</\1>", add, part, flags=re.S)
                   for part in parts)

INTROS = {part.split("\n", 1)[0]: part.strip().split("\n")[1:]
          for part in (ROOT / "content" / "intros.txt").read_text(encoding="utf-8").split("== ")[1:]}

def intro(key, title="לפני שמתחילים", headings=()):
    """A calm opening before the subject: what it is, why it matters, and what comes."""
    stops = "".join(f"<li>{h}</li>" for h in headings)
    return (f'<section class="intro"><h2>{title}</h2>' + "".join(f"<p>{p}</p>" for p in INTROS[key])
            + (f"<p><strong>מה יהיה כאן:</strong></p><ol>{stops}</ol>" if stops else "") + "</section>")

NEWSEC = set((ROOT / "content" / "new-sections.txt").read_text(encoding="utf-8").split("\n")) - {""}
FRAMES = {}
for block in (ROOT / "content" / "frames.txt").read_text(encoding="utf-8").split("== ")[1:]:
    key, *lines = block.strip().splitlines()
    FRAMES[tuple(int(x) for x in key.split("-"))] = ([l[2:] for l in lines if l.startswith("> ")], [l[2:] for l in lines if l.startswith("- ")])

def goals(i, n):
    return "<aside class=\"goals\"><h2>בסוף השיעור תדעו</h2><ul>" + "".join(f"<li>{g}</li>" for g in FRAMES[i, n][0]) + "</ul></aside>"

def recap(i, n, text):
    terms = []
    for t in re.findall(r"\*\*([^*]{2,30})\*\*", text):
        t = t.strip(" :.,")
        if t and t not in terms and not t.startswith("נסו") and not t.startswith("התנסות"):
            terms.append(t)
    words = ("<p><strong>מילים חדשות:</strong> " + " · ".join(terms[:8]) + "</p>") if terms else ""
    return ("<section class=\"recap\"><h2>לסיכום</h2><ul>" + "".join(f"<li>{r}</li>" for r in FRAMES[i, n][1]) + "</ul>" + words + "</section>")

def headings_of(text, mark):
    return re.findall(rf"^{mark} (.+)$", text, flags=re.M)

LESSON_VIDEO_ANCHORS = {"jdjKw29Mn_8", "l5VgOdgptRg", "IjiKUmfaZr4", "8NUxvJS-_0k", "rLsimrBoYXc", "hrISPUpa3sc"}


def video_anchor(video_id):
    if video_id in LESSON_VIDEO_ANCHORS:
        return f' id="ted-{video_id}" style="scroll-margin-top:72px"'
    return ""


def lesson_media(data, text):
    players = "".join(
        f'<figure{video_anchor(v)}><iframe src="https://www.youtube-nocookie.com/embed/{v}" title="{html.escape(VIDEOS[v]["title"])}" loading="lazy" '
        f'allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe><figcaption><strong>{VIDEOS[v]["title"]}</strong> · {VIDEOS[v]["credit"]} · '
        f'<a target="_blank" rel="noopener" href="https://www.youtube.com/watch?v={v}">לצפייה ביוטיוב</a></figcaption></figure>'
        for v in data["videos"] if v not in text)
    models = "".join(
        f'<div class="model"><button type="button" class="load3d" data-model="{m}">{MODELS[m]}<small>להצגת המודל בתלת מימד</small></button>'
        f'<a target="_blank" rel="noopener" href="https://caskanatomy.info/open3dviewer/?model={m}">לפתיחה בחלון מלא</a></div>'
        for m in data["models"])
    out = f'<h2>צופים</h2><div class="videos">{players}</div>' if players else ""
    if models:
        out += f'<h2>מסובבים בתלת מימד</h2><div class="models">{models}</div><p class="note">המודלים: Open 3D Model, ברישיון CC BY-SA.</p>'
    return f'<section class="media" id="media">{out}</section>' if out else ""

MOVES = {
    "elbow": ("כיפוף ויישור המרפק", "מלפנים: הדו-ראשי ומתחתיו הזרועי. מאחור: התלת-ראשי.", ("5-2", "6-2", "9-3")),
    "shoulder": ("הרמת היד הצידה", "מבט מהגב: הדלתא מעל הכתף, ומתחתיה העל-קוצי. שימו לב שגם השכמה מסתובבת.", ("5-3", "9-2")),
    "hip": ("הרמת הרגל קדימה", "מלפנים: כופפי הירך (כסל ומותן). מאחור: העכוז הגדול.", ("3-2", "7-1", "10-3")),
    "knee": ("כיפוף ויישור הברך", "מלפנים: הארבע-ראשי. מאחור: שרירי הירך האחוריים (ההמסטרינג).", ("3-3", "7-2")),
    "ankle": ("הפניית כף הרגל למטה", "מאחור: התאומים והסוליה, דרך גיד אכילס. מלפנים: השוקתי הקדמי.", ("2-3", "7-3", "10-1")),
}
SCAN = ("צורות העצמות והשרירים מסריקה של גוף (BodyParts3D). את שינוי הצורה בתנועה חישבנו בעצמנו, בפישוט: "
        "זו הדמיה להמחשה, לא צילום של גוף חי.")
BICEPS_3D = ('<figure><iframe src="https://sketchfab.com/models/1f23b4ee5a1f4703b15a939412837638/embed" title="מודל תלת מימד נע: דו-ראשי ותלת-ראשי" '
             'loading="lazy" allow="autoplay; fullscreen; xr-spatial-tracking" allowfullscreen></iframe><figcaption>מודל נע שאפשר לסובב: דו-ראשי ותלת-ראשי. '
             '<a target="_blank" rel="noopener" href="https://sketchfab.com/3d-models/biceps-and-triceps-1f23b4ee5a1f4703b15a939412837638">Chris Hammang</a>, CC BY-SA, על בסיס BodyParts3D</figcaption></figure>')

def moving(name, up=""):
    title, words, _ = MOVES[name]
    return (f'<figure class="point move"><img src="{up}assets/point/move-{name}.webp" alt="{title}: אנימציה של העצמות והשרירים" width="460" height="520" loading="lazy">'
            f'<figcaption><strong>{title}</strong>{words}<br><b class="short">ורוד: השריר מתקצר</b>, <b class="long">כחול: מתארך</b></figcaption></figure>')

def what_moves(key, up=""):
    names = [n for n, (_, _, where) in MOVES.items() if key in where]
    if not names:
        return ""
    return ('<h2>רואים מה באמת זז</h2>' + "".join(moving(n, up) for n in names) + (BICEPS_3D if "elbow" in names else "")
            + f'<p class="note">{SCAN}</p>')

def plain_words(text):
    return re.sub(r"\]\([^)]*\)|[#*|\[]", " ", text).split()

LESSON_EXPLAINER_VIDEOS = {
    (9, 3): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-09-3-2026-12-16/anatomy-lesson-09-3-he.mp4',
    (9, 2): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-09-2-2026-12-16/anatomy-lesson-09-2-he.mp4',
    (9, 1): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-09-1-2026-12-15/anatomy-lesson-09-1-he.mp4',
    (8, 3): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-08-3-2026-12-15/anatomy-lesson-08-3-he.mp4',
    (7, 3): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-07-3-2026-12-15/anatomy-lesson-07-3-he.mp4',
    (7, 1): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-07-1-2026-12-15/anatomy-lesson-07-1-he.mp4',
    (6, 3): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-06-3-2026-12-15/anatomy-lesson-06-3-he.mp4',
    (6, 2): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-06-2-2026-12-15/anatomy-lesson-06-2-he.mp4',
    (6, 1): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-06-1-2026-12-14/anatomy-lesson-06-1-he.mp4',
    (3, 1): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-03-1-2026-12-14/anatomy-lesson-03-1-he.mp4',
    (2, 2): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-02-2-2026-12-14/anatomy-lesson-02-2-he.mp4',
    (2, 3): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-02-3-2026-12-14/anatomy-lesson-02-3-he.mp4',
    (5, 2): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-05-2-2026-12-13/anatomy-lesson-05-2-he.mp4',
    (4, 3): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-04-3-2026-12-13/anatomy-lesson-04-3-he.mp4',
    (5, 3): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-05-3-2026-12-13/anatomy-lesson-05-3-he.mp4',
    (5, 1): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-05-1-2026-12-13/anatomy-lesson-05-1-he.mp4',
    (8, 2): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-08-2-2026-12-13/anatomy-lesson-08-2-he.mp4',
    (3, 3): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-03-3-2026-12-13/anatomy-lesson-03-3-he.mp4',
    (3, 2): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-03-2-2026-12-13/anatomy-lesson-03-2-he.mp4',
    (4, 1): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-unit4-2026-12-13/anatomy-lesson-04-1-he.mp4',
    (4, 2): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-unit4-2026-12-13/anatomy-lesson-04-2-he.mp4',
    (2, 1): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-2026-12-13/anatomy-lesson-02-1-he.mp4',
    (7, 2): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/video-lesson-7-2-he/anatomy-lesson-07-2-he.mp4',
    (8, 1): 'https://github.com/aviay138/anatomy-in-motion-site/releases/download/video-lesson-8-1-he/anatomy-lesson-08-1-landscape-he.mp4',
    (1, 1): "https://github.com/aviay138/anatomy-in-motion-site/releases/download/lesson-media-batch-2026-12-12-evening/anatomy-lesson-01-1-he.mp4",
    (1, 3): "https://github.com/aviay138/anatomy-in-motion-site/releases/download/lesson-media-batch-2026-12-12-evening/anatomy-lesson-01-3-he.mp4",
    (1, 2): "https://github.com/aviay138/anatomy-in-motion-site/releases/download/media-lesson-1-2-he/anatomy-lesson-01-2-he.mp4",
}


LESSON_AUDIO_OVERVIEWS = {
    (10, 3): ('https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-10-3-2026-12-17/anatomy-lesson-10-3-he.mp3', '<strong>דיוק לפני ההאזנה:</strong> זו סקירה ערוכה. כשמחזיקים אותה קופסה רחוק יותר, משקלה לא משתנה, אבל המרחק האופקי לנקודת הייחוס גדל, ולכן גם המומנט החיצוני מכוח הכבידה. זה לא מדד ישיר לעומס על חוליה או שריר. בעמידה נייחת אפשר להיעזר בהיטל מרכז המסה ביחס לבסיס התמיכה; בתנועה גם המהירות משנה. אין להסיק כאב או פציעה מתנוחה אחת, ואין תנוחת הרמה אחת שמתאימה לכולם. <a href="https://www.cdc.gov/niosh/ergonomics/about/RNLE.html">הרמה ומרחק המטען</a> · <a href="https://research.rug.nl/en/publications/the-condition-for-dynamic-stability/">שיווי משקל בתנועה</a> · <a href="https://www.jospt.org/doi/10.2519/jospt.2020.9218">כיפוף מותני וכאב גב</a>.'),
    (10, 2): ('https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-10-2-2026-12-16/anatomy-lesson-10-2-he.mp3', '<strong>דיוק לפני ההאזנה:</strong> זו סקירה ערוכה. בריצה טיפוסית יש מעוף, אבל קיימת גם ריצה ללא מעוף. שיא הכוח האנכי מהקרקע אינו בהכרח כוח הפגיעה ברגע המגע, והוא משתנה לפי תנאי הריצה. הגיד יכול להחזיר בדחיפה רק חלק מהאנרגיה שאגר, וצליל הנחיתה לבדו אינו מדד לעומס ואינו אומר אם הנחיתה בטוחה. <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC8323463/">ריצה ללא מעוף</a> · <a href="https://journals.biologists.com/jeb/article/220/2/247/18645/A-general-relationship-links-gait-mechanics-and">כוחות מהקרקע בריצה</a> · <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC2290252/">עבודת השריר והגיד</a> · <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC8675315/">צליל הנחיתה בריצה</a>.'),
    (10, 1): ('https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-10-1-2026-12-16/anatomy-lesson-10-1-he.mp3', '<strong>דיוק לפני ההאזנה:</strong> הסקירה מתקנת את הדימוי בטקסט השיעור שקשת כף הרגל ״ננעלת״ בהרמת העקב: הקשת מתקשחת באופן דינמי, בעיקר בעזרת הפעלה שרירית, ואינה ננעלת מכנית. גם סיבוב האגן ובית החזה בכיוונים מנוגדים אינו כלל קבוע, והוא משתנה עם מהירות ההליכה. כ-60% עמידה הוא קירוב להליכה נינוחה במישור, לא זמן קבוע. <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC7423437/">קשיחות כף הרגל בדחיפה</a> · <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC6355803/">תיאום בית החזה והאגן לפי מהירות</a> · <a href="https://now.aapmr.org/biomechanics-normal-gait/">ביומכניקה של מחזור ההליכה</a> <br><strong>עוד הבהרה:</strong> תחושת מנח ותנועה נשענת על קולטנים בשרירים, בעור ובמפרקים. האמירה על ״מיליוני קולטנים בכל מפרק״ אינה נתון מבוסס, והתגובה לשינוי במשטח אינה מיידית: בניסוי הליכה, למשל, רפלקס מתיחה נמדד אחרי עשרות אלפיות שנייה. גם שינוי בתנועת הידיים לא בהכרח מעלה את עלות ההליכה: בניסוי, הנפה מוגזמת מאוד העלתה את העלות, אך להגדלה קלה לא היה הבדל מובהק לעומת הנפה רגילה. <a href="https://journals.physiology.org/doi/full/10.1152/physrev.00048.2011">תחושת מנח ותנועה</a> · <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC2727044/">תזמון רפלקס בהליכה</a> · <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC6602321/">הנפת זרועות ועלות אנרגטית</a>.'),
    (9, 1): ('https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-09-1-2026-12-15/anatomy-lesson-09-1-he.mp3', 'מקורות: <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC2857390/">שרירי השכמה בהרמת היד</a> · <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC6849091/">המשנן הקדמי</a> · <a href="https://tuftsmedicine.pressbooks.pub/rwillson/chapter/scapular-region-and-arm/">האנטומיה של השכמה והזרוע</a>'),
    (8, 3): ('https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-08-3-2026-12-15/anatomy-lesson-08-3-he.mp3', 'מקורות: <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC2716159/">מבנה המולטיפידוס</a> · <a href="https://pubmed.ncbi.nlm.nih.gov/16226632/">הרפיה בכיפוף</a> · <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC3512278/">הפאשיה המותנית</a> · <a href="https://pubmed.ncbi.nlm.nih.gov/19154838/">תרגילי ייצוב</a>'),
    (6, 2): ('https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-06-2-2026-12-15/anatomy-lesson-06-2-he.mp3', '<strong>דיוק לפני ההאזנה:</strong> דוגמת הטלפון בסוף היא להמחשה בלבד. גם המשקל וגם אורך זרוע המומנט קובעים את הכוח הדרוש מהשריר. אין מספר מבוסס לכוח שמפעילים שרירי הייצוב ואין זמן תגובה ידוע להם. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/10-4-nervous-system-control-of-muscle-tension">ויסות מתח שריר</a> · <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/11-1-interactions-of-skeletal-muscles-their-fascicle-arrangement-and-their-lever-systems">מנופים ושרירי שלד</a>'),
    (5, 3): ('https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-05-3-2026-12-13/anatomy-lesson-05-3-he.mp3', '<strong>דיוק לפני ההאזנה:</strong> השכמה יכולה להתחיל לנוע כבר בתחילת ההרמה. היחס 2:1 הוא קירוב, לא כלל. היחסים 2.3 ו־2.7 והסיבוב סביב 125 מעלות הם ממוצעים בפרוטוקול מחקר אחד, לא ספים או הוכחה לאסטרטגיה עצבית מסוימת. מפרקי הבריח והרצועות תורמים ליציבות לצד השרירים. שינוי בתנועת הגב בזמן הרמת היד אינו אבחנה. <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC2841046/">מחקר תנועת השכמה</a>'),
    (8, 2): ('https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-08-2-2026-12-13/anatomy-lesson-08-2-he.mp3', '<strong>דיוק לפני ההאזנה:</strong> הסיבים בכל שכבה אינם מקבילים בכל האזור; דימויי הדיקט והחגורה הם המחשות. מראה הקוביות תלוי במבנה המפגשים הגידיים, בעובי השריר ובשומן שמתחת לעור, ולא רק בשומן. בייצוב הגו ובנשיפה מאומצת פועלים יחד כמה שרירים. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/11-4-axial-muscles-of-the-abdominal-wall-and-thorax">שרירי דופן הבטן ובית החזה</a>'),
    (5, 2): ('https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-05-2-2026-12-13/1-anatomy-lesson-05-2-he.mp3', '<strong>דיוק לפני ההאזנה:</strong> שקע הכתף רדוד, אבל הכתף אינה חסרת יציבות: הלברום, הקפסולה, הרצועות ושרירי השרוול המסובב פועלים יחד. פגיעה במפרק בין הבריח לאקרומיון אינה פריקה של מפרק הכתף. סיבוב כף היד כלפי מעלה ולמטה מגיע משני המפרקים בין הרדיוס לאולנה, לא משורש כף היד. בהדגמה הצמידו את המרפק בעדינות לגוף, בלי להפעיל כוח. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/9-6-anatomy-of-selected-synovial-joints">מפרקי הכתף והמרפק</a>'),
    (5, 1): ('https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-05-1-2026-12-13/anatomy-lesson-05-1-he.mp3', '<strong>דיוק לפני ההאזנה:</strong> תנועת האגודל מול שאר האצבעות (אופוזיציה) נובעת בעיקר ממפרק האוכף בבסיס האגודל ומפעולת השרירים, ולא רק מכך שיש באגודל שני גלילים. עצמות האמה מקבילות בתנוחה האנטומית; בסיבוב כף היד כלפי מטה החישור חוצה את הגומד. זווית הנשיאה במרפק היא בקירוב 5 עד 15 מעלות ובדרך כלל גדולה יותר אצל נשים, בקשר למבנה האגן; הסיבה המדויקת עדיין נחקרת. בתעלה הקרפלית עוברים תשעה גידי כופפים ועצב התווך; תסמונת התעלה נובעת מלחץ על העצב, ואובחנת על ידי איש מקצוע. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/8-2-bones-of-the-upper-limb">עצמות הגפה העליונה</a> · <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/8-1-the-pectoral-girdle">חגורת הכתף</a>'),
    (4, 3): ('https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-04-3-2026-12-13/anatomy-lesson-04-3-he.mp3', '<strong>דיוק לפני ההאזנה:</strong> האוויר זורם פנימה בגלל הפרש לחצים שנוצר מפעולת שרירי השאיפה. הלחץ בחלל הפלאורה נמוך בדרך כלל ביחס ללחץ בריאות בנשימה שקטה; זה אינו ואקום. נפח שארי וחומר פעיל שטח מסייעים לשמור על הנאדיות פתוחות. 500 מ״ל הוא נפח נשימה שקטה משוער במבוגר, ו-60 ממ״כ מתייחס ללחץ החלקי של החמצן בדם, לא לרוויה או לסף אחיד. דום נשימה מרכזי יכול לנבוע מכמה מנגנונים; הוא אינו פשוט חוסר תגובה לעלייה בפחמן דו־חמצני. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/22-3-the-process-of-breathing">מנגנון הנשימה</a> · <a href="https://www.mayoclinic.org/diseases-conditions/central-sleep-apnea/symptoms-causes/syc-20352109">דום נשימה מרכזי</a>'),
    (3, 3): (
        'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-03-3-2026-12-13/anatomy-lesson-03-3-he.mp3',
        '<strong>דיוק לפני ההאזנה:</strong> לקרעים באזור ההיקפי של המיניסקוס (האזור האדום) יש אספקת דם ויכולת החלמה מסוימת, בניגוד לקרעים עמוקים באזור הלבן. הפיקה משפרת את המנוף של שריר ארבעת הראשי בקירוב, וטווחי התנועה משתנים בין אנשים. <a href="https://www.orthoinfo.org/bodypart/kneelower-leg/meniscus-repair/">אזורי הדם במיניסקוס</a> · <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/9-6-anatomy-of-selected-synovial-joints">מפרק הברך</a>',
    ),
    (3, 2): (
        'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-lesson-03-2-2026-12-13/anatomy-lesson-03-2-he.mp3',
        '<strong>דיוק לפני ההאזנה:</strong> כפיפת הירך האופיינית היא בערך 120 מעלות, אך הטווח משתנה בין אנשים ובין תנוחת הברך. עמידה זקופה נשענת חלקית על הרצועות הפסיביות, אך גם על פעילות שרירית קלה. כפיפה עם גב עגול מעלה את העומס על הגב, אך אינה גורמת בהכרח לפריצת דיסק, שמתפתחת לרוב בהדרגה. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/9-6-anatomy-of-selected-synovial-joints">מפרק הירך</a> · <a href="https://www.mayoclinic.org/diseases-conditions/herniated-disk/symptoms-causes/syc-20354095">פריצת דיסק</a>',
    ),
    (4, 1): ('https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-unit4-2026-12-13/anatomy-lesson-04-1-he.mp3', '<strong>דיוק לפני ההאזנה:</strong> הקימורים, הדיסקים, המפרקים והרקמות סביבם פועלים יחד בהעברת עומסים. דימויי הקפיץ והמיסב נועדו להמחשה. 33 הוא מספר מקובל הכולל את חוליות העצה ועצם הזנב, שמספרן עשוי להשתנות. אין דיסק בין C1 ל-C2, ומפרקי הפאסט מגבילים סיבוב במותן בלי למנוע אותו לחלוטין. תעלת השדרה מגינה על חוט השדרה אך אינה אטומה. הדוגמה על ניקור מותני אינה הוראה לביצוע: זה הליך קליני, וקו האגן הוא נקודת ציון משוערת. תסמינים ברגל לבדם אינם אבחנה. <a href="https://www.merckmanuals.com/professional/neurologic-disorders/how-to-do-lumbar-puncture/how-to-do-lumbar-puncture">ניקור מותני</a> · <a href="https://www.mayoclinic.org/diseases-conditions/herniated-disk/symptoms-causes/syc-20354095">פריצת דיסק</a> · <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/7-3-the-vertebral-column">מבנה עמוד השדרה</a> · <a href="https://www.kenhub.com/en/library/anatomy/intervertebral-joints">המפרקים בין החוליות</a>'),
    (4, 2): ('https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-unit4-2026-12-13/anatomy-lesson-04-2-he.mp3', '<strong>דיוק לפני ההאזנה:</strong> גובה הגוף עשוי להשתנות במהלך היום, אך אין שינוי אחיד של סנטימטר לכל אדם. מפרקי הפאסט מגבילים סיבוב במותן אך אינם מונעים אותו לגמרי. חומרי הזנה מגיעים לדיסק בעיקר בפעפוע, לא רק דרך שינויי עומס. ישיבה כפופה אינה גורמת בהכרח לפריצת דיסק, ותחושת עקצוץ אינה אבחנה. פחות ישיבה ויותר תנועה הם המלצות כלליות, לא טיפול או הוכחה שהישיבה מכבה את שריפת השומן או מפחיתה את החמצן למוח. <a href="https://ncbi.nlm.nih.gov/pmc/articles/PMC6112070/">הזנת הדיסק</a> · <a href="https://www.mayoclinic.org/diseases-conditions/herniated-disk/symptoms-causes/syc-20354095">פריצת דיסק</a> · <a href="https://www.who.int/news-room/fact-sheets/detail/physical-activity">פעילות וישיבה</a> · <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/7-3-the-vertebral-column">מבנה עמוד השדרה</a> · <a href="https://www.kenhub.com/en/library/anatomy/intervertebral-joints">המפרקים בין החוליות</a>'),
    (2, 3): (
        'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-2026-12-13-morning/anatomy-lesson-02-3-he.mp3',
        '<strong>דיוק לפני ההאזנה:</strong> רוב נקיעות הקרסול הן בהטיה פנימה, אך תיתכן גם נקיעה בהטיה החוצה. ירידה במדרגות היא דוגמה, לא תנאי לנקע. '
        'מפרקי כף הרגל משנים את מידת הגמישות שלהם בהליכה, אך אינם ננעלים לגמרי. שינוי בתנועה אינו כשלעצמו אבחנה של כאב בברך או בעקב. '
        'תרגול שיווי משקל עשוי לסייע כחלק משיקום, אך אינו ״מאפס״ חיישנים ואינו מבטיח שלא יהיה נקע חוזר. '
        '<a href="https://www.ncbi.nlm.nih.gov/books/NBK459212/">מנגנוני נקיעה</a> · <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC8824326/">שיקום והפחתת הסיכון לנקע חוזר</a>',
    ),
    (11, 3): (
        'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-2026-12-13-morning/anatomy-lesson-11-3-he.mp3',
        '<strong>דיוק לפני ההאזנה:</strong> שינוי משתנה אחד בכל פעם עוזר לבודד את השפעתו בניסוי הפתק. זו אינה דרישה ללמידה מוטורית: גם תרגול מגוון יכול לסייע בהעברה, ותועלתו תלויה במשימה ובתנאים. '
        'משוב מדיד הוא כלי שימושי בדוגמה, לא תנאי הכרחי ללמידה. <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC11349744/">גיוון בתרגול והעברה</a>',
    ),
    (2, 2): (
        'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-2026-12-13/anatomy-lesson-02-2-he.mp3',
        '<strong>דיוק לפני ההאזנה:</strong> בהרמת הבוהן החיתולית הכפית נמתחת ומסייעת לקשיחות כף הרגל. היא אינה מתקצרת כרקמה, וכף הרגל אינה ננעלת לחלוטין; גם שרירי כף הרגל תורמים. כף רגל שטוחה וגמישה ללא כאב לא בהכרח דורשת טיפול. כאב בצעדים הראשונים בבוקר אינו מוכיח שרקמת צלקת נקרעת בכל בוקר. תיאור הנעליים אינו המלצה רפואית. <a href="https://www.nature.com/articles/s41598-025-97477-3">מנגנון הכננת</a> · <a href="https://www.orthoinfo.org/diseases--conditions/flexible-flatfoot-in-children">כף רגל שטוחה וגמישה</a> · <a href="https://www.orthoinfo.org/bodypart/foot-ankle/plantar-fasciitis-and-bone-spurs/">כאב בעקב</a>',
    ),
    (4, 4): (
        'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-2026-12-13/anatomy-lesson-04-4-he.mp3',
        '<strong>דיוק לפני ההאזנה:</strong> מסת הראש הבוגר היא כמה קילוגרמים, לא עשרות. העומס על הצוואר אינו זהה למסת הראש. שרירי הסולמות יכולים לסייע בשאיפה; מידת השתתפותם תלויה במנח ובמאמץ הנשימה. סיבוב הראש משלב כמה מפרקים ושרירים; דימוי ההגה נועד להמחשה. <a href="https://pubmed.ncbi.nlm.nih.gov/19428013/">מסת הראש</a> · <a href="https://www.ncbi.nlm.nih.gov/sites/books/NBK557555/">תנועות הצוואר</a>',
    ),
    (11, 1): (
        'https://github.com/aviay138/anatomy-in-motion-site/releases/download/anatomy-media-2026-12-13/anatomy-lesson-11-1-he.mp3',
        '<strong>דיוק לפני ההאזנה:</strong> הדוגמה בפתיחה נועדה להמחשה; בשיעור משתמשים בכוס פלסטיק ריקה, והמשקל שבסקירה אינו נתון פיזיולוגי. גרעיני הבסיס, המוחון וקליפת המוח פועלים ברשת. ״שחרור הבלם״ אינו אומר שהגוף יכול לבצע רק פעולה אחת בכל רגע. גיוס יחידות ותדירות הירי משנים כוח יחד; אין כלל שלפיו גיוס תמיד גס או שתדירות גבוהה לבדה קובעת עייפות. ״אלפי תיקונים בשנייה״ אינו קצב מדוד או קבוע. <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC6503669/">רשת בקרת התנועה</a> · <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC5629984/">גיוס יחידות ותדירות הירי</a>',
    ),
    (11, 2): (
        'https://github.com/aviay138/anatomy-in-motion-site/releases/download/audio-lesson-11-2-he/anatomy-lesson-11-2-he.mp3',
        '<strong>דיוק לפני ההאזנה:</strong> כישורי השריר רגישים בעיקר לאורך השריר ולשינוי באורכו, וקולטני גולג׳י בגידים רגישים למתח מכני. הקולטנים אינם מזהים סכנה בעצמם. '
        'רפלקס מתיחה יכול להתחיל בחוט השדרה בלי החלטה מודעת. עוצמתו יכולה להשתנות לפי המשימה, אך אין כלל שלפיו קרח מגביר אותה למקסימום או שמתיחות יוגה מחלישות אותה תמיד. '
        'הדיון בסוף על ״סימולציה״ הוא דימוי: המוח משלב חיזוי עם קלט חושי, והקלט אינו מופיע רק כשהחיזוי שגוי. '
        '<a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC2754351/">חישת תנוחה ותנועה</a> · <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC2932821/">התאמת רפלקס המתיחה</a>',
    ),
    (6, 3): (
        "https://github.com/aviay138/anatomy-in-motion-site/releases/download/audio-lesson-6-3-he/anatomy-lesson-06-3-he.mp3",
        '<strong>תיקוני דיוק:</strong> שיפור כוח בתחילת אימון יכול לנבוע מהסתגלות עצבית, אבל אין כלל שלפיו שריר אינו גדל בחודש הראשון. '
        'נזק לשריר אינו תנאי לגדילה. שיפור בטווח תנועה עשוי לנבוע גם מעמידות למתיחה וגם משינוי בנוקשות הרקמות. '
        'אחוזים שמוזכרים לגבי אורך השריר אינם כלל לכל תרגיל או מפרק. הסקירה אינה הנחיה להתאמן דרך כאב. '
        '<a href="https://link.springer.com/article/10.1007%2Fs00421-017-3792-9">גדילת שריר</a> · '
        '<a href="https://link.springer.com/article/10.1007/s40279-025-02204-7">מתיחות וטווח תנועה</a>',
    ),
    (8, 1): (
        "https://github.com/aviay138/anatomy-in-motion-site/releases/download/audio-lesson-8-1-he/anatomy-lesson-08-1-he.mp3",
        '<strong>הבהרות לסקירה:</strong> בנשיפה שקטה הסרעפת נרפית והאוויר יוצא בעיקר בזכות הרתע האלסטי. תיאום רצפת האגן משתנה לפי המאמץ והאדם. '
        'דגם הפחית הוא דימוי, ואין להסיק ממנו שעמידה מסוימת בהכרח פוגעת בנשימה או ששריר ירך ״מושך״ את הסרעפת. '
        'התיאור של עצירת נשימה בהרמת משקל אינו המלצה לנסות זאת. '
        '<a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/22-3-the-process-of-breathing">מכניקת הנשימה</a> · '
        '<a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC9222935/">נשימה ורצפת האגן</a>',
    ),
    (7, 1): (
        "https://github.com/aviay138/anatomy-in-motion-site/releases/download/lesson-media-batch-2026-12-12-evening/anatomy-lesson-07-1-he.mp3",
        '<strong>הבהרות לסקירה:</strong> אם שומעים ״180 מעלות״, זה יכול לתאר קו ישר בין הגו לירך, לא טווח של יישור הירך. קרבת הפיריפורמיס לעצב השת אינה אבחנה או הסבר יחיד לכאב. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/11-6-appendicular-muscles-of-the-pelvic-girdle-and-lower-limbs">שרירי האגן</a>',
    ),
    (3, 1): (
        "https://github.com/aviay138/anatomy-in-motion-site/releases/download/lesson-media-batch-2026-12-12-evening/anatomy-lesson-03-1-he.mp3",
        '<strong>הבהרות לסקירה:</strong> האגן אינו ננעל לחלוטין תחת משקל. מפרקי העצה והכסל מאפשרים תנועה מוגבלת ומעבירים עומס, בתמיכת רצועות. צורת האגן משתנה בין אנשים. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/8-3-the-pelvic-girdle-and-pelvis">מבנה האגן</a>',
    ),
    (7, 3): (
        "https://github.com/aviay138/anatomy-in-motion-site/releases/download/audio-lesson-7-3-he/anatomy-lesson-07-3-he.mp3",
        '<strong>תיקוני דיוק:</strong> כשהשוק מתכווצת, משאבת השרירים מסייעת לדם הוורידי לעלות לכיוון הלב, לא לרדת. '
        'כיפוף הברך מקצר את שריר התאומים ויכול להפחית את תרומתו, אבל לא משבית אותו. השוקתי הקדמי מרים את כף הרגל; השוקיתי הארוך מסייע בהטיה החוצה ובכפיפה כלפי מטה. '
        'עמידה ממושכת יכולה לתרום לעילפון, אך אינה הסיבה היחידה. תסמונת מדור חריפה היא מצב חירום רפואי. '
        '<a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC3699225/">משאבת השוק</a> · '
        '<a href="https://www.ncbi.nlm.nih.gov/sites/books/NBK546698/">תנועות הקרסול</a> · '
        '<a href="https://www.orthoinfo.org/bodypart/kneelower-leg/compartment-syndrome/">תסמונת מדור</a>',
    ),
    (7, 2): (
        "https://github.com/aviay138/anatomy-in-motion-site/releases/download/audio-lesson-7-2-he/anatomy-lesson-07-2-he.mp3",
        '<strong>הבהרות לסקירה:</strong> בהליכה, העכוז התיכון והקטן ברגל התומכת הם המרחיקים העיקריים שמונעים צניחה של האגן לצד הרגל שבאוויר. '
        'תפקיד הפיקה הוא להגדיל את זרוע המומנט של הארבע־ראשי; שיעור השינוי משתנה, ואין תוספת עומס קבועה של 30%. '
        'חזרה לספורט לאחר שחזור רצועה צולבת אינה מובטחת ותלויה בשיקום ובהערכה אישית. '
        '<a href="https://www.ncbi.nlm.nih.gov/books/NBK541094/">יציבות האגן</a> · '
        '<a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC9460090/">שיקום לאחר שחזור רצועה צולבת</a>',
    ),
    (2, 1): (
        'https://github.com/aviay138/anatomy-in-motion-site/releases/download/audio-lesson-2-1-he-long/anatomy-lesson-02-1-he.mp3',
        '<strong>דיוק לפני ההאזנה:</strong> השוקה נושאת את רוב העומס; השוקית נושאת חלק קטן ומשתנה ומייצבת את הקרסול. שבע עצמות השורש נמצאות בחלק האחורי ובחלק האמצעי של כף הרגל, לא כולן בעקב. '
        'יש ארבעה מדורי שרירים בשוק: קדמי, צדי, אחורי שטחי ואחורי עמוק. ״נעילה״ בברך ובכף הרגל היא דימוי לעלייה ביציבות ובקשיחות, לא לחוסר תנועה. '
        '<a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/8-4-bones-of-the-lower-limb">עצמות כף הרגל</a> · <a href="https://pubmed.ncbi.nlm.nih.gov/6705357/">העברת עומס בשוקית</a> · <a href="https://www.ncbi.nlm.nih.gov/books/NBK539725/">מדורי השוק</a>',
    ),
    (1, 1): (
        "https://github.com/aviay138/anatomy-in-motion-site/releases/download/audio-lesson-1-1-he/anatomy-lesson-01-1-he.mp3",
        '<strong>הבהרות לסקירה:</strong> מערכת שיווי המשקל נמצאת באוזן הפנימית, לא התיכונה. '
        'בדוגמת האבטיח, את זרוע המומנט מודדים ביחס לציר המפרק, לא למרכז הכובד של הגוף. '
        'לכאבי גב יכולות להיות סיבות שונות. לימוד אנטומיה אינו אבחון או טיפול. '
        'אין צורך לנסות לעמוד על רגל אחת בעיניים עצומות כדי להבין את הדוגמה. '
        '<a href="https://www.nidcd.nih.gov/health/balance-disorders">שיווי משקל</a> · '
        '<a href="https://openstax.org/books/university-physics-volume-1/pages/10-6-torque">זרוע המומנט</a> · '
        '<a href="https://www.nice.org.uk/guidance/ng59/chapter/recommendations/">כאבי גב</a>',
    ),
    (1, 3): (
        "https://github.com/aviay138/anatomy-in-motion-site/releases/download/audio-lesson-1-3-he/anatomy-lesson-01-3-he.mp3",
        '<strong>סקירה משלימה, לא סיכום מלא:</strong> ההקלטה מתמקדת בעצמות ובמפרקים. את ההסברים על גידים, רצועות ופאשיה תמצאו בשיעור הכתוב. '
        '<strong>תיקוני דיוק:</strong> בחלל צפיפות העצם יורדת, בעיקר בעצמות נושאות משקל, ולא כל השלד מתמוסס. '
        'העצם מתחדשת בקצב משתנה, ואין כלל שלפיו כל השלד מוחלף בתוך עשור. קאלוס הוא שלב באיחוי שבר, ולא הוכחה שהעצם חזקה יותר משהייתה. '
        'גם הקופסית, הרצועות ושפת הסחוס מייצבות את הכתף, לצד שרירי השרוול המסובב. '
        '<a href="https://www.nasa.gov/reference/risk-of-spaceflight-induced-bone-changes/">עצם בחלל</a> · '
        '<a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/6-4-bone-formation-and-development">חידוש עצם</a> · '
        '<a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/6-5-fractures-bone-repair">איחוי שברים</a> · '
        '<a href="https://www.orthoinfo.org/diseases--conditions/chronic-shoulder-instability">יציבות הכתף</a>',
    ),
    (1, 2): (
        "https://github.com/aviay138/anatomy-in-motion-site/releases/download/media-lesson-1-2-he/anatomy-lesson-01-2-he.mp3",
        '<strong>תיקונים לסקירה:</strong> בניתוח שמוזכר תועדו כמה כשלים, לא רק בלבול בין ימין לשמאל. '
        'הכיפוף בציר מערכת העצבים נוצר בהתפתחות העוברית, לא בגלל עמידה זקופה. '
        'כפיפה גבית מתרחשת בקרסול: כף הרגל מתקרבת לשוק, ולא רק האצבעות. '
        'בפעולה כמו הליכה יכולים להיות מרכיבים בכמה מישורים, ונקודות החיבור של שריר אינן תמיד קבועות בזמן התנועה. '
        '<a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/9-5-types-of-body-movements">תנועות הגוף</a> · '
        '<a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/13-1-the-embryologic-perspective">התפתחות מערכת העצבים</a> · '
        '<a href="https://www.deseret.com/1995/12/3/19207657/m-d-who-cut-off-wrong-foot-is-fined-suspended/">דיווח על המקרה</a>',
    ),
}


SCRIPTED_AUDIO_LESSONS = {(8, 3), (9, 1)}


def audio_overview(i, n):
    record = LESSON_AUDIO_OVERVIEWS.get((i, n))
    if not record:
        return ""
    url, note = record
    addr = html.escape(url, quote=True)
    intro_text = ("קריינות בעברית לפי תסריט שנבדק מול המקורות." if (i, n) in SCRIPTED_AUDIO_LESSONS
                  else "סקירה בעברית שנוצרה ב-NotebookLM לפי חומרי השיעור.")
    return (f'<section class="media" id="audio-overview" style="scroll-margin-top:72px" aria-labelledby="audio-heading">'
            f'<h2 id="audio-heading">סקירה קולית</h2><p>{intro_text}</p>'
            f'<p class="note" id="audio-corrections">{note}</p>'
            f'<audio controls preload="none" style="display:block;width:min(100%,420px)" '
            f'aria-label="סקירה קולית לשיעור {i}.{n}" aria-describedby="audio-corrections"><source src="{addr}" type="audio/mpeg"></audio>'
            f'<p><a href="{addr}">הורדת הסקירה (MP3)</a></p></section>')


EXPLAINER_DETAILS = {
    (9, 3): ('איך היד עוברת בין אחיזת כוח לאחיזת דיוק? סרטון אנימציה קצר בעברית.', 'דיוק לפני הצפייה: האיורים סכמטיים. באצבעות עצמן אין גופי שריר: את התנועה מפעילים שרירי האמה דרך גידים ארוכים, ובתוך כף היד פועלים שרירים פנימיים קטנים. שתי הקבוצות משתתפות גם באחיזת כוח וגם באחיזת דיוק; ״מעבר הדומיננטיות״ בסרטון הוא פישוט של חלוקת העבודה ביניהן. <a href="https://www.ncbi.nlm.nih.gov/books/NBK546607/">גידי כופפי האצבעות</a> · <a href="https://www.ncbi.nlm.nih.gov/sites/books/NBK537229/">שרירי כף היד</a>'),
    (9, 2): ('איך ארבעת שרירי השרוול המסובב עוזרים לייצב ולהניע את הכתף? סרטון אנימציה קצר בעברית.', 'האיורים והחצים סכמטיים. השרוול עוטף את המפרק מלפנים, מלמעלה ומאחור, אך לא סוגר אותו מכל כיוון. השרירים מצמידים את ראש עצם הזרוע לשקע הרדוד ומסייעים למרכז אותו תוך כדי תנועה, בלי לקבע אותו בנקודה אחת. <a href="https://www.ncbi.nlm.nih.gov/sites/books/NBK441844/">שרירי השרוול המסובב ותפקידיהם</a>'),
    (9, 1): ('איך השכמה מסתובבת כשמרימים יד? סרטון אנימציה קצר בעברית.', 'האיורים והחצים סכמטיים. השכמה מחליקה ומסתובבת על בית החזה, לא באוויר. השרירים שמניעים את השכמה פועלים בתיאום עם מפרק הכתף ושריריו. הדחיפה הנוספת מול הקיר מדגימה הרחקת שכמות, ולא את מלוא הסיבוב שלהן בהרמת יד. <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC2857390/">פעולת שרירי השכמה בהרמת היד</a>'),
    (8, 3): ('איך שרירי הגב מייצבים את עמוד השדרה בלי לקבע אותו? סרטון אנימציה קצר בעברית.', 'האיורים סכמטיים. המולטיפידוס וזוקפי הגב משתפים פעולה בשליטה בעמוד השדרה. בתרגיל ציפור-כלב שואפים לתנועה מבוקרת ולנשימה רציפה, לא לאפס תנועה באגן ובגב. נשימה נוחה היא רמז לתרגול, לא מבחן ליציבות.'),
    (7, 3): ('איך השוק וכף הרגל משתפים פעולה בכל צעד? סרטון אנימציה קצר בעברית.', 'האיורים סכמטיים. הליכה היא פעולה חסכונית; שרירי השוק מספקים את רוב כוח הדחיפה, לא את כולה. קשתות כף הרגל משתטחות מעט בעומס וחוזרות לצורתן כשהעומס יורד, כמו קפיץ; שרירי כף הרגל הקטנים תומכים ומייצבים, אך אינם מונעים שקיעה לחלוטין. דימוי המריונטה מתאר שליטה של שרירי השוק דרך גידים ארוכים. <a href="https://royalsocietypublishing.org/rsif/article/12/102/20141076/35452">מנגנון קשת כף הרגל</a>'),
    (7, 1): ('איך שרירי העכוז מייצבים אותנו בהליכה? סרטון אנימציה קצר בעברית.', 'האיורים סכמטיים. בהליכה רגילה האגן נשמר כמעט אופקי, עם שקיעה קטנה ותקינה בצד הרגל המרחפת; הוא אינו ננעל אופקי לחלוטין. העכוז התיכון והקטן ברגל התומכת הם המייצבים העיקריים. הדחיפה קדימה מגיעה בעיקר משרירי השוק, והעכוז הגדול תורם בעיקר ביישור הירך בתחילת הצעד, בעלייה ובריצה. <a href="https://www.ncbi.nlm.nih.gov/books/NBK555987/">יציבות האגן בעמידה על רגל אחת</a>'),
    (6, 3): ('איך שרירים באמת מתחזקים, ומה מתיחה עושה? סרטון אנימציה קצר בעברית.', 'האיורים סכמטיים. ההתחזקות מונעת ממתח מכני בעומס הדרגתי; הקרעים המיקרוסקופיים הם דגם אחד ואינם ״מסיביים״. הבנייה מודגשת במנוחה, אך אינה מתרחשת אך ורק במנוחה. נעליים סגורות מפחיתות את פעילות שרירי כף הרגל, ואינן בהכרח מנוונות את הקשר העצבי אליהם. מתיחה סטטית מגדילה את הטווח בעיקר בהסתגלות עצבית ובסבילות, לא בהארכה קבועה של הרקמה. <a href="https://www.youtube.com/watch?v=2tM1LFFxeKg">איך שרירים גדלים, TED-Ed</a> · <a href="https://www.youtube.com/watch?v=g1pb2aK2we4">מה מתיחה משנה בשריר, TED-Ed</a>'),
    (6, 2): ('איך שריר מחזיק משקל בלי לזוז? סרטון אנימציה קצר בעברית.', 'האיורים סכמטיים. בהחזקת משקל במקום השרירים פעילים וצורכים אנרגיה, אבל בלי תנועה לא מבוצעת עבודה מכנית על הבקבוק. הכוח הדרוש אינו בהכרח שווה למשקל; הוא תלוי בזווית המפרק ובזרוע המומנט. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/10-4-nervous-system-control-of-muscle-tension">ויסות מתח שריר</a> · <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/11-1-interactions-of-skeletal-muscles-their-fascicle-arrangement-and-their-lever-systems">מנופים ושרירי שלד</a>'),
    (6, 1): ('איך שריר מתכווץ ומווסת מתח? סרטון אנימציה קצר בעברית.', 'האיורים סכמטיים. בסרטון ״סיבים דקים ועבים״ הם חוטי האקטין והמיוזין בתוך הסרקומר, לא תאי השריר השלמים. מערכת העצבים מווסתת את המתח באמצעות גיוס יחידות מוטוריות ושינוי קצב האותות. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/10-4-nervous-system-control-of-muscle-tension">יחידות מוטוריות</a>'),
    (3, 1): ('עצמות האגן: מכאן מתחיל מפרק הירך, סרטון אנימציה קצר בעברית.', 'האיורים סכמטיים. הכסל, השת ועצם החיק נפגשים באזור המכתש ותורמים לשטח שלו. יש שני מפרקי ירך, אחד בכל צד; טבעת האגן כוללת גם את חיבור עצמות החיק מלפנים. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/8-3-the-pelvic-girdle-and-pelvis">מבנה האגן</a>'),
    (2, 2): ('איך קשתות כף הרגל עובדות בעומס, סרטון אנימציה קצר בעברית.', 'האיור סכמטי: החיתולית הכפית נמצאת בסוליית כף הרגל ואינה עולה בשוק. בהרמת הבוהן היא נמתחת ותורמת לקשיחות כף הרגל, אבל כף הרגל אינה ננעלת. גם השרירים ומבנים נוספים תורמים. <a href="https://www.nature.com/articles/s41598-025-97477-3">מנגנון הכננת</a>'),
    (2, 3): ('הקרסול וכף הרגל: חלוקת העבודה שמייצבת אותנו, סרטון אנימציה קצר בעברית.', 'התרשים הוא דגם, לא ציור של העצמות. הכיפוף למעלה ולמטה מתרחש בעיקר במפרק בין השוקה, השוקית והטלוס. הטיית הסוליה מערבת את המפרק שמתחת לטלוס ומפרקים נוספים. נקעים שונים יכולים לפגוע ברצועות שונות. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/8-4-bones-of-the-lower-limb">עצמות השוק וכף הרגל</a> · <a href="https://www.ncbi.nlm.nih.gov/books/NBK459212/">מנגנוני נקיעה</a>'),
    (5, 2): ('איך היד מסתובבת: סוד מפרקי הזרוע, סרטון אנימציה קצר בעברית.', 'האיורים סכמטיים. דימוי הציר מתייחס לכפיפה וליישור במרפק, אבל מכלול המרפק כולל גם את המפרק העליון בין החישור לגומד. סיבוב האמה מתרחש בשני המפרקים בין העצמות, סמוך למרפק וסמוך לשורש כף היד. שורש כף היד עצמו גם מתכופף ומתיישר. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/9-6-anatomy-of-selected-synovial-joints">מפרקי הכתף והמרפק</a> · <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/8-2-bones-of-the-upper-limb">עצמות הגפה העליונה</a>'),
    (4, 3): ('מנגנון הנשימה: איך אוויר באמת נכנס לגוף? סרטון אנימציה קצר בעברית.', 'האיור סכמטי וערכי הלחץ הם להמחשה. בשאיפה שקטה הסרעפת היא השריר העיקרי, והשרירים הבין־צלעיים יכולים לסייע בהרחבת בית החזה. האוויר זורם פנימה כשהלחץ בנאדיות נמוך לרגע מלחץ האוויר בחוץ. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/22-3-the-process-of-breathing">מנגנון הנשימה</a>'),
    (5, 3): ('סוד התנועה: איך באמת מרימים יד, סרטון אנימציה בעברית.', 'האיור סכמטי: 120 מעלות במפרק הכתף ועוד 60 מסיבוב השכמה הם קירוב לימודי להרמה מלאה, לא יעד תנועה או יחס קבוע. השכמה מסתובבת ונעה על בית החזה, והבריח משתתף בתנועה. <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC2841046/">מחקר על תנועת השכמה בהרמת היד</a>'),
    (5, 1): ('הסוד המבני של הכתף וכף היד, סרטון אנימציה קצר בעברית.', 'דיוק לפני הצפייה: האיורים סכמטיים. תנועת האגודל מול שאר האצבעות נובעת בעיקר ממפרק האוכף בבסיסו ומפעולת השרירים, לא רק מכך שיש בו שני גלילים. עצמות האמה מקבילות בתנוחה האנטומית; בסיבוב כף היד כלפי מטה החישור חוצה את הגומד. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/8-2-bones-of-the-upper-limb">עצמות הגפה העליונה</a>'),
    (8, 2): ('הסוד מאחורי ארבע שכבות שרירי הבטן, סרטון אנימציה קצר בעברית.', 'דיוק לפני הצפייה: האיור סכמטי. הישר הבטני נמצא בקדמת הבטן, ושלושת השרירים הרחבים מסודרים בשכבות בעיקר משני צדדיו. בנשיאת שקית, כמה שרירים פועלים יחד כדי להתנגד לנטייה הצידה; הגוף אינו ננעל. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/11-4-axial-muscles-of-the-abdominal-wall-and-thorax">שרירי דופן הבטן</a>'),
    (3, 3): ('סרטון הסבר מונפש בעברית המבוסס על חומרי השיעור.', 'דיוק לפני הצפייה: הפיקה משפרת את המנוף של שריר ארבעת הראשי בקירוב, והרצועות מייצבות את הברך יחד עם השרירים. קרע ברצועה הצולבת אפשרי גם בלי מגע, אך לא כל שינוי כיוון מוביל לקרע. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/9-6-anatomy-of-selected-synovial-joints">מפרק הברך</a>'),
    (3, 2): ('סרטון הסבר מונפש בעברית המבוסס על חומרי השיעור.', 'דיוק לפני הצפייה: הרצועות הספירליות תורמות משמעותית ליציבות הירך בעמידה, אך עמידה ממושכת עדיין דורשת פעילות שרירית קלה. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/9-6-anatomy-of-selected-synovial-joints">מפרק הירך</a>'),
    (4, 1): ('סרטון הסבר מונפש בעברית המבוסס על חומרי השיעור.', 'דיוק לפני הצפייה: 24 הוא המספר המקובל של החוליות הנפרדות, בלי חוליות העצה ועצם הזנב המאוחות. הסיבוב בצוואר מתחלק בין כמה מפרקים. דימוי הקפיץ ממחיש חלוקת עומס, לא ספיגה של כל הזעזוע או קיבוע מוחלט של הראש. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/7-3-the-vertebral-column">מבנה עמוד השדרה</a> · <a href="https://www.kenhub.com/en/library/anatomy/intervertebral-joints">המפרקים בין החוליות</a>'),
    (4, 2): ('סרטון הסבר מונפש בעברית המבוסס על חומרי השיעור.', 'דיוק לפני הצפייה: דיסקים אינם נמצאים בין כל זוג חוליות, למשל אין דיסק בין שתי החוליות הראשונות בצוואר. מפרקי הפאסט מכוונים ומגבילים את התנועה, אך אינם ננעלים לגמרי. אי אפשר לקבוע לפי תחושת עצירה בלבד מה מגביל את התנועה. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/7-3-the-vertebral-column">מבנה עמוד השדרה</a> · <a href="https://www.kenhub.com/en/library/anatomy/intervertebral-joints">המפרקים בין החוליות</a>'),
    (2, 1): ('סרטון אנימציה קצר בעברית על השוקה, השוקית ועצמות כף הרגל, שנוצר ב-NotebookLM.', 'האיורים סכמטיים. שבע עצמות השורש יוצרות את החלק האחורי וחלק מהאמצע של כף הרגל; לא כולן בעקב. הטלוס מעביר עומס הן לעקב והן קדימה דרך המפרקים. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/8-4-bones-of-the-lower-limb">עצמות כף הרגל</a>'),
    (7, 2): ('אדריכלות הירך: מיציבות לכוח. סרטון הסבר בעברית על שרירי הירך, שנוצר ב-NotebookLM.',
             'דיוק לפני הצפייה: בעמידה על רגל אחת, העכוז התיכון והקטן ברגל התומכת הם המרחיקים העיקריים שמונעים מהאגן לצנוח בצד השני. המקרבים מסייעים בתנועת הירך, אבל אינם המייצבים העיקריים בדוגמה הזו. '
             'במשולש הירך, התעלה הפמורלית עם כלי הלימפה נמצאת פנימה מהווריד ואינה חלל ריק לגמרי. הדוגמה על חסם העצב הספני מתייחסת בעיקר לתחושה בצד הפנימי של השוק, הקרסול וכף הרגל, ולא לכל האזור מהברך מטה. '
             '<a href="https://www.ncbi.nlm.nih.gov/books/NBK555987/">יציבות האגן</a> · <a href="https://www.ncbi.nlm.nih.gov/books/NBK541140/">משולש הירך</a> · <a href="https://www.ncbi.nlm.nih.gov/sites/books/NBK536967/">העצב הספני</a>'),
    (8, 1): ('סרטון הסבר בעברית על הסרעפת, רצפת האגן ולחץ תוך־בטני, שנוצר ב-NotebookLM לפי חומרי השיעור.',
             'דיוק אנטומי: הסרעפת נאחזת בזיז החרב של עצם החזה, בשש הצלעות התחתונות ובחוליות המותן, לא ב״צלעות המותן״. הלחץ התוך־בטני משתנה עם הנשימה והמאמץ; הוא אינו קבוע. דימוי הפחית ואיורי הסרטון נועדו להמחשה, ודוגמת דחיפת הרכב אינה המלצה לעצור נשימה. '
             '<a href="https://www.ncbi.nlm.nih.gov/books/NBK538321/">חיבורי הסרעפת</a> · <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC12529849/">נשימה ולחץ תוך־בטני</a>'),
    (1, 1): ('סקירה קצרה בעברית על מרכז כובד, בסיס תמיכה ויציבה.', 'האיורים להמחשה. בסיס התמיכה כולל את שטחי המגע עם הקרקע ואת השטח שביניהם.'),
    (1, 3): ('סקירה קצרה בעברית על עצמות, מפרקים ורקמות חיבור.', 'סחוס מפרקי מפחית חיכוך, ולא מבטל אותו. במפרק סינוביאלי הנוזל המפרקי מסייע בסיכוך. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/9-4-synovial-joints">מבנה המפרק</a>'),
}


# New explainers are portrait by default. Preserve the two existing landscape players.
LANDSCAPE_EXPLAINERS = {(7, 2), (8, 1)}


def explainer_video(i, n):
    url = LESSON_EXPLAINER_VIDEOS.get((i, n))
    if not url:
        return ""
    intro_text, note = EXPLAINER_DETAILS.get((i, n), ('סקירה בעברית על כיוונים, מישורים ותנועות.', ''))
    note_html = f'<p class="note">{note}</p>' if note else ''
    landscape = (i, n) in LANDSCAPE_EXPLAINERS
    heading = "סרטון הסבר" if landscape else "סרטון הסבר קצר"
    dimensions = ('width="1280" height="720" style="display:block;width:100%;height:auto;margin-inline:auto"' if landscape else
                  'width="360" height="640" style="display:block;width:min(100%,360px,34vh);height:auto;margin-inline:auto"')
    return (f'<section class="media" id="explainer-video" style="scroll-margin-top:72px" aria-labelledby="explainer-heading">'
            f'<h2 id="explainer-heading">{heading}</h2><p>{intro_text}</p>{note_html}'
            f'<video controls playsinline preload="metadata" {dimensions} aria-label="סרטון הסבר לשיעור {i}.{n}">'
            f'<source src="{html.escape(url, quote=True)}" type="video/mp4"></video>'
            f'<p><a href="{html.escape(url, quote=True)}">הורדת הסרטון (MP4)</a></p></section>')


for (i, n), data in LESSONS.items():
    parts = sections(i)
    text = "\n\n".join(parts[h] for h in data["sections"] if h in parts) + "\n\n" + data["body"]
    checks = "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in data["questions"])
    last = len(lessons_of(i))
    prev = (f'<a href="lesson-{i:02}-{n-1}.html">→ השיעור הקודם</a>' if n > 1 else
            f'<a href="lesson-{i-1:02}-{len(lessons_of(i-1))}.html">→ השיעור הקודם</a>' if i > 1 else "<span></span>")
    nxt = (f'<a href="lesson-{i:02}-{n+1}.html">השיעור הבא ←</a>' if n < last else
           f'<a href="lesson-{i+1:02}-1.html">השיעור הבא ←</a>' if i < N else '<a href="../practice.html">לתרגול ←</a>')
    steps = "".join(f'<a href="lesson-{i:02}-{k}.html" aria-label="שיעור {k}"' + (' aria-current="step"' if k == n else "") + '></a>' for k in lessons_of(i))
    minutes = max(2, round(len(plain_words(text)) / 130))
    page(f"units/lesson-{i:02}-{n}.html", data["title"],
         f'<div class="progress" aria-hidden="true"></div><header class="banner"><div class="steps">{steps}</div>'
         f'<p class="kicker">שיעור {n} מתוך {last}, כ-{minutes} דקות קריאה</p>'
         f'<h1>{data["title"]}</h1><span class="plate"><img src="../assets/art/{art(i)}" alt="" width="800" height="620"></span></header>'
         f'<div class="reading"><button type="button" class="bigger">אותיות גדולות</button><button type="button" class="speak">להקריא לי</button></div><p class="speaknote" role="status"></p><div class="modes" role="group" aria-label="דרך הלמידה"><button type="button" data-mode="all" aria-pressed="true">קריאה רציפה</button><button type="button" data-mode="steps" aria-pressed="false">צעד אחר צעד</button></div>'
         f'{intro(f"{i}-{n}", headings=headings_of(text, "###"))}<aside class="simple"><h2>בשתי מילים</h2><p>{INTRO[i, n]}</p></aside>{goals(i, n)}{explainer_video(i, n)}{audio_overview(i, n)}'
         f'{hook(f"{i}-{n}")}<div id="read">{pointing(videos(md(with_life(f"{i}-{n}", text, "###"))), set(), "../")}</div>{what_moves(f"{i}-{n}", "../")}{lesson_media(data, text)}{recap(i, n, text)}{KNEE_CHECK if (i, n) == (3, 3) else ""}'
         f'<section class="challenge"><h2>האתגר</h2><div class="game" data-quiz="l-{i}-{n}" data-size="4"><h3>4 שאלות, תשובה אחת נכונה</h3></div>'
         f'<details class="think"><summary>עוד שאלות למחשבה</summary><div class="quiz">{checks}</div></details></section>'
         f'<button type="button" class="donebtn" data-lesson="{i}-{n}" data-unit-lessons="{last}" aria-pressed="false">סיימתי את השיעור</button>'
         f'<p><a href="unit-{i:02}.html#practice">אתגר היחידה, משחק התאמה וכרטיסיות</a></p><nav class="pager">{prev}{nxt}</nav>',
         color=i, scripts=True, description=f"שיעור {n} ביחידה {i}: {META[i-1]['title']}", back=(f"units/unit-{i:02}.html", META[i-1]["title"]))
for i, title, body in UNITS:
    _, idea, move = EXPLORE[str(i)]
    prev = f'<a href="unit-{i-1:02}.html">→ יחידה {i-1}</a>' if i > 1 else "<span></span>"
    nxt = f'<a href="unit-{i+1:02}.html">יחידה {i+1} ←</a>' if i < N else '<a href="../practice.html">למאגר השאלות ←</a>'
    cards_ = "".join(
        f'<a class="lessoncard" data-lesson="{i}-{n}" href="lesson-{i:02}-{n}.html"><span>{n}</span><div>{LESSONS[i, n]["title"]}<small>שיעור {n}</small></div></a>' for n in lessons_of(i))
    more = md((ROOT / "content" / f"more-{i:02}.md").read_text(encoding="utf-8"))
    page(f"units/unit-{i:02}.html", title,
         f'<header class="banner"><p class="kicker">יחידה {i} מתוך {N}</p><h1>{title}</h1>'
         f'<span class="plate"><img src="../assets/art/{art(i)}" alt="{'איור' if i == 11 else 'הדמיה אנטומית'}: {title}" width="800" height="620"></span></header>'
         f'{intro(f"u{i}", "מבוא ליחידה")}<h2>{WORD[len(lessons_of(i))]} שיעורים</h2><p><a class="ana-button primary" href="../learn.html#learn/u{jid(i)}">ללמוד את הנושא צעד אחר צעד</a></p><div class="lessons">{cards_}</div>'
         f'<details class="more" id="more"><summary>דף סיכום וטבלאות של היחידה</summary>{more}</details>'
         f'<section class="explore"><h2>חקירה בתנועה</h2><p><strong>{idea}.</strong> {move}.</p>'
         f'<p class="note">לאט, בטווח קטן ובלי כאב.</p></section>'
         f'{practice(i)}{quiz(i)}<nav class="pager">{prev}{nxt}</nav>',
         color=i, scripts=True, back=("index.html", "כל היחידות"))

for name in ["start", "about", "explorations", "what"]:
    title, body = read(name)
    page(f"{name}.html", title, f"<h1>{title}</h1>{md(body)}")

def yoga_lessons():
    """content/yoga/N.md: the lesson, then after %%% its questions as question|right|wrong|wrong|wrong|why."""
    out = {}
    for n in range(1, 10):
        text, rows = (ROOT / "content" / "yoga" / f"{n}.md").read_text(encoding="utf-8").split("\n%%%\n")
        title, body = text.split("\n", 1)
        questions = [row.split("|") for row in rows.splitlines() if row.strip()]
        assert all(len(q) == 6 and len(set(q[1:5])) == 4 for q in questions), n
        out[n] = {"title": title.lstrip("# "), "body": body, "questions": questions}
    return out

YOGA = yoga_lessons()
YOGA_TITLE = "אנטומיה ביוגה"
YOGA_VIDEOS = {1: [("4uxx7Ag6Op8", "מה האנטומיה שמאחורי יוגה, עם לסלי קמינוף")], 2: [("OE7A6L-wB_A", "הסרעפת, עם לסלי קמינוף")],
               4: [("5s1gEi5wfLg", "מרכז כובד ובסיס תמיכה")], 5: [("g1pb2aK2we4", "מה קורה כשמתמתחים, אנימציה")],
               3: [("4Ejz7IgODlU", "לוחם 2, הדרכה עם אדריאן")], 6: [("auWK-BP9fVU", "כיפופים לאחור: טכניקה ואנטומיה, עם קינו")],
               7: [("FfObD3lv7Pk", "האנטומיה של פיתולים, עם ג'ייסון קרנדל")], 9: [("v-t1Z5-oPtU", "איך לחץ משפיע על הגוף (ולמה מנוחה חשובה), TED-Ed")],
               8: [("dKgod4GwBhI", "האנטומיה של כלב מביט מטה"), ("NWc6tZb8KAo", "שלושה תיקונים לכלב מביט מטה")]}

def yoga_video(n):
    return "".join(
        f'<figure><iframe src="https://www.youtube-nocookie.com/embed/{v}" title="{t}" loading="lazy" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>'
        f'<figcaption>{t} (באנגלית) · <a target="_blank" rel="noopener" href="https://www.youtube.com/watch?v={v}">לצפייה ביוטיוב</a></figcaption></figure>'
        for v, t in YOGA_VIDEOS.get(n, []))

page("movement.html", "שרירים בתנועה",
     '<h1>שרירים בתנועה</h1><p>חמש תנועות, ובכל אחת רואים אילו שרירים מתקצרים ואילו מתארכים.</p>'
     + "".join(moving(n) for n in MOVES) + f'<p class="note">{SCAN}</p><h2>הדמיות תלת מימד של אחרים</h2>' + BICEPS_3D
     + "".join(f'<figure><iframe src="https://www.youtube-nocookie.com/embed/{v}" title="{t}" loading="lazy" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>'
               f'<figcaption>{t} (באנגלית), 3D Anatomy Lyon · <a target="_blank" rel="noopener" href="https://www.youtube.com/watch?v={v}">לצפייה ביוטיוב</a></figcaption></figure>'
               for v, t in (("LKo5hlD6GW8", "השרירים שמרחיקים את הזרוע"), ("fDW5eO593Nw", "השרירים שמרימים את הזרוע קדימה"),
                            ("ZEOmnG4J-FM", "השרירים שמוליכים את הזרוע אחורה"), ("JDOqKxYoy1w", "הדו-ראשי"), ("H8GGmxtTxHw", "השריר הזרועי"),
                            ("-NTtMcI6sKs", "הארבע-ראשי"), ("RdzBiEoOwD4", "מקרבי הירך"), ("MQTQwPfaYGA", "שרירי השוק האחוריים"),
                            ("JF_-1NevGxg", "שרירי הגב"))))

page("pictures.html", "מילון בתמונות",
     f'<h1>מילון בתמונות</h1><p>{len(TERMS)} מילים. בכל אחת תמונת תלת מימד שמראה "זה כאן", והסבר במילים פשוטות.</p>'
     '<input class="search" id="pq" type="search" aria-label="חיפוש מילה" placeholder="איזו מילה לא ברורה?"><p role="status" id="pcount"></p>'
     + "".join(figure_of(p, n, x) for p, n, x, _ in sorted(TERMS, key=lambda t: t[1].removeprefix("ה")))
     + """<script>document.getElementById("pq").addEventListener("input",e=>{const q=e.target.value.trim();let n=0;document.querySelectorAll("figure.point").forEach(f=>{f.hidden=!f.textContent.includes(q);if(!f.hidden)n++});document.getElementById("pcount").textContent=q?(n?"נמצאו "+n+" תמונות":"לא נמצא. נסו מילה אחרת, למשל ברך."):""})</script>""",
     description="כל מונח באנטומיה עם תמונת תלת מימד שמראה איפה הוא בגוף.")

def practice_bank():
    """The questions of the practice page: situation questions (hard) and concept questions (easy), all explained."""
    out = []
    for (i, n), questions in sorted(HARD.items()):
        for k, (question, right, *rest) in enumerate(questions):
            out.append({"id": f"h{i}-{n}-{k}", "l": jid(i), "d": 2, "q": question, "a": [right, *rest[:-1]], "e": rest[-1],
                        "r": {"u": f"units/lesson-{i:02}-{n}.html", "t": LESSONS[i, n]["title"]}})
    sections = re.split(r"^## ", (ROOT / "content" / "facts.txt").read_text(encoding="utf-8"), flags=re.M)[1:]
    for section in sections:
        number, body = section.split("\n", 1)
        facts = [line.split("|") for line in body.splitlines() if "|" in line]
        concept = BANK[number][len(PRACTICE["quiz"][number]):]
        for k, (question, right, *wrong) in enumerate(concept):
            term, meaning = next(f for f in facts if (right == f[0] and f[1] in question) or (right == f[1] and f[0] in question))
            out.append({"id": f"e{number}-{k}", "l": jid(int(number)), "d": 1, "q": question, "a": [right, *wrong], "e": f"{term}: {meaning}",
                        "r": {"u": f"units/unit-{int(number):02}.html", "t": f"יחידה {number}"}})
    for n, data in YOGA.items():
        for k, (question, right, *rest) in enumerate(data["questions"]):
            out.append({"id": f"y{n}-{k}", "l": 11, "d": 2, "q": question, "a": [right, *rest[:-1]], "e": rest[-1],
                        "r": {"u": f"yoga-{n}.html", "t": data["title"]}})
    return out

QUESTIONS = practice_bank()
(ROOT / "assets" / "bank.json").write_text(json.dumps(QUESTIONS, ensure_ascii=False), encoding="utf-8")
SETTINGS = {"key": "anatomy", "title": "מאגר שאלות", "partWord": "יחידה", "partsLabel": "יחידות",
            "intro": f"{len(QUESTIONS)} שאלות אמריקאיות, מושגים ומצבים מהחיים. אחרי כל תשובה מופיע הסבר. אפשר לתרגל, או לעשות מבחן ולקבל ציון בסוף.",
            "parts": {**{str(jid(i)): t for i, t, _ in UNITS}, "11": YOGA_TITLE}, "labels": {"11": "יוגה", "12": "יחידה 11"}, "order": [str(x) for x in [*range(1, 10 + 1), 12, 11]], "bank": "assets/bank.json", "counts": [10, 20, 40, "all"], "defaultCount": 10, "secPerQ": 60}
page("practice.html", "מאגר שאלות",
     f'<div id="quizapp" class="quizapp"></div><script>window.QUIZ={json.dumps(SETTINGS, ensure_ascii=False)};</script><script src="assets/quiz.js"></script>')
(ROOT / "questions.html").write_text('<!doctype html><html lang="he" dir="rtl"><meta charset="utf-8"><title>מאגר שאלות</title>'
    '<meta http-equiv="refresh" content="0; url=practice.html"><a href="practice.html">למאגר השאלות</a></html>\n', encoding="utf-8")

def glossary():
    """One alphabetical page of every term in the question banks and flashcards."""
    terms, unit = {}, None
    rows = []
    for line in (ROOT / "content" / "facts.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            unit = int(line[3:])
        elif "|" in line and unit:
            rows.append((unit, *line.strip().split("|", 1)))
    rows += [(int(k), term, meaning) for k, cards in PRACTICE["cards"].items() for term, meaning in cards]
    for unit, term, meaning in rows:
        entry = terms.setdefault(term, ([], set()))
        if meaning not in entry[0] and not any(meaning in m for m in entry[0]):
            entry[0].append(meaning)
        entry[1].add(unit)
    # "the joint ..." files under the word after "the"
    key = lambda t: t[1:] if t.startswith(("המפרק ", "המלאולוס")) else t
    letters = {}
    for term in sorted(terms, key=key):
        first = key(term)[0]
        letters.setdefault("A-Z" if first.isascii() else first, []).append(term)
    ident = {letter: f"letter-{n}" for n, letter in enumerate(letters)}
    index = "".join(f'<a href="#{ident[x]}">{x}</a>' for x in letters)
    body = "".join(
        f'<section class="letter" id="{ident[x]}"><h2>{x}</h2><dl>' + "".join(
            f'<div class="entry"><dt>{html.escape(t, quote=False)}</dt><dd>{html.escape("; ".join(terms[t][0]), quote=False)} '
            + " ".join(f'<a href="units/unit-{u:02}.html" style="{paint(u)}">יחידה {u}</a>' for u in sorted(terms[t][1]))
            + "</dd></div>" for t in names) + "</dl></section>"
        for x, names in letters.items())
    page("glossary.html", "מילון מונחים",
         f'<h1>מילון מונחים</h1><p><a class="ana-button primary" href="pictures.html">המילון בתמונות: לראות איפה זה</a></p><p>{len(terms)} מושגים עם הסבר קצר. מחפשים, או קופצים לאות.</p>'
         f'<input class="search" id="gq" type="search" aria-label="חיפוש במילון" placeholder="איזה מושג לא ברור?">'
         f'<nav class="letters" aria-label="אותיות">{index}</nav><p role="status" id="gcount"></p>{body}',
         description="מילון מונחים באנטומיה, עם הסברים פשוטים.")

glossary()

def chunks(text):
    """Short notes: cut at ### headings, then every few paragraphs. Tables and lists stay with what is above."""
    out = []
    for part in re.split(r"^(?=#{2,4} )", text, flags=re.M):
        if not part.strip():
            continue
        heading = None
        if part.startswith("#"):
            first, part = part.split("\n", 1)
            heading = first.lstrip("# ").strip()
        notes, current, size = [], [], 0
        for block in re.split(r"\n\s*\n", part.strip()):
            attached = block.lstrip().startswith(("- ", "|", "1. "))
            if current and not attached and size > 280:
                notes.append("\n\n".join(current))
                current, size = [], 0
            current.append(block)
            size += len(block)
        if current:
            notes.append("\n\n".join(current))
        out.append((heading, [videos(md(note)) for note in notes if note.strip()]))
    return out

# Which section of each lesson explains each of its first three questions (position in the lesson's list of headings).
ASKS = {k: [int(x) for x in v] for k, v in (pair.split(":") for pair in """1-1:233 1-2:234 1-3:324 2-1:342 2-2:432 2-3:123 3-1:232 3-2:231 3-3:132
4-1:322 4-2:121 4-3:314 5-1:342 5-2:122 5-3:231 6-1:556 6-2:534 6-3:122 7-1:345 7-2:543 7-3:324 8-1:432 8-2:214 8-3:234 9-1:324 9-2:243 9-3:544
10-1:435 10-2:235 10-3:214
4-4:011 11-1:123 11-2:123 11-3:123""".split())}
YOGA_ASKS = {1: ["יציבות וניידות", "מתח מול דחיסה", "בסיס ושרשרת"], 2: ["הסרעפת", "שרירי עזר", "מערכת העצבים"],
             3: ["לוחם 1", "תנוחת הכיסא", "המשולש"], 4: ["מי מחזיק", None, "העץ"], 5: ["כיפוף בישיבה", "היונה", "צעד נמוך"],
             6: ["גמל", "גשר", "קוברה"], 7: ["פיתולים", "פלאנק", "הסירה"], 8: ["כלב מביט מטה", "צ'טורנגה", "השכמה"],
             9: ["איך בונים", "כאב", "עם קבוצת"]}

def place(steps, first, heading, words, fallback):
    """The slide that explains a question: in the section with that heading, the part that shares most words with it."""
    found = [(i, j, part) for i in range(first, len(steps)) for j, part in enumerate(steps[i]["parts"])
             if (steps[i]["h"] == heading or (heading != "פלאנק" and steps[i]["h"].startswith(heading)))
             and 'class="hook"' not in part and 'class="intro"' not in part and "בשתי מילים:" not in part]
    assert found, (heading, fallback)
    wanted = {w[-4:] for w in re.findall(r"[א-ת]{3,}", words)}
    return max(found, key=lambda f: len(wanted & {w[-4:] for w in re.findall(r"[א-ת]{3,}", re.sub(r"<[^>]+>", " ", f[2]))}))[:2]

def untitled(steps):
    """The slide already has its title, so a part must not repeat it."""
    for step in steps:
        step["parts"] = [part.replace(f"<h2>{step['h']}</h2>", "", 1) for part in step["parts"]]
    return steps

def journey():
    """The data of learn.html: one chapter per unit, built from its three lessons."""
    games = json.loads((ROOT / "content" / "games.json").read_text(encoding="utf-8"))
    chapters, asked, life = [], [], []
    for i, title, _ in UNITS:
        steps = []
        for n in lessons_of(i):
            data, parts = LESSONS[i, n], sections(i)
            text = "\n\n".join(parts[h] for h in data["sections"] if h in parts) + "\n\n" + data["body"]
            first = len(steps)
            seen = set()
            if n == 1:
                steps.append({"h": "ברוכים הבאים ליחידה", "d": "", "parts": [intro(f"u{i}", title)] + (['<p>לפני הכל: <a href="what.html">מה זה בכלל אנטומיה בתנועה, מי הגה את זה ולמה זה עוזר</a></p>'] if i == 1 else [])})
                first = len(steps)
            steps.append({"h": data["title"], "d": "", "parts": [intro(f"{i}-{n}", data["title"]), f"<p><b>בשתי מילים:</b> {INTRO[i, n]}</p>", goals(i, n)]})
            steps.append({"h": "נתחיל מחידה", "d": "", "parts": [hook(f"{i}-{n}")]})
            steps += [{"h": heading or data["title"], "d": "", "parts": notes} for heading, notes in ((h, [pointing(x, seen) for x in xs]) for h, xs in chunks(with_life(f"{i}-{n}", text, "###"))) if notes]
            if what_moves(f"{i}-{n}"):
                steps.append({"h": "רואים מה זז", "d": "", "parts": [what_moves(f"{i}-{n}")]})
            steps.append({"h": "לסיכום", "d": "", "parts": [recap(i, n, text)]})
            watch = "".join(
                f'<figure><iframe src="https://www.youtube-nocookie.com/embed/{v}" title="{html.escape(VIDEOS[v]["title"])}" loading="lazy" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>'
                f'<figcaption>{VIDEOS[v]["title"]} · <a target="_blank" rel="noopener" href="https://www.youtube.com/watch?v={v}">לצפייה ביוטיוב</a></figcaption></figure>'
                for v in data["videos"] if v not in text)
            watch += "".join(f'<p><a target="_blank" rel="noopener" href="https://caskanatomy.info/open3dviewer/?model={m}">לסובב בתלת מימד: {MODELS[m]}</a></p>' for m in data["models"])
            if watch:
                steps.append({"h": "צופים: " + data["title"], "d": "", "parts": [watch]})
            for k, (question, right, *rest) in enumerate(HARD[i, n]):
                item = [question, [right, *rest[:-1]], rest[-1]]
                if k == 3:
                    life.append({"l": jid(i), "s": item[0], "a": item[1], "e": item[2]})
                else:
                    names = [h for h in data["sections"] if h not in NEWSEC] + headings_of(data["body"], "###") + [h for h in data["sections"] if h in NEWSEC]
                    heading = names[ASKS[f"{i}-{n}"][k]]
                    at, part = place(steps, first, data["title"] if heading == "_intro" else heading, question + " " + right, (i, n, k))
                    asked.append({"l": jid(i), "s": at, "p": part, "h": steps[at]["h"], "q": item[0], "a": item[1], "e": item[2]})
        chapters.append({"id": f"u{jid(i)}", "l": jid(i), "t": title, "intro": "", "st": untitled(steps)})
    steps = []
    for n, data in YOGA.items():
        first = len(steps)
        steps.append({"h": data["title"], "d": "", "parts": [intro(f"y-{n}", data["title"])]})
        steps.append({"h": "נתחיל מחידה", "d": "", "parts": [hook(f"y-{n}")]})
        seen = set()
        for heading, notes in chunks(with_life(f"y-{n}", data["body"], "##")):
            notes = [pointing(note, seen) for note in notes]
            notes = [note.replace("<img alt=", '<img class="pose" loading="lazy" alt=') for note in notes]
            if notes:
                steps.append({"h": heading or data["title"], "d": "", "parts": notes})
        if yoga_video(n):
            steps.append({"h": "צופים: " + data["title"], "d": "", "parts": [yoga_video(n)]})
        for k, (question, right, *rest) in enumerate(data["questions"]):
            item = {"l": 11, "a": [right, *rest[:-1]], "e": rest[-1]}
            if k == 3:
                life.append({**item, "s": question})
            else:
                heading = YOGA_ASKS[n][k] or data["title"]
                at, part = place(steps, first, heading, question + " " + right, (n, k))
                asked.append({**item, "s": at, "p": part, "h": steps[at]["h"], "q": question})
    chapters.append({"id": "u11", "l": 11, "t": YOGA_TITLE, "intro": "", "st": untitled(steps)})
    tables = []
    for section in re.split(r"^## ", (ROOT / "content" / "facts.txt").read_text(encoding="utf-8"), flags=re.M)[1:]:
        number, body = section.split("\n", 1)
        tables.append({"t": f"יחידה {number}", "l": jid(int(number)), "h": ["מושג", "הסבר"], "r": [line.split("|") for line in body.splitlines() if "|" in line]})
    cards_ = [{"l": jid(int(u)), "f": term, "b": meaning, "x": ""} for u, pairs in PRACTICE["cards"].items() for term, meaning in pairs]
    data = {"LES": {**{str(jid(i)): t for i, t, _ in UNITS}, "11": YOGA_TITLE}, "GAMES": games["games"], "LIFE": life, "ORDER": games["order"],
            "MX": tables, "CARDS": cards_, "CH": chapters, "QB": asked}
    (ROOT / "assets" / "learn-data.js").write_text("".join(f"const {k}={json.dumps(v, ensure_ascii=False)};\n" for k, v in data.items()), encoding="utf-8")
    (ROOT / "learn.html").write_text(f"""<!doctype html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>צעד אחר צעד | {SITE}</title>
{head("learn.html", "צעד אחר צעד", ABOUT)}
<script>try{{var t=localStorage.getItem("theme");if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script>
<link rel="stylesheet" href="assets/fonts.css">
<link rel="stylesheet" href="assets/learn.css">
<link rel="stylesheet" href="assets/grid.css">
</head>
<body class="app app-learn c-ktiva">
<header class="ahead slim"><div class="ahd"><div class="strip"><a href="index.html">→ {SITE}</a><span></span></div></div></header>
<button type="button" class="themebtn" id="theme">בהיר / כהה</button>
<div class="wrap" id="app"></div>
<div class="bar" id="bar" hidden><div class="in" id="barIn"></div></div>
<script>document.getElementById("theme").onclick=function(){{var r=document.documentElement,dark=r.dataset.theme?r.dataset.theme==="dark":matchMedia("(prefers-color-scheme:dark)").matches,t=dark?"light":"dark";r.dataset.theme=t;try{{localStorage.setItem("theme",t)}}catch(e){{}}}}</script>
<script src="assets/learn-data.js"></script>
<script src="assets/learn.js"></script>
</body>
</html>
""", encoding="utf-8")

journey()

(ROOT / "assets" / "data.js").write_text("window.BANK=" + json.dumps(BANK, ensure_ascii=False) + ";\nwindow.CARDS="
    + json.dumps(PRACTICE["cards"], ensure_ascii=False) + ";\nwindow.YOGA="
    + json.dumps(json.loads((ROOT / "content" / "yoga-quiz.json").read_text(encoding="utf-8")), ensure_ascii=False) + ";\nwindow.HARD="
    + json.dumps({**{f"l-{i}-{n}": v for (i, n), v in HARD.items()},
                  **{f"c-{i}": [q for n in lessons_of(i) for q in HARD[i, n]] for i in range(1, N + 1)}}, ensure_ascii=False) + ";\n", encoding="utf-8")
cards_ = "".join(f'<a class="lessoncard" href="yoga-{n}.html"><span>{n}</span><div>{d["title"]}<small>שיעור {n}</small></div></a>' for n, d in YOGA.items())
page("yoga.html", YOGA_TITLE,
     f'<header class="banner"><p class="kicker">קורס נוסף, 9 שיעורים</p><h1>{YOGA_TITLE}</h1><span class="plate"><img src="assets/art/yoga-tree.webp" alt="" width="800" height="620"></span></header>'
     '<p>שיעורים שמחברים את כל מה שלמדנו אל המזרן. לא צריך ניסיון ביוגה. המטרה היא להבין מה קורה בגוף בכל תנוחה, כדי להתאים את התנוחה לגוף ולא את הגוף לתנוחה.</p>'
     f'<p><a class="ana-button primary" href="learn.html#learn/u11">ללמוד את היוגה צעד אחר צעד</a></p><div class="lessons">{cards_}</div>'
     '<section class="practice" id="practice"><h2>מתרגלים</h2><p><a href="practice.html#p=11&d=0">שאלות יוגה במאגר השאלות</a></p>'
     '<div class="game" data-quiz="yoga" data-size="10"><h3>חידון מושגים: 10 שאלות מתוך 20</h3></div></section>',
     color=11, scripts=True, description="אנטומיה ביוגה: תשעה שיעורים על תנוחות, נשימה ושרירים.")
# Lesson-page explainers are separate from the YouTube videos used in Steps.
YOGA_EXPLAINERS = {
    4: ('https://github.com/aviay138/anatomy-in-motion-site/releases/download/yoga-media-lesson-04-2026-12-15/yoga-lesson-04-he.mp4', 'איך הגוף יודע איפה הוא במרחב כשהעיניים עצומות?', 'התרשים מופשט ולהמחשה בלבד, לא תרגול מודרך. חוש המיקום מסתמך על מידע מהשרירים והגידים, ולא רק מהמפרקים. התנועה במציאות אינה לאורך קו יחיד. <a href="https://www.nccih.nih.gov/health/tips/things-you-should-know-about-yoga">יוגה ובטיחות, NCCIH</a>.'),
    3: ('https://github.com/aviay138/anatomy-in-motion-site/releases/download/yoga-media-lesson-03-2026-12-14/yoga-lesson-03-he.mp4', 'כיווץ איזומטרי: למה השרירים עובדים גם כשנשארים בתנוחת עמידה?', 'האיורים להמחשה, לא לתרגול מודרך. בתנוחה שנראית יציבה עדיין יכולות להיות תנודות קטנות. כיווץ איזומטרי מתאר הפקת כוח בלי שינוי ניכר באורך השריר. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/10-4-nervous-system-control-of-muscle-tension">כיווץ שריר, OpenStax</a>.'),
    1: ('https://github.com/aviay138/anatomy-in-motion-site/releases/download/yoga-media-lesson-01-2026-12-13/yoga-lesson-01-he.mp4', 'תנוחת הכיסא מדגימה שלוש שאלות: אילו מפרקים זזים, אילו שרירים עובדים, ואיפה מרגישים התארכות?', 'האיורים להמחשה. זהו הסבר על אנטומיה, לא תרגול מודרך. בסיס התמיכה כולל את השטח שבין כפות הרגליים.'),
    2: ('https://github.com/aviay138/anatomy-in-motion-site/releases/download/yoga-media-lesson-02-2026-12-13/yoga-lesson-02-he.mp4', 'מה עושה הסרעפת בנשימה שקטה, ולמה הבטן יכולה לזוז אף שהאוויר נכנס לריאות בלבד?', 'האיורים להמחשה. החץ שמתחת לסרעפת מסמן תנועה של הסרעפת ותכולת הבטן, לא זרימת אוויר. בשאיפה שקטה הסרעפת מתכווצת; בנשיפה שקטה היא מרפה. <a href="https://openstax.org/books/anatomy-and-physiology-2e/pages/22-3-the-process-of-breathing">מקור: OpenStax</a>.'),
}


def yoga_explainer(n):
    entry = YOGA_EXPLAINERS.get(n)
    if not entry:
        return ""
    url, summary, note = entry
    src = html.escape(url, quote=True)
    return (f'<section class="media" id="yoga-explainer" style="scroll-margin-top:72px" aria-labelledby="yoga-explainer-heading">'
            f'<h2 id="yoga-explainer-heading">סרטון הסבר קצר בעברית</h2><p>{summary}</p>'
            f'<p class="note">{note}</p>'
            '<video controls playsinline preload="metadata" width="360" height="640" '
            f'style="display:block;width:min(100%,360px,34vh);height:auto;margin-inline:auto" aria-label="סרטון הסבר ליוגה, שיעור {n}">'
            f'<source src="{src}" type="video/mp4"></video>'
            f'<p><a href="{src}">הורדת הסרטון (MP4)</a> · הופק בעזרת NotebookLM</p></section>')


for n, data in YOGA.items():
    body = pointing(md(with_life(f"y-{n}", data["body"], "##")), set()).replace("<img alt=", '<img class="pose" width="800" height="620" loading="lazy" alt=')
    watch = f'<h2>צופים</h2><div class="videos">{yoga_video(n)}</div>' if yoga_video(n) else ""
    quiz_ = "".join(f"<details><summary>{q[0]}</summary><p><strong>{q[1]}.</strong> {q[5]}</p></details>" for q in data["questions"])
    prev = f'<a href="yoga-{n-1}.html">→ השיעור הקודם</a>' if n > 1 else "<span></span>"
    nxt = f'<a href="yoga-{n+1}.html">השיעור הבא ←</a>' if n < len(YOGA) else '<a href="practice.html#p=11&d=0">לשאלות ←</a>'
    page(f"yoga-{n}.html", data["title"],
         f'<header class="banner"><p class="kicker">אנטומיה ביוגה, שיעור {n} מתוך {len(YOGA)}</p><h1>{data["title"]}</h1></header>'
         f'{intro(f"y-{n}", headings=headings_of(data["body"], "##"))}{hook(f"y-{n}")}<div id="read">{body}</div>{yoga_explainer(n)}{watch}<section class="quiz"><h2>בדקו את עצמכם</h2>{quiz_}</section><nav class="pager">{prev}{nxt}</nav>',
         color=11, description=f"אנטומיה ביוגה, שיעור {n}: {data['title']}", back=("yoga.html", YOGA_TITLE))



def plain(text):
    text = re.sub(r"\]\([^)]*\)", "]", text)
    return " ".join(re.sub(r"[#*|\[\]]", " ", text).split())

def card(i, t, body):
    search = " ".join([t, META[i-1]["summary"], META[i-1]["keywords"], plain(body), plain((ROOT / "content" / f"more-{i:02}.md").read_text(encoding="utf-8")),
                       *[LESSONS[i, n]["title"] + " " + plain(LESSONS[i, n]["body"]) for n in lessons_of(i)]])
    lessons = "".join(
        f'<li><a class="lessonlink" data-lesson="{i}-{n}" href="units/lesson-{i:02}-{n}.html"><span>{n}</span>{LESSONS[i, n]["title"]}</a></li>' for n in lessons_of(i))
    return (f'<article class="ana-unit" style="{paint(i)}" data-unit="{i}" data-search="{html.escape(search)}">'
            f'<img src="assets/art/{art(i)}" alt="" width="800" height="620" loading="lazy"><p class="dim">{len(lessons_of(i))} שיעורים</p>'
            f'<p class="meta"><span class="num">יחידה {i}</span><span class="best"></span></p>'
            f'<h3><a href="units/unit-{i:02}.html">{t}</a></h3><ol>{lessons}</ol>'
            f'<a class="ana-button" href="learn.html#learn/u{jid(i)}">צעד אחר צעד</a></article>')

UNIT_WORDS = {10: "עשר", 11: "אחת עשרה"}
cards = "".join(card(*u) for u in UNITS)
titles = {f"{i}-{n}": data["title"] for (i, n), data in LESSONS.items()}

page("index.html", "חדר הלימוד", f"""<div class="splash" id="splash" hidden>
<div class="stage"><svg class="buddy" viewBox="0 0 200 260" role="img" aria-label="דמות מצוירת שמרימה ומורידה ידיים ורגליים לאט"><g class="bub"><circle cx="30" cy="60" r="9" fill="#ffffff" opacity=".7"/><circle cx="170" cy="90" r="13" fill="#ffffff" opacity=".6"/><circle cx="24" cy="190" r="14" fill="#ffffff" opacity=".55"/><circle cx="176" cy="200" r="8" fill="#ffffff" opacity=".7"/></g><g class="bd"><g class="lg l"><line x1="92" y1="150" x2="92" y2="222" stroke="#2b45e8" stroke-width="20" stroke-linecap="round"/><ellipse cx="86" cy="230" rx="16" ry="8" fill="#171613"/></g><g class="lg r"><line x1="108" y1="150" x2="108" y2="222" stroke="#2b45e8" stroke-width="20" stroke-linecap="round"/><ellipse cx="114" cy="230" rx="16" ry="8" fill="#171613"/></g><line x1="100" y1="104" x2="100" y2="146" stroke="#8a5cf0" stroke-width="44" stroke-linecap="round"/><g class="am l"><line x1="82" y1="106" x2="82" y2="166" stroke="#1fb5a8" stroke-width="16" stroke-linecap="round"/><circle cx="82" cy="170" r="9" fill="#ff8fb7"/></g><g class="am r"><line x1="118" y1="106" x2="118" y2="166" stroke="#1fb5a8" stroke-width="16" stroke-linecap="round"/><circle cx="118" cy="170" r="9" fill="#ff8fb7"/></g><circle cx="100" cy="64" r="24" fill="#ff8fb7"/><path d="M82 60c2-16 34-18 38 0-10-7-26-8-38 0z" fill="#171613"/><circle cx="92" cy="68" r="2.6" fill="#171613"/><circle cx="108" cy="68" r="2.6" fill="#171613"/><path d="M93 77q7 6 14 0" fill="none" stroke="#171613" stroke-width="2.6" stroke-linecap="round"/></g></svg></div>
<p class="logo" role="img" aria-label="{SITE}">{wordmark()}</p>
<button type="button">יאללה, נכנסים</button>
</div>
<script>
(() => {{
  const box = document.getElementById("splash");
  try {{ if (sessionStorage.getItem("hello")) return; sessionStorage.setItem("hello", "1"); }} catch (e) {{ return; }}
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  box.hidden = false;
  const close = () => {{ box.classList.add("bye"); setTimeout(() => box.remove(), 500); }};
  box.addEventListener("click", close);
  setTimeout(close, 3800);
}})();
</script>
<header class="ana-hero">
<h1 class="logo" aria-label="{SITE}">{wordmark()}</h1>
<div class="stage"><svg class="buddy" viewBox="0 0 200 260" role="img" aria-label="דמות מצוירת שמרימה ומורידה ידיים ורגליים לאט"><g class="bub"><circle cx="30" cy="60" r="9" fill="#ffffff" opacity=".7"/><circle cx="170" cy="90" r="13" fill="#ffffff" opacity=".6"/><circle cx="24" cy="190" r="14" fill="#ffffff" opacity=".55"/><circle cx="176" cy="200" r="8" fill="#ffffff" opacity=".7"/></g><g class="bd"><g class="lg l"><line x1="92" y1="150" x2="92" y2="222" stroke="#2b45e8" stroke-width="20" stroke-linecap="round"/><ellipse cx="86" cy="230" rx="16" ry="8" fill="#171613"/></g><g class="lg r"><line x1="108" y1="150" x2="108" y2="222" stroke="#2b45e8" stroke-width="20" stroke-linecap="round"/><ellipse cx="114" cy="230" rx="16" ry="8" fill="#171613"/></g><line x1="100" y1="104" x2="100" y2="146" stroke="#8a5cf0" stroke-width="44" stroke-linecap="round"/><g class="am l"><line x1="82" y1="106" x2="82" y2="166" stroke="#1fb5a8" stroke-width="16" stroke-linecap="round"/><circle cx="82" cy="170" r="9" fill="#ff8fb7"/></g><g class="am r"><line x1="118" y1="106" x2="118" y2="166" stroke="#1fb5a8" stroke-width="16" stroke-linecap="round"/><circle cx="118" cy="170" r="9" fill="#ff8fb7"/></g><circle cx="100" cy="64" r="24" fill="#ff8fb7"/><path d="M82 60c2-16 34-18 38 0-10-7-26-8-38 0z" fill="#171613"/><circle cx="92" cy="68" r="2.6" fill="#171613"/><circle cx="108" cy="68" r="2.6" fill="#171613"/><path d="M93 77q7 6 14 0" fill="none" stroke="#171613" stroke-width="2.6" stroke-linecap="round"/></g></svg><i class="up" aria-hidden="true"></i></div>
<p class="dim">{len(LESSON_KEYS)} שיעורים</p>
<p class="ana-intro">{UNIT_WORDS.get(N, N)} יחידות, שלושה שיעורים בכל אחת, ובשרירי הצוואר שיעור רביעי. אפשר לקרוא ברצף או להתקדם צעד אחר צעד.</p>
<input class="search" id="q" type="search" aria-label="חיפוש בנושאי הלימוד" placeholder="מה לחפש? למשל ברך או נשימה">
</header>
<section class="today" id="today" hidden></section>
<nav class="shelf" aria-label="דרכים ללמוד">
<a class="dictlink" style="{paint(2)}" href="videos.html"><strong>סרטונים בתנועה</strong><span>מחליקים בין סרטוני ההסבר לפי סדר השיעורים</span></a>
<a class="dictlink" style="{paint(4)}" href="movement.html"><strong>שרירים בתנועה</strong><span>רואים מה מתקצר ומה מתארך</span></a>
<a class="dictlink" style="{paint(5)}" href="what.html"><strong>מה זה אנטומיה בתנועה?</strong><span>מי הגה את זה, מי חוקר ולמה זה עוזר</span></a>
<a class="dictlink" style="{paint(3)}" href="pictures.html"><strong>מילון בתמונות</strong><span>תמונה תלת מימדית עם חץ: זה כאן</span></a>
<a class="dictlink" style="{paint(1)}" href="glossary.html"><strong>מילון מונחים</strong><span>לא מבינים מילה? כל המושגים עם הסבר</span></a>
</nav>
<section id="units"><div class="sectionhead"><h2>השיעורים</h2><p role="status" id="count"></p></div><div class="ana-grid">{cards}</div></section>
<details class="bybody" open><summary>ללמוד לפי אזור בגוף</summary>
<div class="layers" role="group" aria-label="שכבה בתמונת הגוף"><button type="button" data-show="bones" aria-pressed="true">עצמות</button><button type="button" data-show="muscles" aria-pressed="false">שרירים</button></div>
{bodymap.svg("bones")}{bodymap.svg("muscles", hidden=True)}</details>
<a class="band quizband" href="learn.html"><div><strong>צעד אחר צעד</strong>מסע לימוד וזירת אימון</div><b>{N}</b></a>
<a class="band" href="yoga.html"><div><strong>אנטומיה ביוגה</strong>מה קורה בגוף על המזרן</div><img src="assets/art/yoga-tree.webp" alt="" width="800" height="620"></a>
<a class="band quizband" href="practice.html"><div><strong>מאגר שאלות</strong>תרגול או מבחן, עם הסברים</div><b>{len(QUESTIONS)}</b></a>
<button type="button" class="install" id="install">להתקנה כאפליקציה בטלפון</button>
<p class="installhelp" id="installhelp" hidden><strong>אייפון (Safari):</strong> כפתור השיתוף, ואז "הוספה למסך הבית".<br><strong>אנדרואיד (Chrome):</strong> תפריט שלוש הנקודות, ואז "התקנת האפליקציה" או "הוספה למסך הבית".</p>
<script>window.TITLES = {json.dumps(titles, ensure_ascii=False)};</script>""", home=True, scripts=True)


def explainer_feed():
    entries = [
        (f'lesson-{i}-{n}', LESSONS[i, n]['title'], f'שיעור {i}.{n}', url,
         EXPLAINER_DETAILS.get((i, n), ('', ''))[1],
         f'units/lesson-{i:02}-{n}.html#explainer-video', (i, n) in LANDSCAPE_EXPLAINERS)
        for (i, n), url in sorted(LESSON_EXPLAINER_VIDEOS.items())
    ]
    entries.extend(
        (f'yoga-{n}', YOGA[n]['title'], f'יוגה, שיעור {n}', url, note,
         f'yoga-{n}.html#yoga-explainer', False)
        for n, (url, _, note) in sorted(YOGA_EXPLAINERS.items())
    )
    cards = []
    for pos, (key, title, episode, url, note, link, landscape) in enumerate(entries, 1):
        title = html.escape(title)
        addr = html.escape(url, quote=True)
        note_html = (f'<details><summary>דיוק לפני הצפייה</summary><p>{note}</p></details>' if note else '')
        orientation = " landscape" if landscape else ""
        heading_id = f'title-{key.removeprefix("lesson-")}'
        cards.append(f'''<article class="reel{orientation}" id="{key}" aria-labelledby="{heading_id}">
<div class="screen"><button type="button" class="zoomin" aria-label="מסך מלא">⛶</button><button type="button" class="reel-sound" aria-label="הפעלת קול" aria-pressed="false">🔇</button><video controls playsinline muted loop preload="{'metadata' if pos == 1 else 'none'}" aria-label="סרטון לשיעור {episode.removeprefix('שיעור ')}"><source src="{addr}" type="video/mp4"></video></div>
<div class="caption"><p class="episode">{episode} <span aria-hidden="true">·</span> <bdi>{pos}/{len(entries)}</bdi></p>
<h2 id="{heading_id}">{title}</h2>{note_html}<a href="{link}">לשיעור המלא ←</a></div>
</article>''')
    reels = '\n'.join(cards) or '<p>עדיין אין סרטוני הסבר לצפייה.</p>'
    markup = '''<!doctype html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>סרטונים בתנועה | אנטומיה בתנועה</title>
__HEAD__
<link rel="stylesheet" href="assets/fonts.css"><link rel="stylesheet" href="assets/style.css">
<style>
html,body{height:100%;overflow:hidden}
body{padding:0;display:grid;grid-template-columns:100%;grid-template-rows:auto minmax(0,1fr);height:100vh;height:100dvh;background:#171613;color:#f0ede4}
.reel-head{min-height:52px;display:grid;grid-template-columns:auto 1fr auto;align-items:center;gap:10px;padding:calc(5px + env(safe-area-inset-top)) max(12px,env(safe-area-inset-right)) 5px max(12px,env(safe-area-inset-left));background:#171613;border-bottom:2px solid #ffc62b}
.reel-head a,.reel-nav button{border:1px solid #f0ede4;border-radius:6px;display:grid;place-items:center;min-height:42px;padding:0 9px;color:#f0ede4;background:#171613;text-decoration:none;font-size:14px;white-space:nowrap}
.reel-head h1{font-size:clamp(25px,6vw,39px);margin:0;color:#ffc62b}.reel-head p{font-size:11px;margin:1px 0 0;line-height:1.3}.reel-nav{display:flex;gap:5px}.reel-nav button{min-width:42px;font-size:20px;cursor:pointer}.reel-nav button:disabled{opacity:.42;cursor:default}
.reels{height:100%;overflow-y:auto;scroll-snap-type:y mandatory;overscroll-behavior-y:contain;scrollbar-width:thin;direction:ltr;outline-offset:-4px}
.reel{direction:rtl;height:100%;scroll-snap-align:start;scroll-snap-stop:always;display:grid;grid-template-rows:minmax(0,1fr) auto;overflow:hidden;background:#171613}
.screen{position:relative;min-height:0;min-width:0;display:grid;place-items:center;background:#100f0d}
.zoomin,.zoomout,.reel-sound{position:absolute;top:calc(8px + env(safe-area-inset-top));inset-inline-start:max(8px,env(safe-area-inset-left));z-index:2;border:1px solid #f0ede4;border-radius:6px;background:rgba(23,22,19,.72);color:#f0ede4;min-width:42px;min-height:42px;font-size:21px;cursor:pointer}
.zoomout{display:none;position:fixed}
.reel-sound{top:calc(60px + env(safe-area-inset-top));min-height:44px;min-width:44px;background:#171613}
.reel-sound[aria-pressed=true]{border-color:#ffc62b;color:#ffc62b}
body.fullfeed{grid-template-rows:minmax(0,1fr)}
body.fullfeed .reel-head,body.fullfeed .caption{display:none}
body.fullfeed .reel{grid-template-rows:minmax(0,1fr)}
body.fullfeed .zoomin{display:none}
body.fullfeed .zoomout{display:grid;place-items:center}.screen video{width:100%;height:100%;min-height:0;min-width:0;object-fit:contain;object-position:center;background:#100f0d}
.landscape .screen video{max-width:1100px;object-fit:contain}
.caption{width:min(100%,680px);margin:0 auto;padding:8px max(16px,env(safe-area-inset-right)) calc(9px + env(safe-area-inset-bottom)) max(16px,env(safe-area-inset-left));border-top:1px solid #514e47;line-height:1.35}.caption h2{font-size:clamp(25px,6vw,40px);margin:1px 0 4px}.episode{color:#ffc62b;font-size:12px;line-height:1.2;margin:0}.caption a{color:#65e0d6;font-size:14px}.caption details{font-size:13px}.caption summary{cursor:pointer;min-height:24px}.caption details p{overflow:auto;max-height:min(28vh,180px);overscroll-behavior:contain;margin:4px 0;line-height:1.55}.caption details p a{font-size:inherit}
</style>
</head>
<body>
<header class="reel-head"><a href="index.html">‹ לבית</a><div><h1>סרטונים בתנועה</h1><p>מחליקים למעלה לסרטון הבא. הסרטון מתחיל בלי קול. להפעלת קול, לחצו על הרמקול בפינה הימנית.</p></div><nav class="reel-nav" aria-label="מעבר בין סרטונים" hidden><button type="button" id="prev" aria-label="הסרטון הקודם">↑</button><button type="button" id="next" aria-label="הסרטון הבא">↓</button></nav></header>
<main class="reels" tabindex="0" aria-label="סרטוני הסבר לפי סדר השיעורים">__REELS__</main>
<button type="button" class="zoomout" aria-label="יציאה ממסך מלא">✕</button>
<script>
(() => {
  const list = document.querySelector('.reels');
  const cards = Array.from(list.querySelectorAll('.reel'));
  const prev = document.querySelector('#prev');
  const next = document.querySelector('#next');
  if (!cards.length) return;
  let selected = -1;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  function go(index) {
    if (!cards[index]) return;
    list.scrollTo({top: cards[index].offsetTop - cards[0].offsetTop, behavior: reduced.matches ? 'auto' : 'smooth'});
  }
  const videos = cards.map(card => card.querySelector('video'));
  const soundButtons = cards.map(card => card.querySelector('.reel-sound'));
  const observedMuted = videos.map(v => v.muted);
  let wantsSound = false;
  let playRequest = 0;
  function showSound(i) {
    const audible = !videos[i].muted && videos[i].volume > 0;
    const b = soundButtons[i];
    b.textContent = audible ? '🔊' : '🔇';
    b.setAttribute('aria-pressed', String(audible));
    b.setAttribute('aria-label', audible ? 'השתקת קול' : 'הפעלת קול');
  }
  function play(i, withSound) {
    const token = ++playRequest;
    const v = videos[i];
    observedMuted[i] = v.muted = !withSound;
    showSound(i);
    // Keep this play() in the tap handler when the viewer turns sound on.
    // When an unmuted autoplay is blocked on a later reel, start it muted.
    v.play().catch(error => {
      if (token !== playRequest || i !== selected || document.hidden || !withSound || error.name === 'AbortError') return;
      observedMuted[i] = v.muted = true;
      showSound(i);
      v.play().catch(() => {});
    });
  }
  soundButtons.forEach((b, i) => b.addEventListener('click', () => {
    if (i !== selected) return;
    const v = videos[i];
    wantsSound = v.muted || v.volume === 0;
    if (wantsSound && v.volume === 0) v.volume = 1;
    play(i, wantsSound);
  }));
  videos.forEach((v, i) => v.addEventListener('volumechange', () => {
    // Track native mute buttons on browsers that show them, but do not mistake
    // our own muted fallback or a late event on another reel for user intent.
    if (i === selected && observedMuted[i] !== v.muted) wantsSound = !v.muted;
    observedMuted[i] = v.muted;
    showSound(i);
  }));
  function update(force = false) {
    if (document.hidden) return;
    const i = Math.max(0, Math.min(cards.length - 1, Math.round(list.scrollTop / (list.clientHeight || 1))));
    if (!force && i === selected) return;
    selected = i;
    prev.disabled = i === 0;
    next.disabled = i === cards.length - 1;
    videos.forEach((v, j) => {
      if (j !== i && !v.paused) v.pause();
      if (Math.abs(j-i) <= 1 && v.preload === 'none') v.preload = 'metadata';
    });
    play(i, wantsSound);
  }
  let pending = false;
  list.addEventListener('scroll', () => {
    if (!pending) requestAnimationFrame(() => { pending = false; update(); });
    pending = true;
  }, {passive:true});
  prev.addEventListener('click', () => go(selected-1));
  next.addEventListener('click', () => go(selected+1));
  list.addEventListener('keydown', e => {
    if (e.target !== list || !['ArrowDown','ArrowUp','PageDown','PageUp','Home','End'].includes(e.key)) return;
    e.preventDefault();
    go(e.key === 'Home' ? 0 : e.key === 'End' ? cards.length-1 : selected + (['ArrowDown','PageDown'].includes(e.key) ? 1 : -1));
  });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) cards.forEach(card => card.querySelector('video').pause());
    else update(true);
  });
  document.querySelector('.reel-nav').hidden = false;
  cards.forEach(card => card.querySelector('.zoomin').addEventListener('click', () => document.body.classList.add('fullfeed')));
  document.querySelector('.zoomout').addEventListener('click', () => document.body.classList.remove('fullfeed'));
  function showLinkedReel() {
    const index = cards.findIndex(card => `#${card.id}` === location.hash);
    if (index >= 0) list.scrollTop = cards[index].offsetTop - cards[0].offsetTop;
    update();
  }
  window.addEventListener('hashchange', showLinkedReel);
  showLinkedReel();
})();
</script>
</body>
</html>
'''
    metadata = head('videos.html', 'סרטונים בתנועה', 'סרטוני הסבר קצרים בעברית, בגלילה לפי סדר השיעורים.')
    (ROOT / 'videos.html').write_text(markup.replace('__HEAD__', metadata).replace('__REELS__', reels), encoding='utf-8')


explainer_feed()


files = sorted(str(f.relative_to(ROOT)).replace("\\", "/") for pattern in ("*.html", "units/*.html", "assets/*.css", "assets/*.js",
               "assets/art/*.svg", "assets/art/*.webp", "assets/point/*.svg", "assets/point/*.webp", "assets/type/*.woff2", "assets/*.png", "assets/bank.json", "manifest.webmanifest") for f in ROOT.glob(pattern))
version = hashlib.sha1(b"".join((ROOT / f).read_bytes() for f in files)).hexdigest()[:10]
(ROOT / "sw.js").write_text(f"""// Written by build.py. Network first, cached copy when offline.
const CACHE = "anatomy-{version}";
const FILES = {json.dumps(["./"] + files)};
self.addEventListener("install", e => e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting())));
self.addEventListener("activate", e => e.waitUntil(caches.keys()
  .then(keys => Promise.all(keys.filter(k => k.startsWith("anatomy-") && k !== CACHE).map(k => caches.delete(k))))
  .then(() => self.clients.claim())));
self.addEventListener("fetch", e => {{
  if (e.request.method !== "GET" || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(fetch(e.request, {{ cache: "no-cache" }}).then(response => {{
    if (response.ok) {{ const copy = response.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); }}
    return response;
  }}).catch(() => caches.match(e.request, {{ ignoreSearch: true }})));
}});
""", encoding="utf-8")
