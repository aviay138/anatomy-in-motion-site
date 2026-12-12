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

  // A short burst of confetti for a good result.
  function party() {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const colors = ["#2b45e8", "#c4164d", "#03b2a8", "#ffc62b", "#7a2fd0", "#ff6f9f"];
    for (let k = 0; k < 60; k++) {
      const bit = el("i", "confetti");
      bit.style.cssText = `left:${Math.random() * 100}vw;background:${colors[k % colors.length]};animation-delay:${Math.random() * .5}s`;
      document.body.append(bit);
      setTimeout(() => bit.remove(), 2600);
    }
  }

  function quiz(box) {
    const unit = box.dataset.quiz;
    const hard = unit in HARD;
    const pool = hard ? HARD[unit] : unit === "all" ? Object.values(BANK).flat() : unit === "yoga" ? YOGA : BANK[unit];
    const key = unit.startsWith("c-") ? unit.slice(2) : unit;
    let streak = 0;
    const questions = shuffle(pool).slice(0, Number(box.dataset.size));
    const area = body(box);
    let index = 0, score = 0;
    const ask = () => {
      const [question, right, ...wrong] = questions[index];
      const why = hard ? wrong.pop() : "";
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
        streak = ok ? streak + 1 : 0;
        choices.forEach(c => { c.disabled = true; if (c.textContent === right) c.classList.add("good"); });
        if (!ok) event.currentTarget.classList.add("bad");
        note.textContent = ok ? (streak > 2 ? `נכון! ${streak} ברצף 🔥` : "נכון! 🎯") : "כמעט. התשובה: " + right;
        if (why) note.after(el("p", "why", why));
        next.hidden = false;
      })));
      area.append(note, next);
    };
    const finish = () => {
      const percent = Math.round(100 * score / questions.length);
      if (unit !== "all" && percent > load("best-" + key)) save("best-" + key, percent);
      if (percent >= 75) party();
      area.textContent = "";
      area.appendChild(el("p", "result", `${score} מתוך ${questions.length}`));
      area.appendChild(el("p", "", percent === 100 ? "מושלם! 🏆" : percent >= 75 ? "מעולה, החומר יושב. 🎉" : percent >= 50 ? "בדרך הנכונה. עוד סיבוב אחד. 💪" : "אלה שאלות קשות. קוראים שוב ומנסים עוד פעם. 🌱"));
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

  // Progress: finished lessons and the last one opened, kept on this device.
  const read = key => { try { return localStorage.getItem(key) || ""; } catch (e) { return ""; } };
  const done = new Set(read("done").split(",").filter(Boolean));
  const mark = () => {
    document.querySelectorAll(".lessonlink, .lessoncard").forEach(x => x.classList.toggle("done", done.has(x.dataset.lesson)));
    const b = document.querySelector(".donebtn");
    if (b) {
      const is = done.has(b.dataset.lesson);
      b.setAttribute("aria-pressed", is);
      b.textContent = is ? "השיעור סומן כגמור ✓" : "סיימתי את השיעור";
    }
  };
  // Daily goal: which lessons were finished on which date, kept on this device.
  const dayKey = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const days = () => { try { return JSON.parse(read("days")) || {}; } catch (e) { return {}; } };
  const record = (id, add) => {
    const all = days(), key = dayKey(new Date());
    const list = new Set(all[key] || []);
    add ? list.add(id) : list.delete(id);
    list.size ? all[key] = [...list] : delete all[key];
    save("days", JSON.stringify(all));
  };
  const doneButton = document.querySelector(".donebtn");
  if (doneButton) {
    save("last", doneButton.dataset.lesson);
    doneButton.addEventListener("click", () => {
      const id = doneButton.dataset.lesson;
      const add = !done.has(id);
      add ? done.add(id) : done.delete(id);
      save("done", [...done].join(","));
      record(id, add);
      mark();
    });
  }
  mark();

  const today = document.getElementById("today");
  if (today) {
    const draw = () => {
      done.clear();
      read("done").split(",").filter(Boolean).forEach(x => done.add(x));
      const all = days(), now = new Date();
      const back = k => { const d = new Date(now); d.setDate(d.getDate() - k); return d; };
      const met = k => !!all[dayKey(back(k))];
      let streak = 0;
      for (let k = met(0) ? 0 : 1; met(k); k++) streak++;
      const order = Object.keys(window.TITLES);
      const last = read("last");
      const next = last && !done.has(last) && window.TITLES[last] ? last
        : order.slice(order.indexOf(last) + 1).find(id => !done.has(id)) || order.find(id => !done.has(id));
      const left = order.filter(id => !done.has(id)).length;
      today.textContent = "";
      today.appendChild(el("p", "date", new Intl.DateTimeFormat("he-IL", { weekday: "long", day: "numeric", month: "long", year: "numeric" }).format(now)));
      today.appendChild(el("h2", "", met(0) ? "היעד של היום הושלם ✓" : left ? "היעד של היום: שיעור אחד לפחות" : `סיימת את כל ${order.length} השיעורים`));
      if (next) {
        const [u, n] = next.split("-");
        const a = today.appendChild(el("a", "go", (met(0) ? "רוצה עוד? " : "") + window.TITLES[next]));
        a.href = `units/lesson-${u.padStart(2, "0")}-${n}.html`;
      }
      const week = today.appendChild(el("ol", "week"));
      for (let k = 6; k >= 0; k--) {
        const li = week.appendChild(el("li", met(k) ? "met" : "", new Intl.DateTimeFormat("he-IL", { weekday: "narrow" }).format(back(k))));
        li.setAttribute("aria-label", `${dayKey(back(k))}: ${met(k) ? "היעד הושלם" : "בלי שיעור"}`);
      }
      const meter = today.appendChild(el("progress"));
      meter.max = order.length;
      meter.value = order.length - left;
      let words = `${order.length - left} מתוך ${order.length} שיעורים. ${streak === 1 ? "יום אחד" : streak + " ימים"} ברצף.`;
      if (left) {
        const end = new Date(now);
        end.setDate(end.getDate() + left - (met(0) ? 0 : 1));
        words += ` בקצב של שיעור ביום תסיימו ב-${new Intl.DateTimeFormat("he-IL", { day: "numeric", month: "long" }).format(end)}.`;
      }
      today.appendChild(el("p", "sum", words));
      today.appendChild(el("p", "hint", "שיעור נספר כשלוחצים בסופו על \"סיימתי את השיעור\". ההתקדמות נשמרת רק במכשיר הזה."));
      today.hidden = false;
    };
    draw();
    addEventListener("pageshow", draw);
  }

  const bar = document.querySelector(".progress");
  if (bar) {
    const move = () => {
      const room = document.documentElement.scrollHeight - innerHeight;
      bar.style.width = (room > 0 ? 100 * scrollY / room : 100) + "%";
    };
    addEventListener("scroll", move, { passive: true });
    move();
  }

  document.querySelectorAll(".layers button").forEach(b => b.addEventListener("click", () => {
    document.querySelectorAll(".layers button").forEach(x => x.setAttribute("aria-pressed", x === b));
    document.querySelectorAll(".bodymap").forEach(m => m.toggleAttribute("hidden", m.dataset.layer !== b.dataset.show));
  }));

  const q = document.getElementById("q");
  if (q) {
    q.addEventListener("input", () => {
      const words = q.value.trim().split(/\s+/).filter(Boolean);
      let shown = 0;
      document.querySelectorAll(".ana-unit").forEach(u => {
        u.hidden = !words.every(w => u.dataset.search.includes(w));
        if (!u.hidden) shown++;
      });
      document.querySelectorAll(".system").forEach(g => { g.hidden = !g.querySelector(".ana-unit:not([hidden])"); });
      document.getElementById("count").textContent = words.length ? (shown ? `נמצאו ${shown} יחידות` : "לא נמצא. נסו מילה אחרת, למשל ברך.") : "";
    });
  }

  // Light / dark. Follows the device until the visitor chooses.
  const root = document.documentElement;
  const themeButton = document.querySelector(".theme");
  const isDark = () => root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  const showTheme = () => {
    themeButton.textContent = isDark() ? "מצב בהיר" : "מצב כהה";
    document.querySelector('meta[name="theme-color"]').content = isDark() ? "#171613" : "#f0ede4";
  };
  themeButton.addEventListener("click", () => {
    root.dataset.theme = isDark() ? "light" : "dark";
    save("theme", root.dataset.theme);
    showTheme();
  });
  showTheme();

  // Step by step: one small piece of the lesson at a time, then on to the next lesson.
  const modes = document.querySelector(".modes");
  if (modes) {
    const main = document.querySelector("main");
    const steps = [];
    let size = 0, headingOnly = false;
    [...document.getElementById("read").children].forEach(n => {
      const heading = /^H[234]$/.test(n.tagName);
      const attached = n.matches(".videos, .table, ul, ol, figure, img");
      if (!steps.length || heading && !headingOnly || !heading && !attached && !headingOnly && size > 260) {
        steps.push([]);
        size = 0;
      }
      steps[steps.length - 1].push(n);
      size += n.textContent.length;
      headingOnly = heading;
    });
    let after = document.getElementById("read").nextElementSibling;
    const tail = [];
    while (after && !after.matches(".donebtn")) {
      if (after.matches("section, div")) steps.push([after]);
      else tail.push(after);
      after = after.nextElementSibling;
    }
    const nav = el("div", "stepnav");
    const prev = button("ana-button", "הקודם", () => go(at - 1));
    const count = el("span");
    const next = button("ana-button primary", "", () => {
      if (at < steps.length - 1) return go(at + 1);
      const id = doneButton.dataset.lesson;
      done.add(id);
      save("done", [...done].join(","));
      const [u, n] = id.split("-");
      const pad = u.padStart(2, "0");
      location.href = Number(n) < Number(doneButton.dataset.unitLessons || 3) ? `lesson-${pad}-${Number(n) + 1}.html#steps` : `unit-${pad}.html#practice`;
    });
    nav.append(prev, count, next);
    main.append(nav);
    const line = el("div", "stepline");
    line.append(el("i"));
    modes.after(line);
    let at = 0, on = false;
    const rest = [...main.querySelectorAll(":scope > .donebtn, :scope > .pager, :scope > p")].concat(tail);
    const paint = () => {
      steps.forEach((group, k) => group.forEach(n => { n.hidden = on && k !== at; }));
      rest.forEach(n => { n.hidden = on; });
      nav.hidden = line.hidden = !on;
      document.body.classList.toggle("stepping", on);
      modes.querySelectorAll("button").forEach(b => b.setAttribute("aria-pressed", (b.dataset.mode === "steps") === on));
      prev.disabled = at === 0;
      count.textContent = `צעד ${at + 1} מתוך ${steps.length}`;
      line.firstChild.style.width = 100 * (at + 1) / steps.length + "%";
      const lastLesson = Number(doneButton.dataset.lesson.split("-")[1]) >= Number(doneButton.dataset.unitLessons || 3);
      next.textContent = at < steps.length - 1 ? "הבא" : lastLesson ? "לתרגול הנושא" : "לשיעור הבא";
    };
    const go = k => {
      at = Math.max(0, Math.min(steps.length - 1, k));
      paint();
      modes.scrollIntoView();
    };
    modes.querySelectorAll("button").forEach(b => b.addEventListener("click", () => {
      on = b.dataset.mode === "steps";
      save("mode", b.dataset.mode);
      history.replaceState(null, "", on ? "#steps" : location.pathname);
      at = 0;
      paint();
    }));
    const mediaTarget = () => {
      const id = location.hash.slice(1);
      if (!(id === "media" || id === "explainer-video" || id === "audio-overview" || id.startsWith("ted-"))) return null;
      return document.getElementById(id);
    };
    const openMedia = () => {
      const target = mediaTarget();
      if (!target) return false;
      if (on) {
        const index = steps.findIndex(group => group.some(node => node === target || node.contains(target)));
        if (index >= 0) at = index;
      }
      paint();
      requestAnimationFrame(() => {
        if (mediaTarget() !== target) return;
        target.scrollIntoView({block: "start", behavior: "instant"});
      });
      return true;
    };
    on = location.hash === "#steps" || read("mode") === "steps";
    if (!openMedia()) paint();
    addEventListener("hashchange", openMedia);
    if (document.readyState !== "complete" && mediaTarget()) addEventListener("load", openMedia, {once:true});
  }

  const bigger = document.querySelector(".bigger");
  if (bigger) {
    const set = on => { document.body.classList.toggle("big", on); bigger.setAttribute("aria-pressed", on); };
    set(!!load("big"));
    bigger.addEventListener("click", () => {
      const on = !document.body.classList.contains("big");
      save("big", on ? 1 : 0);
      set(on);
    });
  }

  const speak = document.querySelector(".speak");
  if (speak) {
    const synth = window.speechSynthesis;
    const note = document.querySelector(".speaknote");
    if (!synth) speak.hidden = true;
    else {
      synth.getVoices();
      let talking = false;
      const stop = () => { talking = false; synth.cancel(); speak.textContent = "להקריא לי"; };
      speak.addEventListener("click", () => {
        if (talking) return stop();
        const voice = synth.getVoices().find(v => /^(he|iw)/i.test(v.lang));
        if (!voice && synth.getVoices().length) { note.textContent = "לא מצאתי במכשיר הזה קול בעברית."; return; }
        const parts = [...document.querySelectorAll("#read h3, #read p, #read li")].filter(n => n.offsetParent).map(n => n.textContent);
        synth.cancel();
        parts.forEach((text, k) => {
          const u = new SpeechSynthesisUtterance(text);
          u.lang = "he-IL";
          if (voice) u.voice = voice;
          if (k === parts.length - 1) u.onend = stop;
          synth.speak(u);
        });
        talking = true;
        speak.textContent = "להפסיק הקראה";
      });
      addEventListener("pagehide", () => synth.cancel());
      document.querySelectorAll(".stepnav button, .modes button").forEach(b => b.addEventListener("click", stop));
    }
  }

  const reading = document.getElementById("read");
  if (reading && window.CARDS) {
    const unit = Number((location.pathname.match(/lesson-(\d+)/) || [])[1]);
    const meaning = new Map(Object.values(CARDS).flat());
    (CARDS[unit] || []).forEach(([t, m]) => meaning.set(t, m));
    reading.querySelectorAll("strong").forEach(word => {
      const text = word.textContent.trim().replace(/[:.]$/, "");
      const found = meaning.get(text) || meaning.get(text.replace(/^ה/, ""));
      if (!found) return;
      const b = button("term-tip", word.textContent, () => {
        const block = word.closest("p, li, h3");
        const open = block.nextElementSibling;
        if (open && open.className === "tip") return open.remove();
        const tip = el(block.tagName === "LI" ? "li" : "p", "tip", `${text}: ${found}`);
        block.after(tip);
      });
      word.textContent = "";
      word.append(b);
    });
  }

  const gq = document.getElementById("gq");
  if (gq) {
    gq.addEventListener("input", () => {
      const words = gq.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
      let shown = 0;
      document.querySelectorAll(".entry").forEach(e => {
        const text = e.querySelector("dt").textContent.toLowerCase() + " " + e.querySelector("dd").firstChild.textContent;
        e.hidden = !words.every(w => text.includes(w));
        if (!e.hidden) shown++;
      });
      document.querySelectorAll(".letter").forEach(l => { l.hidden = !l.querySelector(".entry:not([hidden])"); });
      document.querySelector(".letters").hidden = words.length > 0;
      document.getElementById("gcount").textContent = words.length ? (shown === 1 ? "נמצא מושג אחד" : shown ? `נמצאו ${shown} מושגים` : "לא נמצא. נסו מילה אחרת.") : "";
    });
  }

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
