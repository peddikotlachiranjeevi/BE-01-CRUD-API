"""
BE-05: The Polite Scraper
Stage 2: Discover books from the first three catalogue pages.
"""

import sys
import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


SCRAPER_DIR = Path(__file__).resolve().parents[1]
CACHE_DIR = SCRAPER_DIR / "cache"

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
    """Load cached HTML or fetch it and save it."""

    global _last_request_finished

    if cache_file.exists():
        html_content = cache_file.read_bytes()
        print(f"CACHE HIT: {url}")
        print(f"response_size_bytes: {len(html_content)}")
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
            f"Expected HTTP 200 but received {response.status_code}",
            response=response,
        )

    html_content = response.content

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file.write_bytes(html_content)

    print(f"HTTP status: {response.status_code}")
    print(f"response_size_bytes: {len(html_content)}")

    return html_content


def discover_books() -> tuple[int, list[str]]:
    """Follow the catalogue's own Next links for three pages."""

    catalogue_url = PAGE_URL
    discovered_urls = []
    catalogue_pages = 0

    for page_number in range(1, MAX_CATALOGUE_PAGES + 1):
        cache_file = CACHE_DIR / f"catalogue-page-{page_number}.html"

        html_content = fetch_or_load(catalogue_url, cache_file)
        soup = BeautifulSoup(html_content, "html.parser")

        book_links = soup.select("article.product_pod h3 a")
        page_urls = []

        for link in book_links:
            href = link.get("href")

            if href:
                absolute_url = urljoin(catalogue_url, href)
                page_urls.append(absolute_url)

        discovered_urls.extend(page_urls)
        catalogue_pages += 1

        print(
            f"catalogue_page_{page_number}_books={len(page_urls)}"
        )

        if page_number < MAX_CATALOGUE_PAGES:
            next_link = soup.select_one("li.next a")

            if not next_link or not next_link.get("href"):
                raise RuntimeError(
                    f"Next link not found on catalogue page {page_number}"
                )

            catalogue_url = urljoin(
                catalogue_url,
                next_link["href"],
            )

    # Preserve order while removing duplicate URLs.
    unique_urls = list(dict.fromkeys(discovered_urls))

    return catalogue_pages, unique_urls


def main():
    print("BE-05 Polite Scraper")
    print("Stage 2: Discover three catalogue pages")

    try:
        catalogue_pages, unique_urls = discover_books()

        print("\n--- STAGE 2 CHECKPOINT ---")
        print(f"catalogue_pages={catalogue_pages}")
        print(f"discovered={len(unique_urls)}")
        print(f"unique_urls={len(unique_urls)}")

        if catalogue_pages != 3 or len(unique_urls) != 60:
            print(
                "WARNING: Expected 3 catalogue pages "
                "and 60 unique book URLs."
            )
        else:
            print("Stage 2 discovery completed successfully.")

        print("\nFirst three discovered URLs:")
        for url in unique_urls[:3]:
            print(url)

    except (
        requests.RequestException,
        OSError,
        RuntimeError,
    ) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
