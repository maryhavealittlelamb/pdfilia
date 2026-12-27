# PDFilia

A desktop file converter built with Python and PySide6.

![Home screen](docs/home.png)
![Page previews](docs/split.png)

## Features
- Page previews for Split and Rotate
- PDF to PNG or JPG images
- Add or remove a PDF password
- Images to PDF, with page size, orientation and margins
- Merge, split, rotate and compress PDFs
- PDF to Word
- PowerPoint, Word and Excel to PDF (needs LibreOffice)

## Run it
Requires Python 3.

    python -m venv .venv
    .venv\Scripts\activate          # Windows
    source .venv/bin/activate       # macOS / Linux
    pip install -r requirements.txt
    python app.py

## Tests
    pip install pytest
    python -m pytest

## Roadmap
- [ ] OCR for scanned PDFs
- [ ] Batch conversion

## License
MIT

The font is Atkinson Hyperlegible (SIL Open Font License, see assets/OFL.txt).
PDF to Word uses PyMuPDF, which is AGPL licensed.
