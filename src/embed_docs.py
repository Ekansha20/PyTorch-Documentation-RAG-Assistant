from pathlib import Path
import json
import numpy as np
from sentence_transformers import SentenceTransformer


CHUNKS_FILE = Path("data/processed/chunks.json")
EMBEDDINGS_FILE = Path("data/processed/embeddings.npy")


MODEL_NAME = "all-MiniLM-L6-v2"


print(f"Loading embedding model: {MODEL_NAME}")

model = SentenceTransformer(MODEL_NAME)


with open(CHUNKS_FILE, "r", encoding="utf-8") as f:
    chunks = json.load(f)


texts = [chunk["text"] for chunk in chunks]

print(f"Generating embeddings for {len(texts)} chunks...")

embeddings = model.encode(
    texts,
    show_progress_bar=True,
    normalize_embeddings=True
)


np.save(EMBEDDINGS_FILE, embeddings)


print("\nEmbedding generation complete.")
print(f"Number of embeddings: {len(embeddings)}")
print(f"Embedding dimension: {embeddings.shape[1]}")
print(f"Saved to: {EMBEDDINGS_FILE}")