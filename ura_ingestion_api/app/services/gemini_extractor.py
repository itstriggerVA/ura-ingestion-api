import json
from pathlib import Path
from uuid import uuid4

from google import genai
from google.genai import types
from pydantic import ValidationError

from app.models import ParsedDocument


EXTRACTION_PROMPT = """
You are extracting invoice data for a renewable energy import tax exemption workflow in the Maldives. Extract invoice metadata and invoice line items only. Do not classify tax exemption. Return only valid JSON matching the provided schema. Each invoice row/product must become one object inside line_items. Preserve evidence text from the document for each line item. If a value is missing or uncertain, use null and add a warning. Do not invent values. Mark uncertain rows with needs_review=true.

Return compact JSON with this shape:
{
  "metadata": {
    "invoice_no": null,
    "invoice_date": null,
    "supplier": null,
    "currency": null
  },
  "extraction_summary": {
    "total_rows_extracted": 0,
    "rows_requiring_review": 0,
    "warnings": []
  },
  "line_items": [
    {
      "line_id": "uuid-string",
      "source_location": "page_1_row_1",
      "item_description": null,
      "hs_code": null,
      "quantity": null,
      "unit": null,
      "unit_price": null,
      "line_value": null,
      "currency": null,
      "confidence": null,
      "needs_review": true,
      "evidence": null,
      "warnings": []
    }
  ]
}
Do not include markdown fences or explanatory text.
"""


MIME_TYPES = {
    "pdf": "application/pdf",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "xls": "application/vnd.ms-excel",
}


class GeminiExtractionError(Exception):
    pass


def _extract_json(text: str) -> dict:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.removeprefix("```json").removeprefix("```").strip()
        cleaned = cleaned.removesuffix("```").strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise GeminiExtractionError("Gemini returned invalid JSON.") from exc


def _normalize_payload(payload: dict, document_context: dict) -> dict:
    payload.setdefault("metadata", {})
    payload.setdefault("extraction_summary", {})
    payload.setdefault("line_items", [])

    if not isinstance(payload["line_items"], list):
        payload["line_items"] = []
        payload["extraction_summary"].setdefault("warnings", [])
        payload["extraction_summary"]["warnings"].append("Gemini returned line_items in a non-array format.")

    for item in payload["line_items"]:
        if isinstance(item, dict):
            item.setdefault("line_id", str(uuid4()))
            item.setdefault("warnings", [])
            if item["warnings"]:
                item["needs_review"] = True

    rows_requiring_review = sum(
        1
        for item in payload["line_items"]
        if isinstance(item, dict) and (item.get("needs_review") or item.get("warnings"))
    )
    summary = payload["extraction_summary"]
    summary["total_rows_extracted"] = len(payload["line_items"])
    summary["rows_requiring_review"] = rows_requiring_review
    summary.setdefault("warnings", [])

    status = "needs_review" if rows_requiring_review or summary["warnings"] else "parsed"
    return {
        **document_context,
        "status": status,
        "metadata": payload["metadata"],
        "extraction_summary": summary,
        "line_items": payload["line_items"],
        "audit": document_context["audit"],
    }


def extract_invoice_with_gemini(
    *,
    api_key: str,
    model: str,
    file_path: Path,
    file_type: str,
    document_context: dict,
) -> ParsedDocument:
    if not api_key:
        raise GeminiExtractionError("GEMINI_API_KEY is not configured.")

    client = genai.Client(api_key=api_key)
    file_bytes = file_path.read_bytes()
    try:
        response = client.models.generate_content(
            model=model,
            contents=[
                EXTRACTION_PROMPT,
                types.Part.from_bytes(data=file_bytes, mime_type=MIME_TYPES[file_type]),
            ],
            config={"response_mime_type": "application/json"},
        )
    except Exception as exc:
        raise GeminiExtractionError(f"Gemini extraction request failed: {exc}") from exc

    payload = _extract_json(response.text or "")
    normalized = _normalize_payload(payload, document_context)
    try:
        return ParsedDocument.model_validate(normalized)
    except ValidationError as exc:
        raise GeminiExtractionError("Gemini JSON did not match the expected invoice schema.") from exc
