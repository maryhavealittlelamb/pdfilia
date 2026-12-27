import pytest
from PIL import Image
from pypdf import PdfReader

from converters.images_to_pdf import images_to_pdf


def test_makes_one_page_per_image(tmp_path):
    jpg, png = tmp_path / "a.jpg", tmp_path / "b.png"
    Image.new("RGB", (100, 80), "red").save(jpg)
    Image.new("RGBA", (60, 90), (0, 0, 255, 128)).save(png)
    output = images_to_pdf([jpg, png], tmp_path / "out.pdf")
    assert len(PdfReader(output).pages) == 2


def test_rejects_empty_list(tmp_path):
    with pytest.raises(ValueError):
        images_to_pdf([], tmp_path / "out.pdf")
