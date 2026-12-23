"""Draw a layout as a PDF, optionally replacing pages with a degraded scan."""

from __future__ import annotations

import random
from io import BytesIO
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, ImageFilter
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen.canvas import Canvas

from benchmarks.synthetic.layout import (
    CELL_PADDING,
    FONTS,
    FigureUnit,
    Layout,
    Line,
    LineUnit,
    Placed,
    RowUnit,
    font_for,
)
from benchmarks.synthetic.model import RASTER_KINDS, Document, Figure, Run, Table, Theme
from benchmarks.synthetic.pictures import draw_chart, picture

LINK_COLOR = "#0b57a4"
SCAN_DPI = 150


def _draw_line(
    canvas: Canvas, theme: Theme, line: Line, x: float, baseline: float, width: float, color: str, align: str = "l"
) -> None:
    """Draw one line word by word, keeping a real space character after each word."""
    space = pdfmetrics.stringWidth(" ", font_for(Run(""), theme, line.bold), line.size)
    widths = [
        sum(pdfmetrics.stringWidth(r.text, font_for(r, theme, line.bold), line.size) for r in word)
        for word in line.words
    ]
    hyphen = pdfmetrics.stringWidth("-", font_for(Run(""), theme, line.bold), line.size) if line.hyphenated else 0.0
    slack = width - sum(widths) - hyphen - space * (len(widths) - 1)
    if align == "r":
        x += slack
    gap = space + slack / (len(widths) - 1) if line.justify and len(widths) > 1 else space
    for index, (word, word_width) in enumerate(zip(line.words, widths, strict=True)):
        last = index == len(widths) - 1
        cursor = x
        for position, run in enumerate(word):
            text = run.text
            if position == len(word) - 1:
                text += ("-" if line.hyphenated else "") if last else " "
            font = font_for(run, theme, line.bold)
            canvas.setFont(font, line.size)
            canvas.setFillColor(HexColor(LINK_COLOR if run.href else color))
            canvas.drawString(cursor, baseline, text)
            run_width = pdfmetrics.stringWidth(run.text, font, line.size)
            if run.href:
                canvas.linkURL(run.href, (cursor, baseline - 2, cursor + run_width, baseline + line.size), relative=0)
            cursor += run_width
        x += word_width + gap


def _draw_row(canvas: Canvas, theme: Theme, table: Table, unit: RowUnit, x: float, top: float, width: float) -> None:
    header = unit.row < 0
    bottom = top - unit.height
    if (header and table.style in ("grid", "zebra")) or (table.style == "zebra" and unit.row % 2 == 1):
        canvas.setFillColor(HexColor("#dfe7e3" if header else "#f3f5f4"))
        canvas.rect(x, bottom, width, unit.height, stroke=0, fill=1)
    canvas.setStrokeColor(HexColor("#6b6b6b"))
    canvas.setLineWidth(0.5)
    if table.style == "booktabs":
        if header:
            canvas.line(x, top, x + width, top)
        if header or (unit.row == len(table.rows) - 1 and unit.last_part):
            canvas.line(x, bottom, x + width, bottom)
    cursor = x
    size = theme.size * 0.9
    for cell, share, align in zip(unit.cells, table.widths, table.align, strict=True):
        cell_width = width * share / sum(table.widths)
        if table.style == "grid":
            canvas.rect(cursor, bottom, cell_width, unit.height, stroke=1, fill=0)
        for number, line in enumerate(cell):
            baseline = top - CELL_PADDING - size * 0.95 - number * size * 1.22
            _draw_line(
                canvas, theme, line, cursor + CELL_PADDING, baseline, cell_width - 2 * CELL_PADDING, "#1a1a1a", align
            )
        cursor += cell_width


def _draw_unit(
    canvas: Canvas, document: Document, layout: Layout, item: Placed, images: dict[int, Image.Image]
) -> list[str]:
    theme = document.theme
    unit, block = item.unit, layout.blocks[item.unit.block]
    top = theme.page[1] - item.y
    if isinstance(unit, LineUnit):
        if unit.role == "callout":
            canvas.setFillColor(HexColor("#eef4f1"))
            canvas.rect(item.x, top - unit.height - 2, item.width, unit.height + 4, stroke=0, fill=1)
            canvas.setFillColor(HexColor(theme.accent))
            canvas.rect(item.x, top - unit.height - 2, 2.5, unit.height + 4, stroke=0, fill=1)
        baseline = top - unit.line.size
        if unit.marker:
            canvas.setFont(FONTS[theme.font][0], unit.line.size)
            canvas.setFillColor(HexColor(unit.color))
            canvas.drawString(item.x + 2, baseline, unit.marker + " ")
        _draw_line(canvas, theme, unit.line, item.x + unit.indent, baseline, item.width - unit.indent, unit.color)
    elif isinstance(unit, RowUnit) and isinstance(block, Table):
        _draw_row(canvas, theme, block, unit, item.x, top, item.width)
    elif isinstance(unit, FigureUnit) and isinstance(block, Figure):
        if block.kind not in RASTER_KINDS:
            return draw_chart(canvas, block, item.x, top - unit.height, item.width, unit.height, theme.accent)
        source = images[unit.block]
        slice_ = source.crop((0, round(unit.top * source.height), source.width, round(unit.bottom * source.height)))
        canvas.drawImage(_jpeg(slice_, 88), item.x, top - unit.height, item.width, unit.height)
    return []


def _jpeg(image: Image.Image, quality: int) -> ImageReader:
    buffer = BytesIO()
    image.save(buffer, "JPEG", quality=quality)
    buffer.seek(0)
    return ImageReader(buffer)


def scanned_page_numbers(document: Document, pages: int) -> list[int]:
    """Return the pages that have no text layer."""
    if document.scanned_pages == "none":
        return []
    return list(range(1, pages + 1)) if document.scanned_pages == "all" else document.scanned_pages


def _scan(page: Image.Image, angle: float, seed: int) -> Image.Image:
    """Make a clean rendering look like a slightly skewed office scan."""
    grey = page.convert("L").rotate(angle, Image.Resampling.BICUBIC, fillcolor=255)
    noise = Image.frombytes("L", grey.size, random.Random(seed).randbytes(grey.width * grey.height))
    return Image.blend(grey, noise.filter(ImageFilter.GaussianBlur(0.7)), 0.1).filter(ImageFilter.GaussianBlur(0.4))


def _write(
    document: Document, layout: Layout, images: dict[int, Image.Image], scans: dict[int, Image.Image]
) -> tuple[bytes, dict[int, list[str]]]:
    theme = document.theme
    buffer = BytesIO()
    canvas = Canvas(buffer, pagesize=theme.page, invariant=1)
    canvas.setTitle(document.name)
    canvas.setCreator("pdfmder synthetic benchmark")
    extra: dict[int, list[str]] = {}
    for page in range(1, layout.pages + 1):
        if page in scans:
            canvas.drawImage(_jpeg(scans[page], 62), 0, 0, *theme.page)
            canvas.showPage()
            continue
        printed: list[str] = []
        canvas.setFillColor(HexColor("#666666"))
        canvas.setFont(FONTS[theme.font][0], 7)
        if document.running_header:
            canvas.drawString(theme.margin, theme.page[1] - theme.margin * 0.55, document.running_header)
            printed.append(document.running_header)
        footer = f"{document.running_footer} | {page}" if document.running_footer else str(page)
        canvas.drawRightString(theme.page[0] - theme.margin, theme.margin * 0.5, footer)
        printed.append(footer)
        for item in layout.placed:
            if item.page == page:
                printed += _draw_unit(canvas, document, layout, item, images)
        extra[page] = printed
        canvas.showPage()
    canvas.save()
    return buffer.getvalue(), extra


def render(document: Document, layout: Layout, folder: Path) -> tuple[dict[int, str], dict[int, list[str]]]:
    """Write `document.pdf` and one PNG per figure.

    Returns:
        The image path of each figure block, and the text per page that is printed but is not
        part of the ground truth (running header, footer and chart labels).
    """
    images = {
        i: picture(block)
        for i, block in enumerate(layout.blocks)
        if isinstance(block, Figure) and block.kind in RASTER_KINDS
    }
    data, extra = _write(document, layout, images, {})
    clean = pdfium.PdfDocument(data)
    paths: dict[int, str] = {}
    for item in layout.placed:
        if isinstance(item.unit, FigureUnit) and item.unit.block not in paths:
            index = item.unit.block
            paths[index] = f"images/figure-{len(paths) + 1}.png"
            source = images.get(index)
            if source is None:
                scale = 2
                box = (item.x, item.y, item.x + item.width, item.y + item.unit.height)
                source = clean[item.page - 1].render(scale=scale).to_pil().crop(tuple(round(v * scale) for v in box))
            (folder / "images").mkdir(exist_ok=True)
            source.convert("P", palette=Image.Palette.ADAPTIVE, colors=48).save(folder / paths[index], optimize=True)
    scans = {
        page: _scan(
            clean[page - 1].render(scale=SCAN_DPI / 72).to_pil(),
            document.scan_angle * (-1) ** page,
            document.seed + page,
        )
        for page in scanned_page_numbers(document, layout.pages)
    }
    if scans:
        data, _ = _write(document, layout, images, scans)
    (folder / "document.pdf").write_bytes(data)
    return paths, extra
