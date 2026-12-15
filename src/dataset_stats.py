from pathlib import Path
import json
from collections import Counter


CHUNKS_FILE = Path("data/processed/chunks.json")


with open(CHUNKS_FILE, "r", encoding="utf-8") as f:
    chunks = json.load(f)


print("===== DATASET STATISTICS =====")

# Total number of chunks
print(f"Total chunks: {len(chunks)}")


# Number of source documents
sources = Counter(chunk["source"] for chunk in chunks)

print(f"Number of source documents: {len(sources)}")


# Chunks per document
print("\nChunks per document:")

for source, count in sources.items():
    print(f"  {source}: {count}")


# Calculate chunk lengths
chunk_lengths = [
    len(chunk["text"].split())
    for chunk in chunks
]


print("\nChunk length statistics:")

print(f"  Average: {sum(chunk_lengths) / len(chunk_lengths):.2f} words")
print(f"  Minimum: {min(chunk_lengths)} words")
print(f"  Maximum: {max(chunk_lengths)} words")


print("\n==============================")