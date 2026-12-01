from fastapi import FastAPI

app = FastAPI(
    title="PDF Report Generator",
    description="Generate PDF reports from bookstore data.",
    version="1.0.0",
)

@app.get("/health")
def health():
    return {"status": "ok"}
