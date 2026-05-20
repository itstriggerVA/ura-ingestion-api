from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse

from app.routers.green_list import router as green_list_router
from app.routers.ingest import router as ingest_router


app = FastAPI(
    title="URA Maldives Invoice Ingestion API",
    description="MVP API for PDF and Excel invoice ingestion using Gemini extraction.",
    version="0.3.0",
)


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "URA invoice ingestion API is running"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/frontend_test.html")
def frontend_test() -> FileResponse:
    project_root = Path(__file__).resolve().parent.parent
    return FileResponse(project_root / "frontend_test.html")


app.include_router(ingest_router)
app.include_router(green_list_router)
