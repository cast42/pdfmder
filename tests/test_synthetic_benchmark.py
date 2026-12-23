"""Check the synthetic dataset against the PDFs themselves, read back with pdfium."""

import json
import re
from pathlib import Path
from typing import Any

import pypdfium2 as pdfium
import pytest

from benchmarks.synthetic.__main__ import generate


@pytest.fixture(scope="module")
def dataset(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Generate the default dataset once."""
    output = tmp_path_factory.mktemp("synthetic")
    generate(output)
    return output


def _labels(folder: Path) -> list[dict[str, Any]]:
    return json.loads((folder / "labels.json").read_text())["pages"]


def _case(dataset: Path, name: str) -> Path:
    return next(dataset.glob(f"[0-9][0-9]-{name}"))


def _folders(dataset: Path) -> list[Path]:
    return sorted(p for p in dataset.iterdir() if p.is_dir())


def _plain(markdown: str) -> str:
    """Remove Markdown syntax and all whitespace."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", markdown)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"^\|[ :|-]+\|$", "", text, flags=re.M) if "---" in text else text
    text = text.replace("\\|", "\0")
    text = re.sub(r"^(#+|>|-) ", "", text, flags=re.M)
    return re.sub(r"[\s*|]", "", text).replace("\0", "|")


def test_page_truth_matches_the_text_layer(dataset: Path) -> None:
    """Every page has exactly the printed characters, apart from the listed headers and chart labels."""
    for folder in _folders(dataset):
        pdf = pdfium.PdfDocument(folder / "document.pdf")
        labels = _labels(folder)
        assert len(pdf) == len(labels)
        for page, label in zip(pdf, labels, strict=True):
            printed = page.get_textpage().get_text_range()
            if label["is_scan"]:
                assert not printed.strip()
                continue
            truth = _plain((folder / "pages" / f"page-{label['page']:03d}.md").read_text())
            ignored = re.sub(r"\s", "", "".join(label["text_not_in_markdown"]))
            bullets = re.compile(r"[\s\u2022\u00ad\ufffe\x02-]")
            expected = sorted((truth + ignored).replace("-", ""))
            found = sorted(bullets.sub("", printed))
            assert found == expected, f"{folder.name} page {label['page']}"


def test_table_rows_survive_page_breaks(dataset: Path) -> None:
    """The document has each table once and whole, and its rows are spread over the pages without loss."""
    for folder in _folders(dataset):
        document = (folder / "document.md").read_text()
        totals = {e["block"]: e["total_rows"] for p in _labels(folder) for e in p["elements"] if e["type"] == "table"}
        table_lines = [line for line in document.splitlines() if line.startswith("|")]
        assert len(table_lines) == sum(totals.values()) + 2 * len(totals)
        assert len(re.findall(r"^\| ---", document, flags=re.M)) == len(totals)
        seen: dict[int, set[int]] = {}
        for page in _labels(folder):
            for element in page["elements"]:
                if element["type"] == "table" and element["rows"]:
                    first, last = element["rows"]
                    seen.setdefault(element["block"], set()).update(range(first, last + 1))
        assert {block: len(rows) for block, rows in seen.items()} == totals


def test_dataset_is_reproducible(dataset: Path, tmp_path: Path) -> None:
    generate(tmp_path)
    for path in dataset.rglob("*"):
        if path.is_file():
            assert path.read_bytes() == (tmp_path / path.relative_to(dataset)).read_bytes(), path


def test_links_exist_in_the_pdf_and_the_truth(dataset: Path) -> None:
    folder = _case(dataset, "tabel-met-links")
    in_pdf = set(re.findall(rb"/URI \((https://[^)]+)\)", (folder / "document.pdf").read_bytes()))
    in_truth = set(re.findall(r"\]\((https://[^)]+)\)", (folder / "document.md").read_text()))
    assert len(in_truth) >= 34
    assert {uri.decode() for uri in in_pdf} == in_truth


@pytest.mark.parametrize(
    ("name", "header", "inside_row"),
    [
        ("tabel-over-pagina-met-kop", True, False),
        ("tabel-over-pagina-zonder-kop", False, False),
        ("tabel-over-kolom-en-pagina", False, False),
        ("tabel-breekt-in-rij", False, True),
        ("tabel-drie-paginas-vervolg", True, False),
        ("scan-tabel-zonder-kop", False, False),
        ("deels-gescand", False, True),
    ],
)
def test_table_overflow_cases(dataset: Path, name: str, header: bool, inside_row: bool) -> None:
    page = _labels(_case(dataset, name))[1]
    crossing = next(c for c in page["continues_from_previous"] if c["type"] == "table")
    element = next(e for e in page["elements"] if e["block"] == crossing["block"])
    assert element["header_on_page"] is header
    assert crossing["inside_row"] is inside_row


def test_other_special_cases(dataset: Path) -> None:
    """Each remaining curated document still has the difficulty it is named after."""

    def crossing(name: str, page: int) -> set[str]:
        return {c["type"] for c in _labels(_case(dataset, name))[page - 1]["continues_on_next"]}

    long_table = [p for p in _labels(_case(dataset, "tabel-drie-paginas-vervolg")) if p["has_table"]]
    assert len(long_table) >= 3

    column_table = _labels(_case(dataset, "tabel-over-kolom-en-pagina"))[0]["elements"]
    assert {e["column"] for e in column_table if e["type"] == "table"} == {1, 2}

    trap = _labels(_case(dataset, "twee-tabellen-niet-samenvoegen"))
    assert trap[0]["elements"][-1]["type"] == trap[1]["elements"][0]["type"] == "table"
    assert not trap[0]["continues_on_next"]

    for name in ("figuur-over-pagina", "bijschrift-op-volgende-pagina"):
        assert crossing(name, 1) == {"figure"}
    caption_only = _labels(_case(dataset, "bijschrift-op-volgende-pagina"))[1]["elements"][0]
    assert caption_only["type"] == "figure" and not caption_only["picture_on_page"]
    assert _labels(_case(dataset, "figuur-over-pagina"))[1]["elements"][0]["picture_on_page"]

    interrupted = _labels(_case(dataset, "tabel-onderbreekt-alinea"))
    assert "paragraph" in crossing("tabel-onderbreekt-alinea", 1)
    assert interrupted[1]["elements"][0]["type"] == "table"

    mixed = _labels(_case(dataset, "wisselende-kolommen"))[0]["elements"]
    assert {e["columns_in_section"] for e in mixed} == {1, 2, 3}

    assert [p["is_scan"] for p in _labels(_case(dataset, "deels-gescand"))] == [False, True]


def test_scans_share_the_truth_of_their_digital_twin(dataset: Path) -> None:
    twins = {
        "scan-tabel-zonder-kop": "tabel-over-pagina-zonder-kop",
        "scan-drie-kolommen": "drie-kolommen-nieuwsbrief",
        "deels-gescand": "tabel-breekt-in-rij",
    }
    for scan, digital in twins.items():
        truths = [(_case(dataset, name) / "document.md").read_text() for name in (scan, digital)]
        assert truths[0] == truths[1]
