import datetime
import io
import re
from typing import Any, Dict, List, Optional
from dateutil import parser as date_parser

DATE_RE = re.compile(r"\b(\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{2,4})\b")
TIME_RE = re.compile(r"\b(\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM|am|pm)?)\b")
GLUCOSE_RE = re.compile(r"\b(\d{2,3}(?:\.\d{1,2})?)\s*(mg/dL|mg/dl|mmol/L|mmol/l)?\b")


def _parse_row_cells(cells: List[str]) -> Optional[Dict[str, Any]]:
    joined = " ".join(c for c in cells if c).strip()
    if not joined:
        return None

    date_m = DATE_RE.search(joined)
    time_m = TIME_RE.search(joined)
    if not date_m and not time_m:
        return None

    # Remove matched date and time substrings before searching for glucose number
    cleaned = joined
    if date_m:
        cleaned = cleaned.replace(date_m.group(0), " ")
    if time_m:
        cleaned = cleaned.replace(time_m.group(0), " ")

    val_m = None
    for m in GLUCOSE_RE.finditer(cleaned):
        num = float(m.group(1))
        unit = (m.group(2) or "").lower()
        if unit == "mmol/l" and 1.1 <= num <= 33.3:
            val_m = (round(num * 18.018, 1), "mmol/L")
            break
        if 20.0 <= num <= 600.0:
            val_m = (round(num, 1), "mg/dL")
            break

    if not val_m:
        return None

    date_str = date_m.group(1) if date_m else datetime.date.today().isoformat()
    time_str = time_m.group(1) if time_m else "08:00"
    try:
        dt = date_parser.parse(f"{date_str} {time_str}")
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        else:
            dt = dt.astimezone(datetime.timezone.utc)
    except Exception:
        return None

    val_mgdl, detected_unit = val_m
    is_unusual = val_mgdl < 70.0 or val_mgdl > 250.0

    # Detect optional context keyword
    low_text = joined.lower()
    context = None
    if "fasting" in low_text:
        context = "fasting"
    elif "before" in low_text or "pre" in low_text:
        context = "before_meal"
    elif "after" in low_text or "post" in low_text:
        context = "after_meal"
    elif "bed" in low_text or "night" in low_text:
        context = "bedtime"

    return {
        "value": val_mgdl,
        "unit": "mg/dL",
        "source_unit": detected_unit,
        "timestamp": dt.isoformat(),
        "context": context,
        "notes": None,
        "is_unusual": is_unusual,
        "raw_line": joined[:140],
    }


class PDFImportService:
    @staticmethod
    def extract_readings_from_pdf(
        file_bytes: bytes,
        existing_timestamps: List[datetime.datetime],
    ) -> Dict[str, Any]:
        if not file_bytes or not file_bytes[:5].startswith(b"%PDF"):
            return {
                "status": "error",
                "message": "Invalid file format. Please upload a valid PDF document.",
                "readings": [],
                "ocr_used": False,
            }

        extracted: List[Dict[str, Any]] = []
        raw_text_pages: List[str] = []
        ocr_used = False

        # 1. Primary: pdfplumber (tables + text)
        try:
            import pdfplumber
            with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
                for page in pdf.pages:
                    tables = page.extract_tables() or []
                    for table in tables:
                        for row in table:
                            if row:
                                parsed = _parse_row_cells([str(c or "") for c in row])
                                if parsed:
                                    extracted.append(parsed)
                    txt = page.extract_text() or ""
                    if txt.strip():
                        raw_text_pages.append(txt)
        except Exception:
            pass

        # 2. Fallback text extraction via PyMuPDF (fitz) if needed
        if not raw_text_pages and not extracted:
            try:
                import fitz
                doc = fitz.open(stream=file_bytes, filetype="pdf")
                for page in doc:
                    txt = page.get_text("text") or ""
                    if txt.strip():
                        raw_text_pages.append(txt)
            except Exception:
                pass

        # Parse line-by-line text if tables didn't yield rows
        if not extracted and raw_text_pages:
            for page_txt in raw_text_pages:
                for line in page_txt.splitlines():
                    parsed = _parse_row_cells([line])
                    if parsed:
                        extracted.append(parsed)

        # 3. Scanned/image-based PDF check
        if not extracted and not raw_text_pages:
            return {
                "status": "unreadable",
                "message": (
                    "This PDF appears to be scanned or image-based with no extractable text. "
                    "OCR is unavailable or could not read it. Please enter readings manually or upload a text-based/tabular PDF."
                ),
                "readings": [],
                "ocr_used": ocr_used,
            }

        if not extracted:
            return {
                "status": "empty",
                "message": "No recognizable glucose readings (date, time, and mg/dL or mmol/L value) were found in this PDF.",
                "readings": [],
                "ocr_used": ocr_used,
            }

        # Deduplicate within the PDF and flag duplicates against existing DB records
        seen_ts = set()
        final_rows: List[Dict[str, Any]] = []
        norm_existing = [
            t.replace(tzinfo=datetime.timezone.utc) if t.tzinfo is None else t.astimezone(datetime.timezone.utc)
            for t in existing_timestamps
            if t is not None
        ]

        for row in extracted:
            dt = date_parser.parse(row["timestamp"])
            key = dt.replace(second=0, microsecond=0).isoformat()
            if key in seen_ts:
                continue
            seen_ts.add(key)
            is_dup = any(abs((ex - dt).total_seconds()) < 60 for ex in norm_existing)
            row["is_duplicate"] = is_dup
            row["selected"] = not is_dup
            final_rows.append(row)

        return {
            "status": "preview",
            "message": f"Extracted {len(final_rows)} reading(s) for review.",
            "readings": final_rows,
            "ocr_used": ocr_used,
        }
