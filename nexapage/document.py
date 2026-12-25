"""Versioned, bounded and atomically written .nxp document format."""
import json
import os
from pathlib import Path
import tempfile
import zipfile
from dataclasses import dataclass, asdict
from html.parser import HTMLParser
from html import escape
import re

MAX_HTML = 16 * 1024 * 1024
MAX_MANIFEST = 64 * 1024
MAX_ZIP = 20 * 1024 * 1024
PAPER_MM = {"A4": (210, 297), "Letter": (215.9, 279.4), "A5": (148, 210), "Legal": (215.9, 355.6), "A3": (297, 420), "B5": (176, 250)}
PAGE_SIZES = tuple(PAPER_MM)

@dataclass
class PageSettings:
    size: str = "A4"
    landscape: bool = False
    margin_mm: float = 22
    left_mm: float | None = None
    top_mm: float | None = None
    right_mm: float | None = None
    bottom_mm: float | None = None
    def margins_mm(self):
        return tuple(self.margin_mm if v is None else v for v in (self.left_mm,self.top_mm,self.right_mm,self.bottom_mm))
    def validate(self):
        if self.size not in PAGE_SIZES or not isinstance(self.landscape, bool):
            raise ValueError("Invalid paper settings.")
        if any(type(v) not in (float, int) or not 5 <= v <= 45 for v in (self.margin_mm,*self.margins_mm())):
            raise ValueError("Margin must be 5–45 mm.")
        return self

class SafeHTML(HTMLParser):
    """Keep common rich-text elements, block active content and external images."""
    tags = set("html head body meta p br span div h1 h2 h3 h4 h5 h6 b strong i em u s strike sub sup ul ol li table thead tbody tfoot tr td th hr blockquote pre a font img".split())
    void = {"br","hr","img","meta"}
    attrs = set("style class align dir width height border cellspacing cellpadding colspan rowspan color size face href src name content charset start type".split())
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts=[]
        self.skip=0
    def handle_starttag(self, tag, attrs):
        if tag in {"script","style","iframe","object","embed"}:
            self.skip += 1
            return
        if self.skip or tag not in self.tags: return
        pairs=[]
        if tag in {"p","li"}:
            attrs=list(attrs)
            i=next((i for i,(k,v) in enumerate(attrs) if k=="style"),None)
            if i is None: attrs.append(("style","white-space: pre-wrap;"))
            else: attrs[i]=("style",(attrs[i][1] or "")+"; white-space: pre-wrap;")
        for k,v in attrs:
            if k not in self.attrs or v is None: continue
            if k=="src" and not re.fullmatch(r"data:image/(png|jpeg);base64,[A-Za-z0-9+/=]+",v): continue
            if k=="href" and not (v.startswith("#") or v.startswith("https://") or v.startswith("http://") or v.startswith("mailto:")): continue
            if k=="style" and re.search(r"url\s*\(|@import|expression\s*\(",v,re.I): continue
            pairs.append(f' {k}="{escape(v,quote=True)}"')
        self.parts.append("<"+tag+"".join(pairs)+">")
    def handle_endtag(self, tag):
        if tag in {"script","style","iframe","object","embed"}:
            self.skip=max(0,self.skip-1)
        elif not self.skip and tag in self.tags and tag not in self.void:
            self.parts.append(f"</{tag}>")
    def handle_data(self, data):
        if not self.skip: self.parts.append(escape(data))

def sanitize_html(html: str) -> str:
    if len(html.encode("utf-8")) > MAX_HTML: raise ValueError("Document exceeds size limit.")
    parser=SafeHTML()
    parser.feed(html)
    parser.close()
    return "".join(parser.parts)

def atomic_write(path, data: bytes):
    path=Path(path)
    fd, temp=tempfile.mkstemp(prefix=".nexapage-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(temp,path)
    finally:
        if os.path.exists(temp): os.unlink(temp)

def save_document(path, html, page: PageSettings):
    import io
    html=sanitize_html(html)
    page.validate()
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED) as z:
        fields = {k:v for k,v in asdict(page).items() if v is not None}
        version = 1 if len(fields)==3 and page.size in ("A4","Letter","A5","Legal") else 2
        z.writestr("manifest.json",json.dumps({"format":"NexaPage","version":version,"page":fields},ensure_ascii=False))
        z.writestr("document.html",html.encode("utf-8"))
    atomic_write(path,buf.getvalue())

def open_document(path):
    path=Path(path)
    if path.stat().st_size>MAX_ZIP: raise ValueError("Document exceeds size limit.")
    suffix=path.suffix.lower()
    if suffix != ".nxp":
        data=path.read_bytes()
        if suffix in {".html",".htm"}: return sanitize_html(data.decode("utf-8-sig")),PageSettings()
        if suffix==".txt": return "<p>"+escape(data.decode("utf-8-sig")).replace("\n","<br>")+"</p>",PageSettings()
        raise ValueError("Unsupported document format.")
    with zipfile.ZipFile(path) as z:
        if set(z.namelist())!={"manifest.json","document.html"} or len(z.namelist())!=2:
            raise ValueError("Unexpected document contents.")
        for name,max_size in (("manifest.json",MAX_MANIFEST),("document.html",MAX_HTML)):
            if z.getinfo(name).file_size>max_size: raise ValueError("Document exceeds size limit.")
        manifest=json.loads(z.read("manifest.json"))
        if manifest.get("format")!="NexaPage" or manifest.get("version") not in (1,2):
            raise ValueError("Unsupported NexaPage format version.")
        page=PageSettings(**manifest["page"]).validate()
        return sanitize_html(z.read("document.html").decode("utf-8")),page
