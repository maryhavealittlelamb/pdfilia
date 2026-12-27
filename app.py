import sys
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QUrl, Signal
from PySide6.QtGui import (
    QDesktopServices, QIcon, QImageReader, QKeySequence, QPixmap, QShortcut,
)
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QComboBox, QFileDialog, QFrame,
    QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListView, QListWidget,
    QListWidgetItem, QMessageBox, QPushButton, QStackedWidget, QVBoxLayout,
    QWidget,
)

from converters import pdf_tools
from converters.images_to_pdf import SUPPORTED, images_to_pdf
from icons import icon

STYLE = """
QWidget { background: #f5f6fb; color: #1f2333; font-size: 14px; }
QLabel { background: transparent; }
QLabel#title { font-size: 28px; font-weight: 700; }
QLabel#section { font-size: 13px; font-weight: 700; color: #6b7085; }
QLabel#muted { color: #6b7085; }
QPushButton { background: white; border: 1px solid #d9dbe8;
              border-radius: 8px; padding: 9px 14px; }
QPushButton:hover { border-color: #5b5bd6; }
QPushButton#primary { background: #5b5bd6; color: white; border: none;
                      font-size: 16px; font-weight: 600; padding: 13px; }
QPushButton#primary:hover { background: #4a4ac2; }
QPushButton#primary:disabled { background: #c3c4e8; }
QPushButton#card { text-align: left; padding: 0; border-radius: 14px; }
QPushButton#card:disabled { background: #eceef5; }
QPushButton#card QLabel#name { font-size: 16px; font-weight: 600; }
QFrame#panel { background: white; border: 1px solid #e3e5f0;
               border-radius: 14px; }
QFrame#panel QLabel { background: white; }
QLineEdit { background: white; border: 1px solid #d9dbe8;
            border-radius: 8px; padding: 8px; }
QComboBox { background: white; padding: 6px; }
QComboBox:disabled { color: #9a9db0; }
QListWidget { background: white; border: 2px dashed #b9bbe6;
              border-radius: 14px; padding: 10px; }
QListWidget::item { padding: 6px; }
QListWidget::item:selected { background: #e6e6fb; color: #1f2333;
                             border-radius: 8px; }
"""


def button(text, action, icon_name=None):
    widget = QPushButton(text)
    widget.setCursor(Qt.PointingHandCursor)
    if icon_name:
        widget.setIcon(icon(icon_name))
    widget.clicked.connect(lambda _checked=False: action())
    return widget


def label(text, name=""):
    widget = QLabel(text)
    widget.setObjectName(name)
    widget.setWordWrap(True)
    return widget


class FileList(QListWidget):
    """Accepts dropped files. Thumbnails for images, rows for PDFs."""

    changed = Signal()

    def __init__(self, extensions, thumbnails=False, single=False):
        super().__init__()
        self.extensions, self.thumbnails = extensions, thumbnails
        self.single = single
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        if thumbnails:
            self.setViewMode(QListView.IconMode)
            self.setMovement(QListView.Static)
            self.setResizeMode(QListView.Adjust)
            self.setIconSize(QSize(120, 120))
            self.setGridSize(QSize(150, 165))
        else:
            self.setIconSize(QSize(28, 28))
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.DragDrop)
        self.setDefaultDropAction(Qt.MoveAction)

    def add_paths(self, paths):
        paths = [str(p) for p in paths
                 if Path(p).suffix.lower() in self.extensions]
        if self.single and paths:
            self.clear()
            paths = paths[:1]
        for path in paths:
            if self.thumbnails:
                reader = QImageReader(path)
                reader.setAutoTransform(True)
                size = reader.size()
                if size.isValid():
                    reader.setScaledSize(
                        size.scaled(240, 240, Qt.KeepAspectRatio))
                picture = QIcon(QPixmap.fromImage(reader.read()))
            else:
                picture = icon("word")
            item = QListWidgetItem(picture, Path(path).name)
            item.setData(Qt.UserRole, path)
            item.setToolTip(path)
            self.addItem(item)
        self.changed.emit()

    def paths(self):
        return [self.item(i).data(Qt.UserRole) for i in range(self.count())]

    def remove_selected(self):
        for item in self.selectedItems():
            self.takeItem(self.row(item))
        self.changed.emit()

    def clear_all(self):
        self.clear()
        self.changed.emit()

    def move_selected(self, target_row):
        rows = sorted(self.row(item) for item in self.selectedItems())
        items = [self.takeItem(row) for row in reversed(rows)][::-1]
        target_row -= sum(row < target_row for row in rows)
        for offset, item in enumerate(items):
            self.insertItem(target_row + offset, item)
            item.setSelected(True)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls() or event.source() is self:
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        self.dragEnterEvent(event)

    def dropEvent(self, event):
        if event.source() is self:
            point = event.position().toPoint()
            target = self.indexAt(point)
            row = self.count()
            if target.isValid():
                rect = self.visualRect(target)
                after = (point.x() > rect.center().x() if self.thumbnails
                         else point.y() > rect.center().y())
                row = target.row() + after
            self.move_selected(row)
            # Stops Qt from deleting the items we just moved.
            event.setDropAction(Qt.IgnoreAction)
            event.accept()
        elif event.mimeData().hasUrls():
            self.add_paths(url.toLocalFile()
                           for url in event.mimeData().urls())
            event.acceptProposedAction()


class ToolPage(QWidget):
    """Shared layout: file area on the left, settings on the right."""

    go_home = Signal()
    title = action_text = default_name = hint = ""
    extensions = (".pdf",)
    thumbnails = single = False
    minimum = 1

    def __init__(self):
        super().__init__()
        self.files = FileList(self.extensions, self.thumbnails, self.single)
        self.files.changed.connect(self.refresh)
        QShortcut(QKeySequence.Delete, self.files, self.files.remove_selected)

        top = QHBoxLayout()
        top.addWidget(button("All tools", self.go_home.emit, "back"))
        top.addStretch()
        top.addWidget(button("Choose file" if self.single else "Add files",
                             self.browse, "add"))
        if not self.single:
            top.addWidget(button("Remove", self.files.remove_selected,
                                 "remove"))
        top.addWidget(button("Clear", self.files.clear_all, "clear"))

        panel = QFrame()
        panel.setObjectName("panel")
        panel.setFixedWidth(280)
        self.side = QVBoxLayout(panel)
        self.side.setContentsMargins(18, 18, 18, 18)
        self.add_options()
        self.name = QLineEdit(self.default_name)
        self.folder = QLineEdit(str(Path.home()))
        self.side.addWidget(label("File name"))
        self.side.addWidget(self.name)
        self.side.addWidget(label("Save to"))
        self.side.addWidget(self.folder)
        self.side.addWidget(button("Browse", self.choose_folder, "folder"))
        self.side.addStretch()
        self.run_button = button(self.action_text, self.run)
        self.run_button.setObjectName("primary")
        self.side.addWidget(self.run_button)

        body = QHBoxLayout()
        body.addWidget(self.files, 1)
        body.addWidget(panel)

        self.status = label("", "muted")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.addLayout(top)
        layout.addWidget(label(self.title, "title"))
        layout.addWidget(self.status)
        layout.addLayout(body, 1)
        self.refresh()

    def add_options(self):
        pass

    def add_choice(self, text, choices):
        box = QComboBox()
        box.addItems(choices)
        self.side.addWidget(label(text))
        self.side.addWidget(box)
        return box

    def convert(self, paths, output):
        raise NotImplementedError

    def refresh(self):
        count = self.files.count()
        self.status.setText(f"{count} file(s) ready. {self.hint}" if count
                            else "Drop files into the box or use the button.")
        self.run_button.setEnabled(count >= self.minimum)

    def browse(self):
        pattern = " ".join(f"*{ext}" for ext in self.extensions)
        chooser = (QFileDialog.getOpenFileName if self.single
                   else QFileDialog.getOpenFileNames)
        chosen, _ = chooser(self, "Choose", "", f"Files ({pattern})")
        if chosen:
            self.files.add_paths([chosen] if self.single else chosen)

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Choose output folder", self.folder.text())
        if folder:
            self.folder.setText(folder)

    def run(self):
        name = self.name.text().strip()
        folder = Path(self.folder.text().strip())
        if not name or not folder.is_dir():
            QMessageBox.warning(
                self, "Missing info",
                "Choose an existing folder and enter a file name.")
            return
        if not name.lower().endswith(".pdf"):
            name += ".pdf"
        output = folder / name
        if output.exists() and QMessageBox.question(
                self, "Replace file?",
                f"{name} already exists. Replace it?") != QMessageBox.Yes:
            return
        try:
            self.convert(self.files.paths(), output)
        except Exception as error:  # show any failure to the user
            QMessageBox.critical(self, "Something went wrong", str(error))
            return
        self.status.setText(f"Saved to {output}")
        if QMessageBox.question(
                self, "Done",
                f"Saved to {output}\n\nOpen it now?") == QMessageBox.Yes:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(output)))


class ImagesPage(ToolPage):
    title, action_text = "Images to PDF", "Convert to PDF"
    default_name, hint = "images.pdf", "Drag to change the page order."
    extensions, thumbnails = SUPPORTED, True

    def add_options(self):
        self.size_box = self.add_choice(
            "Page size", ["Fit to image", "A4", "Letter", "Legal"])
        self.orientation = self.add_choice(
            "Orientation", ["Auto", "Portrait", "Landscape"])
        self.margin = self.add_choice("Margin", ["None", "Small", "Large"])
        self.orientation.setEnabled(False)
        self.size_box.currentTextChanged.connect(
            lambda text: self.orientation.setEnabled(text != "Fit to image"))

    def convert(self, paths, output):
        images_to_pdf(paths, output, self.size_box.currentText(),
                      self.orientation.currentText(),
                      self.margin.currentText())


class MergePage(ToolPage):
    title, action_text = "Merge PDF", "Merge PDFs"
    default_name, hint = "merged.pdf", "Drag to change the order."
    minimum = 2

    def convert(self, paths, output):
        pdf_tools.merge(paths, output)


class SplitPage(ToolPage):
    title, action_text = "Split PDF", "Extract pages"
    default_name, single = "pages.pdf", True
    hint = "Enter the pages you want to keep."

    def add_options(self):
        self.pages = QLineEdit()
        self.pages.setPlaceholderText("e.g. 1-3, 5")
        self.side.addWidget(label("Pages (blank = all)"))
        self.side.addWidget(self.pages)

    def convert(self, paths, output):
        pdf_tools.extract(paths[0], self.pages.text(), output)


class RotatePage(ToolPage):
    title, action_text = "Rotate PDF", "Rotate PDF"
    default_name, single = "rotated.pdf", True
    hint = "Every page will be rotated."

    def add_options(self):
        self.turn = self.add_choice(
            "Rotation", ["90° clockwise", "180°", "90° counterclockwise"])

    def convert(self, paths, output):
        degrees = (90, 180, 270)[self.turn.currentIndex()]
        pdf_tools.rotate(paths[0], degrees, output)


TOOLS = [
    ("images", "Images to PDF", "Turn pictures into a PDF", ImagesPage),
    ("merge", "Merge PDF", "Join several PDFs", MergePage),
    ("split", "Split PDF", "Extract selected pages", SplitPage),
    ("rotate", "Rotate PDF", "Fix sideways pages", RotatePage),
    ("word", "PDF to Word", "Coming soon", None),
    ("office", "Office to PDF", "Coming soon", None),
    ("compress", "Compress PDF", "Coming soon", None),
]


def card(icon_name, name, detail, ready):
    widget = QPushButton()
    widget.setObjectName("card")
    widget.setMinimumHeight(130)
    widget.setEnabled(ready)
    widget.setAccessibleName(f"{name}. {detail}")
    if ready:
        widget.setCursor(Qt.PointingHandCursor)
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(18, 16, 18, 16)
    picture = QLabel()
    color = "#5b5bd6" if ready else "#a5a8ba"
    picture.setPixmap(icon(icon_name, color).pixmap(34, 34))
    for child in (picture, label(name, "name"), label(detail, "muted")):
        child.setAttribute(Qt.WA_TransparentForMouseEvents)
        layout.addWidget(child)
    return widget


class MainWindow(QStackedWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PDF Converter")
        self.resize(960, 680)

        home = QWidget()
        layout = QVBoxLayout(home)
        layout.setContentsMargins(40, 32, 40, 32)
        layout.addWidget(label("PDF Converter", "title"))
        layout.addWidget(label(
            "Your files stay on your computer. Choose a tool.", "muted"))
        ready = QGridLayout()
        soon = QGridLayout()
        for grid in (ready, soon):
            grid.setSpacing(16)
            for column in range(4):
                grid.setColumnStretch(column, 1)
        self.addWidget(home)
        self.pages = {}
        for icon_name, name, detail, page_class in TOOLS:
            tile = card(icon_name, name, detail, page_class is not None)
            grid = ready if page_class else soon
            grid.addWidget(tile, grid.count() // 4, grid.count() % 4)
            if page_class:
                page = self.pages[name] = page_class()
                self.addWidget(page)
                page.go_home.connect(lambda: self.setCurrentIndex(0))
                tile.clicked.connect(
                    lambda _=False, p=page: self.setCurrentWidget(p))
        for heading, grid in (("TOOLS", ready), ("COMING SOON", soon)):
            layout.addSpacing(20)
            layout.addWidget(label(heading, "section"))
            layout.addLayout(grid)
        layout.addStretch()


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
