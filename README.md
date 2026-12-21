# NexaPage

**Free, open-source multilingual word processing.** An independent, Unicode-first
desktop application from NexaSecure Cloud and AI Inc., inspired by the needs of
Urdu publishers—not an InPage clone.

NexaPage 0.2.0 is the publishing workspace development preview.

![NexaPage mixed Urdu and English editor](docs/screenshots/workspace-v0.2.png)

[View About screen](docs/screenshots/about.png).

## What works in this preview

- Redesigned ribbon (Home, Insert, Layout, View), navigation and live heading outline,
  search with match count, page properties, rulers and non-destructive 25–250% zoom.
- Editable Urdu letter, Urdu article and English report templates; paragraph styles,
  line spacing, A3/B5 paper options and individually configurable margins.
- Native Qt 6 editor with Unicode contextual shaping and mixed RTL/LTR paragraphs.
- Bundled Noto Nastaliq Urdu and Noto Naskh Arabic regular/bold fonts, installed
  system fonts, and app-local TTF/OTF import.
- System input, NexaPage Urdu phonetic mapping, Arabic keyboard and an offline
  Roman Urdu dictionary with hundreds of common spellings and an app-local
  custom dictionary (Edit → Roman Urdu dictionary). Unknown words remain unchanged; the candidate
  selector exposes alternatives. No physical Urdu keyboard is required.
- On-screen character keyboard with shift characters, document tabs, font family,
  point size, bold, italic, underline, foreground/highlight, lists, alignment,
  paragraph direction, proportional line spacing, zoom, images and tables.
- Find/replace, undo/redo, selection, clipboard, UTF-8 text and HTML import/export,
  native .nxp documents, recovery snapshots, paper size, orientation, print preview,
  PDF export and native printing.
- Local settings, light/dark themes, approved icon, top-right Settings and About
  with live Qt, Python, OS and architecture diagnostics.
- No accounts, network calls, analytics, or AI requirements by default.

NexaPage **does not yet** provide a full InPage feature set. The current editing
surface is a continuous document; accurate pagination is applied for print/PDF.
The ruler-scaled writing sheet is not a full multi-page layout engine; use
Print Preview to see page breaks. Existing .nxp files open unchanged. Documents
with independently specified margins or new paper sizes use .nxp version 2, which
requires NexaPage 0.2.0 or newer.

Advanced Nastaliq justification, a publishing layout engine, frames, master pages,
DOCX/ODT, InPage import, CMYK, spelling/grammar, and AI are roadmap work.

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

Use the input selector at the top right. Select **Urdu phonetic** to type
characters by sound, e.g. `slam` → سلام. Select **Roman Urdu** to type a known
Roman spelling and press Space; e.g. `assalam alaikum` → السلام علیکم.
Choose **Keyboard** to see the actual mapping. Switch to **System / English**
to type with your existing operating-system input method. Right/left paragraph
direction controls are independent of the selected keyboard.

The mapping and Roman vocabulary are an initial NexaPage design, not a certified
copy of any legacy keyboard. See [roadmap](docs/ROADMAP.md).

## Build Windows x64 on GitHub

The source includes `.github/workflows/windows.yml`. A push to main or a manual
workflow run creates a portable Windows x64 ZIP in Actions artifacts. Tags
matching `v0.2.0` (the application version) create a draft prerelease containing
the tested ZIP and SHA-256 checksum. Do not publish a draft before completing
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
`dist/NexaPage-0.2.0-macOS-arm64.dmg`. It is a local development build,
not a signed/notarized production release.

## Tests

```bash
python -m unittest discover -s tests -v
python main.py --smoke-test
```

The tests cover input mappings, Roman Urdu, rich Unicode round-trips, malformed
archives, restricted external document resources, image embedding, PDF creation,
tabs, settings, About, real canvas typing, non-destructive zoom, heading outlines,
asymmetric margins and format compatibility. Test with real long Urdu manuscripts before release.

## Project structure

- `nexapage/app.py`: native UI, editor, input handling, document views, export
- `nexapage/workspace.py`: page-scaled editor surface and rulers
- `nexapage/document.py`: bounded versioned .nxp format; atomic writes; HTML sanitization
- `nexapage/keyboard.py`: offline text entry mappings and built-in lexicon
- `nexapage/assets/`: approved brand icon, bundled fonts and notices
- `tests/`: automated tests
- `scripts/`: native package builders
- `docs/`: roadmap and release checklist

## Licensing

NexaPage's original source is released under the MIT License. It is free to use,
modify and redistribute under that license. Qt/PySide6 and the bundled fonts
have separate terms, as described in `nexapage/assets/THIRD_PARTY_NOTICES.txt`.
