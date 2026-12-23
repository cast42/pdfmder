"""Flow layout that remembers which block, row and word landed on which page."""

from __future__ import annotations

import re
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from functools import lru_cache
from importlib.resources import files

import pyphen
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from benchmarks.synthetic.model import (
    Block,
    Document,
    Figure,
    Heading,
    ListBlock,
    Paragraph,
    Run,
    Section,
    Spacer,
    Table,
    Theme,
    Word,
    parse_inline,
)

FONTS = {
    "times": ("Times-Roman", "Times-Bold", "Times-Italic"),
    "helvetica": ("Helvetica", "Helvetica-Bold", "Helvetica-Oblique"),
    "vera": ("Vera", "VeraBd", "VeraIt"),
}
CELL_PADDING = 3.5
CALLOUT_INDENT = 8.0
MIN_FIGURE_SLICE = 60.0


@lru_cache(maxsize=1)
def register_fonts() -> None:
    """Register the embeddable fonts that ship with ReportLab."""
    folder = files("reportlab") / "fonts"
    for name in FONTS["vera"]:
        pdfmetrics.registerFont(TTFont(name, str(folder / f"{name}.ttf")))


@lru_cache(maxsize=1)
def _hyphenator() -> pyphen.Pyphen:
    return pyphen.Pyphen(lang="nl_NL", left=3, right=3)


def font_for(run: Run, theme: Theme, bold: bool = False) -> str:
    """Return the font name for a run."""
    regular, strong, italic = FONTS[theme.font]
    if run.bold or bold:
        return strong
    return italic if run.italic else regular


@dataclass
class Line:
    """One printed line of words."""

    words: list[Word]
    size: float
    bold: bool = False
    justify: bool = False
    hyphenated: bool = False
    """The last word is broken and continues on the next line; its hyphen is not in the source."""


@dataclass
class Unit:
    """Smallest thing the layout can place."""

    block: int
    height: float
    before: float = 0.0
    keep_next: bool = False


@dataclass
class LineUnit(Unit):
    """A line of a heading, paragraph, list item or caption."""

    line: Line = field(default_factory=lambda: Line([], 0))
    role: str = "body"
    indent: float = 0.0
    marker: str = ""
    item: int = 0
    color: str = "#1a1a1a"


@dataclass
class RowUnit(Unit):
    """A table row, or part of one when a break falls inside the row."""

    row: int = -1
    cells: list[list[Line]] = field(default_factory=list)
    repeated: bool = False
    part: int = 0
    last_part: bool = True

    def split(self, available: float) -> tuple[RowUnit, RowUnit] | None:
        """Cut the row so the first part fits in the available height."""
        leading = self.cells[0][0].size * 1.22
        fitting = int((available - 2 * CELL_PADDING) / leading)
        total = max(len(cell) for cell in self.cells)
        if fitting < 1 or total - fitting < 1:
            return None
        height = fitting * leading + 2 * CELL_PADDING
        rest = (total - fitting) * leading + 2 * CELL_PADDING
        first = replace(self, cells=[c[:fitting] for c in self.cells], height=height, last_part=False, keep_next=False)
        second = replace(self, cells=[c[fitting:] for c in self.cells], height=rest, part=self.part + 1, before=0.0)
        return first, second


@dataclass
class FigureUnit(Unit):
    """A figure or a horizontal slice of one, given as fractions of its height."""

    top: float = 0.0
    bottom: float = 1.0
    part: int = 0


@dataclass
class Placed:
    """A unit at its final position. `y` is measured from the top of the page."""

    unit: Unit
    page: int
    section: int
    column: int
    x: float
    y: float
    width: float


@dataclass
class Layout:
    """The result: every block in the document and every placed unit in reading order."""

    blocks: list[Block]
    placed: list[Placed]
    pages: int
    section_columns: list[int]


def _word_width(word: Word, size: float, theme: Theme, bold: bool) -> float:
    return sum(pdfmetrics.stringWidth(run.text, font_for(run, theme, bold), size) for run in word)


def _hyphenate(word: Word, room: float, size: float, theme: Theme, bold: bool) -> tuple[Word, Word] | None:
    """Break a plain lowercase word so that its first part plus a hyphen fits."""
    if len(word) != 1 or word[0].href:
        return None
    run = word[0]
    match = re.fullmatch(r"([^\W\d_]{7,})([.,;:)]?)", run.text)
    if not match:
        return None
    for position in sorted(_hyphenator().positions(match[1]), reverse=True):
        head = replace(run, text=run.text[:position])
        if _word_width((replace(head, text=head.text + "-"),), size, theme, bold) <= room:
            return (head,), (replace(run, text=run.text[position:]),)
    return None


def wrap(
    words: list[Word], width: float, size: float, theme: Theme, *, bold: bool = False, body: bool = False
) -> list[Line]:
    """Break words into lines."""
    space = pdfmetrics.stringWidth(" ", font_for(Run(""), theme, bold), size)
    lines: list[Line] = []
    current: list[Word] = []
    used = 0.0
    queue = deque(words)
    while queue:
        word = queue.popleft()
        word_width = _word_width(word, size, theme, bold)
        gap = space if current else 0.0
        if used + gap + word_width <= width or not current:
            if word_width > width + 0.01:
                raise ValueError(f"Word does not fit in {width:.0f} pt: {word}")
            current.append(word)
            used += gap + word_width
            continue
        broken = _hyphenate(word, width - used - gap, size, theme, bold) if body and theme.hyphenate else None
        if broken:
            current.append(broken[0])
            queue.appendleft(broken[1])
        else:
            queue.appendleft(word)
        lines.append(Line(current, size, bold, body and theme.justify, broken is not None))
        current, used = [], 0.0
    lines.append(Line(current, size, bold))
    return lines


class _Builder:
    """Turns blocks into units for one column width."""

    def __init__(self, document: Document, width: float, body_height: float) -> None:
        self.theme = document.theme
        self.width = width
        self.body_height = body_height

    def text(
        self,
        block: int,
        words: list[Word],
        *,
        size: float,
        before: float,
        role: str,
        bold: bool = False,
        indent: float = 0.0,
        marker: str = "",
        item: int = 0,
        color: str = "#1a1a1a",
        keep: bool = False,
    ) -> list[Unit]:
        right = CALLOUT_INDENT if role == "callout" else 0.0
        lines = wrap(words, self.width - indent - right, size, self.theme, bold=bold, body=role == "body")
        return [
            LineUnit(
                block=block, height=size * 1.3, before=before if i == 0 else 0.0, keep_next=keep, line=line, role=role,
                indent=indent, marker=marker if i == 0 else "", item=item, color=color,
            )
            for i, line in enumerate(lines)
        ]  # fmt: skip

    def build(self, index: int, block: Block) -> list[Unit]:
        """Return the units of one block."""
        size = self.theme.size
        match block:
            case Spacer():
                return [Unit(index, block.fraction * self.body_height)]
            case Heading():
                scale = {1: 2.3, 2: 1.45, 3: 1.15}[block.level]
                return self.text(
                    index, parse_inline(block.text), size=size * scale, before=size * (0 if block.level == 1 else 1.1),
                    role="heading", bold=True, color=self.theme.accent, keep=True,
                )  # fmt: skip
            case Paragraph():
                scale = {"body": 1.0, "lead": 1.2, "note": 0.85, "callout": 1.0}[block.style]
                units = self.text(
                    index, parse_inline(block.text), size=size * scale, before=size * 0.7, role=block.style,
                    indent=CALLOUT_INDENT if block.style == "callout" else 0.0, keep=block.style == "callout",
                )  # fmt: skip
                units[-1].keep_next = False
                return units
            case ListBlock():
                units = []
                for number, item in enumerate(block.items):
                    marker = f"{number + 1}." if block.ordered else "\u2022"
                    units += self.text(
                        index, parse_inline(item), size=size, before=size * (0.7 if number == 0 else 0.25), role="body",
                        indent=size * 1.4, marker=marker, item=number,
                    )  # fmt: skip
                return units
            case Table():
                units = self.caption(index, block.caption, keep=True)
                header = self.row(index, block, block.header, -1)
                header.keep_next = True
                return [*units, header, *(self.row(index, block, row, i) for i, row in enumerate(block.rows))]
            case Figure():
                figure = FigureUnit(index, self.width * block.aspect, before=size, keep_next=not block.detach_caption)
                return [figure, *self.caption(index, block.caption, keep=False)]

    def caption(self, index: int, text: str, *, keep: bool) -> list[Unit]:
        """Return the lines of a table or figure caption."""
        size = self.theme.size
        units = self.text(
            index, parse_inline(text), size=size * 0.9, before=size * (1.0 if keep else 0.4), role="caption"
        )
        for unit in units:
            unit.keep_next = True
        units[-1].keep_next = keep
        return units

    def row(self, index: int, table: Table, cells: list[str], number: int) -> RowUnit:
        """Return one table row."""
        size = self.theme.size * 0.9
        total = sum(table.widths)
        lines = [
            wrap(parse_inline(cell), self.width * w / total - 2 * CELL_PADDING, size, self.theme, bold=number < 0)
            for cell, w in zip(cells, table.widths, strict=True)
        ]
        height = max(len(cell) for cell in lines) * size * 1.22 + 2 * CELL_PADDING
        return RowUnit(index, height, before=3.0 if number < 0 else 0.0, row=number, cells=lines)

    def resume(self, index: int, table: Table) -> list[Unit]:
        """Return what is printed above a table that continues in a new column or page."""
        units: list[Unit] = []
        if table.continued_label:
            label = " ".join(table.caption.split()[:2]).replace("**", "").rstrip(".")
            units += self.caption(index, f"*{label} (vervolg)*", keep=True)
            for unit in units:
                assert isinstance(unit, LineUnit)
                unit.role = "continued"
        if table.repeat_header:
            header = self.row(index, table, table.header, -1)
            header.repeated = header.keep_next = True
            units.append(header)
        return units


Position = tuple[Unit, int, float]


def _fill(
    units: list[Unit], columns: int, height: float, resume: Callable[[Unit], list[Unit]], blocks: list[Block]
) -> tuple[list[Position], list[Unit], float]:
    """Fill columns from left to right. Return positions, what is left over, and the height used."""
    queue = deque(units)
    placed: list[Position] = []
    used = 0.0
    for column in range(columns):
        y = 0.0
        while queue:
            unit = queue[0]
            if y == 0 and isinstance(unit, RowUnit) and (unit.row > 0 or unit.part > 0) and (extra := resume(unit)):
                queue.extendleft(reversed(extra))
                unit = queue[0]
            need = 0.0
            for i, follower in enumerate(queue):
                need += follower.height + (follower.before if y or i else 0.0)
                if not follower.keep_next:
                    break
            top = y + (unit.before if y else 0.0)
            if y + need > height + 0.01:
                block = blocks[unit.block]
                parts: tuple[Unit, Unit] | None = None
                if isinstance(unit, RowUnit) and isinstance(block, Table) and block.split_rows and unit.row >= 0:
                    parts = unit.split(height - top)
                elif isinstance(unit, FigureUnit) and isinstance(block, Figure) and block.splittable:
                    room = height - top
                    if room >= MIN_FIGURE_SLICE and unit.height - room >= MIN_FIGURE_SLICE:
                        cut = unit.top + (unit.bottom - unit.top) * room / unit.height
                        parts = (
                            replace(unit, height=room, bottom=cut, keep_next=False),
                            replace(unit, height=unit.height - room, top=cut, part=unit.part + 1, before=0.0),
                        )
                if parts:
                    placed.append((parts[0], column, top))
                    queue[0] = parts[1]
                    y = height
                break
            placed.append((unit, column, top))
            queue.popleft()
            y = top + unit.height
        used = max(used, y)
        if not queue:
            break
    return placed, list(queue), used


def _balance(
    units: list[Unit], columns: int, limit: float, resume: Callable[[Unit], list[Unit]], blocks: list[Block]
) -> tuple[list[Position], float]:
    """Find the smallest height at which everything fits, so the columns end level."""
    low, high = 0.0, limit
    while high - low > 1.0:
        middle = (low + high) / 2
        if _fill(units, columns, middle, resume, blocks)[1]:
            low = middle
        else:
            high = middle
    placed, _, used = _fill(units, columns, high, resume, blocks)
    return placed, used


def lay_out(document: Document) -> Layout:
    """Place every block of a document on pages."""
    register_fonts()
    theme = document.theme
    page_width, page_height = theme.page
    body_width = page_width - 2 * theme.margin
    body_height = page_height - 2 * theme.margin
    blocks: list[Block] = []
    placed: list[Placed] = []
    page, y = 1, 0.0

    def units_for(items: list[Block], builder: _Builder) -> list[Unit]:
        units: list[Unit] = []
        for block in items:
            blocks.append(block)
            units += builder.build(len(blocks) - 1, block)
        return units

    for number, section in enumerate(document.sections):
        column_width = (body_width - (section.columns - 1) * theme.gutter) / section.columns
        builder = _Builder(document, column_width, body_height)
        full = _Builder(document, body_width, body_height)

        def resume(unit: Unit, builder: _Builder = builder) -> list[Unit]:
            block = blocks[unit.block]
            assert isinstance(block, Table)
            return builder.resume(unit.block, block)

        def commit(positions: list[Position], width: float, top: float, section: int = number) -> None:
            for unit, column, offset in positions:
                x = theme.margin + column * (width + theme.gutter)
                placed.append(Placed(unit, page, section, column, x, theme.margin + top + offset, width))

        if section.page_break and y:
            page, y = page + 1, 0.0
        elif y:
            y += theme.size
        units = units_for(section.blocks, builder)
        floats = units_for(section.next_page_float, full)
        while units:
            positions, rest, _ = _fill(units, section.columns, body_height - y, resume, blocks)
            if not rest:
                positions, used = _balance(units, section.columns, body_height - y, resume, blocks)
                commit(positions, column_width, y)
                y += used
                break
            if not positions and y == 0:
                raise ValueError(f"{document.name}: a block does not fit on an empty page")
            commit(positions, column_width, y)
            units = rest
            page, y = page + 1, 0.0
            if floats:
                positions, rest, used = _fill(floats, 1, body_height, resume, blocks)
                if rest:
                    raise ValueError(f"{document.name}: a float does not fit on one page")
                commit(positions, body_width, 0.0)
                floats, y = [], used + theme.size * 1.5
        if floats:
            raise ValueError(f"{document.name}: section {number} has a float but only one page")
    return Layout(blocks, placed, page, [s.columns for s in document.sections])


__all__ = ["Layout", "Placed", "Section", "lay_out"]
