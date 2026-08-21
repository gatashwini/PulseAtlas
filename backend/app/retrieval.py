"""Namespace-scoped similarity search against the pulseatlas-docs Pinecone index."""

from __future__ import annotations

import os

from app.embeddings import get_embeddings

INDEX_NAME = "pulseatlas-docs"
TOP_K = 5

# Origin URLs for the handful of ingested PDFs that were actually downloaded
# from a real, citable source (see download_papers.py). Most ingested
# documents in this project are synthetic/generated examples with no real
# source URL, so this stays a lookup, not a requirement -- a citation falls
# back to just the filename when there's no known URL.
SOURCE_URLS = {
    "seas5_system_paper.pdf": "https://gmd.copernicus.org/articles/12/1087/2019/gmd-12-1087-2019.pdf",
    "seas5_user_guide.pdf": "https://www.ecmwf.int/sites/default/files/elibrary/2021/81237-seas5-user-guide_1.pdf",
    "aifs_data_driven_forecasting_system.pdf": "https://arxiv.org/pdf/2406.01465",
    "marine_heatwave_predictability_seas5.pdf": "https://os.copernicus.org/articles/20/265/2024/os-20-265-2024.pdf",
}

_index = None


def get_index():
    global _index
    if _index is None:
        from pinecone import Pinecone

        pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])
        _index = pc.Index(INDEX_NAME)
    return _index


def search_namespace(namespace: str, query: str, top_k: int = TOP_K) -> tuple[str, float]:
    """Embed `query`, search `namespace`, return (formatted results, best score)."""
    setup = get_embeddings()
    vector = setup.embeddings.embed_documents([query])[0]

    result = get_index().query(vector=vector, namespace=namespace, top_k=top_k, include_metadata=True)
    matches = result.get("matches", []) if isinstance(result, dict) else result.matches

    if not matches:
        return "No matching documents found in this namespace.", 0.0

    best_score = 0.0
    blocks = []
    for match in matches:
        score = float(match["score"] if isinstance(match, dict) else match.score)
        meta = match["metadata"] if isinstance(match, dict) else match.metadata
        best_score = max(best_score, score)

        source = meta.get("source", "unknown")
        page = meta.get("page")
        # source is stored as a path relative to its spoke dir (e.g.
        # "papers/seas5_system_paper.pdf"), but SOURCE_URLS is keyed by
        # bare filename -- match on the basename, not the full path.
        url = SOURCE_URLS.get(os.path.basename(source))
        location = f"{source}" + (f", p.{page}" if page else "") + (f", {url}" if url else "")
        text = meta.get("text", "")
        blocks.append(f"[score={score:.3f}] ({location})\n{text}")

    formatted = f"Best match similarity: {best_score:.3f}\n\n" + "\n\n---\n\n".join(blocks)
    return formatted, best_score
