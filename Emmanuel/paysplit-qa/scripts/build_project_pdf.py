"""Build docs/PaySplit_QA_Project_Guide.pdf: the whole project, step by step, in one document."""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph, Preformatted, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

from pdf_content import SECTIONS, SUBTITLE, TITLE

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "PaySplit_QA_Project_Guide.pdf"

pdfmetrics.registerFont(TTFont("Body", "C:/Windows/Fonts/arial.ttf"))
pdfmetrics.registerFont(TTFont("Body-Bold", "C:/Windows/Fonts/arialbd.ttf"))
pdfmetrics.registerFont(TTFont("Body-Italic", "C:/Windows/Fonts/ariali.ttf"))
pdfmetrics.registerFont(TTFont("Mono", "C:/Windows/Fonts/consola.ttf"))
pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-Bold", italic="Body-Italic",
                              boldItalic="Body-Bold")

INK = colors.HexColor("#1F2328")
QUIET = colors.HexColor("#57606A")
ACCENT = colors.HexColor("#0B5CAD")
RULE = colors.HexColor("#D0D7DE")
TINT = colors.HexColor("#F3F6F9")

S = {
    "title": ParagraphStyle("title", fontName="Body-Bold", fontSize=24, leading=29, textColor=INK, spaceAfter=6),
    "subtitle": ParagraphStyle("subtitle", fontName="Body", fontSize=12, leading=16, textColor=QUIET, spaceAfter=18),
    "h1": ParagraphStyle("h1", fontName="Body-Bold", fontSize=16, leading=20, textColor=ACCENT,
                         spaceBefore=14, spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName="Body-Bold", fontSize=12, leading=16, textColor=INK,
                         spaceBefore=10, spaceAfter=4),
    "body": ParagraphStyle("body", fontName="Body", fontSize=10, leading=14.5, textColor=INK, spaceAfter=6,
                           alignment=TA_LEFT),
    "bullet": ParagraphStyle("bullet", fontName="Body", fontSize=10, leading=14, textColor=INK,
                             leftIndent=14, bulletIndent=4, spaceAfter=3),
    "cell": ParagraphStyle("cell", fontName="Body", fontSize=8.8, leading=11.5, textColor=INK),
    "cellh": ParagraphStyle("cellh", fontName="Body-Bold", fontSize=8.8, leading=11.5, textColor=INK),
    "callout": ParagraphStyle("callout", fontName="Body", fontSize=10, leading=14.5, textColor=INK,
                              backColor=TINT, borderColor=ACCENT, borderWidth=0, borderPadding=8,
                              leftIndent=8, rightIndent=8, spaceBefore=6, spaceAfter=12),
    "code": ParagraphStyle("code", fontName="Mono", fontSize=8.5, leading=11, textColor=INK,
                           backColor=TINT, borderPadding=6, leftIndent=6, rightIndent=6, spaceAfter=10),
}


def table(rows, widths):
    data = [[Paragraph(str(c), S["cellh"] if i == 0 else S["cell"]) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TINT),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, ACCENT),
        ("LINEBELOW", (0, 1), (-1, -1), 0.4, RULE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def render(block):
    kind = block[0]
    if kind == "h2":
        return [Paragraph(block[1], S["h2"])]
    if kind == "p":
        return [Paragraph(block[1], S["body"])]
    if kind == "callout":
        return [Paragraph(block[1], S["callout"])]
    if kind == "bullets":
        return [Paragraph(b, S["bullet"], bulletText="\u2022") for b in block[1]]
    if kind == "steps":
        return [Paragraph(b, S["bullet"], bulletText=f"{i}.") for i, b in enumerate(block[1], start=1)]
    if kind == "table":
        return [table(block[1], block[2]), Spacer(1, 8)]
    if kind == "code":
        return [Preformatted(block[1], S["code"])]
    if kind == "break":
        return [PageBreak()]
    raise ValueError(kind)


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Body", 8)
    canvas.setFillColor(QUIET)
    canvas.drawString(18 * mm, 10 * mm, "PaySplit QA project guide")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
    canvas.setStrokeColor(RULE)
    canvas.line(18 * mm, 13 * mm, A4[0] - 18 * mm, 13 * mm)
    canvas.restoreState()


def build():
    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=18 * mm, bottomMargin=20 * mm, title=TITLE,
                            author="PaySplit QA", subject=SUBTITLE)
    story = [Paragraph(TITLE, S["title"]), Paragraph(SUBTITLE, S["subtitle"])]
    for heading, blocks in SECTIONS:
        flow = [Paragraph(heading, S["h1"])]
        body = [f for b in blocks for f in render(b)]
        story.append(KeepTogether(flow + body[:1]))
        story.extend(body[1:])
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print(OUT)


if __name__ == "__main__":
    build()
