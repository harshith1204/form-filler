from __future__ import annotations

import os
from dataclasses import dataclass
from typing import List, Optional, Tuple

import faiss  # type: ignore
import numpy as np


@dataclass
class Document:
    id: str
    text: str
    metadata: dict


class FaissVectorStore:
    def __init__(self, dim: int, store_path: str = ".faiss/index.bin"):
        self.dim = dim
        self.store_path = store_path
        self.index = faiss.IndexFlatIP(dim)
        self.vectors: Optional[np.ndarray] = None
        self.documents: List[Document] = []

    def add(self, embeddings: np.ndarray, documents: List[Document]) -> None:
        if embeddings.shape[1] != self.dim:
            raise ValueError(f"Embedding dim {embeddings.shape[1]} != index dim {self.dim}")
        if len(documents) != embeddings.shape[0]:
            raise ValueError("Number of documents must match number of embeddings")
        if self.vectors is None:
            self.vectors = embeddings
        else:
            self.vectors = np.vstack([self.vectors, embeddings])
        self.index.add(embeddings)
        self.documents.extend(documents)

    def search(self, query_vectors: np.ndarray, k: int = 5) -> List[List[Tuple[float, Document]]]:
        if self.vectors is None or self.index.ntotal == 0:
            return [[] for _ in range(query_vectors.shape[0])]
        scores, idxs = self.index.search(query_vectors, k)
        results: List[List[Tuple[float, Document]]] = []
        for q_i, row in enumerate(idxs):
            hits: List[Tuple[float, Document]] = []
            for rank, doc_idx in enumerate(row):
                if doc_idx == -1:
                    continue
                score = float(scores[q_i, rank])
                hits.append((score, self.documents[doc_idx]))
            results.append(hits)
        return results

    def save(self) -> None:
        os.makedirs(os.path.dirname(self.store_path), exist_ok=True)
        faiss.write_index(self.index, self.store_path)
        # persist docstore alongside index
        np.save(self.store_path + ".docs.npy", np.array([(d.id, d.text, d.metadata) for d in self.documents], dtype=object))

    def load(self) -> None:
        if not os.path.exists(self.store_path):
            return
        self.index = faiss.read_index(self.store_path)
        docs_path = self.store_path + ".docs.npy"
        if os.path.exists(docs_path):
            arr = np.load(docs_path, allow_pickle=True)
            self.documents = [Document(id=str(r[0]), text=str(r[1]), metadata=dict(r[2])) for r in arr.tolist()]
        if self.index.ntotal > 0:
            # rebuild vectors from documents is not possible; we rely on index only
            self.vectors = np.zeros((self.index.ntotal, self.dim), dtype=np.float32)

