"""
BE-05: The Polite Scraper
Stage 5: Handle failures, retry temporary errors, and report runs.
"""

import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse
from pathlib import PurePosixPath

import requests
from bs4 import BeautifulSoup


ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "cache"
DETAIL_CACHE = CACHE / "book-details"
OUTPUT = ROOT / "output"

RAW_FILE = OUTPUT / "raw-books.json"
BOOKS_FILE = OUTPUT / "books.json"
ERRORS_FILE = OUTPUT / "errors.json"
REPORT_FILE = OUTPUT / "run-report.json"

BASE_URL = "https://books.toscrape.com/"
USER_AGENT = (
    "FlyRankInternship-A9/1.0 "
    "(+https://github.com/peddikotlachiranjeevi/BE-01-CRUD-API)"
)

TIMEOUT = 15
MIN_DELAY = 0.5

LAST_REQUEST = None
STATS = {
    "pages_fetched": 0,
    "cache_hits": 0,
    "request_attempts": 0,
}


def fetch_or_load(url, cache_file):
    """Read cache or fetch politely, retrying timeout/5xx once."""

    global LAST_REQUEST

    if cache_file.exists():
        STATS["cache_hits"] += 1
        print(f"CACHE HIT: {url}")
        return cache_file.read_bytes()

    for attempt in range(2):
        if LAST_REQUEST is not None:
            elapsed = time.monotonic() - LAST_REQUEST
            if elapsed < MIN_DELAY:
                time.sleep(MIN_DELAY - elapsed)

        try:
            print(f"FETCH: {url} (attempt {attempt + 1})")

            STATS["request_attempts"] += 1
            response = requests.get(
                url,
                headers={"User-Agent": USER_AGENT},
                timeout=TIMEOUT,
            )
            LAST_REQUEST = time.monotonic()

            if response.status_code == 200:
                content = response.content
                cache_file.parent.mkdir(parents=True, exist_ok=True)
                cache_file.write_bytes(content)
                STATS["pages_fetched"] += 1
                return content

            if 500 <= response.status_code <= 599 and attempt == 0:
                print("Temporary server error. Retrying once...")
                time.sleep(1)
                continue

            response.raise_for_status()
            raise requests.HTTPError(
                f"Unexpected HTTP status: {response.status_code}"
            )

        except requests.Timeout:
            LAST_REQUEST = time.monotonic()

            if attempt == 0:
                print("Request timed out. Retrying once...")
                time.sleep(1)
                continue
            raise

    raise RuntimeError(f"Request failed after retry: {url}")


def detail_cache_path(url):
    slug = PurePosixPath(urlparse(url).path).parent.name
    slug = re.sub(r"[^A-Za-z0-9_-]", "_", slug or "book")
    return DETAIL_CACHE / f"{slug}.html"


def discover_books():
    """Discover books by following the first three Next links."""

    catalogue_url = BASE_URL
    books = {}

    for page_number in range(1, 4):
        cache_file = CACHE / f"catalogue-page-{page_number}.html"
        html = fetch_or_load(catalogue_url, cache_file)
        soup = BeautifulSoup(html, "html.parser")

        for link in soup.select("article.product_pod h3 a"):
            href = link.get("href")
            if href:
                url = urljoin(catalogue_url, href)
                books.setdefault(
                    url,
                    {"product_url": url, "source_page": catalogue_url},
                )

        if page_number < 3:
            next_link = soup.select_one("li.next a")
            if not next_link or not next_link.get("href"):
                raise RuntimeError(
                    f"Next link missing on page {page_number}"
                )
            catalogue_url = urljoin(
                catalogue_url, next_link["href"]
            )

    return list(books.values())


def required_text(container, selector, field):
    element = container.select_one(selector)
    if element is None:
        raise ValueError(f"Missing field: {field}")

    value = element.get_text(" ", strip=True)
    if not value:
        raise ValueError(f"Empty field: {field}")

    return value


def extract_book(source):
    url = source["product_url"]
    html = fetch_or_load(url, detail_cache_path(url))
    soup = BeautifulSoup(html, "html.parser")

    product = soup.select_one(".product_main")
    if product is None:
        raise ValueError("Product details section missing")

    rating = product.select_one(".star-rating")
    if rating is None:
        raise ValueError("Rating missing")

    rating_values = [
        value for value in rating.get("class", [])
        if value != "star-rating"
    ]
    if not rating_values:
        raise ValueError("Rating value missing")

    description = None
    heading = soup.select_one("#product_description")
    if heading:
        paragraph = heading.find_next_sibling("p")
        if paragraph:
            description = paragraph.get_text(" ", strip=True) or None

    return {
        "title": required_text(product, "h1", "title"),
        "product_url": url,
        "price_text": required_text(product, ".price_color", "price"),
        "availability_text": required_text(
            product, ".availability", "availability"
        ),
        "rating_text": rating_values[0],
        "description": description,
        "source_page": source["source_page"],
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }


def load_json_count(path):
    if not path.exists():
        return 0
    return len(json.loads(path.read_text(encoding="utf-8")))


def main():
    started = datetime.now(timezone.utc)
    start_clock = time.monotonic()
    failed_pages = []
    records = []

    test_failure = "--test-failure" in sys.argv

    print("BE-05 Polite Scraper")
    print("Stage 5: Failure handling and run report")

    try:
        sources = discover_books()
        print(f"Discovered books: {len(sources)}")

        if len(sources) != 60:
            raise RuntimeError(
                f"Expected 60 unique books, found {len(sources)}"
            )

        for index, source in enumerate(sources, start=1):
            print(f"\nBook {index}/60")

            try:
                records.append(extract_book(source))
            except Exception as error:
                print(f"FAILED: {source['product_url']} — {error}")
                failed_pages.append({
                    "url": source["product_url"],
                    "reason": str(error),
                })

        if test_failure:
            fake_url = (
                BASE_URL
                + "catalogue/a9-stage5-test-missing-book_0000/index.html"
            )
            print("\n--- TESTING ONE BROKEN PAGE ---")

            try:
                fetch_or_load(fake_url, detail_cache_path(fake_url))
                raise RuntimeError(
                    "Test URL unexpectedly returned successfully."
                )
            except requests.RequestException as error:
                print(f"Expected test failure captured: {error}")
                failed_pages.append({
                    "url": fake_url,
                    "reason": str(error),
                })

        OUTPUT.mkdir(parents=True, exist_ok=True)

        RAW_FILE.write_text(
            json.dumps(records, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        # Run the existing Stage 4 validator.
        validator = ROOT / "src" / "validate.py"
        subprocess.run(
            [sys.executable, str(validator)],
            check=True,
        )

        valid_count = load_json_count(BOOKS_FILE)
        invalid_count = load_json_count(ERRORS_FILE)

        duration = round(time.monotonic() - start_clock, 2)

        report = {
            "started_at": started.isoformat(),
            "duration_seconds": duration,
            "pages_fetched": STATS["pages_fetched"],
            "cache_hits": STATS["cache_hits"],
            "request_attempts": STATS["request_attempts"],
            "valid_records": valid_count,
            "invalid_records": invalid_count,
            "failed_pages": len(failed_pages),
            "failed_page_details": failed_pages,
        }

        REPORT_FILE.write_text(
            json.dumps(report, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        print("\n--- STAGE 5 RUN REPORT ---")
        print(json.dumps(report, indent=2))
        print("\nRun report saved:", REPORT_FILE)

        if test_failure:
            print("\nFailure-handling test completed.")

    except Exception as error:
        print(f"FATAL ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
