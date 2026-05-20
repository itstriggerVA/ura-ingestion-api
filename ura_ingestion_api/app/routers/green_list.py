import json
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.config import get_settings
from app.models import AuditInfo, GreenListParseResponse
from app.services.excel_green_list_parser import GreenListParseError, parse_green_list_excel
from app.services.file_utils import get_file_type, save_upload


router = APIRouter(prefix="/api/v1/green-list", tags=["green-list"])


@router.post("/parse", response_model=GreenListParseResponse)
async def parse_green_list(file: UploadFile = File(...)):
    settings = get_settings()
    document_id = str(uuid4())
    source_filename = file.filename or "green_list.xlsx"
    file_type = get_file_type(source_filename)
    if file_type not in {"xlsx", "xls"}:
        raise HTTPException(status_code=400, detail="Green list upload must be .xlsx or .xls.")

    created_at = datetime.now(timezone.utc)
    saved_path = await save_upload(file, settings.upload_dir, document_id)

    try:
        green_list_items, warnings = parse_green_list_excel(saved_path, file_type)
    except GreenListParseError as exc:
        return GreenListParseResponse(
            document_id=document_id,
            source_filename=source_filename,
            file_type=file_type,
            status="failed",
            warnings=[str(exc)],
            audit=AuditInfo(created_at=created_at, parser_version=settings.parser_version),
        )

    rows_requiring_review = sum(1 for item in green_list_items if item.warnings)
    status = "needs_review" if warnings or rows_requiring_review else "parsed"
    response = GreenListParseResponse(
        document_id=document_id,
        source_filename=source_filename,
        file_type=file_type,
        status=status,
        total_rows_extracted=len(green_list_items),
        rows_requiring_review=rows_requiring_review,
        warnings=warnings,
        green_list_items=green_list_items,
        audit=AuditInfo(created_at=created_at, parser_version=settings.parser_version),
    )

    output_path = settings.output_dir / f"green_list_{document_id}.json"
    output_path.write_text(response.model_dump_json(indent=2), encoding="utf-8")
    _append_green_list_audit(response, settings.output_dir / "audit_log.jsonl")
    return response


def _append_green_list_audit(response: GreenListParseResponse, audit_path):
    row = {
        "document_id": response.document_id,
        "source_filename": response.source_filename,
        "file_type": response.file_type,
        "status": response.status,
        "created_at": response.audit.created_at.isoformat(),
        "total_rows_extracted": response.total_rows_extracted,
        "rows_requiring_review": response.rows_requiring_review,
        "warnings": response.warnings,
        "parser_version": response.audit.parser_version,
        "document_kind": "green_list",
    }
    with audit_path.open("a", encoding="utf-8") as audit_file:
        audit_file.write(json.dumps(row, ensure_ascii=False) + "\n")
