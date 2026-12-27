# PDF Converter

A desktop file converter built with Python and PySide6.

## Features
- Combine images (PNG, JPG, BMP, GIF, TIFF) into one PDF
- Page size, orientation and margin options
- Merge, split and rotate PDFs
- Drag and drop, with drag to reorder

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
- [x] Images to PDF
- [x] Merge, split and rotate
- [ ] Office files to PDF
- [ ] PDF to Word and images
- [ ] OCR, compression, batch conversion

## License
MIT
