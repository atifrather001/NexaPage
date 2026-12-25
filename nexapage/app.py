"""Native Qt 6 desktop application. No web view or network services."""
from __future__ import annotations
import base64
from pathlib import Path
import platform
import re
import sys
import unicodedata
import uuid
from datetime import date

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, QSettings, QSize, QStandardPaths, Qt, QTimer, Signal, QUrl, qVersion
from PySide6.QtGui import QAction, QBrush, QColor, QDesktopServices, QFont, QFontDatabase, QFontMetricsF, QIcon, QImage, QKeySequence, QPageLayout, QPageSize, QPalette, QPixmap, QTextBlockFormat, QTextCharFormat, QTextCursor, QTextDocument, QTextImageFormat, QTextLength, QTextTableFormat
from PySide6.QtWidgets import (QApplication, QCheckBox, QColorDialog, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFontComboBox, QFormLayout, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton, QScrollArea, QSizePolicy, QSpinBox, QSlider, QSplitter, QListWidget, QListWidgetItem, QTabWidget, QMenu, QTextEdit, QToolBar, QToolButton, QVBoxLayout, QWidget, QInputDialog)
from PySide6.QtNetwork import QSslSocket
from PySide6.QtPrintSupport import QPrintDialog, QPrintPreviewDialog, QPrinter
from . import PRODUCT, PUBLISHER, REPOSITORY, __version__
from .document import PageSettings, PAGE_SIZES, atomic_write, open_document, save_document, sanitize_html
from .keyboard import PHONETIC, ARABIC, key_for
from .workspace import PageCanvas
from .document import PAPER_MM
from .urdu import language, normalise_roman, normalise_urdu, URDU_TOKEN, CORRECTIONS, starter_lookup, CONTEXT_SENSITIVE, contextual_starter_lookup, context_words, contextual_preference_key, phrase_reading, IZAFAT
from . import inpage, lists, painter
from .ui import icon as ribbon_icon, PaperPreview, theme_thumbnail, colour_icon
from .themes import THEMES, get_theme
from .updates import Updater, UpdateWindow
from concurrent.futures import ThreadPoolExecutor

ASSETS=Path(__file__).parent/"assets"
MODES=("System / English","Urdu phonetic","Roman Urdu","Arabic")
RTL=Qt.LayoutDirection.RightToLeft
LTR=Qt.LayoutDirection.LeftToRight
ALIGN=Qt.AlignmentFlag
FONT_NAME="Noto Nastaliq Urdu"
TEXT_COLOURS=(("Black","#18232f"),("Slate","#52627a"),("Red","#be263b"),("Orange","#b45309"),("Gold","#9a6700"),("Green","#197047"),("Teal","#087f84"),("Blue","#2459ba"),("Purple","#7541b5"),("Pink","#b83074"),("White","#ffffff"))
HIGHLIGHT_COLOURS=(("Yellow","#fff176"),("Lemon","#f5f8ad"),("Peach","#ffcc99"),("Pink","#ffc1d9"),("Rose","#fca5a5"),("Mint","#b6efb7"),("Sky","#b7e3ff"),("Lavender","#ddc5ff"),("Grey","#dde3ea"))

def theme_styles(name="Midnight Sapphire"):
    t=get_theme(name)
    bg,panel,raised,border,text,muted,accent,selected = t.bg,t.panel,t.raised,t.border,t.text,t.muted,t.accent,t.selected
    return f"""
    QMainWindow,QDialog,QWidget#chrome {{background:{bg};color:{text};}}
    QWidget {{color:{text};}}
    QLabel {{color:{text};}}
    QLabel#muted {{color:{muted};}}
    QLabel#panelTitle {{font-size:15px;font-weight:700;color:{text};}}
    QFrame#ribbon,QWidget#sidebar {{background:{panel};}}
    QWidget#header {{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {panel},stop:1 {bg});border-bottom:1px solid {border};}}
    QWidget#suggestions {{background:{panel};border-bottom:1px solid {border};}}
    QLabel#languageLabel {{font-weight:700;color:{accent};}}
    QLabel#brand {{font-size:26px;font-weight:800;color:{text};}}
    QLabel#muted {{color:{muted};}}
    QPushButton#candidate {{background:{raised};color:{text};border:1px solid {border};padding:3px 10px;border-radius:7px;}}
    QPushButton#candidate:hover {{background:{selected};border-color:{accent};}}
    QPushButton#bestCandidate {{background:{selected};color:{text};border:1px solid {accent};padding:3px 10px;border-radius:7px;}}
    QWidget#propertyCard {{background:{panel};border:1px solid {border};border-radius:8px;}}
    QGroupBox {{border:1px solid {border};border-radius:7px;margin-top:14px;padding-top:8px;}}
    QGroupBox::title {{subcontrol-origin:margin;left:9px;padding:0 4px;color:{muted};}}
    QListWidget#issueList {{border-radius:6px;}}
    
    QFrame#ribbonDivider {{background:{border};max-width:1px;}}
    QToolButton#themeCard {{padding:8px;border-radius:10px;font-weight:600;}}
    QToolButton#themeCard:checked {{background:{selected};border:2px solid {accent};}}
    QFrame#ribbon {{border-top:1px solid {border};border-bottom:1px solid {border};}}
    QFrame#templateCard {{background:{panel};border:1px solid {border};border-radius:10px;}}
    QSplitter::handle {{background:{border};width:1px;}}
    QMenuBar,QMenu,QStatusBar {{background:{bg};color:{text};}}
    QMenu::item:selected {{background:{selected};}}
    QPushButton,QToolButton {{background:{raised};color:{text};border:1px solid {border};border-radius:5px;padding:6px 9px;}}
    QPushButton:hover,QToolButton:hover {{background:{selected};border-color:{accent};}}
    QPushButton:checked,QToolButton:checked {{background:{selected};border-color:{accent};color:{accent};}}
    QPushButton#primary {{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {t.primary},stop:1 {t.primary_end});color:white;border-color:{accent};font-weight:600;}}
    QPushButton#primary:hover {{background:{t.primary_end};border-color:{text};}}
    QComboBox,QSpinBox,QLineEdit {{background:{bg};color:{text};border:1px solid {border};border-radius:5px;padding:5px 7px;min-height:19px;}}
    QComboBox::drop-down {{width:18px;}}
    QComboBox QAbstractItemView,QListWidget {{background:{panel};color:{text};selection-background-color:{selected};border:1px solid {border};outline:0;}}
    QListWidget::item {{padding:8px 5px;border-bottom:1px solid {border};}}
    QTabWidget::pane {{border:0;background:{panel};}}
    QTabBar::tab {{background:{bg};color:{muted};padding:10px 18px;border:0;}}
    QTabBar::tab:selected {{color:{text};background:{panel};border-bottom:2px solid {accent};}}
    QTabBar::tab:hover {{color:{accent};}}
    QProgressBar {{background:{raised};border:1px solid {border};border-radius:4px;}}
    QProgressBar::chunk {{background:{accent};border-radius:3px;}}
    QStatusBar {{border-top:1px solid {border};}}
    QStatusBar QLabel {{color:{muted};}}
    QScrollBar:vertical {{background:{bg};width:11px;margin:0;}}
    QScrollBar:horizontal {{background:{bg};height:11px;margin:0;}}
    QScrollBar::handle {{background:{border};border-radius:4px;min-height:24px;min-width:24px;}}
    QScrollBar::add-line,QScrollBar::sub-line {{width:0;height:0;}}
    QSlider::groove:horizontal {{height:4px;background:{border};border-radius:2px;}}
    QSlider::handle:horizontal {{background:{accent};width:12px;margin:-4px 0;border-radius:6px;}}
    QTextEdit#paper {{background:#fffefa;color:#18232f;border:0;}}
    """


class PainterButton(QToolButton):
    """One click paints once; a double click keeps painting."""
    started=Signal(bool)
    def __init__(self):
        super().__init__();self._double=False
        self.clicked.connect(self.click_done)
    def click_done(self):
        if self._double:self._double=False
        else:self.started.emit(False)
    def mouseDoubleClickEvent(self,event):
        self._double=True
        super().mouseDoubleClickEvent(event)
        self.started.emit(True)

class Editor(QTextEdit):
    clicked_to_paint=Signal()
    cancel_paint=Signal()
    preferences_changed=Signal()
    proof_refresh=Signal()
    def __init__(self, mode, font_name, size, direction):
        super().__init__()
        self.setObjectName("paper")
        self.path: Path|None=None
        self.recovery_id=uuid.uuid4().hex
        self.page=PageSettings()
        self.mode=mode
        self.lexicon={}
        self.context_preferences={}
        self.context_enabled=True
        self.engine_provider=language
        self.proof_enabled=True
        self.auto_correct=False
        # Convert every word that has a good Urdu reading, not only the
        # hand-reviewed ones. Off here; the window applies the user's setting.
        self.convert_all=False
        self.auto_lists=True
        self.urdu_digits=False
        self._last_conversion=None
        self._kept_roman=None
        self.painting=False
        self.spell_issues=[]
        self._proof_marks=[]
        self._colour_preview=None
        self._applied_colour_view=None
        self._set_selection_palette(False)
        self.selectionChanged.connect(self.clear_colour_views)
        self.textChanged.connect(self.clear_colour_views)
        self.document().setDefaultFont(QFont(font_name,size))
        self.setFont(QFont(font_name,size))
        self.setAcceptRichText(True)
        self.setUndoRedoEnabled(True)
        self.setPlaceholderText("یہاں لکھیں…  |  Begin writing here…")
        self.setLayoutDirection(LTR)
        self.document().setDocumentMargin(34)
        self.apply_direction(direction)
        self.document().setModified(False)

    def _set_selection_palette(self, show_colour):
        # The real QTextCursor remains selected, but its normal blue overlay
        # must not mask the colour being previewed or just applied.
        palette=self.palette()
        palette.setBrush(QPalette.ColorRole.Highlight,QBrush(Qt.BrushStyle.NoBrush) if show_colour else QBrush(QColor("#b9d9ff")))
        palette.setBrush(QPalette.ColorRole.HighlightedText,QBrush(Qt.BrushStyle.NoBrush) if show_colour else QBrush(QColor("#152640")))
        self.setPalette(palette)

    def _colour_marks(self, view):
        cursor=self.textCursor()
        if view is None or not cursor.hasSelection():return []
        colour,highlight=view
        mark=QTextEdit.ExtraSelection();mark.cursor=QTextCursor(cursor)
        if highlight:
            mark.format.setBackground(QColor(colour) if colour is not None else self.palette().color(QPalette.ColorRole.Base))
            return [mark]
        # Preview text colour while preserving each original highlight, even
        # across mixed-format paragraphs. A selection's ordinary native
        # background otherwise masks the original character backgrounds.
        foreground=QColor(colour) if colour is not None else self.palette().color(QPalette.ColorRole.Text)
        paper=self.palette().color(QPalette.ColorRole.Base)
        mark.format.setForeground(foreground);mark.format.setBackground(paper)
        marks=[mark]
        end=cursor.selectionEnd();start=cursor.selectionStart()
        block=self.document().findBlock(start)
        while block.isValid() and block.position()<end:
            it=block.begin()
            while not it.atEnd():
                fragment=it.fragment()
                if fragment.isValid():
                    a=max(start,fragment.position());b=min(end,fragment.position()+fragment.length())
                    background=fragment.charFormat().background()
                    if a<b and background.style()!=Qt.BrushStyle.NoBrush:
                        part=QTextEdit.ExtraSelection();part.cursor=QTextCursor(self.document())
                        part.cursor.setPosition(a);part.cursor.setPosition(b,QTextCursor.MoveMode.KeepAnchor)
                        part.format.setForeground(foreground);part.format.setBackground(background);marks.append(part)
                it+=1
            block=block.next()
        return marks

    def _refresh_colour_view(self):
        view=self._colour_preview if self._colour_preview is not None else self._applied_colour_view
        marks=self._colour_marks(view)
        self._set_selection_palette(bool(marks))
        self.setExtraSelections(self._proof_marks+marks)
        self.viewport().update()

    def preview_colour(self, colour, highlight):
        if not self.textCursor().hasSelection():return
        self._colour_preview=(QColor(colour) if colour is not None else None,highlight)
        self._refresh_colour_view()

    def end_colour_preview(self):
        if self._colour_preview is None:return
        self._colour_preview=None
        self._refresh_colour_view()

    def show_applied_colour(self, colour, highlight):
        self._colour_preview=None
        self._applied_colour_view=(QColor(colour) if colour is not None else None,highlight) if self.textCursor().hasSelection() else None
        self._refresh_colour_view()

    def clear_colour_views(self):
        if self._colour_preview is None and self._applied_colour_view is None:return
        self._colour_preview=None
        self._applied_colour_view=None
        self._refresh_colour_view()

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
        lists.tidy(self.document())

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

    def roman_word(self, existing=False, cursor=None):
        """Find a whole Roman token, using Qt's UTF-16 cursor positions.
        Automatic commit only accesses a word immediately before the caret;
        explicit correction also supports selecting or clicking an old word.
        """
        cur=QTextCursor(cursor if cursor is not None else self.textCursor())
        if cur.hasSelection() and not existing:return None,""
        block=cur.block()
        text=block.text()
        for m in re.finditer(r"(?<![A-Za-z0-9@._/'’])[A-Za-z]+(?:['’][A-Za-z]+)*(?![A-Za-z0-9@_/'’])",text):
            if re.match(r"\.[A-Za-z0-9]",text[m.end():]):continue
            start=block.position()+len(text[:m.start()].encode("utf-16-le"))//2
            end=start+len(m.group().encode("utf-16-le"))//2
            if cur.hasSelection():
                matches=cur.selectionStart()==start and cur.selectionEnd()==end
            else:
                matches=start<=cur.position()<=end if existing else cur.position()==end
            if matches:
                cur.setPosition(start);cur.setPosition(end,QTextCursor.MoveMode.KeepAnchor)
                return cur,m.group()
        return None,""

    def surrounding_text(self,target):
        if target is None:return "",""
        left=QTextCursor(target);left.setPosition(target.selectionStart())
        left.movePosition(QTextCursor.MoveOperation.StartOfBlock,QTextCursor.MoveMode.KeepAnchor)
        right=QTextCursor(target);right.setPosition(target.selectionEnd())
        right.movePosition(QTextCursor.MoveOperation.EndOfBlock,QTextCursor.MoveMode.KeepAnchor)
        return left.selectedText()[-500:],right.selectedText()[:500]

    def roman_result(self,word,target=None):
        engine=self.engine_provider()
        if not self.context_enabled:
            return engine.lookup(word,self.lexicon) if engine else starter_lookup(word,self.lexicon)
        before,after=self.surrounding_text(target)
        if engine is not None:
            return engine.lookup_contextual(word,self.lexicon,before,after,self.context_preferences)
        return contextual_starter_lookup(word,self.lexicon,before,after,self.context_preferences)

    def replace_roman_target(self,cur,word,value,remember=False):
        if cur.selectedText()!=word:return False
        key=normalise_roman(word)
        context_key=""
        # Ambiguous words are learned in a context-specific way rather than
        # silently replacing every future occurrence.
        if remember and self.context_enabled and key in CONTEXT_SENSITIVE:
            before,after=self.surrounding_text(cur)
            context_key=contextual_preference_key(word,context_words(before,self.lexicon),
                                                 context_words(after,self.lexicon,left=False))
        cur.insertText(value);self.setTextCursor(cur)
        if remember and key not in CONTEXT_SENSITIVE:
            self.lexicon[key]=value;self.preferences_changed.emit()
        elif context_key:
            self.context_preferences[context_key]=value
            while len(self.context_preferences)>2000:
                self.context_preferences.pop(next(iter(self.context_preferences)))
            self.preferences_changed.emit()
        return True

    def convert_roman(self, option=None, remember=False, explicit=False):
        cur,word=self.roman_word(existing=explicit)
        if cur is None:return False
        if option is None and not explicit and self.convert_phrase(cur,word):return True
        result=self.roman_result(word,cur)
        if not result.choices or (option is None and not explicit and not self.commits(word,result)):return False
        if option is not None and option not in result.choices:return False
        return self.replace_roman_target(cur,word,option if option is not None else result.choices[0],remember)

    def commits(self,word,result):
        engine=self.engine_provider()
        return engine.commits(word,result,self.convert_all) if engine else result.automatic

    def convert_phrase(self,target,word):
        """Fix words that only read correctly together: assalam o alaikum,
        barah karam, tareekh-e-pakistan."""
        if normalise_roman(word) in self.lexicon:return False
        engine=self.engine_provider()
        before,_=self.surrounding_text(target)
        value=None;length=0
        compound=next((m for m in IZAFAT.finditer(before+word) if m.end()==len(before+word)),None)
        if compound and engine and self.convert_all:
            value=engine.convert_text(compound.group(),self.lexicon,full=True)
            if value==compound.group():return False
            length=len(compound.group())-len(word)
        elif not (word.casefold()=="e" and not self.convert_all) and (phrase:=phrase_reading(word,before)):
            length=len(phrase[0]);value=phrase[1]
        if not value:return False
        cur=QTextCursor(target);end=target.selectionEnd()
        # The replaced text is Roman or Urdu only: one UTF-16 unit a letter.
        cur.setPosition(target.selectionStart()-length);cur.setPosition(end,QTextCursor.MoveMode.KeepAnchor)
        cur.insertText(value);self.setTextCursor(cur)
        return True

    def append_candidate_space(self,target):
        cur=self.textCursor()
        return (not cur.hasSelection() and cur.position()==target.selectionEnd()
                and cur.position()==cur.block().position()+cur.block().length()-1)

    def accept_roman_candidate(self,option=None):
        target,word=self.roman_word(existing=True)
        if target is None:return False
        append_space=self.append_candidate_space(target)
        c=self.textCursor();c.beginEditBlock()
        try:
            if not self.convert_roman(option,remember=True,explicit=True):return False
            if append_space:self.insertPlainText(" ")
            return True
        finally:c.endEditBlock()

    def auto_correct_word(self):
        if not self.auto_correct or self.mode=="Arabic" or self.textCursor().hasSelection():return
        probe=QTextCursor(self.textCursor());probe.movePosition(QTextCursor.MoveOperation.StartOfBlock,QTextCursor.MoveMode.KeepAnchor)
        text=probe.selectedText();tokens=list(URDU_TOKEN.finditer(text))
        if not tokens or tokens[-1].end()!=len(text):return
        word=tokens[-1].group();correct=CORRECTIONS.get(normalise_urdu(word))
        if not correct:return
        engine=self.engine_provider()
        if engine and (normalise_urdu(word) in engine.user_words or normalise_urdu(word) in engine.ignored):return
        c=self.textCursor();end=c.position();c.setPosition(end-len(word.encode("utf-16-le"))//2);c.setPosition(end,QTextCursor.MoveMode.KeepAnchor)
        c.insertText(correct);self.setTextCursor(c)

    def insert_boundary(self,char):
        c=self.textCursor();c.beginEditBlock()
        _,typed=self.roman_word() if self.mode=="Roman Urdu" else (None,"")
        kept,self._kept_roman=self._kept_roman,None
        converted=self.convert_roman() if self.mode=="Roman Urdu" and kept!=(typed,c.position()) else False
        self.auto_correct_word()
        previous=QTextCursor(self.textCursor());previous.movePosition(QTextCursor.MoveOperation.PreviousCharacter,QTextCursor.MoveMode.KeepAnchor)
        if char in ",.?;" and (converted or self.mode=="Urdu phonetic" or URDU_TOKEN.fullmatch(previous.selectedText())):
            char=key_for("Urdu phonetic",char)
        if char=="\n":
            cursor=self.textCursor();cursor.insertBlock(cursor.blockFormat(),cursor.charFormat());self.setTextCursor(cursor)
        else:self.insertPlainText(char)
        c.endEditBlock()
        self._last_conversion=(typed,self.textCursor().position(),self.document().revision()) if converted and char!="\n" else None

    def set_painting(self,on):
        self.painting=on
        self.viewport().setCursor(Qt.CursorShape.CrossCursor if on else Qt.CursorShape.IBeamCursor)

    def mouseReleaseEvent(self,event):
        super().mouseReleaseEvent(event)
        if self.painting and event.button()==Qt.MouseButton.LeftButton:self.clicked_to_paint.emit()

    def restore_roman(self):
        """Backspace straight after a conversion brings the typed word back."""
        last,self._last_conversion=self._last_conversion,None
        cursor=self.textCursor()
        if last is None or cursor.hasSelection() or (cursor.position(),self.document().revision())!=last[1:]:return False
        self.undo()
        # The next space must not convert the word that was just restored.
        self._kept_roman=(last[0],self.textCursor().position())
        return True

    def list_key(self,event):
        """Word-style keys inside lists. Returns True when handled."""
        cursor=self.textCursor();block=cursor.block();key=event.key()
        enter=key in (Qt.Key.Key_Return,Qt.Key.Key_Enter)
        shift=bool(event.modifiers()&Qt.KeyboardModifier.ShiftModifier)
        if enter and shift:
            # A new line inside the same paragraph or list item.
            cursor.beginEditBlock()
            if self.mode=="Roman Urdu":self.convert_roman()
            self.auto_correct_word()
            self.textCursor().insertText("\u2028");cursor.endEditBlock();return True
        if not block.textList():
            return bool(event.text()==" " and self.auto_lists and self.start_list())
        at_start=not cursor.hasSelection() and cursor.positionInBlock()==0
        several=cursor.hasSelection() and len(lists.selected_blocks(cursor))>1
        if key in (Qt.Key.Key_Tab,Qt.Key.Key_Backtab) and (at_start or several):
            lists.change_level(cursor,-1 if key==Qt.Key.Key_Backtab or shift else 1);return True
        empty=at_start and not block.text()
        if (enter and empty) or (key==Qt.Key.Key_Backspace and at_start):
            if lists.level_of(block)>1:lists.change_level(cursor,-1)
            else:lists.clear(cursor)
            return True
        if enter and not cursor.hasSelection() and lists.is_check(block):
            self.insert_boundary("\n")
            lists.tidy(self.document());lists.set_ticked(self.textCursor().block(),False);return True
        return False

    def start_list(self):
        """Turn a typed "1. " or "* " at the start of a paragraph into a list."""
        cursor=self.textCursor()
        if cursor.hasSelection():return False
        typed=cursor.block().text()
        kind=lists.AUTOFORMAT.get(typed)
        if not kind or cursor.positionInBlock()!=len(typed):return False
        with lists.edit(self.document()):
            head=QTextCursor(cursor.block());head.setPosition(cursor.position(),QTextCursor.MoveMode.KeepAnchor);head.removeSelectedText()
            lists.apply_kind(self.textCursor(),kind)
        return True

    def keyPressEvent(self,event):
        # Undo and redo restore complete list states and must stay untouched.
        history=event.matches(QKeySequence.StandardKey.Undo) or event.matches(QKeySequence.StandardKey.Redo)
        before=self.document().blockCount();revision=self.document().revision()
        self.handle_key(event)
        if history or self.document().revision()==revision:return
        if self.document().blockCount()!=before:lists.tidy(self.document())
        elif self.textCursor().block().textList():lists.tidy(self.document(),self.textCursor().block())

    def handle_key(self,event):
        if self.painting and event.key()==Qt.Key.Key_Escape:self.cancel_paint.emit();return
        modifiers=event.modifiers()
        # Ctrl+1–4 (Command+1–4 on macOS) selects a visible Roman candidate.
        # Leave the usual shortcut handling alone when no candidate is active.
        if (self.mode=="Roman Urdu" and modifiers in
                (Qt.KeyboardModifier.ControlModifier,Qt.KeyboardModifier.MetaModifier)
                and Qt.Key.Key_1<=event.key()<=Qt.Key.Key_4):
            target,word=self.roman_word(existing=True)
            if word:
                choices=self.roman_result(word,target).choices
                index=event.key()-Qt.Key.Key_1
                if index<len(choices) and self.accept_roman_candidate(choices[index]):return
        if modifiers & (Qt.KeyboardModifier.ControlModifier|Qt.KeyboardModifier.MetaModifier|Qt.KeyboardModifier.AltModifier):
            return super().keyPressEvent(event)
        if event.key()==Qt.Key.Key_Backspace and self.restore_roman():return
        if self.list_key(event):return
        char=event.text()
        if self.urdu_digits and self.mode in ("Roman Urdu","Urdu phonetic") and len(char)==1 and char in "0123456789":
            self.insertPlainText(inpage.urdu_digits(char));return
        if self.mode=="Roman Urdu":
            if event.key()==Qt.Key.Key_Tab and self.accept_roman_candidate():return
            if char in (" ",",",".","?",";",":","!","\n","\r") or event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter):
                self.insert_boundary("\n" if event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter) else char);return
        if self.mode=="Urdu phonetic" and (char in (" ",",",".","?",";",":","!","\r","\n") or event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter)):
            self.insert_boundary("\n" if event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter) else char);return
        if self.mode in ("Urdu phonetic","Arabic") and len(char)==1:
            mapped=key_for(self.mode,char)
            if mapped != char:
                self.insertPlainText(mapped); return
        super().keyPressEvent(event)

    def proofread(self,engine):
        self.spell_issues=[];underlines=[]
        if self.proof_enabled and engine and self.mode!="Arabic":
            block=self.document().begin()
            while block.isValid() and len(self.spell_issues)<1000:
                text=block.text()
                for issue in engine.issues(text):
                    # Qt cursor positions use UTF-16 code units, not Python
                    # code-point offsets (emoji elsewhere must not shift marks).
                    start=block.position()+len(text[:issue.start].encode("utf-16-le"))//2
                    end=block.position()+len(text[:issue.end].encode("utf-16-le"))//2
                    c=QTextCursor(self.document());c.setPosition(start);c.setPosition(end,QTextCursor.MoveMode.KeepAnchor)
                    self.spell_issues.append((start,end,issue.word))
                    selection=QTextEdit.ExtraSelection();selection.cursor=c
                    selection.format.setUnderlineStyle(QTextCharFormat.UnderlineStyle.SpellCheckUnderline)
                    selection.format.setUnderlineColor(QColor("#d83f50"));underlines.append(selection)
                    if len(self.spell_issues)>=1000:break
                block=block.next()
        self._proof_marks=underlines
        self._refresh_colour_view()
        return self.spell_issues

    def issue_at(self,position):
        # Recompute only after document edits have been processed by the
        # debounce timer; validate stale positions before making a replacement.
        for start,end,word in self.spell_issues:
            if start<=position<=end:return start,end,word
        return None

    def issue_cursor(self,issue):
        if not issue:return None
        start,end,word=issue
        if end>=self.document().characterCount():return None
        c=QTextCursor(self.document());c.setPosition(start);c.setPosition(end,QTextCursor.MoveMode.KeepAnchor)
        return c if c.selectedText()==word else None

    def replace_issue(self,issue,value):
        c=self.issue_cursor(issue)
        if c is None:return False
        c.insertText(value);self.setTextCursor(c);self.proof_refresh.emit();return True

    def dictionary_action(self,word,add):
        engine=self.engine_provider()
        if engine:
            if add:engine.learn(word)
            else:engine.ignored.add(normalise_urdu(word))
        self.preferences_changed.emit();self.proof_refresh.emit()

    def contextMenuEvent(self,event):
        menu=self.createStandardContextMenu()
        pos=self.cursorForPosition(event.pos()).position()
        if self.mode=="Roman Urdu":
            target,word=self.roman_word(existing=True,cursor=self.cursorForPosition(event.pos()))
            if target is not None:
                result=self.roman_result(word,target)
                roman=QMenu("Roman Urdu — "+word,menu)
                for value in result.choices:
                    a=roman.addAction(value)
                    a.triggered.connect(lambda checked=False,c=target,w=word,v=value:self.replace_roman_target(c,w,v,True))
                if not result.choices:roman.addAction("No confident suggestion").setEnabled(False)
                menu.insertMenu(menu.actions()[0] if menu.actions() else None,roman)
        issue=self.issue_at(pos)
        if issue and self.issue_cursor(issue) is not None and (engine:=self.engine_provider()):
            proof=QMenu("Urdu spelling — "+issue[2],menu)
            suggestions=engine.suggest(issue[2])
            for value in suggestions:
                a=proof.addAction(value);a.triggered.connect(lambda checked=False,v=value,i=issue:self.replace_issue(i,v))
            if not suggestions:proof.addAction("No close suggestion").setEnabled(False)
            proof.addSeparator()
            proof.addAction("Add to personal dictionary",lambda:self.dictionary_action(issue[2],True))
            proof.addAction("Ignore this spelling (session)",lambda:self.dictionary_action(issue[2],False))
            menu.insertMenu(menu.actions()[0] if menu.actions() else None,proof)
        menu.exec(event.globalPos());menu.deleteLater()

class MainWindow(QMainWindow):
    def __init__(self, *, settings=None, data_dir=None, restore_recovery=True):
        super().__init__()
        # Explicit injection for automated builds. Normal app launches retain
        # exactly the existing settings, fonts and recovery location.
        self.settings=settings if settings is not None else QSettings()
        self.data_dir=Path(data_dir) if data_dir is not None else Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation))
        self.mode=self.settings.value("input","Roman Urdu")
        # Upgrade the previous default once; users who intentionally select
        # phonetic input after this upgrade keep their choice.
        if not self.settings.value("word_input_v3",False,type=bool):
            if self.mode=="Urdu phonetic":self.mode="Roman Urdu"
            self.settings.setValue("input",self.mode);self.settings.setValue("word_input_v3",True)
        if self.mode not in MODES:self.mode="Roman Urdu"
        self.context_enabled=self.settings.value("roman_context_enabled",True,type=bool)
        self.context_preferences=self.settings.value("roman_context_preferences",{})
        if not isinstance(self.context_preferences,dict):self.context_preferences={}
        self.proof_enabled=self.settings.value("urdu_proofing",True,type=bool)
        self.auto_correct=self.settings.value("urdu_auto_correct",False,type=bool)
        self.convert_all=self.settings.value("roman_convert_all",True,type=bool)
        self.auto_lists=self.settings.value("auto_lists",True,type=bool)
        self.urdu_digits=self.settings.value("urdu_digits",False,type=bool)
        self.copied_look=None;self.painter_sticky=False
        self.engine=None
        self._engine_pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix="urdu-language")
        self._engine_future=self._engine_pool.submit(language)
        self.lexicon=self.settings.value("roman_dictionary",{})
        if not isinstance(self.lexicon,dict):self.lexicon={}
        self.proof_timer=QTimer(self);self.proof_timer.setSingleShot(True);self.proof_timer.timeout.connect(self.refresh_proofing)
        self.engine_timer=QTimer(self);self.engine_timer.setInterval(100);self.engine_timer.timeout.connect(self.poll_language);self.engine_timer.start()
        self.active_issue=None
        self.font_name=self.settings.value("font",FONT_NAME)
        self.font_size=int(self.settings.value("font_size",20))
        self.theme=get_theme(self.settings.value("theme","Dark")).name
        self.auto=self.settings.value("autosave",True,type=bool)
        self.recovery=self.data_dir/"recovery"
        self.recovery.mkdir(parents=True,exist_ok=True)
        self.resize(1440,940)
        self.setMinimumSize(1200,620)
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
        self.fit_button=QPushButton("Fit width");self.fit_button.clicked.connect(self.fit_width)
        self.statusBar().addPermanentWidget(self.fit_button)
        self.zoom_slider=QSlider(Qt.Orientation.Horizontal);self.zoom_slider.setRange(25,250);self.zoom_slider.setValue(100);self.zoom_slider.setFixedWidth(116)
        self.zoom_slider.valueChanged.connect(self.set_zoom);self.statusBar().addPermanentWidget(self.zoom_slider)
        self.zoom_label=QLabel("Fit");self.zoom_label.setFixedWidth(52);self.statusBar().addPermanentWidget(self.zoom_label)
        self.updates=UpdateWindow(Updater(self),self.close,ASSETS/"icon.png",self)
        self.apply_theme()
        self.new_document()
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.autosave)
        self.timer.start(30000)
        if restore_recovery:self.offer_recovery()

    def editor(self):
        widget=self.tabs.currentWidget()
        return getattr(widget,"editor",None) if widget else None

    def make_header(self):
        bar=QWidget(); bar.setObjectName("header")
        layout=QHBoxLayout(bar); layout.setContentsMargins(20,12,20,12);layout.setSpacing(10)
        icon=QLabel(); icon.setPixmap(QPixmap(str(ASSETS/"icon.png")).scaled(44,44,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)); layout.addWidget(icon)
        title=QLabel("NexaPage"); title.setObjectName("brand"); layout.addWidget(title)
        label=QLabel("Publishing studio"); label.setObjectName("muted"); layout.addWidget(label)
        layout.addStretch()
        input_label=QLabel("Input");input_label.setObjectName("muted");layout.addWidget(input_label)
        self.mode_combo=QComboBox(); self.mode_combo.addItems(MODES); self.mode_combo.setCurrentText(self.mode);self.mode_combo.setMinimumWidth(150)
        self.mode_combo.setToolTip("Roman Urdu: type English-letter words. Urdu phonetic: map individual keys. System / English: native typing.")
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
        self.action(formatting,"Format Painter",lambda:self.start_painter())
        self.action(formatting,"Copy formatting",self.copy_format,"Ctrl+Shift+C")
        self.action(formatting,"Paste formatting",self.paste_format,"Ctrl+Shift+V")
        self.action(formatting,"Text colour…",self.text_color)
        self.action(formatting,"Highlight…",lambda:self.text_color(True))
        for name,a in [("Align right",ALIGN.AlignRight),("Align left",ALIGN.AlignLeft),("Center",ALIGN.AlignHCenter),("Justify",ALIGN.AlignJustify)]:self.action(formatting,name,lambda checked=False,v=a:self.align(v))
        self.list_menu(formatting.addMenu("Lists"))
        self.action(formatting,"Line spacing…",self.line_spacing)
        self.urdu_menu(self.menuBar().addMenu("&Urdu"))
        view=self.menuBar().addMenu("&View")
        self.action(view,"Zoom in",lambda:self.set_zoom(self.current_canvas().zoom*100+10) if self.editor() else None,"Ctrl++")
        self.action(view,"Zoom out",lambda:self.set_zoom(self.current_canvas().zoom*100-10) if self.editor() else None,"Ctrl+-")
        self.action(view,"On-screen keyboard",lambda:self.keyboard_button.toggle())
        self.action(view,"Fit width",self.fit_width)
        self.action(view,"Toggle navigation",lambda:self.nav.setVisible(not self.nav.isVisible()))
        self.action(view,"Toggle properties",lambda:self.inspector.setVisible(not self.inspector.isVisible()))
        self.action(view,"Colour themes…",self.show_themes)
        self.action(edit,"Roman Urdu dictionary…",self.edit_dictionary)
        review=self.menuBar().addMenu("&Review")
        self.action(review,"Review Urdu spelling",self.show_proofing)
        self.action(review,"Toggle Urdu spelling",self.toggle_proofing)
        self.action(review,"Convert selected Roman Urdu",self.convert_selection)
        self.action(review,"Convert whole document to Urdu",self.convert_document)
        self.action(review,"Personal spelling dictionary…",self.manage_words)
        help=self.menuBar().addMenu("&Help")
        self.action(help,"Settings",self.show_settings)
        update=self.action(help,"Check for Updates…",self.check_for_updates)
        update.setMenuRole(QAction.MenuRole.ApplicationSpecificRole)  # the NexaPage menu on a Mac, Help elsewhere
        self.action(help,"About NexaPage",self.show_about)

    def button(self, text, callback, tip=None, primary=False):
        b=QPushButton(text);b.clicked.connect(callback);b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        if tip:b.setToolTip(tip)
        if primary:b.setObjectName("primary")
        return b

    def make_format_toolbar(self):
        self.ribbon=QTabWidget();self.ribbon.setDocumentMode(True);self.ribbon.tabBar().setDrawBase(False);self.ribbon_icons=[]
        self.root.insertWidget(1,self.ribbon)
        def tab(name):
            w=QFrame();w.setObjectName("ribbon");layout=QHBoxLayout(w);layout.setContentsMargins(15,10,15,9);layout.setSpacing(12)
            self.ribbon.addTab(w,name);return layout
        def group(parent,label,rows=1):
            if parent.count():
                separator=QFrame();separator.setFrameShape(QFrame.Shape.NoFrame);separator.setFixedWidth(1);separator.setObjectName("ribbonDivider");parent.addWidget(separator)
            box=QWidget();l=QVBoxLayout(box);l.setContentsMargins(0,0,0,0);l.setSpacing(5)
            controls=[]
            for _ in range(rows):
                row=QHBoxLayout();row.setSpacing(5);l.addLayout(row);controls.append(row)
            caption=QLabel(label);caption.setObjectName("muted");caption.setAlignment(ALIGN.AlignCenter);l.addWidget(caption)
            parent.addWidget(box);return controls[0] if rows==1 else controls
        def buttons(row, items):
            for name,cb,tip in items:
                b=self.button(name,cb,tip,primary=name=="Save")
                i=ribbon_icon(name,get_theme(self.theme).accent)
                if not i.isNull():b.setIcon(i);b.setIconSize(QSize(18,18));self.ribbon_icons.append((b,name))
                if name in ("Right","Center","Left","Justify") and not i.isNull():b.setText("");b.setAccessibleName(name)
                row.addWidget(b)
        home=tab("Home")
        file,output=group(home,"Document",2)
        buttons(file,[("New",self.new_document,"New document"),("Open",self.open_file,"Open a document"),("Save",self.save_current,"Save document"),("Templates",self.new_template,"Create an editable document from a template")])
        buttons(output,[("Print",self.print_document,"Print document (Ctrl+P / Cmd+P)"),("Print preview",self.print_preview,"Review paginated pages before printing"),("PDF",self.export_pdf,"Export PDF")])
        undo,redo=group(home,"History",2)
        buttons(undo,[("↶ Undo",lambda:self.call_editor("undo"),"Undo last edit")])
        buttons(redo,[("↷ Redo",lambda:self.call_editor("redo"),"Redo last edit")])
        font,formatting=group(home,"Font",2)
        self.font_box=QFontComboBox();self.font_box.setCurrentFont(QFont(self.font_name));self.font_box.setMinimumWidth(158);self.font_box.setMaximumWidth(220)
        self.font_box.currentFontChanged.connect(lambda f:self.char_format(fontFamilies=[f.family()]));font.addWidget(self.font_box)
        self.size_box=QSpinBox();self.size_box.setRange(6,144);self.size_box.setValue(self.font_size);self.size_box.setSuffix(" pt");self.size_box.setFixedWidth(72)
        self.size_box.valueChanged.connect(lambda v:self.char_format(fontPointSize=v));font.addWidget(self.size_box)
        self.painter_button=PainterButton();self.painter_button.setText("Format Painter");self.painter_button.setCheckable(True);self.painter_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.painter_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon);self.painter_button.setToolTip("Copy formatting to other text. Click to paint once, double-click to paint several places, Esc to stop.")
        self.painter_button.setIcon(ribbon_icon("Format Painter",get_theme(self.theme).accent));self.painter_button.setIconSize(QSize(18,18));self.ribbon_icons.append((self.painter_button,"Format Painter"))
        self.painter_button.started.connect(self.start_painter);font.addWidget(self.painter_button)
        self.format_actions={}
        for label,tip,value in [("B","Bold","bold"),("I","Italic","italic"),("U","Underline","underline")]:
            a=QAction(label,self);a.setCheckable(True);a.setToolTip(tip)
            a.triggered.connect(lambda on,v=value:self.char_format(**{v:on}))
            b=QToolButton();b.setDefaultAction(a);b.setFixedWidth(29);b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setStyleSheet("font-weight:bold;" if value=="bold" else "font-style:italic;" if value=="italic" else "text-decoration:underline;")
            formatting.addWidget(b);self.format_actions[value]=a
        self.colour_buttons={}
        for highlight in (False,True):
            b=self.make_colour_button(highlight)
            formatting.addWidget(b);self.colour_buttons[highlight]=b
        direction,paragraph=group(home,"Paragraph",2)
        buttons(direction,[("RTL",lambda:self.direction(RTL),"Right-to-left"),("LTR",lambda:self.direction(LTR),"Left-to-right")])
        buttons(paragraph,[("Right",lambda:self.align(ALIGN.AlignRight),"Align right"),("Center",lambda:self.align(ALIGN.AlignHCenter),"Center"),("Left",lambda:self.align(ALIGN.AlignLeft),"Align left")])
        first,second=group(home,"Lists",2)
        self.list_buttons={}
        def split(row,text,tip,click,names):
            b=QToolButton();b.setText(text);b.setToolTip(tip);b.setAccessibleName(tip);b.setCheckable(True);b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup);b.setMenu(self.fill_list_menu(QMenu(b),names))
            b.clicked.connect(click);row.addWidget(b);self.list_buttons[names]=b
        split(first,"• ―","Bullets",lambda:self.list_kind(self.last_list_kind("bullet_kind","bullets",lists.BULLET_KINDS)),lists.BULLET_KINDS)
        split(first,"1. ―","Numbering",lambda:self.list_kind(self.last_list_kind("number_kind","numbers",lists.NUMBER_KINDS)),lists.NUMBER_KINDS)
        split(first,"1.1 ―","Multilevel list",lambda:self.list_kind("outline"),lists.OUTLINE_KINDS)
        buttons(second,[("⇤",lambda:self.indent_step(-1),"Decrease list level or indent (Shift+Tab)"),("⇥",lambda:self.indent_step(1),"Increase list level or indent (Tab)")])
        more=QToolButton();more.setText("More");more.setToolTip("Restart, continue or remove a list");more.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        more.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup);more.setMenu(self.list_menu(QMenu(more)));second.addWidget(more)
        home.addStretch()
        insert=tab("Insert")
        content=group(insert,"Content")
        buttons(content,[("Image…",self.insert_image,"Embed an image"),("Table…",self.insert_table,"Insert a table"),
                         ("Symbol…",self.insert_symbol,"Insert a special character")]);insert.addStretch()
        urdu=tab("Urdu")
        def drop(row,text,menu):
            b=QToolButton();b.setText(text);b.setFocusPolicy(Qt.FocusPolicy.NoFocus);b.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup);b.setMenu(menu(QMenu(b)));row.addWidget(b)
        nothing="Nothing to change here."
        marks=group(urdu,"Signs")
        drop(marks,"Aerab",lambda m:self.symbol_menu(m,inpage.AERAB));drop(marks,"Islamic signs",lambda m:self.symbol_menu(m,inpage.SYMBOLS))
        shape=group(urdu,"Nastaliq")
        buttons(shape,[("Stretch (kashida)",self.stretch,"Lengthen the words in the selection or paragraph"),("Remove kashida",lambda:self.urdu_tool(inpage.remove_kashida,nothing),"Take the stretching out again")])
        drop(shape,"Word spacing",self.spacing_menu)
        verse=group(urdu,"Poetry")
        buttons(verse,[("Couplets",lambda:self.poetry(),"Centre the selected lines two by two"),("Side by side",lambda:self.poetry(True),"Set the two misras of each verse in columns")])
        tools=group(urdu,"Text")
        buttons(tools,[("۱۲۳",lambda:self.urdu_tool(inpage.urdu_digits,nothing),"Change to Urdu digits"),("123",lambda:self.urdu_tool(inpage.english_digits,nothing),"Change to English digits"),
                       ("Remove aerab",lambda:self.urdu_tool(inpage.remove_aerab,nothing),"Remove vowel marks"),("Clean up",lambda:self.urdu_tool(inpage.clean_urdu,nothing),"Repair Arabic letters, spacing and punctuation in pasted Urdu")]);urdu.addStretch()
        layout=tab("Layout")
        paper=group(layout,"Paper")
        buttons(paper,[("Page setup…",self.page_setup,"Paper and margins"),("Portrait",lambda:self.set_orientation(False),"Portrait orientation"),("Landscape",lambda:self.set_orientation(True),"Landscape orientation")])
        para=group(layout,"Paragraph")
        buttons(para,[("Justify",lambda:self.align(ALIGN.AlignJustify),"Justify paragraph"),("Line spacing…",self.line_spacing,"Set paragraph line spacing"),("Text colour",self.text_color,"Text colour"),("Highlight",lambda:self.text_color(True),"Highlight text")]);layout.addStretch()
        review=tab("Review")
        text=group(review,"Roman Urdu")
        buttons(text,[("Convert selection",self.convert_selection,"Convert the selected Roman Urdu text"),("Convert document",self.convert_document,"Convert all Roman Urdu in this document"),("Roman dictionary",self.edit_dictionary,"Customize a Roman Urdu spelling")])
        spelling=group(review,"Proofing")
        buttons(spelling,[("Check spelling",self.show_proofing,"Review possible Urdu misspellings"),("Toggle spelling",self.toggle_proofing,"Enable or disable live underlines"),("Personal dictionary",self.manage_words,"Manage accepted Urdu words")])
        review.addStretch()
        view=tab("View")
        panels=group(view,"Workspace")
        buttons(panels,[("Navigation",lambda:self.nav.setVisible(not self.nav.isVisible()),"Show or hide navigation"),("Properties",lambda:self.inspector.setVisible(not self.inspector.isVisible()),"Show or hide properties"),("Rulers",self.toggle_rulers,"Show or hide rulers"),("Fit width",self.fit_width,"Fit paper to workspace"),("100%",lambda:self.set_zoom(100),"Actual size"),
                        ("Print preview",self.print_preview,"View paginated output")])
        appearance=group(view,"Appearance")
        buttons(appearance,[("Colour themes…",self.show_themes,"Preview and choose a workspace theme")]);view.addStretch()

    def make_workspace(self):
        self.splitter=QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setChildrenCollapsible(False)
        self.nav=QWidget();self.nav.setObjectName("sidebar");self.nav.setMinimumWidth(207);self.nav.setMaximumWidth(310)
        nav=QVBoxLayout(self.nav);nav.setContentsMargins(14,16,12,12);nav.setSpacing(10)
        title=QLabel("Workspace");title.setObjectName("panelTitle");nav.addWidget(title)
        self.nav_tabs=QTabWidget();self.nav_tabs.setDocumentMode(True);self.nav_tabs.tabBar().setDrawBase(False);self.nav_tabs.setElideMode(Qt.TextElideMode.ElideRight);nav.addWidget(self.nav_tabs,1)
        outline_page=QWidget();outline_page.setObjectName("sidebar");self.nav_tabs.addTab(outline_page,"Navigate")
        nav=QVBoxLayout(outline_page);nav.setContentsMargins(0,9,0,0);nav.setSpacing(8)
        self.search=QLineEdit();self.search.setPlaceholderText("Find in document");self.search.textChanged.connect(self.refresh_search);self.search.returnPressed.connect(self.find_next);nav.addWidget(self.search)
        row=QHBoxLayout();row.addWidget(self.button("↑",lambda:self.find_next(True),"Previous match"));row.addWidget(self.button("↓",self.find_next,"Next match"));self.find_count=QLabel("");self.find_count.setObjectName("muted");row.addWidget(self.find_count,1);nav.addLayout(row)
        nav.addWidget(self.button("Replace…",self.find_dialog,"Find and replace"))
        label=QLabel("Document outline");label.setObjectName("panelTitle");nav.addWidget(label)
        self.outline=QListWidget();self.outline.itemClicked.connect(self.jump_outline);nav.addWidget(self.outline,1)
        self.outline_help=QLabel("Apply a heading style to add it here.");self.outline_help.setObjectName("muted");self.outline_help.setWordWrap(True);nav.addWidget(self.outline_help)
        proof_page=QWidget();proof_page.setObjectName("sidebar");self.nav_tabs.addTab(proof_page,"Proofing")
        proof=QVBoxLayout(proof_page);proof.setContentsMargins(0,9,0,0);proof.setSpacing(8)
        self.proof_check=QCheckBox("Live Urdu spelling");self.proof_check.setChecked(self.proof_enabled);self.proof_check.toggled.connect(self.set_proofing);proof.addWidget(self.proof_check)
        self.autocorrect_check=QCheckBox("Auto-correct common typos");self.autocorrect_check.setChecked(self.auto_correct);self.autocorrect_check.toggled.connect(self.set_autocorrect);proof.addWidget(self.autocorrect_check)
        self.proof_summary=QLabel("Preparing dictionary…");self.proof_summary.setObjectName("muted");self.proof_summary.setWordWrap(True);proof.addWidget(self.proof_summary)
        self.issue_list=QListWidget();self.issue_list.setObjectName("issueList");self.issue_list.setFont(QFont("Noto Naskh Arabic",13));self.issue_list.itemClicked.connect(self.select_issue);proof.addWidget(self.issue_list,1)
        self.issue_word=QLabel("Select a word to review");self.issue_word.setWordWrap(True);self.issue_word.setObjectName("panelTitle");proof.addWidget(self.issue_word)
        self.correction_box=QComboBox();self.correction_box.setFont(QFont("Noto Naskh Arabic",13));self.correction_box.setMinimumHeight(34);proof.addWidget(self.correction_box)
        self.replace_word_button=self.button("Replace word",self.replace_spelling,primary=True);proof.addWidget(self.replace_word_button)
        self.ignore_word_button=self.button("Ignore",lambda:self.accept_spelling(False));self.add_word_button=self.button("Add word",lambda:self.accept_spelling(True))
        row=QHBoxLayout();row.addWidget(self.ignore_word_button);row.addWidget(self.add_word_button);proof.addLayout(row)
        self.replace_word_button.setEnabled(False);self.ignore_word_button.setEnabled(False);self.add_word_button.setEnabled(False)
        self.splitter.addWidget(self.nav)
        middle=QWidget();middle.setObjectName("chrome")
        mid=QVBoxLayout(middle);mid.setContentsMargins(0,0,0,0);mid.setSpacing(0)
        self.suggestion_bar=QWidget();self.suggestion_bar.setObjectName("suggestions")
        sugg=QHBoxLayout(self.suggestion_bar);sugg.setContentsMargins(12,5,10,5);sugg.setSpacing(6)
        self.suggest_label=QLabel("Roman Urdu");self.suggest_label.setObjectName("languageLabel");sugg.addWidget(self.suggest_label)
        self.suggest_info=QLabel("Type a Roman Urdu word");self.suggest_info.setObjectName("muted");sugg.addWidget(self.suggest_info)
        self.suggest_buttons=[]
        for i in range(4):
            b=self.button("",lambda checked=False,n=i:self.pick_candidate(n));b.setObjectName("bestCandidate" if i==0 else "candidate");b.setFont(QFont("Noto Naskh Arabic",13));b.setMinimumHeight(35);b.hide();self.suggest_buttons.append(b);sugg.addWidget(b)
        sugg.addStretch(1)
        self.keep_button=self.button("Keep English",self.keep_roman,"Keep this word as Latin text");self.keep_button.hide();sugg.addWidget(self.keep_button)
        mid.addWidget(self.suggestion_bar);mid.addWidget(self.tabs,1);self.splitter.addWidget(middle)
        self.inspector=QScrollArea();self.inspector.setWidgetResizable(True);self.inspector.setFrameShape(QFrame.Shape.NoFrame);self.inspector.setMinimumWidth(225);self.inspector.setMaximumWidth(320)
        properties=QWidget();properties.setObjectName("sidebar");self.inspector.setWidget(properties)
        ins=QVBoxLayout(properties);ins.setContentsMargins(15,16,15,12);ins.setSpacing(9)
        title=QLabel("Properties");title.setObjectName("panelTitle");ins.addWidget(title)
        label=QLabel("Paragraph style");label.setObjectName("muted");ins.addWidget(label)
        self.style_box=QComboBox();self.style_box.addItems(["Normal","Title","Heading 1","Heading 2","Heading 3"]);self.style_box.activated.connect(self.apply_style);ins.addWidget(self.style_box)
        self.spacing_box=QComboBox();self.spacing_box.addItems(["100% · Natural","120%","140%","160%","200%"]);self.spacing_box.activated.connect(lambda i:self.set_spacing([100,120,140,160,200][i]));ins.addWidget(self.spacing_box)
        row=QHBoxLayout();row.addWidget(self.button("Colour",self.text_color));row.addWidget(self.button("Highlight",lambda:self.text_color(True)));ins.addLayout(row)
        title=QLabel("Page layout");title.setObjectName("panelTitle");ins.addSpacing(10);ins.addWidget(title)
        self.paper_preview=PaperPreview();ins.addWidget(self.paper_preview)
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
        self.splitter.addWidget(self.inspector);self.splitter.setStretchFactor(1,1);self.splitter.setSizes([232,953,255])
        self.root.addWidget(self.splitter,1)

    def poll_language(self):
        if not self._engine_future.done():return
        self.engine_timer.stop()
        try:self.engine=self._engine_future.result()
        except Exception as e:
            self.proof_summary.setText("Dictionary unavailable: "+str(e));return
        personal=self.settings.value("urdu_personal_words",[],type=list)
        for word in personal:self.engine.learn(word)
        self.update_status();self.refresh_proofing()

    def save_language_preferences(self):
        self.settings.setValue("roman_dictionary",self.lexicon)
        self.settings.setValue("roman_context_preferences",self.context_preferences)
        if self.engine:self.settings.setValue("urdu_personal_words",sorted(self.engine.user_words))

    def set_proofing(self,on):
        self.proof_enabled=on;self.settings.setValue("urdu_proofing",on)
        if self.proof_check.isChecked()!=on:self.proof_check.setChecked(on)
        for i in range(self.tabs.count()):
            ed=self.tabs.widget(i).editor;ed.proof_enabled=on
            if not on:ed.proofread(None)
        self.refresh_proofing()

    def set_autocorrect(self,on):
        self.auto_correct=on;self.settings.setValue("urdu_auto_correct",on)
        if self.autocorrect_check.isChecked()!=on:self.autocorrect_check.setChecked(on)
        for i in range(self.tabs.count()):self.tabs.widget(i).editor.auto_correct=on

    def toggle_proofing(self):
        self.set_proofing(not self.proof_enabled)

    def show_proofing(self):
        self.nav.show();self.nav_tabs.setCurrentIndex(1)
        if not self.proof_enabled:self.set_proofing(True)
        self.refresh_proofing()

    def refresh_proofing(self):
        ed=self.editor()
        if not ed or not hasattr(self,"issue_list"):return
        # Preserve a selected issue only while it still exists.
        old=self.active_issue;issues=ed.proofread(self.engine)
        self.issue_list.clear()
        self.active_issue=None;self.correction_box.clear()
        self.issue_word.setText("Select a word to review")
        self.replace_word_button.setEnabled(False);self.ignore_word_button.setEnabled(False);self.add_word_button.setEnabled(False)
        if not self.engine:self.proof_summary.setText("Preparing Urdu dictionary…");return
        if not self.proof_enabled:self.proof_summary.setText("Spelling check is off");return
        if ed.mode=="Arabic":self.proof_summary.setText("Urdu spelling is paused in Arabic mode");return
        self.proof_summary.setText(f"{len(issues):,}{'+' if len(issues)>=1000 else ''} possible spelling {'issue' if len(issues)==1 else 'issues'}" if issues else "No possible spelling issues")
        for issue in issues:
            item=QListWidgetItem(issue[2]);item.setTextAlignment(ALIGN.AlignRight|ALIGN.AlignVCenter);item.setData(Qt.ItemDataRole.UserRole,list(issue));self.issue_list.addItem(item)
            if old==issue:self.issue_list.setCurrentItem(item)

    def select_issue(self,item):
        ed=self.editor()
        if not ed or not self.engine:return
        issue=tuple(item.data(Qt.ItemDataRole.UserRole));c=ed.issue_cursor(issue)
        if c is None:self.refresh_proofing();return
        self.active_issue=issue
        ed.setTextCursor(c);ed.setFocus();self.current_canvas().reveal_cursor()
        self.issue_word.setText(issue[2])
        suggestions=self.engine.suggest(issue[2]);self.correction_box.clear();self.correction_box.addItems(suggestions)
        self.replace_word_button.setEnabled(bool(suggestions));self.ignore_word_button.setEnabled(True);self.add_word_button.setEnabled(True)
        if not suggestions:self.issue_word.setText(issue[2]+" · No close suggestion")

    def replace_spelling(self):
        if self.active_issue and self.editor():
            self.editor().replace_issue(self.active_issue,self.correction_box.currentText());self.refresh_proofing()

    def accept_spelling(self,add):
        if self.active_issue and self.editor():
            self.editor().dictionary_action(self.active_issue[2],add);self.refresh_proofing()

    def manage_words(self):
        if not self.engine:return
        d=QDialog(self);d.setWindowTitle("Personal Urdu spelling dictionary");d.resize(450,460)
        l=QVBoxLayout(d);l.addWidget(QLabel("One accepted Urdu word per line. Stored only on this device."))
        t=QTextEdit();t.setFont(QFont("Noto Naskh Arabic",15));t.setPlainText("\n".join(sorted(self.engine.user_words)));l.addWidget(t)
        b=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);b.accepted.connect(d.accept);b.rejected.connect(d.reject);l.addWidget(b)
        if d.exec():
            self.engine.user_words.clear()
            for w in t.toPlainText().splitlines():self.engine.learn(w.strip())
            self.save_language_preferences();self.refresh_proofing()

    def convert_selection(self):
        if not (ed:=self.editor()):return
        c=ed.textCursor()
        if not c.hasSelection():self.statusBar().showMessage("Select Roman Urdu text first.",4000);return
        if not self.engine:self.statusBar().showMessage("Urdu dictionary is preparing.",3000);return
        original=c.selectedText().replace("\u2029","\n")
        converted=self.engine.convert_text(original,self.lexicon,context=self.context_enabled,preferences=self.context_preferences,full=True)
        if converted==original:self.statusBar().showMessage("No Roman Urdu words found.",4000);return
        c.insertText(converted);ed.setTextCursor(c);ed.setFocus()

    def convert_document(self):
        if not (ed:=self.editor()):return
        if not self.engine:self.statusBar().showMessage("Urdu dictionary is preparing.",3000);return
        convert=lambda text:self.engine.convert_text(text,self.lexicon,context=self.context_enabled,preferences=self.context_preferences,full=True)
        changed=self.transform_text(convert,whole=True)
        self.statusBar().showMessage("Converted. Undo brings the Roman text back." if changed else "No Roman Urdu words found.",5000)

    def start_painter(self,sticky=False):
        """Pick up the look at the cursor, then paint it where the user clicks."""
        if not (ed:=self.editor()):return self.stop_painter()
        if self.painter_active() and not sticky:return self.stop_painter()
        # The first half of a double click has already copied the look.
        if not self.painter_active():self.copy_format()
        self.painter_sticky=sticky
        self.show_painter(True)
        self.statusBar().showMessage("Select text to paint it. "+("Press Esc when you are done." if sticky else "Double-click the brush to paint several places."),7000)
        ed.setFocus()

    def painter_active(self):
        ed=self.editor();return bool(ed and ed.painting)

    def show_painter(self,on):
        self.painter_button.setChecked(on)
        for i in range(self.tabs.count()):self.tabs.widget(i).editor.set_painting(on)

    def stop_painter(self):
        self.painter_sticky=False;self.show_painter(False);self.statusBar().clearMessage()

    def copy_format(self):
        if ed:=self.editor():self.copied_look=painter.copy_look(ed.textCursor())

    def paste_format(self):
        ed=self.editor()
        if not ed or not self.copied_look:self.statusBar().showMessage("Copy formatting first.",4000);return
        painter.paint(ed.textCursor(),self.copied_look);ed.setFocus();self.sync_format();self.update_status()

    def paint_format(self):
        self.paste_format()
        if not self.painter_sticky:self.stop_painter()

    def transform_text(self,change,whole=False):
        """Rewrite text piece by piece so that its formatting is kept."""
        if not (ed:=self.editor()):return False
        cursor=ed.textCursor();document=ed.document()
        if cursor.hasSelection() and not whole:start,end=cursor.selectionStart(),cursor.selectionEnd()
        elif whole:start,end=0,document.characterCount()-1
        else:start,end=cursor.block().position(),cursor.block().position()+cursor.block().length()-1
        pieces=[];block=document.findBlock(start)
        while block.isValid() and block.position()<=end:
            it=block.begin()
            while not it.atEnd():
                f=it.fragment();it+=1
                a=max(start,f.position());b=min(end,f.position()+f.length())
                if a<b and not f.charFormat().isImageFormat():pieces.append((a,b))
            block=block.next()
        changed=False
        with lists.edit(document):
            for a,b in reversed(pieces):
                c=QTextCursor(document);c.setPosition(a);c.setPosition(b,QTextCursor.MoveMode.KeepAnchor)
                old=c.selectedText();new=change(old)
                if new!=old:
                    c.insertText(new,c.charFormat());changed=True;end+=len(new.encode("utf-16-le"))//2-(b-a)
            if cursor.hasSelection() and not whole:
                c=QTextCursor(document);c.setPosition(start);c.setPosition(end,QTextCursor.MoveMode.KeepAnchor);ed.setTextCursor(c)
        ed.setFocus();return changed

    def pick_candidate(self,i):
        if (ed:=self.editor()) and i<len(self.visible_candidates):
            ed.accept_roman_candidate(self.visible_candidates[i]);ed.setFocus()

    def keep_roman(self):
        if ed:=self.editor():
            target,_=ed.roman_word(existing=True)
            if target is not None and ed.append_candidate_space(target):ed.insertPlainText(" ")
            elif ed.textCursor().hasSelection():
                cur=ed.textCursor();cur.setPosition(cur.selectionEnd());ed.setTextCursor(cur)
            ed.setFocus()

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
        self.page_dimensions.setText(f"{w:g} × {h:g} mm");self.paper_preview.update_page(p,get_theme(self.theme))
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
        d=QDialog(self);d.setWindowTitle("NexaPage — Templates");d.resize(790,440)
        l=QVBoxLayout(d);l.setContentsMargins(24,23,24,20);l.setSpacing(16)
        title=QLabel("Create a document");title.setObjectName("brand");l.addWidget(title)
        grid=QHBoxLayout();grid.setSpacing(13);l.addLayout(grid,1)
        samples=[
            ("اردو مضمون","علم و ادب کی دنیا","اپنی تحریر یہاں شروع کریں۔"),
            ("خط","محترم جناب،","خیر اندیش،\nنام: __________"),
            ("Report","Overview","Introduction\nFindings\nConclusion")
        ]
        chosen=[]
        def select(name):chosen.append(name);d.accept()
        for name,sample in zip(names,samples):
            card=QFrame();card.setObjectName("templateCard");row=QVBoxLayout(card);row.setContentsMargins(13,13,13,13);row.setSpacing(10)
            paper=QWidget();paper.setStyleSheet("background:#fffefa;border-radius:5px;")
            page=QVBoxLayout(paper);page.setContentsMargins(13,16,13,14);page.setSpacing(7)
            is_urdu=name!="English report";align=(ALIGN.AlignRight if is_urdu else ALIGN.AlignLeft)|ALIGN.AlignAbsolute
            for i,line in enumerate(sample):
                label=QLabel(line);label.setWordWrap(True);label.setAlignment(align|ALIGN.AlignVCenter)
                label.setFont(QFont("Noto Nastaliq Urdu" if is_urdu else "Arial",16 if i==0 else 12,QFont.Weight.Bold if i==0 else QFont.Weight.Normal));label.setStyleSheet("color:#203954;border:0;")
                page.addWidget(label)
            page.addStretch();paper.setMinimumHeight(218);row.addWidget(paper,1)
            caption=QLabel(name);caption.setObjectName("panelTitle");row.addWidget(caption)
            row.addWidget(self.button("Create",lambda checked=False,n=name:select(n),primary=True));grid.addWidget(card,1)
        close=QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel);close.rejected.connect(d.reject);l.addWidget(close)
        if not d.exec() or not chosen:return
        name=chosen[0]
        if name==names[0]:
            paragraphs=[("عنوان",1,32),("ذیلی عنوان",2,24),("اپنی تحریر یہاں شروع کریں۔",0,20)]
        elif name==names[1]:
            paragraphs=[("خط",1,30),("تاریخ: __________",0,18),("محترم جناب،",0,20),("اپنے خط کا متن یہاں لکھیں۔",0,20),("خیر اندیش،",0,20),("نام: __________",0,18)]
        else:
            paragraphs=[("Report title",1,30),("Overview",2,22),("Write your introduction here.",0,14),("Findings",2,22),("Write your findings here.",0,14)]
        ed=self.new_document()
        self.mode_combo.setCurrentText("System / English" if name==names[2] else self.mode if self.mode in ("Roman Urdu","Urdu phonetic") else "Roman Urdu")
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
                if ed.mode in ("Roman Urdu","Urdu phonetic") and c in (" ","\n",",",".","?",";"):ed.insert_boundary(c)
                else:ed.insertPlainText(c)
            ed.setFocus()

    def change_mode(self,mode):
        self.mode=mode; self.settings.setValue("input",mode)
        if ed:=self.editor():
            ed.mode=mode
            if not ed.toPlainText():
                modified=ed.document().isModified();ed.apply_direction(LTR if mode==MODES[0] else RTL);ed.document().setModified(modified)
        self.rebuild_keyboard(); self.update_status();self.proof_timer.start(50)

    def new_document(self, checked=False, html=None, page=None, path=None):
        direction=LTR if self.mode==MODES[0] else RTL
        ed=Editor(self.mode,self.font_name,self.font_size,direction)
        ed.lexicon=self.lexicon
        ed.context_preferences=self.context_preferences
        ed.context_enabled=self.context_enabled
        ed.engine_provider=lambda:self.engine
        ed.proof_enabled=self.proof_enabled
        ed.auto_correct=self.auto_correct
        ed.convert_all=self.convert_all;ed.auto_lists=self.auto_lists;ed.urdu_digits=self.urdu_digits
        ed.preferences_changed.connect(self.save_language_preferences)
        ed.proof_refresh.connect(self.refresh_proofing)
        ed.clicked_to_paint.connect(self.paint_format);ed.cancel_paint.connect(self.stop_painter)
        ed.set_painting(self.painter_button.isChecked())
        if page: ed.page=page
        if html is not None:
            ed.setHtml(html);lists.tidy(ed.document())
        ed.path=path
        ed.document().setModified(False)
        container=PageCanvas(ed,self.set_zoom,self.theme)
        ed.document().setModified(False)
        name=path.name if path else "Untitled"
        i=self.tabs.addTab(container,name); self.tabs.setCurrentIndex(i)
        ed.textChanged.connect(self.document_changed)
        ed.document().modificationChanged.connect(lambda changed,e=ed:self.mark_tab(e,changed))
        ed.cursorPositionChanged.connect(self.sync_format); ed.cursorPositionChanged.connect(self.update_status); ed.selectionChanged.connect(self.update_status); ed.currentCharFormatChanged.connect(lambda _:self.sync_format())
        ed.setFocus()
        self.sync()
        QTimer.singleShot(0,container.scroll_to_top)
        return ed

    def document_changed(self):
        self.refresh_outline();self.refresh_search();self.update_status();self.proof_timer.start(260)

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
        self.sync_format(); self.update_status(); self.refresh_outline(); self.refresh_search(); self.sync_inspector();self.proof_timer.start(50)

    def sync_format(self):
        ed=self.editor()
        if not ed or not hasattr(self,"font_box"): return
        f=ed.currentCharFormat()
        self.sync_colour_controls(ed)
        shown=ed.currentFont()
        if shown.family()==lists.MARKER_FONT:shown=QFont(lists.body_families(lists.families(f),ed.document())[0])
        self.font_box.blockSignals(True); self.font_box.setCurrentFont(shown); self.font_box.blockSignals(False)
        kind=lists.kind_of(ed.textCursor().block())
        for names,b in self.list_buttons.items():b.setChecked(bool(kind and kind.name in names))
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
        roman=ed.mode=="Roman Urdu"
        self.suggestion_bar.setVisible(roman)
        target,word=ed.roman_word(existing=True) if roman else (None,"")
        result=ed.roman_result(word,target) if word else None
        self.visible_candidates=list(result.choices[:4]) if result else []
        self.suggest_label.setText(word if word and roman else "Roman Urdu")
        shortcut="⌘" if sys.platform=="darwin" else "Ctrl+"
        self.suggest_info.setToolTip(f"Tab chooses the first suggestion. {shortcut}1–4 chooses any of the four visible suggestions.")
        if result:
            if result.choices and target is not None and not ed.append_candidate_space(target):
                self.suggest_info.setText("Replace word · choose or Tab")
            else:
                self.suggest_info.setText("Context · Space accepts" if result.source=="Context match" else "Space accepts · Backspace undoes" if ed.commits(word,result) and not result.automatic else "Context · choose or Tab" if result.source in {"Context suggestion","Learned context"} else "Space accepts" if result.automatic else "Approximation · choose or Tab" if result.source=="Phonetic guess" else "Dictionary · choose or Tab" if result.source.startswith("Expanded") else "Choose or Tab" if result.choices else "Keep as typed")
        else:self.suggest_info.setText("Type words in English letters; Space commits known words")
        for i,b in enumerate(self.suggest_buttons):
            b.setVisible(i<len(self.visible_candidates))
            if i<len(self.visible_candidates):
                b.setText(f"{i+1} · {self.visible_candidates[i]}");b.setAccessibleName(f"{i+1}: {self.visible_candidates[i]}");b.setToolTip(f"{shortcut}{i+1}: choose {self.visible_candidates[i]}" + (" for this context" if normalise_roman(word) in CONTEXT_SENSITIVE else " and remember this spelling"))
        self.keep_button.setVisible(bool(word and roman))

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
        ed.mergeCurrentCharFormat(fmt); lists.tidy(ed.document(),ed.textCursor().block()); ed.setFocus()

    def direction(self,d):
        if ed:=self.editor(): ed.apply_direction(d); lists.tidy(ed.document()); ed.setFocus(); self.update_status()

    def align(self,a):
        if ed:=self.editor(): ed.setAlignment(a|ALIGN.AlignAbsolute); ed.setFocus()

    def list_kind(self,name):
        if ed:=self.editor():
            lists.apply_kind(ed.textCursor(),name)
            if name in lists.BULLET_KINDS+lists.NUMBER_KINDS:self.settings.setValue("bullet_kind" if name in lists.BULLET_KINDS else "number_kind",name)
            ed.setFocus();self.sync_format()

    def last_list_kind(self,setting,default,allowed):
        name=self.settings.value(setting,default)
        return name if name in allowed else default

    def indent_step(self,step):
        """Change list level, or the indent of ordinary paragraphs."""
        if not (ed:=self.editor()):return
        cursor=ed.textCursor()
        with lists.edit(ed.document()):
            lists.change_level(cursor,step)
            for block in lists.selected_blocks(cursor):
                if not block.textList():
                    fmt=QTextBlockFormat();fmt.setIndent(max(0,min(8,block.blockFormat().indent()+step)));QTextCursor(block).mergeBlockFormat(fmt)
        ed.setFocus()

    def clear_list(self):
        if ed:=self.editor():lists.clear(ed.textCursor());ed.setFocus();self.sync_format()

    def list_start(self,value=None):
        if not (ed:=self.editor()):return
        block=ed.textCursor().block()
        if not block.textList() or block.textList().format().style() in lists.BULLETS:
            self.statusBar().showMessage("Place the cursor in a numbered list first.",4000);return
        if value is None:
            value,ok=QInputDialog.getInt(self,"Set numbering value","Start this item at",lists.item_number(block),1,9999)
            if not ok:return
        lists.set_start(ed.textCursor(),value);ed.setFocus()

    def list_continue(self):
        if not (ed:=self.editor()):return
        block=ed.textCursor().block()
        last=lists.previous_number(block) if block.textList() else None
        if last is None:self.statusBar().showMessage("There is no earlier list of this kind to continue.",4000);return
        lists.set_start(ed.textCursor(),last+1);ed.setFocus()

    def toggle_check(self):
        if ed:=self.editor():
            if not lists.toggle_check(ed.textCursor()):self.statusBar().showMessage("Place the cursor in a checklist first.",4000)
            ed.setFocus()

    def fill_list_menu(self,menu,names):
        for name in names:menu.addAction(lists.KINDS[name].label,lambda n=name:self.list_kind(n))
        return menu

    def list_menu(self,menu):
        self.fill_list_menu(menu.addMenu("Bullets"),lists.BULLET_KINDS)
        self.fill_list_menu(menu.addMenu("Numbering"),lists.NUMBER_KINDS)
        self.fill_list_menu(menu.addMenu("Multilevel list"),lists.OUTLINE_KINDS)
        menu.addSeparator()
        menu.addAction("Increase list level",lambda:self.indent_step(1));menu.addAction("Decrease list level",lambda:self.indent_step(-1))
        menu.addAction("Restart at 1",lambda:self.list_start(1));menu.addAction("Continue numbering",self.list_continue)
        menu.addAction("Set numbering value…",lambda:self.list_start())
        menu.addAction("Tick / untick checklist item",self.toggle_check)
        menu.addSeparator();menu.addAction("Remove list",self.clear_list)
        return menu

    def urdu_tool(self,change,message):
        if not self.transform_text(change):self.statusBar().showMessage(message,4000)

    def stretch(self):
        if not (ed:=self.editor()):return
        cursor=ed.textCursor()
        if cursor.hasSelection():cursor.setPosition(cursor.selectionStart()+1)
        font=QFont(cursor.charFormat().font())
        names=lists.families(cursor.charFormat())
        font.setFamilies(lists.body_families(names,ed.document()))
        plain,long=(QFontMetricsF(font).horizontalAdvance(t) for t in ("محبت",inpage.add_kashida("محبت",3)))
        if long<=plain*1.02:
            self.statusBar().showMessage(f"{font.families()[0]} has no kashida. Choose a Naskh font, such as Noto Naskh Arabic, to stretch words.",7000);return
        self.urdu_tool(inpage.add_kashida,"Nothing to change here.")

    def spacing_menu(self,menu):
        for label,points in (("Tight",-3),("Normal",0),("Wide",4),("Wider",8),("Widest",14)):menu.addAction(label,lambda v=points:self.word_spacing(v))
        return menu

    def word_spacing(self,points):
        if ed:=self.editor():
            fmt=QTextCharFormat();fmt.setFontWordSpacing(points)
            c=ed.textCursor()
            if not c.hasSelection():c.select(QTextCursor.SelectionType.BlockUnderCursor)
            c.mergeCharFormat(fmt);ed.setFocus()

    def poetry(self,columns=False):
        """Lay the selected lines out as verses."""
        if not (ed:=self.editor()):return
        cursor=ed.textCursor()
        verses=inpage.couplets(cursor.selectedText())
        if not verses:self.statusBar().showMessage("Select the lines of poetry first, one misra on each line.",5000);return
        if any(b.textList() for b in lists.selected_blocks(cursor)):lists.clear(cursor)
        text=ed.currentCharFormat()
        with lists.edit(ed.document()):
            centre=QTextBlockFormat();centre.setLayoutDirection(RTL);centre.setAlignment(ALIGN.AlignHCenter)
            if columns:
                cursor.removeSelectedText()
                table=QTextTableFormat();table.setBorder(0);table.setCellPadding(4);table.setCellSpacing(0);table.setLayoutDirection(RTL)
                percent=QTextLength(QTextLength.Type.PercentageLength,50);table.setColumnWidthConstraints([percent,percent]);table.setWidth(QTextLength(QTextLength.Type.PercentageLength,100))
                made=cursor.insertTable(len(verses),2,table)
                for row,verse in enumerate(verses):
                    for column,line in enumerate(verse):
                        cell=made.cellAt(row,column).firstCursorPosition();cell.setBlockFormat(centre);cell.insertText(line,text)
            else:
                cursor.removeSelectedText()
                for i,(first,second) in enumerate(verses):
                    fmt=QTextBlockFormat(centre);fmt.setBottomMargin(12)
                    if i:cursor.insertBlock(fmt)
                    else:cursor.setBlockFormat(fmt)
                    cursor.insertText(first+("\u2028"+second if second else ""),text)
        ed.setFocus()

    def insert_mark(self,text):
        if ed:=self.editor():ed.insertPlainText(text);ed.setFocus()

    def set_typing_option(self,name,setting,on):
        setattr(self,name,on);self.settings.setValue(setting,on)
        for i in range(self.tabs.count()):setattr(self.tabs.widget(i).editor,name,on)
        self.update_status()

    def symbol_menu(self,menu,items):
        font=QFont("Noto Naskh Arabic",15)
        for value,label in items:
            shown="\u25cc"+value if len(value)==1 and unicodedata.combining(value) else value
            a=menu.addAction(f"{shown}    {label}",lambda v=value:self.insert_mark(v));a.setFont(font)
        return menu

    def urdu_menu(self,menu):
        """InPage-style Urdu typesetting tools."""
        self.symbol_menu(menu.addMenu("Aerab (vowel marks)"),inpage.AERAB)
        self.symbol_menu(menu.addMenu("Islamic signs and Urdu punctuation"),inpage.SYMBOLS)
        menu.addSeparator()
        nothing="Nothing to change here."
        kashida=menu.addMenu("Kashida (stretch words)")
        kashida.addAction("Stretch",self.stretch);kashida.addAction("Remove",lambda:self.urdu_tool(inpage.remove_kashida,nothing))
        self.spacing_menu(menu.addMenu("Word spacing"))
        verse=menu.addMenu("Poetry")
        verse.addAction("Centred couplets",lambda:self.poetry());verse.addAction("Misras side by side",lambda:self.poetry(True))
        digits=menu.addMenu("Digits")
        digits.addAction("Change to Urdu digits ۱۲۳",lambda:self.urdu_tool(inpage.urdu_digits,nothing));digits.addAction("Change to English digits 123",lambda:self.urdu_tool(inpage.english_digits,nothing))
        self.urdu_digits_action=digits.addAction("Type Urdu digits");self.urdu_digits_action.setCheckable(True);self.urdu_digits_action.setChecked(self.urdu_digits)
        self.urdu_digits_action.toggled.connect(lambda on:self.set_typing_option("urdu_digits","urdu_digits",on))
        menu.addSeparator()
        menu.addAction("Remove aerab",lambda:self.urdu_tool(inpage.remove_aerab,nothing))
        menu.addAction("Clean up pasted Urdu",lambda:self.urdu_tool(inpage.clean_urdu,nothing))
        return menu

    def line_spacing(self):
        if ed:=self.editor():
            v,ok=QInputDialog.getInt(self,"Line spacing","Percentage of natural line height",130,100,300,10)
            if ok:
                fmt=QTextBlockFormat();fmt.setLineHeight(v,QTextBlockFormat.LineHeightTypes.ProportionalHeight.value)
                ed.textCursor().mergeBlockFormat(fmt)

    def make_colour_button(self,highlight=False):
        label="Highlight" if highlight else "Text colour"
        b=QToolButton();b.setText(label);b.setAccessibleName(label)
        b.setFocusPolicy(Qt.FocusPolicy.NoFocus);b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        b.setIconSize(QSize(18,18));b.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        b.setToolTip(f"{label} — hover to preview, click to apply or reset")
        menu=QMenu(b);b.setMenu(menu)
        swatches=set()
        preview_editor=[None]
        def begin():
            preview_editor[0]=self.editor()
        def hover(action):
            ed=preview_editor[0]
            if ed is not None:
                if action in swatches:ed.preview_colour(action.data(),highlight)
                else:ed.end_colour_preview()
        def finish():
            ed=preview_editor[0];preview_editor[0]=None
            if ed is not None:ed.end_colour_preview()
        menu.aboutToShow.connect(begin)
        menu.hovered.connect(hover)
        menu.aboutToHide.connect(finish)
        for name,value in (("No highlight" if highlight else "Default text colour",None),*(HIGHLIGHT_COLOURS if highlight else TEXT_COLOURS)):
            action=menu.addAction(name)
            action.setData(value);swatches.add(action)
            action.triggered.connect(lambda checked=False,c=value,h=highlight:self.apply_text_colour(c,h))
            if value is None:menu.addSeparator()
        menu.addSeparator()
        menu.addAction("More colours…",lambda:self.text_color(highlight))
        self.refresh_colour_menu(b,highlight)
        return b

    def refresh_colour_menu(self,b,highlight):
        theme=get_theme(self.theme)
        b.setIcon(colour_icon(None,highlight,theme.text))
        for action in b.menu().actions():
            if action.isSeparator() or action.text()=="More colours…":continue
            action.setIcon(colour_icon(action.data(),foreground=theme.text,swatch_only=True))

    def sync_colour_controls(self,ed):
        if not hasattr(self,"colour_buttons"):return
        fmt=ed.currentCharFormat();theme=get_theme(self.theme)
        for highlight,b in self.colour_buttons.items():
            brush=fmt.background() if highlight else fmt.foreground()
            c=brush.color() if brush.style()!=Qt.BrushStyle.NoBrush else None
            b.setIcon(colour_icon(c,highlight,theme.text))

    def apply_text_colour(self,colour,highlight=False):
        if ed:=self.editor():
            fmt=QTextCharFormat()
            brush=QBrush(QColor(colour)) if colour is not None else QBrush(Qt.BrushStyle.NoBrush)
            if highlight:fmt.setBackground(brush)
            else:fmt.setForeground(brush)
            ed.mergeCurrentCharFormat(fmt)
            ed.show_applied_colour(colour,highlight)
            ed.setFocus()
            self.sync_colour_controls(ed)

    def text_color(self,highlight=False):
        if ed:=self.editor():
            brush=ed.currentCharFormat().background() if highlight else ed.currentCharFormat().foreground()
            initial=brush.color() if brush.style()!=Qt.BrushStyle.NoBrush else QColor("#fff176" if highlight else "#18232f")
            dialog=QColorDialog(initial,self)
            dialog.setWindowTitle("Highlight colour" if highlight else "Text colour")
            # Use the Qt dialog on both platforms so changes reliably emit
            # currentColorChanged, including keyboard-driven colour changes.
            dialog.setOption(QColorDialog.ColorDialogOption.DontUseNativeDialog,True)
            dialog.currentColorChanged.connect(lambda c:ed.preview_colour(c,highlight))
            ed.preview_colour(initial,highlight)
            try:
                accepted=dialog.exec()==QDialog.DialogCode.Accepted
                colour=dialog.selectedColor()
            finally:
                ed.end_colour_preview()
                dialog.deleteLater()
            if accepted and colour.isValid():self.apply_text_colour(colour,highlight)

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
        self.updates.updater.cancel()
        self.engine_timer.stop();self.proof_timer.stop();self._engine_pool.shutdown(wait=False,cancel_futures=True)
        event.accept()
    
    def apply_theme(self):
        QApplication.instance().setStyleSheet(theme_styles(self.theme))
        for i in range(self.tabs.count()):self.tabs.widget(i).set_theme(self.theme)
        for b,name in self.ribbon_icons:b.setIcon(ribbon_icon(name,get_theme(self.theme).accent))
        for highlight,b in self.colour_buttons.items():self.refresh_colour_menu(b,highlight)
        if self.editor():
            self.sync_colour_controls(self.editor())
            self.paper_preview.update_page(self.editor().page,get_theme(self.theme))

    def set_theme(self,name,persist=True):
        self.theme=get_theme(name).name
        self.apply_theme()
        if persist:self.settings.setValue("theme",self.theme)

    def show_themes(self):
        """Live, non-destructive previews; Cancel restores the previous theme."""
        original=self.theme
        d=QDialog(self);d.setWindowTitle("NexaPage — Colour themes");d.resize(850,480)
        l=QVBoxLayout(d);l.setContentsMargins(24,24,24,20);l.setSpacing(15)
        title=QLabel("Choose your workspace");title.setObjectName("brand");l.addWidget(title)
        description=QLabel("Preview a theme in the workspace. Your document colours and print output remain unchanged.")
        description.setObjectName("muted");description.setWordWrap(True);l.addWidget(description)
        grid=QGridLayout();grid.setSpacing(12);l.addLayout(grid,1)
        cards=[]
        def preview(name):
            self.set_theme(name,persist=False)
            for card in cards:card.setChecked(card.property("themeName")==name)
        for i,t in enumerate(THEMES):
            card=QToolButton();card.setObjectName("themeCard");card.setProperty("themeName",t.name)
            card.setText(t.name.replace("&","&&"));card.setIcon(theme_thumbnail(t));card.setIconSize(QSize(166,100))
            card.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            card.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
            card.setCheckable(True);card.setChecked(t.name==original)
            card.clicked.connect(lambda checked=False,n=t.name:preview(n))
            cards.append(card);grid.addWidget(card,i//4,i%4)
        b=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        b.button(QDialogButtonBox.StandardButton.Ok).setText("Apply theme")
        b.button(QDialogButtonBox.StandardButton.Ok).setObjectName("primary")
        b.accepted.connect(d.accept);b.rejected.connect(d.reject);l.addWidget(b)
        if d.exec():self.settings.setValue("theme",self.theme)
        else:self.set_theme(original,persist=False)

    def show_settings(self):
        d=QDialog(self);d.setWindowTitle("NexaPage Settings");d.resize(610,440)
        l=QFormLayout(d); theme=QComboBox();theme.addItems([t.name for t in THEMES]);theme.setCurrentText(self.theme)
        original_theme=self.theme
        theme.currentTextChanged.connect(lambda name:self.set_theme(name,persist=False))
        mode=QComboBox();mode.addItems(MODES);mode.setCurrentText(self.mode)
        font=QFontComboBox();font.setCurrentFont(QFont(self.font_name))
        size=QSpinBox();size.setRange(6,144);size.setValue(self.font_size);size.setSuffix(" pt")
        auto=QCheckBox("Save local recovery snapshots every 30 seconds");auto.setChecked(self.auto)
        l.addRow("Appearance",theme);l.addRow("Input method",mode);l.addRow("Default document font",font);l.addRow("Default font size",size);l.addRow("Recovery",auto)
        context=QCheckBox("Rank Roman Urdu using surrounding words (offline)");context.setChecked(self.context_enabled);l.addRow("Sentence context",context)
        every=QCheckBox("Convert every word that has an Urdu reading");every.setToolTip("Off: only convert words from the reviewed dictionary and leave the rest for you to choose.");every.setChecked(self.convert_all);l.addRow("Roman Urdu typing",every)
        digits=QCheckBox("Type Urdu digits ۱۲۳");digits.setChecked(self.urdu_digits);l.addRow("Digits",digits)
        auto_list=QCheckBox('Start a list when I type "1. " or "* "');auto_list.setChecked(self.auto_lists);l.addRow("Lists",auto_list)
        reset_context=QPushButton("Clear learned context choices…")
        def clear_context():
            if QMessageBox.question(d,"Clear learned context","Remove locally learned context choices? Your personal Roman dictionary and documents will remain unchanged.")==QMessageBox.StandardButton.Yes:
                self.context_preferences.clear();self.save_language_preferences();self.update_status()
        reset_context.clicked.connect(clear_context);l.addRow("Context learning",reset_context)
        proof=QCheckBox("Underline possible Urdu misspellings");proof.setChecked(self.proof_enabled);l.addRow("Urdu proofing",proof)
        auto_correct=QCheckBox("Correct recognized typos as I type");auto_correct.setChecked(self.auto_correct);l.addRow("Auto-correction",auto_correct)
        import_btn=QPushButton("Import TTF / OTF font…");l.addRow("Fonts",import_btn);notice=QLabel("Imported fonts are copied locally for future sessions. Only import fonts you are licensed to use.");notice.setWordWrap(True);l.addRow(notice)
        def import_font():
            path,_=QFileDialog.getOpenFileName(d,"Import font","","Fonts (*.ttf *.otf)")
            if path:
                import shutil
                folder=self.data_dir/"fonts";folder.mkdir(parents=True,exist_ok=True)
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
            self.context_enabled=context.isChecked();self.settings.setValue("roman_context_enabled",self.context_enabled)
            for i in range(self.tabs.count()):self.tabs.widget(i).editor.context_enabled=self.context_enabled
            self.set_typing_option("convert_all","roman_convert_all",every.isChecked());self.set_typing_option("auto_lists","auto_lists",auto_list.isChecked())
            self.urdu_digits_action.setChecked(digits.isChecked())
            self.mode_combo.setCurrentText(mode.currentText());self.set_proofing(proof.isChecked());self.set_autocorrect(auto_correct.isChecked());self.apply_theme();self.update_status()
        else:self.set_theme(original_theme,persist=False)
    
    def show_about(self):
        d=QDialog(self);d.setWindowTitle("About NexaPage");d.resize(550,610)
        l=QVBoxLayout(d);l.setContentsMargins(30,24,30,22);l.setSpacing(12)
        logo=QLabel();logo.setAlignment(ALIGN.AlignCenter);logo.setPixmap(QPixmap(str(ASSETS/"icon.png")).scaled(130,130,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation));l.addWidget(logo)
        title=QLabel(PRODUCT);title.setAlignment(ALIGN.AlignCenter);title.setStyleSheet("font-size:28px;font-weight:700;");l.addWidget(title)
        version=QLabel("Version "+__version__);version.setAlignment(ALIGN.AlignCenter);version.setObjectName("muted");l.addWidget(version)
        company=QLabel("An App by NexaSecure Cloud and AI");company.setStyleSheet(f"color:{get_theme(self.theme).accent};font-weight:700;");company.setAlignment(ALIGN.AlignCenter);l.addWidget(company)
        desc=QLabel("A free, local-first multilingual word processor for Windows and macOS. Write beautifully shaped Urdu, Arabic and English documents with native Unicode editing, offline input methods and print-ready PDF export.");desc.setWordWrap(True);desc.setAlignment(ALIGN.AlignCenter);l.addWidget(desc)
        row=QHBoxLayout()
        for name,url in [("GitHub",REPOSITORY),("Report issue",REPOSITORY+"/issues/new")]:
            b=QPushButton(name);b.clicked.connect(lambda checked=False,u=url:QDesktopServices.openUrl(QUrl(u)));row.addWidget(b)
        b=QPushButton("Licenses");b.clicked.connect(self.show_licenses);row.addWidget(b);l.addLayout(row)
        # Close About first: it would block the update window.
        b=QPushButton("Check for Updates");b.clicked.connect(lambda:(d.reject(),self.check_for_updates()));l.addWidget(b)
        info=f"NexaPage {__version__}\nQt {qVersion()} · PySide6\n{platform.system()} {platform.release()} ({platform.machine()})\nPython {platform.python_version()}"
        box=QLabel(info);box.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);box.setStyleSheet("border:1px solid #657984;border-radius:8px;padding:14px;font-family:monospace;");l.addWidget(box)
        copy=QPushButton("Copy version info");copy.clicked.connect(lambda:QApplication.clipboard().setText(info));l.addWidget(copy)
        legal=QLabel(f"© {date.today().year} {PUBLISHER}\nFree and open source under the MIT License.\nIncludes Qt, PySide6, Noto fonts and separately licensed Urdu language data.")
        legal.setWordWrap(True);legal.setAlignment(ALIGN.AlignCenter);legal.setObjectName("muted");l.addWidget(legal)
        close=QDialogButtonBox(QDialogButtonBox.StandardButton.Close);close.rejected.connect(d.reject);l.addWidget(close);d.exec()

    def check_for_updates(self):
        self.updates.check()

    def show_licenses(self):
        d=QDialog(self);d.setWindowTitle("Licenses");d.resize(720,550)
        l=QVBoxLayout(d);t=QTextEdit();t.setReadOnly(True)
        license_path=ASSETS/"LICENSE.txt"
        t.setPlainText("NEXAPAGE — MIT\n\n"+license_path.read_text(encoding="utf-8")+"\n\n"+(ASSETS/"THIRD_PARTY_NOTICES.txt").read_text(encoding="utf-8")+"\n\nBUNDLED NOTO FONTS\n"+(ASSETS/"fonts"/"LICENSE.txt").read_text(encoding="utf-8")+"\n\n"+(ASSETS/"licenses"/"LGPL-3.0.txt").read_text(encoding="utf-8")+"\n\n"+(ASSETS/"licenses"/"GPL-3.0.txt").read_text(encoding="utf-8"));t.append("\n\nURDU LANGUAGE DATA\n"+(ASSETS/"language"/"NOTICE.md").read_text(encoding="utf-8")+"\n\n"+(ASSETS/"language"/"LGPL-2.1.txt").read_text(encoding="utf-8"));l.addWidget(t)
        b=QDialogButtonBox(QDialogButtonBox.StandardButton.Close);b.rejected.connect(d.reject);l.addWidget(b);d.exec()

def load_fonts(include_user_fonts=True):
    for file in (ASSETS/"fonts").glob("*.ttf"):QFontDatabase.addApplicationFont(str(file))
    if not include_user_fonts:return
    folder=Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation))/"fonts"
    if folder.exists():
        for file in folder.iterdir():
            if file.suffix.lower() in {".ttf",".otf"}:QFontDatabase.addApplicationFont(str(file))

def create_app(*, isolated=False):
    app=QApplication.instance() or QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setOrganizationName("NexaSecure Cloud and AI")
    app.setApplicationName(PRODUCT);app.setApplicationVersion(__version__)
    app.setWindowIcon(QIcon(str(ASSETS/"icon.png")))
    load_fonts(include_user_fonts=not isolated)
    return app

def main():
    if "--smoke-test" in sys.argv:
        # Never read, alter or prompt for real user settings/recovery snapshots
        # while building and smoke-testing an installed or unpackaged app.
        import tempfile
        app=create_app(isolated=True)
        with tempfile.TemporaryDirectory(prefix="nexapage-smoke-") as folder:
            settings=QSettings(str(Path(folder)/"settings.ini"),QSettings.Format.IniFormat)
            window=MainWindow(settings=settings,data_dir=Path(folder)/"data",restore_recovery=False)
            window.show();app.processEvents()
            try:
                ed=window.editor();ed.setPlainText("اردو زبان — NexaPage")
                path=Path(folder)/"test.nxp";save_document(path,ed.toHtml(),ed.page)
                html,page=open_document(path);assert "اردو" in html
                printer=window.printer(ed);printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
                out=Path(folder)/"test.pdf";printer.setOutputFileName(str(out));window.print_layout(ed,printer)
                assert out.exists() and out.stat().st_size>0
                assert QSslSocket.supportsSsl(),"Check for Updates needs secure connections"
            finally:
                for i in range(window.tabs.count()):window.tabs.widget(i).editor.document().setModified(False)
                window.close();app.processEvents()
        print("NexaPage isolated smoke test passed.",flush=True)
        return
    app=create_app()
    window=MainWindow()
    window.show()
    sys.exit(app.exec())
