/* BEU Notes — instant semester switching, search, density & theme. */
(() => {
  const data = JSON.parse(document.getElementById("beu-data").textContent);
  const root = document.documentElement;
  const tabs = [...document.querySelectorAll(".sem-tab")];
  const views = [...document.querySelectorAll(".sem-view")];
  const results = document.getElementById("results");
  const input = document.getElementById("q");
  const searchWrap = document.getElementById("search-wrap");
  const clearBtn = document.getElementById("search-clear");
  const modeBtn = document.getElementById("mode-toggle");
  const themeBtn = document.getElementById("theme-toggle");

  const ICONS = {
    book: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2Z"/></svg>',
    clipboard: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M9 12h6M9 16h4"/></svg>',
    stack: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 3h9a2 2 0 0 1 2 2v11"/><path d="M16 7H6a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2Z"/><path d="M9 13h4M9 17h7"/></svg>',
    file: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/><path d="M14 2v6h6"/></svg>',
    image: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9.5" r="1.5"/><path d="m21 15-5-5L5 21"/></svg>',
    download: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12m0 0-4-4m4 4 4-4M5 21h14"/></svg>',
    sun: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 1.4M2 12h2m16 0h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>',
    moon: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/></svg>',
    rows: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
    grid: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg>',
    upload: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 16V4m0 0L8 8m4-4 4 4M5 20h14"/></svg>',
  };
  const CATS = [
    ["notes", "Notes", "book"],
    ["midsem", "Midsem papers", "clipboard"],
    ["pyqs", "Previous year questions", "stack"],
  ];
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch {} },
  };

  /* Density — saved preference wins; small screens start compact until you choose */
  function syncMode(compact, save = false) {
    root.dataset.mode = compact ? "compact" : "comfortable";
    modeBtn.innerHTML = (compact ? ICONS.rows : ICONS.grid) +
      `<span class="btn-text">${compact ? "List" : "Compact"}</span>`;
    modeBtn.title = compact ? "Switch to list view" : "Switch to compact icon view";
    modeBtn.setAttribute("aria-label", modeBtn.title);
    if (save) store.set("beu:mode", compact ? "compact" : "comfortable");
  }
  const savedMode = store.get("beu:mode");
  syncMode(savedMode ? savedMode === "compact" : window.innerWidth < 600);
  modeBtn.addEventListener("click", () => {
    syncMode(root.dataset.mode !== "compact", true);
  });

  /* Theme — light by default, dark only when saved */
  function isDark() { return root.dataset.theme === "dark"; }
  function syncTheme() {
    const dark = isDark();
    themeBtn.innerHTML = (dark ? ICONS.sun : ICONS.moon) +
      `<span class="btn-text">${dark ? "Light" : "Dark"}</span>`;
    themeBtn.title = dark ? "Switch to light mode" : "Switch to dark mode";
    themeBtn.setAttribute("aria-label", themeBtn.title);
    document.querySelector('meta[name="theme-color"]')?.setAttribute("content", dark ? "#0c0e11" : "#fafafa");
    document.getElementById("site-icon")?.setAttribute("href", dark ? "icon-dark.svg" : "icon.svg");
    document.getElementById("apple-icon")?.setAttribute("href", dark ? "apple-touch-icon-dark.png" : "apple-touch-icon.png");
    document.getElementById("brand-icon")?.setAttribute("src", dark ? "icon-dark.svg" : "icon.svg");
  }
  syncTheme();
  themeBtn.addEventListener("click", () => {
    const next = isDark() ? "light" : "dark";
    root.dataset.theme = next;
    store.set("beu:theme", next);
    syncTheme();
  });

  /* Instant semester switching — shows/hides pre-rendered HTML, no reload */
  let activeSem = 3;
  function showSemester(n) {
    activeSem = n;
    views.forEach((v) => { v.hidden = Number(v.dataset.sem) !== n; });
    tabs.forEach((t) => t.setAttribute("aria-pressed", String(Number(t.dataset.sem) === n)));
    results.hidden = true;
    store.set("beu:sem", String(n));
    const url = new URL(location.href);
    url.searchParams.set("sem", String(n));
    url.searchParams.delete("q");
    history.replaceState(null, "", url.pathname + url.search);
  }
  tabs.forEach((t) => t.addEventListener("click", () => {
    if (input.value) { input.value = ""; update(""); }
    showSemester(Number(t.dataset.sem));
    window.scrollTo(0, 0);
  }));
  document.getElementById("brand").addEventListener("click", (e) => {
    e.preventDefault();
    if (input.value) { input.value = ""; update(""); }
    showSemester(3);
    window.scrollTo(0, 0);
  });

  /* Search across all semesters */
  function matches(tokens, haystack, sem) {
    return tokens.every((t) => {
      const s = /^sem(ester)?[- ]?([1-8])$/.exec(t);
      if (s) return String(sem) === s[2];
      if (t.length > 3) return haystack.includes(t);
      return new RegExp("(^|[^a-z0-9])" + t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "([^a-z0-9]|$)").test(haystack);
    });
  }
  function renderSubject(subj, sem, docsByCat, count) {
    const groups = CATS.map(([key, label, icon]) => {
      const docs = docsByCat[key] || [];
      if (!docs.length) return "";
      const files = docs.map((d) =>
        `<li><a class="file-open" href="${esc(d.p)}" target="_blank" rel="noopener" aria-label="Open ${esc(d.t)}, ${esc(d.s)} (new tab)" title="Open ${esc(d.t)} · ${esc(d.s)}">` +
        `<span class="file-icon">${d.img ? ICONS.image : ICONS.file}</span><span class="file-name">${esc(d.t)}</span>` +
        `<span class="file-size">${esc(d.s)}</span><span class="file-type">${d.e === "PDF" ? "" : d.e}</span></a>` +
        `<a class="file-dl" href="${esc(d.p)}" download aria-label="Download ${esc(d.t)}" title="Download ${esc(d.t)}">${ICONS.download}</a></li>`
      ).join("");
      return `<div class="group" data-cat="${key}"><div class="group-label">${ICONS[icon]}<span>${label}</span><span class="group-count">${docs.length}</span></div><ul class="files">${files}</ul></div>`;
    }).join("");
    return `<section class="subject"><div class="subject-head"><span class="sem-tag">Sem ${sem}</span>` +
      `<span class="code">${esc(subj.code)}</span><h3>${esc(subj.name)}</h3>` +
      `<span class="subject-count">${count} ${count === 1 ? "file" : "files"}</span></div>${groups}</section>`;
  }
  function search(query) {
    const q = query.trim().toLowerCase();
    if (!q) {
      results.hidden = true;
      document.getElementById("search-status").textContent = "";
      views.forEach((v) => { v.hidden = Number(v.dataset.sem) !== activeSem; });
      return;
    }
    const CAT_WORDS = {
      notes: ["notes", "note", "class"],
      midsem: ["midsem", "midsems", "midsemester", "mid"],
      pyqs: ["pyq", "pyqs", "previous", "year", "question", "questions", "paper", "papers"],
    };
    const tokens = [], wantedCats = new Set();
    for (const t of q.split(/\s+/).filter(Boolean)) {
      const cat = Object.keys(CAT_WORDS).find((k) => CAT_WORDS[k].includes(t));
      if (cat) wantedCats.add(cat); else tokens.push(t);
    }
    const activeCats = wantedCats.size ? CATS.filter(([k]) => wantedCats.has(k)) : CATS;
    let cards = "", subjects = 0, files = 0;
    for (let n = 1; n <= 8; n++) {
      for (const subj of data.semesters[String(n)].subjects) {
        const subjectHay = [subj.name, subj.code, ...subj.aliases].join(" ").toLowerCase();
        const subjectHit = matches(tokens, subjectHay + " sem " + n, n);
        const byCat = {};
        let count = 0;
        for (const [key] of activeCats) {
          byCat[key] = subjectHit ? subj.rows[key] : subj.rows[key].filter((d) => matches(tokens, (d.t + " " + d.e).toLowerCase(), n));
          count += byCat[key].length;
        }
        if (!count) continue;
        subjects++; files += count;
        cards += renderSubject(subj, n, byCat, count);
      }
    }
    const countText = `${subjects} ${subjects === 1 ? "subject" : "subjects"} · ${files} ${files === 1 ? "file" : "files"}`;
    const head = `<div class="panel-head"><h2>Search results</h2><span class="panel-meta">${countText}</span></div>`;
    results.innerHTML = cards ? head + cards : head + `<p class="no-match">No matches for “${esc(query.trim())}”. Try DSA, OS, UHV or OOP.</p>`;
    views.forEach((v) => { v.hidden = true; });
    results.hidden = false;
    document.getElementById("search-status").textContent = `Search results: ${countText}`;
  }
  function update(value) {
    searchWrap.classList.toggle("has-value", value.length > 0);
    clearBtn.hidden = !value.length;
    search(value);
  }
  input.addEventListener("input", () => update(input.value));
  clearBtn.addEventListener("click", () => { input.value = ""; update(""); input.focus(); });
  input.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { e.preventDefault(); if (input.value) { input.value = ""; update(""); } else input.blur(); }
  });
  document.addEventListener("keydown", (e) => {
    if (e.key !== "/" || e.metaKey || e.ctrlKey || e.altKey) return;
    const t = e.target;
    if (t instanceof HTMLElement && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
    e.preventDefault(); input.focus(); input.select();
  });

  /* Restore last visited semester; support ?sem=N and ?q= */
  const params = new URLSearchParams(location.search);
  const saved = Number(store.get("beu:sem"));
  const wanted = Number(params.get("sem"));
  showSemester(wanted >= 1 && wanted <= 8 ? wanted : (saved >= 1 && saved <= 8 ? saved : 3));
  const initialQ = params.get("q") || "";
  if (initialQ) { input.value = initialQ; update(initialQ); }
})();
