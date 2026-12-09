"""Pydantic v2 schemas for Gemini structured extraction, deterministic verification, and API I/O."""

from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field


class ConfidenceLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


DocumentType = Literal[
    "electricity_bill",
    "water_gas_bill",
    "municipal_tax",
    "traffic_challan",
    "bank_or_kyc_notice",
    "government_benefit",
    "legal_or_court_notice",
    "housing_society",
    "suspected_scam",
    "other",
]


class ExtractedTextField(BaseModel):
    """A structured text field extracted strictly from the document."""

    value: Optional[str] = None
    confidence: ConfidenceLevel = ConfidenceLevel.LOW
    is_missing_or_unreadable: bool = False
    source_quote: Optional[str] = None


class LabeledReference(BaseModel):
    """Reference/account/challan/consumer identifier."""

    label: str
    value: Optional[str] = None
    confidence: ConfidenceLevel = ConfidenceLevel.LOW
    is_missing_or_unreadable: bool = False
    source_quote: Optional[str] = None


class ExtractedDate(BaseModel):
    """Date or deadline extracted from the document."""

    label: str
    raw_text: str
    iso_date_guess: Optional[str] = None
    is_ambiguous_format: bool = False
    confidence: ConfidenceLevel = ConfidenceLevel.LOW
    source_quote: Optional[str] = None


class ExtractedAmount(BaseModel):
    """Monetary amount extracted from the document."""

    label: str
    currency: str = "INR"
    numeric_value: Optional[float] = None
    raw_text: str
    confidence: ConfidenceLevel = ConfidenceLevel.LOW
    source_quote: Optional[str] = None


class PlainLanguageSummary(BaseModel):
    """Simple explanation of the document without legal advice."""

    what_it_is: str
    who_sent_it: str
    why_received: str
    if_ignored: str
    language: Literal["en", "hi"] = "en"


class ActionItem(BaseModel):
    """A single prioritised practical next step."""

    priority: Literal["urgent", "high", "normal"]
    title: str
    description: str
    depends_on_field: Optional[str] = None


class DocumentExtraction(BaseModel):
    """Strict Gemini structured output schema for Notice2Action India."""

    document_type: DocumentType
    issuing_organisation: ExtractedTextField
    reference_numbers: list[LabeledReference] = Field(default_factory=list)
    dates: list[ExtractedDate] = Field(default_factory=list)
    amounts: list[ExtractedAmount] = Field(default_factory=list)
    contacts_and_links: list[str] = Field(default_factory=list)
    payment_methods_mentioned: list[str] = Field(default_factory=list)
    plain_language_summary: PlainLanguageSummary
    instructions_and_actions: list[ActionItem] = Field(default_factory=list)
    uncertainties_and_gaps: list[str] = Field(default_factory=list)


class VerificationCheck(BaseModel):
    """Output of a single deterministic verification rule."""

    rule_id: str
    label: str
    status: Literal["pass", "warning", "alert", "info"]
    detail: str
    source: Literal["deterministic_rule"] = "deterministic_rule"


class ConfirmationPrompt(BaseModel):
    """A field or warning requiring explicit human review before acting."""

    field_key: str
    label: str
    current_value: Optional[str] = None
    reason: str
    confirmed: bool = False


class VerificationReport(BaseModel):
    """Complete deterministic verification summary kept separate from AI extraction."""

    overall_status: Literal["verified_consistent", "needs_confirmation", "warning_detected"]
    checks: list[VerificationCheck] = Field(default_factory=list)
    confirmation_prompts: list[ConfirmationPrompt] = Field(default_factory=list)
    scam_signals: list[str] = Field(default_factory=list)
    official_domains_found: list[str] = Field(default_factory=list)
    suspicious_links_found: list[str] = Field(default_factory=list)
    requires_human_confirmation: bool = True
    human_confirmed_count: int = 0
    report_ready: bool = False
    trust_notice: str = (
        "AI-extracted values and deterministic rule checks are informational aids only. "
        "They do not prove legal authenticity or replace official/legal verification."
    )


class AnalyzeResponse(BaseModel):
    """Combined API response for POST /api/analyze."""

    extraction: DocumentExtraction
    verification: VerificationReport
    source_mode: Literal["file", "text"]
    source_text_preview: Optional[str] = None
    safety_disclaimer: str = (
        "Notice2Action India provides plain-language clarity and rule-based checks only—not legal advice. "
        "Verify critical deadlines, amounts, and official portals directly before making payments."
    )


class ReverifyRequest(BaseModel):
    """Request payload for POST /api/reverify (0 Gemini API calls)."""

    extraction: DocumentExtraction
    confirmed_field_keys: list[str] = Field(default_factory=list)
    raw_text: Optional[str] = None


class IcsExportRequest(BaseModel):
    """Request payload to export a confirmed deadline as an .ics calendar event."""

    title: str = Field(min_length=1, max_length=160)
    iso_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    organisation: Optional[str] = Field(default=None, max_length=160)
    description: Optional[str] = Field(default=None, max_length=1000)
