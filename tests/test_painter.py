import os
from pathlib import Path
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QFont, QTextCursor
from PySide6.QtTest import QTest

from nexapage import lists
from nexapage.app import MainWindow, create_app


class PainterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(isolated=True)
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.window = MainWindow(settings=QSettings(str(root / "s.ini"), QSettings.Format.IniFormat),
                                data_dir=root / "data", restore_recovery=False)
        cls.window.show()

    @classmethod
    def tearDownClass(cls):
        for i in range(cls.window.tabs.count()):
            cls.window.tabs.widget(i).editor.document().setModified(False)
        cls.window.close()
        cls.tmp.cleanup()

    def setUp(self):
        self.window.stop_painter()
        self.window.new_document()
        self.ed = self.window.editor()

    def load(self, html):
        self.ed.setHtml(html)

    def select(self, block, start, end=None):
        first = self.ed.document().findBlockByNumber(block).position()
        cursor = self.ed.textCursor()
        cursor.setPosition(first + start)
        if end is not None:
            cursor.setPosition(first + end, QTextCursor.MoveMode.KeepAnchor)
        self.ed.setTextCursor(cursor)

    def format_at(self, block, position):
        cursor = QTextCursor(self.ed.document())
        cursor.setPosition(self.ed.document().findBlockByNumber(block).position() + position + 1)
        return cursor.charFormat()

    def click(self):
        """Release the mouse where the caret already is."""
        cursor = self.ed.textCursor()
        self.ed.clicked_to_paint.emit() if self.ed.painting else None
        return cursor

    HTML = ('<p><span style="font-weight:700; color:#be263b; font-size:30pt;">red</span> plain</p>'
            '<p>first <a href="https://a.com">link</a> last</p>')

    def test_click_paints_once_and_undoes(self):
        self.load(self.HTML)
        self.select(0, 0, 3)
        QTest.mouseClick(self.window.painter_button, Qt.MouseButton.LeftButton)
        self.assertTrue(self.ed.painting and self.window.painter_button.isChecked())
        self.select(1, 0, 10)
        self.click()
        fmt = self.format_at(1, 0)
        self.assertEqual((fmt.fontWeight(), fmt.foreground().color().name(), fmt.fontPointSize()), (QFont.Weight.Bold, "#be263b", 30))
        self.assertEqual(self.format_at(1, 7).anchorHref(), "https://a.com")
        self.assertNotEqual(self.format_at(1, 12).fontWeight(), QFont.Weight.Bold)
        self.assertFalse(self.ed.painting or self.window.painter_button.isChecked())
        self.ed.undo()
        self.assertNotEqual(self.format_at(1, 0).fontWeight(), QFont.Weight.Bold)

    def test_plain_look_removes_formatting(self):
        self.load(self.HTML)
        self.select(0, 4, 8)
        self.window.copy_format()
        self.select(0, 1)
        self.window.paste_format()
        self.assertNotEqual(self.format_at(0, 0).fontWeight(), QFont.Weight.Bold)
        self.assertNotEqual(self.format_at(0, 0).foreground().color().name(), "#be263b")

    def test_double_click_keeps_painting_until_escape(self):
        self.load(self.HTML)
        self.select(0, 0, 3)
        button = self.window.painter_button
        QTest.mouseClick(button, Qt.MouseButton.LeftButton)
        QTest.mouseDClick(button, Qt.MouseButton.LeftButton)
        self.assertTrue(self.window.painter_sticky and self.ed.painting and button.isChecked())
        for start, end in ((0, 5), (11, 15)):
            self.select(1, start, end)
            self.click()
            self.assertEqual(self.format_at(1, start).fontWeight(), QFont.Weight.Bold)
        self.assertTrue(self.ed.painting)
        QTest.keyClick(self.ed, Qt.Key.Key_Escape)
        self.assertFalse(self.ed.painting or button.isChecked())

    def test_real_mouse_release_paints_the_word(self):
        self.load(self.HTML)
        self.select(0, 0, 3)
        self.window.start_painter()
        self.select(1, 2)
        point = self.ed.cursorRect().center()
        QTest.mouseClick(self.ed.viewport(), Qt.MouseButton.LeftButton, pos=point)
        self.assertEqual(self.format_at(1, 0).fontWeight(), QFont.Weight.Bold)

    def test_paragraph_and_list_look(self):
        self.load('<h2 align="center">title</h2><p>one</p><p>two</p><p>three</p>')
        self.select(0, 1)
        self.window.copy_format()
        self.select(1, 0, 3)
        self.window.paste_format()
        block = self.ed.document().findBlockByNumber(1)
        self.assertEqual(block.blockFormat().headingLevel(), 2)
        self.assertTrue(block.blockFormat().alignment() & Qt.AlignmentFlag.AlignHCenter)
        # Words inside a paragraph take the text look only.
        self.select(2, 0, 2)
        self.window.paste_format()
        self.assertEqual(self.ed.document().findBlockByNumber(2).blockFormat().headingLevel(), 0)
        self.select(2, 0)
        self.window.list_kind("urdu")
        self.window.copy_format()
        self.select(3, 0)
        self.window.paste_format()
        two, three = (self.ed.document().findBlockByNumber(i) for i in (2, 3))
        self.assertIs(lists.kind_of(three), lists.KINDS["urdu"])
        self.assertEqual([lists.item_number(b) for b in (two, three)], [1, 2])
        self.assertNotIn(lists.MARKER_FONT, lists.families(three.begin().fragment().charFormat()))
        # A plain paragraph's look takes the list away again.
        self.select(1, 0)
        self.window.copy_format()
        self.select(3, 0)
        self.window.paste_format()
        self.assertIsNone(self.ed.document().findBlockByNumber(3).textList())
        self.assertIsNotNone(self.ed.document().findBlockByNumber(2).textList())

    def test_painting_into_another_document(self):
        self.load(self.HTML)
        self.select(0, 0, 3)
        self.window.start_painter(True)
        self.window.new_document()
        self.ed = self.window.editor()
        self.assertTrue(self.ed.painting)
        self.load("<p>other text</p>")
        self.select(0, 0, 5)
        self.click()
        self.assertEqual(self.format_at(0, 0).fontWeight(), QFont.Weight.Bold)


if __name__ == "__main__":
    unittest.main()
