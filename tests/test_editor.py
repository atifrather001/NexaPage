import os
import tempfile
import unittest
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtCore import Qt, QSettings, QTimer
from PySide6.QtGui import QImage, QColor, QTextCursor, QFont
from PySide6.QtPrintSupport import QPrinter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from nexapage.app import Editor, MainWindow, create_app, FONT_NAME, RTL
from nexapage.document import open_document, save_document

class EditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.app=create_app()
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat,QSettings.Scope.UserScope,cls.tmp.name)
    
    def setUp(self):
        self.editor=Editor("Urdu phonetic",FONT_NAME,20,RTL)

    def test_phonetic_typing(self):
        QTest.keyClicks(self.editor,"slam")
        self.assertEqual(self.editor.toPlainText(),"سلام")

    def test_roman_typing(self):
        self.editor.mode="Roman Urdu"
        QTest.keyClicks(self.editor,"Assalam alaikum Pakistan unknown ")
        self.assertEqual(self.editor.toPlainText(),"السلام علیکم پاکستان unknown ")

    def test_mixed_text_format_and_images(self):
        e=self.editor
        sample="اردو  زبان — English\nپاکستان"
        e.insertPlainText(sample)
        cur=e.textCursor();cur.select(QTextCursor.SelectionType.Document);e.setTextCursor(cur);e.setFontWeight(QFont.Weight.Bold)
        cur=e.textCursor();cur.clearSelection();cur.movePosition(QTextCursor.MoveOperation.End);e.setTextCursor(cur)
        im=QImage(24,24,QImage.Format.Format_RGB32);im.fill(QColor("red"));e.add_image(im)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.nxp";save_document(p,e.toHtml(),e.page)
            html,page=open_document(p)
            reopened=Editor("Urdu phonetic",FONT_NAME,20,RTL);reopened.setHtml(html)
            self.assertEqual(reopened.toPlainText(),sample+"\ufffc")
            self.assertIn("data:image/png;base64",reopened.toHtml())
            self.assertIn("font-weight:700",reopened.toHtml())
            printer=QPrinter(QPrinter.PrinterMode.HighResolution);printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
            pdf=Path(d)/"out.pdf";printer.setOutputFileName(str(pdf));reopened.document().print_(printer)
            self.assertTrue(pdf.read_bytes().startswith(b"%PDF"))

    def test_window_and_settings(self):
        window=MainWindow();window.show();self.app.processEvents()
        self.assertEqual(window.editor().document().defaultFont().pointSize(),20)
        self.assertEqual(window.tabs.count(),1)
        window.new_document();self.assertEqual(window.tabs.count(),2)
        self.assertEqual(window.editor().document().isModified(),False)
        # Modal dialogs must construct and open, and close without side effects.
        for func in (window.show_about,window.show_settings):
            QTimer.singleShot(50,lambda: QApplication.activeModalWidget().reject())
            func()
        window.close()

if __name__=="__main__": unittest.main()
