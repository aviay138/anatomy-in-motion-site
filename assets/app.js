// Quizzes, matching game, flashcards and 3D viewers.
(() => {
  const el = (tag, cls, text) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;
    return e;
  };
  const button = (cls, text, onClick) => {
    const b = el("button", cls, text);
    b.type = "button";
    b.addEventListener("click", onClick);
    return b;
  };
  const shuffle = list => {
    const a = list.slice();
    for (let i = a.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
  };
  const load = key => { try { return Number(localStorage.getItem(key)) || 0; } catch (e) { return 0; } };
  const save = (key, v) => { try { localStorage.setItem(key, v); } catch (e) { /* storage unavailable */ } };
  const body = box => {
    box.querySelectorAll(":scope > :not(h3)").forEach(n => n.remove());
    return box.appendChild(el("div"));
  };

  function quiz(box) {
    const unit = box.dataset.quiz;
    const pool = unit === "all" ? Object.values(BANK).flat() : unit === "yoga" ? YOGA : BANK[unit];
    const questions = shuffle(pool).slice(0, Number(box.dataset.size));
    const area = body(box);
    let index = 0, score = 0;
    const ask = () => {
      const [question, right, ...wrong] = questions[index];
      area.textContent = "";
      const bar = area.appendChild(el("div", "bar"));
      bar.appendChild(el("i")).style.width = (100 * index / questions.length) + "%";
      area.appendChild(el("p", "count", `שאלה ${index + 1} מתוך ${questions.length} · ניקוד ${score}`));
      area.appendChild(el("p", "question", question));
      const note = el("p", "verdict");
      note.setAttribute("role", "status");
      const next = button("next", index + 1 < questions.length ? "לשאלה הבאה" : "לתוצאה", () => {
        index++;
        index < questions.length ? ask() : finish();
      });
      next.hidden = true;
      const choices = shuffle([right, ...wrong]).map(text => area.appendChild(button("choice", text, event => {
        const ok = text === right;
        if (ok) score++;
        choices.forEach(c => { c.disabled = true; if (c.textContent === right) c.classList.add("good"); });
        if (!ok) event.currentTarget.classList.add("bad");
        note.textContent = ok ? "נכון!" : "לא בדיוק. התשובה: " + right;
        next.hidden = false;
      })));
      area.append(note, next);
    };
    const finish = () => {
      const percent = Math.round(100 * score / questions.length);
      if (unit !== "all" && percent > load("best-" + unit)) save("best-" + unit, percent);
      area.textContent = "";
      area.appendChild(el("p", "result", `${score} מתוך ${questions.length}`));
      area.appendChild(el("p", "", percent >= 80 ? "מעולה, החומר יושב." : percent >= 50 ? "בדרך הנכונה. עוד סיבוב אחד." : "כדאי לקרוא שוב ולנסות עוד פעם."));
      area.appendChild(button("next", "סיבוב חדש", () => quiz(box)));
    };
    ask();
  }

  function match(box) {
    const pairs = shuffle(CARDS[box.dataset.match]).slice(0, 5);
    const area = body(box);
    area.appendChild(el("p", "count", "לוחצים על מושג, ואז על ההסבר שלו."));
    const grid = area.appendChild(el("div", "pairs"));
    const status = area.appendChild(el("p", "verdict"));
    status.setAttribute("role", "status");
    let picked = null, done = 0;
    const left = shuffle(pairs.map((p, i) => [p[0], i])), right = shuffle(pairs.map((p, i) => [p[1], i]));
    left.forEach(([term, i], row) => {
      const a = button("choice term", term, () => {
        grid.querySelectorAll(".term").forEach(t => t.classList.remove("picked"));
        a.classList.add("picked");
        picked = { a, i };
      });
      const [meaning, j] = right[row];
      const b = button("choice meaning", meaning, () => {
        if (!picked) { status.textContent = "קודם בוחרים מושג."; return; }
        if (picked.i !== j) { status.textContent = "לא מתאים, נסו שוב."; return; }
        [picked.a, b].forEach(x => { x.disabled = true; x.classList.remove("picked"); x.classList.add("good"); });
        picked = null;
        done++;
        status.textContent = done === pairs.length ? "כל הזוגות נמצאו!" : "התאמה!";
      });
      a.dataset.i = i;
      b.dataset.i = j;
      grid.append(a, b);
    });
    area.appendChild(button("next", "זוגות חדשים", () => match(box)));
  }

  function cards(box) {
    const deck = shuffle(CARDS[box.dataset.cards]);
    const area = body(box);
    let index = 0, flipped = false;
    const card = area.appendChild(button("flash", "", () => { flipped = !flipped; show(); }));
    const count = area.appendChild(el("p", "count"));
    area.appendChild(button("next", "לכרטיס הבא", () => { index = (index + 1) % deck.length; flipped = false; show(); }));
    function show() {
      card.textContent = deck[index][flipped ? 1 : 0];
      card.classList.toggle("back", flipped);
      count.textContent = `כרטיס ${index + 1} מתוך ${deck.length} · לוחצים כדי להפוך`;
    }
    show();
  }

  document.querySelectorAll("[data-quiz]").forEach(quiz);
  document.querySelectorAll("[data-match]").forEach(match);
  document.querySelectorAll("[data-cards]").forEach(cards);

  const exam = document.getElementById("exam");
  if (exam) {
    ["topic", "size"].forEach(id => document.getElementById(id).addEventListener("change", () => {
      exam.dataset.quiz = document.getElementById("topic").value;
      exam.dataset.size = document.getElementById("size").value;
      quiz(exam);
    }));
  }

  document.querySelectorAll(".load3d").forEach(b => b.addEventListener("click", () => {
    const frame = el("iframe");
    frame.src = "https://caskanatomy.info/open3dviewer/?model=" + b.dataset.model;
    frame.title = "מודל תלת מימד: " + b.firstChild.textContent;
    frame.allow = "fullscreen";
    frame.className = "viewer";
    b.replaceWith(frame);
  }));

  const install = document.getElementById("install");
  if (install) {
    let prompt = null;
    if (matchMedia("(display-mode: standalone)").matches) install.hidden = true;
    window.addEventListener("beforeinstallprompt", e => { e.preventDefault(); prompt = e; });
    window.addEventListener("appinstalled", () => { install.hidden = true; });
    install.addEventListener("click", () => {
      if (prompt) { prompt.prompt(); prompt = null; return; }
      document.getElementById("installhelp").hidden = false;
    });
  }

  document.querySelectorAll(".ana-unit[data-unit]").forEach(card => {
    const best = load("best-" + card.dataset.unit);
    if (best) card.querySelector(".best").textContent = `שיא בחידון: ${best}%`;
  });
})();
