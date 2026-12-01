from database import get_connection


def getReportData():
    with get_connection() as connection:
        total_books = connection.execute("""
            SELECT COUNT(*) FROM books
        """).fetchone()[0]

        average_price = connection.execute("""
            SELECT AVG(price) FROM books
        """).fetchone()[0]

        top_books = connection.execute("""
            SELECT title, price, rating, url
            FROM books
            ORDER BY price DESC, title ASC
            LIMIT 5
        """).fetchall()

        rating_counts = connection.execute("""
            SELECT rating, COUNT(*) AS book_count
            FROM books
            GROUP BY rating
            ORDER BY rating ASC
        """).fetchall()

        all_books = connection.execute("""
            SELECT title, price, rating, url
            FROM books
            ORDER BY title ASC
        """).fetchall()

    return {
        "total_books": total_books,
        "average_price_gbp": round(average_price or 0, 2),
        "top_5_expensive_books": [
            {
                "title": row[0],
                "price_gbp": row[1],
                "rating": row[2],
                "url": row[3],
            }
            for row in top_books
        ],
        "books_per_star_rating": [
            {"rating": row[0], "count": row[1]}
            for row in rating_counts
        ],
        "all_books": [
            {
                "title": row[0],
                "price_gbp": row[1],
                "rating": row[2],
                "url": row[3],
            }
            for row in all_books
        ],
    }
