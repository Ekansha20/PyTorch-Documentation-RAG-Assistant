from io import BytesIO
from pathlib import Path

MAX_FILE_SIZE_MB = 10

SUPPORTED_TYPES = [
    "pdf", "txt", "md", "py", "csv", "log",
    "png", "jpg", "jpeg",
]

TEXT_TYPES = {".txt", ".md", ".py", ".csv", ".log"}
IMAGE_TYPES = {".png", ".jpg", ".jpeg"}


def validate_file(uploaded_file):
    if uploaded_file is None:
        return False, "No file was provided."

    suffix = Path(uploaded_file.name).suffix.lower()

    if suffix not in {f".{ext}" for ext in SUPPORTED_TYPES}:
        return False, f"Unsupported file type: {suffix}"

    size_mb = len(uploaded_file.getvalue()) / (1024 * 1024)

    if size_mb > MAX_FILE_SIZE_MB:
        return False, (
            f"File is {size_mb:.1f} MB. The maximum is "
            f"{MAX_FILE_SIZE_MB} MB."
        )

    return True, None


def extract_text_from_pdf(file_bytes):
    try:
        from pypdf import PdfReader
    except ImportError:
        return None, "Install pypdf to extract PDF text."

    try:
        reader = PdfReader(BytesIO(file_bytes))
        pages = []

        for number, page in enumerate(reader.pages, 1):
            text = (page.extract_text() or "").strip()
            if text:
                pages.append(f"[PDF page {number}]\n{text}")

        extracted = "\n\n".join(pages).strip()

        if not extracted:
            return None, (
                "No selectable PDF text was found. Scanned PDFs require OCR."
            )

        return extracted, None

    except Exception as exc:
        return None, f"Could not read PDF: {exc}"


def extract_text_from_image(file_bytes):
    try:
        from PIL import Image
        import pytesseract
    except ImportError:
        return None, (
            "Image OCR requires Pillow, pytesseract, and the Tesseract "
            "OCR engine."
        )

    try:
        image = Image.open(BytesIO(file_bytes))
        text = pytesseract.image_to_string(image).strip()

        if not text:
            return None, "OCR did not detect readable text."

        return text, None

    except Exception as exc:
        return None, f"Image extraction failed: {exc}"


def extract_uploaded_file(uploaded_file):
    if uploaded_file is None:
        return None

    valid, error = validate_file(uploaded_file)
    suffix = Path(uploaded_file.name).suffix.lower()

    if not valid:
        return {
            "name": uploaded_file.name,
            "type": suffix,
            "text": None,
            "error": error,
        }

    data = uploaded_file.getvalue()

    if suffix in TEXT_TYPES:
        try:
            text = data.decode("utf-8-sig").strip()
            error = None if text else "The file is empty."
        except UnicodeDecodeError:
            text, error = None, "The file is not valid UTF-8 text."

    elif suffix == ".pdf":
        text, error = extract_text_from_pdf(data)

    elif suffix in IMAGE_TYPES:
        text, error = extract_text_from_image(data)

    else:
        text, error = None, "Unsupported file type."

    return {
        "name": uploaded_file.name,
        "type": suffix,
        "text": text,
        "error": error,
    }