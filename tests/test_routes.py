"""Unit tests for document routes (samples, reverify, and .ics export)."""

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.routes.document import export_ics_reminder, list_demo_samples, reverify_document
from app.schemas.document import (
    ConfidenceLevel,
    DocumentExtraction,
    ExtractedDate,
    ExtractedTextField,
    IcsExportRequest,
    PlainLanguageSummary,
    ReverifyRequest,
)


def test_list_demo_samples_returns_three_indian_examples() -> None:
    result = list_demo_samples()
    samples = result["samples"]
    assert len(samples) == 3
    ids = {s["id"] for s in samples}
    assert ids == {"electricity-notice", "property-tax-missing", "trai-digital-arrest-scam"}


def test_reverify_route_updates_confirmation_state_without_gemini() -> None:
    extraction = DocumentExtraction(
        document_type="municipal_tax",
        issuing_organisation=ExtractedTextField(
            value="BBMP",
            confidence=ConfidenceLevel.HIGH,
            is_missing_or_unreadable=False,
        ),
        dates=[
            ExtractedDate(
                label="Due Date",
                raw_text="05/06/2026",
                iso_date_guess="2026-06-05",
                is_ambiguous_format=True,
                confidence=ConfidenceLevel.HIGH,
            )
        ],
        plain_language_summary=PlainLanguageSummary(
            what_it_is="Property tax demand notice",
            who_sent_it="BBMP",
            why_received="Annual tax due",
            if_ignored="Monthly penalty applies",
            language="en",
        ),
        uncertainties_and_gaps=["Property ID is smudged"],
    )

    response = reverify_document(
        ReverifyRequest(
            extraction=extraction,
            confirmed_field_keys=["reference_numbers", "date_0", "gap_0"],
        )
    )
    verification = response["verification"]
    assert verification.human_confirmed_count == 3
    assert verification.report_ready is True


def test_export_ics_reminder_builds_valid_calendar_payload() -> None:
    response = export_ics_reminder(
        IcsExportRequest(
            title="Pay MSEDCL Electricity Bill",
            iso_date="2026-06-05",
            organisation="MSEDCL",
            description="Confirm consumer ID before paying.",
        )
    )
    assert response.media_type == "text/calendar"
    body = response.body.decode("utf-8")
    assert "BEGIN:VCALENDAR" in body
    assert "DTSTART;VALUE=DATE:20260605" in body
    assert "SUMMARY:Pay MSEDCL Electricity Bill" in body
