# NexaPage 0.3.0 — publishing capability comparison

Reference: [InPage Urdu 4.1 feature list](https://inpage.com/?page_id=28),
[InPage's publishing capabilities](https://inpage.com/), and
[InPage 4.1 manual supplement](https://inpage.com/assets/pdfs/InPage4.1_Features.pdf).
This is an independent development comparison, not a certification of
compatibility or an exhaustive inventory of every edition. NexaPage's statuses
describe its current source implementation, not a signed production release.

| Capability | InPage Urdu | NexaPage 0.3.0 |
|---|---|---|
| Urdu, Arabic and mixed-direction writing | Mature multilingual typesetting | Implemented Unicode text editing; extended language-specific testing needed |
| Nastaliq and Naskh fonts | Specialized InPage font families | Bundled Noto fonts, system fonts and licensed TTF/OTF import |
| Nastaliq kerning, elongation, alternate glyph shapes | Specialized typographic controls | Partial: standard Qt/OpenType shaping, word spacing, and kashida for fonts that support it (not Noto Nastaliq Urdu); no kerning or alternate-shape controls |
| Keyboard input | In-app and user-defined keyboards | Phonetic Urdu, Arabic, system keyboard and on-screen keys; custom layouts not yet supported |
| Roman Urdu | Word completion advertised; equivalent letter-to-Urdu workflow not established from cited sources | Offline Roman Urdu candidates (~88,000 distinct input forms), inflections, typo suggestions, whole-sentence conversion with izafat, statistical phrase ranking from 6 million training tokens, and context-specific local preferences |
| Spellchecking and correction | Spellcheck and autocorrection | Implemented dictionary-based proofing; contextual grammar not yet supported |
| Text editing and formatting | Rich editing, lists and multi-level history | Rich text, accessible text colour/highlight palettes, bullets, checklists, Urdu and Latin numbering, multilevel lists, undo/redo, find and replace |
| Page setup, margins, rulers | Publishing layout tools | Paper settings, rulers, zoom, native Print and Print preview, and PDF/print pagination; live multi-page layout missing |
| Linked frames and columns | Linked text boxes and columns | Missing |
| Styles | Paragraph and character styles | Basic paragraph presets; reusable style-sheet management missing |
| Master pages, sections, running headings, page numbering | Supported | Missing |
| Footnotes/endnotes | Supported | Missing |
| Contents and index | Supported | Live navigation outline only; generated contents/index missing |
| Image and object layout | Picture manipulation and object layout | Inline images and basic tables; floating objects and image adjustment missing |
| Symbols and Quranic assets | Expanded symbol and Quran resources | Basic symbol insertion; no integrated Quran glossary or clip art |
| Export | PDF, raster/vector page export, EPUB (varies by version) | PDF, HTML and Unicode text; no production export suite or EPUB |
| Existing .inp documents | Native format | No import/export; independent .nxp format |
| Desktop platform | Windows documented | Windows x64 build workflow; Apple Silicon Mac build script |
| Appearance / license | Commercial product; theme parity not established | MIT source, separately licensed fonts/data, eight integrated themes |

## Development priorities

1. Validate contextual Roman Urdu with genuine user typing and extend grammar/proofing coverage.
2. Implement genuine editable pagination, page breaks and reusable headers/footers.
3. Add linked text frames, newspaper columns and floating objects.
4. Implement styles, section numbering, notes, contents and book navigation.
5. Improve Nastaliq typography and interoperability, then validate print-ready
   export and release packaging on both platforms.

NexaPage does not reproduce InPage's proprietary interface, fonts or document
format. Legacy file compatibility requires independent technical investigation.
