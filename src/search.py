import chromadb
from sentence_transformers import SentenceTransformer, CrossEncoder


# ---------------------------------
# Configuration
# ---------------------------------

DB_DIR = "data/chroma_db"
COLLECTION_NAME = "pytorch_docs"

EMBEDDING_MODEL = "all-MiniLM-L6-v2"
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

CANDIDATE_COUNT = 10
FINAL_RESULTS = 3


# ---------------------------------
# Load models
# ---------------------------------

print("Loading embedding model...")
embedding_model = SentenceTransformer(EMBEDDING_MODEL)

print("Loading re-ranking model...")
reranker = CrossEncoder(RERANKER_MODEL)


# ---------------------------------
# Connect to ChromaDB
# ---------------------------------

client = chromadb.PersistentClient(path=DB_DIR)
collection = client.get_collection(COLLECTION_NAME)


# ---------------------------------
# Get user question
# ---------------------------------

query = input("\nEnter your question: ")


# ---------------------------------
# Create query embedding
# ---------------------------------

query_embedding = embedding_model.encode(
    query,
    normalize_embeddings=True
).tolist()


# ---------------------------------
# Stage 1: Vector retrieval
# ---------------------------------

results = collection.query(
    query_embeddings=[query_embedding],
    n_results=CANDIDATE_COUNT
)


documents = results["documents"][0]
metadatas = results["metadatas"][0]


# ---------------------------------
# Stage 2: Cross-Encoder re-ranking
# ---------------------------------

pairs = [
    [query, document]
    for document in documents
]

scores = reranker.predict(pairs)


ranked_results = sorted(
    zip(scores, documents, metadatas),
    key=lambda x: x[0],
    reverse=True
)


# ---------------------------------
# Display final results
# ---------------------------------

print("\n===== IMPROVED RETRIEVAL RESULTS =====")

for i, (score, document, metadata) in enumerate(
    ranked_results[:FINAL_RESULTS],
    start=1
):

    print(f"\nResult {i}")
    print(f"Score: {score:.4f}")
    print(f"Source: {metadata['source']}")
    print(f"Chunk: {metadata['chunk_id']}")
    print(f"Text:\n{document[:1000]}")
    print("-" * 60)