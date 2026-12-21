"""Small original interface graphics for the desktop workspace."""
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPainterPath, QFont
from PySide6.QtWidgets import QWidget
from .document import PAPER_MM

def icon(name, dark=True):
    # Draw monochrome device-independent ribbon symbols; the product's own
    # supplied logo remains the application icon.
    pix=QPixmap(44,44);pix.fill(Qt.GlobalColor.transparent);pix.setDevicePixelRatio(2)
    p=QPainter(pix);p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor("#b9d7ff" if dark else "#426a9d"),1.45,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin))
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
    elif name=="Check spelling":
        path([(4,13),(9,18),(19,6)]);line(5,6,10,6);line(7,4,7,8)
    elif name=="Convert selection":
        path([(3,8),(18,8),(15,5)]);path([(18,14),(3,14),(6,17)])
    else:
        p.end();return QIcon()
    p.end();return QIcon(pix)

class PaperPreview(QWidget):
    """Show the actual paper orientation and proportional writable margins."""
    def __init__(self,parent=None):
        super().__init__(parent);self.setFixedHeight(82);self.page=None;self.dark=True
        self.setToolTip("Preview of the paper size and printable area")
    def update_page(self,page,dark):
        self.page=page;self.dark=dark;self.update()
    def paintEvent(self,event):
        if not self.page:return
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor("#111b2c" if self.dark else "#e3eaf5"));p.drawRoundedRect(QRectF(self.rect()).adjusted(0,0,-1,-1),7,7)
        w,h=PAPER_MM[self.page.size]
        if self.page.landscape:w,h=h,w
        scale=min(64/h,100/w);pw,ph=w*scale,h*scale
        x=18+(100-pw)/2;y=(self.height()-ph)/2
        p.setBrush(QColor("#fffefa"));p.drawRoundedRect(QRectF(x,y,pw,ph),1.8,1.8)
        l,t,r,b=[v*scale for v in self.page.margins_mm()]
        p.setPen(QPen(QColor("#6694d2"),1,Qt.PenStyle.DashLine))
        p.setBrush(QColor("#e2ebfa"));p.drawRect(QRectF(x+l,y+t,pw-l-r,ph-t-b))
        p.setPen(QColor("#d9e7fc" if self.dark else "#1d385c"));p.setFont(QFont("Arial",10,QFont.Weight.DemiBold))
        p.drawText(QRectF(126,14,self.width()-130,25),Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter,self.page.size)
        p.setFont(QFont("Arial",9));p.setPen(QColor("#9fb1ca" if self.dark else "#506680"))
        p.drawText(QRectF(126,38,self.width()-130,29),Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter,"Landscape" if self.page.landscape else "Portrait")
        p.end()
