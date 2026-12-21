# Changelog

## 0.2.0 — Publishing workspace preview

- New dark and light ribbon workspace with navigation, live heading outline,
  search match counts and a scrollable page/paragraph inspector.
- Paper-scaled continuous editor canvas with centimetre rulers, fit width and
  non-destructive 25–250% zoom; page orientation and individual margins.
- Urdu article, Urdu letter and English report templates; paragraph styles,
  proportional spacing, special characters, improved on-screen keyboard.
- Hundreds of common offline Roman Urdu spellings and an editable local
  dictionary. Unknown spellings are not automatically guessed.
- Printing and PDF rendering paginate a cloned document using the chosen
  printable rectangle, without adding implicit extra document margins.
- Native format v2 for independent margins / A3 and B5; v1 documents remain
  readable. Ordinary original-size documents without individual margins still
  save as v1.
- 14 automated regression tests, including real input through the page canvas,
  outline navigation, search, zoom, printable output and both document versions.

This is a development preview, not a full desktop publishing layout engine.
True visual page breaks, frames/columns, advanced Nastaliq justification,
DOCX/ODT and legacy InPage import are not yet available. Native Windows
and Apple Silicon package testing remains required before public release.

## 0.1.0 — Writer foundation

Native Unicode editing, bundled fonts, local input methods, native documents,
image/table support, file import/export, printing, themes and recovery.
