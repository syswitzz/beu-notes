#!/usr/bin/env python3
"""Build the single-file static BEU Notes site.

Scans notes/, midsem/, pyqs/, computes sizes and counts, and writes one
index.html with all eight semesters pre-rendered. No Node, no backend,
no runtime fetch. Add a PDF and run `python3 build.py`.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent

# Replace with your Google Form URL, then run `python3 build.py`.
CONTRIBUTE_URL = "https://forms.gle/REPLACE_WITH_YOUR_GOOGLE_FORM_URL"
DEFAULT_SEM = 3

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
    "book": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2Z"/></svg>',
    "clipboard": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M9 12h6M9 16h4"/></svg>',
    "stack": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 3h9a2 2 0 0 1 2 2v11"/><path d="M16 7H6a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2Z"/><path d="M9 13h4M9 17h7"/></svg>',
    "file": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/><path d="M14 2v6h6"/></svg>',
    "image": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9.5" r="1.5"/><path d="m21 15-5-5L5 21"/></svg>',
    "download": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12m0 0-4-4m4 4 4-4M5 21h14"/></svg>',
    "search": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
    "upload": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 16V4m0 0L8 8m4-4 4 4M5 20h14"/></svg>',
    "sun": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 1.4M2 12h2m16 0h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>',
    "moon": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/></svg>',
    "rows": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
    "grid": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg>',
}


def e(value: str) -> str:
    return html.escape(str(value), quote=True)


def fmt_size(nbytes: int) -> str:
    if nbytes < 1024:
        return f"{nbytes} B"
    kb = nbytes / 1024
    return f"{kb:.0f} KB" if kb < 1024 else f"{kb / 1024:.1f} MB"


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
    return title_case(re.sub(r"[-_]+", " ", text).strip()) or "Untitled"


def natural_key(text: str) -> tuple:
    return tuple(int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", text))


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
                        "b": size,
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
            for docs in subj["rows"].values():
                for d in docs:
                    del d["b"]
    total_bytes = sum(s["bytes"] for s in library.values())
    for sem in library.values():
        del sem["bytes"]

    return {
        "files": sum(s["files"] for s in library.values()),
        "size": fmt_size(total_bytes),
        "contribute": CONTRIBUTE_URL,
        "semesters": library,
    }


def render_files(docs: list) -> str:
    items = []
    for d in docs:
        href = e(d["p"])
        title = e(d["t"])
        icon = S["image"] if d["img"] else S["file"]
        items.append(
            f'<li><a class="file-open" href="{href}" target="_blank" rel="noopener" '
            f'aria-label="Open {title}, {e(d["s"])} (new tab)" title="Open {title} · {e(d["s"])}">'
            f'<span class="file-icon">{icon}</span><span class="file-name">{title}</span>'
            f'<span class="file-size">{e(d["s"])}</span><span class="file-type">{"" if d["e"] == "PDF" else d["e"]}</span></a>'
            f'<a class="file-dl" href="{href}" download aria-label="Download {title}" title="Download {title}">{S["download"]}</a></li>'
        )
    return '<ul class="files">' + "".join(items) + "</ul>"


def render_group(docs: list, cat: str, label: str, icon: str) -> str:
    return (f'<div class="group" data-cat="{cat}"><div class="group-label">{S[icon]}'
            f'<span>{label}</span><span class="group-count">{len(docs)}</span></div>'
            f'{render_files(docs)}</div>')


def render_subject(subject: dict, sem_badge: int = 0, docs_override: dict | None = None) -> str:
    badge = f'<span class="sem-tag">Sem {sem_badge}</span>' if sem_badge else ""
    rows = subject["rows"] if docs_override is None else docs_override
    groups = "".join(render_group(rows[cat], cat, label, icon) for cat, label, icon in CATEGORIES if rows[cat])
    count = sum(len(v) for v in rows.values())
    return (f'<section class="subject" aria-label="{e(subject["name"])}">'
            f'<div class="subject-head">{badge}<span class="code">{e(subject["code"])}</span>'
            f'<h3>{e(subject["name"])}</h3><span class="subject-count">{count} {"file" if count == 1 else "files"}</span></div>'
            f'{groups}</section>')


def render_semester(n: int, sem: dict) -> str:
    hidden = "" if n == DEFAULT_SEM else " hidden"
    if sem["subjects"]:
        content = (
            f'<div class="panel-head"><h2>Semester {n}</h2>'
            f'<span class="panel-meta">{sem["files"]} files · {sem["size"]}</span></div>'
            + "".join(render_subject(s) for s in sem["subjects"])
        )
    else:
        content = (f'<div class="panel-head"><h2>Semester {n}</h2>'
                   f'<span class="panel-meta">No materials yet</span></div>'
                   f'<p class="empty">Nothing uploaded for Semester {n} yet. '
                   f'<a href="{e(CONTRIBUTE_URL)}" target="_blank" rel="noopener">Contribute a file</a>.</p>')
    return f'<div class="sem-view" data-sem="{n}"{hidden}>{content}</div>'


def main() -> None:
    data = scan()
    contribute = e(data["contribute"])
    tabs = "".join(
        f'<button type="button" class="sem-tab{" is-empty" if not data["semesters"][str(n)]["files"] else ""}"'
        f' data-sem="{n}" aria-pressed="{n == DEFAULT_SEM}"'
        f' title="Semester {n}: {data["semesters"][str(n)]["files"] or "no"} files">'
        f'<span class="sem-name">Sem {n}</span>'
        f'<span class="sem-count">{data["semesters"][str(n)]["files"]}</span></button>'
        for n in range(1, 9)
    )
    sems = "".join(render_semester(n, data["semesters"][str(n)]) for n in range(1, 9))
    payload = json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")

    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light">
  <meta name="theme-color" content="#fafafa">
  <meta name="description" content="Notes, midsems and previous year questions for BEU students. {data['files']} files, {data['size']}.">
  <title>BEU Notes · Notes, midsems &amp; PYQs</title>
  <link rel="icon" id="site-icon" type="image/svg+xml" href="icon.svg">
  <link rel="apple-touch-icon" id="apple-icon" href="apple-touch-icon.png">
  <script>try{{var d=document.documentElement,m=localStorage.getItem('beu:mode'),t=localStorage.getItem('beu:theme');if(m==='compact'||m==='comfortable')d.dataset.mode=m;else if(innerWidth<600)d.dataset.mode='compact';if(t==='dark'){{d.dataset.theme='dark';document.getElementById('site-icon').href='icon-dark.svg';document.getElementById('apple-icon').href='apple-touch-icon-dark.png'}}}}catch(e){{}}</script>
  <link rel="stylesheet" href="style.css">
  <script id="beu-data" type="application/json">{payload}</script>
  <script src="app.js" defer></script>
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
  <header class="site-header">
    <div class="wrap header-inner">
      <a class="brand" href="?sem={DEFAULT_SEM}" id="brand">
        <img class="brand-mark" id="brand-icon" src="icon.svg" alt="" width="22" height="22">
        <span>BEU Notes</span>
      </a>
      <div class="actions">
        <button type="button" class="btn" id="mode-toggle" title="Switch display density" aria-label="Switch display density">{S['rows']}<span class="btn-text"></span></button>
        <button type="button" class="btn" id="theme-toggle" title="Toggle dark mode" aria-label="Toggle dark mode">{S['moon']}<span class="btn-text"></span></button>
        <a class="btn btn-primary" href="{contribute}" target="_blank" rel="noopener" title="Contribute notes or PYQs" aria-label="Contribute notes or PYQs">{S['upload']}<span class="btn-text">Contribute</span></a>
      </div>
    </div>
  </header>

  <main id="main" class="wrap">
    <section class="hero">
      <h1>Notes, midsems &amp; PYQs</h1>
      <div class="search" id="search-wrap" role="search">
        {S['search']}
        <label class="sr-only" for="q">Search all semesters</label>
        <input id="q" type="search" placeholder="Search any semester, subject or file…" autocomplete="off" spellcheck="false">
        <kbd aria-hidden="true">/</kbd>
        <button type="button" class="search-clear" id="search-clear" aria-label="Clear search" hidden>&times;</button>
      </div>
    </section>

    <nav class="sem-rail" id="sem-bar" aria-label="Semesters">{tabs}</nav>

    <div class="panel">
      <div id="results" hidden></div>
      <p class="sr-only" id="search-status" aria-live="polite"></p>
      <div id="views">{sems}</div>
    </div>
  </main>

  <footer class="site-footer"><div class="wrap footer-inner"><span>BEU Notes · {data['files']} files · {data['size']}</span><span>Bihar Engineering University</span></div></footer>
  <script>if('serviceWorker' in navigator)addEventListener('load',function(){{navigator.serviceWorker.register('sw.js').catch(function(){{}})}})</script>
</body>
</html>
"""
    (ROOT / "index.html").write_text(page, encoding="utf-8")
    (ROOT / ".nojekyll").touch()
    print(f"Built index.html · {data['files']} files · {data['size']}")


if __name__ == "__main__":
    main()
