from pathlib import Path
import chromadb

PROJECT_ROOT = Path(__file__).resolve().parent

possible_paths = [
    PROJECT_ROOT / "data" / "chroma_db",
    PROJECT_ROOT / "src" / "data" / "chroma_db",
]

for db_path in possible_paths:
    print(f"\nChecking: {db_path}")

    if not db_path.exists():
        print("Directory does not exist.")
        continue

    try:
        client = chromadb.PersistentClient(
            path=str(db_path)
        )

        collections = client.list_collections()

        print("Collections found:")

        for collection in collections:
            print(f" - {collection.name}")

    except Exception as exc:
        print(f"Error: {exc}")