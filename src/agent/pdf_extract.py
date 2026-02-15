from pathlib import Path
import re
import pdfplumber

def _clean(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()

def extract_pdf_to_page_text(pdf_path: Path) -> list[tuple[int, str]]:
    """Return list of (page_number, text)."""
    pages: list[tuple[int, str]] = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            txt = page.extract_text() or ""
            pages.append((i, _clean(txt)))
    return pages

def ocr_needed_flags(pages: list[tuple[int, str]],
                     min_chars: int = 80,
                     min_alpha_ratio: float = 0.20) -> list[tuple[int, bool, int, float]]:
    """Return list of (page, needs_ocr, chars, alpha_ratio)."""
    def alpha_ratio(s: str) -> float:
        if not s:
            return 0.0
        letters = sum(ch.isalpha() for ch in s)
        non_ws = sum(not ch.isspace() for ch in s)
        return letters / non_ws if non_ws else 0.0

    out = []
    for p, t in pages:
        chars = len(t)
        ar = alpha_ratio(t)
        needs = (chars < min_chars) or (ar < min_alpha_ratio)
        out.append((p, needs, chars, ar))
    return out
