"""Ingest the four PulseAtlas "spokes" into Pinecone.

Each folder under data/ is chunked, embedded, and upserted into its own
namespace inside the single "pulseatlas-docs" index:

    data/ifs_docs/        -> namespace "ifs_docs"
    data/science_blog/    -> namespace "science_blog"
    data/oscillation/     -> namespace "oscillation"
    data/accountability/  -> namespace "accountability"

Usage:
    uv run python scripts/ingest.py                # ingest all four spokes
    uv run python scripts/ingest.py --spoke ifs_docs
    uv run python scripts/ingest.py --dry-run       # chunk only, skip API calls
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.documents import Document

from app.embeddings import get_embeddings
from app.ingestion import chunk_documents, get_or_create_index, upsert_chunks

BACKEND_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = BACKEND_ROOT / "data"

SPOKES = ["ifs_docs", "science_blog", "oscillation", "accountability"]
SOURCE_EXTENSIONS = {".md", ".markdown", ".txt", ".pdf"}


def load_pdf_pages(path: Path, spoke: str, spoke_dir: Path) -> list[Document]:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    source = str(path.relative_to(spoke_dir))
    docs = []
    for page_num, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if not text.strip():
            continue
        docs.append(
            Document(
                page_content=text,
                metadata={"source": source, "spoke": spoke, "page": page_num},
            )
        )
    return docs


def load_spoke_documents(spoke: str) -> list[Document]:
    spoke_dir = DATA_DIR / spoke
    docs: list[Document] = []
    for path in sorted(spoke_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in SOURCE_EXTENSIONS:
            continue
        if path.suffix.lower() == ".pdf":
            docs.extend(load_pdf_pages(path, spoke, spoke_dir))
            continue
        text = path.read_text(encoding="utf-8")
        if not text.strip():
            continue
        docs.append(
            Document(
                page_content=text,
                metadata={"source": str(path.relative_to(spoke_dir)), "spoke": spoke},
            )
        )
    return docs


def ingest_spoke(spoke: str, index, embeddings, dry_run: bool) -> None:
    docs = load_spoke_documents(spoke)
    if not docs:
        print(f"[{spoke}] no source files found in data/{spoke}/, skipping")
        return

    chunks = chunk_documents(docs)
    print(f"[{spoke}] {len(docs)} page/file segment(s) -> {len(chunks)} chunk(s)")

    if dry_run:
        return

    upsert_chunks(spoke, chunks, index, embeddings)
    print(f"[{spoke}] upserted {len(chunks)} chunk(s) into namespace '{spoke}'")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest PulseAtlas spokes into Pinecone")
    parser.add_argument("--spoke", choices=SPOKES, help="Ingest a single spoke (default: all)")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Chunk documents and print counts only; skip embedding/Pinecone calls",
    )
    args = parser.parse_args()

    load_dotenv(BACKEND_ROOT / ".env")

    spokes = [args.spoke] if args.spoke else SPOKES

    index = None
    embeddings = None
    if not args.dry_run:
        from pinecone import Pinecone

        setup = get_embeddings()
        embeddings = setup.embeddings
        print(f"Embedding provider: {setup.provider} ({setup.model}, dim={setup.dim})")

        pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])
        cloud = os.environ.get("PINECONE_CLOUD", "aws")
        region = os.environ.get("PINECONE_REGION", "us-east-1")
        index = get_or_create_index(pc, cloud, region, setup.dim)

    for spoke in spokes:
        ingest_spoke(spoke, index, embeddings, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
