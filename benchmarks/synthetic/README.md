# Synthetic PDF benchmark

Dutch multi-column PDFs with tables and figures between the text, and exact Markdown ground truth. All text, names, numbers and pictures are made up.

The ready-made set is in [`data/synthetic`](../../data/synthetic): 19 curated documents that each target one difficulty, and 8 random mixtures. Regenerate it, or make a larger one:

```bash
uv run python -m benchmarks.synthetic
uv run python -m benchmarks.synthetic --output /tmp/more --random-count 100 --seed 5000
```

The same seed gives the same files, as long as the locked versions of ReportLab, Pillow, pypdfium2 and pyphen are used.

## Files per document

| File | Content |
| --- | --- |
| `document.pdf` | The input. |
| `document.md` | Truth for the whole document. Anything that crosses a page is joined again. |
| `pages/page-NNN.md` | Truth for one page: only what is printed on it. |
| `labels.json` | Per page: columns, tables, figures, scan or not, what crosses its edges, and element positions. |
| `images/` | The figures that the Markdown refers to. |

`manifest.json` lists all documents with a description of the difficulty.

## Conventions

- **Tables over pages:** `document.md` has one table with one header. A page file has a header only if that page prints one, so a continuation can start with bare rows.
- **Break inside a row:** each page file has its own part of the cells. `document.md` has the complete row.
- **Broken words:** a hyphen from line breaking is removed, except when it is the last thing on a page.
- **Paragraph interrupted by a table:** `document.md` finishes the paragraph first and then gives the table.
- **Running headers, footers, page numbers and chart labels** are not in the Markdown. `labels.json` lists them under `text_not_in_markdown`, and gives chart values under `chart_data`.
- **Callouts** are blockquotes, and an empty cell stays empty.
- **Positions** (`bbox`) are left, top, right, bottom in points from the top-left corner. Scanned pages have none, because they are slightly rotated.
- **Links on scanned pages** keep their URL in the truth, although no converter can read it from the scan. Score only the link text there.

## Limits

Merged cells, formulas, page footnotes and handwriting are not covered. The sentences come from a fixed set of templates, so the text is repetitive.
