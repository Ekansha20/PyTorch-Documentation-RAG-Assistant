from functools import lru_cache
from pathlib import Path

import chromadb
import requests
from sentence_transformers import SentenceTransformer, CrossEncoder


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_DIR = str(PROJECT_ROOT / "data" / "chroma_db")

COLLECTION_NAME = "pytorch_docs"

EMBEDDING_MODEL = "all-MiniLM-L6-v2"
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

OLLAMA_URL = "http://localhost:11434/api/generate"
LLM_MODEL = "llama3.2:3b"

CANDIDATE_K = 10
TOP_K = 3

REQUEST_TIMEOUT = 120


# ============================================================
# CACHED MODELS AND DATABASE
# ============================================================

@lru_cache(maxsize=1)
def load_embedding_model():
    """Load the embedding model once per process."""
    return SentenceTransformer(EMBEDDING_MODEL)


@lru_cache(maxsize=1)
def load_collection():
    """
    Connect to the existing persistent ChromaDB collection.

    This function never creates, deletes, or rebuilds the collection.
    """
    client = chromadb.PersistentClient(path=DB_DIR)

    return client.get_collection(
        name=COLLECTION_NAME
    )


@lru_cache(maxsize=1)
def load_reranker():
    """Load the Cross-Encoder only when reranking is needed."""
    return CrossEncoder(RERANKER_MODEL)


# ============================================================
# QUERY REWRITING
# ============================================================

def rewrite_query(question):
    """
    Rewrite a question for documentation retrieval.

    Returns the original question if query rewriting fails.
    """

    question = (question or "").strip()

    if not question:
        return ""

    prompt = f"""
Rewrite the following question into one concise search query
for official PyTorch documentation.

Preserve:
- PyTorch API names
- Important technical terminology
- Error messages and relevant tensor operations
- The original meaning of the question

Do not answer the question.
Return only the rewritten search query.

Question:
{question}

Rewritten query:
"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": LLM_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.0,
                },
            },
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        payload = response.json()

        rewritten = payload.get(
            "response", ""
        ).strip()

        rewritten = rewritten.strip('"').strip("'").strip()

        if not rewritten:
            return question

        return rewritten

    except (
        requests.RequestException,
        ValueError,
        TypeError,
        AttributeError,
    ):
        # Query rewriting is an enhancement, not a requirement.
        return question


# ============================================================
# VECTOR RETRIEVAL
# ============================================================

def retrieve_candidates(query, candidate_k=CANDIDATE_K):
    """
    Retrieve candidate chunks from the existing ChromaDB collection.

    Returns a list of dictionaries containing:
        text
        source
        chunk_id
        distance
    """

    query = (query or "").strip()

    if not query:
        return []

    collection = load_collection()

    collection_size = collection.count()

    if collection_size == 0:
        return []

    result_count = min(
        max(1, int(candidate_k)),
        collection_size,
    )

    model = load_embedding_model()

    embedding = model.encode(
        query,
        normalize_embeddings=True,
    ).tolist()

    results = collection.query(
        query_embeddings=[embedding],
        n_results=result_count,
        include=[
            "documents",
            "metadatas",
            "distances",
        ],
    )

    documents = (
        results.get("documents") or [[]]
    )[0]

    metadatas = (
        results.get("metadatas") or [[]]
    )[0]

    distances = (
        results.get("distances") or [[]]
    )[0]

    candidates = []

    for index, document in enumerate(documents):

        if not isinstance(document, str) or not document.strip():
            continue

        metadata = (
            metadatas[index]
            if index < len(metadatas) and metadatas[index]
            else {}
        )

        distance = (
            distances[index]
            if index < len(distances)
            else None
        )

        candidates.append({
            "text": document,
            "source": metadata.get("source", "Unknown"),
            "chunk_id": metadata.get("chunk_id", "Unknown"),
            "distance": (
                float(distance)
                if distance is not None
                else None
            ),
        })

    return candidates


# ============================================================
# CROSS-ENCODER RERANKING
# ============================================================

def rerank_candidates(question, candidates):
    """
    Rerank retrieved chunks using a Cross-Encoder.

    Higher rerank scores indicate better relevance according
    to the Cross-Encoder. They are not probabilities.
    """

    question = (question or "").strip()

    if not candidates or not question:
        return list(candidates or [])

    try:
        reranker = load_reranker()

        pairs = [
            [question, candidate["text"]]
            for candidate in candidates
        ]

        scores = reranker.predict(pairs)

        ranked = []

        for candidate, score in zip(candidates, scores):
            item = candidate.copy()
            item["rerank_score"] = float(score)
            ranked.append(item)

        ranked.sort(
            key=lambda item: item["rerank_score"],
            reverse=True,
        )

        return ranked

    except Exception:
        # If the reranker cannot load or run, retain vector order.
        return list(candidates)


# ============================================================
# COMPLETE RETRIEVAL PIPELINE
# ============================================================

def retrieve_documents(question, top_k=TOP_K):
    """
    Main retrieval pipeline.

    Steps:
        1. Rewrite the query when possible.
        2. Retrieve candidates from ChromaDB.
        3. Rerank candidates when possible.
        4. Return the top results.

    Falls back to original-query vector retrieval when needed.
    """

    question = (question or "").strip()

    if not question:
        return []

    rewritten_query = rewrite_query(question)

    candidates = retrieve_candidates(
        rewritten_query or question
    )

    # If rewriting produced no useful results, retry the original.
    if not candidates and rewritten_query != question:
        candidates = retrieve_candidates(question)

    if not candidates:
        return []

    ranked = rerank_candidates(
        question,
        candidates,
    )

    result_count = max(1, int(top_k))

    return ranked[:result_count]


# ============================================================
# COMPARISON OF RETRIEVAL METHODS
# ============================================================

def run_retrieval_methods(question):
    """
    Compare four retrieval configurations.

    Preserves the result keys used by existing evaluation code:
        baseline
        query_rewriting
        reranking
        combined
    """

    question = (question or "").strip()

    if not question:
        raise ValueError("Please enter a question.")

    # Method 1: Original query + vector retrieval.
    baseline_candidates = retrieve_candidates(question)

    # Method 2: Rewritten query + vector retrieval.
    rewritten_query = rewrite_query(question)

    rewritten_candidates = retrieve_candidates(
        rewritten_query or question
    )

    if (
        not rewritten_candidates
        and rewritten_query != question
    ):
        rewritten_candidates = retrieve_candidates(question)

    # Method 3: Original query candidates + reranking.
    reranked_candidates = rerank_candidates(
        question,
        baseline_candidates,
    )

    # Method 4: Rewritten query candidates + reranking.
    combined_candidates = rerank_candidates(
        question,
        rewritten_candidates,
    )

    # If the combined method has no results, retain baseline results.
    if not combined_candidates:
        combined_candidates = reranked_candidates

    return {
        "original_query": question,
        "rewritten_query": rewritten_query or question,

        "baseline": baseline_candidates[:TOP_K],

        "query_rewriting": rewritten_candidates[:TOP_K],

        "reranking": reranked_candidates[:TOP_K],

        "combined": combined_candidates[:TOP_K],
    }


# ============================================================
# DISPLAY RESULTS
# ============================================================

def print_results(results):

    print("\nOriginal question:")
    print(results["original_query"])

    print("\nRewritten query:")
    print(results["rewritten_query"])

    methods = (
        "baseline",
        "query_rewriting",
        "reranking",
        "combined",
    )

    for method in methods:

        print(f"\n===== {method.upper()} =====")

        items = results.get(method, [])

        if not items:
            print("No documents retrieved.")
            continue

        for rank, item in enumerate(items, start=1):

            print(f"\nRank: {rank}")
            print(f"Source: {item.get('source', 'Unknown')}")
            print(f"Chunk: {item.get('chunk_id', 'Unknown')}")

            if "rerank_score" in item:
                print(
                    "Rerank score:",
                    f"{item['rerank_score']:.4f}",
                )

            if item.get("distance") is not None:
                print(
                    "Vector distance:",
                    f"{item['distance']:.4f}",
                )

            print("Text:")
            print(item.get("text", "")[:500])

            print("-" * 50)


# ============================================================
# COMMAND-LINE TEST
# ============================================================

if __name__ == "__main__":

    print("PyTorch Knowledge Studio - Retrieval Test")
    print("-----------------------------------------")

    question = input(
        "Enter a PyTorch documentation question: "
    ).strip()

    if not question:
        print("No question entered.")

    else:
        try:
            results = run_retrieval_methods(question)
            print_results(results)

        except Exception as exc:
            print(f"Retrieval failed: {exc}")