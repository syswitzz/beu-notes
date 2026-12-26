#!/usr/bin/env python3
"""Build the static BEU Notes site data manifest.

Scans notes/, midsem/, pyqs/, computes sizes and counts, and writes index.html
with the Swiss-minimal shell plus one embedded JSON manifest. No Node, no
backend, no runtime fetch. Add a PDF and run `python3 build.py`.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent

# Existing Google Form URL — preserve this value (currently the repo placeholder).
CONTRIBUTE_URL = "https://forms.gle/REPLACE_WITH_YOUR_GOOGLE_FORM_URL"
DEFAULT_SEM = 1

CATEGORIES = [
    ("notes", "Notes", "book"),
    ("midsem", "Midsem papers", "clipboard"),
    ("pyqs", "Previous year questions", "stack"),
]
DOC_TYPES = {".pdf": "PDF", ".jpg": "JPG", ".jpeg": "JPG", ".png": "PNG", ".webp": "WEBP"}

SUBJECT_META = {
    "basic-electronics": ("BEE", ["basic electronics engineering"]),
    "engineering-mathematics-i": ("MATH-1", ["math 1", "math1", "m1", "mathematics"]),
    "engineering-mathematics-ii": ("MATH-2", ["math 2", "math2", "m2", "mathematics"]),
    "engineering-physics": ("PHY", ["physics"]),
    "it-workshop": ("ITWP", ["it workshop"]),
    "programming-for-problem-solving": ("PPS", ["programming", "c programming"]),
    "communicative-english": ("ENG", ["english"]),
    "engineering-chemistry": ("CHEM", ["chemistry"]),
    "introduction-to-web-design": ("IWD", ["web design"]),
    "python-programming": ("PY", ["python"]),
    "data-structures-and-algorithms": ("DSA", ["data structures", "algorithms"]),
    "discrete-mathematics": ("DM", ["discrete math", "discrete maths"]),
    "digital-electronics": ("DE", ["digital", "digital logic"]),
    "operating-systems": ("OS", ["operating system"]),
    "oops-using-java": ("OOP", ["oops", "object oriented programming", "java"]),
    "universal-human-values": ("UHV", ["human values", "ethics"]),
}

ACRONYMS = {"beu", "bee", "dm", "de", "dsa", "oops", "oop", "os", "uhv", "pdf",
            "pyq", "pyqs", "itwp", "pps", "iwd", "math", "gce", "it", "ii", "i"}
MINOR_WORDS = {"a", "an", "and", "as", "at", "by", "for", "from", "in", "of",
               "on", "or", "the", "to", "using", "with"}

S = {
    "search": '<svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="square" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m20 20-4.4-4.4"/></svg>',
    "moon": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="square" stroke-linejoin="miter" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/></svg>',
    "upload": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="square" stroke-linejoin="miter" aria-hidden="true"><path d="M12 16V4m0 0L8 8m4-4 4 4M5 20h14"/></svg>',
}


def e(value: str) -> str:
    return html.escape(str(value), quote=True)


def fmt_size(nbytes: int) -> str:
    """Consistent 1024-based units: anything >= 1000 KB becomes 1-decimal MB."""
    if nbytes < 1024:
        return f"{nbytes} B"
    kb = nbytes / 1024
    return f"{kb:.0f} KB" if kb < 1000 else f"{kb / 1024:.1f} MB"


def title_case(text: str) -> str:
    out = []
    for i, word in enumerate(text.split()):
        low = word.lower()
        if low in ACRONYMS:
            out.append(low.upper())
        elif low in MINOR_WORDS and i > 0:
            out.append(low)
        elif re.search(r"[A-Z]", word):
            out.append(word)
        else:
            out.append(word.capitalize())
    return " ".join(out)


def pretty(folder_or_file: str, is_file: bool = False) -> str:
    text = Path(folder_or_file).stem if is_file else folder_or_file
    text = re.sub(r"[-_]+", " ", text).strip()
    text = re.sub(r"[!?]+$", "", text).strip()  # clean stray display punctuation
    return title_case(text) or "Untitled"


def natural_key(text: str) -> list[tuple[int, object]]:
    """Matches JS localeCompare(..., {numeric:true, sensitivity:'base'}):
    '1. Frame of Reference' < '1.1. Oscillations'; '2. Optics' < '2.1. LASER'.
    """
    key = []
    for part in re.findall(r"\d+|[^\d]", text.lower()):
        if part.isdigit():
            key.append((1, int(part)))
        else:
            # punctuation/whitespace < digits < letters, as in Intl localeCompare
            key.extend((2, ch) if ch.isalnum() else (0, ch) for ch in part)
    return key


def scan() -> dict:
    library = {str(n): {"files": 0, "bytes": 0, "subjects": {}} for n in range(1, 9)}
    for cat, _, _ in CATEGORIES:
        base = ROOT / cat
        if not base.is_dir():
            continue
        for sem_dir in sorted(base.iterdir()):
            m = re.fullmatch(r"semester-([1-8])", sem_dir.name)
            if not m or not sem_dir.is_dir():
                continue
            sem = library[m.group(1)]
            for subj_dir in sorted(sem_dir.iterdir()):
                if not subj_dir.is_dir():
                    continue
                slug = subj_dir.name
                name = pretty(slug)
                code, extra = SUBJECT_META.get(slug, ("".join(w[0].upper() for w in re.split(r"[-_\s]+", slug) if w), []))
                subject = sem["subjects"].setdefault(slug, {
                    "slug": slug, "name": name, "code": code,
                    "aliases": sorted(set(a.lower() for a in [slug.replace("-", " "), name.lower(), code.lower()] + extra)),
                    "rows": {c: [] for c, _, _ in CATEGORIES},
                })
                for path in sorted(subj_dir.iterdir()):
                    ext = path.suffix.lower()
                    if not path.is_file() or ext not in DOC_TYPES:
                        continue
                    size = path.stat().st_size
                    href = "/".join(quote(part, safe="") for part in path.relative_to(ROOT).parts)
                    doc = {
                        "t": pretty(path.name, is_file=True),
                        "s": fmt_size(size),
                        "b": size,  # exact bytes for dynamic totals, largest & size warnings
                        "p": href,
                        "e": DOC_TYPES[ext],
                        "img": DOC_TYPES[ext] != "PDF",
                    }
                    subject["rows"][cat].append(doc)
                    sem["files"] += 1
                    sem["bytes"] += size

    for sem in library.values():
        sem["size"] = fmt_size(sem["bytes"])
        sem["subjects"] = [sem["subjects"][k] for k in sorted(sem["subjects"], key=lambda k: natural_key(pretty(k)))]
        for subj in sem["subjects"]:
            for docs in subj["rows"].values():
                docs.sort(key=lambda d: natural_key(d["t"]))
            subj["files"] = sum(len(d) for d in subj["rows"].values())
            subj["size"] = fmt_size(sum(d["b"] for docs in subj["rows"].values() for d in docs))
    total_bytes = sum(s["bytes"] for s in library.values())
    for sem in library.values():
        del sem["bytes"]

    return {
        "files": sum(s["files"] for s in library.values()),
        "size": fmt_size(total_bytes),
        "contribute": CONTRIBUTE_URL,
        "semesters": library,
    }


def main() -> None:
    data = scan()
    contribute = e(data["contribute"])
    payload = json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")

    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="color-scheme" content="light dark">
  <meta name="theme-color" content="#F6F6F3">
  <meta name="description" content="Notes, midsems and previous year questions for BEU students. {data['files']} files, {data['size']}.">
  <title>BEU Notes · Notes, midsems &amp; PYQs</title>
  <link rel="icon" id="site-icon" type="image/svg+xml" href="assets/icon.svg">
  <link rel="apple-touch-icon" id="apple-icon" href="assets/apple-touch-icon.png">
  <!-- Prevent theme flash: apply saved preference before first paint -->
  <script>try{{var d=document.documentElement,t=localStorage.getItem('beu:theme');if(t==='dark'||t==='light')d.dataset.theme=t;if(d.dataset.theme==='dark'){{document.getElementById('site-icon').href='assets/icon-dark.svg';document.getElementById('apple-icon').href='assets/apple-touch-icon-dark.png';var m=document.querySelector('meta[name="theme-color"]');if(m)m.content='#0F0F0E'}}}}catch(e){{}}</script>
  <link rel="stylesheet" href="styles.css">
  <!-- EXISTING FILE MANIFEST: generated by build.py from notes/, midsem/, pyqs/ -->
  <script id="beu-data" type="application/json">{payload}</script>
  <script src="app.js" defer></script>
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>

  <header class="site-header">
    <div class="wrap header-inner">
      <a class="brand" href="#sem-{DEFAULT_SEM}" id="brand">
        <span class="brand-mark" aria-hidden="true">B</span><span>BEU Notes</span>
      </a>
      <div class="actions">
        <button type="button" class="btn theme-toggle" id="theme-toggle" title="Toggle dark mode" aria-label="Toggle dark mode">{S['moon']}<span class="btn-label">Dark</span></button>
        <a class="btn btn-hit" href="{contribute}" target="_blank" rel="noopener" title="Contribute notes or PYQs" aria-label="Contribute notes or PYQs"><span class="btn-face">{S['upload']}<span>Contribute</span></span></a>
      </div>
    </div>
  </header>

  <main id="main">
    <div class="wrap">
      <section class="search-section" id="search-section" role="search" aria-label="Search all semesters">
        <div class="search-wrap" id="search-wrap">
          {S['search']}
          <label class="sr-only" for="q">Search any subject, unit or PYQ</label>
          <input id="q" type="search" inputmode="search" enterkeyhint="search" autocomplete="off" spellcheck="false" placeholder="Search any subject, unit or PYQ...">
          <kbd class="search-kbd" aria-hidden="true">/</kbd>
          <button type="button" class="search-clear" id="search-clear" aria-label="Clear search" hidden>&times;</button>
        </div>
      </section>
      <div class="recent-strip" id="recent-strip" hidden aria-label="Recently viewed files"></div>
    </div>

    <div class="home-view" id="home-view">
      <div class="wrap">
        <nav class="sem-row" id="sem-row" aria-label="Semesters"></nav>
        <div class="section-head" id="section-head"></div>
        <div class="subject-grid" id="subject-grid"></div>
        <section class="results-view" id="results-view" aria-label="Search results" hidden></section>
      </div>
    </div>

    <section class="detail-view" id="detail-view" hidden aria-label="Subject files">
      <div class="detail-subheader">
        <div class="wrap">
          <div class="detail-subhead-row">
            <a class="back-btn" id="back-btn" href="#sem-{DEFAULT_SEM}"><span aria-hidden="true">←</span> <span>Sem {DEFAULT_SEM}</span></a>
            <span class="detail-subcode" id="detail-subcode"></span>
          </div>
          <div class="detail-filters" id="detail-filters" role="group" aria-label="Filter files by category"></div>
        </div>
      </div>
      <div class="wrap" id="detail-body"></div>
    </section>
  </main>

  <footer class="site-footer"><div class="wrap footer-inner" id="footer-inner"></div></footer>
  <div class="toast" id="toast" role="status" aria-live="polite" hidden></div>
  <p class="sr-only" id="search-status" aria-live="polite"></p>
  <script>if('serviceWorker' in navigator)addEventListener('load',function(){{navigator.serviceWorker.register('sw.js').catch(function(){{}})}})</script>
</body>
</html>
"""
    (ROOT / "index.html").write_text(page, encoding="utf-8")
    (ROOT / ".nojekyll").touch()
    print(f"Built index.html · {data['files']} files · {data['size']}")


if __name__ == "__main__":
    main()
