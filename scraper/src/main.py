"""
BE-05: The Polite Scraper
Stage 1: Fetch and cache the first catalogue page.
"""

import sys
import time
from pathlib import Path

import requests


SCRAPER_DIR = Path(__file__).resolve().parents[1]
CACHE_DIR = SCRAPER_DIR / "cache"
CACHE_FILE = CACHE_DIR / "catalogue-page-1.html"

PAGE_URL = "https://books.toscrape.com/"
TIMEOUT_SECONDS = 15
MIN_REQUEST_INTERVAL = 0.5

USER_AGENT = (
    "FlyRankInternship-A9/1.0 "
    "(+https://github.com/peddikotlachiranjeevi/BE-01-CRUD-API)"
)

_last_request_finished = None


def fetch_or_load(url: str, cache_file: Path) -> bytes:
    """Load cached HTML or fetch it once and save it."""

    global _last_request_finished

    if cache_file.exists():
        html_content = cache_file.read_bytes()
        print(f"CACHE HIT: {url}")
        print(f"response_size_bytes: {len(html_content)}")
        return html_content

    # Keep at least 0.5 seconds between real requests.
    if _last_request_finished is not None:
        elapsed = time.monotonic() - _last_request_finished
        remaining = MIN_REQUEST_INTERVAL - elapsed

        if remaining > 0:
            time.sleep(remaining)

    headers = {"User-Agent": USER_AGENT}

    print(f"FETCH: {url}")

    response = requests.get(
        url,
        headers=headers,
        timeout=TIMEOUT_SECONDS,
    )

    _last_request_finished = time.monotonic()

    # Accept only HTTP 200.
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
    print(f"Cached file: {cache_file.relative_to(SCRAPER_DIR)}")

    return html_content


def main():
    print("BE-05 Polite Scraper")
    print("Stage 1: Fetch and cache HTML")

    try:
        fetch_or_load(PAGE_URL, CACHE_FILE)
        print("Stage 1 fetch completed successfully.")

    except (requests.RequestException, OSError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
