import json
from pathlib import Path

from database import create_tables, get_connection

BASE_DIR = Path(__file__).resolve().parent
BOOKS_FILE = BASE_DIR.parent / "scraper" / "output" / "books.json"

RATINGS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
}


def seed_database():
    if not BOOKS_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {BOOKS_FILE}")

    with BOOKS_FILE.open("r", encoding="utf-8-sig") as file:
        books = json.load(file)

    if not isinstance(books, list) or not books:
        raise ValueError("Book dataset is empty or invalid.")

    rows = []

    for book in books:
        title = book["title"].strip()
        price = float(book["price_gbp"])
        rating_text = book["rating_text"].strip().lower()
        url = book["product_url"].strip()

        if rating_text not in RATINGS:
            raise ValueError(f"Unknown rating: {rating_text}")

        if not title or price < 0 or not url:
            raise ValueError(f"Invalid book record: {title}")

        rows.append((title, price, RATINGS[rating_text], url))

    create_tables()

    with get_connection() as connection:
        connection.execute("DELETE FROM books")
        connection.execute(
            "DELETE FROM sqlite_sequence WHERE name = 'books'"
        )

        connection.executemany("""
            INSERT INTO books (title, price, rating, url)
            VALUES (?, ?, ?, ?)
        """, rows)

        count = connection.execute(
            "SELECT COUNT(*) FROM books"
        ).fetchone()[0]

    print(f"Successfully seeded {count} books.")
    print(f"Database: {BASE_DIR / 'report.db'}")


if __name__ == "__main__":
    seed_database()
