from pathlib import Path

from report_data import getReportData
from pdf_renderer import render_report_pdf

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_FILE = BASE_DIR / "reports" / "test.pdf"


if __name__ == "__main__":
    report = getReportData()

    pdf_path = render_report_pdf(report, OUTPUT_FILE)

    print("PDF generated successfully!")
    print(f"Location: {pdf_path}")
    print(f"File size: {pdf_path.stat().st_size:,} bytes")
