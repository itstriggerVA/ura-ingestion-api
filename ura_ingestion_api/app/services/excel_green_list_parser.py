from pathlib import Path
from uuid import uuid4

from app.models import GreenListItem


HEADER_ALIASES = {
    "item_description": {
        "description",
        "item description",
        "product description",
        "goods description",
        "item",
        "product",
        "renewable energy item",
        "hs classification",
        "classification note",
        "classification notes",
    },
    "hs_classification": {
        "hs classification",
        "classification",
    },
    "classification_note": {
        "classification note",
        "classification notes",
        "note",
        "notes",
    },
    "hs_code": {
        "hs code",
        "hscode",
        "hs",
        "indicative hs code",
        "indicative hscode",
        "indicative hs",
        "tariff code",
        "customs code",
        "commodity code",
    },
    "category": {
        "category",
        "technology",
        "item category",
        "renewable category",
        "group",
    },
}


class GreenListParseError(Exception):
    pass


def parse_green_list_excel(file_path: Path, file_type: str) -> tuple[list[GreenListItem], list[str]]:
    if file_type == "xlsx":
        return _parse_xlsx(file_path)
    if file_type == "xls":
        return _parse_xls(file_path)
    raise GreenListParseError("Green list upload must be .xlsx or .xls.")


def _normalize_header(value: object) -> str:
    return " ".join(str(value or "").strip().lower().replace("_", " ").split())


def _map_headers(headers: list[object]) -> dict[str, int]:
    normalized = [_normalize_header(header) for header in headers]
    mapped: dict[str, int] = {}
    for field_name, aliases in HEADER_ALIASES.items():
        for index, header in enumerate(normalized):
            if header in aliases or any(alias in header for alias in aliases):
                mapped[field_name] = index
                break
    return mapped


def _build_items(sheet_name: str, rows: list[list[object]]) -> tuple[list[GreenListItem], list[str]]:
    warnings: list[str] = []
    if not rows:
        return [], [f"Sheet '{sheet_name}' is empty."]

    headers = rows[0]
    mapped_headers = _map_headers(headers)
    if not _has_description_source(mapped_headers):
        warnings.append(f"Sheet '{sheet_name}' has no recognized item description column.")
    if "hs_code" not in mapped_headers:
        warnings.append(f"Sheet '{sheet_name}' has no recognized HS code column.")

    items: list[GreenListItem] = []
    header_names = [str(header or f"column_{index + 1}").strip() for index, header in enumerate(headers)]

    for row_offset, row in enumerate(rows[1:], start=2):
        if not any(value not in (None, "") for value in row):
            continue

        raw_values = {
            header_names[index]: _json_safe_value(value)
            for index, value in enumerate(row[: len(header_names)])
            if header_names[index]
        }
        item_warnings: list[str] = []
        item_description = _build_item_description(row, mapped_headers)
        hs_code = _get_mapped_value(row, mapped_headers, "hs_code")
        category = _get_mapped_value(row, mapped_headers, "category")

        if not item_description:
            item_warnings.append("Missing item description.")
        if not hs_code:
            item_warnings.append("Missing HS code.")

        items.append(
            GreenListItem(
                row_id=str(uuid4()),
                sheet_name=sheet_name,
                row_number=row_offset,
                item_description=_string_or_none(item_description),
                hs_code=_string_or_none(hs_code),
                category=_string_or_none(category),
                raw_values=raw_values,
                warnings=item_warnings,
            )
        )

    return items, warnings


def _get_mapped_value(row: list[object], mapped_headers: dict[str, int], field_name: str) -> object:
    index = mapped_headers.get(field_name)
    if index is None or index >= len(row):
        return None
    return row[index]


def _has_description_source(mapped_headers: dict[str, int]) -> bool:
    return any(
        field_name in mapped_headers
        for field_name in ("item_description", "hs_classification", "classification_note")
    )


def _build_item_description(row: list[object], mapped_headers: dict[str, int]) -> str | None:
    direct_description = _string_or_none(_get_mapped_value(row, mapped_headers, "item_description"))
    hs_classification = _string_or_none(_get_mapped_value(row, mapped_headers, "hs_classification"))
    classification_note = _string_or_none(_get_mapped_value(row, mapped_headers, "classification_note"))

    parts = []
    for value in (direct_description, hs_classification, classification_note):
        if value and value not in parts:
            parts.append(value)
    return " - ".join(parts) if parts else None


def _string_or_none(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _json_safe_value(value: object) -> str | int | float | bool | None:
    if value is None or isinstance(value, str | int | float | bool):
        return value
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def _parse_xlsx(file_path: Path) -> tuple[list[GreenListItem], list[str]]:
    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise GreenListParseError("openpyxl is required to parse .xlsx files.") from exc

    workbook = load_workbook(file_path, read_only=True, data_only=True)
    all_items: list[GreenListItem] = []
    all_warnings: list[str] = []
    for worksheet in workbook.worksheets:
        rows = [list(row) for row in worksheet.iter_rows(values_only=True)]
        items, warnings = _build_items(worksheet.title, rows)
        all_items.extend(items)
        all_warnings.extend(warnings)
    workbook.close()
    return all_items, all_warnings


def _parse_xls(file_path: Path) -> tuple[list[GreenListItem], list[str]]:
    try:
        import xlrd
    except ImportError as exc:
        raise GreenListParseError("xlrd is required to parse .xls files.") from exc

    workbook = xlrd.open_workbook(file_path)
    all_items: list[GreenListItem] = []
    all_warnings: list[str] = []
    for sheet in workbook.sheets():
        rows = [sheet.row_values(row_index) for row_index in range(sheet.nrows)]
        items, warnings = _build_items(sheet.name, rows)
        all_items.extend(items)
        all_warnings.extend(warnings)
    return all_items, all_warnings
