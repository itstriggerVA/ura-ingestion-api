from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile


ALLOWED_EXTENSIONS = {".pdf", ".xlsx", ".xls"}


def get_file_type(filename: str) -> str:
    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise HTTPException(status_code=400, detail=f"Unsupported file type. Allowed: {allowed}")
    return extension.removeprefix(".")


async def save_upload(file: UploadFile, upload_dir: Path, document_id: str | None = None) -> Path:
    document_id = document_id or str(uuid4())
    source_name = Path(file.filename or "uploaded_invoice").name
    target_path = upload_dir / f"{document_id}_{source_name}"

    content = await file.read()
    target_path.write_bytes(content)
    return target_path
