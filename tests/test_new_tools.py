import pytest
from PIL import Image
from pypdf import PdfReader

from converters import pdf_tools
from converters.images_to_pdf import images_to_pdf


@pytest.fixture
def sample(tmp_path):
    Image.new("RGB", (100, 140), "red").save(tmp_path / "a.png")
    return images_to_pdf([tmp_path / "a.png"] * 2, tmp_path / "in.pdf")


def test_protect_and_unlock(tmp_path, sample):
    locked = pdf_tools.protect(sample, "s3cret", tmp_path / "l.pdf")
    assert PdfReader(locked).is_encrypted
    with pytest.raises(ValueError):
        pdf_tools.unlock(locked, "wrong", tmp_path / "x.pdf")
    opened = pdf_tools.unlock(locked, "s3cret", tmp_path / "o.pdf")
    assert not PdfReader(opened).is_encrypted
    assert len(PdfReader(opened).pages) == 2


def test_pdf_to_images(tmp_path, sample):
    from previews import pdf_to_images

    assert pdf_to_images(sample, tmp_path / "out", "jpg") == 2
    with Image.open(tmp_path / "out" / "in_page1.jpg") as image:
        assert image.getpixel((5, 5))[0] > 200
