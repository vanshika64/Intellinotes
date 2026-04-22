import time
import numpy as np
import faiss
from openai import OpenAI
from typing import List

EMBED_MODEL = "nvidia/llama-3.2-nemoretriever-300m-embed-v1"
_BATCH_SIZE = 8   # NVIDIA API recommended batch size
_MAX_RETRIES = 3


def _get_client(api_key: str) -> OpenAI:
    return OpenAI(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=api_key,
    )


def embed_texts(
    texts: List[str],
    api_key: str,
    input_type: str = "passage",
) -> np.ndarray:
    """
    Embed a list of texts using NVIDIA NemoRetriever 300M.

    Args:
        texts:      List of strings to embed.
        api_key:    NVIDIA API key.
        input_type: 'passage' for documents, 'query' for search queries.

    Returns:
        Float32 numpy array of shape (len(texts), embedding_dim).
    """
    client = _get_client(api_key)
    all_embeddings: List[List[float]] = []

    for batch_start in range(0, len(texts), _BATCH_SIZE):
        batch = texts[batch_start: batch_start + _BATCH_SIZE]

        for attempt in range(_MAX_RETRIES):
            try:
                response = client.embeddings.create(
                    input=batch,
                    model=EMBED_MODEL,
                    encoding_format="float",
                    extra_body={
                        "input_type": input_type,
                        "truncate": "END",
                    },
                )
                all_embeddings.extend(e.embedding for e in response.data)
                break
            except Exception as exc:
                if attempt == _MAX_RETRIES - 1:
                    raise RuntimeError(
                        f"Embedding failed after {_MAX_RETRIES} attempts: {exc}"
                    ) from exc
                time.sleep(2 ** attempt)  # exponential back-off

    return np.array(all_embeddings, dtype=np.float32)


def build_faiss_index(embeddings: np.ndarray) -> faiss.Index:
    """
    Build an inner-product FAISS index (cosine similarity after L2 normalization).
    """
    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)

    # Normalize so inner product == cosine similarity
    faiss.normalize_L2(embeddings)
    index.add(embeddings)
    return index


def search_similar_chunks(
    query: str,
    index: faiss.Index,
    chunks: List[str],
    api_key: str,
    k: int = 8,
) -> str:
    """
    Retrieve the top-k most relevant chunks for a given query string.
    Returns them joined with a visual separator, ready to inject into a prompt.
    """
    query_emb = embed_texts([query], api_key, input_type="query")
    faiss.normalize_L2(query_emb)

    k = min(k, len(chunks))
    _, indices = index.search(query_emb, k)

    relevant = [
        chunks[idx]
        for idx in indices[0]
        if 0 <= idx < len(chunks)
    ]
    return "\n\n---\n\n".join(relevant)
