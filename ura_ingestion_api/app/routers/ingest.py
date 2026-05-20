from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, File, UploadFile

from app.config import get_settings
from app.models import AuditInfo, ErrorResponse, ParsedDocument
from app.services.audit_logger import append_audit_log
from app.services.file_utils import get_file_type, save_upload
from app.services.gemini_extractor import GeminiExtractionError, extract_invoice_with_gemini


router = APIRouter(prefix="/api/v1", tags=["ingestion"])


@router.post("/ingest", response_model=ParsedDocument | ErrorResponse)
async def ingest_invoice(file: UploadFile = File(...)):
    settings = get_settings()
    document_id = str(uuid4())
    source_filename = file.filename or "uploaded_invoice"
    file_type = get_file_type(source_filename)
    created_at = datetime.now(timezone.utc)

    saved_path = await save_upload(file, settings.upload_dir, document_id)
    document_context = {
        "document_id": document_id,
        "source_filename": source_filename,
        "file_type": file_type,
        "audit": {
            "created_at": created_at,
            "parser_version": settings.parser_version,
        },
    }

    try:
        parsed_document = extract_invoice_with_gemini(
            api_key=settings.gemini_api_key,
            model=settings.gemini_model,
            file_path=saved_path,
            file_type=file_type,
            document_context=document_context,
        )
    except GeminiExtractionError as exc:
        failed_context = {key: value for key, value in document_context.items() if key != "audit"}
        parsed_document = ErrorResponse(
            **failed_context,
            status="failed",
            audit=AuditInfo(created_at=created_at, parser_version=settings.parser_version),
            error=str(exc),
        )

    append_audit_log(parsed_document, settings.output_dir)
    return parsed_document
