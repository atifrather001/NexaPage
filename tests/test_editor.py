import os
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtCore import Qt, QSettings, QTimer, QPoint
from PySide6.QtGui import QImage, QColor, QTextCursor, QFont, QPalette
from PySide6.QtPrintSupport import QPrinter, QPrintDialog, QPrintPreviewDialog
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QColorDialog, QDialog, QPushButton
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

    def test_home_colour_palettes_preserve_format_and_roundtrip(self):
        root=Path(self.tmp.name)/"colours"
        window=MainWindow(settings=QSettings(str(root/"settings.ini"),QSettings.Format.IniFormat),data_dir=root/"data",restore_recovery=False)
        try:
            window.show();self.app.processEvents()
            ed=window.editor();ed.setPlainText("اردو English")
            cursor=ed.textCursor();cursor.setPosition(0);cursor.setPosition(4,QTextCursor.MoveMode.KeepAnchor);ed.setTextCursor(cursor)
            window.char_format(bold=True)
            def choose(highlight,label):
                button=window.colour_buttons[highlight]
                self.assertTrue(button.isVisible())
                next(a for a in button.menu().actions() if a.text()==label).trigger()
            choose(False,"Red");choose(True,"Yellow")
            self.assertEqual(ed.textCursor().selectedText(),"اردو")
            self.assertIn("color:#be263b",ed.toHtml())
            self.assertIn("background-color:#fff176",ed.toHtml())
            self.assertIn("font-weight:700",ed.toHtml())
            p=root/"colours.nxp";save_document(p,ed.toHtml(),ed.page)
            html,_=open_document(p);reopened=Editor("System / English",FONT_NAME,20,RTL);reopened.setHtml(html)
            self.assertIn("color:#be263b",reopened.toHtml())
            self.assertIn("background-color:#fff176",reopened.toHtml())
            self.assertEqual(reopened.toPlainText(),"اردو English")
            choose(True,"No highlight");self.assertNotIn("background-color:#fff176",ed.toHtml())
            self.assertIn("color:#be263b",ed.toHtml())
            ed.undo();self.assertIn("background-color:#fff176",ed.toHtml())
            ed.redo();self.assertNotIn("background-color:#fff176",ed.toHtml())
            cursor=ed.textCursor();cursor.setPosition(0);cursor.setPosition(4,QTextCursor.MoveMode.KeepAnchor);ed.setTextCursor(cursor)
            choose(False,"Default text colour")
            self.assertNotIn("color:#be263b",ed.toHtml());self.assertIn("font-weight:700",ed.toHtml())
            def choose_custom(dialog):
                dialog.setCurrentColor(QColor("#235a91"))
                dialog.accept()
                return QDialog.DialogCode.Accepted
            with patch.object(QColorDialog,"exec",choose_custom):
                choose(False,"More colours…")
            self.assertIn("color:#235a91",ed.toHtml())
            cursor=ed.textCursor();cursor.movePosition(QTextCursor.MoveOperation.End);ed.setTextCursor(cursor)
            choose(True,"Mint");ed.insertPlainText(" test");self.assertIn("background-color:#b6efb7",ed.toHtml())
        finally:
            window.editor().document().setModified(False);window.close();self.app.processEvents()

    def test_live_colour_preview_and_cancel(self):
        root=Path(self.tmp.name)/"live-colours"
        window=MainWindow(settings=QSettings(str(root/"settings.ini"),QSettings.Format.IniFormat),data_dir=root/"data",restore_recovery=False)
        try:
            window.show();self.app.processEvents()
            ed=window.editor()
            ed.setHtml('<p><span style="font-size:24pt;color:#be263b;background-color:#ffc1d9">اردو </span><span style="font-size:24pt;color:#2459ba;background-color:#b6efb7">English</span></p>')
            cursor=ed.textCursor();cursor.select(QTextCursor.SelectionType.Document);ed.setTextCursor(cursor)
            ed.document().setModified(False);ed.document().clearUndoRedoStacks()
            window.proof_timer.stop();window.engine_timer.stop()
            original=ed.toHtml()
            original_selection=ed.textCursor().selectedText()
            # Add an independent proof mark. The preview shares the same
            # display layer but must not replace the spelling underlines.
            from PySide6.QtWidgets import QTextEdit
            proof=QTextEdit.ExtraSelection();proof.cursor=QTextCursor(cursor)
            proof.format.setUnderlineColor(QColor("#d83f50"))
            ed._proof_marks=[proof];ed._refresh_colour_view()
            menu=window.colour_buttons[True].menu()
            yellow=next(a for a in menu.actions() if a.text()=="Yellow")
            pink=next(a for a in menu.actions() if a.text()=="Pink")
            def pixels(colour):
                self.app.processEvents()
                image=ed.viewport().grab().toImage()
                rgb=QColor(colour).rgb()
                return sum(image.pixel(x,y)==rgb for y in range(min(image.height(),150)) for x in range(image.width()))
            # Actual visible popup state + hover signal, not just checking
            # the document's stored HTML (the original UI masking bug).
            menu.popup(window.mapToGlobal(QPoint(40,60)));self.app.processEvents()
            menu.hovered.emit(yellow)
            self.assertEqual(ed.toHtml(),original)
            self.assertFalse(ed.document().isModified())
            self.assertFalse(ed.document().isUndoAvailable())
            self.assertEqual(ed.textCursor().selectedText(),original_selection)
            self.assertGreater(pixels("#fff176"),100)
            self.assertGreater(pixels("#be263b"),5)
            self.assertGreater(pixels("#2459ba"),5)
            self.assertEqual(len(ed.extraSelections()),2)
            menu.hovered.emit(pink);self.assertGreater(pixels("#ffc1d9"),100)
            menu.close();self.app.processEvents()
            self.assertEqual(ed.toHtml(),original)
            self.assertIsNone(ed._colour_preview)
            self.assertEqual(len(ed.extraSelections()),1)
            self.assertEqual(ed.palette().color(QPalette.ColorRole.Highlight),QColor("#b9d9ff"))
            # Selecting a swatch commits once and shows the result while
            # the original range remains selected for subsequent actions.
            yellow.trigger();self.app.processEvents()
            self.assertEqual(ed.textCursor().selectedText(),original_selection)
            self.assertGreater(pixels("#fff176"),100)
            self.assertIn("background-color:#fff176",ed.toHtml())
            self.assertIn("color:#be263b",ed.toHtml())
            ed.undo();self.assertEqual(ed.toHtml(),original)
            self.assertFalse(ed.document().isUndoAvailable())
            cursor=ed.textCursor();cursor.select(QTextCursor.SelectionType.Document);ed.setTextCursor(cursor)
            def cancel_custom(dialog):
                dialog.setCurrentColor(QColor("#00aabb"))
                self.assertGreater(pixels("#00aabb"),100)
                self.assertEqual(ed.toHtml(),original)
                return QDialog.DialogCode.Rejected
            with patch.object(QColorDialog,"exec",cancel_custom):window.text_color(True)
            self.assertEqual(ed.toHtml(),original)
            self.assertIsNone(ed._colour_preview)
            # Text-colour preview preserves the pre-existing mixed highlights.
            ed.preview_colour("#7541b5",False)
            self.assertGreater(pixels("#ffc1d9"),100)
            self.assertGreater(pixels("#b6efb7"),100)
            self.assertGreater(pixels("#7541b5"),5)
            self.assertEqual(ed.toHtml(),original)
            cursor=ed.textCursor();cursor.clearSelection();ed.setTextCursor(cursor)
            self.assertIsNone(ed._colour_preview)
            self.assertEqual(ed.palette().color(QPalette.ColorRole.Highlight),QColor("#b9d9ff"))
        finally:
            window.editor().document().setModified(False);window.close();self.app.processEvents()

    def test_home_print_and_preview_actions(self):
        root=Path(self.tmp.name)/"printing"
        window=MainWindow(settings=QSettings(str(root/"settings.ini"),QSettings.Format.IniFormat),data_dir=root/"data",restore_recovery=False)
        try:
            window.resize(1020,750);window.show();self.app.processEvents()
            home=window.ribbon.widget(0)
            buttons={b.text():b for b in home.findChildren(QPushButton)}
            ed=window.editor();ed.insertPlainText("اردو — Print")
            for label in ("Print","Print preview","PDF"):
                self.assertTrue(buttons[label].isVisible())
                self.assertLessEqual(buttons[label].geometry().right(),home.width())
            with patch.object(QPrintDialog,"exec",return_value=QDialog.DialogCode.Accepted) as dialog, patch.object(window,"print_layout") as render:
                buttons["Print"].click();dialog.assert_called_once();render.assert_called_once()
                self.assertIs(render.call_args.args[0],ed)
            with patch.object(QPrintDialog,"exec",return_value=QDialog.DialogCode.Rejected), patch.object(window,"print_layout") as render:
                buttons["Print"].click();render.assert_not_called()
            def preview(dialog):
                dialog.paintRequested.emit(window.printer(ed))
                return QDialog.DialogCode.Rejected
            with patch.object(QPrintPreviewDialog,"exec",preview), patch.object(window,"print_layout") as render:
                buttons["Print preview"].click();render.assert_called_once()
                self.assertIs(render.call_args.args[0],ed)
            printer=window.printer(ed);printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
            pdf=root/"printed.pdf";printer.setOutputFileName(str(pdf));window.print_layout(ed,printer)
            self.assertTrue(pdf.read_bytes().startswith(b"%PDF"))
        finally:
            window.editor().document().setModified(False);window.close();self.app.processEvents()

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
