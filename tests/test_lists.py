import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import Qt
from PySide6.QtGui import QTextBlockFormat, QTextCursor
from PySide6.QtWidgets import QTextEdit

from nexapage import lists
from nexapage.app import create_app
from nexapage.document import sanitize_html


class ListTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(isolated=True)

    def editor(self, text):
        edit = QTextEdit()
        edit.setPlainText(text)
        return edit

    def cursor(self, edit, first, last=None):
        document = edit.document()
        cursor = QTextCursor(document.findBlockByNumber(first))
        if last is not None:
            end = document.findBlockByNumber(last)
            cursor.setPosition(end.position() + max(1, end.length() - 1), QTextCursor.MoveMode.KeepAnchor)
        return cursor

    def markers(self, edit):
        result = []
        block = edit.document().begin()
        while block.isValid():
            current = block.textList()
            if current:
                fmt = current.format()
                number = lists.item_number(block)
                parents, tail = fmt.numberPrefix(), lists.suffix_of(fmt)
                if lists.is_rtl(block):
                    parents, tail = fmt.numberSuffix(), fmt.numberPrefix()
                if fmt.style() == lists.Style.ListDecimal:
                    text = f"{parents}{number}{tail}".replace(lists.OUTLINE, "").replace(lists.URDU, "")
                elif fmt.style() in lists.BULLETS:
                    text = {"ListDisc": "●", "ListCircle": "○", "ListSquare": "■"}[fmt.style().name]
                else:
                    text = chr(96 + number) + tail
                result.append((fmt.indent(), text))
            else:
                result.append(None)
            block = block.next()
        return result

    def reopen(self, edit):
        other = QTextEdit()
        other.setHtml(sanitize_html(edit.toHtml()))
        return other

    def test_toggle_and_restyle(self):
        e = self.editor("a\nb\nc")
        self.assertTrue(lists.apply_kind(self.cursor(e, 0, 2), "numbers"))
        self.assertEqual(self.markers(e), [(1, "1."), (1, "2."), (1, "3.")])
        lists.apply_kind(self.cursor(e, 1), "bullets")
        self.assertEqual(self.markers(e), [(1, "●")] * 3)
        self.assertFalse(lists.apply_kind(self.cursor(e, 0, 2), "bullets"))
        self.assertEqual(self.markers(e), [None] * 3)
        for _ in range(3):
            e.undo()
        self.assertEqual(self.markers(e), [None] * 3)
        self.assertEqual(e.toPlainText(), "a\nb\nc")

    def test_levels_number_and_reopen(self):
        for name, expected in (
            ("numbers", ["1.", "a.", "b.", "2.", "a.", "3."]),
            ("outline", ["1.", "1.1.", "1.2.", "2.", "2.1.", "3."]),
            ("urdu_outline", ["1;", "1;1;", "1;2;", "2;", "2;1;", "3;"]),
        ):
          for direction in (Qt.LayoutDirection.LeftToRight, Qt.LayoutDirection.RightToLeft):
            with self.subTest(name, direction=direction):
                e = self.editor("one\ntwo\nthree\nfour\nfive\nsix")
                fmt = QTextBlockFormat()
                fmt.setLayoutDirection(direction)
                self.cursor(e, 0, 5).mergeBlockFormat(fmt)
                lists.apply_kind(self.cursor(e, 0, 5), name)
                self.assertTrue(lists.change_level(self.cursor(e, 1, 2), 1))
                self.assertTrue(lists.change_level(self.cursor(e, 4), 1))
                want = list(zip((1, 2, 2, 1, 2, 1), expected))
                self.assertEqual(self.markers(e), want)
                self.assertFalse(lists.tidy(e.document()))
                again = self.reopen(e)
                lists.tidy(again.document())
                self.assertEqual(self.markers(again), want)
                self.assertIs(lists.kind_of(again.document().findBlockByNumber(4)), lists.KINDS[name])
                lists.change_level(self.cursor(e, 1, 2), -1)
                self.assertEqual([m[1] for m in self.markers(e)][:4], [f"{n}{expected[0][1]}" for n in (1, 2, 3, 4)])

    def test_every_kind_survives_saving(self):
        for name, kind in lists.KINDS.items():
            with self.subTest(name):
                e = self.editor("one\ntwo\nthree")
                lists.apply_kind(self.cursor(e, 0, 2), name)
                lists.change_level(self.cursor(e, 1), 1)
                other = self.reopen(e)
                again = other.document()
                self.assertIs(lists.kind_of(again.findBlockByNumber(0)), kind)
                self.assertFalse(lists.tidy(again))
                self.assertEqual([lists.level_of(again.findBlockByNumber(i)) for i in range(3)], [1, 2, 1])

    def test_delete_renumbers_outline(self):
        e = self.editor("one\ntwo\nthree\nfour")
        lists.apply_kind(self.cursor(e, 0, 3), "outline")
        lists.change_level(self.cursor(e, 3), 1)
        c = self.cursor(e, 0)
        c.movePosition(QTextCursor.MoveOperation.NextBlock, QTextCursor.MoveMode.KeepAnchor)
        c.removeSelectedText()
        self.assertTrue(lists.tidy(e.document()))
        self.assertEqual([m[1] for m in self.markers(e)], ["1.", "2.", "2.1."])

    def test_start_restart_and_continue(self):
        e = self.editor("a\nb\nplain\nc\nd")
        lists.apply_kind(self.cursor(e, 0, 1), "numbers")
        lists.apply_kind(self.cursor(e, 3, 4), "numbers")
        self.assertEqual([m and m[1] for m in self.markers(e)], ["1.", "2.", None, "1.", "2."])
        self.assertEqual(lists.previous_number(e.document().findBlockByNumber(3)), 2)
        lists.set_start(self.cursor(e, 3), 3)
        self.assertEqual([m and m[1] for m in self.markers(self.reopen(e))], ["1.", "2.", None, "3.", "4."])
        lists.set_start(self.cursor(e, 1), 7)
        self.assertEqual([m and m[1] for m in self.markers(e)][:2], ["1.", "7."])

    def test_checklist(self):
        e = self.editor("a\nb")
        lists.apply_kind(self.cursor(e, 0, 1), "checklist")
        lists.toggle_check(self.cursor(e, 1))
        again = self.reopen(e)
        states = [lists.is_ticked(b) for b in [again.document().findBlockByNumber(i) for i in (0, 1)]]
        self.assertEqual(states, [False, True])
        lists.apply_kind(self.cursor(e, 0, 1), "bullets")
        self.assertFalse(lists.is_check(e.document().begin()))

    def test_urdu_marker_font_never_reaches_the_text(self):
        e = self.editor("سطر 1\n\nabc")
        lists.apply_kind(self.cursor(e, 0, 2), "urdu")
        again = self.reopen(e)
        lists.tidy(again.document())
        for edit in (e, again):
            block = edit.document().begin()
            while block.isValid():
                self.assertEqual(lists.families(block.charFormat())[0], lists.MARKER_FONT)
                it = block.begin()
                while not it.atEnd():
                    self.assertNotIn(lists.MARKER_FONT, lists.families(it.fragment().charFormat()))
                    it += 1
                block = block.next()
        lists.apply_kind(self.cursor(e, 0, 2), "numbers")
        self.assertNotIn(lists.MARKER_FONT, e.toHtml())


if __name__ == "__main__":
    unittest.main()
