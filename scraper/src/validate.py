"""
BE-05 Stage 4: Normalize, validate, deduplicate and store books.
"""

import json
import re
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator


SCRAPER_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = SCRAPER_DIR / "output"

RAW_FILE = OUTPUT_DIR / "raw-books.json"
BOOKS_FILE = OUTPUT_DIR / "books.json"
ERRORS_FILE = OUTPUT_DIR / "errors.json"


class BookRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1)
    product_url: str
    price_text: str = Field(min_length=1)
    price_gbp: float = Field(ge=0)
    availability_text: str = Field(min_length=1)
    rating_text: str = Field(min_length=1)
    description: str | None = None
    source_page: str
    fetched_at: datetime

    @field_validator("product_url", "source_page")
    @classmethod
    def validate_https_url(cls, value: str) -> str:
        value = value.strip()
        parsed = urlsplit(value)

        if parsed.scheme.lower() != "https" or not parsed.netloc:
            raise ValueError("A valid HTTPS URL is required")

        return value

    @field_validator(
        "title",
        "price_text",
        "availability_text",
        "rating_text",
    )
    @classmethod
    def validate_text(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("This field cannot be empty")

        return value

    @field_validator("description", mode="before")
    @classmethod
    def clean_description(cls, value):
        if value is None:
            return None

        value = str(value).strip()
        return value or None


def convert_price(price_text: str) -> float:
    """Convert a price such as £51.77 to a numeric GBP value."""

    match = re.search(r"£\s*([0-9,]+(?:\.[0-9]{1,2})?)", price_text)

    if not match:
        raise ValueError(f"Invalid GBP price: {price_text!r}")

    amount = Decimal(match.group(1).replace(",", ""))

    if amount < 0:
        raise ValueError("Price cannot be negative")

    return float(amount)


def canonical_url(url: str) -> str:
    """Remove query strings and fragments for duplicate detection."""

    parsed = urlsplit(url)

    return urlunsplit(
        (
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            parsed.path.rstrip("/"),
            "",
            "",
        )
    )


def main():
    print("BE-05 Polite Scraper")
    print("Stage 4: Validate and store records")

    if not RAW_FILE.exists():
        raise SystemExit(
            f"Raw file not found: {RAW_FILE}. Run Stage 3 first."
        )

    try:
        raw_records = json.loads(RAW_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise SystemExit(f"Invalid raw JSON file: {error}")

    if not isinstance(raw_records, list):
        raise SystemExit("raw-books.json must contain a JSON list.")

    valid_records = []
    errors = []
    seen_urls = set()
    duplicate_count = 0

    for index, raw_record in enumerate(raw_records, start=1):
        try:
            if not isinstance(raw_record, dict):
                raise ValueError("Record must be a JSON object")

            data = dict(raw_record)
            data["price_gbp"] = convert_price(
                data.get("price_text", "")
            )

            book = BookRecord.model_validate(data)
            identity = canonical_url(book.product_url)

            if identity in seen_urls:
                duplicate_count += 1
                continue

            seen_urls.add(identity)
            valid_records.append(book.model_dump(mode="json"))

        except Exception as error:
            errors.append(
                {
                    "record_number": index,
                    "record": raw_record,
                    "reason": str(error),
                }
            )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    BOOKS_FILE.write_text(
        json.dumps(valid_records, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    ERRORS_FILE.write_text(
        json.dumps(errors, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    https_count = sum(
        book["product_url"].startswith("https://")
        for book in valid_records
    )

    print("\n--- STAGE 4 CHECKPOINT ---")
    print(f"raw_records={len(raw_records)}")
    print(f"valid_records={len(valid_records)}")
    print(f"invalid_records={len(errors)}")
    print(f"duplicate_records={duplicate_count}")
    print(f"https_urls={https_count}")
    print(f"books_file={BOOKS_FILE}")
    print(f"errors_file={ERRORS_FILE}")

    if len(valid_records) == 60 and len(errors) == 0:
        print("Stage 4 validation completed successfully.")
    else:
        print("WARNING: Review the validation results.")


if __name__ == "__main__":
    main()
