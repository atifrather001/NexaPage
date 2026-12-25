"""Check for updates: one click finds the newest GitHub release, downloads the
installer for this computer into Downloads, checks it against the SHA-256 GitHub
publishes for it, and opens it. The user finishes the install.

Nothing runs on its own: the network is only used after a click.
"""
import errno
import hashlib
import json
import platform
import re
import sys
from pathlib import Path

from PySide6.QtCore import QObject, QStandardPaths, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QProgressBar, QPushButton, QVBoxLayout

from . import PRODUCT, REPOSITORY, __version__

STALL_MS = 60000  # give up when nothing arrives for this long


class UpdateError(Exception):
    """A problem whose message is shown to the user as it is."""


def parse_version(value):
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", str(value or "").strip())
    return tuple(int(part) for part in match.groups()) if match else None


def is_newer(candidate, current):
    a, b = parse_version(candidate), parse_version(current)
    return bool(a and b and a > b)


def installer_name(version, system=None, machine=None):
    """The release file for this computer, as named by the build scripts."""
    system = system or sys.platform
    machine = (machine or platform.machine()).lower()
    if system == "darwin" and machine == "arm64":
        return f"NexaPage-{version}-macOS-arm64.dmg"
    if system == "win32":
        return f"NexaPage-{version}-Windows-x64-Setup.exe"
    return None


def file_sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        while chunk := file.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def pick_installer(release, name):
    """The asset called name, once it is certain that it can be verified."""
    version = ".".join(map(str, parse_version(release["tag_name"])))
    asset = next((a for a in release.get("assets") or [] if a.get("name") == name and a.get("state") != "starter"), None)
    if not name or not asset:
        raise UpdateError(f"{PRODUCT} {version} is out, but its installer for this computer isn't available yet. Try again later.")
    digest = re.fullmatch(r"sha256:([0-9a-f]{64})", str(asset.get("digest") or "").lower())
    url = str(asset.get("browser_download_url") or "")
    if not digest or not url.lower().startswith(f"{REPOSITORY}/releases/download/".lower()):
        raise UpdateError(f"The {version} installer couldn't be verified, so it wasn't downloaded.")
    return url, digest.group(1), int(asset.get("size") or 0)


def disk_error(error):
    if error.errno in (errno.ENOSPC, errno.EDQUOT if hasattr(errno, "EDQUOT") else errno.ENOSPC):
        return UpdateError("There isn't enough free disk space for the download.")
    return UpdateError(f"{PRODUCT} can't save to your Downloads folder.")


class Updater(QObject):
    """status is idle, checking, current, downloading, ready or error."""
    changed = Signal()

    def __init__(self, parent=None, *, current=__version__, downloads=None, open_file=None, name_for=installer_name,
                 api=REPOSITORY.replace("https://github.com/", "https://api.github.com/repos/") + "/releases/latest"):
        super().__init__(parent)
        self.current, self.downloads, self.name_for, self.api = current, downloads, name_for, api
        self.open_file = open_file or (lambda path: QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))))
        self.network = QNetworkAccessManager(self)
        self.reply = self.out = self.part = None
        self.status, self.version, self.error = "idle", None, ""
        self.received = self.total = 0
        self.file, self.opened = None, False

    @property
    def busy(self):
        return self.status in ("checking", "downloading")

    def set(self, status, **values):
        self.status = status
        for key, value in values.items():
            setattr(self, key, value)
        self.changed.emit()

    def run(self):
        if self.busy:
            return
        self.set("checking", error="", version=None, received=0, total=0)
        self.request(self.api, self.checked)

    def cancel(self):
        if self.busy:
            self.stop()
            self.set("idle")

    def stop(self):
        """Drop the request and any half-finished file."""
        reply, self.reply = self.reply, None
        if reply:
            reply.abort()
            reply.deleteLater()
        if self.out:
            self.out.close()
            self.out = None
        if self.part:
            try:
                self.part.unlink(missing_ok=True)
            except OSError:
                pass
            self.part = None

    def request(self, url, finished, reading=None):
        request = QNetworkRequest(QUrl(url))
        request.setHeader(QNetworkRequest.KnownHeaders.UserAgentHeader, PRODUCT)
        request.setTransferTimeout(STALL_MS)
        reply = self.reply = self.network.get(request)
        if reading:
            reply.readyRead.connect(lambda: self.guard(reply, reading))
        reply.finished.connect(lambda: self.guard(reply, finished))

    def guard(self, reply, step):
        """Run one step of the current request and turn any failure into a message."""
        if reply is not self.reply:
            return  # cancelled
        try:
            step(reply)
        except Exception as error:
            if isinstance(error, OSError):
                error = disk_error(error)
            elif not isinstance(error, UpdateError):
                print(f"{PRODUCT}: update failed: {error!r}", file=sys.stderr)
                error = UpdateError("The update didn't work. Try again later.")
            self.stop()
            self.set("error", error=str(error))

    @staticmethod
    def http_status(reply):
        return reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)

    def finish(self, reply):
        self.reply = None
        reply.deleteLater()

    def checked(self, reply):
        code = self.http_status(reply)
        if code in (403, 429):
            raise UpdateError("GitHub is limiting requests from your network. Try again in an hour.")
        if code and code != 200:
            raise UpdateError(f"GitHub couldn't be checked (error {code}). Try again later.")
        if reply.error() != QNetworkReply.NetworkError.NoError:
            raise UpdateError("Couldn't reach GitHub. Check your internet connection and try again.")
        try:
            release = json.loads(bytes(reply.readAll().data()))
            version = parse_version(release["tag_name"])
        except (ValueError, KeyError, TypeError):
            version = None
        if not version:
            raise UpdateError("GitHub's answer couldn't be read. Try again later.")
        self.finish(reply)
        version = ".".join(map(str, version))
        if not is_newer(version, self.current):
            self.set("current")
            return
        name = self.name_for(version)
        url, self.digest, total = pick_installer(release, name)
        folder = Path(self.downloads or QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation))
        # Already downloaded earlier? Use it. A different file with that name is left alone.
        path, number = folder / name, 2
        while path.exists():
            if path.is_file() and file_sha256(path) == self.digest:
                self.version = version
                self.launch(path)
                return
            path = folder / f"{Path(name).stem} ({number}){Path(name).suffix}"
            number += 1
        folder.mkdir(parents=True, exist_ok=True)
        self.target, self.hash = path, hashlib.sha256()
        self.part = path.with_name(path.name + ".download")
        self.out = open(self.part, "wb")
        self.set("downloading", version=version, received=0, total=total)
        self.request(url, self.downloaded, self.read)

    def read(self, reply):
        if self.http_status(reply) != 200:
            return  # an error page, reported when the request finishes
        data = reply.readAll().data()
        if data:
            self.hash.update(data)
            self.out.write(data)
            self.received += len(data)
            self.changed.emit()

    def downloaded(self, reply):
        code = self.http_status(reply)
        if code and code != 200:
            raise UpdateError(f"The download failed (error {code}). Try again later.")
        if reply.error() != QNetworkReply.NetworkError.NoError:
            raise UpdateError("Couldn't reach GitHub. Check your internet connection and try again.")
        self.read(reply)
        self.out.close()
        self.out = None
        if self.hash.hexdigest() != self.digest:
            raise UpdateError("The download was damaged, so it was deleted. Try again.")
        self.part.replace(self.target)
        self.part = None
        self.finish(reply)
        self.launch(self.target)

    def launch(self, path):
        opened = bool(self.open_file(path))
        if not opened:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent)))
        self.set("ready", file=path, opened=opened)

    def describe(self):
        """Title and text for the window."""
        if self.status == "checking":
            return "Checking for updates…", ""
        if self.status == "current":
            return "You're up to date", f"{PRODUCT} {self.current} is the newest version."
        if self.status == "downloading":
            return "A new version is available", f"Downloading {PRODUCT} {self.version}: {round(self.received / 1e6)} of {round(self.total / 1e6)} MB"
        if self.status == "ready":
            if not self.opened:
                how = f"It's in your Downloads folder. Quit {PRODUCT}, then open it from there."
            elif sys.platform == "darwin":
                how = f"Quit {PRODUCT}, then drag the new one into Applications and choose Replace."
            else:
                how = f"Quit {PRODUCT}, then follow the installer."
            return f"{PRODUCT} {self.version} is ready to install", f"{PRODUCT} {self.version} is downloaded. {how}"
        if self.status == "error":
            return "The update didn't finish", self.error
        return "Check for Updates", ""


class UpdateWindow(QDialog):
    """A small window of its own. Closing it stops a check or download."""

    def __init__(self, updater, quit_app, icon, parent=None):
        super().__init__(parent)
        self.updater, self.quit_app = updater, quit_app
        self.setWindowTitle("Check for Updates")
        self.setFixedSize(460, 190)
        outer = QHBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 20)
        outer.setSpacing(18)
        logo = QLabel()
        pixmap = QPixmap(str(icon)).scaled(112, 112, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        pixmap.setDevicePixelRatio(2)
        logo.setPixmap(pixmap)
        outer.addWidget(logo, 0, Qt.AlignmentFlag.AlignTop)
        column = QVBoxLayout()
        column.setSpacing(6)
        outer.addLayout(column, 1)
        self.title = QLabel()
        self.title.setObjectName("panelTitle")
        self.text = QLabel()
        self.text.setObjectName("muted")
        self.text.setWordWrap(True)
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(8)
        self.bar.setAccessibleName("Download progress")
        column.addWidget(self.title)
        column.addWidget(self.text)
        column.addSpacing(4)
        column.addWidget(self.bar)
        column.addStretch()
        row = QHBoxLayout()
        row.addStretch()
        self.later = QPushButton()
        self.later.setAutoDefault(False)
        self.later.clicked.connect(self.close)
        self.act = QPushButton()
        self.act.setObjectName("primary")
        self.act.setDefault(True)
        self.act.clicked.connect(self.pressed)
        row.addWidget(self.later)
        row.addWidget(self.act)
        column.addLayout(row)
        updater.changed.connect(self.refresh)
        self.refresh()

    def check(self):
        self.updater.run()
        self.show()
        self.raise_()
        self.activateWindow()

    def refresh(self):
        u = self.updater
        title, text = u.describe()
        self.title.setText(title)
        self.text.setText(text)
        self.bar.setVisible(u.busy)
        downloading = u.status == "downloading" and u.total
        self.bar.setRange(0, 100 if downloading else 0)
        if downloading:
            self.bar.setValue(min(100, u.received * 100 // u.total))
        self.later.setVisible(u.status in ("ready", "error"))
        self.later.setText("Later" if u.status == "ready" else "Close")
        self.act.setText({"checking": "Cancel", "downloading": "Cancel", "ready": f"Quit {PRODUCT}", "error": "Try Again"}.get(u.status, "OK"))

    def pressed(self):
        if self.updater.status == "error":
            self.updater.run()
        elif self.updater.status == "ready":
            self.close()
            self.quit_app()
        else:
            self.close()

    def done(self, result):
        # Reached by the buttons, Esc and the window's close button.
        super().done(result)
        self.updater.cancel()
