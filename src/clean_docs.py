from pathlib import Path
import re


RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def clean_text(text):
    # Remove excessive spaces
    text = re.sub(r"[ \t]+", " ", text)

    # Remove excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Remove leading/trailing whitespace
    text = text.strip()

    return text


def process_document(input_file):
    print(f"Processing: {input_file.name}")

    text = input_file.read_text(encoding="utf-8")

    cleaned_text = clean_text(text)

    output_file = PROCESSED_DIR / input_file.name
    output_file.write_text(cleaned_text, encoding="utf-8")

    print(f"Saved: {output_file}")


for file in RAW_DIR.glob("*.txt"):
    process_document(file)


print("\nDocument cleaning complete.")