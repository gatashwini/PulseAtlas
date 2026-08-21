"""Shared embedding-provider selection, used by both ingestion and retrieval.

Swap EMBEDDING_PROVIDER in .env between "openai" and "huggingface" as keys
change. Whichever provider ingested the corpus MUST be the one used at query
time too -- vectors from different models/dimensions aren't comparable.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Protocol

EMBEDDING_PROVIDERS = {
    "openai": {"model": "text-embedding-3-small", "dim": 1536},
    "huggingface": {"model": "BAAI/bge-small-en-v1.5", "dim": 384},
}


class Embeddings(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...
    def embed_query(self, text: str) -> list[float]: ...


class HuggingFaceEmbeddings:
    """Minimal embed_documents()/embed_query() wrapper around the HF Inference API.

    Sentence-transformers models (like bge-small) return one pooled vector per
    input via the feature-extraction task, but fall back to mean-pooling here
    in case a model returns per-token vectors instead.
    """

    def __init__(self, model: str, api_key: str) -> None:
        from huggingface_hub import InferenceClient

        self.client = InferenceClient(model=model, token=api_key)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        import numpy as np

        vectors = []
        for text in texts:
            arr = np.array(self.client.feature_extraction(text))
            if arr.ndim == 2:
                arr = arr.mean(axis=0)
            vectors.append(arr.tolist())
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]


@dataclass
class EmbeddingSetup:
    embeddings: Embeddings
    provider: str
    model: str
    dim: int


def get_embeddings() -> EmbeddingSetup:
    provider = os.environ.get("EMBEDDING_PROVIDER", "openai").lower()
    if provider not in EMBEDDING_PROVIDERS:
        raise SystemExit(f"Unknown EMBEDDING_PROVIDER '{provider}', expected one of {list(EMBEDDING_PROVIDERS)}")

    model = os.environ.get("HF_EMBEDDING_MODEL") or EMBEDDING_PROVIDERS[provider]["model"]
    dim = EMBEDDING_PROVIDERS[provider]["dim"]

    if provider == "huggingface":
        embeddings: Embeddings = HuggingFaceEmbeddings(model=model, api_key=os.environ["HUGGINGFACE_API_KEY"])
    else:
        from langchain_openai import OpenAIEmbeddings

        embeddings = OpenAIEmbeddings(model=model)

    return EmbeddingSetup(embeddings=embeddings, provider=provider, model=model, dim=dim)
