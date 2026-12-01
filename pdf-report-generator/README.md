# BE-08: PDF Report Generator

A FastAPI application that generates multi-page bookstore PDF reports using SQLite.

## Features

- SQLite database with 60 bookstore records.
- SQL aggregation for total books, average price, top five expensive books, and rating distribution.
- Multi-page PDF generation.
- REST API to create, retrieve, and download reports.
- Unique report IDs and HTTP 404 handling.

## Project Files

- database.py: SQLite database connection and table creation.
- seed.py: Loads bookstore data into SQLite.
- report_data.py: Generates SQL aggregation results.
- pdf_renderer.py: Creates multi-page PDF reports.
- generate_test_pdf.py: Generates a test PDF.
- test_report.py: Tests report aggregation.
- main.py: FastAPI application and report endpoints.

## Setup

Install dependencies:

    .\.venv\Scripts\python.exe -m pip install -r requirements.txt

## Seed Database

The seed script reads data from ../scraper/output/books.json.

    .\.venv\Scripts\python.exe seed.py

Expected result: Successfully seeded 60 books.

## Test Report Data

    .\.venv\Scripts\python.exe test_report.py

## Generate Test PDF

    .\.venv\Scripts\python.exe generate_test_pdf.py

Output: reports/test.pdf

## Start API

    .\.venv\Scripts\python.exe -m uvicorn main:app --reload

API URL: http://127.0.0.1:8000

Swagger documentation: http://127.0.0.1:8000/docs

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /health | API health check |
| POST | /reports | Generate a PDF report |
| GET | /reports/{report_id} | Retrieve report metadata |
| GET | /reports/{report_id}/file | Download the PDF |

## Verification Results

- 60 books seeded successfully.
- SQL aggregation tested.
- Four-page PDF generated and verified.
- Report creation returned HTTP 201.
- Report metadata returned HTTP 200.
- PDF download returned HTTP 200.
- Invalid report ID returned HTTP 404.

Generated PDF reports are stored in the reports directory.
