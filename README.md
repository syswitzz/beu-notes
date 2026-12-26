# BEU Notes

A static, zero-backend archive of notes, midsems, and previous year questions for BEU students. One `index.html`, no Node, no framework, no runtime file-list fetch — file sizes and counts are stamped at build time and rendered client-side from an embedded JSON manifest.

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

`build.py` uses only the Python standard library and writes a single `index.html` with the embedded manifest. Commit it; GitHub Pages serves it as-is via `.nojekyll`.

## Contribute button

Set `CONTRIBUTE_URL` at the top of `build.py` to your Google Form link, then run `python3 build.py`. The value is stored in the manifest's `contribute` field and read by `app.js`.

## Features

- **Swiss-minimal technical design:** warm off-white / sharp 1px borders / zero drop shadows, 3-column subject coverage on desktop, 2-column on tablet, 1-column on phones.
- **Phone-first:** 2×2 semester grid, 16px search input (no iOS auto-zoom), 44px touch targets, safe-area padding, 2-line file rows, full-height subject view with native Back support, and `/` search shortcut on desktop.
- **One page, no reloads:** hash routes (`#sem-1`, `#sem-1/phy`) with pushState + `popstate` / `hashchange`, so Android Back and iOS edge swipe close the subject view.
- **Subject coverage:** code, full name, live Notes / Midsem / PYQ counts, proportional stacked bar, largest file size, and a contextual "missing material" contribute card.
- **File safety:** `PDF` vs tinted `JPG` badges, formatted sizes, and an amber `Large · XX MB` warning for files ≥ 10 MB; Open and Download actions.
- **Search & recents:** instant cross-semester search (debounced), plus up to 3 `Recently viewed` pills persisted in `localStorage` once you open a file.
- **Theme:** light by default, optional dark mode saved in `localStorage` with an inline `<head>` script to prevent theme flash.
- **Offline support:** `sw.js` caches the page shell (`index.html`, `styles.css`, `app.js`, and `assets/` icons) and any PDF/JPG you have opened.

## Local preview

```sh
python3 -m http.server 8000
# open http://localhost:8000/
```

Serving over HTTP (rather than `file://`) lets the service worker register.
