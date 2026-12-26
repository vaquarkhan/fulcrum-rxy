"""Render the deck PDF into contact sheets (3x3 pages each) for visual review.

Usage: python tools/deck_sheets.py [pdf] [outdir]
"""
import os
import sys

import fitz  # PyMuPDF

pdf = sys.argv[1] if len(sys.argv) > 1 else "deck/Fulcrum-RVx-ShopCore-Proof.pdf"
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.environ["TEMP"], "deck-sheets")
os.makedirs(out, exist_ok=True)
doc = fitz.open(pdf)
W, H, cols = 640, 360, 3
for start in range(0, doc.page_count, 9):
    pages = list(range(start, min(start + 9, doc.page_count)))
    rows = (len(pages) + cols - 1) // cols
    sheet = fitz.open()
    sp = sheet.new_page(width=W * cols, height=H * rows)
    for i, n in enumerate(pages):
        r = fitz.Rect((i % cols) * W, (i // cols) * H, (i % cols + 1) * W, (i // cols + 1) * H)
        sp.show_pdf_page(r, doc, n)
        sp.draw_rect(r, color=(0.6, 0.6, 0.6), width=1)
    path = os.path.join(out, f"sheet-{start // 9 + 1}.png")
    sp.get_pixmap(dpi=72).save(path)
    print("wrote", path)
