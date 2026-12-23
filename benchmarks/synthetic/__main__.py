"""Write the dataset: `uv run python -m benchmarks.synthetic`."""

from __future__ import annotations

import json
import shutil
from dataclasses import replace
from pathlib import Path
from typing import Annotated, Any

import typer

from benchmarks.synthetic.cases import CASES, random_document
from benchmarks.synthetic.layout import lay_out
from benchmarks.synthetic.model import Document
from benchmarks.synthetic.render import render, scanned_page_numbers
from benchmarks.synthetic.truth import document_markdown, page_labels, page_markdown

DEFAULT_OUTPUT = Path(__file__).parents[2] / "data" / "synthetic"


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_document(document: Document, output: Path) -> dict[str, Any]:
    """Write one document folder and return its manifest entry."""
    folder = output / document.name
    if folder.exists():
        shutil.rmtree(folder)
    (folder / "pages").mkdir(parents=True)
    layout = lay_out(document)
    paths, extra = render(document, layout, folder)
    (folder / "document.md").write_text(document_markdown(layout, paths), encoding="utf-8")
    scans = scanned_page_numbers(document, layout.pages)
    labels = []
    for page in range(1, layout.pages + 1):
        (folder / "pages" / f"page-{page:03d}.md").write_text(page_markdown(layout, page, paths), encoding="utf-8")
        labels.append(page_labels(document, layout, page, page in scans, extra[page]))
    _write_json(folder / "labels.json", {"name": document.name, "description": document.description, "pages": labels})
    return {
        "name": document.name,
        "description": document.description,
        "pages": layout.pages,
        "scanned_pages": scans,
        "max_columns": max(p["max_columns"] for p in labels),
        "pages_with_table": [p["page"] for p in labels if p["has_table"]],
        "pages_with_figure": [p["page"] for p in labels if p["has_raster_figure"] or p["has_vector_figure"]],
        "types_crossing_pages": sorted({c["type"] for p in labels for c in p["continues_on_next"]}),
    }


def generate(output: Path, random_count: int = 8, seed: int = 1000) -> list[dict[str, Any]]:
    """Write the curated documents, `random_count` random ones and `manifest.json`."""
    documents = [replace(build(), name=f"{i:02d}-{name}") for i, (name, build) in enumerate(CASES.items(), 1)]
    documents += [replace(random_document(s), name=f"random-{s}") for s in range(seed, seed + random_count)]
    manifest = [write_document(document, output) for document in documents]
    _write_json(output / "manifest.json", manifest)
    return manifest


app = typer.Typer(add_completion=False, pretty_exceptions_show_locals=False)


@app.command()
def main(
    output: Annotated[
        Path, typer.Option(help="Folder to write to. Document folders in it are replaced.")
    ] = DEFAULT_OUTPUT,
    random_count: Annotated[int, typer.Option(help="Number of random documents next to the curated ones.")] = 8,
    seed: Annotated[int, typer.Option(help="Seed of the first random document.")] = 1000,
) -> None:
    """Generate Dutch multi-column PDFs with exact Markdown ground truth."""
    for entry in generate(output, random_count, seed):
        typer.echo(
            f"{entry['name']}: {entry['pages']} pages, crossing: {', '.join(entry['types_crossing_pages']) or '-'}"
        )


if __name__ == "__main__":
    app()
