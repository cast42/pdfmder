"""Derive Markdown and labels from the layout, never from the finished PDF."""

from __future__ import annotations

from itertools import groupby
from typing import Any

from benchmarks.synthetic.layout import FigureUnit, Layout, Line, LineUnit, Placed, RowUnit
from benchmarks.synthetic.model import (
    RASTER_KINDS,
    Block,
    Document,
    Figure,
    Heading,
    ListBlock,
    Paragraph,
    Spacer,
    Table,
    Word,
    words_to_markdown,
)

KINDS = {Heading: "heading", Paragraph: "paragraph", ListBlock: "list", Table: "table", Figure: "figure"}


def join_lines(lines: list[Line]) -> str:
    """Join printed lines and undo the hyphenation between them.

    A hyphen on the very last line stays, because the rest of the word is on another page.
    """
    words: list[Word] = []
    glue = False
    for line in lines:
        incoming = list(line.words)
        if glue and incoming:
            words[-1] = (*words[-1], *incoming.pop(0))
        words += incoming
        glue = line.hyphenated
    return words_to_markdown(words) + ("-" if glue else "")


def _cells(cells: list[str]) -> str:
    return "| " + " | ".join(cell.replace("|", "\\|") for cell in cells) + " |"


def _table(table: Table, units: list[Any], *, whole: bool) -> str:
    captions = [u.line for u in units if isinstance(u, LineUnit) and u.role == "caption"]
    continued = [u.line for u in units if isinstance(u, LineUnit) and u.role == "continued"]
    rows: list[str] = []
    header_done = False
    pending: dict[int, list[list[Line]]] = {}
    for unit in units:
        if not isinstance(unit, RowUnit):
            continue
        if unit.row < 0:
            if not header_done:
                rows += [
                    _cells([join_lines(c) for c in unit.cells]),
                    _cells(["---:" if a == "r" else "---" for a in table.align]),
                ]
            header_done = True
            continue
        if unit.row not in pending:
            pending[unit.row] = [[] for _ in unit.cells]
            rows.append("")
        for cell, lines in zip(pending[unit.row], unit.cells, strict=True):
            cell += lines
        rows[-1] = _cells([join_lines(cell) for cell in pending[unit.row]])
    parts = []
    if captions:
        parts.append(join_lines(captions))
    elif continued and not whole and isinstance(units[0], LineUnit):
        label = [unit.line for _, unit in zip(continued, units, strict=False) if isinstance(unit, LineUnit)]
        parts.append(join_lines(label))
    if rows:
        parts.append("\n".join(rows))
    return "\n\n".join(parts)


def block_markdown(block: Block, units: list[Any], image: str | None, *, whole: bool) -> str:
    """Return the Markdown for the given units of one block."""
    match block:
        case Heading():
            return "#" * block.level + " " + join_lines([u.line for u in units])
        case Paragraph():
            text = join_lines([u.line for u in units])
            return f"> {text}" if block.style == "callout" else text
        case ListBlock():
            items = []
            for _, group in groupby(units, key=lambda unit: unit.item):
                lines = list(group)
                marker = "- " if lines[0].marker == "\u2022" else f"{lines[0].marker} " if lines[0].marker else ""
                items.append(marker + join_lines([u.line for u in lines]))
                if not marker:
                    items.append("")
            return "\n".join(items).strip()
        case Table():
            return _table(block, units, whole=whole)
        case Figure():
            pieces = [u for u in units if isinstance(u, FigureUnit)]
            caption = [u.line for u in units if isinstance(u, LineUnit)]
            alt = block.alt
            if not whole and pieces and (pieces[0].top > 0 or pieces[-1].bottom < 1):
                alt += f" (deel {pieces[0].part + 1})"
            parts = [f"![{alt}]({image})"] if pieces else []
            return "\n\n".join([*parts, *([join_lines(caption)] if caption else [])])
        case Spacer():
            return ""


def _assemble(layout: Layout, placed: list[Placed], paths: dict[int, str], prefix: str, *, whole: bool) -> str:
    units: dict[int, list[Any]] = {}
    for item in placed:
        units.setdefault(item.unit.block, []).append(item.unit)
    parts = [
        block_markdown(layout.blocks[i], found, prefix + paths[i] if i in paths else None, whole=whole)
        for i, found in units.items()
    ]
    return "\n\n".join(part for part in parts if part) + "\n"


def document_markdown(layout: Layout, paths: dict[int, str]) -> str:
    """Return the whole document, with everything that crosses a page joined again."""
    return _assemble(layout, layout.placed, paths, "", whole=True)


def page_markdown(layout: Layout, page: int, paths: dict[int, str]) -> str:
    """Return what is printed on one page, and nothing else."""
    return _assemble(layout, [p for p in layout.placed if p.page == page], paths, "../", whole=False)


def _repeated_in_page(placed: list[Placed]) -> list[str]:
    """Return table headers and "(vervolg)" labels that a page prints again for a later column."""
    seen: set[tuple[int, str]] = set()
    repeated: list[str] = []
    for unit in (item.unit for item in placed):
        if isinstance(unit, RowUnit) and unit.row < 0:
            key, text = (unit.block, "header"), " ".join(join_lines(cell) for cell in unit.cells)
        elif isinstance(unit, LineUnit) and unit.role in ("caption", "continued"):
            key, text = (unit.block, "label"), join_lines([unit.line])
            if unit.role == "caption":
                seen.add(key)
                continue
        else:
            continue
        if key in seen:
            repeated.append(text.replace("*", ""))
        seen.add(key)
    return repeated


def page_labels(document: Document, layout: Layout, page: int, scanned: bool, extra: list[str]) -> dict[str, Any]:
    """Describe what one page contains and what crosses its edges."""
    pages_of: dict[int, set[int]] = {}
    row_split: set[tuple[int, int]] = set()
    for item in layout.placed:
        pages_of.setdefault(item.unit.block, set()).add(item.page)
        if isinstance(item.unit, RowUnit) and not item.unit.last_part:
            row_split.add((item.page, item.unit.block))
    here = [p for p in layout.placed if p.page == page and not isinstance(layout.blocks[p.unit.block], Spacer)]
    elements = []
    for (index, column), group in groupby(here, key=lambda p: (p.unit.block, p.column)):
        items = list(group)
        block = layout.blocks[index]
        element: dict[str, Any] = {
            "block": index,
            "type": KINDS[type(block)],
            "column": column + 1,
            "columns_in_section": 1 if items[0].width > document.theme.page[0] - 2 * document.theme.margin - 1 else layout.section_columns[items[0].section],
        }  # fmt: skip
        if not scanned:
            left, width = items[0].x, items[0].width
            box = (left, min(p.y for p in items), left + width, max(p.y + p.unit.height for p in items))
            element["bbox"] = [round(v, 1) for v in box]
        if isinstance(block, Figure):
            element["kind"] = "raster" if block.kind in RASTER_KINDS else "vector"
            element["picture_on_page"] = any(isinstance(p.unit, FigureUnit) for p in items)
            if block.data:
                element["chart_data"] = [[name, value] for name, value in block.data]
        if isinstance(block, Table):
            rows = [p.unit.row for p in items if isinstance(p.unit, RowUnit) and p.unit.row >= 0]
            element["rows"] = [min(rows) + 1, max(rows) + 1] if rows else []
            element["total_rows"] = len(block.rows)
            element["header_on_page"] = any(
                isinstance(p.unit, RowUnit) and p.unit.row < 0 for p in here if p.unit.block == index
            )
        elements.append(element)

    def crossing(other: int) -> list[dict[str, Any]]:
        found = [i for i in dict.fromkeys(p.unit.block for p in here) if other in pages_of[i]]
        cut = min(page, other)
        return [{"block": i, "type": KINDS[type(layout.blocks[i])], "inside_row": (cut, i) in row_split} for i in found]

    figures = [e for e in elements if e["type"] == "figure" and e["picture_on_page"]]
    return {
        "page": page,
        "max_columns": max((e["columns_in_section"] for e in elements), default=0),
        "is_scan": scanned,
        "has_table": any(e["type"] == "table" for e in elements),
        "has_raster_figure": any(e["kind"] == "raster" for e in figures),
        "has_vector_figure": any(e["kind"] == "vector" for e in figures),
        "continues_from_previous": crossing(page - 1),
        "continues_on_next": crossing(page + 1),
        "text_not_in_markdown": extra + _repeated_in_page(here),
        "elements": elements,
    }
