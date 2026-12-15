from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer


DB_DIR = "data/chroma_db"
COLLECTION_NAME = "pytorch_docs"
MODEL_NAME = "all-MiniLM-L6-v2"


question = "How are neural network layers defined in PyTorch?"


print(f"Loading model: {MODEL_NAME}")
model = SentenceTransformer(MODEL_NAME)

client = chromadb.PersistentClient(path=DB_DIR)
collection = client.get_collection(COLLECTION_NAME)


query_embedding = model.encode(
    question,
    normalize_embeddings=True
).tolist()


# Retrieve more results so we can inspect the ranking
results = collection.query(
    query_embeddings=[query_embedding],
    n_results=10,
    include=["documents", "metadatas", "distances"]
)


print("\n===== RETRIEVAL DIAGNOSTIC =====")
print(f"Question: {question}\n")

for i in range(len(results["documents"][0])):
    metadata = results["metadatas"][0][i]
    distance = results["distances"][0][i]

    print(f"Rank {i + 1}")
    print(f"Source: {metadata['source']}")
    print(f"Chunk: {metadata['chunk_id']}")
    print(f"Distance: {distance:.4f}")
    print(f"Text: {results['documents'][0][i][:500]}")
    print("-" * 70)