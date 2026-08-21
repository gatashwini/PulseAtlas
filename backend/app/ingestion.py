"""Shared chunk/embed/upsert primitives for the pulseatlas-docs Pinecone index.

Used by both scripts/ingest.py (bulk file ingestion) and the /ingest/text API
endpoint (single-document ingestion, e.g. from an n8n workflow), so the two
paths can never drift out of sync on chunk size, IDs, or batching.
"""

from __future__ import annotations

import hashlib
import os

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.embeddings import get_embeddings

INDEX_NAME = "pulseatlas-docs"

# Chunk sizing always uses the OpenAI tokenizer as a length proxy, regardless of
# which embedding provider is actually used -- it's just a consistent way to
# measure "~400 tokens", not tied to the embedding call itself.
CHUNK_SIZE_MODEL = "text-embedding-3-small"
CHUNK_SIZE_TOKENS = 400
CHUNK_OVERLAP_TOKENS = round(CHUNK_SIZE_TOKENS * 0.15)  # 15% overlap -> 60 tokens

EMBED_BATCH_SIZE = 100
UPSERT_BATCH_SIZE = 100


def chunk_documents(docs: list[Document]) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
        model_name=CHUNK_SIZE_MODEL,
        chunk_size=CHUNK_SIZE_TOKENS,
        chunk_overlap=CHUNK_OVERLAP_TOKENS,
    )
    return splitter.split_documents(docs)


def chunk_id(spoke: str, chunk: Document, index: int) -> str:
    source = chunk.metadata.get("source", "unknown")
    digest = hashlib.sha1(f"{source}:{index}".encode()).hexdigest()[:10]
    return f"{spoke}-{digest}"


def get_or_create_index(pc, cloud: str, region: str, dim: int):
    from pinecone import ServerlessSpec

    existing = {i["name"] for i in pc.list_indexes()}
    if INDEX_NAME not in existing:
        pc.create_index(
            name=INDEX_NAME,
            dimension=dim,
            metric="cosine",
            spec=ServerlessSpec(cloud=cloud, region=region),
        )
    return pc.Index(INDEX_NAME)


def get_index():
    from pinecone import Pinecone

    setup = get_embeddings()
    pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])
    cloud = os.environ.get("PINECONE_CLOUD", "aws")
    region = os.environ.get("PINECONE_REGION", "us-east-1")
    return get_or_create_index(pc, cloud, region, setup.dim)


def batched(items: list, size: int):
    for i in range(0, len(items), size):
        yield items[i : i + size]


def upsert_chunks(spoke: str, chunks: list[Document], index, embeddings) -> int:
    """Embeds and upserts already-chunked Documents into `spoke`'s namespace. Returns the count."""
    ids = [chunk_id(spoke, chunk, i) for i, chunk in enumerate(chunks)]
    for batch_chunks, batch_ids in zip(batched(chunks, EMBED_BATCH_SIZE), batched(ids, EMBED_BATCH_SIZE)):
        texts = [c.page_content for c in batch_chunks]
        vectors = embeddings.embed_documents(texts)
        records = [
            {"id": cid, "values": vector, "metadata": {**chunk.metadata, "text": chunk.page_content}}
            for cid, chunk, vector in zip(batch_ids, batch_chunks, vectors)
        ]
        for upsert_batch in batched(records, UPSERT_BATCH_SIZE):
            index.upsert(vectors=upsert_batch, namespace=spoke)
    return len(chunks)


def ingest_text(spoke: str, source: str, text: str) -> int:
    """Chunk, embed, and upsert one raw text document (e.g. an n8n-fetched blog post)."""
    doc = Document(page_content=text, metadata={"source": source, "spoke": spoke})
    chunks = chunk_documents([doc])
    setup = get_embeddings()
    index = get_index()
    return upsert_chunks(spoke, chunks, index, setup.embeddings)
