"""Regression tests for the publishing workspace."""
import os
import tempfile
import unittest
import zipfile
import json
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtCore import Qt,QSettings
from PySide6.QtGui import QTextCursor
from PySide6.QtPrintSupport import QPrinter
from PySide6.QtTest import QTest
from nexapage.app import MainWindow,create_app
from nexapage.document import PageSettings,open_document,save_document
from nexapage.keyboard import candidates,ROMAN

class WorkspaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.app=create_app(isolated=True)


    def setUp(self):
        root=Path(self.tmp.name)/self._testMethodName
        settings=QSettings(str(root/"settings.ini"),QSettings.Format.IniFormat)
        self.window=MainWindow(settings=settings,data_dir=root/"data",restore_recovery=False)
        self.window.resize(1440,940)
        self.window.show()
        self.app.processEvents()
        self.ed=self.window.editor()

    def tearDown(self):
        for i in range(self.window.tabs.count()):
            self.window.tabs.widget(i).editor.document().setModified(False)
        self.window.close()
        self.app.processEvents()

    def test_native_canvas_input_and_zoom(self):
        self.window.mode_combo.setCurrentText("Urdu phonetic")
        c=self.window.current_canvas()
        self.assertFalse(self.ed.document().isModified())
        c.scroll_to_top()
        point=c.view.mapFromScene(c.proxy.mapToScene(c.paper.rect().topRight()))
        point.setX(point.x()-120);point.setY(point.y()+120)
        QTest.mouseClick(c.view.viewport(),Qt.MouseButton.LeftButton,pos=point)
        QTest.keyClicks(c.view,"slam")
        self.assertEqual(self.ed.toPlainText(),"سلام")
        html=self.ed.toHtml()
        self.ed.document().setModified(False)
        self.window.set_zoom(150)
        self.assertEqual(c.zoom,1.5)
        self.assertEqual(self.ed.toHtml(),html)
        self.assertFalse(self.ed.document().isModified())

    def test_outline_search_and_style_roundtrip(self):
        self.ed.setPlainText("عنوان\nیہ ایک مضمون ہے۔\nعنوان")
        c=self.ed.textCursor();c.movePosition(QTextCursor.MoveOperation.Start);self.ed.setTextCursor(c)
        self.window.apply_style(2)
        self.assertEqual(self.ed.textCursor().blockFormat().headingLevel(),1)
        self.assertEqual(self.window.outline.count(),1)
        self.window.search.setText("عنوان")
        self.assertEqual(self.window.find_count.text(),"2 found")
        self.window.find_next()
        self.assertEqual(self.ed.textCursor().selectedText(),"عنوان")
        self.window.jump_outline(self.window.outline.item(0))
        self.assertEqual(self.ed.textCursor().position(),0)
        path=Path(self.tmp.name)/"outline.nxp";save_document(path,self.ed.toHtml(),self.ed.page)
        html,page=open_document(path)
        reopened=self.window.new_document(html=html,page=page)
        self.assertEqual(reopened.document().begin().blockFormat().headingLevel(),1)

    def test_asymmetric_margins_and_print(self):
        page=PageSettings("A3",True,22,10,15,20,25)
        self.window.set_page(page)
        c=self.window.current_canvas()
        self.assertGreater(c.sheet_w,c.sheet_h)
        self.assertEqual(c.margins,tuple(round(v*c.mmpx) for v in page.margins_mm()))
        self.assertEqual(page.margins_mm(),(10,15,20,25))
        self.ed.setPlainText("Unicode — اردو")
        path=Path(self.tmp.name)/"page.nxp";save_document(path,self.ed.toHtml(),page)
        with zipfile.ZipFile(path) as z:self.assertEqual(json.loads(z.read("manifest.json"))["version"],2)
        self.assertEqual(open_document(path)[1],page)
        pdf=Path(self.tmp.name)/"page.pdf";p=self.window.printer(self.ed)
        p.setOutputFormat(QPrinter.OutputFormat.PdfFormat);p.setOutputFileName(str(pdf))
        self.window.print_layout(self.ed,p)
        self.assertTrue(pdf.read_bytes().startswith(b"%PDF"))

    def test_legacy_document_and_dictionary(self):
        path=Path(self.tmp.name)/"legacy.nxp";save_document(path,"<p>اردو</p>",PageSettings())
        with zipfile.ZipFile(path) as z:self.assertEqual(json.loads(z.read("manifest.json"))["version"],1)
        self.assertEqual(open_document(path)[1],PageSettings())
        self.assertGreater(len(ROMAN),300)
        self.assertEqual(candidates("shukriya",{"shukriya":"مہربانی"}),["مہربانی","شکریہ"])
        self.assertEqual(candidates("unknownword"),[])
        self.ed.lexicon["nexapage"]="نیکسا پیج";self.ed.mode="Roman Urdu"
        QTest.keyClicks(self.ed,"nexapage ")
        self.assertEqual(self.ed.toPlainText(),"نیکسا پیج ")

if __name__=="__main__":unittest.main()
