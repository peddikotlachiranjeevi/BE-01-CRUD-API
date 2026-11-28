# BE-05 — The Polite Scraper

## 1. Target classification

Target website: https://books.toscrape.com/

Official sandbox information: https://toscrape.com/

Classification: Public practice website designed for learning web scraping.

The official ToScrape website returned HTTP 200 during our check and described Books to Scrape as a practice sandbox that wants to be scraped.

## 2. Permission and robots check

Checked on: 2026-11-28

- ToScrape homepage: HTTP 200.
- Sandbox description found: Yes.
- Books to Scrape robots.txt: HTTP 404.
- Result: No robots file found.

A missing robots.txt file is not automatic permission for unrestricted scraping. This project will remain limited to the practice sandbox and will use polite request limits.

## 3. Scope

This assignment collects data from only:

- The first 3 catalogue pages.
- The 60 book detail pages linked from those catalogue pages.

It will not crawl the complete catalogue.

## 4. Data to collect

Each book record will contain:

- title
- product_url
- price_text
- availability_text
- rating_text
- description
- source_page
- fetched_at

The price will also be converted into a numeric GBP value during validation.

## 5. Polite scraping rules

- Use a descriptive User-Agent.
- Set request timeouts.
- Check HTTP status before parsing.
- Wait at least 0.5 seconds between real requests.
- Cache downloaded HTML pages.
- Handle failed pages without stopping the complete run.
- Do not bypass access restrictions.

## 6. Ethics

I will not reuse this code on another site without checking its rules and terms first.

Use an official API whenever one is available. Never bypass logins, paywalls, or access restrictions. Collect only the information needed for this assignment.

## 7. Run

The scraper implementation will be added in `src/main.py`.

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

Run:

```powershell
python src/main.py
```
