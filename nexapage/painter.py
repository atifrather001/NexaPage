"""Format Painter: copy the look of text and paragraphs, as Word does."""
from __future__ import annotations
from dataclasses import dataclass

from PySide6.QtGui import QTextBlockFormat, QTextCharFormat, QTextCursor, QTextFormat

from . import lists

Property = QTextFormat.Property


@dataclass
class Look:
    char: QTextCharFormat
    block: QTextBlockFormat | None = None   # None: only the text look was copied
    kind: lists.Kind | None = None
    level: int = 0


def covers_paragraph(cursor):
    """True when whole paragraphs, not just some of their words, are selected."""
    if not cursor.hasSelection():
        return False
    blocks = lists.selected_blocks(cursor)
    first, last = blocks[0], blocks[-1]
    return cursor.selectionStart() <= first.position() and cursor.selectionEnd() >= last.position() + last.length() - 1


def copy_look(cursor):
    """Read the look at the start of the selection, or at the caret."""
    document = cursor.document()
    probe = QTextCursor(document)
    if cursor.hasSelection():
        # A character's format is read from the cursor position after it.
        probe.setPosition(min(cursor.selectionStart() + 1, cursor.selectionEnd()))
        block = document.findBlock(cursor.selectionStart())
    else:
        probe.setPosition(cursor.position())
        block = cursor.block()
    char = QTextCharFormat(probe.charFormat())
    if char.isImageFormat():
        char = QTextCharFormat(block.charFormat())
    names = lists.families(char)
    char.setFontFamilies(lists.body_families(names, document))
    if not char.hasProperty(Property.FontPointSize):
        char.setFontPointSize(document.defaultFont().pointSizeF())
    for name in (Property.IsAnchor, Property.AnchorHref, Property.AnchorName, Property.ObjectIndex, Property.ObjectType):
        char.clearProperty(name)
    if cursor.hasSelection() and not covers_paragraph(cursor):
        return Look(char)
    fmt = QTextBlockFormat(block.blockFormat())
    # The object index is the list the paragraph is in; never share it.
    fmt.clearProperty(Property.ObjectIndex)
    return Look(char, fmt, lists.kind_of(block) if block.textList() else None, lists.level_of(block))


def paint(cursor, look):
    """Give the selection (or the word at the caret) the copied look."""
    cursor = QTextCursor(cursor)
    document = cursor.document()
    whole = not cursor.hasSelection() or covers_paragraph(cursor)
    if not cursor.hasSelection():
        cursor.select(QTextCursor.SelectionType.WordUnderCursor)
    start, end = cursor.selectionStart(), cursor.selectionEnd()
    pieces = []
    blocks = lists.selected_blocks(cursor)
    for block in blocks:
        it = block.begin()
        while not it.atEnd():
            fragment = it.fragment()
            it += 1
            a = max(start, fragment.position())
            b = min(end, fragment.position() + fragment.length())
            if a < b and not fragment.charFormat().isImageFormat():
                pieces.append((a, b, fragment.charFormat()))
    with lists.edit(document):
        for a, b, old in pieces:
            fmt = QTextCharFormat(look.char)
            if old.isAnchor():
                fmt.setAnchor(True)
                fmt.setAnchorHref(old.anchorHref())
            part = QTextCursor(document)
            part.setPosition(a)
            part.setPosition(b, QTextCursor.MoveMode.KeepAnchor)
            part.setCharFormat(fmt)
        if look.block is None or not whole:
            return
        if look.kind is None:
            lists.clear(cursor)
        elif not all(b.textList() and lists.kind_of(b) is look.kind and lists.level_of(b) == look.level for b in blocks):
            for block in blocks:
                if not block.textList():
                    QTextCursor(block).createList(lists.list_format(look.kind, look.level))
            lists.rebuild(lists.list_run(blocks[0]), {b.blockNumber(): (look.kind, look.level) for b in blocks})
        for block in blocks:
            fmt = QTextBlockFormat(look.block)
            if block.textList():
                fmt.setObjectIndex(block.textList().objectIndex())
            QTextCursor(block).setBlockFormat(fmt)
        lists.tidy(document)
