from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class DocumentMetadata(BaseModel):
    invoice_no: str | None = None
    invoice_date: str | None = None
    supplier: str | None = None
    currency: str | None = None


class LineItem(BaseModel):
    line_id: str = Field(..., min_length=1)
    source_location: str | None = None
    item_description: str | None = None
    hs_code: str | None = None
    quantity: float | None = None
    unit: str | None = None
    unit_price: float | None = None
    line_value: float | None = None
    currency: str | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)
    needs_review: bool = False
    evidence: str | None = None
    warnings: list[str] = Field(default_factory=list)


class ExtractionSummary(BaseModel):
    total_rows_extracted: int = 0
    rows_requiring_review: int = 0
    warnings: list[str] = Field(default_factory=list)

    @field_validator("total_rows_extracted", "rows_requiring_review")
    @classmethod
    def non_negative(cls, value: int) -> int:
        return max(value, 0)


class AuditInfo(BaseModel):
    created_at: datetime
    parser_version: str


class ParsedDocument(BaseModel):
    document_id: str
    source_filename: str
    file_type: Literal["pdf", "xlsx", "xls"]
    status: Literal["parsed", "needs_review", "failed"]
    metadata: DocumentMetadata = Field(default_factory=DocumentMetadata)
    extraction_summary: ExtractionSummary = Field(default_factory=ExtractionSummary)
    line_items: list[LineItem] = Field(default_factory=list)
    audit: AuditInfo


class ErrorResponse(BaseModel):
    document_id: str
    source_filename: str
    file_type: Literal["pdf", "xlsx", "xls"]
    status: Literal["failed"]
    metadata: DocumentMetadata = Field(default_factory=DocumentMetadata)
    extraction_summary: ExtractionSummary = Field(default_factory=ExtractionSummary)
    line_items: list[LineItem] = Field(default_factory=list)
    audit: AuditInfo
    error: str


class GreenListItem(BaseModel):
    row_id: str
    sheet_name: str
    row_number: int
    item_description: str | None = None
    hs_code: str | None = None
    category: str | None = None
    raw_values: dict[str, str | int | float | bool | None] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


class GreenListParseResponse(BaseModel):
    document_id: str
    source_filename: str
    file_type: Literal["xlsx", "xls"]
    status: Literal["parsed", "needs_review", "failed"]
    total_rows_extracted: int = 0
    rows_requiring_review: int = 0
    warnings: list[str] = Field(default_factory=list)
    green_list_items: list[GreenListItem] = Field(default_factory=list)
    audit: AuditInfo
