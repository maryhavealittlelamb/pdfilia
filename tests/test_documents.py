import pytest
from docx import Document
from PIL import Image
from pypdf import PdfReader

from converters import documents, pdf_tools
from converters.images_to_pdf import images_to_pdf


@pytest.mark.skipif(not documents.find_office(), reason="needs LibreOffice")
def test_word_to_pdf_and_back(tmp_path):
    source = Document()
    source.add_paragraph("Hello from the converter")
    source.save(tmp_path / "a.docx")
    pdf = documents.office_to_pdf(tmp_path / "a.docx", tmp_path / "b.pdf")
    assert "Hello" in PdfReader(pdf).pages[0].extract_text()
    word = documents.pdf_to_word(pdf, tmp_path / "c.docx")
    assert "Hello" in " ".join(p.text for p in Document(word).paragraphs)


def test_compress_shrinks_a_photo(tmp_path):
    Image.effect_noise((800, 800), 60).convert("RGB").save(
        tmp_path / "n.jpg", quality=100)
    pdf = images_to_pdf([tmp_path / "n.jpg"], tmp_path / "big.pdf")
    old, new = pdf_tools.compress(pdf, tmp_path / "small.pdf")
    assert new < old
    assert len(PdfReader(tmp_path / "small.pdf").pages) == 1
