from __future__ import annotations

import os
import uuid
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Tuple

import numpy as np
from dotenv import load_dotenv
load_dotenv()
from ocr import image_to_text, pdf_pages_to_texts
from embeddings import EmbeddingModel
from vectorstore import Document, FaissVectorStore
from groq_client import GroqJSONClient


@dataclass
class OCRChunk:
    id: str
    text: str
    metadata: Dict[str, Any]


def _merge_splits(splits: List[str], separator: str, chunk_size: int, chunk_overlap: int) -> List[str]:
    chunks: List[str] = []
    current: List[str] = []
    current_len = 0
    sep_len = len(separator)

    def flush_current() -> None:
        nonlocal current, current_len
        if not current:
            return
        chunk_text = separator.join(current).strip()
        if chunk_text:
            chunks.append(chunk_text)
        current = []
        current_len = 0

    for part in splits:
        part_len = len(part)
        added_len = part_len if current_len == 0 else current_len + sep_len + part_len
        if added_len > chunk_size and current:
            flush_current()
            # Overlap by characters from the last chunk
            if chunk_overlap > 0 and chunks:
                overlap_text = chunks[-1][-chunk_overlap:]
                if overlap_text:
                    current = [overlap_text]
                    current_len = len(overlap_text)
        current.append(part)
        current_len = len(separator.join(current))

    flush_current()
    return chunks


def recursive_split_text(
    text: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
    separators: List[str] | None = None,
) -> List[str]:
    if separators is None:
        separators = ["\n\n", "\n", " ", ""]

    # Start with the full text as a single segment
    segments: List[str] = [text]

    for sep in separators:
        next_segments: List[str] = []
        for seg in segments:
            if len(seg) <= chunk_size:
                next_segments.append(seg)
                continue
            parts = seg.split(sep) if sep != "" else list(seg)
            merged = _merge_splits(parts, sep, chunk_size, chunk_overlap)
            next_segments.extend(merged)
        segments = next_segments

    # Final pass to enforce maximum size with overlap across segment boundaries
    final_chunks: List[str] = []
    buffer: str = ""
    for seg in segments:
        if not buffer:
            buffer = seg
            continue
        if len(buffer) + 1 + len(seg) <= chunk_size:
            buffer = buffer + "\n" + seg
        else:
            final_chunks.append(buffer.strip())
            if chunk_overlap > 0:
                buffer = buffer[-chunk_overlap:] + "\n" + seg
            else:
                buffer = seg
    if buffer:
        final_chunks.append(buffer.strip())

    return [c for c in final_chunks if c]


class OcrRagPipeline:
    def __init__(self, index_path: str = ".faiss/index.bin"):
        load_dotenv()
        self.embedding = EmbeddingModel()
        # build a temp vector to discover dim lazily
        test_vec = self.embedding.embed(["hello world"])  # shape (1, d)
        dim = int(test_vec.shape[1])
        self.store = FaissVectorStore(dim=dim, store_path=index_path)
        self.store.load()

    def index_images(self, image_paths: List[str], lang: str | None = None) -> List[Document]:
        lang_code = lang or os.getenv("OCR_LANG", "eng")
        documents: List[Document] = []
        texts: List[str] = []
        for path in image_paths:
            raw = image_to_text(path, lang=lang_code)
            for chunk in recursive_split_text(raw):
                doc = Document(
                    id=str(uuid.uuid4()),
                    text=chunk,
                    metadata={"source": path},
                )
                documents.append(doc)
                texts.append(chunk)
        if not texts:
            return []
        vectors = self.embedding.embed(texts)
        self.store.add(vectors, documents)
        self.store.save()
        return documents

    def index_pdfs(self, pdf_paths: List[str], lang: str | None = None) -> List[Document]:
        lang_code = lang or os.getenv("OCR_LANG", "eng")
        documents: List[Document] = []
        texts: List[str] = []
        for path in pdf_paths:
            page_texts = pdf_pages_to_texts(path, lang=lang_code)
            for page_number, page_text in enumerate(page_texts, start=1):
                for chunk in recursive_split_text(page_text):
                    doc = Document(
                        id=str(uuid.uuid4()),
                        text=chunk,
                        metadata={"source": path, "page": page_number},
                    )
                    documents.append(doc)
                    texts.append(chunk)
        if not texts:
            return []
        vectors = self.embedding.embed(texts)
        self.store.add(vectors, documents)
        self.store.save()
        return documents

    def query(self, question: str, k: int = 5) -> List[Tuple[float, Document]]:
        q_vec = self.embedding.embed([question])
        results = self.store.search(q_vec, k=k)[0]
        return results

    def extract_structured(self, schema: Dict[str, Any], question: str | None = None, k: int = 6) -> Dict[str, Any]:
        if question is None:
            question = "Extract the fields in the schema."
        hits = self.query(question, k=k)
        context = "\n\n".join([d.text for _, d in hits])
        llm = GroqJSONClient()
        return llm.extract_json(context, schema)

