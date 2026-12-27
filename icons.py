"""Original line icons drawn as SVG, so every tool matches."""
from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

SHAPES = {
    "images": '<rect x="3" y="4" width="18" height="16" rx="2"/>'
              '<circle cx="9" cy="10" r="1.5"/><path d="M4 18l5-5 4 4 3-3 4 4"/>',
    "merge": '<path d="M6 3v5l6 6 6-6V3M12 14v7M9 18l3 3 3-3"/>',
    "split": '<path d="M12 21v-7L6 8V4M12 14l6-6V4M3 7l3-3 3 3M15 7l3-3 3 3"/>',
    "rotate": '<path d="M20 12a8 8 0 1 1-2.5-5.8M20 3v5h-5"/>',
    "word": '<path d="M6 3h8l5 5v13H6zM14 3v5h5M9 13h7M9 17h7"/>',
    "office": '<path d="M8 3h8l4 4v11H8zM16 3v4h4M4 7v14h11"/>',
    "slides": '<path d="M3 4h18v12H3zM12 16v4M8 21h8M8 12V9M12 12V7M16 12v-2"/>',
    "lock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    "unlock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 7.5-2"/>',
    "compress": '<path d="M4 4l5 5M9 4v5H4M20 4l-5 5M15 4v5h5'
                'M4 20l5-5M9 20v-5H4M20 20l-5-5M15 20v-5h5"/>',
    "back": '<path d="M19 12H5M11 6l-6 6 6 6"/>',
    "add": '<path d="M12 5v14M5 12h14"/>',
    "remove": '<path d="M6 6l12 12M18 6L6 18"/>',
    "clear": '<path d="M4 7h16M9 7V4h6v3M6 7l1 14h10l1-14"/>',
    "folder": '<path d="M3 6h6l2 3h10v10H3z"/>',
}


def icon(name, color="#d32f2f", size=64):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
           f'fill="none" stroke="{color}" stroke-width="1.8" '
           f'stroke-linecap="round" stroke-linejoin="round">{SHAPES[name]}</svg>')
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    QSvgRenderer(QByteArray(svg.encode())).render(painter)
    painter.end()
    return QIcon(pixmap)
