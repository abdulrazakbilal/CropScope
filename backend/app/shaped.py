"""Telugu and Hindi text for the PDF.

ReportLab cannot join the letters of Indian scripts (vowel signs, conjuncts), so the text is shaped with HarfBuzz and every
glyph is drawn as a vector outline. Latin letters, digits and punctuation use Noto Sans. Nothing here is needed for English."""
from functools import lru_cache

import uharfbuzz as hb
from fontTools.pens.basePen import BasePen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from reportlab.platypus import Flowable

from . import config as C

FONTS = C.BASE / "assets" / "fonts"
INDIC = {"te": ("NotoSansTelugu", "Telu", "te", (0x0C00, 0x0C7F)),
         "hi": ("NotoSansDevanagari", "Deva", "hi", (0x0900, 0x097F))}
JOINERS = "\u200c\u200d"


class _CanvasPen(BasePen):
    """Draws glyph outlines into a ReportLab canvas path."""

    def __init__(self, glyph_set, path):
        super().__init__(glyph_set)
        self.path = path

    def _moveTo(self, pt):
        self.path.moveTo(*pt)

    def _lineTo(self, pt):
        self.path.lineTo(*pt)

    def _curveToOne(self, a, b, c):
        self.path.curveTo(*a, *b, *c)

    def _closePath(self):
        self.path.close()


class _Face:
    def __init__(self, path):
        self.hb_font = hb.Font(hb.Face(path.read_bytes()))
        tt = TTFont(path)
        self.upem = tt["head"].unitsPerEm
        self.glyphs = tt.getGlyphSet()
        self.order = tt.getGlyphOrder()
        cmap = tt.getBestCmap()
        self.space = tt["hmtx"][cmap[32]][0] if 32 in cmap else self.upem // 4


@lru_cache(maxsize=None)
def _face(name, bold):
    return _Face(FONTS / f"{name}-{'Bold' if bold else 'Regular'}.ttf")


def available():
    return all((FONTS / f"{n}-{w}.ttf").exists() for n in ("NotoSans", "NotoSansTelugu", "NotoSansDevanagari") for w in ("Regular", "Bold"))


class Shaper:
    def __init__(self, lang, bold=False):
        self.name, self.script, self.language, self.rng = INDIC[lang]
        self.bold = bold
        self.latin = _face("NotoSans", bold)
        self.indic = _face(self.name, bold)

    def _runs(self, text):
        out, cur, kind = [], "", None
        for ch in text:
            k = self.rng[0] <= ord(ch) <= self.rng[1] or ch in JOINERS
            if kind is not None and k != kind:
                out.append((kind, cur)); cur = ""
            kind = k; cur += ch
        if cur:
            out.append((kind, cur))
        return out

    def shape(self, word):
        """[(face, [(glyph id, x advance, x offset, y offset)], width in font units)] for one word."""
        res = []
        for is_indic, s in self._runs(word):
            face = self.indic if is_indic else self.latin
            buf = hb.Buffer()
            buf.add_str(s)
            if is_indic:
                buf.script, buf.language, buf.direction = self.script, self.language, "ltr"
            else:
                buf.guess_segment_properties()
            hb.shape(face.hb_font, buf)
            g = [(i.codepoint, p.x_advance, p.x_offset, p.y_offset) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]
            res.append((face, g, sum(a for _, a, _, _ in g)))
        return res


def _word_w(runs):
    return sum(w / f.upem for f, _, w in runs)          # in ems


def _layout(text, shaper, size, width):
    lines = []
    for para in str(text).split("\n"):
        words = [shaper.shape(w) for w in para.split(" ") if w]
        sp = shaper.latin.space / shaper.latin.upem
        line, w = [], 0.0
        for runs in words:
            ww = _word_w(runs) * size
            add = ww + (sp * size if line else 0)
            if line and w + add > width:
                lines.append(line); line, w = [], 0.0; add = ww
            line.append(runs); w += add
        lines.append(line)
    return lines


def _line_width(line, size, space):
    return sum(_word_w(r) for r in line) * size + max(len(line) - 1, 0) * space


def _draw_line(canvas, line, x, y, size, space_em):
    """One path per line: all glyph outlines, filled once."""
    path = canvas.beginPath()
    pen_x = 0.0
    scale = size
    for wi, runs in enumerate(line):
        if wi:
            pen_x += space_em
        for face, glyphs, _ in runs:
            k = 1.0 / face.upem
            for gid, adv, xo, yo in glyphs:
                g = face.glyphs[face.order[gid]]
                tp = TransformPen(_CanvasPen(face.glyphs, path), (k, 0, 0, k, pen_x + xo * k, yo * k))
                g.draw(tp)
                pen_x += adv * k
    canvas.saveState()
    canvas.translate(x, y)
    canvas.scale(scale, scale)
    canvas.drawPath(path, stroke=0, fill=1)
    canvas.restoreState()


def draw_text(canvas, x, y, text, size, color, lang, bold=False, align="left"):
    sh = Shaper(lang, bold)
    line = _layout(text, sh, size, 10 ** 6)[0]
    sp = sh.latin.space / sh.latin.upem
    w = _line_width(line, size, sp * size)
    if align == "right":
        x -= w
    canvas.setFillColor(color)
    _draw_line(canvas, line, x, y, size, sp)
    return w


class ShapedPara(Flowable):
    """Drop-in replacement for Paragraph (plain text, '\\n' = new line) for Telugu and Hindi."""

    def __init__(self, text, style, lang, _lines=None):
        super().__init__()
        self.text, self.style, self.lang = text, style, lang
        self.size = style.fontSize
        self.lead = max(style.leading, style.fontSize * 1.65)
        self.shaper = Shaper(lang, "Bold" in style.fontName)
        self.space = self.shaper.latin.space / self.shaper.latin.upem
        self._lines = _lines
        self.height = 0

    def wrap(self, aw, ah):
        self.aw = aw
        if self._lines is None:
            self._lines = _layout(self.text, self.shaper, self.size, aw)
        self.height = len(self._lines) * self.lead
        return aw, self.height

    def getSpaceBefore(self):
        return getattr(self.style, "spaceBefore", 0)

    def getSpaceAfter(self):
        return getattr(self.style, "spaceAfter", 0)

    def split(self, aw, ah):
        if self._lines is None:
            self._lines = _layout(self.text, self.shaper, self.size, aw)
        n = int(ah // self.lead)
        if n >= len(self._lines) or n <= 0:
            return []
        return [ShapedPara(self.text, self.style, self.lang, self._lines[:n]),
                ShapedPara(self.text, self.style, self.lang, self._lines[n:])]

    def draw(self):
        c = self.canv
        c.setFillColor(self.style.textColor)
        for i, line in enumerate(self._lines):
            x = 0
            if self.style.alignment == 1:
                x = (self.aw - _line_width(line, self.size, self.space * self.size)) / 2
            _draw_line(c, line, x, self.height - (i + 1) * self.lead + self.lead * 0.28, self.size, self.space)
