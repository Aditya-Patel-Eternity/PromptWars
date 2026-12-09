"""FastAPI routes for sample loading, Gemini analysis, deterministic reverification, and .ics export."""

from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
import hashlib
import time
from typing import Literal, Optional

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response

from app.core.config import get_settings
from app.schemas.document import AnalyzeResponse, IcsExportRequest, ReverifyRequest
from app.services.document_parser import validate_and_prepare_input
from app.services.gemini_service import analyze_with_gemini
from app.services.verification import verify_extraction

router = APIRouter(prefix="/api", tags=["documents"])

# Simple in-memory per-IP rate limiter to protect Gemini quota and Cloud Run budget.
_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)
# Cache responses ONLY for the built-in public demo samples so repeated demo runs use 0 extra tokens.
_DEMO_RESPONSE_CACHE: dict[str, AnalyzeResponse] = {}

DEMO_SAMPLES: list[dict[str, str]] = [
    {
        "id": "electricity-notice",
        "title": "Electricity Disconnection Notice (Ambiguous Date Test)",
        "category": "Utility Notice",
        "text": (
            "MAHARASHTRA STATE ELECTRICITY DISTRIBUTION CO. LTD. (MSEDCL)\n"
            "NOTICE FOR OVERDUE ELECTRICITY BILL & DISCONNECTION WARNING\n"
            "Consumer No: 170045892314 | Billing Unit: 4612 Pune Urban\n"
            "Bill Issue Date: 20/05/2026\n"
            "Last Due Date for Payment: 05/06/2026\n"
            "Current Bill Amount: Rs. 3,850.00\n"
            "Delayed Payment Charges: Rs. 400.00\n"
            "Total Amount Payable: Rs. 4,250.00\n"
            "If payment is not received on or before the due date, power supply may be disconnected "
            "as per Electricity Act norms without further notice. Pay online only through "
            "https://wss.mahadiscom.in or authorized bill collection centers."
        ),
    },
    {
        "id": "property-tax-missing",
        "title": "Municipal Property Tax Notice (Missing Details Test)",
        "category": "Civic / Tax",
        "text": (
            "BENGALURU MAHANAGARA PALIKE — PROPERTY TAX DEMAND NOTICE\n"
            "Assessment Year: 2026-27\n"
            "Property ID / SAS Application No: [SMUDGED / ILLEGIBLE ON SCAN]\n"
            "Notice Date: 01-08-2026\n"
            "Base Tax: Rs. 6,200 | Interest Penalty: Rs. 310 | Total Payable: Rs. 6,510\n"
            "Note: Pay before 20-08-2026 to avoid 2% monthly interest. "
            "Official portal link was cut off on the right margin of the page."
        ),
    },
    {
        "id": "trai-digital-arrest-scam",
        "title": "Fake TRAI / Cyber Cell 'Digital Arrest' Threat (Scam Test)",
        "category": "Suspected Scam",
        "text": (
            "URGENT FINAL NOTICE - TELECOM REGULATORY AUTHORITY (TRAI) & MUMBAI CYBER CELL\n"
            "Your mobile number will be disconnected within 2 hours due to illegal parcels. "
            "A CBI digital arrest warrant has been issued under your Aadhaar ID.\n"
            "Join immediate WhatsApp video verification with Officer Sharma (+91-9876500112) "
            "and install QuickSupport for clearance.\n"
            "Deposit refundable security fee of Rs. 25,000 immediately via UPI to "
            "clearance.officer99@okaxis or click http://bit.ly/trai-verify-now to avoid immediate arrest."
        ),
    },
]


_DEMO_SAMPLE_HASHES: set[str] = {
    hashlib.sha256(sample["text"].strip().encode("utf-8")).hexdigest()
    for sample in DEMO_SAMPLES
}


def _get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        first_ip = forwarded.split(",")[0].strip()
        if first_ip:
            return first_ip
    return request.client.host if request.client else "unknown"


def _enforce_rate_limit(client_ip: str, limit: int, window_seconds: int) -> None:
    now = time.monotonic()
    cutoff = now - window_seconds
    # Prune stale empty buckets periodically to keep memory bounded.
    if len(_RATE_BUCKETS) > 500:
        stale_ips = [ip for ip, q in _RATE_BUCKETS.items() if not q or q[-1] < cutoff]
        for ip in stale_ips:
            del _RATE_BUCKETS[ip]

    bucket = _RATE_BUCKETS[client_ip]
    while bucket and bucket[0] < cutoff:
        bucket.popleft()
    if len(bucket) >= limit:
        raise HTTPException(
            status_code=429,
            detail="Rate limit reached for document analysis. Please wait a few minutes before retrying.",
        )
    bucket.append(now)


@router.get("/samples")
def list_demo_samples() -> dict[str, list[dict[str, str]]]:
    """Return built-in Indian demo notices so anyone can test without uploading personal files."""
    return {"samples": DEMO_SAMPLES}


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_document(
    request: Request,
    file: Optional[UploadFile] = File(default=None),
    raw_text: Optional[str] = Form(default=None),
    language: Literal["en", "hi"] = Form(default="en"),
) -> AnalyzeResponse:
    """Validate input, run one Gemini extraction call, verify deterministically, and discard bytes."""
    settings = get_settings()
    client_ip = _get_client_ip(request)
    _enforce_rate_limit(client_ip, settings.rate_limit_requests, settings.rate_limit_window_seconds)

    file_bytes: Optional[bytes] = None
    filename: Optional[str] = None
    content_type: Optional[str] = None

    if file is not None:
        filename = file.filename
        content_type = file.content_type
        file_bytes = await file.read()
        await file.close()

    parsed_input = validate_and_prepare_input(
        file_bytes=file_bytes,
        filename=filename,
        content_type=content_type,
        raw_text=raw_text,
        settings=settings,
    )

    demo_cache_key: Optional[str] = None
    if parsed_input.mode == "text" and parsed_input.raw_text:
        text_hash = hashlib.sha256(parsed_input.raw_text.encode("utf-8")).hexdigest()
        if text_hash in _DEMO_SAMPLE_HASHES:
            demo_cache_key = f"{language}:{text_hash}"
            cached = _DEMO_RESPONSE_CACHE.get(demo_cache_key)
            if cached is not None:
                return cached

    try:
        extraction = analyze_with_gemini(
            parsed_input=parsed_input,
            language=language,
            settings=settings,
        )
        verification = verify_extraction(
            extraction,
            raw_text=parsed_input.raw_text,
        )
    except HTTPException:
        raise
    except Exception as exc:
        safe_detail = str(exc)
        if settings.gemini_api_key:
            safe_detail = safe_detail.replace(settings.gemini_api_key, "[REDACTED]")
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected analysis error ({type(exc).__name__}): {safe_detail}",
        ) from exc

    response_payload = AnalyzeResponse(
        extraction=extraction,
        verification=verification,
        source_mode=parsed_input.mode,
        source_text_preview=parsed_input.preview_text,
    )
    if demo_cache_key is not None:
        _DEMO_RESPONSE_CACHE[demo_cache_key] = response_payload
    return response_payload


@router.post("/reverify")
def reverify_document(payload: ReverifyRequest) -> dict[str, object]:
    """Re-run deterministic verification rules after user edits/confirmations (0 Gemini calls)."""
    verification = verify_extraction(
        payload.extraction,
        raw_text=payload.raw_text,
        confirmed_field_keys=payload.confirmed_field_keys,
    )
    return {
        "extraction": payload.extraction,
        "verification": verification,
    }


def _escape_ics(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace("\n", "\\n")
        .replace(",", "\\,")
        .replace(";", "\\;")
    )


@router.post("/export-ics")
def export_ics_reminder(payload: IcsExportRequest) -> Response:
    """Generate an RFC 5545 .ics all-day reminder for a confirmed document deadline."""
    event_date = datetime.strptime(payload.iso_date, "%Y-%m-%d").date()
    next_day = event_date + timedelta(days=1)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    summary = _escape_ics(payload.title)
    org_part = f"Organisation: {payload.organisation}\n" if payload.organisation else ""
    desc_text = f"{org_part}{payload.description or 'Action deadline from Notice2Action India.'}"
    escaped_desc = _escape_ics(desc_text)

    ics_content = (
        "BEGIN:VCALENDAR\r\n"
        "VERSION:2.0\r\n"
        "PRODID:-//Notice2Action India//Action Reminder//EN\r\n"
        "BEGIN:VEVENT\r\n"
        f"UID:notice2action-{event_date.strftime('%Y%m%d')}-{stamp}@notice2action.local\r\n"
        f"DTSTAMP:{stamp}\r\n"
        f"DTSTART;VALUE=DATE:{event_date.strftime('%Y%m%d')}\r\n"
        f"DTEND;VALUE=DATE:{next_day.strftime('%Y%m%d')}\r\n"
        f"SUMMARY:{summary}\r\n"
        f"DESCRIPTION:{escaped_desc}\r\n"
        "END:VEVENT\r\n"
        "END:VCALENDAR\r\n"
    )

    return Response(
        content=ics_content,
        media_type="text/calendar",
        headers={"Content-Disposition": f'attachment; filename="notice-deadline-{payload.iso_date}.ics"'},
    )
