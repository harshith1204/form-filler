from __future__ import annotations

import os
from typing import Dict, List, Optional

import numpy as np
from PIL import Image, ImageOps
import pytesseract

from dotenv import load_dotenv
load_dotenv()


# Cache of EasyOCR readers per language to avoid re-loading models repeatedly
_EASYOCR_READERS: Dict[str, object] = {}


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


def _ensure_easyocr(lang: str, gpu: bool) -> object:
    """Lazily import and construct an EasyOCR reader for the given language."""
    global _EASYOCR_READERS
    key = f"{lang}|gpu={int(gpu)}"
    if key in _EASYOCR_READERS:
        return _EASYOCR_READERS[key]
    try:
        import easyocr  # type: ignore
    except Exception as exc:  # pragma: no cover - optional dependency
        raise RuntimeError(
            "EasyOCR is not installed. Please add 'easyocr' to requirements and install dependencies."
        ) from exc
    reader = easyocr.Reader([lang], gpu=gpu)
    _EASYOCR_READERS[key] = reader
    return reader


def _map_lang_for_easyocr(lang: str) -> str:
    """Map Tesseract-like ISO codes to EasyOCR expected codes when they differ."""
    mapping = {
        "eng": "en",
        "spa": "es",
        "fra": "fr",
        "deu": "de",
        "hin": "hi",
    }
    return mapping.get(lang, lang)


def _resize_for_ocr(image: Image.Image, min_dim: int = 768, max_dim: int = 2400) -> Image.Image:
    """Resize keeping aspect ratio into a reasonable range for OCR models."""
    w, h = image.size
    shortest = min(w, h)
    longest = max(w, h)
    if shortest >= min_dim and longest <= max_dim:
        return image
    # Scale so that shortest side == min_dim but cap the longest at max_dim
    scale = min(min_dim / shortest, max_dim / longest)
    new_w = int(w * scale)
    new_h = int(h * scale)
    return image.resize((new_w, new_h))


def image_to_text(image_path: str, lang: str = "eng", backend: Optional[str] = None) -> str:
    """
    Run OCR with the selected backend.

    - backend: "easyocr" (default), "tesseract"
      Defaults to env OCR_BACKEND or "easyocr".
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")

    backend_choice = (backend or os.getenv("OCR_BACKEND", "easyocr")).lower()

    with Image.open(image_path) as img:
        img = ImageOps.exif_transpose(img)
        if backend_choice == "tesseract":
            # Light preprocessing tends to help Tesseract
            preprocessed = _binarize(_resize_for_ocr(img))
            config = "--psm 6"  # Assume a single uniform block of text
            text = pytesseract.image_to_string(preprocessed, lang=lang, config=config)
            return text.strip()

        if backend_choice == "easyocr":
            easyocr_lang = _map_lang_for_easyocr(lang)
            use_gpu = os.getenv("EASYOCR_GPU", "0") == "1"
            reader = _ensure_easyocr(easyocr_lang, gpu=use_gpu)
            # Resize to improve recognition on small images; keep RGB
            sized = _resize_for_ocr(img.convert("RGB"))
            np_img = np.array(sized)
            # Merge into paragraphs; returns list[str]
            lines = reader.readtext(np_img, detail=0, paragraph=True)
            return "\n".join([ln.strip() for ln in lines if ln and ln.strip()]).strip()

        # Fallback to tesseract if unknown backend
        preprocessed = _binarize(_resize_for_ocr(img))
        config = "--psm 6"
        text = pytesseract.image_to_string(preprocessed, lang=lang, config=config)
        return text.strip()


def images_to_texts(image_paths: List[str], lang: str = "eng", backend: Optional[str] = None) -> List[str]:
    results: List[str] = []
    for path in image_paths:
        results.append(image_to_text(path, lang=lang, backend=backend))
    return results

