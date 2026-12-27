"""PDF to Word, and Office files to PDF."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

OFFICE_TYPES = (".doc", ".docx", ".odt", ".rtf", ".xls", ".xlsx", ".ods",
                ".ppt", ".pptx", ".odp")
SLIDE_TYPES = (".ppt", ".pptx", ".odp")


def pdf_to_word(path, output) -> Path:
    from pdf2docx import Converter  # slow to import, so load on demand

    converter = Converter(str(path))
    try:
        converter.convert(str(output))
    finally:
        converter.close()
    return Path(output)


def find_office():
    """Locate LibreOffice, which does the Office to PDF conversion."""
    found = shutil.which("soffice") or shutil.which("libreoffice")
    if found:
        return found
    places = [Path("/Applications/LibreOffice.app/Contents/MacOS/soffice")]
    for variable in ("PROGRAMFILES", "PROGRAMFILES(X86)"):
        if os.environ.get(variable):
            places.append(Path(os.environ[variable])
                          / "LibreOffice" / "program" / "soffice.exe")
    return next((str(p) for p in places if p.exists()), None)


def office_to_pdf(path, output) -> Path:
    office = find_office()
    if not office:
        raise RuntimeError(
            "LibreOffice is needed for this tool. Install it free from "
            "libreoffice.org, then try again.")
    with tempfile.TemporaryDirectory() as temp:
        # A separate profile lets this run while LibreOffice is already open.
        profile = (Path(temp) / "profile").as_uri()
        subprocess.run(
            [office, f"-env:UserInstallation={profile}", "--headless",
             "--convert-to", "pdf", "--outdir", temp, str(Path(path).resolve())],
            check=True, capture_output=True, timeout=180)
        result = Path(temp) / (Path(path).stem + ".pdf")
        if not result.exists():
            raise RuntimeError("LibreOffice could not convert this file.")
        shutil.move(result, output)
    return Path(output)
