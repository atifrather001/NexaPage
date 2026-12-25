"""Check for Updates against a made-up GitHub on this computer."""
import hashlib
import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QEventLoop, QTimer
from nexapage import updates
from nexapage.app import ASSETS, create_app
from nexapage.updates import Updater, UpdateWindow, installer_name, is_newer

NAME = "NexaPage-9.0.0-macOS-arm64.dmg"
BODY = b"installer" * 200000


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        code, body = self.server.pages.get(self.path, (404, b"missing"))
        if self.path.endswith(NAME):
            self.server.downloads += 1
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except OSError:
            pass  # the app cancelled

    def log_message(self, *args):
        pass


class UpdateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(isolated=True)

    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.downloads = 0
        self.base = f"http://127.0.0.1:{self.server.server_port}/NexaPage"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        repository = patch.object(updates, "REPOSITORY", self.base)
        repository.start()
        self.addCleanup(repository.stop)
        self.opened = []
        self.updater = Updater(current="0.3.2", downloads=self.tmp.name, name_for=lambda v: NAME,
                               open_file=lambda path: self.opened.append(path.name) or True, api=self.base + "/latest")
        self.addCleanup(self.updater.cancel)
        self.publish()

    def publish(self, tag="v9.0.0", code=200, body=BODY, **asset):
        entry = {"name": NAME, "state": "uploaded", "size": len(BODY), "digest": "sha256:" + hashlib.sha256(BODY).hexdigest(),
                 "browser_download_url": f"{self.base}/releases/download/v9.0.0/{NAME}", **asset}
        self.server.pages = {"/NexaPage/latest": (200, json.dumps({"tag_name": tag, "assets": [entry]}).encode()),
                             f"/NexaPage/releases/download/v9.0.0/{NAME}": (code, body)}

    def run_check(self):
        loop = QEventLoop()
        self.updater.changed.connect(lambda: None if self.updater.busy else loop.quit())
        QTimer.singleShot(10000, loop.quit)
        self.updater.run()
        if self.updater.busy:
            loop.exec()
        return self.updater.status

    def files(self):
        return sorted(os.listdir(self.tmp.name))

    def test_versions_and_installer_names(self):
        self.assertTrue(is_newer("0.10.0", "0.9.9") and is_newer("v1.0.0", "0.99.0"))
        self.assertFalse(is_newer("0.3.2", "0.3.2") or is_newer("0.3.1", "0.3.2") or is_newer("junk", "0.1.0"))
        self.assertEqual(installer_name("0.4.0", "darwin", "arm64"), "NexaPage-0.4.0-macOS-arm64.dmg")
        self.assertEqual(installer_name("0.4.0", "win32", "AMD64"), "NexaPage-0.4.0-Windows-x64-Setup.exe")
        self.assertIsNone(installer_name("0.4.0", "linux", "x86_64"))

    def test_downloads_checks_and_opens_once(self):
        self.assertEqual(self.run_check(), "ready")
        self.assertEqual((self.files(), self.opened), ([NAME], [NAME]))
        self.assertEqual((Path(self.tmp.name) / NAME).read_bytes(), BODY)
        self.assertEqual(self.run_check(), "ready")  # the same file is used again
        self.assertEqual((self.files(), self.server.downloads), ([NAME], 1))

    def test_other_file_with_the_same_name_is_kept(self):
        (Path(self.tmp.name) / NAME).write_bytes(b"mine")
        self.assertEqual(self.run_check(), "ready")
        self.assertEqual((Path(self.tmp.name) / NAME).read_bytes(), b"mine")
        self.assertEqual(self.opened, ["NexaPage-9.0.0-macOS-arm64 (2).dmg"])

    def test_up_to_date(self):
        self.publish(tag="v0.3.2")
        self.assertEqual(self.run_check(), "current")
        self.assertEqual((self.files(), self.opened), ([], []))

    def test_nothing_unverified_is_kept_or_opened(self):
        for change, message in [({"body": b"x" * len(BODY)}, "damaged"), ({"body": BODY[:-9]}, "damaged"), ({"digest": None}, "verified"),
                                ({"browser_download_url": "https://example.com/" + NAME}, "verified"),
                                ({"name": "other.zip"}, "isn't available yet"), ({"code": 404}, "error 404"), ({"tag": "nightly"}, "couldn't be read")]:
            with self.subTest(change=str(change)[:60]):
                self.publish(**change)
                self.assertEqual(self.run_check(), "error")
                self.assertIn(message, self.updater.error)
                self.assertEqual((self.files(), self.opened), ([], []))

    def test_github_unreachable(self):
        self.updater.api = "https://127.0.0.1:1/latest"
        self.assertEqual(self.run_check(), "error")
        self.assertIn("internet connection", self.updater.error)

    def test_cancel_leaves_nothing_behind(self):
        def cancel():
            if self.updater.status == "downloading":
                self.updater.cancel()
        self.updater.changed.connect(cancel)
        self.assertEqual(self.run_check(), "idle")
        self.assertEqual((self.files(), self.opened), ([], []))

    def test_window_follows_the_update(self):
        quits = []
        window = UpdateWindow(self.updater, lambda: quits.append(True), ASSETS / "icon.png")
        window.check()
        self.assertEqual((window.act.text(), window.bar.isHidden()), ("Cancel", False))
        loop = QEventLoop()
        self.updater.changed.connect(lambda: None if self.updater.busy else loop.quit())
        QTimer.singleShot(10000, loop.quit)
        loop.exec()
        self.assertEqual((window.act.text(), window.later.isHidden(), window.bar.isHidden()), ("Quit NexaPage", False, True))
        window.act.click()
        self.assertEqual((quits, window.isVisible()), ([True], False))

        window.check()
        window.close()  # closing the window during a check stops it
        self.assertEqual(self.updater.status, "idle")


if __name__ == "__main__":
    unittest.main()
