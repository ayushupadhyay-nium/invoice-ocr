"""PDF word extraction with positional coordinates for layout-aware parsing."""
import io

import pdfplumber
import pytesseract
from pdf2image import convert_from_bytes

MIN_TEXT_CHARS = 50


def extract_positioned_words(file_bytes: bytes) -> tuple[list[dict], float]:
    """Return (words, page_width).

    Each word: {x0, y0, x1, y1, text, page, size}
    page_width: width of the widest page in points (or pixels for OCR).
    Falls back to Tesseract if the PDF contains no embedded text.
    """
    result = _pdfplumber_words(file_bytes)
    if result is not None:
        return result
    return _tesseract_words(file_bytes)


def _pdfplumber_words(file_bytes: bytes) -> tuple[list[dict], float] | None:
    words: list[dict] = []
    page_width = 0.0
    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page_num, page in enumerate(pdf.pages):
                page_width = max(page_width, float(page.width))
                raw = page.extract_words(
                    x_tolerance=3,
                    y_tolerance=3,
                    keep_blank_chars=False,
                    use_text_flow=False,
                    extra_attrs=["size"],
                )
                for w in raw:
                    words.append({
                        "x0": float(w["x0"]),
                        "y0": float(w["top"]),
                        "x1": float(w["x1"]),
                        "y1": float(w["bottom"]),
                        "text": w["text"],
                        "page": page_num,
                        "size": float(w.get("size") or 10),
                    })
    except Exception:
        return None

    total_text = " ".join(w["text"] for w in words).strip()
    if len(total_text) < MIN_TEXT_CHARS:
        return None
    return words, page_width


def _tesseract_words(file_bytes: bytes) -> tuple[list[dict], float]:
    try:
        images = convert_from_bytes(file_bytes, dpi=300)
    except Exception as exc:
        raise RuntimeError(f"PDF rendering failed: {exc}") from exc

    words: list[dict] = []
    page_width = 0.0
    for page_num, img in enumerate(images):
        gray = img.convert("L")
        page_width = max(page_width, float(img.width))
        data = pytesseract.image_to_data(
            gray, config="--psm 6", output_type=pytesseract.Output.DICT
        )
        for i in range(len(data["text"])):
            text = str(data["text"][i]).strip()
            conf = int(data["conf"][i])
            if not text or conf < 30:
                continue
            x0 = float(data["left"][i])
            y0 = float(data["top"][i])
            words.append({
                "x0": x0,
                "y0": y0,
                "x1": x0 + float(data["width"][i]),
                "y1": y0 + float(data["height"][i]),
                "text": text,
                "page": page_num,
                "size": 10.0,
            })
    return words, page_width
