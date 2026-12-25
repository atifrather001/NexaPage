#!/usr/bin/env python3
"""Build the small font that draws Urdu list numbers and checkboxes.

Qt can only generate list markers from ASCII digits and letters, so this font
(a renamed subset of the bundled, OFL-licensed Noto Naskh Arabic) draws 0-9 as
Urdu digits, a-z as the first 26 Urdu letters, the semicolon as the Urdu full stop
and A and B as an open and a ticked box.
Qt hangs a marker from the top of the line, so the number font copies the line
height of Noto Nastaliq Urdu. Needs: pip install fonttools
"""
from pathlib import Path
from fontTools import subset
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

FONTS = Path(__file__).resolve().parents[1] / "nexapage/assets/fonts"
LETTERS = "ابپتٹثجچحخدڈذرڑزژسشصضطظعغف"


def urdu_forms(font):
    """Glyph replacements the font applies for Urdu text (4, 6 and 7)."""
    forms = {}
    gsub = font["GSUB"].table
    for script in gsub.ScriptList.ScriptRecord:
        for language in script.Script.LangSysRecord:
            if language.LangSysTag.strip() != "URD":
                continue
            for index in language.LangSys.FeatureIndex:
                record = gsub.FeatureList.FeatureRecord[index]
                if record.FeatureTag == "locl":
                    for number in record.Feature.LookupListIndex:
                        for table in gsub.LookupList.Lookup[number].SubTable:
                            table = getattr(table, "ExtSubTable", table)
                            forms.update(getattr(table, "mapping", {}))
    return forms


def box(font, name, ticked):
    """Draw a checkbox outline, with a tick when wanted."""
    pen = TTGlyphPen(None)
    def shape(*points):
        pen.moveTo(points[0])
        for point in points[1:]:
            pen.lineTo(point)
        pen.closePath()
    shape((60, 0), (60, 640), (700, 640), (700, 0))
    shape((120, 60), (640, 60), (640, 580), (120, 580))
    if ticked:
        shape((190, 310), (250, 365), (345, 260), (530, 500), (590, 450), (350, 140))
    font.setGlyphOrder(font.getGlyphOrder() + [name])
    font["glyf"][name] = pen.glyph()
    font["hmtx"][name] = (760, 60)


def build(family):
    font = TTFont(FONTS / "NotoNaskhArabic-Regular.ttf")
    source = font.getBestCmap()
    forms = urdu_forms(font)
    pick = lambda code: forms.get(source[code], source[code])
    cmap = {ord("0") + i: pick(0x6F0 + i) for i in range(10)}
    cmap.update({ord("a") + i: pick(ord(c)) for i, c in enumerate(LETTERS)})
    for letter, ticked in (("A", False), ("B", True)):
        box(font, "checkbox" + letter, ticked)
        cmap[ord(letter)] = "checkbox" + letter
    # A semicolon, unlike a full stop, lets the digits around it run right to left.
    cmap[ord(";")] = pick(ord("۔"))
    cmap.update({code: source[code] for code in map(ord, " \u200b\u200c\u200d") if code in source})
    for table in font["cmap"].tables:
        table.cmap = dict(cmap)
    options = subset.Options(layout_features=[], name_IDs=["*"], notdef_outline=True, hinting=False)
    tool = subset.Subsetter(options)
    tool.populate(unicodes=list(cmap))
    tool.subset(font)
    for name in list(font["name"].names):
        if name.nameID in (1, 4, 16):
            name.string = family
        elif name.nameID == 6:
            name.string = family.replace(" ", "")
        elif name.nameID == 3:
            name.string = family + " 1.0"
    height = TTFont(FONTS / "NotoNastaliqUrdu-Regular.ttf")
    scale = font["head"].unitsPerEm / height["head"].unitsPerEm
    up = round(height["hhea"].ascent * scale)
    down = round(-height["hhea"].descent * scale)
    font["hhea"].ascent, font["hhea"].descent, font["hhea"].lineGap = up, -down, 0
    font["OS/2"].sTypoAscender, font["OS/2"].sTypoDescender, font["OS/2"].sTypoLineGap = up, -down, 0
    font["OS/2"].usWinAscent, font["OS/2"].usWinDescent = up, down
    target = FONTS / (family.replace(" ", "") + ".ttf")
    font.save(target)
    print(target.name, target.stat().st_size, "bytes")


if __name__ == "__main__":
    build("NexaPage Urdu Markers")
