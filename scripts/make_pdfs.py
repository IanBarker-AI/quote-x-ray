"""Turns the practice quotes into PDFs.

uv run --with reportlab python -m scripts.make_pdfs FOLDER
"""

import sys
from html import escape
from pathlib import Path

from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from scripts.make_samples import PRACTICE, QUOTES

BODY = ParagraphStyle("body", fontName="Helvetica", fontSize=10.5, leading=15)
HEAD = ParagraphStyle("head", BODY, fontName="Helvetica-Bold", spaceBefore=4)
TITLE = ParagraphStyle("title", HEAD, fontSize=20, leading=26)

for stem in PRACTICE:
    parts = []
    for i, line in enumerate((QUOTES / f"{stem}.txt").read_text().splitlines()):
        style = TITLE if i == 0 else HEAD if line.isupper() else BODY
        parts.append(Paragraph(escape(line), style) if line else Spacer(1, 9))
    out = Path(sys.argv[1]) / f"{stem[3:]}-quote.pdf"
    SimpleDocTemplate(str(out), pagesize=LETTER, title=stem, topMargin=54, bottomMargin=54).build(parts)
    print(out)
