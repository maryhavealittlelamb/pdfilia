"""Combine images into a single PDF, one image per page."""
import io
from pathlib import Path

import img2pdf
from PIL import Image, ImageOps

SUPPORTED = (".png", ".jpg", ".jpeg", ".bmp", ".gif", ".tif", ".tiff")


def _prepare(path: Path) -> bytes:
    """Return image bytes that img2pdf accepts."""
    with Image.open(path) as img:
        # Ordinary JPEGs are embedded as they are, so no quality is lost.
        if img.format == "JPEG" and img.mode in ("RGB", "L"):
            if img.getexif().get(274, 1) in (1, 3, 6, 8):  # EXIF orientation
                return path.read_bytes()

        # Everything else: fix rotation and replace transparency with white.
        # Only the first frame of animated or multi-page images is used.
        fixed = ImageOps.exif_transpose(img).convert("RGBA")
        page = Image.new("RGB", fixed.size, "white")
        page.paste(fixed, mask=fixed.getchannel("A"))
        buffer = io.BytesIO()
        page.save(buffer, format="PNG")
        return buffer.getvalue()


PAGE_SIZES = {"A4": (210, 297), "Letter": (215.9, 279.4),
              "Legal": (215.9, 355.6)}
MARGINS = {"None": 0, "Small": 8, "Large": 20}  # millimetres


def _layout(page_size, orientation, margin):
    border = img2pdf.mm_to_pt(MARGINS[margin])
    pagesize = None  # page follows the image size
    if page_size in PAGE_SIZES:
        width, height = map(img2pdf.mm_to_pt, PAGE_SIZES[page_size])
        if orientation == "Landscape":
            width, height = height, width
        pagesize = (width, height)
    return img2pdf.get_layout_fun(
        pagesize=pagesize,
        border=(border, border) if border else None,
        fit=img2pdf.FitMode.into,
        auto_orient=pagesize is not None and orientation == "Auto")


def images_to_pdf(image_paths, output_path, page_size="Fit to image",
                  orientation="Auto", margin="None") -> Path:
    if not image_paths:
        raise ValueError("Add at least one image.")
    pages = [_prepare(Path(p)) for p in image_paths]
    data = img2pdf.convert(
        pages, rotation=img2pdf.Rotation.ifvalid,
        layout_fun=_layout(page_size, orientation, margin))
    output = Path(output_path)
    output.write_bytes(data)
    return output
