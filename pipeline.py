from __future__ import annotations

import os
import re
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


def _split_text(text: str) -> List[str]:
    """
    Sentence-aware overlapping chunking tuned for embeddings.

    Environment variables:
      - CHUNK_MAX_CHARS (default: 1000)
      - CHUNK_OVERLAP_CHARS (default: 200)
    """
    max_chars = int(os.getenv("CHUNK_MAX_CHARS", "1000"))
    overlap_chars = int(os.getenv("CHUNK_OVERLAP_CHARS", "200"))

    # Normalize weird whitespace while preserving paragraph breaks
    normalized = text.replace("\r", "")
    # collapse 3+ newlines to 2 to mark paragraphs
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    # turn single newlines into spaces to avoid mid-line hard breaks
    normalized = re.sub(r"(?<!\n)\n(?!\n)", " ", normalized)
    normalized = re.sub(r"[\t\f\v]+", " ", normalized)
    normalized = re.sub(r"  +", " ", normalized)
    normalized = normalized.strip()

    # Split into sentences (simple heuristic)
    # Keep delimiters by splitting on boundary after punctuation + space/newline
    sentences = re.split(r"(?<=[\.\!\?…])\s+", normalized)
    sentences = [s.strip() for s in sentences if s and s.strip()]

    chunks: List[str] = []
    current_sentences: List[str] = []
    current_len = 0

    def flush_current() -> None:
        nonlocal current_sentences, current_len
        if not current_sentences:
            return
        chunk_text = " ".join(current_sentences).strip()
        if chunk_text:
            chunks.append(chunk_text)
        current_sentences = []
        current_len = 0

    def seed_with_overlap_from(last_chunk: str) -> None:
        nonlocal current_sentences, current_len
        if overlap_chars <= 0 or not last_chunk:
            return
        # Take tail portion by characters and re-split into short sentences
        tail = last_chunk[-overlap_chars:]
        tail = tail.lstrip()
        # Break tail roughly by sentence ends to avoid cutting words
        tail_sents = re.split(r"(?<=[\.\!\?…])\s+", tail)
        tail_sents = [s.strip() for s in tail_sents if s.strip()]
        if tail_sents:
            current_sentences = tail_sents
            current_len = sum(len(s) + 1 for s in current_sentences)

    for sent in sentences:
        if current_len + len(sent) + 1 > max_chars and current_sentences:
            # finalize previous chunk
            flush_current()
            # seed next with overlap from previous chunk
            seed_with_overlap_from(chunks[-1])
        current_sentences.append(sent)
        current_len += len(sent) + 1

    flush_current()
    # Filter empties
    return [c for c in chunks if c and c.strip()]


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

    def index_images(self, image_paths: List[str], lang: str | None = None, backend: str | None = None) -> List[Document]:
        lang_code = lang or os.getenv("OCR_LANG", "eng")
        documents: List[Document] = []
        texts: List[str] = []
        for path in image_paths:
            raw = image_to_text(path, lang=lang_code, backend=backend)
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

    def extract_structured(
        self, 
        schema: Dict[str, Any], 
        question: str | None = None, 
        k: int = 6,
        custom_instructions: str | None = None,
        use_full_context: bool = False,
    ) -> Dict[str, Any]:
        """Extract structured data using RAG-based context retrieval.
        
        Args:
            schema: JSON schema for extraction
            question: Query to find relevant chunks (default: generic extraction query)
            k: Number of top chunks to retrieve
            custom_instructions: Additional instructions for LLM
            use_full_context: If True, use all indexed text instead of top-k chunks
            
        Returns:
            Extracted structured data matching the schema
        """
        if question is None:
            question = "Extract the fields in the schema."
        
        if use_full_context:
            # Use all documents (for better coverage with savings schemes)
            context = "\n\n".join([d.text for d in self.store.documents])
        else:
            # Use RAG to get most relevant chunks
            hits = self.query(question, k=k)
            context = "\n\n".join([d.text for _, d in hits])
        
        return self.llm.extract_json(context, schema, custom_instructions)
    
    def extract_structured_multi_pass(
        self,
        schema: Dict[str, Any],
        field_categories: Dict[str, list] | None = None,
        custom_instructions: str | None = None,
    ) -> Dict[str, Any]:
        """Extract structured data using multiple targeted queries for better accuracy.
        
        This method queries different parts of the document for different field types,
        then merges the results for comprehensive extraction.
        
        Args:
            schema: JSON schema for extraction
            field_categories: Dict mapping category names to lists of field names
            custom_instructions: Additional instructions for LLM
            
        Returns:
            Merged extracted data from all passes
        """
        if not field_categories:
            # Single-pass extraction as fallback
            return self.extract_structured(
                schema, 
                use_full_context=True,
                custom_instructions=custom_instructions
            )
        
        merged_data = {}
        
        # Query strategies for different field types
        query_strategies = {
            "basic_info": "What is the scheme name, business name, and store information?",
            "financial_details": "What are the installment amounts, duration, and financial terms?",
            "configuration": "What are the redemption rules and eligible products?",
            "descriptions": "What is the plan description and overview?",
            "rules_and_procedures": "What are the redemption rules, foreclosure terms, and procedures?",
        }
        
        for category, fields in field_categories.items():
            # Create a focused schema for this category
            category_schema = {
                "type": "object",
                "properties": {
                    field: schema["properties"][field]
                    for field in fields
                    if field in schema["properties"]
                },
            }
            
            # Get relevant query or use default
            query = query_strategies.get(category, f"Extract {category} information")
            
            # Extract for this category
            category_data = self.extract_structured(
                category_schema,
                question=query,
                k=8,  # Higher k for better coverage
                custom_instructions=custom_instructions,
            )
            
            # Merge into results
            merged_data.update(category_data)
        
        return merged_data

