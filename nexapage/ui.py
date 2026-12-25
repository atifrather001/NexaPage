"""Small original interface graphics for the desktop workspace."""
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPainterPath, QFont
from PySide6.QtWidgets import QWidget
from .document import PAPER_MM
from .themes import get_theme

def icon(name, colour="#b9d7ff"):
    # Draw monochrome device-independent ribbon symbols; the product's own
    # supplied logo remains the application icon.
    pix=QPixmap(44,44);pix.fill(Qt.GlobalColor.transparent);pix.setDevicePixelRatio(2)
    p=QPainter(pix);p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor(colour),1.45,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin))
    def line(a,b,c,d):p.drawLine(QPointF(a,b),QPointF(c,d))
    def rect(x,y,w,h):p.drawRoundedRect(QRectF(x,y,w,h),1.7,1.7)
    def path(points):
        q=QPainterPath(QPointF(*points[0]))
        for pt in points[1:]:q.lineTo(QPointF(*pt))
        p.drawPath(q)
    if name=="New":
        path([(5,3),(13,3),(17,7),(17,19),(5,19),(5,3)]);path([(13,3),(13,7),(17,7)]);line(8,12,14,12);line(11,9,11,15)
    elif name=="Templates":
        rect(3,3,7,7);rect(12,3,7,7);rect(3,12,7,7);rect(12,12,7,7)
    elif name=="Open":
        path([(3,7),(8,7),(10,9),(19,9),(17,18),(3,18),(3,7)]);path([(3,7),(3,4),(9,4),(11,6),(18,6),(18,9)])
    elif name=="Save":
        path([(4,3),(15,3),(18,6),(18,19),(4,19),(4,3)]);rect(7,3,7,5);rect(7,12,8,6)
    elif name in ("Print","Print preview"):
        rect(4,7,14,9);rect(7,2,8,6);rect(7,13,8,7)
        line(7,16,15,16);line(7,18,13,18)
        if name=="Print":line(14,10,15,10)
        else:
            p.drawEllipse(QRectF(13,11,6,6));line(18,16,21,20)
    elif name=="PDF":
        path([(5,3),(13,3),(17,7),(17,19),(5,19),(5,3)]);path([(13,3),(13,7),(17,7)])
        line(8,12,14,12);line(8,15,14,15)
    elif name=="Image…":
        rect(3,4,16,14);p.drawEllipse(QRectF(6,7,3,3));path([(4,15),(9,11),(13,15),(16,10),(19,14)])
    elif name=="Table…":
        rect(3,4,16,14);line(3,9,19,9);line(3,14,19,14);line(8,4,8,18);line(14,4,14,18)
    elif name in ("Right","Left","Center","Justify"):
        for i,w in enumerate([16,10,16,12]):
            x=3 if name in ("Left","Justify") else (19-w if name=="Right" else (22-w)/2);line(x,5+i*4,19 if name=="Justify" else x+w,5+i*4)
    elif name=="Format Painter":
        rect(4,3,12,5);path([(16,5),(19,5),(19,11),(11,11),(11,14)]);rect(9,14,4,6)
    elif name=="Check spelling":
        path([(4,13),(9,18),(19,6)]);line(5,6,10,6);line(7,4,7,8)
    elif name=="Convert selection":
        path([(3,8),(18,8),(15,5)]);path([(18,14),(3,14),(6,17)])
    else:
        p.end();return QIcon()
    p.end();return QIcon(pix)

def colour_icon(colour, highlight=False, foreground="#b9d7ff", swatch_only=False):
    """A high-DPI swatch with an explicit crossed-out reset state."""
    pix=QPixmap(44,44);pix.setDevicePixelRatio(2);pix.fill(Qt.GlobalColor.transparent)
    p=QPainter(pix);p.setRenderHint(QPainter.RenderHint.Antialiasing)
    ink=QColor(foreground)
    swatch=QRectF(3,3,16,16) if swatch_only else QRectF(2,16,18,4)
    if not swatch_only:
        p.setPen(ink)
        if highlight:
            p.setBrush(ink);p.drawPolygon([QPointF(5,11),QPointF(12,3),QPointF(18,8),QPointF(11,15),QPointF(5,15)])
            p.setPen(QPen(ink,1.5));p.drawLine(QPointF(3,14),QPointF(5,14))
        else:
            p.setFont(QFont("Arial",13,QFont.Weight.Bold))
            p.drawText(QRectF(1,-1,20,17),Qt.AlignmentFlag.AlignCenter,"A")
    p.setPen(QPen(ink,0.8));p.setBrush(QColor(colour) if colour is not None else Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(swatch,1.5,1.5)
    if colour is None:
        p.setPen(QPen(ink,1.3));p.drawLine(swatch.bottomLeft(),swatch.topRight())
    p.end();return QIcon(pix)

class PaperPreview(QWidget):
    """Show the actual paper orientation and proportional writable margins."""
    def __init__(self,parent=None):
        super().__init__(parent);self.setFixedHeight(82);self.page=None;self.theme=get_theme("Dark")
        self.setToolTip("Preview of the paper size and printable area")
    def update_page(self,page,theme):
        self.page=page;self.theme=theme;self.update()
    def paintEvent(self,event):
        if not self.page:return
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(self.theme.desk));p.drawRoundedRect(QRectF(self.rect()).adjusted(0,0,-1,-1),7,7)
        w,h=PAPER_MM[self.page.size]
        if self.page.landscape:w,h=h,w
        scale=min(64/h,100/w);pw,ph=w*scale,h*scale
        x=18+(100-pw)/2;y=(self.height()-ph)/2
        p.setBrush(QColor("#fffefa"));p.drawRoundedRect(QRectF(x,y,pw,ph),1.8,1.8)
        l,t,r,b=[v*scale for v in self.page.margins_mm()]
        p.setPen(QPen(QColor(self.theme.accent),1,Qt.PenStyle.DashLine))
        p.setBrush(QColor("#e2ebfa"));p.drawRect(QRectF(x+l,y+t,pw-l-r,ph-t-b))
        p.setPen(QColor(self.theme.text));p.setFont(QFont("Arial",10,QFont.Weight.DemiBold))
        p.drawText(QRectF(126,14,self.width()-130,25),Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter,self.page.size)
        p.setFont(QFont("Arial",9));p.setPen(QColor(self.theme.muted))
        p.drawText(QRectF(126,38,self.width()-130,29),Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter,"Landscape" if self.page.landscape else "Portrait")
        p.end()


def theme_thumbnail(theme):
    """Miniature of the actual workspace palette, not a generic colour swatch."""
    pix=QPixmap(332,200);pix.setDevicePixelRatio(2);pix.fill(Qt.GlobalColor.transparent)
    p=QPainter(pix);p.setRenderHint(QPainter.RenderHint.Antialiasing)
    def box(x,y,w,h,colour,r=0):
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(colour))
        p.drawRoundedRect(QRectF(x,y,w,h),r,r)
    box(0,0,166,100,theme.border,7)
    box(1,1,164,98,theme.bg,6)
    box(2,2,162,20,theme.panel,5)
    box(8,7,9,9,theme.accent,2);box(21,9,35,4,theme.text,2)
    box(124,7,34,10,theme.primary,3)
    box(2,23,162,15,theme.panel)
    for i in range(6):box(7+20*i,27,16,7,theme.raised,2)
    box(2,39,30,58,theme.panel);box(134,39,30,58,theme.panel)
    box(35,39,96,58,theme.desk)
    box(36,40,94,5,theme.ruler)
    for i in range(4):
        box(7,45+i*10,19,3,theme.muted,1)
        box(140,45+i*10,18,3,theme.border,1)
    box(56,49,54,45,"#101318",1)
    box(54,47,54,45,"#fffefa",1)
    box(77,54,25,3,"#24334a",1);box(63,61,39,2,"#607080",1)
    box(63,66,39,2,"#607080",1);box(75,71,27,2,"#607080",1)
    p.end();return QIcon(pix)
