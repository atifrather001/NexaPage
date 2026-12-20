"""Native Qt 6 desktop application. No web view or network services."""
from __future__ import annotations
import base64
from pathlib import Path
import platform
import re
import sys
import uuid
from datetime import date

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, QSettings, QSize, QStandardPaths, Qt, QTimer, QUrl, qVersion
from PySide6.QtGui import QAction, QColor, QDesktopServices, QFont, QFontDatabase, QIcon, QImage, QKeySequence, QPageLayout, QPageSize, QPixmap, QTextBlockFormat, QTextCharFormat, QTextCursor, QTextDocument, QTextImageFormat, QTextListFormat
from PySide6.QtWidgets import (QApplication, QCheckBox, QColorDialog, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFontComboBox, QFormLayout, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton, QScrollArea, QSizePolicy, QSpinBox, QTabWidget, QTextEdit, QToolBar, QToolButton, QVBoxLayout, QWidget, QInputDialog)
from PySide6.QtPrintSupport import QPrintDialog, QPrintPreviewDialog, QPrinter
from . import PRODUCT, PUBLISHER, REPOSITORY, __version__
from .document import PageSettings, PAGE_SIZES, atomic_write, open_document, save_document, sanitize_html
from .keyboard import PHONETIC, ARABIC, key_for, candidates

ASSETS=Path(__file__).parent/"assets"
MODES=("System / English","Urdu phonetic","Roman Urdu","Arabic")
RTL=Qt.LayoutDirection.RightToLeft
LTR=Qt.LayoutDirection.LeftToRight
ALIGN=Qt.AlignmentFlag
FONT_NAME="Noto Nastaliq Urdu"

DARK = """
QMainWindow, QDialog, QWidget#chrome {background:#151d26;color:#e7edf2;}
QLabel {color:#d7e2e9;}
QLabel#muted {color:#9baebd;}
QToolBar {background:#1a2632;border:0;border-bottom:1px solid #304252;spacing:5px;padding:6px;}
QMenuBar,QMenu {background:#1a2632;color:#e7edf2;}
QMenu::item:selected {background:#285247;}
QPushButton,QToolButton {background:#243441;color:#e7edf2;border:1px solid #344a59;border-radius:6px;padding:7px 11px;}
QPushButton:hover,QToolButton:hover {background:#315448;}
QToolButton:checked,QPushButton:checked {background:#205a4b;border-color:#6cae88;}
QComboBox,QSpinBox,QLineEdit {background:#101923;color:#e5ecf0;border:1px solid #405360;border-radius:5px;padding:6px;}
QTabWidget::pane {border:0;background:#26323d;}
QTabBar::tab {background:#1a2632;color:#b7c7d4;padding:9px 17px;min-width:105px;border:0;}
QTabBar::tab:selected {background:#30414b;color:#fff;border-bottom:2px solid #84c39c;}
QStatusBar {background:#1a2632;color:#b4c5d2;}
QStatusBar QLabel {color:#b4c5d2;}
QScrollArea {border:0;background:#26323d;}
QTextEdit#paper {background:#fffdf9;color:#192128;border:1px solid #d4d6cf;selection-background-color:#b2ded4;selection-color:#102923;}
"""
LIGHT = """
QMainWindow,QDialog,QWidget#chrome {background:#edf2f0;color:#19332d;}
QLabel {color:#19332d;}
QLabel#muted {color:#596f69;}
QToolBar,QMenuBar,QMenu,QStatusBar {background:#e0eae5;color:#183c32;border:0;}
QToolBar {spacing:5px;padding:6px;border-bottom:1px solid #baccc3;}
QPushButton,QToolButton {background:#f7faf8;color:#19332d;border:1px solid #b6c9c0;border-radius:6px;padding:7px 11px;}
QToolButton:checked,QPushButton:hover,QToolButton:hover {background:#c3e5d6;}
QComboBox,QSpinBox,QLineEdit {background:white;color:#19332d;border:1px solid #b6c9c0;border-radius:5px;padding:6px;}
QTabWidget::pane {border:0;background:#dbe4e0;}
QTabBar::tab {background:#e0eae5;color:#415a50;padding:9px 17px;min-width:105px;}
QTabBar::tab:selected {background:#fff;color:#153f33;border-bottom:2px solid #287f62;}
QScrollArea {border:0;background:#dbe4e0;}
QTextEdit#paper {background:#fffdf9;color:#192128;border:1px solid #b6c9c0;selection-background-color:#b2ded4;selection-color:#102923;}
"""

class Editor(QTextEdit):
    def __init__(self, mode, font_name, size, direction):
        super().__init__()
        self.setObjectName("paper")
        self.path: Path|None=None
        self.recovery_id=uuid.uuid4().hex
        self.page=PageSettings()
        self.mode=mode
        self.document().setDefaultFont(QFont(font_name,size))
        self.setFont(QFont(font_name,size))
        self.setAcceptRichText(True)
        self.setUndoRedoEnabled(True)
        self.setPlaceholderText("یہاں لکھیں…  |  Begin writing here…")
        self.setLayoutDirection(LTR)
        self.document().setDocumentMargin(34)
        self.apply_direction(direction)
        self.document().setModified(False)

    def apply_direction(self, direction):
        cur=self.textCursor()
        fmt=QTextBlockFormat()
        fmt.setLayoutDirection(direction)
        fmt.setAlignment((ALIGN.AlignRight if direction==RTL else ALIGN.AlignLeft)|ALIGN.AlignAbsolute)
        cur.mergeBlockFormat(fmt)
        self.setTextCursor(cur)

    def insertFromMimeData(self, source):
        if source.hasImage():
            img=source.imageData()
            if isinstance(img,QImage) and not img.isNull():
                self.add_image(img)
                return
        if source.hasHtml():
            try: self.textCursor().insertHtml(sanitize_html(source.html()))
            except ValueError: self.insertPlainText(source.text())
        else: self.insertPlainText(source.text())

    def add_image(self, img):
        if img.isNull(): return
        img=img.scaled(1400,1400,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation) if max(img.width(),img.height())>1400 else img
        buf=QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        img.save(buf,"PNG")
        data=bytes(buf.data())
        if len(data)>4*1024*1024:
            QMessageBox.warning(self,"Image too large","Choose a smaller image (up to 4 MB encoded PNG).")
            return
        name="data:image/png;base64,"+base64.b64encode(data).decode()
        self.document().addResource(QTextDocument.ResourceType.ImageResource,QUrl(name),img)
        fmt=QTextImageFormat()
        fmt.setName(name)
        scale=min(1,500/img.width())
        fmt.setWidth(img.width()*scale); fmt.setHeight(img.height()*scale)
        self.textCursor().insertImage(fmt)

    def roman_word(self):
        cur=self.textCursor()
        if cur.hasSelection(): return None,""
        probe=QTextCursor(cur)
        probe.movePosition(QTextCursor.MoveOperation.StartOfBlock,QTextCursor.MoveMode.KeepAnchor)
        match=re.search(r"[A-Za-z]+$",probe.selectedText())
        if not match: return None,""
        word=match.group()
        # Logical positions, not visual RTL movement.
        cur.setPosition(self.textCursor().position()-len(word))
        cur.setPosition(self.textCursor().position(),QTextCursor.MoveMode.KeepAnchor)
        return cur,word

    def convert_roman(self, option=None):
        cur,word=self.roman_word()
        opts=candidates(word)
        if cur is not None and opts:
            cur.insertText(option if option in opts else opts[0])
            self.setTextCursor(cur)
            return True
        return False

    def keyPressEvent(self,event):
        modifiers=event.modifiers()
        if modifiers & (Qt.KeyboardModifier.ControlModifier|Qt.KeyboardModifier.MetaModifier|Qt.KeyboardModifier.AltModifier):
            return super().keyPressEvent(event)
        char=event.text()
        if self.mode=="Roman Urdu" and (char in (" ",",",".","?",";",":","\n","\r") or event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter)):
            self.convert_roman()
            if char in ",.?;" and char:
                self.insertPlainText(key_for("Urdu phonetic",char)); return
        if self.mode in ("Urdu phonetic","Arabic") and len(char)==1:
            mapped=key_for(self.mode,char)
            if mapped != char:
                # Insert Unicode text; Qt shapes contextual ligatures and bidi runs.
                self.insertPlainText(mapped); return
        super().keyPressEvent(event)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings=QSettings()
        self.mode=self.settings.value("input","Urdu phonetic")
        if self.mode not in MODES: self.mode=MODES[0]
        self.font_name=self.settings.value("font",FONT_NAME)
        self.font_size=int(self.settings.value("font_size",20))
        self.theme=self.settings.value("theme","Dark")
        self.auto=self.settings.value("autosave",True,type=bool)
        self.recovery=Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation))/"recovery"
        self.recovery.mkdir(parents=True,exist_ok=True)
        self.resize(1320,850)
        self.setMinimumSize(1000,520)
        self.setWindowIcon(QIcon(str(ASSETS/"icon.png")))
        self.setWindowTitle(PRODUCT)
        self.tabs=QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.sync)
        self.central=QWidget()
        self.central.setObjectName("chrome")
        self.root=QVBoxLayout(self.central)
        self.root.setContentsMargins(0,0,0,0); self.root.setSpacing(0)
        self.make_header()
        self.root.addWidget(self.tabs,1)
        self.make_keyboard()
        self.setCentralWidget(self.central)
        self.make_menus()
        self.make_format_toolbar()
        self.status=QLabel("")
        self.statusBar().addWidget(self.status,1)
        self.roman_hint=QComboBox();self.roman_hint.setToolTip("Choose a Roman Urdu word suggestion, or press Space for the first option.");self.roman_hint.hide()
        self.roman_hint.activated.connect(self.choose_roman)
        self.statusBar().addPermanentWidget(self.roman_hint)
        self.apply_theme()
        self.new_document()
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.autosave)
        self.timer.start(30000)
        self.offer_recovery()

    def editor(self):
        widget=self.tabs.currentWidget()
        return getattr(widget,"editor",None) if widget else None

    def make_header(self):
        bar=QWidget(); bar.setObjectName("chrome")
        layout=QHBoxLayout(bar); layout.setContentsMargins(16,10,16,10)
        icon=QLabel(); icon.setPixmap(QPixmap(str(ASSETS/"icon.png")).scaled(40,40,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)); layout.addWidget(icon)
        title=QLabel("NexaPage"); title.setStyleSheet("font-size:23px;font-weight:700;"); layout.addWidget(title)
        label=QLabel("WRITER"); label.setObjectName("muted"); label.setStyleSheet("font-size:11px;letter-spacing:1px;"); layout.addWidget(label)
        layout.addStretch()
        self.mode_combo=QComboBox(); self.mode_combo.addItems(MODES); self.mode_combo.setCurrentText(self.mode)
        self.mode_combo.currentTextChanged.connect(self.change_mode)
        layout.addWidget(self.mode_combo)
        self.keyboard_button=QPushButton("⌨  Keyboard"); self.keyboard_button.setCheckable(True)
        self.keyboard_button.toggled.connect(lambda on:self.keyboard.setVisible(on)); layout.addWidget(self.keyboard_button)
        for text,tip,handler in [("⚙  Settings","Application settings",self.show_settings),("ⓘ  About","About NexaPage",self.show_about)]:
            b=QPushButton(text); b.setToolTip(tip); b.clicked.connect(handler); layout.addWidget(b)
        self.root.addWidget(bar)

    def action(self, menu, text, func, shortcut=None):
        a=QAction(text,self); a.triggered.connect(func)
        if shortcut: a.setShortcut(shortcut)
        menu.addAction(a); return a

    def make_menus(self):
        file=self.menuBar().addMenu("&File")
        for text,cb,shortcut in [
            ("New document",self.new_document,QKeySequence.StandardKey.New),
            ("Open…",self.open_file,QKeySequence.StandardKey.Open),
            ("Save",self.save_current,QKeySequence.StandardKey.Save),
            ("Save as…",lambda:self.save(self.editor(),True),QKeySequence.StandardKey.SaveAs),
            ("Export PDF…",self.export_pdf,None),("Export HTML…",lambda:self.export_text("html"),None),
            ("Export text…",lambda:self.export_text("txt"),None),
            ("Print preview…",self.print_preview,None),("Print…",self.print_document,QKeySequence.StandardKey.Print),
            ("Close tab",lambda:self.close_tab(self.tabs.currentIndex()),QKeySequence.StandardKey.Close)]:
            self.action(file,text,cb,shortcut)
        edit=self.menuBar().addMenu("&Edit")
        for name,method,shortcut in [("Undo","undo",QKeySequence.StandardKey.Undo),("Redo","redo",QKeySequence.StandardKey.Redo),("Cut","cut",QKeySequence.StandardKey.Cut),("Copy","copy",QKeySequence.StandardKey.Copy),("Paste","paste",QKeySequence.StandardKey.Paste),("Select all","selectAll",QKeySequence.StandardKey.SelectAll)]:
            self.action(edit,name,lambda checked=False,m=method:self.call_editor(m),shortcut)
        self.action(edit,"Find / replace…",self.find_dialog,QKeySequence.StandardKey.Find)
        insert=self.menuBar().addMenu("&Insert")
        self.action(insert,"Image…",self.insert_image); self.action(insert,"Table…",self.insert_table)
        layout=self.menuBar().addMenu("&Layout")
        self.action(layout,"Paper size & margins…",self.page_setup)
        self.action(layout,"Right-to-left paragraph",lambda:self.direction(RTL))
        self.action(layout,"Left-to-right paragraph",lambda:self.direction(LTR))
        formatting=self.menuBar().addMenu("F&ormat")
        self.action(formatting,"Bold",lambda:self.char_format(bold=not self.editor().fontWeight()>=QFont.Weight.Bold) if self.editor() else None)
        self.action(formatting,"Italic",lambda:self.char_format(italic=not self.editor().fontItalic()) if self.editor() else None)
        self.action(formatting,"Underline",lambda:self.char_format(underline=not self.editor().fontUnderline()) if self.editor() else None)
        self.action(formatting,"Text colour…",self.text_color)
        self.action(formatting,"Highlight…",lambda:self.text_color(True))
        for name,a in [("Align right",ALIGN.AlignRight),("Align left",ALIGN.AlignLeft),("Center",ALIGN.AlignHCenter),("Justify",ALIGN.AlignJustify)]:self.action(formatting,name,lambda checked=False,v=a:self.align(v))
        self.action(formatting,"Bullets",lambda:self.list_format(QTextListFormat.Style.ListDisc))
        self.action(formatting,"Numbered list",lambda:self.list_format(QTextListFormat.Style.ListDecimal))
        self.action(formatting,"Line spacing…",self.line_spacing)
        view=self.menuBar().addMenu("&View")
        self.action(view,"Zoom in",lambda:self.call_editor("zoomIn"),"Ctrl++")
        self.action(view,"Zoom out",lambda:self.call_editor("zoomOut"),"Ctrl+-")
        self.action(view,"On-screen keyboard",lambda:self.keyboard_button.toggle())
        help=self.menuBar().addMenu("&Help")
        self.action(help,"Settings",self.show_settings); self.action(help,"About NexaPage",self.show_about)

    def make_format_toolbar(self):
        tb=QToolBar("Formatting"); tb.setMovable(False); tb.setIconSize(QSize(19,19)); self.root.insertWidget(1,tb)
        for label,cb in [("New",self.new_document),("Open",self.open_file),("Save",self.save_current),("PDF",self.export_pdf),("↶",lambda:self.call_editor("undo")),("↷",lambda:self.call_editor("redo"))]:
            a=QAction(label,self); a.triggered.connect(cb); tb.addAction(a)
        tb.addSeparator()
        self.font_box=QFontComboBox(); self.font_box.setCurrentFont(QFont(self.font_name)); self.font_box.setMinimumWidth(170)
        self.font_box.currentFontChanged.connect(lambda font:self.char_format(fontFamilies=[font.family()])); tb.addWidget(self.font_box)
        self.size_box=QSpinBox(); self.size_box.setRange(6,144); self.size_box.setValue(self.font_size); self.size_box.setSuffix(" pt")
        self.size_box.valueChanged.connect(lambda v:self.char_format(fontPointSize=v)); tb.addWidget(self.size_box)
        self.format_actions={}
        for label,tip,value in [("B","Bold","bold"),("I","Italic","italic"),("U","Underline","underline")]:
            a=QAction(label,self); a.setCheckable(True); a.setToolTip(tip)
            a.triggered.connect(lambda on,v=value:self.char_format(**{v:on})); tb.addAction(a); self.format_actions[value]=a
        for label,cb in [("Text colour",self.text_color),("Highlight",lambda:self.text_color(True))]:
            a=QAction(label,self); a.triggered.connect(cb); tb.addAction(a)
        tb=QToolBar("Paragraph and insert"); tb.setMovable(False); self.root.insertWidget(2,tb)
        for label,cb in [("RTL",lambda:self.direction(RTL)),("LTR",lambda:self.direction(LTR)),("Right",lambda:self.align(ALIGN.AlignRight)),("Center",lambda:self.align(ALIGN.AlignHCenter)),("Left",lambda:self.align(ALIGN.AlignLeft)),("Justify",lambda:self.align(ALIGN.AlignJustify)),("• List",lambda:self.list_format(QTextListFormat.Style.ListDisc)),("1. List",lambda:self.list_format(QTextListFormat.Style.ListDecimal))]:
            a=QAction(label,self); a.triggered.connect(cb); tb.addAction(a)
        tb.addSeparator()
        for label,cb in [("Image",self.insert_image),("Table",self.insert_table),("Page setup",self.page_setup)]:
            a=QAction(label,self); a.triggered.connect(cb); tb.addAction(a)

    def make_keyboard(self):
        self.keyboard=QWidget(); self.keyboard.setObjectName("chrome")
        self.keys=QVBoxLayout(self.keyboard); self.keys.setContentsMargins(18,5,18,9)
        self.shift=QCheckBox("Shift / additional characters"); self.shift.toggled.connect(self.rebuild_keyboard)
        self.keys.addWidget(self.shift)
        self.key_grid=QWidget(); self.key_layout=QGridLayout(self.key_grid); self.keys.addWidget(self.key_grid)
        self.root.addWidget(self.keyboard); self.keyboard.hide()
        self.rebuild_keyboard()

    def rebuild_keyboard(self):
        while self.key_layout.count():
            item=self.key_layout.takeAt(0)
            if item.widget(): item.widget().deleteLater()
        mode=self.mode if self.mode in ("Urdu phonetic","Arabic") else "Urdu phonetic"
        for row,keys in enumerate(("1234567890","qwertyuiop","asdfghjkl","zxcvbnm,.")):
            for col,key in enumerate(keys):
                key=key.upper() if self.shift.isChecked() else key
                mapped=key_for(mode,key)
                b=QPushButton(f"{mapped}   {key}"); b.setFont(QFont(FONT_NAME,14))
                b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                b.clicked.connect(lambda checked=False,c=mapped:self.insert_key(c))
                self.key_layout.addWidget(b,row,col)

    def insert_key(self,c):
        if ed:=self.editor(): ed.insertPlainText(c); ed.setFocus()

    def change_mode(self,mode):
        self.mode=mode; self.settings.setValue("input",mode)
        if ed:=self.editor():
            ed.mode=mode
            if not ed.toPlainText(): ed.apply_direction(LTR if mode==MODES[0] else RTL)
        self.rebuild_keyboard(); self.update_status()

    def new_document(self, checked=False, html=None, page=None, path=None):
        direction=LTR if self.mode==MODES[0] else RTL
        ed=Editor(self.mode,self.font_name,self.font_size,direction)
        if page: ed.page=page
        if html is not None: ed.setHtml(html)
        ed.path=path
        ed.document().setModified(False)
        container=QWidget(); container.editor=ed
        layout=QHBoxLayout(container); layout.setContentsMargins(18,16,18,16); layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        ed.setMinimumWidth(440); ed.setMaximumWidth(860 if not ed.page.landscape else 1150)
        layout.addWidget(ed,1)
        name=path.name if path else "Untitled"
        i=self.tabs.addTab(container,name); self.tabs.setCurrentIndex(i)
        ed.textChanged.connect(self.update_status)
        ed.document().modificationChanged.connect(lambda changed,e=ed:self.mark_tab(e,changed))
        ed.cursorPositionChanged.connect(self.sync_format); ed.cursorPositionChanged.connect(self.update_status); ed.currentCharFormatChanged.connect(lambda _:self.sync_format())
        ed.setFocus()
        self.sync()
        return ed

    def mark_tab(self,ed,changed):
        for i in range(self.tabs.count()):
            if self.tabs.widget(i).editor is ed:
                self.tabs.setTabText(i,(ed.path.name if ed.path else "Untitled")+(" •" if changed else ""))
                break

    def sync(self,*args):
        ed=self.editor()
        if ed:
            self.mode=ed.mode
            self.mode_combo.blockSignals(True); self.mode_combo.setCurrentText(ed.mode); self.mode_combo.blockSignals(False)
            self.rebuild_keyboard()
            self.setWindowTitle(f"{ed.path.name if ed.path else 'Untitled'} — NexaPage")
        self.sync_format(); self.update_status()

    def sync_format(self):
        ed=self.editor()
        if not ed or not hasattr(self,"font_box"): return
        f=ed.currentCharFormat()
        self.font_box.blockSignals(True); self.font_box.setCurrentFont(ed.currentFont()); self.font_box.blockSignals(False)
        self.size_box.blockSignals(True); self.size_box.setValue(round(ed.fontPointSize() or self.font_size)); self.size_box.blockSignals(False)
        for key,on in [("bold",f.fontWeight()>=QFont.Weight.Bold),("italic",f.fontItalic()),("underline",f.fontUnderline())]:
            a=self.format_actions[key]; a.blockSignals(True); a.setChecked(on); a.blockSignals(False)

    def update_status(self):
        ed=self.editor()
        if not ed or not hasattr(self,"status"): return
        txt=ed.toPlainText()
        self.status.setText(f"{len(txt.split()):,} words    •    {len(txt):,} characters    |    {ed.page.size}    •    {'RTL' if ed.textCursor().blockFormat().layoutDirection()==RTL else 'LTR'}    |    {ed.mode}")
        _,word=ed.roman_word()
        opts=candidates(word) if ed.mode=="Roman Urdu" else []
        self.roman_hint.blockSignals(True);self.roman_hint.clear()
        if opts:
            self.roman_hint.addItem("Space / choose…");self.roman_hint.addItems(opts);self.roman_hint.show()
        else:self.roman_hint.hide()
        self.roman_hint.blockSignals(False)

    def choose_roman(self,i):
        if i>0 and (ed:=self.editor()):
            option=self.roman_hint.itemText(i);ed.convert_roman(option);ed.setFocus()
    
    def call_editor(self,method):
        if ed:=self.editor(): getattr(ed,method)(); ed.setFocus()
    
    def char_format(self,**kwargs):
        ed=self.editor()
        if not ed:return
        fmt=QTextCharFormat()
        for k,v in kwargs.items():
            if k=="bold":fmt.setFontWeight(QFont.Weight.Bold if v else QFont.Weight.Normal)
            elif k=="italic":fmt.setFontItalic(v)
            elif k=="underline":fmt.setFontUnderline(v)
            elif k=="fontFamilies":fmt.setFontFamilies(v)
            elif k=="fontPointSize":fmt.setFontPointSize(v)
        ed.mergeCurrentCharFormat(fmt); ed.setFocus()

    def direction(self,d):
        if ed:=self.editor(): ed.apply_direction(d); ed.setFocus(); self.update_status()

    def align(self,a):
        if ed:=self.editor(): ed.setAlignment(a|ALIGN.AlignAbsolute); ed.setFocus()

    def list_format(self,style):
        if ed:=self.editor():
            fmt=QTextListFormat(); fmt.setStyle(style); ed.textCursor().createList(fmt); ed.setFocus()

    def line_spacing(self):
        if ed:=self.editor():
            v,ok=QInputDialog.getInt(self,"Line spacing","Percentage of natural line height",130,100,300,10)
            if ok:
                fmt=QTextBlockFormat();fmt.setLineHeight(v,QTextBlockFormat.LineHeightTypes.ProportionalHeight.value)
                ed.textCursor().mergeBlockFormat(fmt)

    def text_color(self,highlight=False):
        if ed:=self.editor():
            c=QColorDialog.getColor(QColor("#f5d98b" if highlight else "#19382e"),self)
            if c.isValid():
                (ed.setTextBackgroundColor if highlight else ed.setTextColor)(c); ed.setFocus()

    def insert_image(self):
        if ed:=self.editor():
            path,_=QFileDialog.getOpenFileName(self,"Insert image","","Images (*.png *.jpg *.jpeg *.webp)")
            if path:
                img=QImage(path)
                if img.isNull(): QMessageBox.warning(self,"Cannot open image","This image could not be decoded.")
                else: ed.add_image(img)

    def insert_table(self):
        if not (ed:=self.editor()):return
        rows,ok=QInputDialog.getInt(self,"Insert table","Rows",3,1,50)
        if not ok:return
        cols,ok=QInputDialog.getInt(self,"Insert table","Columns",3,1,20)
        if ok: ed.textCursor().insertTable(rows,cols)

    def find_dialog(self):
        if not (ed:=self.editor()):return
        d=QDialog(self); d.setWindowTitle("Find and replace")
        l=QFormLayout(d); find=QLineEdit(); replace=QLineEdit(); l.addRow("Find",find); l.addRow("Replace with",replace)
        msg=QLabel(""); l.addRow(msg)
        def next_match():
            if not find.text():return
            if not ed.find(find.text()):
                cur=ed.textCursor();cur.movePosition(QTextCursor.MoveOperation.Start);ed.setTextCursor(cur)
                msg.setText("Found" if ed.find(find.text()) else "No match")
            else:msg.setText("Found")
        def replace_one():
            if ed.textCursor().selectedText()==find.text() and find.text(): ed.textCursor().insertText(replace.text())
            next_match()
        def replace_all():
            term=find.text()
            if not term:return
            cur=QTextCursor(ed.document()); transaction=QTextCursor(cur); transaction.beginEditBlock(); count=0
            while True:
                cur=ed.document().find(term,cur)
                if cur.isNull():break
                cur.insertText(replace.text()); count+=1
            transaction.endEditBlock()
            msg.setText(f"Replaced {count} occurrence(s)")
        row=QHBoxLayout()
        for text,fun in [("Find next",next_match),("Replace",replace_one),("Replace all",replace_all)]:
            b=QPushButton(text);b.clicked.connect(fun);row.addWidget(b)
        l.addRow(row);d.exec()

    def page_setup(self):
        if not (ed:=self.editor()):return
        d=QDialog(self); d.setWindowTitle("Page setup")
        l=QFormLayout(d); size=QComboBox();size.addItems(PAGE_SIZES);size.setCurrentText(ed.page.size)
        landscape=QCheckBox("Landscape");landscape.setChecked(ed.page.landscape)
        margin=QSpinBox();margin.setRange(5,45);margin.setValue(round(ed.page.margin_mm));margin.setSuffix(" mm")
        l.addRow("Paper size",size);l.addRow("Orientation",landscape);l.addRow("All margins",margin)
        l.addRow(QLabel("Applies to PDF and print output."))
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(d.accept);buttons.rejected.connect(d.reject);l.addRow(buttons)
        if d.exec():
            ed.page=PageSettings(size.currentText(),landscape.isChecked(),margin.value());ed.document().setModified(True)
            ed.setMaximumWidth(1150 if ed.page.landscape else 860);self.update_status()

    def printer(self,ed):
        from PySide6.QtCore import QMarginsF
        printer=QPrinter(QPrinter.PrinterMode.HighResolution)
        page_id=getattr(QPageSize.PageSizeId,ed.page.size)
        printer.setPageLayout(QPageLayout(QPageSize(page_id),QPageLayout.Orientation.Landscape if ed.page.landscape else QPageLayout.Orientation.Portrait,QMarginsF(*([ed.page.margin_mm]*4)),QPageLayout.Unit.Millimeter))
        return printer

    def export_pdf(self):
        if not (ed:=self.editor()):return
        path,_=QFileDialog.getSaveFileName(self,"Export PDF",str(ed.path.with_suffix(".pdf") if ed.path else Path.home()/"Untitled.pdf"),"PDF (*.pdf)")
        if path:
            if not path.lower().endswith(".pdf"):path+=".pdf"
            p=self.printer(ed);p.setOutputFormat(QPrinter.OutputFormat.PdfFormat);p.setOutputFileName(path);ed.document().print_(p)
            if Path(path).is_file() and Path(path).stat().st_size>0:self.statusBar().showMessage("PDF exported",5000)
            else:QMessageBox.warning(self,"PDF export failed","No PDF was created.")

    def print_preview(self):
        if ed:=self.editor():
            p=self.printer(ed);d=QPrintPreviewDialog(p,self);d.paintRequested.connect(ed.document().print_);d.exec()

    def print_document(self):
        if ed:=self.editor():
            p=self.printer(ed);d=QPrintDialog(p,self)
            if d.exec():ed.document().print_(p)

    def export_text(self,ext):
        if not (ed:=self.editor()):return
        path,_=QFileDialog.getSaveFileName(self,"Export "+ext.upper(),"Untitled."+ext,ext.upper()+" (*."+ext+")")
        if path:
            if not path.lower().endswith("."+ext):path+="."+ext
            try:atomic_write(path,(ed.toHtml() if ext=="html" else ed.toPlainText()).encode("utf-8"))
            except OSError as e:QMessageBox.warning(self,"Export failed",str(e))

    def open_file(self):
        path,_=QFileDialog.getOpenFileName(self,"Open document","","Documents (*.nxp *.txt *.html *.htm)")
        if path:
            try:
                html,page=open_document(path)
                self.new_document(html=html,page=page,path=Path(path) if path.lower().endswith(".nxp") else None)
            except Exception as e:QMessageBox.warning(self,"Cannot open document",str(e))

    def save_current(self,checked=False):
        return self.save(self.editor(),False)
    
    def save(self,ed,as_new=False):
        if not ed:return False
        path=ed.path
        if not path or as_new:
            value,_=QFileDialog.getSaveFileName(self,"Save NexaPage document",str(path or Path.home()/"Untitled.nxp"),"NexaPage (*.nxp)")
            if not value:return False
            path=Path(value if value.lower().endswith(".nxp") else value+".nxp")
        try:save_document(path,ed.toHtml(),ed.page)
        except Exception as e:QMessageBox.warning(self,"Save failed",str(e));return False
        ed.path=path;ed.document().setModified(False);self.mark_tab(ed,False);self.clear_recovery(ed);self.sync()
        self.statusBar().showMessage("Saved "+path.name,3500);return True

    def clear_recovery(self,ed):
        try:(self.recovery/(ed.recovery_id+".nxp")).unlink(missing_ok=True)
        except OSError: pass

    def autosave(self):
        if not self.auto:return
        for i in range(self.tabs.count()):
            ed=self.tabs.widget(i).editor
            if ed.document().isModified():
                try:save_document(self.recovery/(ed.recovery_id+".nxp"),ed.toHtml(),ed.page)
                except Exception as e:self.statusBar().showMessage("Recovery snapshot failed: "+str(e),5000)

    def offer_recovery(self):
        files=list(self.recovery.glob("*.nxp"))
        if not files:return
        answer=QMessageBox.question(self,"Restore unsaved documents",f"Recover {len(files)} unsaved document(s)?")
        if answer==QMessageBox.StandardButton.Yes:
            for path in files:
                try:
                    html,page=open_document(path);ed=self.new_document(html=html,page=page)
                    ed.recovery_id=path.stem;ed.document().setModified(True)
                except Exception as e:self.statusBar().showMessage(f"Recovery failed: {e}",6000)

    def guard_close(self,ed):
        if ed.document().isModified():
            ans=QMessageBox.question(self,"Unsaved document","Save changes before closing?",QMessageBox.StandardButton.Save|QMessageBox.StandardButton.Discard|QMessageBox.StandardButton.Cancel)
            if ans==QMessageBox.StandardButton.Cancel:return False
            if ans==QMessageBox.StandardButton.Save and not self.save(ed):return False
        return True

    def close_tab(self,i):
        if i<0:return
        widget=self.tabs.widget(i)
        if self.guard_close(widget.editor):
            self.clear_recovery(widget.editor);self.tabs.removeTab(i);widget.deleteLater()
            if not self.tabs.count():self.new_document()

    def closeEvent(self,event):
        for i in range(self.tabs.count()):
            if not self.guard_close(self.tabs.widget(i).editor):event.ignore();return
        for i in range(self.tabs.count()):self.clear_recovery(self.tabs.widget(i).editor)
        event.accept()
    
    def apply_theme(self):
        QApplication.instance().setStyleSheet(DARK if self.theme=="Dark" else LIGHT)

    def show_settings(self):
        d=QDialog(self);d.setWindowTitle("NexaPage Settings");d.resize(570,370)
        l=QFormLayout(d); theme=QComboBox();theme.addItems(["Dark","Light"]);theme.setCurrentText(self.theme)
        mode=QComboBox();mode.addItems(MODES);mode.setCurrentText(self.mode)
        font=QFontComboBox();font.setCurrentFont(QFont(self.font_name))
        size=QSpinBox();size.setRange(6,144);size.setValue(self.font_size);size.setSuffix(" pt")
        auto=QCheckBox("Save local recovery snapshots every 30 seconds");auto.setChecked(self.auto)
        l.addRow("Appearance",theme);l.addRow("Input method",mode);l.addRow("Default document font",font);l.addRow("Default font size",size);l.addRow("Recovery",auto)
        import_btn=QPushButton("Import TTF / OTF font…");l.addRow("Fonts",import_btn);notice=QLabel("Imported fonts are copied locally for future sessions. Only import fonts you are licensed to use.");notice.setWordWrap(True);l.addRow(notice)
        def import_font():
            path,_=QFileDialog.getOpenFileName(d,"Import font","","Fonts (*.ttf *.otf)")
            if path:
                import shutil
                folder=Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation))/"fonts";folder.mkdir(parents=True,exist_ok=True)
                dst=folder/(uuid.uuid4().hex+Path(path).suffix)
                try:
                    shutil.copyfile(path,dst)
                    fid=QFontDatabase.addApplicationFont(str(dst))
                    if fid<0:dst.unlink();raise ValueError("Could not load font.")
                    families=QFontDatabase.applicationFontFamilies(fid)
                    if families:font.setCurrentFont(QFont(families[0]))
                except Exception as e:QMessageBox.warning(d,"Font import",str(e))
        import_btn.clicked.connect(import_font)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(d.accept);buttons.rejected.connect(d.reject);l.addRow(buttons)
        if d.exec():
            self.theme=theme.currentText();self.font_name=font.currentFont().family();self.font_size=size.value();self.auto=auto.isChecked()
            for k,v in [("theme",self.theme),("font",self.font_name),("font_size",self.font_size),("autosave",self.auto)]:self.settings.setValue(k,v)
            self.mode_combo.setCurrentText(mode.currentText());self.apply_theme()
    
    def show_about(self):
        d=QDialog(self);d.setWindowTitle("About NexaPage");d.resize(550,610)
        l=QVBoxLayout(d);l.setContentsMargins(30,24,30,22);l.setSpacing(12)
        logo=QLabel();logo.setAlignment(ALIGN.AlignCenter);logo.setPixmap(QPixmap(str(ASSETS/"icon.png")).scaled(130,130,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation));l.addWidget(logo)
        title=QLabel(PRODUCT);title.setAlignment(ALIGN.AlignCenter);title.setStyleSheet("font-size:28px;font-weight:700;");l.addWidget(title)
        version=QLabel("Version "+__version__);version.setAlignment(ALIGN.AlignCenter);version.setObjectName("muted");l.addWidget(version)
        company=QLabel("An App by NexaSecure Cloud and AI");company.setStyleSheet("color:#77b984;font-weight:700;");company.setAlignment(ALIGN.AlignCenter);l.addWidget(company)
        desc=QLabel("A free, local-first multilingual word processor for Windows and macOS. Write beautifully shaped Urdu, Arabic and English documents with native Unicode editing, offline input methods and print-ready PDF export.");desc.setWordWrap(True);desc.setAlignment(ALIGN.AlignCenter);l.addWidget(desc)
        row=QHBoxLayout()
        for name,url in [("GitHub",REPOSITORY),("Report issue",REPOSITORY+"/issues/new")]:
            b=QPushButton(name);b.clicked.connect(lambda checked=False,u=url:QDesktopServices.openUrl(QUrl(u)));row.addWidget(b)
        b=QPushButton("Licenses");b.clicked.connect(self.show_licenses);row.addWidget(b);l.addLayout(row)
        info=f"NexaPage {__version__}\nQt {qVersion()} · PySide6\n{platform.system()} {platform.release()} ({platform.machine()})\nPython {platform.python_version()}"
        box=QLabel(info);box.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);box.setStyleSheet("border:1px solid #657984;border-radius:8px;padding:14px;font-family:monospace;");l.addWidget(box)
        copy=QPushButton("Copy version info");copy.clicked.connect(lambda:QApplication.clipboard().setText(info));l.addWidget(copy)
        legal=QLabel(f"© {date.today().year} {PUBLISHER}\nFree and open source under the MIT License.\nIncludes Qt, PySide6 and Noto fonts under separate licenses.")
        legal.setWordWrap(True);legal.setAlignment(ALIGN.AlignCenter);legal.setObjectName("muted");l.addWidget(legal)
        close=QDialogButtonBox(QDialogButtonBox.StandardButton.Close);close.rejected.connect(d.reject);l.addWidget(close);d.exec()

    def show_licenses(self):
        d=QDialog(self);d.setWindowTitle("Licenses");d.resize(720,550)
        l=QVBoxLayout(d);t=QTextEdit();t.setReadOnly(True)
        license_path=ASSETS/"LICENSE.txt"
        t.setPlainText("NEXAPAGE — MIT\n\n"+license_path.read_text(encoding="utf-8")+"\n\n"+(ASSETS/"THIRD_PARTY_NOTICES.txt").read_text(encoding="utf-8")+"\n\nBUNDLED NOTO FONTS\n"+(ASSETS/"fonts"/"LICENSE.txt").read_text(encoding="utf-8")+"\n\n"+(ASSETS/"licenses"/"LGPL-3.0.txt").read_text(encoding="utf-8")+"\n\n"+(ASSETS/"licenses"/"GPL-3.0.txt").read_text(encoding="utf-8"));l.addWidget(t)
        b=QDialogButtonBox(QDialogButtonBox.StandardButton.Close);b.rejected.connect(d.reject);l.addWidget(b);d.exec()

def load_fonts():
    for file in (ASSETS/"fonts").glob("*.ttf"):QFontDatabase.addApplicationFont(str(file))
    folder=Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation))/"fonts"
    if folder.exists():
        for file in folder.iterdir():
            if file.suffix.lower() in {".ttf",".otf"}:QFontDatabase.addApplicationFont(str(file))

def create_app():
    app=QApplication.instance() or QApplication(sys.argv)
    app.setOrganizationName("NexaSecure Cloud and AI")
    app.setApplicationName(PRODUCT);app.setApplicationVersion(__version__)
    app.setWindowIcon(QIcon(str(ASSETS/"icon.png")))
    load_fonts()
    return app

def main():
    app=create_app()
    window=MainWindow()
    window.show()
    if "--smoke-test" in sys.argv:
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            ed=window.editor();ed.setPlainText("اردو زبان — NexaPage")
            path=Path(folder)/"test.nxp";save_document(path,ed.toHtml(),ed.page)
            html,page=open_document(path);assert "اردو" in html
            p=window.printer(ed);p.setOutputFormat(QPrinter.OutputFormat.PdfFormat);out=Path(folder)/"test.pdf";p.setOutputFileName(str(out));ed.document().print_(p)
            assert out.exists() and out.stat().st_size>0
        app.exit(0);return
    sys.exit(app.exec())
