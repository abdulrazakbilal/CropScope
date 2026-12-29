"""One-click PDF report (landscape A4): summary page, one page per field image, method and limits."""
import io
import unicodedata
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (BaseDocTemplate, Frame, Image as RLImage, KeepTogether, PageBreak, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)

from . import config as C
from . import shaped
from .i18n import leaf_texts, norm, summary as summary_text, tr
from .vari import legend_png

INK, GREEN, MUTED = colors.HexColor("#10241a"), colors.HexColor("#1f7a4d"), colors.HexColor("#5f7467")
PAGE = landscape(A4)
W = PAGE[0] - 3 * cm

_ss = getSampleStyleSheet()
BODY = ParagraphStyle("b", parent=_ss["BodyText"], fontSize=9.5, leading=13, textColor=INK)
SMALL = ParagraphStyle("s", parent=BODY, fontSize=8, leading=10.5, textColor=MUTED)
H1 = ParagraphStyle("h1", parent=BODY, fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=INK, spaceAfter=4)
H2 = ParagraphStyle("h2", parent=BODY, fontName="Helvetica-Bold", fontSize=11.5, leading=15, textColor=GREEN,
                    spaceBefore=8, spaceAfter=3, keepWithNext=1)
H2C = ParagraphStyle("h2c", parent=H2, keepWithNext=0)
KPI_N = ParagraphStyle("kn", parent=BODY, fontName="Helvetica-Bold", fontSize=22, leading=26, textColor=INK, alignment=1)
KPI_L = ParagraphStyle("kl", parent=SMALL, alignment=1)


def _safe(s):
    out = []
    for ch in str(s).replace("\u2011", "-").replace("\u2212", "-"):
        for cand in (ch, unicodedata.normalize("NFKC", ch)):
            try:
                cand.encode("cp1252"); out.append(cand); break
            except UnicodeEncodeError:
                pass
        else:
            out.append("?")
    return "".join(out)


def make_p(lang):
    """Text maker: ReportLab Paragraph for English, shaped vector text for Telugu and Hindi. '\n' = new line."""
    if lang == "en":
        return lambda s, st=BODY: Paragraph(escape(_safe(s)).replace("\n", "<br/>"), st)
    return lambda s, st=BODY: shaped.ShapedPara(str(s), st, lang)


def _grid(header=True):
    s = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b8c7bd")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
         ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        s.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e3f1e8")))
    return TableStyle(s)


def _kpi(P, value, label, tint):
    t = Table([[P(value, KPI_N)], [P(label, KPI_L)]], colWidths=[W / 4 - 0.4 * cm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), tint), ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#b8c7bd")),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return t


def make_chrome(lang):
    def chrome(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(INK)
        canvas.rect(0, PAGE[1] - 1.1 * cm, PAGE[0], 1.1 * cm, stroke=0, fill=1)
        canvas.setFillColor(colors.HexColor("#5ce6a8"))
        canvas.setFont("Helvetica-Bold", 10)
        canvas.drawString(1.5 * cm, PAGE[1] - 0.72 * cm, "CropScope")
        title, page = tr("rp.header", lang), tr("rp.page", lang, n=doc.page)
        if lang == "en":
            canvas.setFillColor(colors.white)
            canvas.setFont("Helvetica", 9)
            canvas.drawString(3.9 * cm, PAGE[1] - 0.72 * cm, title)
            canvas.setFillColor(MUTED)
            canvas.setFont("Helvetica", 8)
            canvas.drawRightString(PAGE[0] - 1.5 * cm, 0.8 * cm, page)
        else:
            shaped.draw_text(canvas, 3.9 * cm, PAGE[1] - 0.76 * cm, title, 9.5, colors.white, lang)
            shaped.draw_text(canvas, PAGE[0] - 1.5 * cm, 0.8 * cm, page, 8.5, MUTED, lang, align="right")
        canvas.restoreState()
    return chrome


def _img(png, width, **kw):
    """Pictures go into the PDF as JPEG (about 10x smaller than PNG), so the report stays easy to email."""
    from PIL import Image
    im = Image.open(io.BytesIO(png)).convert("RGB")
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)
    buf.seek(0)
    return RLImage(buf, width=width, height=width * im.height / im.width, **kw)


def _bullets(items):
    return "\n".join("- " + t for t in items)


BOLD_S = ParagraphStyle("bs", parent=SMALL, fontName="Helvetica-Bold", textColor=INK)
BOLD_B = ParagraphStyle("bb", parent=BODY, fontName="Helvetica-Bold")


def _leaf_section(a, lang, P):
    out = [P(tr("rp.leaf.title", lang), H1)]
    rows = [[P(tr("rp.col.photo", lang)), P(tr("rp.col.result", lang)), P(tr("rp.col.todo", lang))]]
    for l in a.leaves:
        i = l.info
        tx = leaf_texts(i, lang)
        g = tx["advice"]
        res = [P(tx["diagnosis"], BOLD_B),
               P(tr("rp.leaf.res", lang, status=tr("badge." + i["status"], lang), n=i["confidence"]), SMALL)]
        if i["damage_pct"] is not None and i["status"] in ("diseased", "uncertain"):
            res.append(P(tr("rp.leaf.damage", lang, n=i["damage_pct"], sev=tx["severity"]), SMALL))
        res.append(P(tr("leaf.also", lang) + " " + ", ".join(f"{n} {t['pct']}%" for n, t in zip(tx["top3"][1:], i["top3"][1:])), SMALL))
        if g:
            todo = [P(f"{g['name']} - {g['kind']}", BOLD_S), P(g["description"], SMALL),
                    P(tr("leaf.treat", lang), BOLD_S), P(_bullets(g["treatment"]), SMALL),
                    P(tr("leaf.prev", lang), BOLD_S), P(_bullets(g["prevention"]), SMALL)]
        elif i["status"] == "healthy":
            todo = [P(tr("rp.noaction", lang), SMALL)]
        else:
            todo = [P(tr("rp.retake", lang), SMALL)]
        rows.append([_img(l.thumb, 3.4 * cm), res, todo])
    out.append(Table(rows, colWidths=[3.8 * cm, 8 * cm, W - 11.8 * cm], repeatRows=1,
                     style=TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b8c7bd")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                       ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e3f1e8"))])))
    return out


def build_pdf(a, lang="en"):
    lang = norm(lang)
    if lang != "en" and not shaped.available():
        lang = "en"                      # fonts missing: still give the person a report
    P = make_p(lang)
    buf = io.BytesIO()
    doc = BaseDocTemplate(buf, pagesize=PAGE, leftMargin=1.5 * cm, rightMargin=1.5 * cm, topMargin=1.9 * cm,
                          bottomMargin=1.5 * cm, title="CropScope report")
    doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(1.5 * cm, 1.5 * cm, W, PAGE[1] - 3.4 * cm, id="f")],
                                       onPage=make_chrome(lang))])
    when = f"{a.created:%d %B %Y, %H:%M}" if lang == "en" else f"{a.created:%d-%m-%Y, %H:%M}"
    meta = when + (f"   |   {tr('rp.meta.field', lang, name=a.field_name)}" if a.field_name else "") \
        + f"   |   {tr('rp.meta.imgs', lang, n=len(a.images))}"
    story = [P(tr("rp.summary", lang), H1), P(meta, SMALL), Spacer(1, 10)]

    if a.leaves:
        sick = [leaf_texts(l.info, lang)["diagnosis"] for l in a.leaves if l.info["status"] == "diseased"]
        text = tr("rp.leafchecked", lang, n=len(a.leaves)) + " " + (
            tr("rp.leafsick", lang, k=len(sick), names=", ".join(sorted(set(sick)))) if sick else tr("rp.leafnone", lang))
        story += [P(text, BODY), Spacer(1, 8)]
    for i, r in enumerate(a.images, 1):
        h = r.health
        grade = tr("grade." + h["grade"], lang) if h["grade"] else "n/a"
        gtint = colors.HexColor("#fdebdc") if r.gaps["gap_pct_of_field"] >= 5 else colors.HexColor("#eef6f0")
        htint = {"Good": "#e3f5e8", "Fair": "#fdf4d8", "Poor": "#fbe0dc"}.get(h["grade"], "#eef6f0")
        row = Table([[_kpi(P, f"{r.gaps['gap_pct_of_field']}%", tr("rp.kpi.bare", lang), gtint),
                      _kpi(P, str(r.gaps["n_patches"]), tr("rp.kpi.patches", lang), gtint),
                      _kpi(P, "-" if h["score"] is None else f"{h['score']:.0f}", tr("rp.kpi.score", lang, grade=grade),
                           colors.HexColor(htint)),
                      _kpi(P, "-" if h["mean_vari"] is None else f"{h['mean_vari']:.2f}", tr("rp.kpi.vari", lang),
                           colors.HexColor("#eef6f0"))]], colWidths=[W / 4] * 4)
        story += [KeepTogether([P(tr("rp.image", lang, i=i, name=r.name), H2), row, Spacer(1, 4), P(summary_text(r, lang))]), Spacer(1, 8)]

    if a.images:
        story += [PageBreak()]
    for i, r in enumerate(a.images, 1):
        h, g = r.health, r.gaps
        story += [P(tr("rp.image", lang, i=i, name=r.name), H1),
                  Table([[_img(r.pngs["gaps"], W / 2 - 3.2 * cm), _img(r.pngs["health"], W / 2 - 3.2 * cm)],
                         [P(tr("rp.cap.gaps", lang), SMALL), P(tr("rp.cap.health", lang), SMALL)]],
                        colWidths=[W / 2, W / 2], style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")])),
                  _img(legend_png(), 6 * cm, hAlign="LEFT"), P(tr("rp.scale", lang), SMALL), Spacer(1, 6)]
        gt = [[P(tr("th.no", lang)), P(tr("th.where", lang)), P(tr("th.pct_field", lang)), P(tr("th.priority", lang))]]
        gt += [[P(p["no"]), P(tr("loc." + p["location"], lang)), P(p["area_pct"]), P(tr("prio." + p["priority"], lang))]
               for p in g["patches"][:12]]
        if len(g["patches"]) > 12:
            gt.append([P(""), P(tr("rp.more.patches", lang, n=len(g["patches"]) - 12)), P(""), P(tr("prio.Low", lang))])
        if len(gt) == 1:
            gt.append([P("-"), P(tr("rp.nopatch", lang)), P("-"), P("-")])
        ht = [[P(tr("rp.col.class", lang)), P(tr("rp.col.share", lang)), P(tr("rp.col.rule", lang))],
              [P(tr("cls.healthy", lang)), P(f"{h['pct']['healthy']}%"), P(tr("rp.rule.healthy", lang, h=C.HEALTHY_MIN))],
              [P(tr("cls.stressed", lang)), P(f"{h['pct']['stressed']}%"), P(tr("rp.rule.stressed", lang, s=C.STRESSED_MIN, h=C.HEALTHY_MIN))],
              [P(tr("cls.dying", lang)), P(f"{h['pct']['dying']}%"), P(tr("rp.rule.dying", lang, s=C.STRESSED_MIN))]]
        zt = [[P(tr("th.no", lang)), P(tr("th.zone", lang)), P(tr("th.where", lang)), P(tr("th.pct_crop", lang))]] + [
            [P(z["no"]), P(tr("cls." + z["class"], lang)), P(tr("loc." + z["location"], lang)), P(z["area_pct"])] for z in h["zones"][:8]]
        if len(h["zones"]) > 8:
            zt.append([P(""), P(""), P(tr("rp.more.zones", lang, n=len(h["zones"]) - 8)), P("")])
        left = Table(gt, colWidths=[1.2 * cm, 4.5 * cm, 2.6 * cm, 2.6 * cm], style=_grid(), hAlign="LEFT")
        right = [P(tr("rp.classes", lang), H2C), Table(ht, colWidths=[2.6 * cm, 4.2 * cm, 4.4 * cm], style=_grid(), hAlign="LEFT")]
        if len(zt) > 1:
            right += [P(tr("rp.zones", lang), H2C),
                      Table(zt, colWidths=[1.2 * cm, 2.6 * cm, 3.6 * cm, 3.2 * cm], style=_grid(), hAlign="LEFT")]
        story += [Table([[[P(tr("tbl.gaps", lang), H2C), left], right]], colWidths=[W / 2, W / 2],
                        style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))]
        story += [PageBreak()]

    if a.leaves:
        story += _leaf_section(a, lang, P) + [PageBreak()]
    story += [P(tr("rp.method.title", lang), H1)]
    for k in ("rp.m1", "rp.m2", "rp.m3", "rp.m4"):
        story += [P(tr(k, lang, h=C.HEALTHY_MIN, s=C.STRESSED_MIN)), Spacer(1, 4)]
    doc.build(story)
    return buf.getvalue()
