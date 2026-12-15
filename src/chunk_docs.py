from pathlib import Path
import json


PROCESSED_DIR = Path("data/processed")
OUTPUT_FILE = Path("data/processed/chunks.json")

CHUNK_SIZE = 500
CHUNK_OVERLAP = 50


def create_chunks(text, chunk_size=500, overlap=50):
    words = text.split()
    chunks = []

    start = 0
    chunk_id = 0

    while start < len(words):
        end = start + chunk_size

        chunk_words = words[start:end]
        chunk_text = " ".join(chunk_words)

        chunks.append({
            "chunk_id": chunk_id,
            "text": chunk_text
        })

        chunk_id += 1
        start += chunk_size - overlap

    return chunks


all_chunks = []

for file in PROCESSED_DIR.glob("*.txt"):
    print(f"Chunking: {file.name}")

    text = file.read_text(encoding="utf-8")

    chunks = create_chunks(
        text,
        chunk_size=CHUNK_SIZE,
        overlap=CHUNK_OVERLAP
    )

    for chunk in chunks:
        chunk["source"] = file.name

    all_chunks.extend(chunks)

    print(f"Created {len(chunks)} chunks")


with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(all_chunks, f, indent=2, ensure_ascii=False)


print(f"\nTotal chunks created: {len(all_chunks)}")
print(f"Saved to: {OUTPUT_FILE}")