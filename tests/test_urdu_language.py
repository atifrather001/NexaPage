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
from nexapage.urdu import language,normalise_urdu,starter_lookup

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

    def test_roman_inflections_and_distinct_endings(self):
        cases = {
            "rahay":"رہے", "rahey":"رہے", "rahe":"رہے", "rahi":"رہی",
            "milnay":"ملنے", "milney":"ملنے", "milne":"ملنے", "milna":"ملنا",
            "milti":"ملتی", "miltay":"ملتے", "milta":"ملتا",
            "gaye":"گئے", "gayi":"گئی", "gay":"گے", "gi":"گی",
            "likhnay":"لکھنے", "likhtay":"لکھتے", "likhti":"لکھتی",
            "parhnay":"پڑھنے", "parhtay":"پڑھتے", "padhney":"پڑھنے",
            "jaanay":"جانے", "jaannay":"جاننے", "honay":"ہونے",
            "karnay":"کرنے", "khaatay":"کھاتے", "dekhney":"دیکھنے",
            "samajhnay":"سمجھنے", "bolnay":"بولنے", "sochnay":"سوچنے",
            "bhejnay":"بھیجنے", "chhornay":"چھوڑنے", "khareednay":"خریدنے",
            "rehnay":"رہنے", "rehtay":"رہتے", "rahain":"رہیں",
            "milain":"ملیں", "milengay":"ملیں گے", "milengi":"ملیں گی",
            "karain":"کریں", "karengay":"کریں گے", "likhengi":"لکھیں گی",
            "aaonga":"آؤں گا", "aayengi":"آئیں گی",
            "jitna":"جتنا", "jitnay":"جتنے", "utnay":"اتنے",
            "apnay":"اپنے", "purane":"پرانے",
        }
        for roman, urdu in cases.items():
            with self.subTest(roman=roman):
                for result in (self.engine.lookup(roman), starter_lookup(roman)):
                    self.assertTrue(result.automatic, result)
                    self.assertEqual(result.choices[0],urdu)
                self.assertTrue(all(self.engine.known(w) for w in urdu.split()))
        # Don't conjugate nouns/adjectives or auto-commit unvetted guesses.
        for word in ("apntay","purantay","nantay","unknownword"):
            self.assertFalse(self.engine.lookup(word).automatic,word)
        self.assertGreater(len(self.engine.roman),6000)
        self.assertEqual(self.engine.lookup("rahay",{"rahay":"راہی"}).choices[0],"راہی")

    def test_family_vocabulary_and_ambiguous_taref(self):
        cases = {
            "khala":"خالہ", "khaala":"خالہ", "khalah":"خالہ", "khaalah":"خالہ",
            "khaloo":"خالو", "mamu":"ماموں", "mamoo":"ماموں",
            "mami":"مامی", "chachi":"چچی", "phuphi":"پھوپھی",
            "taya":"تایا", "tayee":"تائی", "dadi":"دادی", "nani":"نانی",
            "taraf":"طرف", "tareef":"تعریف", "taaruf":"تعارف",
        }
        for roman,urdu in cases.items():
            for result in (starter_lookup(roman), self.engine.lookup(roman)):
                self.assertEqual(result.choices[0],urdu,roman)
                self.assertTrue(result.automatic,roman)
            self.assertTrue(self.engine.known(urdu),urdu)
        for result in (starter_lookup("taref"),self.engine.lookup("taref")):
            self.assertFalse(result.automatic)
            self.assertEqual(result.choices,("تعریف","طرف","تعارف"))
        self.assertEqual(self.engine.lookup("taref",{"taref":"طرف"}).choices[0],"طرف")
        e=Editor("Roman Urdu",FONT_NAME,20,RTL)
        for provider in (lambda:None, lambda:self.engine):
            e.engine_provider=provider;e.clear()
            QTest.keyClicks(e,"kal hum khaala ki taraf jayengay.")
            self.assertEqual(e.toPlainText(),"کل ہم خالہ کی طرف جائیں گے۔")
            e.clear();QTest.keyClicks(e,"taref ")
            self.assertEqual(e.toPlainText(),"taref ")

    def test_ne_and_naye_are_distinct(self):
        for roman in ("ne","nay","ney"):
            for result in (starter_lookup(roman),self.engine.lookup(roman)):
                self.assertTrue(result.automatic);self.assertEqual(result.choices[0],"نے")
        for result in (starter_lookup("naye"),self.engine.lookup("naye")):
            self.assertEqual(result.choices,("نئے","نے"));self.assertFalse(result.automatic)
        e=Editor("Roman Urdu",FONT_NAME,20,RTL)
        for provider in (lambda:None,lambda:self.engine):
            e.engine_provider=provider;e.clear()
            QTest.keyClicks(e,"mein naye")
            target,word=e.roman_word(existing=True)
            self.assertEqual(e.roman_result(word,target).choices,("نے","نئے"))
            QTest.keyClick(e,Qt.Key.Key_Tab)
            self.assertEqual(e.toPlainText(),"میں نے ")
            self.assertNotIn("naye",e.lexicon)
            e.clear();QTest.keyClicks(e,"naye")
            target,word=e.roman_word(existing=True)
            self.assertEqual(e.roman_result(word,target).choices,("نئے","نے"))
            QTest.keyClick(e,Qt.Key.Key_Tab);self.assertEqual(e.toPlainText(),"نئے ")
            e.clear();QTest.keyClicks(e,"mein ne ");self.assertEqual(e.toPlainText(),"میں نے ")
            e.clear();QTest.keyClicks(e,"maine ");self.assertEqual(e.toPlainText(),"میں نے ")

    def test_tak_and_bakhsh_variants(self):
        examples = {
            "tak":"تک", "takk":"تک", "teek":"ٹھیک", "jabtak":"جب تک",
            "bakshay":"بخشے", "bakhshay":"بخشے", "bakshe":"بخشے", "bakhshe":"بخشے",
            "bakshna":"بخشنا", "bakhshna":"بخشنا", "bakshain":"بخشیں",
            "bakhshen":"بخشیں", "bakhshish":"بخشش", "abba":"ابا",
        }
        for roman,urdu in examples.items():
            for result in (starter_lookup(roman),self.engine.lookup(roman)):
                self.assertEqual(result.choices[0],urdu,roman)
                self.assertTrue(result.automatic,roman)
        for result in (starter_lookup("tek"),self.engine.lookup("tek")):
            self.assertEqual(result.choices,("تک","ٹھیک","ٹیک"))
            self.assertFalse(result.automatic)
        e=Editor("Roman Urdu",FONT_NAME,20,RTL)
        for provider in (lambda:None,lambda:self.engine):
            e.engine_provider=provider;e.clear()
            QTest.keyClicks(e,"jab tek");QTest.keyClick(e,Qt.Key.Key_Tab)
            self.assertEqual(e.toPlainText(),"جب تک ")
            self.assertNotIn("tek",e.lexicon)
            e.clear();QTest.keyClicks(e,"allah abba ji ko bakshay.")
            self.assertEqual(e.toPlainText(),"اللہ ابا جی کو بخشے۔")

    def test_context_model_signature_and_ranking(self):
        model=self.engine.context_model
        self.assertGreater(model.metadata["training_tokens"],6_000_000)
        self.assertGreater(len(model.bigram),77_000)
        self.assertGreater(len(model.trigram),38_000)
        cases=[
            ("taref","خالہ کی "," جائیں گے","طرف"),
            ("taref","انہوں نے اس کی "," کی","تعریف"),
            ("naye","میں "," کپڑے پہنوں گا","نئے"),
            ("naye","میں "," کتاب پڑھی","نے"),
            ("sher","ایک "," سناؤ","شعر"),
            ("sher","جنگل میں "," رہتا ہے","شیر"),
            ("hal","مسئلے کا "," تلاش کرو","حل"),
            ("hal","آپ کا "," کیسا ہے","حال"),
            ("aam","میں "," کھاتا ہوں","آم"),
            ("aam","یہ ایک "," آدمی ہے","عام"),
            ("ke","امید ہے "," وہ آئے گا","کہ"),
            ("ke","آپ "," گھر","کے"),
        ]
        for key,before,after,expected in cases:
            r=self.engine.lookup_contextual(key,before=before,after=after)
            self.assertEqual(r.choices[0],expected,(key,before,after,r))
        self.assertFalse(self.engine.lookup_contextual("naye",before="میں ").automatic)
        self.assertFalse(self.engine.lookup_contextual("unknownword",before="میں ",after=" کتاب پڑھی").automatic)
        self.assertEqual(self.engine.lookup_contextual("sher",{"sher":"شعر"},before="جنگل ").choices[0],"شعر")
        self.assertEqual(self.engine.convert_text("umeed hai ke woh aaye ga"),"امید ہے کہ وہ آئے گا")
        self.assertEqual(self.engine.convert_text("aap ke ghar"),"آپ کے گھر")
        self.assertIn("https://example.com",self.engine.convert_text("https://example.com"))

    def test_context_learning_and_editor_lookahead(self):
        e=Editor("Roman Urdu",FONT_NAME,20,RTL);e.engine_provider=lambda:self.engine
        QTest.keyClicks(e,"umeed hai ke ")
        self.assertEqual(e.toPlainText(),"امید ہے کہ ")
        e.clear();QTest.keyClicks(e,"aap ke ghar ")
        self.assertEqual(e.toPlainText(),"آپ کے گھر ")
        e.clear();e.setPlainText("کل ہم خالہ کی taref جائیں گے۔")
        c=e.textCursor();c.setPosition(len("کل ہم خالہ کی "));c.setPosition(c.position()+5,QTextCursor.MoveMode.KeepAnchor);e.setTextCursor(c)
        target,word=e.roman_word(existing=True)
        self.assertEqual(e.roman_result(word,target).choices[0],"طرف")
        QTest.keyClick(e,Qt.Key.Key_Tab)
        self.assertEqual(e.toPlainText(),"کل ہم خالہ کی طرف جائیں گے۔")
        self.assertNotIn("taref",e.lexicon)
        self.assertTrue(e.context_preferences)
        e.undo();self.assertEqual(e.toPlainText(),"کل ہم خالہ کی taref جائیں گے۔")
        e.clear();e.setPlainText("میں naye کپڑے پہنوں گا")
        c=e.textCursor();c.setPosition(len("میں "));c.setPosition(c.position()+4,QTextCursor.MoveMode.KeepAnchor);e.setTextCursor(c)
        target,word=e.roman_word(existing=True)
        self.assertEqual(e.roman_result(word,target).choices[0],"نئے")
        e.context_enabled=False;e.clear();QTest.keyClicks(e,"umeed hai ke ")
        self.assertEqual(e.toPlainText(),"امید ہے کے ")

    def test_expanded_aksharantar_candidates(self):
        self.assertGreater(len(self.engine.expanded),81000)
        self.assertGreater(self.engine.expanded_pair_count,85000)
        self.assertGreater(len(set(self.engine.roman)|set(self.engine.expanded)),87000)
        for key,value in (("ajizana","عاجزانہ"),("zamanaten","ضمانتیں"),("kamaalaat","کمالات"),("khushgawar","خوشگوار"),("humdardi","ہمدردی")):
            result=self.engine.lookup(key)
            self.assertEqual(result.choices[0],value)
            self.assertFalse(result.automatic)
            self.assertEqual(result.source,"Expanded dictionary")
        self.assertEqual(self.engine.lookup("khaala").choices[0],"خالہ")
        self.assertTrue(self.engine.lookup("khaala").automatic)
        self.assertEqual(self.engine.convert_text("ajizana unknownword"),"ajizana unknownword")
        e=Editor("Roman Urdu",FONT_NAME,20,RTL);e.engine_provider=lambda:self.engine
        QTest.keyClicks(e,"zamanaten");QTest.keyClick(e,Qt.Key.Key_Tab)
        self.assertEqual(e.toPlainText(),"ضمانتیں ")
        self.assertEqual(e.lexicon["zamanaten"],"ضمانتیں")

    def test_real_sentences_and_editor_commit(self):
        sentences = [
            ("aaj mausam kaisa rahay ga?", "آج موسم کیسا رہے گا؟"),
            ("mein aap se milnay kal aaonga.", "میں آپ سے ملنے کل آؤں گا۔"),
            ("hum likhtay hain aur parhtay hain.", "ہم لکھتے ہیں اور پڑھتے ہیں۔"),
            ("aaj barish honay ka imkaan hai.", "آج بارش ہونے کا امکان ہے۔"),
            ("woh dekhney aayen gay.", "وہ دیکھنے آئیں گے۔"),
            ("hum samajhnay ki koshish karain gay.", "ہم سمجھنے کی کوشش کریں گے۔"),
            ("mein aap se milnay aa raha hoon.", "میں آپ سے ملنے آ رہا ہوں۔"),
        ]
        e=Editor("Roman Urdu",FONT_NAME,20,RTL)
        for roman, expected in sentences:
            with self.subTest(roman=roman):
                self.assertEqual(self.engine.convert_text(roman[:-1]), expected[:-1])
                e.clear()
                QTest.keyClicks(e,roman)
                self.assertEqual(e.toPlainText(),expected)
        # The background-load path must agree with the completed engine.
        e.clear()
        e.engine_provider=lambda:None
        QTest.keyClicks(e,"aaj mausam kaisa rahay ga?")
        self.assertEqual(e.toPlainText(),"آج موسم کیسا رہے گا؟")
        e.clear()
        QTest.keyClicks(e,"milnay")
        QTest.keyClick(e,Qt.Key.Key_Return)
        self.assertEqual(e.toPlainText(),"ملنے\n")

    def test_informal_future_and_typo_suggestions(self):
        for roman,urdu in {
            "ayong":"آؤں","aayong":"آؤں","ayonga":"آؤں گا","ayongi":"آؤں گی",
            "aayoon":"آؤں","aoun":"آؤں","aon":"آؤں","jaong":"جاؤں",
            "jaoun":"جاؤں","jayonga":"جاؤں گا","karonga":"کروں گا",
            "milongi":"ملوں گی","peeyonga":"پیوں گا",
        }.items():
            with self.subTest(roman=roman):
                self.assertEqual(self.engine.lookup(roman).choices[0],urdu)
                self.assertTrue(self.engine.lookup(roman).automatic)
                self.assertEqual(starter_lookup(roman).choices[0],urdu)
        self.assertEqual(self.engine.convert_text("kal mein aap ke ghar ayong ga"),
                         "کل میں آپ کے گھر آؤں گا")
        self.assertEqual(self.engine.convert_text("kal mein aap ke ghar ayonga"),
                         "کل میں آپ کے گھر آؤں گا")
        # A transposition in a known Roman form is offered but not silently
        # applied. Preserve unrelated English and URLs.
        typo=self.engine.lookup("mialnay")
        self.assertIn("ملنے",typo.choices)
        self.assertFalse(typo.automatic)
        self.assertFalse(self.engine.lookup("unknownword").automatic)

    def test_revisit_unconverted_word(self):
        root=Path(self.tmp.name)/"revisit"
        w=MainWindow(settings=QSettings(str(root/"settings.ini"),QSettings.Format.IniFormat),
                     data_dir=root/"data",restore_recovery=False)
        w.engine=self.engine;w.show();self.app.processEvents()
        e=w.editor()
        try:
            QTest.keyClicks(e,"kal mein aap ke ghar ayong ga ")
            self.assertEqual(e.toPlainText(),"کل میں آپ کے گھر آؤں گا ")
            # Reproduce the screenshot in an already saved document with a
            # Latin word selected; emoji ensures correct UTF-16 offsets.
            e.setPlainText("😀 کل میں آپ کے گھر ayong گا")
            prefix="😀 کل میں آپ کے گھر "
            start=len(prefix.encode("utf-16-le"))//2
            c=e.textCursor();c.setPosition(start);c.setPosition(start+5,QTextCursor.MoveMode.KeepAnchor);e.setTextCursor(c)
            self.assertEqual(w.visible_candidates[0],"آؤں")
            self.assertIn("Replace word",w.suggest_info.text())
            w.pick_candidate(0)
            self.assertEqual(e.toPlainText(),"😀 کل میں آپ کے گھر آؤں گا")
            e.undo();self.assertEqual(e.toPlainText(),"😀 کل میں آپ کے گھر ayong گا")
            # Clicking within a missed word also offers the full word.
            c=e.textCursor();c.setPosition(start+2);e.setTextCursor(c)
            self.assertEqual(w.visible_candidates[0],"آؤں")
            QTest.keyClick(e,Qt.Key.Key_Tab)
            self.assertEqual(e.toPlainText(),"😀 کل میں آپ کے گھر آؤں گا")
            # Keep English with a selected word must not delete the word.
            e.setPlainText("test")
            c=e.textCursor();c.select(QTextCursor.SelectionType.Document);e.setTextCursor(c)
            w.keep_roman();self.assertEqual(e.toPlainText(),"test")
            e.setPlainText("example.com")
            c=e.textCursor();c.setPosition(4);e.setTextCursor(c)
            self.assertEqual(w.visible_candidates,[])
        finally:
            e.document().setModified(False);w.close()

    def test_keyboard_candidate_shortcuts(self):
        e=Editor("Roman Urdu",FONT_NAME,20,RTL)
        QTest.keyClicks(e,"chacha")
        QTest.keyClick(e,Qt.Key.Key_Tab)
        self.assertEqual(e.toPlainText(),"چچا ")
        e.clear();QTest.keyClicks(e,"mein")
        candidates=e.roman_result("mein").choices
        self.assertGreaterEqual(len(candidates),2)
        QTest.keyClick(e,Qt.Key.Key_2,Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(e.toPlainText(),candidates[1]+" ")
        self.assertEqual(e.lexicon["mein"],candidates[1])
        # A shortcut on an existing word replaces it without adding spaces.
        e.setPlainText("😀 mein گھر")
        c=e.textCursor();c.setPosition(3);c.setPosition(7,QTextCursor.MoveMode.KeepAnchor);e.setTextCursor(c)
        QTest.keyClick(e,Qt.Key.Key_1,Qt.KeyboardModifier.MetaModifier)
        self.assertEqual(e.toPlainText(),"😀 "+candidates[1]+" گھر")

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
            e=w.editor();QTest.keyClicks(e,"rahay")
            self.assertEqual(w.visible_candidates[0],"رہے")
            self.assertEqual(w.suggest_info.text(),"Space accepts")
            QTest.keyClicks(e," ")
            self.assertEqual(e.toPlainText(),"رہے ")
            e.clear()
            QTest.keyClicks(e,"milnay")
            self.assertEqual(w.visible_candidates[0],"ملنے")
            w.pick_candidate(0)
            self.assertEqual(e.toPlainText(),"ملنے ")
            e.clear();QTest.keyClicks(e,"mausam")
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
