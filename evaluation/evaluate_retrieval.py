from pathlib import Path
import json

import chromadb
from sentence_transformers import SentenceTransformer


# -----------------------------
# Paths and configuration
# -----------------------------

QUESTIONS_FILE = Path("evaluation/questions.json")

DB_DIR = "data/chroma_db"
COLLECTION_NAME = "pytorch_docs"

MODEL_NAME = "all-MiniLM-L6-v2"

TOP_K = 3


# -----------------------------
# Load evaluation questions
# -----------------------------

with open(QUESTIONS_FILE, "r", encoding="utf-8") as f:
    questions = json.load(f)


# -----------------------------
# Load model
# -----------------------------

print(f"Loading model: {MODEL_NAME}")

model = SentenceTransformer(MODEL_NAME)


# -----------------------------
# Connect to ChromaDB
# -----------------------------

client = chromadb.PersistentClient(path=DB_DIR)

collection = client.get_collection(COLLECTION_NAME)


# -----------------------------
# Evaluation
# -----------------------------

correct = 0

print("\n===== BASELINE RETRIEVAL EVALUATION =====\n")


for i, item in enumerate(questions, start=1):

    question = item["question"]
    expected_source = item["expected_source"]

    query_embedding = model.encode(
        question,
        normalize_embeddings=True
    ).tolist()

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=TOP_K
    )

    retrieved_sources = results["metadatas"][0]

    sources = [
        result["source"]
        for result in retrieved_sources
    ]

    hit = expected_source in sources

    if hit:
        correct += 1

    print(f"Question {i}: {question}")
    print(f"Expected: {expected_source}")
    print(f"Retrieved: {sources}")
    print(f"Result: {'PASS' if hit else 'FAIL'}")
    print("-" * 60)


# -----------------------------
# Calculate results
# -----------------------------

total = len(questions)

accuracy = (correct / total) * 100


print("\n===== EVALUATION RESULTS =====")

print(f"Total questions: {total}")
print(f"Correct retrievals: {correct}")
print(f"Incorrect retrievals: {total - correct}")
print(f"Top-{TOP_K} Retrieval Accuracy: {accuracy:.2f}%")

print("==============================")
