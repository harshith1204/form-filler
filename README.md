# OCR → RAG → Structured JSON

A minimal pipeline that:

- Uses lightweight open-source OCR (Tesseract via `pytesseract`) to extract text from images
- Embeds text with `fastembed` (BAAI/bge-* models)
- Stores vectors in a local FAISS index
- Uses Groq LLM to extract structured JSON per your schema (RAG-assisted)
- Provides a simple CLI to index images and extract structured data

## Setup

1. Python 3.10+
2. Install Tesseract OCR binary on your system (Linux):
   - Ubuntu/Debian: `sudo apt-get update && sudo apt-get install -y tesseract-ocr`
   - Optionally install language packs, e.g. `tesseract-ocr-eng`
3. Create and fill env:
   - Copy `.env.example` to `.env`
   - Set `GROQ_API_KEY`, optionally `GROQ_MODEL`, `FASTEMBED_MODEL`, `OCR_LANG`
4. Install deps:
   ```bash
   pip install -r requirements.txt
   ```

## CLI Usage

Index image files into the vector store:
```bash
python -m ocr_rag.cli index path/to/image1.png path/to/image2.jpg --lang eng --index .faiss/index.bin
```

Provide a JSON schema and extract structured data using RAG + Groq:
```bash
python -m ocr_rag.cli extract schema.json --index .faiss/index.bin --pretty
```

- `schema.json` example (adjust fields as needed):
```json
{
  "type": "object",
  "properties": {
    "invoice_number": {"type": "string"},
    "date": {"type": "string"},
    "total": {"type": "string"},
    "vendor": {"type": "string"}
  },
  "required": ["invoice_number", "total"]
}
```

Optional retrieval guidance:
```bash
python -m ocr_rag.cli extract schema.json --question "Extract invoice fields" --index .faiss/index.bin
```

## Notes
- This stores FAISS index at `.faiss/index.bin` and persists a sidecar `index.bin.docs.npy` for doc metadata.
- OCR quality depends on input quality; you can tweak Tesseract config in `ocr_rag/ocr.py`.
- Embeddings default to `BAAI/bge-small-en-v1.5` for speed; switch to `bge-base` for quality.
