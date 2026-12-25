# BEU Notes

A static, zero-backend archive of notes, midsems, and previous year questions for BEU students. One `index.html`, no Node, no framework, no runtime file-list fetch — file sizes and counts are stamped at build time.

## Add PDFs

Drop PDFs (or JPG, PNG, WebP scans) into the matching folder:

```text
notes/semester-3/data-structures-and-algorithms/
midsem/semester-3/data-structures-and-algorithms/
pyqs/semester-3/data-structures-and-algorithms/
```

Then rebuild:

```sh
python3 build.py
```

`build.py` uses only the Python standard library and writes a single `index.html` with all eight semesters pre-rendered. Commit it; GitHub Pages serves it as-is via `.nojekyll`.

## Contribute button

Set `CONTRIBUTE_URL` at the top of `build.py` to your Google Form link, then run `python3 build.py`.

## Features

- **One page, no reloads:** semester buttons instantly show/hide pre-rendered sections; the URL stays clean with `?sem=3`. Last visited semester is remembered.
- **Grouped by subject:** code, full name, and file count, with clearly labelled, colour-coded **Notes / Midsem papers / Previous year questions** bands and every file visible — click to open, arrow to download.
- **`/` search:** searches all semesters at once, matching full names, short codes (`DSA`, `OS`, `UHV`, `OOP`/`OOPS`), document titles, `sem N`, and material types (`pyq`, `midsem`, `notes`).
- **Comfortable / compact:** one button switches between a spacious aligned list and a mobile-app-style icon grid with each file's name beneath it. Small screens start in compact mode until you choose; your choice is saved.
- **Light by default, optional dark:** light is always the default; dark is one tap away. Theme, display mode, and last semester are saved in `localStorage`.
- **Mobile-first:** 4×2 semester buttons, full-width file rows, 44px touch targets, 16px search input (no iOS zoom), safe-area padding.
- **Offline support:** `sw.js` caches the page shell and any PDF you have opened.

## Local preview

```sh
python3 -m http.server 8000
# open http://localhost:8000/?sem=3
```

Serving over HTTP (rather than `file://`) lets the service worker register.
