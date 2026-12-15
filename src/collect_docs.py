import requests
from bs4 import BeautifulSoup
from pathlib import Path
from urllib.parse import urljoin

URLS = {
    "autograd": "https://docs.pytorch.org/docs/stable/notes/autograd",
    "data": "https://docs.pytorch.org/docs/stable/data",
    "optim": "https://docs.pytorch.org/docs/stable/optim",
    "nn": "https://docs.pytorch.org/docs/stable/nn",
}


RAW_DIR = Path("data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)


def collect_document(name, url):
    print(f"Collecting: {name}")

    response = requests.get(
        url,
        timeout=30,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    # Handle PyTorch's HTML redirect pages
    meta_refresh = soup.find(
        "meta",
        attrs={"http-equiv": lambda value: value and value.lower() == "refresh"}
    )

    if meta_refresh and meta_refresh.get("content"):
        redirect_url = meta_refresh["content"].split("url=", 1)[-1].strip()
        redirect_url = urljoin(response.url, redirect_url)

        print(f"Following redirect: {redirect_url}")

        response = requests.get(
            redirect_url,
            timeout=30,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

        # Extract the main documentation content
    main_content = soup.find("main")

    if main_content:
        soup = main_content

    for element in soup(["script", "style", "nav", "header", "footer"]):
        element.decompose()

    text = soup.get_text(separator="\n")  


    lines = [line.strip() for line in text.splitlines()]
    lines = [line for line in lines if line]

    clean_text = "\n".join(lines)

    output_file = RAW_DIR / f"{name}.txt"
    output_file.write_text(clean_text, encoding="utf-8")

    print(f"Saved: {output_file}")


for name, url in URLS.items():
    collect_document(name, url)

print("\nDocumentation collection complete.")