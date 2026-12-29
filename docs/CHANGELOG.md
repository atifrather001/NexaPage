# Changelog

## 0.3.3 — New app icon (test build)

- New app icon: an Urdu page with a fountain pen on blue, with the NexaPage name. It shows in the taskbar, the Dock, the installer and the app window. Nothing else has changed.

## 0.3.2 — Check for Updates (test build)

- Check for Updates in the NexaPage menu (Help on Windows) and in About. One click looks up the newest release, downloads the installer for your computer, checks that the file is intact and opens it. You finish the install: on a Mac, drag NexaPage into Applications; on Windows, follow the installer. NexaPage contacts GitHub only when you click, and asks about unsaved documents before it quits.
- Version 0.3.1 and older don't have this button, so update those by hand once.

## 0.3.1 — Format Painter (test build)

- Format Painter on the Home tab copies font, size, colours, bold, italic and underline to the next text you select or click. Click a paragraph without selecting, or select all of it, to copy its alignment, spacing, heading and list style too. Double-click the button to paint several places; Esc stops.
- Copy and paste formatting with Ctrl/Command+Shift+C and Ctrl/Command+Shift+V, also between open documents.

## 0.3.0 — Whole-sentence Roman Urdu, Word-style lists and Urdu typesetting tools (test build)

- Convert every Roman word that has a good Urdu reading as you type, not only the reviewed vocabulary. A new offline statistical reader learns how Urdu letters are written in Roman from the bundled lexicons and ranks real Urdu words with word frequency and sentence context. Settings can return to reviewed words only.
- Press Backspace straight after a conversion to bring the typed word back; the next Space then leaves it in English letters. Words in capitals, links and words without an Urdu reading are never changed.
- Read set phrases and izafat together: assalam o alaikum, barah karam, wazir e azam, tareekh-e-pakistan, dil-o-jaan. Selected text may also use Rekhta's transliteration signs (ñ, KH, .D).
- Review → Convert whole document to Urdu; conversions keep bold, colours, lists and tables.
- Word-style lists: bullets, circles, squares, checklists, six numbering styles including Urdu numbers (۱۔) and Urdu letters (ا۔), and multilevel numbering. Tab and Shift+Tab change level, Enter on an empty item ends the list, "1. " or "* " starts one, and numbering can restart, continue or start at any value.
- New Urdu tab: aerab, Islamic signs, kashida for Naskh fonts, word spacing, two poetry layouts, Urdu/English digits, and clean-up of pasted Urdu.
- Shift+Enter starts a new line inside a paragraph or list item.
- Fix list styles and starting numbers being lost when a document was saved and reopened.

## 0.2.5 — Expanded offline Roman Urdu vocabulary and contextual ranking (test build)

- Preview text colour and highlighting directly on selected text while hovering over palette swatches or adjusting custom colours; commit only the chosen colour. The applied colour remains visible without losing the selection, and Cancel leaves formatting and undo history untouched.

- Rank Roman Urdu alternatives with a compact offline Urdu language model trained on six million Urdu tokens. Commit only confident choices; remember ambiguous selections in similar contexts, with Settings controls to disable ranking and clear those choices.
- Use following words when revisiting or converting existing text, as well as preceding words while typing. No cloud service or model download required.
- Bundle 85,252 distinct normalized Urdu–Roman pairs from separately licensed, filtered Aksharantar data; approximately 88,000 distinct Roman forms with curated entries.
- Rank exact attested and filtered mined pairs before broad phonetic guesses; suggest rather than silently convert unvetted words. Support conservative repeated-vowel variants.
- Add everyday family names and common particles: khaala/khala, khaloo, mamu, phuphi, ne/nay/ney and taraf/tareef.
- Ambiguous taref and naye offer meaningful alternatives. The naye ranking considers surrounding words, requests explicit choice when uncertain, and does not permanently learn one meaning.
- Correct tek/tak vs teek (تک / ٹھیک), and generate reviewed forms for bakshna / bakhshna (بخشنا), including bakshay / bakhshay (بخشے). Add abba (ابا).
- Regression tests for expanded data, ambiguous candidates, startup typing, and real user sentences.

## 0.2.4 — Print and rich text colours

- Dedicated Print and Print preview buttons in the Home Document group, alongside PDF export. Native printer selection and Ctrl/Command+P remain available.
- Text colour and Highlight palettes in Home, with named swatches, custom colours, and independent reset actions. Formatting survives .nxp document round trips and PDF printing.
- Compact two-row Home controls keep printing and formatting visible on smaller desktop windows.
- Regression coverage for palette actions, colour resets, round-trip persistence, native print and preview routing, and PDF rendering.
- Mac release verification also waits for the Windows Setup.exe; document the outstanding Apple notarization requirement.

## Installer packaging update (0.2.3)

- Native Windows Setup.exe alongside the portable ZIP; Start Menu shortcut,
  optional desktop shortcut, per-user installation and Windows uninstall.
- Installer jobs test the installed application, upgrade and uninstall without
  deleting unrelated user files. Backfill uses the verified published ZIP.

## 0.2.3 — Workspace themes and Roman Urdu correction

- Recognises informal nasal verb forms including ayong → آؤں and ayonga → آؤں گا.
- Revisit a missed Roman Urdu word by selecting or clicking it; the candidate
  bar and right-click menu offer replacements without adding unwanted spaces.
- Tab chooses the first suggestion; numbered buttons and Command/Ctrl+1–4
  provide keyboard access to every visible suggestion.
- One-edit suggestions for mistyped curated Roman words; ambiguous matches
  are never silently replaced.
- Eight coordinated palettes with live theme gallery, preview/cancel, saved
  preference and independent document colours; old Dark/Light settings migrate.

## 0.2.2 — Roman Urdu inflections

- Fixed the everyday spellings rahay → رہے and milnay → ملنے, including
  Space, punctuation and Enter commits and the live candidate strip.
- Generate reviewed Urdu verb forms and alternate Roman endings from known
  roots; distinguish gender, oblique infinitives and common future particles.
- More than 6,000 curated and rule-derived Roman spellings, available even
  while the larger spelling dictionary loads.
- Unvetted phonetic matches remain suggestions rather than automatic changes.
- Added regression tests for whole sentences, alternate endings, startup
  input, candidate selection and preservation of unfamiliar words.
- Still an offline word-based transliterator, not a contextual language model.

## 0.2.1 — Urdu language and interface refinement

- Roman Urdu becomes the default on first upgrade from the old phonetic default.
  Explicitly selecting Urdu phonetic after upgrade is remembered.
- Reuses curated Nexanasikh vocabulary; expanded variant mappings and ranked
  offline phonetic search. Live candidates, click/Tab selection and personal
  preference learning; uncertain words remain unchanged on Space.
- More than 107,000 normalized dictionary entries, ranked spelling suggestions,
  live view-only underlines, review panel, right-click corrections, Ignore/Add word,
  optional conservative typo autocorrection with Undo.
- New Review ribbon, redesigned icon actions, document paper preview, page
  shadows, richer visual template picker and input guidance.
- 21 automated tests including transliteration, Urdu issues, Unicode offsets,
  non-destructive proofing, correction, private dictionary and mode migration.
- Automated build verification uses isolated settings and recovery directories,
  avoids blocking modal-dialog tests, and enforces timeouts on macOS checks.
- The spelling dictionary is not a full contextual grammar checker.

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
