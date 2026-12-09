"""Unit tests for document input validation and deterministic verification rules."""

from datetime import date
from pathlib import Path
import sys

from fastapi import HTTPException
import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings
from app.schemas.document import (
    ActionItem,
    ConfidenceLevel,
    DocumentExtraction,
    ExtractedAmount,
    ExtractedDate,
    ExtractedTextField,
    LabeledReference,
    PlainLanguageSummary,
)
from app.services.document_parser import validate_and_prepare_input
from app.services.verification import verify_extraction


def _sample_extraction(**overrides: object) -> DocumentExtraction:
    base = DocumentExtraction(
        document_type="electricity_bill",
        issuing_organisation=ExtractedTextField(
            value="MSEDCL",
            confidence=ConfidenceLevel.HIGH,
            is_missing_or_unreadable=False,
            source_quote="MAHARASHTRA STATE ELECTRICITY DISTRIBUTION CO. LTD. (MSEDCL)",
        ),
        reference_numbers=[
            LabeledReference(
                label="Consumer No",
                value="170045892314",
                confidence=ConfidenceLevel.HIGH,
                is_missing_or_unreadable=False,
                source_quote="Consumer No: 170045892314",
            )
        ],
        dates=[
            ExtractedDate(
                label="Bill Issue Date",
                raw_text="20/05/2026",
                iso_date_guess="2026-05-20",
                is_ambiguous_format=False,
                confidence=ConfidenceLevel.HIGH,
                source_quote="Bill Issue Date: 20/05/2026",
            ),
            ExtractedDate(
                label="Last Due Date",
                raw_text="05/06/2026",
                iso_date_guess="2026-06-05",
                is_ambiguous_format=False,
                confidence=ConfidenceLevel.HIGH,
                source_quote="Last Due Date for Payment: 05/06/2026",
            ),
        ],
        amounts=[
            ExtractedAmount(
                label="Current Bill Amount",
                currency="INR",
                numeric_value=3850.0,
                raw_text="Rs. 3,850.00",
                confidence=ConfidenceLevel.HIGH,
                source_quote="Current Bill Amount: Rs. 3,850.00",
            ),
            ExtractedAmount(
                label="Delayed Payment Charges",
                currency="INR",
                numeric_value=400.0,
                raw_text="Rs. 400.00",
                confidence=ConfidenceLevel.HIGH,
                source_quote="Delayed Payment Charges: Rs. 400.00",
            ),
            ExtractedAmount(
                label="Total Amount Payable",
                currency="INR",
                numeric_value=4250.0,
                raw_text="Rs. 4,250.00",
                confidence=ConfidenceLevel.HIGH,
                source_quote="Total Amount Payable: Rs. 4,250.00",
            ),
        ],
        contacts_and_links=["https://wss.mahadiscom.in"],
        payment_methods_mentioned=["Official portal"],
        plain_language_summary=PlainLanguageSummary(
            what_it_is="Overdue electricity bill notice",
            who_sent_it="MSEDCL",
            why_received="Previous bill appears unpaid",
            if_ignored="Power supply may be disconnected",
            language="en",
        ),
        instructions_and_actions=[
            ActionItem(
                priority="urgent",
                title="Verify consumer number and pay on official portal",
                description="Use https://wss.mahadiscom.in directly.",
                depends_on_field="date_1",
            )
        ],
        uncertainties_and_gaps=[],
    )
    return base.model_copy(update=overrides)


def test_input_validation_rejects_empty_and_spoofed_files() -> None:
    settings = Settings(max_file_size_bytes=1024)

    with pytest.raises(HTTPException) as empty_exc:
        validate_and_prepare_input(
            file_bytes=None,
            filename=None,
            content_type=None,
            raw_text="   ",
            settings=settings,
        )
    assert empty_exc.value.status_code == 400

    with pytest.raises(HTTPException) as size_exc:
        validate_and_prepare_input(
            file_bytes=b"%PDF-" + b"a" * 2048,
            filename="notice.pdf",
            content_type="application/pdf",
            raw_text=None,
            settings=settings,
        )
    assert size_exc.value.status_code == 413

    with pytest.raises(HTTPException) as magic_exc:
        validate_and_prepare_input(
            file_bytes=b"NOT_A_REAL_PDF",
            filename="fake.pdf",
            content_type="application/pdf",
            raw_text=None,
            settings=settings,
        )
    assert magic_exc.value.status_code == 400


def test_input_validation_accepts_valid_pdf_and_text() -> None:
    settings = Settings()
    parsed_pdf = validate_and_prepare_input(
        file_bytes=b"%PDF-1.4\n%test",
        filename="bill.pdf",
        content_type="application/octet-stream",
        raw_text=None,
        settings=settings,
    )
    assert parsed_pdf.mode == "file"
    assert parsed_pdf.mime_type == "application/pdf"

    parsed_text = validate_and_prepare_input(
        file_bytes=None,
        filename=None,
        content_type=None,
        raw_text="  Electricity bill Rs. 500  ",
        settings=settings,
    )
    assert parsed_text.mode == "text"
    assert parsed_text.raw_text == "Electricity bill Rs. 500"


def test_verifier_detects_ambiguous_indian_date_and_unlocks_on_confirm() -> None:
    extraction = _sample_extraction()
    raw_text = (
        "MAHARASHTRA STATE ELECTRICITY DISTRIBUTION CO. LTD. (MSEDCL)\n"
        "Consumer No: 170045892314\n"
        "Bill Issue Date: 20/05/2026\n"
        "Last Due Date for Payment: 05/06/2026\n"
        "Current Bill Amount: Rs. 3,850.00 Delayed Payment Charges: Rs. 400.00 "
        "Total Amount Payable: Rs. 4,250.00 https://wss.mahadiscom.in"
    )

    report = verify_extraction(extraction, raw_text=raw_text, today_ist=date(2026, 5, 25))
    rule_ids = {c.rule_id: c for c in report.checks}

    assert rule_ids["date_ambiguity_1"].status == "warning"
    assert rule_ids["amount_sum_check"].status == "pass"
    assert rule_ids["official_domain_pattern"].status == "pass"
    assert rule_ids["source_quote_grounding"].status == "pass"
    assert report.requires_human_confirmation is True
    assert report.report_ready is False
    assert [p.field_key for p in report.confirmation_prompts] == ["date_1"]

    confirmed_report = verify_extraction(
        extraction,
        raw_text=raw_text,
        confirmed_field_keys=["date_1"],
        today_ist=date(2026, 5, 25),
    )
    assert confirmed_report.human_confirmed_count == 1
    assert confirmed_report.report_ready is True
    assert confirmed_report.overall_status == "needs_confirmation"


def test_verifier_flags_scam_signals_and_blocks_report_ready() -> None:
    scam_text = (
        "URGENT: Your mobile will disconnect within 2 hours. "
        "CBI digital arrest warrant issued. Join WhatsApp video verification and "
        "install QuickSupport. Pay Rs. 25,000 via UPI clearance.officer99@okaxis "
        "or click http://bit.ly/trai-verify-now"
    )
    extraction = _sample_extraction(
        document_type="suspected_scam",
        contacts_and_links=["http://bit.ly/trai-verify-now"],
        payment_methods_mentioned=["clearance.officer99@okaxis"],
    )

    report = verify_extraction(extraction, raw_text=scam_text, today_ist=date(2026, 5, 25))
    assert report.overall_status == "warning_detected"
    assert len(report.scam_signals) >= 4
    assert "http://bit.ly/trai-verify-now" in report.suspicious_links_found
    assert report.report_ready is False


def test_verifier_catches_amount_mismatch_and_inverted_dates() -> None:
    extraction = _sample_extraction(
        dates=[
            ExtractedDate(
                label="Bill Issue Date",
                raw_text="25/06/2026",
                iso_date_guess="2026-06-25",
                is_ambiguous_format=False,
                confidence=ConfidenceLevel.HIGH,
            ),
            ExtractedDate(
                label="Due Date",
                raw_text="20/06/2026",
                iso_date_guess="2026-06-20",
                is_ambiguous_format=False,
                confidence=ConfidenceLevel.HIGH,
            ),
        ],
        amounts=[
            ExtractedAmount(
                label="Total Amount Payable",
                currency="INR",
                numeric_value=9999.0,
                raw_text="Rs. 4,250.00",
                confidence=ConfidenceLevel.HIGH,
            )
        ],
    )

    report = verify_extraction(extraction, today_ist=date(2026, 5, 25))
    rule_ids = {c.rule_id for c in report.checks}
    assert "date_order" in rule_ids
    assert "amount_mismatch_0" in rule_ids
    assert report.overall_status == "warning_detected"


def test_verifier_handles_malformed_urls_without_crashing() -> None:
    extraction = _sample_extraction(
        contacts_and_links=["http://[invalid-bracket-url]/test", "https://example.com/[id]"]
    )
    report = verify_extraction(extraction, today_ist=date(2026, 5, 25))
    assert report.overall_status in {"verified_consistent", "needs_confirmation", "warning_detected"}
