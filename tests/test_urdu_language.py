"""Regression coverage for offline Urdu word input and proofreading."""
import os
import tempfile
import unittest
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtCore import Qt,QSettings
from PySide6.QtGui import QTextCursor
from PySide6.QtTest import QTest
from nexapage.app import Editor,MainWindow,create_app,FONT_NAME,RTL
from nexapage.urdu import language,normalise_urdu

class UrduLanguageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=create_app(isolated=True);cls.engine=language()
        cls.tmp=tempfile.TemporaryDirectory()

    def test_actual_bundled_dictionary(self):
        self.assertGreater(len(self.engine.words),100000)
        self.assertGreater(len(self.engine.roman),1100)
        for word in ("پاکستان","اردو","خوبصورت","تعلیمی","ذریعہ","مسئلہ","محبت","ضرورت","موسم","محمد"):
            self.assertTrue(self.engine.known(word),word)
        self.assertTrue(self.engine.known("مُحَبَّت"))
        self.assertEqual(normalise_urdu("كتاب"),"کتاب")

    def test_full_phrases_and_variants(self):
        for roman,expected in [
            ("kal mausam saaf hoga","کل موسم صاف ہوگا"),
            ("aap kaisay hain","آپ کیسے ہیں"),
            ("mein aaj urdu likhna seekh raha hoon","میں آج اردو لکھنا سیکھ رہا ہوں"),
            ("mujhy urdu likhni hy","مجھے اردو لکھنی ہے"),
            ("bht shukria","بہت شکریہ"),
            ("zroorat hifazat taleemi","ضرورت حفاظت تعلیمی"),
        ]:
            self.assertEqual(self.engine.convert_text(roman),expected)
        self.assertEqual(self.engine.convert_text("unknownword 123 اردو"),"unknownword 123 اردو")
        self.assertFalse(self.engine.lookup("unknownword").automatic)
        self.assertEqual(self.engine.lookup("kal",{"kal":"کَل"}).choices[0],"کَل")

    def test_actual_editor_boundaries_and_manual_choice(self):
        e=Editor("Roman Urdu",FONT_NAME,20,RTL)
        QTest.keyClicks(e,"kal mausam saaf hoga ")
        self.assertEqual(e.toPlainText(),"کل موسم صاف ہوگا ")
        QTest.keyClicks(e,"unknownword ")
        self.assertTrue(e.toPlainText().endswith("unknownword "))
        e.clear();QTest.keyClicks(e,"mujhy urdu likhni hy.")
        self.assertEqual(e.toPlainText(),"مجھے اردو لکھنی ہے۔")
        e.clear();QTest.keyClicks(e,"mosam")
        self.assertTrue(e.convert_roman("موسم",remember=True,explicit=True))
        self.assertEqual(e.lexicon["mosam"],"موسم")

    def test_spelling_selection_preserves_format_and_unicode_offsets(self):
        e=Editor("Roman Urdu",FONT_NAME,20,RTL)
        e.setPlainText("😀 اردو زروت اور مسلہ")
        before=e.toHtml();e.document().setModified(False)
        issues=e.proofread(self.engine)
        self.assertEqual([i[2] for i in issues],["زروت","مسلہ"])
        self.assertEqual(e.toHtml(),before)
        self.assertFalse(e.document().isModified())
        self.assertEqual(len(e.extraSelections()),2)
        self.assertEqual(self.engine.suggest("زروت")[0],"ضرورت")
        self.assertEqual(self.engine.suggest("مسلہ")[0],"مسئلہ")
        self.assertTrue(e.replace_issue(issues[0],"ضرورت"))
        self.assertEqual(e.toPlainText(),"😀 اردو ضرورت اور مسلہ")
        self.assertEqual([i[2] for i in e.proofread(self.engine)],["مسلہ"])
        e.undo();self.assertEqual(e.toPlainText(),"😀 اردو زروت اور مسلہ")

    def test_optional_correction_and_private_dictionary(self):
        e=Editor("Roman Urdu",FONT_NAME,20,RTL)
        e.insertPlainText("زروت");QTest.keyClicks(e," ")
        self.assertEqual(e.toPlainText(),"زروت ")
        e.clear();e.auto_correct=True;e.insertPlainText("زروت");QTest.keyClicks(e," ")
        self.assertEqual(e.toPlainText(),"ضرورت ")
        e.undo();self.assertEqual(e.toPlainText(),"زروت")
        personal="نیکساعلمیلفظ"
        self.assertFalse(self.engine.known(personal))
        self.engine.learn(personal)
        try:self.assertTrue(self.engine.known(personal))
        finally:self.engine.user_words.discard(personal)

    def test_review_panel_candidates_and_mode_migration(self):
        root=Path(self.tmp.name)/"proofing"
        settings=QSettings(str(root/"settings.ini"),QSettings.Format.IniFormat);settings.setValue("input","Urdu phonetic");settings.setValue("word_input_v3",False)
        w=MainWindow(settings=settings,data_dir=root/"data",restore_recovery=False);w.show();self.app.processEvents();w.engine=self.engine
        try:
            self.assertEqual(w.editor().mode,"Roman Urdu")
            e=w.editor();QTest.keyClicks(e,"mausam")
            self.assertEqual(w.visible_candidates[0],"موسم")
            w.pick_candidate(0)
            self.assertEqual(e.toPlainText(),"موسم ")
            e.setPlainText("زروت اور مسلہ")
            w.show_proofing()
            self.assertEqual(w.issue_list.count(),2)
            w.select_issue(w.issue_list.item(0))
            self.assertEqual(w.correction_box.currentText(),"ضرورت")
            w.replace_spelling();self.assertEqual(e.toPlainText(),"ضرورت اور مسلہ")
            w.set_proofing(False);self.assertEqual(e.extraSelections(),[])
            w.mode_combo.setCurrentText("Urdu phonetic")
            self.assertFalse(w.suggestion_bar.isVisible())
        finally:
            e.document().setModified(False);w.close()

if __name__=="__main__":unittest.main()
