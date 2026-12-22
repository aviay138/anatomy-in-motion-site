# אנטומיה בתנועה | חדר הלימוד

אתר לימוד עצמאי: עשר יחידות לפי סדר הסילבוס, עם סרטונים, קישורים למודלים בתלת מימד, שאלות תרגול וחקירות בתנועה.
המקורות מופיעים באתר.

## מבנה

- `index.html` – דף הבית עם חיפוש
- `units/` – עשר היחידות ו-30 השיעורים (`content/lessons/`)
- `start.html`, `questions.html`, `explorations.html`, `about.html` – דפים נוספים
- `assets/` – העיצוב (`skeleton.css` מהשלד, `style.css` לדפי התוכן) ורישיונות הגופנים
- `content/` – הטקסטים. **כאן עורכים.**
- `build.py` – בונה את דפי ה-HTML מתוך `content/`
- `practice.html` – תרגול ממאגר של 500 שאלות (`content/practice.json` ו-`content/facts.txt`)
- `content/media.json` – הסרטונים והמודלים של כל יחידה; `art.py` – הציורים

## עריכה

עורכים קובץ ב-`content/` ואז מריצים:

```
pip install markdown
python build.py
```

לא עורכים ידנית את קובצי ה-HTML, כי הבנייה דורסת אותם.

## עיצוב

`assets/style.css` ו-`assets/fonts.css` הם קבצי העיצוב בשימוש. `assets/grid.css` נטען אחריהם ומכיל את העיצוב הנוכחי (רשת גלויה, קווי מידה, גופן Frank Ruhl Libre מ-`assets/type/`). `bodymap.py` מצייר את מפת הגוף בדף הבית. הצבע מסמן מערכת: ירוק ליסודות ולתנועה, כחול לעצמות, ארגמן לשרירים, סגול ליוגה.

איורי היחידות (`assets/art/unit-*.webp`) מרונדרים ממודלים של BodyParts3D (CC BY-SA 2.1 JP) בעזרת `tools/render/`.

## מאגר השאלות
`practice.html` עם `assets/quiz.js` (לפי מנוע התרגול של חדר הלימוד). השאלות נבנות ל-`assets/bank.json` מתוך `content/challenge.txt` ו-`content/facts.txt`.
`python3 tools/render/pose.py` מייצר את תנוחות היוגה ואת מפת הגוף.

## צעד אחר צעד
`learn.html` (`assets/learn.js`, `learn.css`) לפי חדר הלימוד. הנתונים נבנים מהשיעורים ל-`assets/learn-data.js`; המשחקים ב-`content/games.json`, הסרטונים הנוספים ב-`content/videos.json`.

## 3D pictures
All pictures are rendered from the BodyParts3D meshes (set BODYPARTS to the folder with the meshes and RENDERER to the compiled tools/render/r.c).

- tools/render/make.py: the unit banners
- tools/render/move.py: the moving joints (assets/point/move-*.webp)
- tools/render/ideas.py: pictures for ideas (assets/point/idea-*.webp)
- tools/render/brand.py: the turning body, logo, icons and share card (run once on a clean checkout of the icons)
