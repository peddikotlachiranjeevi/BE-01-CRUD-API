from datetime import date
from html import escape
from pathlib import Path

from playwright.sync_api import sync_playwright


def build_report_html(report):
    top_rows = ""

    for index, book in enumerate(report["top_5_expensive_books"], 1):
        title = escape(str(book["title"]))
        url = escape(str(book["url"]), quote=True)
        price = float(book["price_gbp"])

        top_rows += f"""
        <tr>
            <td>{index}</td>
            <td><a href="{url}">{title}</a></td>
            <td>£{price:.2f}</td>
            <td>{book["rating"]} / 5</td>
        </tr>
        """

    rating_rows = ""

    for item in report["books_per_star_rating"]:
        rating_rows += f"""
        <tr>
            <td>{item["rating"]} stars</td>
            <td>{item["count"]}</td>
        </tr>
        """

    all_book_rows = ""

    for index, book in enumerate(report["all_books"], 1):
        title = escape(str(book["title"]))
        url = escape(str(book["url"]), quote=True)
        price = float(book["price_gbp"])

        all_book_rows += f"""
        <tr>
            <td>{index}</td>
            <td><a href="{url}">{title}</a></td>
            <td>£{price:.2f}</td>
            <td>{book["rating"]} / 5</td>
        </tr>
        """

    today = date.today().strftime("%d %B %Y")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Bookstore Analytics Report</title>
<style>
    @page {{
        size: A4;
        margin: 15mm 12mm 15mm 12mm;
    }}

    * {{
        box-sizing: border-box;
    }}

    body {{
        font-family: Arial, Helvetica, sans-serif;
        color: #243247;
        font-size: 10px;
        line-height: 1.5;
    }}

    h1 {{
        color: #17365d;
        font-size: 25px;
        margin-bottom: 4px;
    }}

    h2 {{
        color: #17365d;
        font-size: 16px;
        margin-top: 24px;
    }}

    .subtitle {{
        color: #64748b;
        margin-bottom: 22px;
    }}

    .cards {{
        display: flex;
        gap: 12px;
        margin: 18px 0;
    }}

    .card {{
        flex: 1;
        padding: 14px;
        border: 1px solid #d8e1ec;
        border-radius: 6px;
        background: #f3f6fa;
    }}

    .card strong {{
        display: block;
        color: #17365d;
        font-size: 21px;
    }}

    table {{
        width: 100%;
        border-collapse: collapse;
        margin-top: 10px;
        font-size: 9px;
    }}

    th {{
        background: #17365d;
        color: white;
        text-align: left;
        padding: 8px 6px;
    }}

    td {{
        border-bottom: 1px solid #dce3ec;
        padding: 7px 6px;
        vertical-align: top;
        overflow-wrap: anywhere;
    }}

    tr:nth-child(even) {{
        background: #f5f7fa;
    }}

    thead {{
        display: table-header-group;
    }}

    tfoot {{
        display: table-footer-group;
    }}

    tr {{
        break-inside: avoid;
        page-break-inside: avoid;
    }}

    a {{
        color: #245b91;
        text-decoration: none;
    }}

    .catalog-section {{
        break-before: page;
        page-break-before: always;
    }}

    .note {{
        color: #64748b;
        font-size: 9px;
        margin-top: 10px;
    }}
</style>
</head>
<body>

<h1>Bookstore Analytics Report</h1>
<div class="subtitle">
    Books to Scrape dataset | Generated: {today}
</div>

<div class="cards">
    <div class="card">
        Total Books
        <strong>{report["total_books"]}</strong>
    </div>
    <div class="card">
        Average Price
        <strong>£{report["average_price_gbp"]:.2f}</strong>
    </div>
</div>

<h2>Top 5 Most Expensive Books</h2>
<table>
    <thead>
        <tr>
            <th>#</th>
            <th>Book Title</th>
            <th>Price</th>
            <th>Rating</th>
        </tr>
    </thead>
    <tbody>{top_rows}</tbody>
</table>

<h2>Books by Star Rating</h2>
<table>
    <thead>
        <tr>
            <th>Rating</th>
            <th>Number of Books</th>
        </tr>
    </thead>
    <tbody>{rating_rows}</tbody>
</table>

<div class="catalog-section">
    <h2>Complete Book Catalogue</h2>
    <p>All {report["total_books"]} books from the collected dataset.</p>

    <table>
        <thead>
            <tr>
                <th>#</th>
                <th>Book Title</th>
                <th>Price</th>
                <th>Rating</th>
            </tr>
        </thead>
        <tbody>{all_book_rows}</tbody>
    </table>
</div>

<p class="note">
    Source: Books to Scrape. Prices are displayed in GBP.
</p>

</body>
</html>
"""


def render_report_pdf(report, output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    html_content = build_report_html(report)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()

        try:
            page = browser.new_page()
            page.set_content(html_content, wait_until="networkidle")

            page.pdf(
                path=str(output_path),
                format="A4",
                print_background=True,
                prefer_css_page_size=True,
                display_header_footer=False,
            )
        finally:
            browser.close()

    return output_path
