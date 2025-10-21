from __future__ import annotations

import os
from typing import List

from PIL import Image, ImageOps
import pytesseract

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


def image_to_text(image_path: str, lang: str = "eng") -> str:
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")

    with Image.open(image_path) as img:
        img = ImageOps.exif_transpose(img)
        preprocessed = _binarize(img)
        config = "--psm 6"  # Assume a single uniform block of text
        text = pytesseract.image_to_string(preprocessed, lang=lang, config=config)
        return text.strip()


def images_to_texts(image_paths: List[str], lang: str = "eng") -> List[str]:
    results: List[str] = []
    for path in image_paths:
        results.append(image_to_text(path, lang=lang))
    return results

