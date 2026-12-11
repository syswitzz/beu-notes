# BEU Notes

Semester-wise notes, midsems, and previous year question papers for BEU.

## Add PDFs

Drop PDFs (or JPG, PNG, and WebP scans) into the matching folder:

```text
notes/semester-3/discrete-mathematics/
midsem/semester-3/discrete-mathematics/
pyqs/semester-3/discrete-mathematics/
```

No build command is needed. GitHub Pages runs Jekyll on every push.
`library.json` lists the PDFs, and `script.js` turns the folder and file names
into display names in the browser:

```text
pyqs/semester-3/data-structures-and-algorithms/BEU 2025.pdf
  → Data Structures and Algorithms → BEU 2025
```

Long names with hyphens or underscores become readable automatically:

```text
notes/semester-3/operating-systems/unit-1_notes.pdf
  → Operating Systems → Unit 1 Notes
```

## Folders

- `notes/` — lecture notes
- `midsem/` — midsemester questions
- `pyqs/` — previous year questions

Each folder contains `semester-1` through `semester-8`, with subject folders
inside. Semester 3 subject folders are already set up for Discrete Mathematics,
Digital Electronics, Data Structures and Algorithms, Operating Systems, OOPS
Using Java, and Universal Human Values.

## Local preview

Opening `index.html` directly from disk will not load the file list, because
browsers block reading `library.json` from `file://`. Use a Jekyll preview
(GitHub Pages does this automatically) and serve the generated `_site` folder,
or serve the site with any static server after Jekyll has processed
`library.json`.
