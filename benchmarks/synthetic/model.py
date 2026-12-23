"""Document model: the single source for both the PDF and its ground truth."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal

FigureKind = Literal["bar", "line", "landscape", "micrograph", "map", "infographic"]
TableStyle = Literal["grid", "booktabs", "zebra", "borderless"]

RASTER_KINDS = {"landscape", "micrograph", "map", "infographic"}


@dataclass(frozen=True)
class Run:
    """A piece of a word that has one inline style."""

    text: str
    bold: bool = False
    italic: bool = False
    href: str | None = None

    @property
    def style(self) -> tuple[bool, bool, str | None]:
        """Return the inline style without the text."""
        return (self.bold, self.italic, self.href)


Word = tuple[Run, ...]

_INLINE = re.compile(r"\*\*(?P<bold>[^*]+)\*\*|\*(?P<italic>[^*]+)\*|\[(?P<label>[^\]]+)\]\((?P<href>[^)]+)\)")


def parse_inline(source: str) -> list[Word]:
    """Split a string with `**bold**`, `*italic*` and `[links](url)` into styled words."""
    runs: list[Run] = []
    position = 0
    for match in _INLINE.finditer(source):
        runs.append(Run(source[position : match.start()]))
        if match["bold"]:
            runs.append(Run(match["bold"], bold=True))
        elif match["italic"]:
            runs.append(Run(match["italic"], italic=True))
        else:
            runs.append(Run(match["label"], href=match["href"]))
        position = match.end()
    runs.append(Run(source[position:]))

    words: list[Word] = []
    current: list[Run] = []
    for run in runs:
        for piece in re.split(r"(\s+)", run.text):
            if piece.isspace():
                if current:
                    words.append(tuple(current))
                current = []
            elif piece:
                current.append(Run(piece, *run.style))
    if current:
        words.append(tuple(current))
    return words


def words_to_markdown(words: list[Word]) -> str:
    """Render styled words as inline Markdown."""
    merged: list[Run] = []
    for index, word in enumerate(words):
        for position, run in enumerate(word):
            space = " " if index and position == 0 else ""
            if merged and merged[-1].style == run.style:
                merged[-1] = Run(merged[-1].text + space + run.text, *run.style)
            else:
                if space:
                    merged.append(Run(space))
                merged.append(run)
    parts = []
    for run in merged:
        text = run.text
        if run.href:
            text = f"[{text}]({run.href})"
        elif run.bold:
            text = f"**{text}**"
        elif run.italic:
            text = f"*{text}*"
        parts.append(text)
    return "".join(parts)


@dataclass
class Heading:
    """A section heading; level 1 is the document title."""

    text: str
    level: int = 2


@dataclass
class Paragraph:
    """Running text. `style` only changes the look, except that a callout becomes a blockquote."""

    text: str
    style: Literal["body", "lead", "note", "callout"] = "body"


@dataclass
class ListBlock:
    """A bulleted or numbered list."""

    items: list[str]
    ordered: bool = False


@dataclass
class Table:
    """A table that may flow over columns and pages.

    Attributes:
        repeat_header: Print the header again wherever the table continues.
        continued_label: Print "(vervolg)" above each continuation.
        split_rows: Allow a page break inside a row.
        align: One character per column, `l` or `r`.
    """

    caption: str
    header: list[str]
    rows: list[list[str]]
    widths: list[float]
    align: str
    style: TableStyle = "grid"
    repeat_header: bool = True
    continued_label: bool = False
    split_rows: bool = False


@dataclass
class Figure:
    """A vector chart or an embedded picture.

    Attributes:
        aspect: Height divided by width.
        splittable: Allow the picture itself to be cut by a page break.
        detach_caption: Allow the caption to land on the page after the picture.
        data: Values behind a chart.
    """

    caption: str
    alt: str
    kind: FigureKind
    aspect: float = 0.6
    splittable: bool = False
    detach_caption: bool = False
    data: list[tuple[str, float]] = field(default_factory=list)
    unit: str = ""
    seed: int = 0


@dataclass
class Spacer:
    """Blank space as a fraction of the page body, used to place a break exactly."""

    fraction: float


Block = Heading | Paragraph | ListBlock | Table | Figure | Spacer


@dataclass
class Section:
    """Blocks that share one column layout. Sections stack from top to bottom.

    Attributes:
        next_page_float: Full-width blocks printed at the top of the section's second page,
            while the column text runs on around them.
        page_break: Start this section on a new page.
    """

    blocks: list[Block]
    columns: int = 1
    next_page_float: list[Block] = field(default_factory=list)
    page_break: bool = False


@dataclass
class Theme:
    """Fonts, colours and page geometry."""

    font: Literal["times", "helvetica", "vera"] = "helvetica"
    size: float = 9.0
    accent: str = "#1f6f54"
    page: tuple[float, float] = (595.28, 841.89)
    margin: float = 48.0
    gutter: float = 18.0
    justify: bool = False
    hyphenate: bool = False


@dataclass
class Document:
    """A complete synthetic document."""

    name: str
    description: str
    sections: list[Section]
    theme: Theme = field(default_factory=Theme)
    running_header: str = ""
    running_footer: str = ""
    scanned_pages: Literal["none", "all"] | list[int] = "none"
    scan_angle: float = 0.4
    seed: int = 0
