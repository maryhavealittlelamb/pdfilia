import sys
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QThread, QUrl, Signal
from PySide6.QtGui import (
    QDesktopServices, QFont, QFontDatabase, QIcon, QImageReader,
    QKeySequence, QPixmap, QShortcut, QTransform,
)
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QComboBox, QFileDialog, QFrame,
    QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListView, QListWidget,
    QListWidgetItem, QMessageBox, QPushButton, QStackedWidget, QVBoxLayout,
    QWidget,
)

from converters import documents, pdf_tools
from converters.images_to_pdf import SUPPORTED, images_to_pdf
from icons import icon
from previews import open_pdf, pdf_to_images, render

APP_NAME = "PDFilia"
ASSETS = Path(__file__).parent / "assets"

STYLE = """
QWidget { font-family: 'Atkinson Hyperlegible'; background: #f9f7f7; color: #1f2333; font-size: 14px; }
QLabel { background: transparent; }
QLabel#title { font-size: 28px; font-weight: 700; }
QLabel#section { font-size: 13px; font-weight: 700; color: #6b7085; }
QLabel#muted { color: #6b7085; }
QPushButton { background: white; border: 1px solid #d9dbe8;
              border-radius: 8px; padding: 9px 14px; }
QPushButton:hover { border-color: #d32f2f; }
QPushButton#primary { background: #d32f2f; color: white; border: none;
                      font-size: 16px; font-weight: 600; padding: 13px; }
QPushButton#primary:hover { background: #b71c1c; }
QPushButton#primary:disabled { background: #eab4b4; }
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
QListWidget { background: white; border: 2px dashed #e8b4b4;
              border-radius: 14px; padding: 10px; }
QListWidget::item { padding: 6px; }
QPushButton#drop { background: transparent; border: none; }
QPushButton#drop QLabel#pill { background: #d32f2f; color: white;
    border-radius: 8px; padding: 10px 22px; font-weight: 700; }
QLabel#brand { font-size: 30px; font-weight: 700; }
QListWidget::item:selected { background: #fbe4e4; color: #1f2333;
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
    browse_requested = Signal()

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

        self.empty = QPushButton(self.viewport())
        self.empty.setObjectName("drop")
        self.empty.setCursor(Qt.PointingHandCursor)
        self.empty.setAccessibleName("Browse files")
        self.empty.clicked.connect(
            lambda _=False: self.browse_requested.emit())
        inner = QVBoxLayout(self.empty)
        inner.setAlignment(Qt.AlignCenter)
        picture = QLabel()
        picture.setPixmap(icon("folder", size=112).pixmap(56, 56))
        for child in (picture, label("Drag and drop files here", "name"),
                      label("or click anywhere in this box", "muted"),
                      label("Browse files", "pill")):
            child.setAttribute(Qt.WA_TransparentForMouseEvents)
            inner.addWidget(child, 0, Qt.AlignHCenter)
            if isinstance(child, QLabel):
                child.setWordWrap(False)
        self.changed.connect(
            lambda: self.empty.setVisible(self.count() == 0))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.empty.setGeometry(self.viewport().rect())

    def add_paths(self, paths):
        paths = [str(p) for p in paths
                 if Path(p).suffix.lower() in self.extensions]
        if self.single and paths:
            self.clear()
            paths = paths[:1]
        for path in paths:
            if self.thumbnails and path.lower().endswith(".pdf"):
                try:
                    picture = QIcon(QPixmap.fromImage(
                        render(open_pdf(path), 0, 240)))
                except ValueError:
                    picture = icon("lock")
            elif self.thumbnails:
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
    output_type = ".pdf"

    def __init__(self):
        super().__init__()
        self.files = FileList(self.extensions, self.thumbnails, self.single)
        self.files.changed.connect(self.refresh)
        self.files.browse_requested.connect(self.browse)
        self.worker = None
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
        body.addWidget(self.build_body(), 1)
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

    def build_body(self):
        return self.files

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
                            else "Add a file to get started.")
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
        if not name.lower().endswith(self.output_type):
            name = Path(name).stem + self.output_type
        output = folder / name
        paths = self.files.paths()
        if any(output.resolve() == Path(p).resolve() for p in paths):
            QMessageBox.warning(
                self, "Choose another name",
                "The new file cannot replace a file you are converting.")
            return
        if output.exists() and QMessageBox.question(
                self, "Replace file?",
                f"{name} already exists. Replace it?") != QMessageBox.Yes:
            return
        # Convert in the background so the window stays responsive.
        self.worker = Worker(lambda: self.convert(paths, output))
        self.worker.finished.connect(lambda: self.done(output))
        self.setEnabled(False)
        self.status.setText("Working... this can take a while.")
        self.worker.start()

    def done(self, output):
        self.setEnabled(True)
        error, note = self.worker.error, self.worker.note
        self.worker = None
        if error:
            self.status.setText("Conversion failed.")
            QMessageBox.critical(self, "Something went wrong", error)
            return
        self.status.setText(f"Saved to {output}")
        message = f"Saved to {output}"
        if note:
            message += f"\n{note}"
        if QMessageBox.question(
                self, "Done",
                message + "\n\nOpen it now?") == QMessageBox.Yes:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(output)))


class Worker(QThread):
    def __init__(self, task):
        super().__init__()
        self.task, self.error, self.note = task, "", ""

    def run(self):
        try:
            result = self.task()
            self.note = result if isinstance(result, str) else ""
        except Exception as error:  # show any failure to the user
            self.error = str(error) or type(error).__name__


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
    minimum, thumbnails = 2, True

    def convert(self, paths, output):
        pdf_tools.merge(paths, output)


PREVIEW_LIMIT = 100


def page_icon(picture):
    """Keep the page its true colors when selected."""
    result = QIcon(picture)
    result.addPixmap(picture, QIcon.Selected)
    return result


class PreviewPage(ToolPage):
    """A single-PDF tool that shows its pages once a file is added."""

    single = True

    def __init__(self):
        self.grid = None
        super().__init__()

    def build_body(self):
        self.grid = QListWidget()
        self.grid.setViewMode(QListView.IconMode)
        self.grid.setMovement(QListView.Static)
        self.grid.setResizeMode(QListView.Adjust)
        self.grid.setIconSize(QSize(130, 130))
        self.grid.setGridSize(QSize(150, 170))
        self.grid.setSelectionMode(QAbstractItemView.MultiSelection)
        self.stack = QStackedWidget()
        self.stack.addWidget(self.files)
        self.stack.addWidget(self.grid)
        self.files.changed.connect(self.load_pages)
        return self.stack

    def load_pages(self):
        self.grid.clear()
        self.pictures = []
        self.stack.setCurrentWidget(self.files)
        if not self.files.count():
            return
        try:
            document = open_pdf(self.files.paths()[0])
        except ValueError as error:
            self.status.setText(str(error))
            return
        for index in range(min(document.pageCount(), PREVIEW_LIMIT)):
            picture = QPixmap.fromImage(render(document, index, 260))
            self.pictures.append(picture)
            self.grid.addItem(
                QListWidgetItem(page_icon(picture), f"Page {index + 1}"))
        if document.pageCount() > PREVIEW_LIMIT:
            self.status.setText(f"Showing the first {PREVIEW_LIMIT} pages.")
        self.stack.setCurrentWidget(self.grid)


class SplitPage(PreviewPage):
    title, action_text = "Split PDF", "Extract pages"
    default_name = "pages.pdf"
    hint = "Click the pages you want to keep."

    def __init__(self):
        super().__init__()
        self.grid.itemSelectionChanged.connect(self.selection_to_text)

    def add_options(self):
        self.pages = QLineEdit()
        self.pages.setPlaceholderText("e.g. 1-3, 5")
        self.side.addWidget(label("Pages (blank = all)"))
        self.side.addWidget(self.pages)

    def load_pages(self):
        self.pages.clear()
        super().load_pages()

    def selection_to_text(self):
        rows = sorted(i.row() for i in self.grid.selectedIndexes())
        ranges = []
        for page in (row + 1 for row in rows):
            if ranges and page == ranges[-1][1] + 1:
                ranges[-1][1] = page
            else:
                ranges.append([page, page])
        self.pages.setText(", ".join(
            str(a) if a == b else f"{a}-{b}" for a, b in ranges))

    def convert(self, paths, output):
        pdf_tools.extract(paths[0], self.pages.text(), output)


class RotatePage(PreviewPage):
    title, action_text = "Rotate PDF", "Rotate PDF"
    default_name = "rotated.pdf"
    hint = "The preview shows how every page will turn."

    def __init__(self):
        super().__init__()
        self.grid.setSelectionMode(QAbstractItemView.NoSelection)
        self.turn.currentIndexChanged.connect(self.show_rotation)

    def add_options(self):
        self.turn = self.add_choice(
            "Rotation", ["90° clockwise", "180°", "90° counterclockwise"])

    def degrees(self):
        return (90, 180, 270)[self.turn.currentIndex()]

    def load_pages(self):
        super().load_pages()
        self.show_rotation()

    def show_rotation(self):
        turn = QTransform().rotate(self.degrees())
        for row, picture in enumerate(self.pictures):
            self.grid.item(row).setIcon(page_icon(picture.transformed(turn)))

    def convert(self, paths, output):
        pdf_tools.rotate(paths[0], self.degrees(), output)


class PdfImagesPage(ToolPage):
    title, action_text = "PDF to Images", "Convert to images"
    default_name, single, output_type = "pdf-pages", True, ""
    hint = "Each page is saved as a picture in a new folder."

    def add_options(self):
        self.kind = self.add_choice("Image type", ["PNG", "JPG"])
        self.quality = self.add_choice("Resolution", ["150 dpi", "300 dpi"])

    def convert(self, paths, output):
        total = pdf_to_images(
            paths[0], output, self.kind.currentText().lower(),
            int(self.quality.currentText().split()[0]))
        return f"{total} image(s) saved."


class PasswordPage(ToolPage):
    single = True

    def add_options(self):
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        self.side.addWidget(label("Password"))
        self.side.addWidget(self.password)

    def done(self, output):
        super().done(output)
        self.password.clear()


class ProtectPage(PasswordPage):
    title, action_text = "Protect PDF", "Add password"
    default_name = "protected.pdf"
    hint = "Keep the password safe. It cannot be recovered here."

    def add_options(self):
        super().add_options()
        self.again = QLineEdit()
        self.again.setEchoMode(QLineEdit.Password)
        self.side.addWidget(label("Type it again"))
        self.side.addWidget(self.again)

    def convert(self, paths, output):
        if self.password.text() != self.again.text():
            raise ValueError("The two passwords do not match.")
        pdf_tools.protect(paths[0], self.password.text(), output)

    def done(self, output):
        super().done(output)
        self.again.clear()


class UnlockPage(PasswordPage):
    title, action_text = "Unlock PDF", "Remove password"
    default_name = "unlocked.pdf"
    hint = "Enter the password you already know."

    def convert(self, paths, output):
        pdf_tools.unlock(paths[0], self.password.text(), output)


class WordPage(ToolPage):
    title, action_text = "PDF to Word", "Convert to Word"
    default_name, single, output_type = "document.docx", True, ".docx"
    hint = "Complex layouts may need some fixing afterwards."

    def convert(self, paths, output):
        documents.pdf_to_word(paths[0], output)


class OfficePage(ToolPage):
    title, action_text = "Office to PDF", "Convert to PDF"
    default_name, single = "document.pdf", True
    extensions = documents.OFFICE_TYPES
    hint = "Word, Excel and PowerPoint files work."

    def convert(self, paths, output):
        documents.office_to_pdf(paths[0], output)


class SlidesPage(OfficePage):
    title = "PowerPoint to PDF"
    default_name, extensions = "slides.pdf", documents.SLIDE_TYPES
    hint = "Each slide becomes a page."


class CompressPage(ToolPage):
    title, action_text = "Compress PDF", "Compress PDF"
    default_name, single = "compressed.pdf", True
    hint = "PDFs that are mostly text may not get much smaller."

    def add_options(self):
        self.level = self.add_choice(
            "Compression", ["Balanced", "Smallest file", "Best quality"])

    def convert(self, paths, output):
        quality = (60, 35, 80)[self.level.currentIndex()]
        old, new = pdf_tools.compress(paths[0], output, quality)
        if new == old:
            return "This file could not be made any smaller."
        return f"{old / 1024:,.0f} KB to {new / 1024:,.0f} KB"


TOOLS = [
    ("images", "Images to PDF", "Turn pictures into a PDF", ImagesPage),
    ("merge", "Merge PDF", "Join several PDFs", MergePage),
    ("split", "Split PDF", "Extract selected pages", SplitPage),
    ("rotate", "Rotate PDF", "Fix sideways pages", RotatePage),
    ("images", "PDF to Images", "Save pages as pictures", PdfImagesPage),
    ("lock", "Protect PDF", "Add a password", ProtectPage),
    ("unlock", "Unlock PDF", "Remove a known password", UnlockPage),
    ("word", "PDF to Word", "Make a PDF editable", WordPage),
    ("slides", "PowerPoint to PDF", "Share slides anywhere", SlidesPage),
    ("office", "Office to PDF", "Word, Excel and more", OfficePage),
    ("compress", "Compress PDF", "Make files smaller", CompressPage),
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
    color = "#d32f2f" if ready else "#a5a8ba"
    picture.setPixmap(icon(icon_name, color).pixmap(34, 34))
    for child in (picture, label(name, "name"), label(detail, "muted")):
        child.setAttribute(Qt.WA_TransparentForMouseEvents)
        layout.addWidget(child)
    return widget


class MainWindow(QStackedWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(str(ASSETS / "logo.svg")))
        self.resize(960, 680)

        home = QWidget()
        layout = QVBoxLayout(home)
        layout.setContentsMargins(40, 32, 40, 32)
        header = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(QIcon(str(ASSETS / "logo.svg")).pixmap(48, 48))
        header.addWidget(logo)
        header.addWidget(QLabel(APP_NAME, objectName="brand"))
        header.addStretch()
        layout.addLayout(header)
        layout.addWidget(label(
            "Your files stay on your computer. Choose a tool.", "muted"))
        grid = QGridLayout()
        grid.setSpacing(16)
        for column in range(4):
            grid.setColumnStretch(column, 1)
        self.addWidget(home)
        self.pages = {}
        for index, (icon_name, name, detail, page_class) in enumerate(TOOLS):
            tile = card(icon_name, name, detail, True)
            grid.addWidget(tile, index // 4, index % 4)
            page = self.pages[name] = page_class()
            self.addWidget(page)
            page.go_home.connect(lambda: self.setCurrentIndex(0))
            tile.clicked.connect(
                lambda _=False, p=page: self.setCurrentWidget(p))
        layout.addSpacing(24)
        layout.addLayout(grid)
        layout.addStretch()

    def closeEvent(self, event):
        if any(page.worker for page in self.pages.values()):
            event.ignore()  # wait for the conversion to finish
        else:
            event.accept()


def load_font(app):
    for file in ASSETS.glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(file))
    app.setFont(QFont("Atkinson Hyperlegible"))


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    load_font(app)
    app.setStyleSheet(STYLE)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
