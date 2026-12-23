"""The curated documents, each built around one difficulty, plus random mixtures."""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import replace

from benchmarks.synthetic.content import Writer
from benchmarks.synthetic.model import Block, Document, FigureKind, Heading, Paragraph, Section, TableStyle, Theme

LETTER = (612.0, 792.0)
CASES: dict[str, Callable[[], Document]] = {}


def case(name: str) -> Callable[[Callable[[], Document]], Callable[[], Document]]:
    """Register a curated document."""

    def register(function: Callable[[], Document]) -> Callable[[], Document]:
        CASES[name] = function
        return function

    return register


def _title(w: Writer, text: str) -> Section:
    return Section([Heading(text, 1), Paragraph(w.text(2), "lead")])


def _story(w: Writer, topics: int, paragraphs: int = 2) -> list[Block]:
    blocks: list[Block] = []
    for _ in range(topics):
        blocks += [Heading(w.heading()), *w.paragraphs(paragraphs)]
    return blocks


@case("controle-een-kolom")
def controle_een_kolom() -> Document:
    w = Writer(101)
    body = [*_story(w, 2), w.bullets(4), *_story(w, 2), w.bullets(3, ordered=True), *_story(w, 1)]
    return Document(
        "",
        "Easy control: one column of digital text, no tables or figures.",
        [_title(w, "Gezonde bodem in de praktijk"), Section(body)],
    )


@case("controle-twee-kolommen")
def controle_twee_kolommen() -> Document:
    w = Writer(102)
    return Document(
        "", "Control: two columns of digital text only. Paragraphs still run over columns and the page.",
        [_title(w, "Water vasthouden op het perceel"), Section(_story(w, 7), 2)],
        Theme(font="times", size=10, justify=True, hyphenate=True),
    )  # fmt: skip


@case("twee-kolommen-gemengd")
def twee_kolommen_gemengd() -> Document:
    w = Writer(103)
    body: list[Block] = [
        *_story(w, 1), w.table("measurements", 7, narrow=True), *_story(w, 1), w.figure("bar"), *w.paragraphs(1), w.callout(),
        *_story(w, 1), w.figure("landscape"), w.bullets(4), *_story(w, 1), w.table("costs", 5, narrow=True, style="booktabs"), *_story(w, 1),
    ]  # fmt: skip
    return Document("", "Two columns with small tables, a vector chart, a photo, a list and a callout between the text.",
                    [_title(w, "Bemesten met beleid"), Section(body, 2)], running_header="Infofiche bodem", running_footer="Editie 2026")  # fmt: skip


@case("drie-kolommen-nieuwsbrief")
def drie_kolommen_nieuwsbrief() -> Document:
    w = Writer(104)
    body: list[Block] = [
        *_story(w, 1), w.figure("landscape", 0.75), *_story(w, 1), w.table("costs", 6, narrow=True, style="zebra"), *_story(w, 1),
        w.figure("micrograph", 0.8), *_story(w, 2), w.callout(), *_story(w, 1), w.figure("line", 0.8), w.bullets(4), *_story(w, 2),
    ]  # fmt: skip
    return Document("", "Three narrow justified columns with hyphenation, tables and figures.",
                    [_title(w, "Nieuwsbrief van het proefveld"), Section(body, 3)],
                    Theme(font="times", size=9, justify=True, hyphenate=True, accent="#7a3b12", margin=40, gutter=16),
                    running_header="Nieuwsbrief proefveld", running_footer="Jaargang 12")  # fmt: skip


@case("tabel-over-pagina-met-kop")
def tabel_over_pagina_met_kop() -> Document:
    w = Writer(105)
    return Document(
        "", "A full-width table runs on to the next page. The header is printed again.",
        [_title(w, "Meetcampagne langs de beek"), Section([*_story(w, 2), w.figure("map", 0.5), *_story(w, 1)], 2),
         Section([w.table("measurements", 38)]), Section(_story(w, 3), 2)],
    )  # fmt: skip


def _headerless(seed: int) -> tuple[Writer, list[Section]]:
    w = Writer(seed)
    return w, [
        _title(w, "Bodemkaart en stalen"), Section([*_story(w, 2), w.figure("bar", 0.5), *_story(w, 1)], 2),
        Section([w.table("measurements", 36, repeat_header=False)]), Section([*_story(w, 2), w.callout(), *_story(w, 1)], 2),
    ]  # fmt: skip


@case("tabel-over-pagina-zonder-kop")
def tabel_over_pagina_zonder_kop() -> Document:
    return Document("", "A full-width table runs on to the next page without a header there.", _headerless(106)[1])


@case("tabel-over-kolom-en-pagina")
def tabel_over_kolom_en_pagina() -> Document:
    w = Writer(107)
    return Document(
        "", "A table inside a text column runs on into the next column and then on to the next page, without a header.",
        [_title(w, "Meetpunten in twee kolommen"),
         Section([*_story(w, 1), w.table("measurements", 78, narrow=True, repeat_header=False, style="zebra"), *_story(w, 1), w.figure("line"), *_story(w, 1)], 2)],
        Theme(page=LETTER),
    )  # fmt: skip


@case("tabel-breekt-in-rij")
def tabel_breekt_in_rij() -> Document:
    w = Writer(108)
    return Document(
        "", "A page break falls inside a table row, so one cell is spread over two pages. No repeated header.",
        [_title(w, "Maatregelen voor een vitale bodem"), Section(_story(w, 2), 2),
         Section([w.table("actions", 20, repeat_header=False, split_rows=True)]), Section([*_story(w, 1), w.figure("micrograph"), *_story(w, 1)], 2)],
        Theme(size=10),
    )  # fmt: skip


@case("tabel-drie-paginas-vervolg")
def tabel_drie_paginas_vervolg() -> Document:
    w = Writer(109)
    return Document(
        "", "A table without rules covers three pages or more, with a '(vervolg)' label and a repeated header.",
        [_title(w, "Overzicht van alle meetpunten"), Section([*_story(w, 1), w.figure("bar", 0.5), *_story(w, 1)], 2),
         Section([w.table("measurements", 105, style="borderless", continued_label=True)]), Section(_story(w, 2), 2)],
        Theme(font="vera", size=8, accent="#24476b"), running_header="Bijlage bij het jaarverslag",
    )  # fmt: skip


@case("twee-tabellen-niet-samenvoegen")
def twee_tabellen_niet_samenvoegen() -> Document:
    w = Writer(110)
    first, second = w.table("measurements", 18), w.table("measurements", 18)
    return Document(
        "", "Trap: one table ends at the bottom of a page and a different table with the same columns starts the next. They must stay apart.",
        [_title(w, "Twee meetreeksen naast elkaar"), Section([*_story(w, 2), w.figure("bar", 0.45), *w.paragraphs(1)], 2),
         Section([first]), Section([second], page_break=True), Section(_story(w, 3), 2)],
    )  # fmt: skip


@case("tabel-onderbreekt-alinea")
def tabel_onderbreekt_alinea() -> Document:
    w = Writer(111)
    return Document(
        "", "A paragraph runs on to the next page, but a full-width table is printed at the top of that page in between.",
        [_title(w, "Nitraat in het grondwater"),
         Section([*_story(w, 4), w.figure("line"), *_story(w, 5)], 2, next_page_float=[w.table("measurements", 9, style="booktabs")])],
        Theme(font="times", size=10.5, justify=True, hyphenate=True, accent="#222222"),
    )  # fmt: skip


@case("figuur-over-pagina")
def figuur_over_pagina() -> Document:
    w = Writer(112)
    return Document(
        "", "A tall picture is cut by the page break: its top is on one page, its bottom and caption on the next.",
        [_title(w, "Het bodemprofiel van dichtbij"), Section(_story(w, 3), 2),
         Section([w.figure("infographic", 1.0, splittable=True)]), Section([*_story(w, 2), w.table("costs", 6, narrow=True), *_story(w, 1)], 2)],
    )  # fmt: skip


@case("bijschrift-op-volgende-pagina")
def bijschrift_op_volgende_pagina() -> Document:
    w = Writer(113)
    return Document(
        "", "A figure closes a page and its caption is on the next one.",
        [_title(w, "Groenbedekkers in beeld"), Section([*_story(w, 2), w.table("costs", 5, narrow=True)], 2),
         Section([w.figure("landscape", 0.85, detach_caption=True)]), Section([*_story(w, 2), w.figure("bar"), *_story(w, 1)], 2)],
    )  # fmt: skip


@case("tabel-met-links")
def tabel_met_links() -> Document:
    w = Writer(114)
    return Document(
        "", "Tables with a link in every row, empty cells and literal pipe characters; one crosses the page.",
        [_title(w, "Catalogus van infofiches"), Section(_story(w, 2), 2), Section([w.table("links", 34, style="booktabs")]),
         Section([*_story(w, 1), w.table("links", 6, narrow=True), *_story(w, 1)], 2), Section([w.table("actions", 4)])],
        Theme(font="vera", size=8),
    )  # fmt: skip


@case("wisselende-kolommen")
def wisselende_kolommen() -> Document:
    w = Writer(115)
    return Document(
        "", "The number of columns changes from one to three to two on the same page, which tests reading order.",
        [_title(w, "Van staalname tot advies"), Section([*_story(w, 3, 1)], 3), Section([w.table("costs", 5, style="zebra")]),
         Section([*_story(w, 2, 1), w.figure("map")], 2), Section([w.figure("bar", 0.3)]), Section([*_story(w, 3, 1), w.bullets(5)], 3),
         Section(_story(w, 1), 1)],
        Theme(size=8.5, accent="#5a2a6b"),
    )  # fmt: skip


@case("lang-rapport-alles-samen")
def lang_rapport_alles_samen() -> Document:
    w = Writer(116)
    return Document(
        "", "A long two-column report that combines every kind of page crossing.",
        [_title(w, "Jaarrapport bodem en water"),
         Section([*_story(w, 3), w.figure("landscape"), *_story(w, 5)], 2, next_page_float=[w.table("costs", 7)]),
         Section([w.table("measurements", 45, repeat_header=False, style="zebra")]),
         Section([*_story(w, 2), w.figure("bar"), *_story(w, 1), w.table("measurements", 40, narrow=True), *_story(w, 2), w.callout()], 2),
         Section([w.table("actions", 14, split_rows=True)]),
         Section([w.figure("infographic", 0.95, splittable=True)]),
         Section([*_story(w, 3), w.bullets(6), w.figure("line")], 2)],
        Theme(font="times", size=10, justify=True, hyphenate=True, accent="#1d4d7a"), "Jaarrapport bodem en water", "Proefbedrijf De Linde",
    )  # fmt: skip


@case("scan-tabel-zonder-kop")
def scan_tabel_zonder_kop() -> Document:
    """Same content as `tabel-over-pagina-zonder-kop`, so digital and OCR results can be compared."""
    return Document("", "Needs OCR: the same document as tabel-over-pagina-zonder-kop, as a scan without a text layer.",
                    _headerless(106)[1], scanned_pages="all", seed=17)  # fmt: skip


@case("scan-drie-kolommen")
def scan_drie_kolommen() -> Document:
    base = drie_kolommen_nieuwsbrief()
    return replace(base, description="Needs OCR: the same document as drie-kolommen-nieuwsbrief, as a more skewed scan.",
                   scanned_pages="all", scan_angle=1.1, seed=18)  # fmt: skip


@case("deels-gescand")
def deels_gescand() -> Document:
    base = tabel_breekt_in_rij()
    return replace(base, description="Needs OCR on page 2 only: the same document as tabel-breekt-in-rij with one scanned page, so a row runs from a digital on to a scanned page.",
                   scanned_pages=[2], seed=19)  # fmt: skip


def random_document(seed: int) -> Document:
    """Return a random mixture of layouts, tables and figures."""
    rng = random.Random(seed)
    w = Writer(seed)
    columns = rng.choice([2, 2, 3])
    styles: list[TableStyle] = ["grid", "booktabs", "zebra", "borderless"]
    kinds: list[FigureKind] = ["bar", "line", "landscape", "micrograph", "map"]

    def mixed(topics: int) -> list[Block]:
        blocks: list[Block] = []
        for _ in range(topics):
            blocks += _story(w, 1, rng.randint(1, 2))
            match rng.randrange(5):
                case 0:
                    blocks.append(w.figure(rng.choice(kinds), rng.uniform(0.5, 0.8)))
                case 1:
                    kind = "costs" if columns == 3 else rng.choice(["costs", "measurements"])
                    blocks.append(w.table(kind, rng.randint(4, 9), narrow=True, style=rng.choice(styles)))
                case 2:
                    blocks.append(w.bullets(rng.randint(3, 6), ordered=rng.random() < 0.4))
                case 3:
                    blocks.append(w.callout())
        return blocks

    sections = [_title(w, w.heading())]
    for _ in range(rng.randint(2, 3)):
        sections.append(Section(mixed(rng.randint(2, 5)), columns))
        if rng.random() < 0.25:
            sections.append(Section([w.figure(rng.choice(kinds), 0.4)]))
        else:
            kind = rng.choice(["measurements", "actions", "costs", "links"])
            rows = rng.randint(8, 16) if kind == "actions" else rng.randint(18, 60)
            table = w.table(kind, rows, style=rng.choice(styles), repeat_header=rng.random() < 0.5, continued_label=rng.random() < 0.25, split_rows=rng.random() < 0.5)  # fmt: skip
            sections.append(Section([table]))
    sections.append(Section(mixed(2), columns))
    theme = Theme(
        font=rng.choice(["times", "helvetica", "vera"]), size=rng.choice([8.5, 9, 9.5]) - (0.5 if columns == 3 else 0),
        accent=rng.choice(["#1f6f54", "#7a3b12", "#24476b", "#5a2a6b"]), page=rng.choice([(595.28, 841.89), LETTER]),
        justify=rng.random() < 0.5, hyphenate=rng.random() < 0.5,
    )  # fmt: skip
    scanned = rng.random() < 0.2
    return Document(
        "", f"Random mixture with {columns} columns" + (" (needs OCR)." if scanned else "."), sections, theme,
        running_header=rng.choice(["", "Informatieblad bodem"]), running_footer=rng.choice(["", "Proefbedrijf De Linde"]),
        scanned_pages="all" if scanned else "none", scan_angle=rng.uniform(0.2, 1.2), seed=seed,
    )  # fmt: skip


__all__ = ["CASES", "random_document"]
