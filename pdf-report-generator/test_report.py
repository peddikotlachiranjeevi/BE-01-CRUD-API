import json
from report_data import getReportData

if __name__ == "__main__":
    report = getReportData()
    report.pop("all_books")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print("Books available for PDF:", getReportData()["total_books"])
