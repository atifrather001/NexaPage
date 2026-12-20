import tempfile
import unittest
import zipfile
from pathlib import Path
from nexapage.document import PageSettings, open_document, save_document, sanitize_html, MAX_HTML
from nexapage.keyboard import key_for, candidates

class DocumentTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.nxp";page=PageSettings("Letter",True,24)
            save_document(p,'<p dir="rtl" style="font-family: Noto Nastaliq Urdu">پاکستان <b>ہے</b> — English</p>',page)
            html,reopened=open_document(p)
            self.assertEqual(page,reopened)
            self.assertIn("پاکستان",html);self.assertIn("<b>ہے</b>",html);self.assertIn('dir="rtl"',html)

    def test_imports_keep_unicode(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.txt";p.write_text("اردو\nEnglish & <text>",encoding="utf-8")
            html,_=open_document(p)
            self.assertIn("اردو",html);self.assertIn("English &amp; &lt;text&gt;",html)

    def test_external_resources_filtered(self):
        clean=sanitize_html('<p onclick="bad()" style="background:url(file:///secret)">hello</p><img src="file:///secret"><script>bad()</script><iframe src="https://example.com">bad</iframe>')
        self.assertNotIn("file:",clean);self.assertNotIn("onclick",clean);self.assertNotIn("script",clean);self.assertNotIn("bad",clean)

    def test_invalid_archive_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.nxp"
            with zipfile.ZipFile(p,"w") as z:z.writestr("../a","a")
            with self.assertRaises(ValueError):open_document(p)

    def test_invalid_page_rejected(self):
        for page in [PageSettings("Unknown"),PageSettings(margin_mm=100),PageSettings(landscape="no")]:
            with self.assertRaises(ValueError):page.validate()

    def test_input_mapping(self):
        self.assertEqual("".join(key_for("Urdu phonetic",x) for x in "slam"),"سلام")
        self.assertEqual(key_for("Arabic","b"),"لا")
        self.assertEqual(key_for("System / English","a"),"a")
        self.assertEqual(candidates("Assalam"),["السلام"])
        self.assertEqual(candidates("unknownword"),[])

if __name__=="__main__": unittest.main()
