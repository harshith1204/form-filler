from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

import click
from dotenv import load_dotenv
load_dotenv()
from rich import print

from .pipeline import OcrRagPipeline


@click.group()
def cli() -> None:
    """OCR→RAG pipeline with FAISS and Groq."""


@cli.command()
@click.argument("images", nargs=-1, type=click.Path(exists=True, path_type=Path))
@click.option("--lang", default=None, help="Tesseract language code, default from OCR_LANG")
@click.option("--index", "index_path", default=".faiss/index.bin", show_default=True)
def index(images: tuple[Path, ...], lang: Optional[str], index_path: str) -> None:
    load_dotenv()
    pipeline = OcrRagPipeline(index_path=index_path)
    docs = pipeline.index_images([str(p) for p in images], lang=lang)
    print({"indexed": len(docs), "index_path": index_path})


@cli.command()
@click.argument("schema_file", type=click.Path(exists=True, path_type=Path))
@click.option("--question", default=None, help="Optional guidance for retrieval.")
@click.option("--index", "index_path", default=".faiss/index.bin", show_default=True)
@click.option("--pretty/--no-pretty", default=True)
def extract(schema_file: Path, question: Optional[str], index_path: str, pretty: bool) -> None:
    load_dotenv()
    pipeline = OcrRagPipeline(index_path=index_path)
    schema = json.loads(Path(schema_file).read_text())
    result = pipeline.extract_structured(schema=schema, question=question)
    if pretty:
        print_json = json.dumps(result, indent=2, ensure_ascii=False)
    else:
        print_json = json.dumps(result, separators=(",", ":"))
    print(print_json)


if __name__ == "__main__":
    cli()

