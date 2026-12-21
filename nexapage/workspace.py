"""Print-scaled editing surface and rulers, independent of document formatting."""
from PySide6.QtCore import Qt, QRectF, QTimer
from PySide6.QtGui import QColor, QPainter, QPen, QFont
from PySide6.QtWidgets import (QFrame, QGraphicsScene, QGraphicsView, QHBoxLayout,
                              QSizePolicy, QVBoxLayout, QWidget)
from .document import PAPER_MM


class Ruler(QWidget):
    def __init__(self, canvas, vertical=False):
        super().__init__()
        self.canvas = canvas
        self.vertical = vertical
        if vertical:
            self.setFixedWidth(28)
        else:
            self.setFixedHeight(28)

    def paintEvent(self, event):
        c = self.canvas
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(c.colors["ruler"]))
        p.setFont(QFont("Arial", 8))
        origin = c.view.mapFromScene(0, 0)
        start = origin.y() if self.vertical else origin.x()
        step = c.mmpx * c.zoom
        length = c.paper.height() if self.vertical else c.paper.width()
        extent = length * c.zoom
        p.setPen(Qt.PenStyle.NoPen)
        left, top, right, bottom = c.editor.page.margins_mm()
        a, b = (top, bottom) if self.vertical else (left, right)
        p.fillRect(QRectF(0, start, self.width(), a*step) if self.vertical else QRectF(start, 0, a*step, self.height()), QColor(c.colors["margin"]))
        p.fillRect(QRectF(0, start+extent-b*step, self.width(), b*step) if self.vertical else QRectF(start+extent-b*step, 0, b*step, self.height()), QColor(c.colors["margin"]))
        p.setPen(QPen(QColor(c.colors["tick"])))
        max_mm = int(length/c.mmpx)
        for i in range(0, max_mm+1, 5):
            x = start + i*step
            tick = 10 if i%10==0 else 5
            if self.vertical:
                if -20 <= x <= self.height()+20:
                    p.drawLine(self.width()-tick, int(x), self.width(), int(x))
                    if i%10==0: p.drawText(3, int(x)+3, str(i//10))
            else:
                if -20 <= x <= self.width()+20:
                    p.drawLine(int(x), self.height()-tick, int(x), self.height())
                    if i%10==0: p.drawText(int(x)+3, 12, str(i//10))
        p.end()


class SheetView(QGraphicsView):
    def __init__(self, canvas, scene):
        super().__init__(scene)
        self.canvas = canvas
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.NoAnchor)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.canvas.fit:
            QTimer.singleShot(0, self.canvas.fit_width)
        self.canvas.update_rulers()

    def wheelEvent(self, event):
        if event.modifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.MetaModifier):
            self.canvas.request_zoom(self.canvas.zoom*100 + (10 if event.angleDelta().y()>0 else -10))
            event.accept()
        else:
            super().wheelEvent(event)


class PageCanvas(QWidget):
    """Continuous editing sheet; printed PDF output is paginated by Qt."""
    def __init__(self, editor, zoom_callback, theme="Dark"):
        super().__init__()
        self.editor = editor
        self.request_zoom = zoom_callback
        self.zoom = 1.0
        self.fit = True
        self.mmpx = editor.logicalDpiX()/25.4
        self.colors = {}
        self.scene = QGraphicsScene(self)
        self.view = SheetView(self, self.scene)
        self.paper = QFrame()
        self.paper.setObjectName("sheet")
        self.paper.setStyleSheet("QFrame#sheet { background:#fffefa; border:0; }")
        self.paper_layout = QVBoxLayout(self.paper)
        self.paper_layout.setSpacing(0)
        self.editor.setStyleSheet("QTextEdit#paper {background:#fffefa;color:#18232f;border:0;selection-background-color:#b9d9ff;selection-color:#152640;}")
        self.editor.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.editor.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.editor.document().setDocumentMargin(2)
        self.editor.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.paper_layout.addWidget(editor)
        self.shadows=[]
        for spread,alpha in ((10,10),(7,16),(4,23),(2,28)):
            shadow=self.scene.addRect(QRectF(),QPen(Qt.PenStyle.NoPen),QColor(0,0,0,alpha));shadow.setZValue(-spread);self.shadows.append((spread,shadow))
        self.proxy = self.scene.addWidget(self.paper)
        self.horizontal = Ruler(self)
        self.vertical = Ruler(self, True)
        self.corner = QWidget()
        self.corner.setFixedSize(28,28)
        top = QHBoxLayout(); top.setContentsMargins(0,0,0,0); top.setSpacing(0)
        top.addWidget(self.corner); top.addWidget(self.horizontal,1)
        bottom = QHBoxLayout(); bottom.setContentsMargins(0,0,0,0); bottom.setSpacing(0)
        bottom.addWidget(self.vertical); bottom.addWidget(self.view,1)
        l = QVBoxLayout(self); l.setContentsMargins(0,0,0,0); l.setSpacing(0)
        l.addLayout(top); l.addLayout(bottom,1)
        self.view.horizontalScrollBar().valueChanged.connect(self.update_rulers)
        self.view.verticalScrollBar().valueChanged.connect(self.update_rulers)
        self._reflow = QTimer(self); self._reflow.setSingleShot(True); self._reflow.timeout.connect(self.reflow)
        self.editor.document().documentLayout().documentSizeChanged.connect(lambda _: self._reflow.start(0))
        self.editor.cursorPositionChanged.connect(self.reveal_cursor)
        self.set_theme(theme)
        self.apply_page()

    def set_theme(self, theme):
        self.colors = ({"desk":"#202b3d","ruler":"#182437","margin":"#30445d","tick":"#c1cddd"}
                       if theme=="Dark" else {"desk":"#dbe2ed","ruler":"#e8edf5","margin":"#c4d2e5","tick":"#425571"})
        self.scene.setBackgroundBrush(QColor(self.colors["desk"]))
        self.corner.setStyleSheet("background:"+self.colors["ruler"])
        self.update_rulers()

    def apply_page(self):
        w,h = PAPER_MM[self.editor.page.size]
        if self.editor.page.landscape: w,h = h,w
        self.sheet_w, self.sheet_h = round(w*self.mmpx), round(h*self.mmpx)
        self.margins = tuple(round(v*self.mmpx) for v in self.editor.page.margins_mm())
        self.paper_layout.setContentsMargins(*self.margins)
        self.editor.setFixedWidth(max(100,self.sheet_w-self.margins[0]-self.margins[2]))
        self.reflow()
        if self.fit: self.fit_width()

    def reflow(self):
        l,t,r,b=self.margins
        height=max(self.sheet_h-t-b,round(self.editor.document().size().height())+12)
        if self.editor.height()!=height: self.editor.setFixedHeight(height)
        self.paper.setFixedSize(self.sheet_w,height+t+b)
        for spread,shadow in self.shadows:
            shadow.setRect(QRectF(-spread/2,3,self.sheet_w+spread,height+t+b+spread))
        self.scene.setSceneRect(QRectF(-22,-22,self.sheet_w+44,height+t+b+44))
        self.update_rulers()

    def set_zoom(self, percent, fit=False):
        self.fit=fit
        new_zoom=max(.25,min(2.5,percent/100))
        if abs(new_zoom-self.zoom)<.0001:return
        at_top=self.view.verticalScrollBar().value()<=self.view.verticalScrollBar().minimum()+1
        self.zoom=new_zoom
        self.view.resetTransform()
        self.view.scale(self.zoom,self.zoom)
        if at_top:self.scroll_to_top()
        self.update_rulers()

    def fit_width(self):
        if self.fit and self.view.viewport().width()>100:
            self.set_zoom(min(100, (self.view.viewport().width()-36)/(self.sheet_w+44)*100), True)

    def scroll_to_top(self):
        self.view.verticalScrollBar().setValue(self.view.verticalScrollBar().minimum())

    def reveal_cursor(self):
        if not self.editor.hasFocus():return
        rc=self.editor.cursorRect()
        p=self.editor.mapTo(self.paper,rc.topLeft())
        self.view.ensureVisible(QRectF(p.x(),p.y(),rc.width(),rc.height()),22,25)

    def update_rulers(self,*_):
        self.horizontal.update(); self.vertical.update()

    def set_rulers(self, visible):
        for w in (self.horizontal,self.vertical,self.corner):w.setVisible(visible)
