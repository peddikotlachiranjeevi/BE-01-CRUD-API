"""
BE-05: The Polite Scraper
Stage 3: Extract raw details from all 60 book pages.
"""

import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse
from pathlib import PurePosixPath

import requests
from bs4 import BeautifulSoup


SCRAPER_DIR = Path(__file__).resolve().parents[1]
CACHE_DIR = SCRAPER_DIR / "cache"
DETAIL_CACHE_DIR = CACHE_DIR / "book-details"
OUTPUT_DIR = SCRAPER_DIR / "output"
RAW_OUTPUT_FILE = OUTPUT_DIR / "raw-books.json"

PAGE_URL = "https://books.toscrape.com/"
TIMEOUT_SECONDS = 15
MIN_REQUEST_INTERVAL = 0.5
MAX_CATALOGUE_PAGES = 3

USER_AGENT = (
    "FlyRankInternship-A9/1.0 "
    "(+https://github.com/peddikotlachiranjeevi/BE-01-CRUD-API)"
)

_last_request_finished = None


def fetch_or_load(url: str, cache_file: Path) -> bytes:
    """Load cached HTML or politely fetch and cache the page."""

    global _last_request_finished

    if cache_file.exists():
        html_content = cache_file.read_bytes()
        print(f"CACHE HIT: {url}")
        return html_content

    if _last_request_finished is not None:
        elapsed = time.monotonic() - _last_request_finished
        remaining = MIN_REQUEST_INTERVAL - elapsed

        if remaining > 0:
            time.sleep(remaining)

    print(f"FETCH: {url}")

    response = requests.get(
        url,
        headers={"User-Agent": USER_AGENT},
        timeout=TIMEOUT_SECONDS,
    )

    _last_request_finished = time.monotonic()

    if response.status_code != 200:
        raise requests.HTTPError(
            f"Expected HTTP 200 but received {response.status_code}: {url}",
            response=response,
        )

    html_content = response.content

    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_bytes(html_content)

    print(
        f"HTTP status: {response.status_code} | "
        f"response_size_bytes: {len(html_content)}"
    )

    return html_content


def discover_book_sources() -> list[dict]:
    """
    Read the three cached catalogue pages.
    Keep each book's originating catalogue page as provenance.
    """

    catalogue_url = PAGE_URL
    discovered = {}

    for page_number in range(1, MAX_CATALOGUE_PAGES + 1):
        cache_file = CACHE_DIR / f"catalogue-page-{page_number}.html"

        if not cache_file.exists():
            raise FileNotFoundError(
                f"Missing {cache_file}. Run Stage 2 first."
            )

        html_content = cache_file.read_bytes()
        soup = BeautifulSoup(html_content, "html.parser")

        for link in soup.select("article.product_pod h3 a"):
            href = link.get("href")

            if href:
                product_url = urljoin(catalogue_url, href)

                discovered.setdefault(
                    product_url,
                    {
                        "product_url": product_url,
                        "source_page": catalogue_url,
                    },
                )

        if page_number < MAX_CATALOGUE_PAGES:
            next_link = soup.select_one("li.next a")

            if not next_link or not next_link.get("href"):
                raise RuntimeError(
                    f"Next link missing on catalogue page {page_number}"
                )

            catalogue_url = urljoin(
                catalogue_url,
                next_link["href"],
            )

    return list(discovered.values())


def make_detail_cache_path(product_url: str) -> Path:
    """Create a stable cache filename from the book's URL."""

    parsed_path = PurePosixPath(urlparse(product_url).path)
    slug = parsed_path.parent.name or "book"
    safe_slug = re.sub(r"[^A-Za-z0-9_-]", "_", slug)

    return DETAIL_CACHE_DIR / f"{safe_slug}.html"


def get_required_text(
    container: BeautifulSoup,
    selector: str,
    field_name: str,
) -> str:
    """Extract a required field or report a clear parsing error."""

    element = container.select_one(selector)

    if element is None:
        raise ValueError(f"Required field missing: {field_name}")

    value = element.get_text(" ", strip=True)

    if not value:
        raise ValueError(f"Required field is empty: {field_name}")

    return value


def extract_book(
    book_source: dict,
) -> dict:
    """Fetch a book detail page and extract the eight raw fields."""

    product_url = book_source["product_url"]
    cache_file = make_detail_cache_path(product_url)

    html_content = fetch_or_load(product_url, cache_file)
    soup = BeautifulSoup(html_content, "html.parser")

    product_main = soup.select_one(".product_main")

    if product_main is None:
        raise ValueError(f"Product details section missing: {product_url}")

    title = get_required_text(product_main, "h1", "title")
    price_text = get_required_text(
        product_main, ".price_color", "price_text"
    )
    availability_text = get_required_text(
        product_main, ".availability", "availability_text"
    )

    rating_element = product_main.select_one(".star-rating")

    if rating_element is None:
        raise ValueError(f"Rating missing: {product_url}")

    rating_classes = rating_element.get("class", [])
    rating_values = [
        item for item in rating_classes if item != "star-rating"
    ]

    if not rating_values:
        raise ValueError(f"Rating value missing: {product_url}")

    rating_text = rating_values[0]

    description_heading = soup.select_one("#product_description")

    description = None

    if description_heading is not None:
        description_element = description_heading.find_next_sibling("p")

        if description_element is not None:
            description = description_element.get_text(
                " ", strip=True
            ) or None

    fetched_at = (
        datetime.now(timezone.utc)
        .isoformat()
        .replace("+00:00", "Z")
    )

    return {
        "title": title,
        "product_url": product_url,
        "price_text": price_text,
        "availability_text": availability_text,
        "rating_text": rating_text,
        "description": description,
        "source_page": book_source["source_page"],
        "fetched_at": fetched_at,
    }


def main():
    print("BE-05 Polite Scraper")
    print("Stage 3: Extract book details")

    try:
        book_sources = discover_book_sources()

        print(f"\nDiscovered unique books: {len(book_sources)}")

        if len(book_sources) != 60:
            raise RuntimeError(
                f"Expected 60 unique books, found {len(book_sources)}"
            )

        raw_records = []

        for index, book_source in enumerate(book_sources, start=1):
            print(f"\nProcessing book {index}/60")

            record = extract_book(book_source)
            raw_records.append(record)

            print(f"Extracted: {record['title']}")

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        RAW_OUTPUT_FILE.write_text(
            json.dumps(
                raw_records,
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        print("\n--- STAGE 3 CHECKPOINT ---")
        print(f"detail_pages={len(raw_records)}")
        print(f"raw_records={len(raw_records)}")
        print(f"output_file={RAW_OUTPUT_FILE}")

        print("\n--- ONE COMPLETE RAW RECORD ---")
        print(
            json.dumps(
                raw_records[0],
                indent=2,
                ensure_ascii=False,
            )
        )

        print("\nStage 3 extraction completed successfully.")

    except (
        requests.RequestException,
        OSError,
        RuntimeError,
        ValueError,
    ) as error:
        print(f"\nERROR: {error}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
