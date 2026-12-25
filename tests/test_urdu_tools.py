import os
from pathlib import Path
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QTextCursor
from PySide6.QtTest import QTest

from nexapage import inpage, lists
from nexapage.app import MainWindow, create_app
from nexapage.urdu import language, normalise_urdu

DATA = Path(__file__).parent / "data" / "roman_sentences.tsv"


class UrduToolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(isolated=True)
        cls.engine = language()
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.window = MainWindow(settings=QSettings(str(root / "s.ini"), QSettings.Format.IniFormat),
                                data_dir=root / "data", restore_recovery=False)
        cls.window.engine = cls.engine
        cls.window.show()

    @classmethod
    def tearDownClass(cls):
        for i in range(cls.window.tabs.count()):
            cls.window.tabs.widget(i).editor.document().setModified(False)
        cls.window.close()
        cls.tmp.cleanup()

    def setUp(self):
        self.window.new_document()
        self.ed = self.window.editor()

    def select_all(self):
        cursor = self.ed.textCursor()
        cursor.select(QTextCursor.SelectionType.Document)
        self.ed.setTextCursor(cursor)

    def test_everyday_sentences(self):
        right = total = 0
        for line in DATA.read_text(encoding="utf-8").splitlines():
            roman, urdu = line.split("\t")
            got = normalise_urdu(self.engine.convert_text(roman, full=True)).split()
            want = normalise_urdu(urdu).split()
            total += len(want)
            right += sum(a == b for a, b in zip(got, want)) if len(got) == len(want) else 0
        self.assertGreater(right / total, 0.95)

    def test_full_conversion_keeps_what_is_not_urdu(self):
        convert = lambda text: self.engine.convert_text(text, full=True)
        self.assertEqual(convert("mera PDF https://a.com/kitab dekho"), "میرا PDF https://a.com/kitab دیکھو")
        self.assertEqual(convert("unknownword 123"), "unknownword 123")
        self.assertEqual(convert("tareekh-e-pakistan"), "تاریخِ پاکستان")
        self.assertEqual(convert("dil-o-jaan"), "دل و جان")
        self.assertEqual(convert("qissa-e-dil"), "قصۂ دل")
        self.assertEqual(convert("KHvaab-e-shab meñ"), "خوابِ شب میں")
        # Without the option, unreviewed words still wait for a choice.
        self.assertEqual(self.engine.convert_text("ajizana"), "ajizana")

    def test_typing_converts_every_word(self):
        QTest.keyClicks(self.ed, "assalam o alaikum bhai, barah karam sabaq parho.")
        self.assertEqual(self.ed.toPlainText(), "السلام علیکم بھائی، براہ کرم سبق پڑھو۔")
        self.ed.clear()
        QTest.keyClicks(self.ed, "tareekh-e-pakistan ki kitab ")
        self.assertEqual(self.ed.toPlainText(), "تاریخِ پاکستان کی کتاب ")

    def test_backspace_restores_the_typed_word(self):
        QTest.keyClicks(self.ed, "yeh station ")
        self.assertEqual(self.ed.toPlainText(), "یہ اسٹیشن ")
        QTest.keyClick(self.ed, Qt.Key.Key_Backspace)
        self.assertEqual(self.ed.toPlainText(), "یہ station")
        QTest.keyClicks(self.ed, " hai ")
        self.assertEqual(self.ed.toPlainText(), "یہ station ہے ")
        QTest.keyClicks(self.ed, "x")
        QTest.keyClick(self.ed, Qt.Key.Key_Backspace)
        self.assertEqual(self.ed.toPlainText(), "یہ station ہے ")

    def test_convert_document_keeps_formatting(self):
        self.ed.setHtml("<p>mera <b>naam</b> hai</p><ol><li>kitab</li></ol>")
        self.window.convert_document()
        self.assertEqual(self.ed.toPlainText(), "میرا نام ہے\nکتاب")
        self.assertIn("font-weight:700", self.ed.toHtml())
        self.assertTrue(self.ed.document().lastBlock().textList())
        self.ed.undo()
        self.assertEqual(self.ed.toPlainText(), "mera naam hai\nkitab")

    def test_typing_lists(self):
        QTest.keyClicks(self.ed, "1. kitab")
        QTest.keyClick(self.ed, Qt.Key.Key_Return)
        QTest.keyClick(self.ed, Qt.Key.Key_Tab)
        QTest.keyClicks(self.ed, "qalam")
        QTest.keyClick(self.ed, Qt.Key.Key_Return)
        blocks = [self.ed.document().findBlockByNumber(i) for i in range(3)]
        self.assertEqual([lists.level_of(b) for b in blocks], [1, 2, 2])
        self.assertEqual([b.text() for b in blocks], ["کتاب", "قلم", ""])
        QTest.keyClick(self.ed, Qt.Key.Key_Return)
        self.assertEqual(lists.level_of(self.ed.textCursor().block()), 1)
        QTest.keyClick(self.ed, Qt.Key.Key_Return)
        self.assertIsNone(self.ed.textCursor().block().textList())
        self.assertEqual(self.ed.document().blockCount(), 3)

    def test_urdu_numbered_typing(self):
        self.window.list_kind("urdu")
        QTest.keyClicks(self.ed, "kitab 5 ")
        QTest.keyClick(self.ed, Qt.Key.Key_Return)
        QTest.keyClicks(self.ed, "abc")
        self.assertEqual(self.ed.toPlainText(), "کتاب 5 \nabc")
        block = self.ed.document().begin()
        while block.isValid():
            self.assertEqual(lists.families(block.charFormat())[0], lists.MARKER_FONT)
            self.assertNotIn(lists.MARKER_FONT, lists.families(block.begin().fragment().charFormat()))
            block = block.next()
        for _ in range(20):
            self.ed.undo()
        for _ in range(20):
            self.ed.redo()
        self.assertEqual(self.ed.toPlainText(), "کتاب 5 \nabc")

    def test_text_tools(self):
        self.assertEqual(inpage.urdu_digits("2026"), "۲۰۲۶")
        self.assertEqual(inpage.english_digits("۲۰۲۶ ٤"), "2026 4")
        self.assertEqual(inpage.clean_urdu("يہ كتاب ہے , کیا ؟ ہاں ."), "یہ کتاب ہے، کیا؟ ہاں۔")
        stretched = inpage.add_kashida("محبت سلام")
        self.assertEqual(stretched.count(inpage.KASHIDA), 2)
        self.assertNotIn("ـا", inpage.add_kashida("سلام"))
        self.assertEqual(inpage.remove_kashida(stretched), "محبت سلام")
        self.assertEqual(inpage.remove_aerab("کِتاب"), "کتاب")

    def test_poetry_and_digits_in_the_window(self):
        self.ed.setPlainText("پہلا مصرع\nدوسرا مصرع\nتیسرا\nچوتھا")
        self.select_all()
        self.window.poetry()
        self.assertEqual(self.ed.document().blockCount(), 2)
        self.ed.undo()
        self.select_all()
        self.window.poetry(True)
        self.assertEqual(self.ed.toPlainText().split(), "پہلا مصرع دوسرا مصرع تیسرا چوتھا".split())
        self.ed.clear()
        self.window.urdu_digits_action.setChecked(True)
        QTest.keyClicks(self.ed, "12 ")
        self.window.urdu_digits_action.setChecked(False)
        self.assertEqual(self.ed.toPlainText(), "۱۲ ")


if __name__ == "__main__":
    unittest.main()
