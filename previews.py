"""Page pictures, drawn with Qt's own PDF engine."""
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtPdf import QPdfDocument


def open_pdf(path):
    document = QPdfDocument()
    if document.load(str(path)) != QPdfDocument.Error.None_:
        raise ValueError(
            f"Cannot open {Path(path).name}. It may be damaged or locked.")
    return document


def render(document, index, longest):
    """Draw one page on white, with its longest side `longest` pixels."""
    size = document.pagePointSize(index)
    scale = longest / max(size.width(), size.height())
    pixels = QSize(round(size.width() * scale), round(size.height() * scale))
    page = document.render(index, pixels)
    image = QImage(pixels, QImage.Format_RGB32)
    image.fill(Qt.white)
    painter = QPainter(image)
    painter.drawImage(0, 0, page)
    painter.end()
    return image


def pdf_to_images(path, folder, kind="png", dpi=150):
    document = open_pdf(path)
    folder = Path(folder)
    folder.mkdir(exist_ok=True)
    total = document.pageCount()
    for index in range(total):
        size = document.pagePointSize(index)
        longest = round(max(size.width(), size.height()) * dpi / 72)
        target = folder / f"{Path(path).stem}_page{index + 1}.{kind}"
        if not render(document, index, longest).save(str(target), quality=92):
            raise OSError(f"Could not save {target.name}.")
    return total
