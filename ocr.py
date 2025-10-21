from __future__ import annotations

import os
from typing import List

from PIL import Image, ImageOps
import pytesseract
import fitz  # PyMuPDF

from dotenv import load_dotenv
load_dotenv()


def _binarize(image: Image.Image) -> Image.Image:
    grayscale = image.convert("L")
    # Simple adaptive-like threshold via histogram midpoint
    histogram = grayscale.histogram()
    total_pixels = sum(histogram)
    cumulative = 0
    threshold = 128
    for value, count in enumerate(histogram):
        cumulative += count
        if cumulative >= total_pixels // 2:
            threshold = value
            break
    return grayscale.point(lambda p: 255 if p > threshold else 0, mode="1")


def _ocr_pil_image(image: Image.Image, lang: str = "eng") -> str:
    preprocessed = _binarize(image)
    # Use LSTM OCR engine with a layout suited for text blocks
    config = "--oem 1 --psm 6"
    text = pytesseract.image_to_string(preprocessed, lang=lang, config=config)
    return text.strip()


def image_to_text(image_path: str, lang: str = "eng") -> str:
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")

    with Image.open(image_path) as img:
        img = ImageOps.exif_transpose(img)
        return _ocr_pil_image(img, lang=lang)


def images_to_texts(image_paths: List[str], lang: str = "eng") -> List[str]:
    results: List[str] = []
    for path in image_paths:
        results.append(image_to_text(path, lang=lang))
    return results


def pdf_pages_to_texts(pdf_path: str, lang: str = "eng") -> List[str]:
    """Extract text for each page in a PDF. Uses direct text extraction first,
    and falls back to OCR on a rasterized page when needed (for scanned PDFs).
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    doc = fitz.open(pdf_path)
    page_texts: List[str] = []
    try:
        for page_index in range(doc.page_count):
            page = doc.load_page(page_index)
            text = page.get_text("text").strip()
            # Heuristic: if little to no text, try OCR on rendered page
            if len(text) < 25:
                pix = page.get_pixmap(dpi=300, alpha=False)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                text = _ocr_pil_image(img, lang=lang)
            page_texts.append(text)
    finally:
        doc.close()
    return page_texts


def pdf_to_text(pdf_path: str, lang: str = "eng") -> str:
    pages = pdf_pages_to_texts(pdf_path, lang=lang)
    return "\n\n".join(pages).strip()

