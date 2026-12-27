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


def compress(path, output, quality=60):
    """Shrink a PDF. Returns (old_size, new_size) in bytes."""
    original = Path(path).read_bytes()
    writer = PdfWriter()
    writer.append(_open(path))
    for page in writer.pages:
        for image in page.images:
            # Skip transparent and black-and-white images; they can break.
            if image.image.mode in ("RGB", "L") and image.indirect_reference \
                    and "/SMask" not in image.indirect_reference.get_object():
                image.replace(image.image, quality=quality)
        page.compress_content_streams()
    writer.compress_identical_objects()
    _save(writer, output)
    if Path(output).stat().st_size >= len(original):
        Path(output).write_bytes(original)  # never hand back a bigger file
    return len(original), Path(output).stat().st_size


def protect(path, password, output) -> Path:
    if not password:
        raise ValueError("Enter a password.")
    writer = PdfWriter()
    writer.append(_open(path))
    writer.encrypt(password, algorithm="AES-256")
    return _save(writer, output)


def unlock(path, password, output) -> Path:
    reader = PdfReader(path)
    if not reader.is_encrypted:
        raise ValueError("This PDF has no password.")
    if not reader.decrypt(password):
        raise ValueError("That password is not correct.")
    writer = PdfWriter()
    writer.append(reader)
    return _save(writer, output)
