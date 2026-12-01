from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import FileResponse

from database import BASE_DIR, create_tables, get_connection
from report_data import getReportData
from pdf_renderer import render_report_pdf


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield


app = FastAPI(
    title="PDF Report Generator",
    description="Generate and download bookstore PDF reports.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/reports", status_code=status.HTTP_201_CREATED)
def create_report():
    report_id = str(uuid4())
    output_path = BASE_DIR / "reports" / f"{report_id}.pdf"

    try:
        report_data = getReportData()
        render_report_pdf(report_data, output_path)

        if not output_path.is_file() or output_path.stat().st_size == 0:
            raise RuntimeError("PDF generation failed.")

        created_at = datetime.now(timezone.utc).isoformat()

        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO reports (id, path, created_at)
                VALUES (?, ?, ?)
                """,
                (report_id, str(output_path), created_at),
            )

        return {
            "id": report_id,
            "file": f"/reports/{report_id}/file",
            "created_at": created_at,
        }

    except Exception as error:
        output_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail=f"Could not generate report: {error}",
        ) from error


@app.get("/reports/{report_id}")
def get_report(report_id: str):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT id, path, created_at
            FROM reports
            WHERE id = ?
            """,
            (report_id,),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Report not found")

    return {
        "id": row[0],
        "path": row[1],
        "created_at": row[2],
        "file": f"/reports/{row[0]}/file",
    }


@app.get("/reports/{report_id}/file")
def download_report(report_id: str):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT path FROM reports WHERE id = ?",
            (report_id,),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Report not found")

    file_path = Path(row[0]).resolve()
    reports_dir = (BASE_DIR / "reports").resolve()

    if file_path.parent != reports_dir or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Report file not found")

    return FileResponse(
        path=file_path,
        media_type="application/pdf",
        filename=f"bookstore-report-{report_id}.pdf",
    )
