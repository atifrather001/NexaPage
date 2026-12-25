"""Word-style lists: bullets, numbering, Urdu numbering and multilevel lists.

Qt lists know nothing about levels, so rebuild() derives every nested list and
outline number from two facts stored in the document: each paragraph's level
(the list indent) and the look of the level-one list it belongs to.
"""
from __future__ import annotations
from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtGui import QTextBlockFormat, QTextCharFormat, QTextCursor, QTextFormat, QTextListFormat

Style = QTextListFormat.Style
RTL = Qt.LayoutDirection.RightToLeft
MARKER_FONT = "NexaPage Urdu Markers"
MAX_LEVEL = 6
# Invisible suffix characters that tell Urdu and outline lists from plain ones.
URDU = "\u200c"
OUTLINE = "\u200b"
# A checklist item is a one-item list whose number is 1 (open) or 2 (ticked);
# the marker font draws the matching letters A and B as boxes. Qt's own
# checkboxes grow with Nastaliq's tall lines and cover the text.
CHECK = "\u200d"
BULLETS = (Style.ListDisc, Style.ListCircle, Style.ListSquare)


@dataclass(frozen=True)
class Level:
    style: QTextListFormat.Style
    suffix: str = ""
    urdu: bool = False


@dataclass(frozen=True)
class Kind:
    name: str
    label: str
    levels: tuple[Level, ...]
    outline: bool = False
    check: bool = False

    def level(self, number):
        return self.levels[(number - 1) % len(self.levels)]


D, A, UA, R, UR = (Style.ListDecimal, Style.ListLowerAlpha, Style.ListUpperAlpha,
                   Style.ListLowerRoman, Style.ListUpperRoman)
KINDS = {k.name: k for k in (
    Kind("bullets", "●  Bullets", tuple(Level(s) for s in BULLETS)),
    Kind("circles", "○  Circles", (Level(Style.ListCircle), Level(Style.ListSquare), Level(Style.ListDisc))),
    Kind("squares", "■  Squares", (Level(Style.ListSquare), Level(Style.ListDisc), Level(Style.ListCircle))),
    Kind("checklist", "☐  Checklist", (Level(Style.ListUpperAlpha, CHECK, True),), check=True),
    Kind("numbers", "1.  a.  i.", (Level(D, "."), Level(A, "."), Level(R, "."))),
    Kind("brackets", "1)  a)  i)", (Level(D, ")"), Level(A, ")"), Level(R, ")"))),
    Kind("letters", "A.  1.  a.", (Level(UA, "."), Level(D, "."), Level(A, "."))),
    Kind("roman", "I.  A.  1.", (Level(UR, "."), Level(UA, "."), Level(D, "."))),
    Kind("outline", "1.  1.1.  1.1.1.", (Level(D, "." + OUTLINE),), outline=True),
    Kind("urdu", "۱۔  ا۔  ۱۔   Urdu numbers", (Level(D, ";" + URDU, True), Level(A, ";" + URDU, True))),
    Kind("urdu_letters", "ا۔  ۱۔  ا۔   Urdu letters", (Level(A, ";" + URDU, True), Level(D, ";" + URDU, True))),
    Kind("urdu_outline", "۱۔  ۱۔۱۔   Urdu multilevel", (Level(D, ";" + URDU + OUTLINE, True),), outline=True),
)}
BULLET_KINDS = ("bullets", "circles", "squares", "checklist")
NUMBER_KINDS = ("numbers", "brackets", "letters", "roman", "urdu", "urdu_letters")
OUTLINE_KINDS = ("outline", "urdu_outline")

# Typed at the start of a paragraph and followed by a space.
AUTOFORMAT = {"*": "bullets", "-": "bullets", "•": "bullets", "1.": "numbers", "1)": "brackets",
              "A.": "letters", "I.": "roman", "[]": "checklist", "1.1": "outline",
              "۱۔": "urdu", "1۔": "urdu", "۱.": "urdu", "ا۔": "urdu_letters"}


def suffix_of(fmt):
    """Qt leaves its default full stop out of saved documents."""
    return fmt.numberSuffix() if fmt.hasProperty(QTextFormat.Property.ListNumberSuffix) else "."


def has_tail(fmt, tail):
    """Does this list end its numbers with tail? See list_format."""
    return tail in (suffix_of(fmt), fmt.numberPrefix())


def level_of(block):
    current = block.textList()
    return max(1, min(MAX_LEVEL, current.format().indent())) if current else 0


def is_check(block):
    current = block.textList()
    return current is not None and has_tail(current.format(), CHECK)


def is_ticked(block):
    return is_check(block) and block.textList().format().start() == 2


def kind_of(block):
    """Kind of the list a paragraph belongs to, read from its first level."""
    while block.isValid() and level_of(block) > 1:
        previous = block.previous()
        if not previous.textList():
            break
        block = previous
    current = block.textList() if block.isValid() else None
    if current is None:
        return None
    fmt = current.format()
    for kind in KINDS.values():
        first = kind.level(level_of(block))
        if first.style == fmt.style() and (first.style in BULLETS or has_tail(fmt, first.suffix)):
            return kind
    return KINDS["bullets"] if fmt.style() in BULLETS else KINDS["numbers"]


def selected_blocks(cursor):
    document = cursor.document()
    block = document.findBlock(cursor.selectionStart())
    end = cursor.selectionEnd()
    blocks = [block]
    while block.next().isValid() and block.next().position() < end:
        block = block.next()
        blocks.append(block)
    return blocks


def list_run(block):
    """All neighbouring list paragraphs around this one."""
    while block.previous().isValid() and block.previous().textList():
        block = block.previous()
    run = []
    while block.isValid() and block.textList():
        run.append(block)
        block = block.next()
    return run


def families(fmt):
    value = fmt.fontFamilies()
    return list(value) if isinstance(value, (list, tuple)) else [value] if value else []


def body_families(names, document):
    return [n for n in names if n != MARKER_FONT] or [document.defaultFont().family()]


def fix_fonts(block, urdu):
    """Give only the marker, never the paragraph's text, the marker font."""
    document = block.document()
    changed = False
    fragments = []
    it = block.begin()
    while not it.atEnd():
        fragment = it.fragment()
        names = families(fragment.charFormat())
        if MARKER_FONT in names or (urdu and not names):
            fragments.append((fragment.position(), fragment.length(), body_families(names, document)))
        it += 1
    for start, length, names in fragments:
        cursor = QTextCursor(document)
        cursor.setPosition(start)
        cursor.setPosition(start + length, QTextCursor.MoveMode.KeepAnchor)
        fmt = QTextCharFormat()
        fmt.setFontFamilies(names)
        cursor.mergeCharFormat(fmt)
        changed = True
    names = families(block.charFormat())
    if (names[:1] == [MARKER_FONT]) != urdu:
        body = body_families(names, document)
        fmt = block.charFormat()
        fmt.setFontFamilies([MARKER_FONT, *body] if urdu else body)
        QTextCursor(block).setBlockCharFormat(fmt)
        changed = True
    return changed


def list_format(kind, level, parents="", start=1, rtl=False):
    """rtl: Qt writes suffix, number, prefix in right-to-left paragraphs."""
    look = kind.level(level)
    fmt = QTextListFormat()
    fmt.setStyle(look.style)
    fmt.setIndent(level)
    if look.style not in BULLETS:
        fmt.setNumberPrefix(look.suffix if rtl else parents)
        fmt.setNumberSuffix(parents if rtl else look.suffix)
        fmt.setStart(start)
    return fmt


def is_rtl(block):
    return block.blockFormat().layoutDirection() == RTL


def set_ticked(block, ticked):
    if is_check(block) and is_ticked(block) != ticked:
        QTextCursor(block).createList(list_format(KINDS["checklist"], level_of(block), start=2 if ticked else 1, rtl=is_rtl(block)))


def item_number(block):
    current = block.textList()
    return current.format().start() + current.itemNumber(block)


def rebuild(run, plan=None):
    """Regroup a run of list paragraphs so nesting and numbers are right.

    plan maps block numbers to (Kind, level), or None to leave the list.
    Paragraphs outside the plan keep their look. Nothing is touched when the
    document is already right, so this is safe to call after every edit.
    """
    plan = plan or {}
    groups = []          # [kind, level, start, prefix parent, blocks]
    open_groups = {}
    current_kind = None
    previous_list = None
    for block in run:
        number = block.blockNumber()
        wanted = plan.get(number, (kind_of(block), level_of(block)))
        if wanted is None:
            open_groups.clear()
            previous_list = current_kind = None
            continue
        kind, level = wanted
        if current_kind is None:
            # A list starts at level one, also after its first item is deleted.
            level = 1
        own = block.textList()
        for deeper in [n for n in open_groups if n > level]:
            del open_groups[deeper]
        group = open_groups.get(level)
        if level > 1 and current_kind and number not in plan:
            kind = current_kind
        if kind.check:
            group = open_groups[level] = [kind, level, 2 if is_ticked(block) else 1, None, [block]]
            groups.append(group)
            if level == 1:
                current_kind, previous_list = kind, None
            continue
        if level == 1:
            separate = number not in plan and own is not None and previous_list is not None and own != previous_list \
                and own.format().indent() == 1 and own.itemNumber(block) == 0
            if group is None or group[0] is not kind or separate:
                start = own.format().start() if own is not None and own.format().indent() == 1 and number not in plan else 1
                group = open_groups[1] = [kind, 1, start, None, []]
                groups.append(group)
                for deeper in [n for n in open_groups if n > 1]:
                    del open_groups[deeper]
            previous_list = own if number not in plan else previous_list
            current_kind = kind
        else:
            if group is None or group[0] is not kind:
                parent = next((open_groups[n] for n in range(level - 1, 0, -1) if n in open_groups), None)
                group = open_groups[level] = [kind, level, 1, (parent, len(parent[4])) if parent else None, []]
                groups.append(group)
        group[4].append(block)

    changed = False
    prefixes = {}
    for group in groups:
        kind, level, start, parent, blocks = group
        prefix = ""
        if kind.outline and parent:
            above, position = parent
            number = str(above[2] + position - 1)
            prefix = prefixes[id(above)] + number + kind.level(1).suffix[0]
        prefixes[id(group)] = prefix
        fmt = list_format(kind, level, prefix, start, is_rtl(blocks[0]))
        first = blocks[0].textList()
        same = first is not None and first.count() == len(blocks) and all(first.item(i) == b for i, b in enumerate(blocks))
        if same:
            now = first.format()
            if any(now.property(p) != fmt.property(p) for p in (
                    QTextFormat.Property.ListStyle, QTextFormat.Property.ListIndent)) or (
                    fmt.style() not in BULLETS and (now.numberPrefix(), suffix_of(now), now.start()) !=
                    (fmt.numberPrefix(), fmt.numberSuffix(), fmt.start())):
                first.setFormat(fmt)
                changed = True
        else:
            created = QTextCursor(blocks[0]).createList(fmt)
            for block in blocks[1:]:
                created.add(block)
            changed = True
        for block in blocks:
            changed = fix_fonts(block, kind.level(level).urdu) or changed
    return changed


def leave_list(block):
    current = block.textList()
    if current is not None:
        current.remove(block)
        fmt = QTextBlockFormat(block.blockFormat())
        fmt.setIndent(0)
        QTextCursor(block).setBlockFormat(fmt)
    fix_fonts(block, False)


class edit:
    """Group list changes into one undo step."""
    def __init__(self, document, join=False):
        self.cursor = QTextCursor(document)
        self.join = join

    def __enter__(self):
        (self.cursor.joinPreviousEditBlock if self.join else self.cursor.beginEditBlock)()

    def __exit__(self, *_):
        self.cursor.endEditBlock()


def neighbourhood(blocks):
    """Runs touching these paragraphs, each once."""
    runs = {}
    for block in blocks:
        if block.textList():
            run = list_run(block)
            runs[run[0].blockNumber()] = run
    return list(runs.values())


def apply_kind(cursor, name):
    """Turn the selected paragraphs into a list, or back when already one."""
    kind = KINDS[name]
    blocks = selected_blocks(cursor)
    with edit(cursor.document()):
        if all(b.textList() and kind_of(b) is kind for b in blocks):
            clear(cursor, nested=True)
            return False
        # Restyling one item restyles its whole list, as Word does.
        plan = {}
        chosen = {b.blockNumber() for b in blocks}
        if len(blocks) == 1 and blocks[0].textList():
            chosen = {b.blockNumber() for b in same_list(blocks[0])}
        first = cursor.document().findBlockByNumber(min(chosen))
        last = cursor.document().findBlockByNumber(max(chosen))
        block = first
        while block.isValid() and block.blockNumber() <= last.blockNumber():
            plan[block.blockNumber()] = (kind, level_of(block) or 1)
            if not block.textList():
                # Join the paragraph to a list so that runs are contiguous.
                QTextCursor(block).createList(list_format(kind, 1))
            block = block.next()
        rebuild(list_run(first), plan)
    return True


def same_list(block):
    """The item's whole list: its level-one list with everything nested."""
    run = list_run(block)
    at = next(i for i, b in enumerate(run) if b == block)
    top = at
    while top > 0 and level_of(run[top]) > 1:
        top -= 1
    owner = run[top].textList()
    result = []
    inside = False
    for item in run:
        if level_of(item) == 1:
            inside = item.textList() == owner
        if inside or item == block:
            result.append(item)
    return result


def clear(cursor, nested=False):
    blocks = [b for b in selected_blocks(cursor) if b.textList()]
    if not blocks:
        return
    document = cursor.document()
    numbers = [b.blockNumber() for b in blocks]
    with edit(document):
        for block in blocks:
            leave_list(block)
        for number in (min(numbers) - 1, max(numbers) + 1):
            block = document.findBlockByNumber(number)
            if block.isValid() and block.textList():
                rebuild(list_run(block))


def change_level(cursor, step):
    """Demote (+1) or promote (-1) the selected items with their sub-items."""
    blocks = [b for b in selected_blocks(cursor) if b.textList()]
    if not blocks:
        return False
    plan = {}
    for block in blocks:
        base = level_of(block)
        plan.setdefault(block.blockNumber(), (kind_of(block), max(1, min(MAX_LEVEL, base + step))))
    child = blocks[-1].next()
    while child.isValid() and child.textList() and level_of(child) > level_of(blocks[-1]):
        plan[child.blockNumber()] = (kind_of(child), max(1, min(MAX_LEVEL, level_of(child) + step)))
        child = child.next()
    if all(level == level_of(cursor.document().findBlockByNumber(n)) for n, (_, level) in plan.items()):
        return False
    with edit(cursor.document()):
        for run in neighbourhood(blocks):
            rebuild(run, plan)
    return True


def set_start(cursor, value):
    """Number this item's list from value, splitting the list at the item."""
    block = cursor.block()
    current = block.textList()
    if current is None or current.format().style() in BULLETS:
        return False
    with edit(cursor.document()):
        members = [current.item(i) for i in range(current.itemNumber(block), current.count())]
        fmt = QTextListFormat(current.format())
        fmt.setStart(value)
        if len(members) == current.count():
            current.setFormat(fmt)
        else:
            created = QTextCursor(block).createList(fmt)
            for member in members[1:]:
                created.add(member)
        rebuild(list_run(block))
    return True


def previous_number(block):
    """Last number used by the nearest earlier level-one list of this kind."""
    kind = kind_of(block)
    own = block.textList()
    earlier = block.previous()
    while earlier.isValid():
        if earlier.textList() and earlier.textList() != own and level_of(earlier) == 1 and kind_of(earlier) is kind:
            return item_number(earlier)
        earlier = earlier.previous()
    return None


def toggle_check(cursor):
    blocks = [b for b in selected_blocks(cursor) if b.textList() and is_check(b)]
    if not blocks:
        return False
    done = all(is_ticked(b) for b in blocks)
    with edit(cursor.document()):
        for block in blocks:
            set_ticked(block, not done)
    return True


def tidy(document, around=None):
    """Repair nesting and numbering after typing, pasting or deleting."""
    runs = []
    if around is not None:
        if not around.textList():
            return False
        runs = [list_run(around)]
    else:
        block = document.begin()
        while block.isValid():
            if block.textList():
                run = list_run(block)
                runs.append(run)
                block = run[-1]
            block = block.next()
    if not runs:
        return False
    changed = False
    with edit(document, join=True):
        for run in runs:
            changed = rebuild(run) or changed
    return changed
