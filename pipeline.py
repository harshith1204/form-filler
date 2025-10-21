from __future__ import annotations

import os
import uuid
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Tuple

import numpy as np
from dotenv import load_dotenv
load_dotenv()
from .ocr import image_to_text
from .embeddings import EmbeddingModel
from .vectorstore import Document, FaissVectorStore
from .groq_client import GroqJSONClient


@dataclass
class OCRChunk:
    id: str
    text: str
    metadata: Dict[str, Any]


def _split_text(text: str, max_chars: int = 800) -> List[str]:
    chunks: List[str] = []
    buf: List[str] = []
    current = 0
    for line in text.splitlines():
        if current + len(line) + 1 > max_chars:
            chunks.append("\n".join(buf).strip())
            buf = [line]
            current = len(line)
        else:
            buf.append(line)
            current += len(line) + 1
    if buf:
        chunks.append("\n".join(buf).strip())
    return [c for c in chunks if c]


class OcrRagPipeline:
    def __init__(self, index_path: str = ".faiss/index.bin"):
        load_dotenv()
        self.embedding = EmbeddingModel()
        # build a temp vector to discover dim lazily
        test_vec = self.embedding.embed(["hello world"])  # shape (1, d)
        dim = int(test_vec.shape[1])
        self.store = FaissVectorStore(dim=dim, store_path=index_path)
        self.store.load()
        self.llm = GroqJSONClient()

    def index_images(self, image_paths: List[str], lang: str | None = None) -> List[Document]:
        lang_code = lang or os.getenv("OCR_LANG", "eng")
        documents: List[Document] = []
        texts: List[str] = []
        for path in image_paths:
            raw = image_to_text(path, lang=lang_code)
            for chunk in _split_text(raw):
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

    def query(self, question: str, k: int = 5) -> List[Tuple[float, Document]]:
        q_vec = self.embedding.embed([question])
        results = self.store.search(q_vec, k=k)[0]
        return results

    def extract_structured(self, schema: Dict[str, Any], question: str | None = None, k: int = 6) -> Dict[str, Any]:
        if question is None:
            question = "Extract the fields in the schema."
        hits = self.query(question, k=k)
        context = "\n\n".join([d.text for _, d in hits])
        return self.llm.extract_json(context, schema)

