import pytest
from PIL import Image
from pypdf import PdfReader

from converters import pdf_tools
from converters.images_to_pdf import images_to_pdf


@pytest.fixture
def two_pages(tmp_path):
    images = []
    for name in ("a.png", "b.png"):
        Image.new("RGB", (100, 60), "red").save(tmp_path / name)
        images.append(tmp_path / name)
    return images_to_pdf(images, tmp_path / "two.pdf")


def count(path):
    return len(PdfReader(path).pages)


def test_merge_split_rotate(tmp_path, two_pages):
    merged = pdf_tools.merge([two_pages, two_pages], tmp_path / "m.pdf")
    assert count(merged) == 4
    assert count(pdf_tools.extract(merged, "1-2, 4", tmp_path / "s.pdf")) == 3
    turned = pdf_tools.rotate(two_pages, 90, tmp_path / "r.pdf")
    assert PdfReader(turned).pages[0].rotation == 90


@pytest.mark.parametrize("text", ["0", "3", "2-1", "abc", "1-"])
def test_bad_page_ranges(text):
    with pytest.raises(ValueError):
        pdf_tools.parse_pages(text, 2)


@pytest.mark.parametrize("size", ["Fit to image", "A4", "Letter", "Legal"])
@pytest.mark.parametrize("orientation", ["Auto", "Portrait", "Landscape"])
@pytest.mark.parametrize("margin", ["None", "Small", "Large"])
def test_page_options(tmp_path, size, orientation, margin):
    image = tmp_path / "wide.png"
    Image.new("RGB", (200, 100), "blue").save(image)
    out = images_to_pdf([image], tmp_path / "o.pdf", size, orientation, margin)
    box = PdfReader(out).pages[0].mediabox
    if size != "Fit to image":  # the image is wide, so Auto gives landscape
        assert (box.width > box.height) == (orientation != "Portrait")
