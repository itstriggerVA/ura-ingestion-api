# URA Maldives Invoice Ingestion API

Hackathon-ready FastAPI MVP for ingesting PDF and Excel invoices and extracting compact structured invoice data with Gemini.

This service does not classify tax exemption, compare against a green list, run local OCR, use `pdfplumber`, or return raw OCR JSON.

## What It Does

- Accepts `.pdf`, `.xlsx`, and `.xls` invoice uploads.
- Sends the file to Gemini for structured extraction.
- Parses green-list `.xlsx` and `.xls` files into compact rows.
- Validates the Gemini response with Pydantic.
- Returns compact JSON with invoice metadata and `line_items`.
- Writes one audit record per request to `outputs/audit_log.jsonl`.

## Windows Setup

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Environment Setup

Copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

Edit `.env`:

```env
GEMINI_API_KEY=your_api_key_here
UPLOAD_DIR=uploads
OUTPUT_DIR=outputs
PARSER_VERSION=0.3.0
GEMINI_MODEL=gemini-2.5-flash
```

## Run The API

```powershell
uvicorn app.main:app --reload
```

The API runs at:

```text
http://127.0.0.1:8000
```

## Endpoints

### `GET /`

```json
{
  "message": "URA invoice ingestion API is running"
}
```

### `GET /health`

```json
{
  "status": "ok"
}
```

### `POST /api/v1/ingest`

Accepts multipart form upload with a `file` field.

Allowed file types:

- `.pdf`
- `.xlsx`
- `.xls`

## Example Curl Request

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/v1/ingest" `
  -F "file=@C:\path\to\invoice.pdf"
```

## Example JSON Response

```json
{
  "document_id": "2c9bfab2-d3d2-44da-a89c-b5a3f7c9fd18",
  "source_filename": "invoice.pdf",
  "file_type": "pdf",
  "status": "parsed",
  "metadata": {
    "invoice_no": null,
    "invoice_date": null,
    "supplier": null,
    "currency": null
  },
  "extraction_summary": {
    "total_rows_extracted": 1,
    "rows_requiring_review": 0,
    "warnings": []
  },
  "line_items": [
    {
      "line_id": "6524c584-1b44-46f2-a7de-9822c337078c",
      "source_location": "page_1_row_1",
      "item_description": "Solar PV Module 400W",
      "hs_code": null,
      "quantity": 10,
      "unit": "pcs",
      "unit_price": 75.5,
      "line_value": 755.0,
      "currency": "USD",
      "confidence": 0.9,
      "needs_review": false,
      "evidence": "Solar PV Module 400W 10 pcs USD 75.50 USD 755.00",
      "warnings": []
    }
  ],
  "audit": {
    "created_at": "2026-05-20T11:00:00.000000+00:00",
    "parser_version": "0.3.0"
  }
}
```

## Teammate Integration

Any frontend or teammate service can upload a file using multipart form data:

- Method: `POST`
- URL: `/api/v1/ingest`
- Field name: `file`
- File: PDF, XLSX, or XLS invoice

The response always includes `line_items` as an array.

### `POST /api/v1/green-list/parse`

Accepts multipart form upload with a `file` field.

Allowed file types:

- `.xlsx`
- `.xls`

This endpoint parses the green-list spreadsheet into normalized rows. It does not classify invoice items or compare invoice rows against the green list.

Example:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/v1/green-list/parse" `
  -F "file=@C:\path\to\green_list.xlsx"
```

## Browser Test Page

Open:

```text
http://127.0.0.1:8000/frontend_test.html
```

If you want that page served by FastAPI in this MVP, mount static files or open the HTML file directly in a browser. The upload JavaScript posts to `/api/v1/ingest`.

## Current Limitations

- Requires a valid Gemini API key.
- No tax exemption classification yet.
- No green-list comparison yet.
- No local OCR fallback by design.
- Invalid Gemini JSON returns a clean `status="failed"` response.
- Invoice Excel extraction is delegated to Gemini.
- Green-list Excel parsing is local and does not classify invoice rows yet.
