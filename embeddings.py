from __future__ import annotations

import os
from typing import List

import numpy as np
from fastembed import TextEmbedding

from dotenv import load_dotenv
load_dotenv()

class EmbeddingModel:
    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or os.getenv("FASTEMBED_MODEL", "BAAI/bge-small-en-v1.5")
        self._model = TextEmbedding(model_name=self.model_name)

    @staticmethod
    def _l2_normalize(vectors: np.ndarray) -> np.ndarray:
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return vectors / norms

    def embed(self, texts: List[str]) -> np.ndarray:
        # fastembed returns a generator of lists
        embeddings = list(self._model.embed(texts))
        arr = np.array(embeddings, dtype=np.float32)
        return self._l2_normalize(arr)

