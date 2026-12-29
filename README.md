# NexaPage

**[Download NexaPage](https://atifrather001.github.io/NexaPage/)**

NexaPage is a free, open source Urdu word processor for Mac (Apple silicon) and Windows. Type Roman Urdu
on any keyboard and get Urdu script in Nastaliq, check your Urdu spelling offline, and print or save as PDF.
It handles Arabic and English in the same document.

It's an independent, Unicode-first desktop app from NexaSecure Cloud and AI Inc., inspired by the needs of
Urdu publishers. It isn't an InPage clone.

NexaPage 0.3.3 is the Urdu language and publishing workspace development preview.

![NexaPage live Urdu transliteration and proofreading](docs/screenshots/urdu-proofing-v0.2.1.png)

The example intentionally contains two misspellings to demonstrate the proofing panel.

[View About screen](docs/screenshots/about.png) · [See the current InPage feature comparison](docs/FEATURE_MATRIX.md).

## What works in this preview

- Redesigned ribbon (Home, Insert, Layout, Review, View), navigation and live heading outline,
  search with match count, page properties, rulers and non-destructive 25–250% zoom.
- Editable Urdu letter, Urdu article and English report templates; paragraph styles,
  line spacing, A3/B5 paper options and individually configurable margins.
- Native Qt 6 editor with Unicode contextual shaping and mixed RTL/LTR paragraphs.
- Bundled Noto Nastaliq Urdu and Noto Naskh Arabic regular/bold fonts, installed
  system fonts, and app-local TTF/OTF import.
- System input, NexaPage Urdu phonetic mapping, Arabic keyboard and an offline
  Roman Urdu engine with nearly 88,000 distinct input spellings, phonetic
  dictionary lookup, context-aware candidate ranking, and a personal dictionary.
  Uncertain words remain as typed unless a suggestion is selected. No physical
  Urdu keyboard is required.
- Offline Urdu proofing against more than 107,000 normalized lexical entries.
  Red spelling underlines are view-only; Review lets you replace, ignore, or add
  words. Optional common-typo autocorrection is disabled by default.
- Refined ribbon icons, print-area diagram, page elevation and template gallery.
- On-screen character keyboard with shift characters, document tabs, font family,
  point size, bold, italic, underline, foreground/highlight, lists, alignment,
  paragraph direction, proportional line spacing, zoom, images and tables.
- Find/replace, undo/redo, selection, clipboard, UTF-8 text and HTML import/export,
  native .nxp documents, recovery snapshots, paper size, orientation, print preview,
  PDF export and native printing.
- Local settings, eight coordinated workspace colour themes with live previews, approved icon, top-right Settings and About
  with live Qt, Python, OS and architecture diagnostics.
- No accounts, analytics, or AI requirements. NexaPage goes online only when you
  click Check for Updates, to look up and download the newest release from GitHub.

NexaPage **does not yet** provide a full InPage feature set. The current editing
surface is a continuous document; accurate pagination is applied for print/PDF.
The ruler-scaled writing sheet is not a full multi-page layout engine; use
Print Preview to see page breaks. Existing .nxp files open unchanged. Documents
with independently specified margins or new paper sizes use .nxp version 2, which
requires NexaPage 0.2.0 or newer.

Advanced Nastaliq justification, a publishing layout engine, frames, master pages,
DOCX/ODT, InPage import, CMYK, contextual grammar/style correction and AI are roadmap work.
The initial spelling engine is dictionary-based: proper names, uncommon words
and grammatical errors may be missed or require review.

## Try from source

Python 3.12 is recommended. The Qt application uses PySide6-Essentials, not a web
view. Install Python from python.org or your trusted package manager.

macOS Apple Silicon (in your native Terminal):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

Windows (PowerShell; activation is optional):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## How to type Urdu

The default is **Roman Urdu**. Type Roman Urdu words normally and press Space
or punctuation to commit a confident candidate. Examples:

| Roman input | Urdu output |
| --- | --- |
| kal mausam saaf hoga | کل موسم صاف ہوگا |
| aaj mausam kaisa rahay ga | آج موسم کیسا رہے گا |
| kal mein aap ke ghar ayong ga | کل میں آپ کے گھر آؤں گا |
| mein aap se milnay aa raha hoon | میں آپ سے ملنے آ رہا ہوں |
| hum likhtay hain aur parhtay hain | ہم لکھتے ہیں اور پڑھتے ہیں |
| aap kaisay hain | آپ کیسے ہیں |
| mein aaj urdu likhna seekh raha hoon | میں آج اردو لکھنا سیکھ رہا ہوں |
| mujhy urdu likhni hy | مجھے اردو لکھنی ہے |
| bht shukria | بہت شکریہ |

Common endings such as `-ne/-nay/-ney` and `-te/-tay/-tey` now map to
Urdu inflections while `-i/-ee` remains distinct. Unvetted phonetic dictionary
matches and one-edit spelling suggestions require a manual selection. Select
or click an existing Roman word to reopen its suggestions and replace it in place.

Use the live candidate buttons (or Tab to explicitly choose the first suggestion,
Command+1–4 on macOS / Ctrl+1–4 on Windows to choose any numbered suggestion)
to accept alternative or approximate spellings, which NexaPage remembers locally.
**Keep English** leaves the current word as Latin text, and Backspace straight after a conversion brings the typed word back. Words without a good Urdu reading stay as typed. To convert only reviewed vocabulary, turn off **Convert every word that has an Urdu reading** in Settings. Select existing Roman text and choose Review → Convert
selection to convert confident words in the selection (plain text replacement).
Use **Urdu phonetic** for direct character-by-character keyboard mapping, or
**System / English** for the operating system's input method. Choose Keyboard to
see the layout.

## Workspace colour themes

Open **View → Colour themes…** for eight previewable palettes, or choose a
theme from **Settings → Appearance**. The ribbon, side panels, controls, icons
and rulers change together. Document colours and print/PDF output remain
unchanged. Cancel restores the previously selected theme.

![NexaPage colour-theme gallery](docs/screenshots/theme-gallery-v0.2.3.png)

[View Emerald Aurora in the full editor](docs/screenshots/emerald-aurora-v0.2.3.png).

## Urdu spelling and word correction

In the left sidebar choose **Proofing**, or Review → Check spelling.
Red underlines flag possible errors. Select a listed word (or right-click an
underlined word) and choose a replacement, Ignore, or Add word. Your personal
dictionary is stored on your device. The optional **Auto-correct common typos**
setting replaces only curated typos at word boundaries, with Undo available.
It is off by default. The proofing engine is paused in Arabic input mode.

The native spelling dictionary, frequency list, and Nexanasikh vocabulary are
separate licensed data resources documented in
[nexapage/assets/language/NOTICE.md](nexapage/assets/language/NOTICE.md).

## Lists and Urdu typesetting (0.3.0)

Home → Lists has bullets, checklists, numbering and multilevel lists, including
Urdu numbers (۱۔) and letters (ا۔). Tab and Shift+Tab change an item's level,
Enter on an empty item leaves the list, and typing `1. ` or `* ` starts one.
The Urdu tab adds aerab, Islamic signs, kashida, word spacing, poetry layouts,
digit conversion and clean-up of pasted text. Kashida needs a font that supports
it, such as Noto Naskh Arabic; Noto Nastaliq Urdu does not stretch.

## Expanded offline Roman Urdu lexicon and context ranking (0.2.5)

Nearly 88,000 distinct Roman input spellings are available across the curated
vocabulary and expanded Aksharantar candidate data (85,252 normalized pairs before
runtime exclusions). The additional pairs are suggestion-based; they do not
change the spelling dictionary. Curated and personal entries still commit on
Space when confident. The language engine loads in the background.

The context model ranks candidates using 78,002 bigrams and 38,171 trigrams
derived from over six million Urdu Wikipedia tokens. It uses preceding words
while typing and may also use following words when revisiting an existing Roman
word or converting a selection. Strong evidence can commit a candidate on Space;
uncertain alternatives remain available via Tab or Command/Ctrl+1–4.

Examples: informal `taref` can mean طرف, تعریف or تعارف; `naye` can mean نے
or نئے; `sher` can mean شیر or شعر. Context-aware choices can be remembered
locally for similar surroundings without replacing every use of the same Roman
spelling. Settings lets you disable context ranking and clear remembered
context choices. No Internet connection, account, API key or downloaded model
is needed after installation. The model is a small statistical ranker, not a
general neural language model, grammar checker or guarantee of correct output.

See [evaluation](docs/CONTEXT_EVALUATION.md) for benchmark details and
[language data notices](nexapage/assets/language/NOTICE.md) for data licenses.

## Print and document colours

The Home ribbon now includes **Print**, **Print preview**, and **PDF** in the
Document group. Print opens the native printer dialog (Ctrl+P on Windows,
Command+P on macOS); Print preview reviews pagination. You can also print using
the File menu. The Font group contains **Text colour** and **Highlight**
palettes with named swatches, custom colours, Default text colour, and
No highlight. Select Urdu, Arabic or English text and hover over a swatch
(or navigate to it with the keyboard) to preview the colour on the page.
Custom colour changes also preview live. Click a swatch or confirm the custom
dialog to apply it; closing without a choice leaves the document unchanged.
The applied colour remains visible while the range stays selected, with normal
selection styling restored on the next selection. You can also format the
caret to apply the colour while typing. The formatting is saved with the
document and included in PDF and print output.

## Download NexaPage

[Latest public release](https://github.com/atifrather001/NexaPage/releases/latest)
— choose the Apple Silicon DMG or Windows x64 Setup installer (a portable ZIP
is also provided). The Windows setup installs to your current user's Programs
folder and creates a Start Menu shortcut, optional desktop shortcut, and
Windows Settings uninstall registration. Setup and app remain unsigned
development builds.

## Build Windows x64 on GitHub

The source includes `.github/workflows/windows.yml`. A push to main or a manual
workflow run creates both a Windows x64 Setup.exe and portable ZIP in Actions artifacts. Tags
matching `v0.3.3` (the application version) create a draft release containing
the tested installer and ZIP with SHA-256 checksums. Do not publish a draft before completing
[release checks](docs/RELEASE_CHECKLIST.md).

Windows ARM64 packaging is a separate future validation task.

## Build macOS on your Mac Studio

Use native arm64 Python 3.12 (no Rosetta). From the repository directory:

```bash
bash scripts/build_macos.sh
```

This installs pinned build dependencies in an isolated virtual environment,
runs tests, builds a native arm64 application with PyInstaller, smoke-tests
the packaged executable, and creates a drag-to-Applications DMG. The output is
`dist/NexaPage-0.3.3-macOS-arm64.dmg`. It is a local development build,
not a Developer ID-signed or notarized production release. macOS Gatekeeper
may block its first launch. Obtain the installer from the official release and
verify its SHA-256 checksum. See [Apple’s guidance for safely opening apps](https://support.apple.com/en-us/102445).
Developer ID signing and Apple notarization remain pending an Apple Developer
Program membership. Do not disable Gatekeeper globally.

### Prepare the combined GitHub release on Mac Studio

With the GitHub CLI installed and authenticated as a repository maintainer, pull
the latest source and run:

```bash
git pull --ff-only
bash scripts/release_macos.sh
```

The script builds and smoke-tests the native Apple Silicon application, verifies
the disk image, writes a SHA-256 checksum, pushes the matching version tag to
trigger the Windows build, and attaches the Mac installer to the resulting
**draft release**. It checks the source commit and never moves a tag,
overwrites release assets, or publishes a draft. If the GitHub upload or Windows
workflow is interrupted, retry the verified package with:

```bash
bash scripts/release_macos.sh --upload-only
```

Install the GitHub CLI if needed (Homebrew: `brew install gh`) and sign in using
`gh auth login --hostname github.com --web --git-protocol https`. A public binary
release still requires the platform and licensing review in
[the release checklist](docs/RELEASE_CHECKLIST.md).

## Tests

```bash
python -m unittest discover -s tests -v
python main.py --smoke-test
```

The tests cover input mappings, Roman Urdu, rich Unicode round-trips, malformed
archives, restricted external document resources, image embedding, PDF creation,
tabs, settings, About, real canvas typing, non-destructive zoom, heading outlines,
asymmetric margins, format compatibility, live Urdu candidates, complete phrase input,
UTF-16-safe proofreading, correction/undo, personal dictionary and input-mode migration. Test with real long Urdu manuscripts before release.

## Project structure

- `nexapage/app.py`: native UI, editor, input handling, document views, export
- `nexapage/workspace.py`: page-scaled editor surface and rulers
- `nexapage/document.py`: bounded versioned .nxp format; atomic writes; HTML sanitization
- `nexapage/keyboard.py`: offline direct-key input mappings and starter lexicon
- `nexapage/translit.py`: offline statistical Roman Urdu reader
- `nexapage/lists.py`: list styles, levels and numbering
- `nexapage/inpage.py`: Urdu typesetting text tools
- `nexapage/urdu.py`: ranked local Roman Urdu input and spelling checks
- `nexapage/context_model.py`: bundled statistical phrase ranking
- `nexapage/ui.py`: original ribbon icons and paper preview
- `nexapage/assets/language/`: separately licensed lexical data and notices
- `nexapage/assets/`: approved brand icon, bundled fonts and notices
- `tests/`: automated tests
- `scripts/`: native package builders
- `docs/`: roadmap and release checklist

## Licensing

NexaPage's original source is released under the MIT License. It is free to use,
modify and redistribute under that license. Qt/PySide6, the bundled fonts, and Urdu lexical data
have separate terms, as described in `nexapage/assets/THIRD_PARTY_NOTICES.txt`.
