from pathlib import Path
import json
import numpy as np
import chromadb


CHUNKS_FILE = Path("data/processed/chunks.json")
EMBEDDINGS_FILE = Path("data/processed/embeddings.npy")

DB_DIR = "data/chroma_db"
COLLECTION_NAME = "pytorch_docs"


# Load chunks
with open(CHUNKS_FILE, "r", encoding="utf-8") as f:
    chunks = json.load(f)


# Load embeddings
embeddings = np.load(EMBEDDINGS_FILE)


# Create ChromaDB client
client = chromadb.PersistentClient(path=DB_DIR)


# Create or replace collection
try:
    client.delete_collection(COLLECTION_NAME)
except Exception:
    pass

collection = client.create_collection(
    name=COLLECTION_NAME,
    metadata={"description": "PyTorch documentation knowledge base"}
)


# Prepare data
ids = [str(chunk["chunk_id"]) + "_" + chunk["source"] for chunk in chunks]
documents = [chunk["text"] for chunk in chunks]
metadatas = [
    {
        "source": chunk["source"],
        "chunk_id": chunk["chunk_id"]
    }
    for chunk in chunks
]


# Add documents and embeddings
collection.add(
    ids=ids,
    documents=documents,
    embeddings=embeddings.tolist(),
    metadatas=metadatas
)


print("===== CHROMADB BUILD COMPLETE =====")
print(f"Collection: {COLLECTION_NAME}")
print(f"Documents stored: {collection.count()}")
print(f"Database location: {DB_DIR}")
print("===================================")