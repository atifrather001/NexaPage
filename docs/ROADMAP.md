# NexaPage product roadmap

## Phase 1 — Writer foundation (0.1.0)
- [x] Qt 6 native desktop, Unicode and local-first documents.
- [x] Nastaliq and Naskh bundled font support; font selection/import.
- [x] Phonetic Urdu, Arabic, on-screen keyboard, starter transliteration.
- [x] Mixed-direction rich text, tabs, tables/images, settings and About.
- [x] PDF/printing, native file format, recovery, text/HTML interchange.
- [x] MIT source license; macOS arm64 and GitHub Windows x64 build scripts.
- [ ] Verify actual Mac Studio and Windows x64 package runs.
- [ ] Public release compliance, signing and hosted downloads.

## Phase 2 — Urdu writing correctness
- [ ] Typography fixtures with actual Urdu publishers: correct joining, ligature,
  diacritics, Nastaliq line height and overlap prevention.
- [ ] Keyboard layouts based on publicly documented standards; editable key maps,
  caps/dead keys and additional language layouts.
- [ ] Expanded Roman Urdu lexicon, language-aware candidate ranking, user dictionary,
  composition buffer and documented unknown-word behavior.
- [ ] Font fallback controls, font previews and glyph coverage.
- [ ] Styles, ruler, headers/footers, page numbers, section/page breaks, footnotes,
  endnotes, TOC, spell checking and language-aware find.

## Phase 3 — Publishing Studio
- [ ] Separate layout workspace, page canvas, accurate pagination and masters.
- [ ] Linked text frames, columns, facing pages, guides, layers, object tools,
  text wraps, shapes, rotations and newspaper templates.
- [ ] Dedicated shaping and line-breaking interface; evaluate HarfBuzz-level
  layout for precise Nastaliq justification and kashida placement.
- [ ] Prepress bleed/crop marks, CMYK workflows, font embedding policy and PDF/X.
  Validate with professional printers prior to making production claims.

## Phase 4 — Interoperability
- [ ] DOCX, ODT, RTF and EPUB fidelity tests and import/export.
- [ ] Investigate legal, documented conversions for .inp legacy InPage files;
  no full compatibility promise until actual evidence exists.
- [ ] Cross-platform print/font/layout fidelity and Windows ARM64 validation.

## Phase 5 — Optional AI
- [ ] Local-first optional transliteration, grammar, translation, OCR and dictation.
- [ ] Explicit opt-in providers, transparent data destinations, offline alternatives
  and no private document content sent outside the device without consent.

## Architecture decision
Use Qt 6 through PySide6 for the initial native prototype. Qt provides text shaping
and Unicode bidirectional rendering now; a dedicated C++/HarfBuzz publishing engine
remains a potential later addition rather than a claim that it is already built.
Separate the native format and input layer from the editor to support that migration.
