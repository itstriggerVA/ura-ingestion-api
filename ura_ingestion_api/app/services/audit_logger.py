import json
from pathlib import Path

from app.models import ParsedDocument


def append_audit_log(document: ParsedDocument, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    audit_path = output_dir / "audit_log.jsonl"
    row = {
        "document_id": document.document_id,
        "source_filename": document.source_filename,
        "file_type": document.file_type,
        "status": document.status,
        "created_at": document.audit.created_at.isoformat(),
        "total_rows_extracted": document.extraction_summary.total_rows_extracted,
        "rows_requiring_review": document.extraction_summary.rows_requiring_review,
        "warnings": document.extraction_summary.warnings,
        "parser_version": document.audit.parser_version,
    }
    with audit_path.open("a", encoding="utf-8") as audit_file:
        audit_file.write(json.dumps(row, ensure_ascii=False) + "\n")
