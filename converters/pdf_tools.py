"""Merge, split and rotate PDFs."""
from pathlib import Path

from pypdf import PdfReader, PdfWriter


def _open(path) -> PdfReader:
    reader = PdfReader(path)
    if reader.is_encrypted:
        raise ValueError(f"{Path(path).name} is password protected.")
    return reader


def _save(writer, output) -> Path:
    with open(output, "wb") as handle:
        writer.write(handle)
    return Path(output)


def merge(paths, output) -> Path:
    if len(paths) < 2:
        raise ValueError("Add at least two PDFs.")
    writer = PdfWriter()
    for path in paths:
        writer.append(_open(path))
    return _save(writer, output)


def parse_pages(text, total):
    """Turn '1-3, 5' into [0, 1, 2, 4]. Blank means every page."""
    if not text.strip():
        return list(range(total))
    pages = []
    for part in text.split(","):
        start, dash, end = part.strip().partition("-")
        try:
            first = int(start)
            last = int(end) if dash else first
        except ValueError:
            raise ValueError("Write pages like 1-3, 5.") from None
        if not 1 <= first <= last <= total:
            raise ValueError(f"Pages must be between 1 and {total}.")
        pages.extend(range(first - 1, last))
    return pages


def extract(path, pages_text, output) -> Path:
    reader = _open(path)
    writer = PdfWriter()
    for index in parse_pages(pages_text, len(reader.pages)):
        writer.add_page(reader.pages[index])
    return _save(writer, output)


def rotate(path, degrees, output) -> Path:
    writer = PdfWriter()
    writer.append(_open(path))
    for page in writer.pages:
        page.rotate(degrees)
    return _save(writer, output)
