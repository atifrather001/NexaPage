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
from PySide6.QtWidgets import (QApplication, QCheckBox, QColorDialog, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFontComboBox, QFormLayout, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton, QScrollArea, QSizePolicy, QSpinBox, QSlider, QSplitter, QListWidget, QListWidgetItem, QTabWidget, QTextEdit, QToolBar, QToolButton, QVBoxLayout, QWidget, QInputDialog)
from PySide6.QtPrintSupport import QPrintDialog, QPrintPreviewDialog, QPrinter
from . import PRODUCT, PUBLISHER, REPOSITORY, __version__
from .document import PageSettings, PAGE_SIZES, atomic_write, open_document, save_document, sanitize_html
from .keyboard import PHONETIC, ARABIC, key_for, candidates
from .workspace import PageCanvas
from .document import PAPER_MM

ASSETS=Path(__file__).parent/"assets"
MODES=("System / English","Urdu phonetic","Roman Urdu","Arabic")
RTL=Qt.LayoutDirection.RightToLeft
LTR=Qt.LayoutDirection.LeftToRight
ALIGN=Qt.AlignmentFlag
FONT_NAME="Noto Nastaliq Urdu"

def theme_styles(dark=True):
    bg, panel, raised, border, text, muted, accent, selected = (
        ("#101927","#172335","#213148","#32445b","#e6edf6","#9aacc2","#7cb6ff","#29476b") if dark else
        ("#eef2f8","#ffffff","#e5ecf6","#c8d3e2","#24334a","#64748b","#235eac","#dbeaff"))
    return f"""
    QMainWindow,QDialog,QWidget#chrome {{background:{bg};color:{text};}}
    QWidget {{color:{text};}}
    QLabel {{color:{text};}}
    QLabel#muted {{color:{muted};}}
    QLabel#panelTitle {{font-size:15px;font-weight:700;color:{text};}}
    QFrame#ribbon,QWidget#sidebar,QWidget#header {{background:{panel};}}
    QFrame#ribbon {{border-top:1px solid {border};border-bottom:1px solid {border};}}
    QSplitter::handle {{background:{border};width:1px;}}
    QMenuBar,QMenu,QStatusBar {{background:{bg};color:{text};}}
    QMenu::item:selected {{background:{selected};}}
    QPushButton,QToolButton {{background:{raised};color:{text};border:1px solid {border};border-radius:5px;padding:6px 9px;}}
    QPushButton:hover,QToolButton:hover {{background:{selected};border-color:{accent};}}
    QPushButton:checked,QToolButton:checked {{background:{selected};border-color:{accent};color:{accent};}}
    QPushButton#primary {{background:#326acd;color:white;border-color:#4a83e0;font-weight:600;}}
    QPushButton#primary:hover {{background:#4380e9;}}
    QComboBox,QSpinBox,QLineEdit {{background:{bg};color:{text};border:1px solid {border};border-radius:5px;padding:5px 7px;min-height:19px;}}
    QComboBox::drop-down {{width:18px;}}
    QComboBox QAbstractItemView,QListWidget {{background:{panel};color:{text};selection-background-color:{selected};border:1px solid {border};outline:0;}}
    QListWidget::item {{padding:8px 5px;border-bottom:1px solid {border};}}
    QTabWidget::pane {{border:0;background:{panel};}}
    QTabBar::tab {{background:{bg};color:{muted};padding:9px 15px;border:0;}}
    QTabBar::tab:selected {{color:{text};background:{panel};border-bottom:2px solid {accent};}}
    QTabBar::tab:hover {{color:{accent};}}
    QStatusBar {{border-top:1px solid {border};}}
    QStatusBar QLabel {{color:{muted};}}
    QScrollBar:vertical {{background:{bg};width:11px;margin:0;}}
    QScrollBar:horizontal {{background:{bg};height:11px;margin:0;}}
    QScrollBar::handle {{background:{border};border-radius:4px;min-height:24px;min-width:24px;}}
    QScrollBar::add-line,QScrollBar::sub-line {{width:0;height:0;}}
    QSlider::groove:horizontal {{height:4px;background:{border};border-radius:2px;}}
    QSlider::handle:horizontal {{background:{accent};width:12px;margin:-4px 0;border-radius:6px;}}
    QTextEdit#paper {{background:#fffefa;color:#18232f;border:0;selection-background-color:#b9d9ff;selection-color:#152640;}}
    """

DARK=theme_styles()
LIGHT=theme_styles(False)

class Editor(QTextEdit):
    def __init__(self, mode, font_name, size, direction):
        super().__init__()
        self.setObjectName("paper")
        self.path: Path|None=None
        self.recovery_id=uuid.uuid4().hex
        self.page=PageSettings()
        self.mode=mode
        self.lexicon={}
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
        opts=candidates(word,self.lexicon)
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
        self.resize(1440,940)
        self.setMinimumSize(1020,620)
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
        self.make_workspace()
        self.make_keyboard()
        self.setCentralWidget(self.central)
        self.make_menus()
        self.make_format_toolbar()
        self.status=QLabel("")
        self.statusBar().addWidget(self.status,1)
        self.roman_hint=QComboBox();self.roman_hint.setToolTip("Choose a Roman Urdu word suggestion, or press Space for the first option.");self.roman_hint.hide()
        self.roman_hint.activated.connect(self.choose_roman)
        self.statusBar().addPermanentWidget(self.roman_hint)
        self.fit_button=QPushButton("Fit width");self.fit_button.clicked.connect(self.fit_width)
        self.statusBar().addPermanentWidget(self.fit_button)
        self.zoom_slider=QSlider(Qt.Orientation.Horizontal);self.zoom_slider.setRange(25,250);self.zoom_slider.setValue(100);self.zoom_slider.setFixedWidth(116)
        self.zoom_slider.valueChanged.connect(self.set_zoom);self.statusBar().addPermanentWidget(self.zoom_slider)
        self.zoom_label=QLabel("Fit");self.zoom_label.setFixedWidth(52);self.statusBar().addPermanentWidget(self.zoom_label)
        self.lexicon=self.settings.value("roman_dictionary",{})
        if not isinstance(self.lexicon,dict):self.lexicon={}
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
        bar=QWidget(); bar.setObjectName("header")
        layout=QHBoxLayout(bar); layout.setContentsMargins(18,12,18,12)
        icon=QLabel(); icon.setPixmap(QPixmap(str(ASSETS/"icon.png")).scaled(40,40,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)); layout.addWidget(icon)
        title=QLabel("NexaPage"); title.setStyleSheet("font-size:23px;font-weight:700;"); layout.addWidget(title)
        label=QLabel("Publishing"); label.setObjectName("muted"); layout.addWidget(label)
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
        self.action(file,"New from template…",self.new_template)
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
        self.action(view,"Zoom in",lambda:self.set_zoom(self.current_canvas().zoom*100+10) if self.editor() else None,"Ctrl++")
        self.action(view,"Zoom out",lambda:self.set_zoom(self.current_canvas().zoom*100-10) if self.editor() else None,"Ctrl+-")
        self.action(view,"On-screen keyboard",lambda:self.keyboard_button.toggle())
        self.action(view,"Fit width",self.fit_width)
        self.action(view,"Toggle navigation",lambda:self.nav.setVisible(not self.nav.isVisible()))
        self.action(view,"Toggle properties",lambda:self.inspector.setVisible(not self.inspector.isVisible()))
        self.action(edit,"Roman Urdu dictionary…",self.edit_dictionary)
        help=self.menuBar().addMenu("&Help")
        self.action(help,"Settings",self.show_settings); self.action(help,"About NexaPage",self.show_about)

    def button(self, text, callback, tip=None, primary=False):
        b=QPushButton(text);b.clicked.connect(callback);b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        if tip:b.setToolTip(tip)
        if primary:b.setObjectName("primary")
        return b

    def make_format_toolbar(self):
        self.ribbon=QTabWidget();self.ribbon.setDocumentMode(True)
        self.root.insertWidget(1,self.ribbon)
        def tab(name):
            w=QFrame();w.setObjectName("ribbon");layout=QHBoxLayout(w);layout.setContentsMargins(14,9,14,9);layout.setSpacing(13)
            self.ribbon.addTab(w,name);return layout
        def group(parent,label):
            box=QWidget();l=QVBoxLayout(box);l.setContentsMargins(0,0,0,0);l.setSpacing(5)
            row=QHBoxLayout();row.setSpacing(5);l.addLayout(row)
            caption=QLabel(label);caption.setObjectName("muted");caption.setAlignment(ALIGN.AlignCenter);l.addWidget(caption)
            parent.addWidget(box);return row
        def buttons(row, items):
            for name,cb,tip in items:row.addWidget(self.button(name,cb,tip))
        home=tab("Home")
        file=group(home,"Document")
        buttons(file,[("New",self.new_document,"New document"),("Templates",self.new_template,"Create an editable document from a template"),("Open",self.open_file,"Open a document"),("Save",self.save_current,"Save document"),("PDF",self.export_pdf,"Export PDF")])
        history=group(home,"History")
        buttons(history,[("↶",lambda:self.call_editor("undo"),"Undo"),("↷",lambda:self.call_editor("redo"),"Redo")])
        font=group(home,"Font")
        self.font_box=QFontComboBox();self.font_box.setCurrentFont(QFont(self.font_name));self.font_box.setMinimumWidth(166);self.font_box.setMaximumWidth(220)
        self.font_box.currentFontChanged.connect(lambda f:self.char_format(fontFamilies=[f.family()]));font.addWidget(self.font_box)
        self.size_box=QSpinBox();self.size_box.setRange(6,144);self.size_box.setValue(self.font_size);self.size_box.setSuffix(" pt");self.size_box.setFixedWidth(72)
        self.size_box.valueChanged.connect(lambda v:self.char_format(fontPointSize=v));font.addWidget(self.size_box)
        self.format_actions={}
        for label,tip,value in [("B","Bold","bold"),("I","Italic","italic"),("U","Underline","underline")]:
            a=QAction(label,self);a.setCheckable(True);a.setToolTip(tip)
            a.triggered.connect(lambda on,v=value:self.char_format(**{v:on}))
            b=QToolButton();b.setDefaultAction(a);b.setFixedWidth(29);b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setStyleSheet("font-weight:bold;" if value=="bold" else "font-style:italic;" if value=="italic" else "text-decoration:underline;")
            font.addWidget(b);self.format_actions[value]=a
        paragraph=group(home,"Paragraph")
        buttons(paragraph,[("RTL",lambda:self.direction(RTL),"Right-to-left"),("LTR",lambda:self.direction(LTR),"Left-to-right"),
                           ("Right",lambda:self.align(ALIGN.AlignRight),"Align right"),("Center",lambda:self.align(ALIGN.AlignHCenter),"Center"),("Left",lambda:self.align(ALIGN.AlignLeft),"Align left")])
        home.addStretch()
        insert=tab("Insert")
        content=group(insert,"Content")
        buttons(content,[("Image…",self.insert_image,"Embed an image"),("Table…",self.insert_table,"Insert a table"),
                         ("• Bullets",lambda:self.list_format(QTextListFormat.Style.ListDisc),"Bulleted list"),("1. Numbering",lambda:self.list_format(QTextListFormat.Style.ListDecimal),"Numbered list"),
                         ("Symbol…",self.insert_symbol,"Insert a special character")]);insert.addStretch()
        layout=tab("Layout")
        paper=group(layout,"Paper")
        buttons(paper,[("Page setup…",self.page_setup,"Paper and margins"),("Portrait",lambda:self.set_orientation(False),"Portrait orientation"),("Landscape",lambda:self.set_orientation(True),"Landscape orientation")])
        para=group(layout,"Paragraph")
        buttons(para,[("Justify",lambda:self.align(ALIGN.AlignJustify),"Justify paragraph"),("Line spacing…",self.line_spacing,"Set paragraph line spacing"),("Text colour",self.text_color,"Text colour"),("Highlight",lambda:self.text_color(True),"Highlight text")]);layout.addStretch()
        view=tab("View")
        panels=group(view,"Workspace")
        buttons(panels,[("Navigation",lambda:self.nav.setVisible(not self.nav.isVisible()),"Show or hide navigation"),("Properties",lambda:self.inspector.setVisible(not self.inspector.isVisible()),"Show or hide properties"),("Rulers",self.toggle_rulers,"Show or hide rulers"),("Fit width",self.fit_width,"Fit paper to workspace"),("100%",lambda:self.set_zoom(100),"Actual size"),
                        ("Print preview",self.print_preview,"View paginated output")]);view.addStretch()

    def make_workspace(self):
        self.splitter=QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setChildrenCollapsible(False)
        self.nav=QWidget();self.nav.setObjectName("sidebar");self.nav.setMinimumWidth(186);self.nav.setMaximumWidth(290)
        nav=QVBoxLayout(self.nav);nav.setContentsMargins(14,16,12,12);nav.setSpacing(10)
        title=QLabel("Navigation");title.setObjectName("panelTitle");nav.addWidget(title)
        self.search=QLineEdit();self.search.setPlaceholderText("Find in document");self.search.textChanged.connect(self.refresh_search);self.search.returnPressed.connect(self.find_next);nav.addWidget(self.search)
        row=QHBoxLayout();row.addWidget(self.button("↑",lambda:self.find_next(True),"Previous match"));row.addWidget(self.button("↓",self.find_next,"Next match"));self.find_count=QLabel("");self.find_count.setObjectName("muted");row.addWidget(self.find_count,1);nav.addLayout(row)
        nav.addWidget(self.button("Replace…",self.find_dialog,"Find and replace"))
        label=QLabel("Document outline");label.setObjectName("panelTitle");nav.addWidget(label)
        self.outline=QListWidget();self.outline.itemClicked.connect(self.jump_outline);nav.addWidget(self.outline,1)
        self.outline_help=QLabel("Apply a heading style to add it here.");self.outline_help.setObjectName("muted");self.outline_help.setWordWrap(True);nav.addWidget(self.outline_help)
        self.splitter.addWidget(self.nav);self.splitter.addWidget(self.tabs)
        self.inspector=QScrollArea();self.inspector.setWidgetResizable(True);self.inspector.setFrameShape(QFrame.Shape.NoFrame);self.inspector.setMinimumWidth(225);self.inspector.setMaximumWidth(320)
        properties=QWidget();properties.setObjectName("sidebar");self.inspector.setWidget(properties)
        ins=QVBoxLayout(properties);ins.setContentsMargins(15,16,15,12);ins.setSpacing(9)
        title=QLabel("Properties");title.setObjectName("panelTitle");ins.addWidget(title)
        label=QLabel("Paragraph style");label.setObjectName("muted");ins.addWidget(label)
        self.style_box=QComboBox();self.style_box.addItems(["Normal","Title","Heading 1","Heading 2","Heading 3"]);self.style_box.activated.connect(self.apply_style);ins.addWidget(self.style_box)
        self.spacing_box=QComboBox();self.spacing_box.addItems(["100% · Natural","120%","140%","160%","200%"]);self.spacing_box.activated.connect(lambda i:self.set_spacing([100,120,140,160,200][i]));ins.addWidget(self.spacing_box)
        row=QHBoxLayout();row.addWidget(self.button("Colour",self.text_color));row.addWidget(self.button("Highlight",lambda:self.text_color(True)));ins.addLayout(row)
        title=QLabel("Page layout");title.setObjectName("panelTitle");ins.addSpacing(12);ins.addWidget(title)
        self.paper_combo=QComboBox();self.paper_combo.addItems(PAGE_SIZES)
        self.orientation_combo=QComboBox();self.orientation_combo.addItems(["Portrait","Landscape"])
        form=QFormLayout();form.setSpacing(8)
        form.addRow("Size",self.paper_combo);form.addRow("Orientation",self.orientation_combo)
        self.margin_boxes=[]
        for name in ["Top","Bottom","Left","Right"]:
            b=QSpinBox();b.setRange(5,45);b.setSuffix(" mm");b.setValue(22);form.addRow(name,b);self.margin_boxes.append(b)
        ins.addLayout(form)
        self.page_dimensions=QLabel("");self.page_dimensions.setObjectName("muted");ins.addWidget(self.page_dimensions)
        ins.addWidget(self.button("Apply page settings",self.apply_inspector,primary=True))
        title=QLabel("View");title.setObjectName("panelTitle");ins.addSpacing(12);ins.addWidget(title)
        ins.addWidget(self.button("Fit to width",self.fit_width));ins.addWidget(self.button("Toggle rulers",self.toggle_rulers))
        ins.addStretch(1)
        self.splitter.addWidget(self.inspector);self.splitter.setStretchFactor(1,1);self.splitter.setSizes([211,975,255])
        self.root.addWidget(self.splitter,1)

    def current_canvas(self):
        return self.tabs.currentWidget()

    def set_zoom(self, value):
        if not self.editor():return
        value=max(25,min(250,round(value)))
        self.current_canvas().set_zoom(value)
        self.zoom_slider.blockSignals(True);self.zoom_slider.setValue(value);self.zoom_slider.blockSignals(False)
        self.zoom_label.setText(f"{value}%")

    def fit_width(self):
        if not self.editor():return
        self.current_canvas().fit=True;self.current_canvas().fit_width()
        self.zoom_label.setText("Fit")
        self.zoom_slider.blockSignals(True);self.zoom_slider.setValue(round(self.current_canvas().zoom*100));self.zoom_slider.blockSignals(False)

    def toggle_rulers(self):
        if self.editor():
            c=self.current_canvas();c.set_rulers(not c.horizontal.isVisible())

    def refresh_search(self,*_):
        ed=self.editor();term=self.search.text()
        if not ed or not term:self.find_count.setText("");return
        cur=QTextCursor(ed.document());count=0
        while count<10000:
            cur=ed.document().find(term,cur)
            if cur.isNull():break
            count+=1
        self.find_count.setText(f"{count:,} found")

    def find_next(self,backward=False):
        ed=self.editor();term=self.search.text()
        if not ed or not term:return
        flags=QTextDocument.FindFlag.FindBackward if backward else QTextDocument.FindFlag(0)
        if not ed.find(term,flags):
            c=ed.textCursor();c.movePosition(QTextCursor.MoveOperation.End if backward else QTextCursor.MoveOperation.Start);ed.setTextCursor(c);ed.find(term,flags)
        ed.setFocus();self.current_canvas().reveal_cursor()

    def refresh_outline(self):
        if not self.editor():return
        self.outline.clear();block=self.editor().document().begin()
        while block.isValid():
            level=block.blockFormat().headingLevel()
            if level and block.text().strip():
                item=QListWidgetItem("  "*max(level-1,0)+block.text().strip()[:100]);item.setData(Qt.ItemDataRole.UserRole,block.position());self.outline.addItem(item)
            block=block.next()
        self.outline_help.setVisible(not self.outline.count())

    def jump_outline(self,item):
        if ed:=self.editor():
            c=ed.textCursor();c.setPosition(item.data(Qt.ItemDataRole.UserRole));ed.setTextCursor(c);ed.setFocus();self.current_canvas().reveal_cursor()

    def apply_style(self,index):
        if not (ed:=self.editor()):return
        c=ed.textCursor();old=QTextCursor(c);c.beginEditBlock()
        c.select(QTextCursor.SelectionType.BlockUnderCursor)
        fmt=QTextBlockFormat();fmt.setHeadingLevel(0 if index==0 else max(1,index-1))
        fmt.setTopMargin(10 if index else 0);fmt.setBottomMargin(6 if index else 0);c.mergeBlockFormat(fmt)
        ch=QTextCharFormat();ch.setFontPointSize(self.font_size if index==0 else [0,36,30,26,23][index]);ch.setFontWeight(QFont.Weight.Bold if index else QFont.Weight.Normal)
        c.mergeCharFormat(ch);c.endEditBlock();ed.setTextCursor(old);ed.mergeCurrentCharFormat(ch);ed.setFocus();self.refresh_outline()

    def set_spacing(self,value):
        if ed:=self.editor():
            fmt=QTextBlockFormat();fmt.setLineHeight(value,QTextBlockFormat.LineHeightTypes.ProportionalHeight.value);ed.textCursor().mergeBlockFormat(fmt);ed.setFocus()

    def sync_inspector(self):
        if not (ed:=self.editor()):return
        p=ed.page;self.paper_combo.setCurrentText(p.size);self.orientation_combo.setCurrentIndex(int(p.landscape))
        l,t,r,b=p.margins_mm()
        for widget,v in zip(self.margin_boxes,(t,b,l,r)):widget.setValue(round(v))
        w,h=PAPER_MM[p.size]
        if p.landscape:w,h=h,w
        self.page_dimensions.setText(f"{w:g} × {h:g} mm")
        c=self.current_canvas()
        if hasattr(self,"zoom_label"):
            self.zoom_label.setText("Fit" if c.fit else f"{round(c.zoom*100)}%")
            self.zoom_slider.blockSignals(True);self.zoom_slider.setValue(round(c.zoom*100));self.zoom_slider.blockSignals(False)

    def apply_inspector(self):
        t,b,l,r=[box.value() for box in self.margin_boxes]
        self.set_page(PageSettings(self.paper_combo.currentText(),bool(self.orientation_combo.currentIndex()),22,l,t,r,b))

    def set_page(self,page):
        if ed:=self.editor():
            page.validate();ed.page=page;self.current_canvas().apply_page();ed.document().setModified(True);self.sync_inspector();self.update_status();ed.setFocus()

    def set_orientation(self,landscape):
        if ed:=self.editor():
            from dataclasses import replace
            self.set_page(replace(ed.page,landscape=landscape))

    def insert_symbol(self):
        if not (ed:=self.editor()):return
        char,ok=QInputDialog.getItem(self,"Insert symbol","Character",["﷽","ﷺ","ؐ","ؑ","ؒ","ؓ","ؔ","۔","،","؛","؟","٪","•","—","…"],0,False)
        if ok:ed.insertPlainText(char);ed.setFocus()

    def edit_dictionary(self):
        word,ok=QInputDialog.getText(self,"Roman Urdu dictionary","Roman spelling (English letters)")
        if not ok:return
        word=word.strip().lower()
        if not re.fullmatch("[a-z]+",word):return
        current=self.lexicon.get(word,"")
        value,ok=QInputDialog.getText(self,"Roman Urdu dictionary","Urdu word (leave empty to remove)",text=current)
        if ok:
            if value.strip():self.lexicon[word]=value.strip()
            else:self.lexicon.pop(word,None)
            self.settings.setValue("roman_dictionary",self.lexicon);self.update_status()

    def new_template(self):
        names=["Urdu article","Urdu letter","English report"]
        name,ok=QInputDialog.getItem(self,"New from template","Document type",names,0,False)
        if not ok:return
        if name==names[0]:
            paragraphs=[("عنوان",1,32),("ذیلی عنوان",2,24),("اپنی تحریر یہاں شروع کریں۔",0,20)]
        elif name==names[1]:
            paragraphs=[("خط",1,30),("تاریخ: __________",0,18),("محترم جناب،",0,20),("اپنے خط کا متن یہاں لکھیں۔",0,20),("خیر اندیش،",0,20),("نام: __________",0,18)]
        else:
            paragraphs=[("Report title",1,30),("Overview",2,22),("Write your introduction here.",0,14),("Findings",2,22),("Write your findings here.",0,14)]
        ed=self.new_document()
        c=ed.textCursor()
        for i,(content,level,size) in enumerate(paragraphs):
            b=QTextBlockFormat();b.setHeadingLevel(level);b.setLayoutDirection(LTR if name==names[2] else RTL)
            b.setAlignment((ALIGN.AlignLeft if name==names[2] else ALIGN.AlignRight)|ALIGN.AlignAbsolute);b.setBottomMargin(10 if level else 5)
            ch=QTextCharFormat();ch.setFontFamilies(["Arial" if name==names[2] else FONT_NAME]);ch.setFontPointSize(size);ch.setFontWeight(QFont.Weight.Bold if level else QFont.Weight.Normal)
            if i:c.insertBlock(b,ch)
            else:c.setBlockFormat(b);c.setCharFormat(ch)
            c.insertText(content,ch)
        c.movePosition(QTextCursor.MoveOperation.Start);ed.setTextCursor(c);ed.document().setModified(True);self.refresh_outline();self.sync_format();self.update_status()
        self.current_canvas().scroll_to_top()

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
        mode=self.mode
        for row,keys in enumerate(("1234567890","qwertyuiop[]","asdfghjkl;'","zxcvbnm,./?")):
            for col,key in enumerate(keys):
                key=key.upper() if self.shift.isChecked() else key
                mapped=key_for(mode,key)
                b=QPushButton(f"{mapped}   {key}"); b.setFont(QFont("Noto Naskh Arabic",12)); b.setMinimumHeight(34)
                b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                b.clicked.connect(lambda checked=False,c=mapped:self.insert_key(c))
                self.key_layout.addWidget(b,row,col)

        for col,(label,key) in enumerate([("Backspace","BACK"),("Space"," "),("Enter","\n")]):
            b=self.button(label,lambda checked=False,c=key:self.insert_key(c));self.key_layout.addWidget(b,4,col*4,1,4)

    def insert_key(self,c):
        if ed:=self.editor():
            if c=="BACK":ed.textCursor().deletePreviousChar()
            else:
                if ed.mode=="Roman Urdu" and c in (" ","\n",",",".","?"):ed.convert_roman()
                ed.insertPlainText(c)
            ed.setFocus()

    def change_mode(self,mode):
        self.mode=mode; self.settings.setValue("input",mode)
        if ed:=self.editor():
            ed.mode=mode
            if not ed.toPlainText(): ed.apply_direction(LTR if mode==MODES[0] else RTL)
        self.rebuild_keyboard(); self.update_status()

    def new_document(self, checked=False, html=None, page=None, path=None):
        direction=LTR if self.mode==MODES[0] else RTL
        ed=Editor(self.mode,self.font_name,self.font_size,direction)
        ed.lexicon=self.lexicon
        if page: ed.page=page
        if html is not None: ed.setHtml(html)
        ed.path=path
        ed.document().setModified(False)
        container=PageCanvas(ed,self.set_zoom,self.theme)
        ed.document().setModified(False)
        name=path.name if path else "Untitled"
        i=self.tabs.addTab(container,name); self.tabs.setCurrentIndex(i)
        ed.textChanged.connect(self.document_changed)
        ed.document().modificationChanged.connect(lambda changed,e=ed:self.mark_tab(e,changed))
        ed.cursorPositionChanged.connect(self.sync_format); ed.cursorPositionChanged.connect(self.update_status); ed.currentCharFormatChanged.connect(lambda _:self.sync_format())
        ed.setFocus()
        self.sync()
        QTimer.singleShot(0,container.scroll_to_top)
        return ed

    def document_changed(self):
        self.refresh_outline();self.refresh_search();self.update_status()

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
        self.sync_format(); self.update_status(); self.refresh_outline(); self.refresh_search(); self.sync_inspector()

    def sync_format(self):
        ed=self.editor()
        if not ed or not hasattr(self,"font_box"): return
        f=ed.currentCharFormat()
        self.font_box.blockSignals(True); self.font_box.setCurrentFont(ed.currentFont()); self.font_box.blockSignals(False)
        self.size_box.blockSignals(True); self.size_box.setValue(round(ed.fontPointSize() or self.font_size)); self.size_box.blockSignals(False)
        level=ed.textCursor().blockFormat().headingLevel()
        self.style_box.blockSignals(True);self.style_box.setCurrentIndex(1 if level==1 and ed.fontPointSize()>=36 else min(4,level+1) if level else 0);self.style_box.blockSignals(False)
        spacing=ed.textCursor().blockFormat().lineHeight() or 100
        self.spacing_box.blockSignals(True);self.spacing_box.setCurrentIndex(min(range(5),key=lambda i:abs([100,120,140,160,200][i]-spacing)));self.spacing_box.blockSignals(False)
        for key,on in [("bold",f.fontWeight()>=QFont.Weight.Bold),("italic",f.fontItalic()),("underline",f.fontUnderline())]:
            a=self.format_actions[key]; a.blockSignals(True); a.setChecked(on); a.blockSignals(False)

    def update_status(self):
        ed=self.editor()
        if not ed or not hasattr(self,"status"): return
        txt=ed.toPlainText()
        self.status.setText(f"{len(txt.split()):,} words    •    {len(txt):,} characters    |    {ed.page.size}    •    {'RTL' if ed.textCursor().blockFormat().layoutDirection()==RTL else 'LTR'}    |    {ed.mode}")
        _,word=ed.roman_word()
        opts=candidates(word,self.lexicon) if ed.mode=="Roman Urdu" else []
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
        margins=[]
        l.addRow("Paper size",size);l.addRow("Orientation",landscape)
        for label,v in zip(("Left","Top","Right","Bottom"),ed.page.margins_mm()):
            box=QSpinBox();box.setRange(5,45);box.setValue(round(v));box.setSuffix(" mm");margins.append(box);l.addRow(label,box)
        l.addRow(QLabel("Applies to the editing sheet, PDF and print."))
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(d.accept);buttons.rejected.connect(d.reject);l.addRow(buttons)
        if d.exec(): self.set_page(PageSettings(size.currentText(),landscape.isChecked(),22,*[m.value() for m in margins]))

    def printer(self,ed):
        from PySide6.QtCore import QMarginsF
        printer=QPrinter(QPrinter.PrinterMode.HighResolution)
        page_id=getattr(QPageSize.PageSizeId,ed.page.size)
        printer.setPageLayout(QPageLayout(QPageSize(page_id),QPageLayout.Orientation.Landscape if ed.page.landscape else QPageLayout.Orientation.Portrait,QMarginsF(*ed.page.margins_mm()),QPageLayout.Unit.Millimeter))
        return printer

    def print_layout(self,ed,printer):
        # Paginate a clone against the actual printable rectangle. This avoids
        # QTextDocument's implicit 20 mm margins and automatic page numbering.
        from PySide6.QtCore import QSizeF
        clone=ed.document().clone()
        clone.setDocumentMargin(0)
        rect=printer.pageLayout().paintRect(QPageLayout.Unit.Point)
        clone.setPageSize(QSizeF(rect.width()*ed.logicalDpiX()/72,rect.height()*ed.logicalDpiY()/72))
        clone.print_(printer)

    def export_pdf(self):
        if not (ed:=self.editor()):return
        path,_=QFileDialog.getSaveFileName(self,"Export PDF",str(ed.path.with_suffix(".pdf") if ed.path else Path.home()/"Untitled.pdf"),"PDF (*.pdf)")
        if path:
            if not path.lower().endswith(".pdf"):path+=".pdf"
            p=self.printer(ed);p.setOutputFormat(QPrinter.OutputFormat.PdfFormat);p.setOutputFileName(path);self.print_layout(ed,p)
            if Path(path).is_file() and Path(path).stat().st_size>0:self.statusBar().showMessage("PDF exported",5000)
            else:QMessageBox.warning(self,"PDF export failed","No PDF was created.")

    def print_preview(self):
        if ed:=self.editor():
            p=self.printer(ed);d=QPrintPreviewDialog(p,self);d.paintRequested.connect(lambda printer:self.print_layout(ed,printer));d.exec()

    def print_document(self):
        if ed:=self.editor():
            p=self.printer(ed);d=QPrintDialog(p,self)
            if d.exec():self.print_layout(ed,p)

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
        for i in range(self.tabs.count()):self.tabs.widget(i).set_theme(self.theme)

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
        company=QLabel("An App by NexaSecure Cloud and AI");company.setStyleSheet("color:#74aaf2;font-weight:700;");company.setAlignment(ALIGN.AlignCenter);l.addWidget(company)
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
    app.setStyle("Fusion")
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
            p=window.printer(ed);p.setOutputFormat(QPrinter.OutputFormat.PdfFormat);out=Path(folder)/"test.pdf";p.setOutputFileName(str(out));window.print_layout(ed,p)
            assert out.exists() and out.stat().st_size>0
        app.exit(0);return
    sys.exit(app.exec())
