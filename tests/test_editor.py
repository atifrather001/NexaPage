import os
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtCore import Qt, QSettings, QTimer
from PySide6.QtGui import QImage, QColor, QTextCursor, QFont
from PySide6.QtPrintSupport import QPrinter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog
from nexapage.app import Editor, MainWindow, create_app, FONT_NAME, RTL
from nexapage.document import open_document, save_document

class EditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.app=create_app(isolated=True)

    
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
        root=Path(self.tmp.name)/"window"
        settings=QSettings(str(root/"settings.ini"),QSettings.Format.IniFormat)
        window=MainWindow(settings=settings,data_dir=root/"data",restore_recovery=False)
        window.show();self.app.processEvents()
        self.assertEqual(window.editor().document().defaultFont().pointSize(),20)
        self.assertEqual(window.tabs.count(),1)
        window.new_document();self.assertEqual(window.tabs.count(),2)
        self.assertEqual(window.editor().document().isModified(),False)
        # Open the actual dialogs without an unbounded nested modal event loop.
        # A one-shot timer targeting activeModalWidget() is unreliable with
        # the macOS offscreen Qt backend.
        titles=[]
        def show_and_reject(dialog):
            dialog.show()
            self.app.processEvents()
            titles.append(dialog.windowTitle())
            self.assertTrue(dialog.isVisible())
            dialog.reject()
            return QDialog.DialogCode.Rejected
        try:
            with patch.object(QDialog,"exec",show_and_reject):
                window.show_about();window.show_settings()
            self.assertEqual(titles,["About NexaPage","NexaPage Settings"])
            self.assertEqual(window.tabs.count(),2)
        finally:
            for i in range(window.tabs.count()):
                window.tabs.widget(i).editor.document().setModified(False)
            window.close();self.app.processEvents()

    def test_isolated_recovery_does_not_prompt_or_remove_snapshot(self):
        root=Path(self.tmp.name)/"recovery-isolation"
        recovery=root/"data"/"recovery";recovery.mkdir(parents=True)
        existing=recovery/"existing.nxp"
        save_document(existing,"<p>اردو</p>",self.editor.page)
        data=existing.read_bytes()
        settings=QSettings(str(root/"settings.ini"),QSettings.Format.IniFormat)
        # A previously saved recovery file must not block automated checks.
        window=MainWindow(settings=settings,data_dir=root/"data",restore_recovery=False)
        try:
            self.assertEqual(window.tabs.count(),1)
            self.assertEqual(window.recovery,recovery)
            self.assertEqual(existing.read_bytes(),data)
        finally:
            window.close();self.app.processEvents()
        self.assertEqual(existing.read_bytes(),data)

if __name__=="__main__": unittest.main()
