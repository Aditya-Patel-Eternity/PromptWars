"""Deterministic verification engine (0 LLM calls) for Notice2Action India."""

from datetime import date, datetime, timedelta, timezone
import re
from typing import Optional
from urllib.parse import urlparse

from app.schemas.document import (
    ConfidenceLevel,
    ConfirmationPrompt,
    DocumentExtraction,
    VerificationCheck,
    VerificationReport,
)

# IST is UTC+05:30 year-round (no DST), avoiding Windows tzdata dependency.
IST = timezone(timedelta(hours=5, minutes=30), name="IST")

# Recognized Indian government/civic/utility domain suffixes & major official portals.
OFFICIAL_DOMAIN_SUFFIXES = (".gov.in", ".nic.in", ".ac.in", ".org.in")
OFFICIAL_UTILITY_DOMAINS = {
    "mahadiscom.in",
    "wss.mahadiscom.in",
    "bescom.co.in",
    "bescom.karnataka.gov.in",
    "tatapower.com",
    "tatapower-ddl.com",
    "bsesdelhi.com",
    "cesc.co.in",
    "adanielectricity.com",
    "torrentpower.com",
    "parivahan.gov.in",
    "echallan.parivahan.gov.in",
    "incometax.gov.in",
    "uidai.gov.in",
    "cybercrime.gov.in",
    "mca.gov.in",
    "epfindia.gov.in",
}

SHORTENER_DOMAINS = {
    "bit.ly",
    "tinyurl.com",
    "cutt.ly",
    "t.co",
    "rb.gy",
    "goo.gl",
    "shorturl.at",
    "is.gd",
}
SUSPICIOUS_TLDS = (".xyz", ".top", ".click", ".loan", ".buzz", ".gq", ".tk", ".ml")

SCAM_PHRASE_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"\bdigital\s+arrest\b", re.IGNORECASE),
        "Mentions 'digital arrest' — Indian law enforcement never conducts arrests over video/phone.",
    ),
    (
        re.compile(r"\b(cbi|ed|narcotics|cyber\s*cell|trai)\b.{0,50}\b(arrest|warrant|block|suspend|disconnect)\b", re.IGNORECASE),
        "Combines agency name-dropping with urgent arrest/disconnection threats.",
    ),
    (
        re.compile(r"\b(within|in)\s*(2|two|24)\s*hours?\b.{0,40}\b(disconnect|block|suspend|legal|arrest)\b", re.IGNORECASE),
        "Uses high-pressure short-deadline threats (e.g., 'within 2 hours') typical of utility/KYC scams.",
    ),
    (
        re.compile(r"\b(anydesk|teamviewer|quicksupport|rustdesk)\b", re.IGNORECASE),
        "Mentions remote screen-sharing apps, which legitimate agencies never ask you to install.",
    ),
    (
        re.compile(r"\b(whatsapp\s+video|skype\s+call|video\s+verification)\b", re.IGNORECASE),
        "Requests video-call verification or interrogation, a common impersonation scam indicator.",
    ),
    (
        re.compile(r"[a-zA-Z0-9._-]+@(okaxis|okicici|oksbi|okhdfcbank|ybl|ibl|axl|paytm)\b", re.IGNORECASE),
        "Mentions a personal-style UPI handle instead of an official portal payment workflow.",
    ),
    (
        re.compile(r"\b(gift\s*card|crypto|bitcoin|usdt)\b", re.IGNORECASE),
        "Requests payment via gift cards or cryptocurrency, which official Indian agencies never accept.",
    ),
]

NUMERIC_DATE_PATTERN = re.compile(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})\b")
URL_PATTERN = re.compile(r"https?://[^\s<>\"']+|(?:www\.)[^\s<>\"']+", re.IGNORECASE)
NUMBER_PATTERN = re.compile(r"\d[\d,]*(?:\.\d+)?")


def _normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def _extract_host(url: str) -> str:
    candidate = url if url.lower().startswith(("http://", "https://")) else f"https://{url}"
    try:
        parsed = urlparse(candidate)
        host = (parsed.hostname or "").lower()
    except ValueError:
        return ""
    return host.removeprefix("www.")


def _is_official_indian_domain(host: str) -> bool:
    if not host:
        return False
    if any(host == domain or host.endswith(f".{domain}") for domain in OFFICIAL_UTILITY_DOMAINS):
        return True
    return any(host.endswith(suffix) for suffix in OFFICIAL_DOMAIN_SUFFIXES)


def _is_suspicious_link(url: str, host: str) -> Optional[str]:
    lowered_url = url.lower()
    if lowered_url.endswith(".apk") or ".apk?" in lowered_url:
        return f"Link points to an Android APK installer ({url}) — high malware risk."
    if host in SHORTENER_DOMAINS:
        return f"Uses a URL shortener ({host}) that hides the true destination."
    if any(host.endswith(tld) for tld in SUSPICIOUS_TLDS):
        return f"Uses an unverified/high-risk top-level domain ({host})."
    if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", host):
        return f"Uses a raw IP address URL ({host}) instead of an official domain."
    return None


def _parse_indian_number(raw_text: str) -> Optional[float]:
    matches = NUMBER_PATTERN.findall(raw_text)
    if not matches:
        return None
    # Take the longest numeric group (most likely the primary currency figure).
    candidate = max(matches, key=len).replace(",", "")
    try:
        return float(candidate)
    except ValueError:
        return None


def _check_ambiguity_in_raw_date(raw_text: str) -> bool:
    match = NUMERIC_DATE_PATTERN.search(raw_text)
    if not match:
        return False
    first = int(match.group(1))
    second = int(match.group(2))
    return 1 <= first <= 12 and 1 <= second <= 12 and first != second


def verify_extraction(
    extraction: DocumentExtraction,
    *,
    raw_text: Optional[str] = None,
    confirmed_field_keys: Optional[list[str]] = None,
    today_ist: Optional[date] = None,
) -> VerificationReport:
    """Run deterministic checks on Gemini output and build human confirmation prompts."""
    today = today_ist or datetime.now(IST).date()
    confirmed_set = set(confirmed_field_keys or [])

    checks: list[VerificationCheck] = []
    prompts: list[ConfirmationPrompt] = []
    scam_signals: list[str] = []
    official_domains: list[str] = []
    suspicious_links: list[str] = []

    # 1. Issuing organisation & reference completeness check
    org = extraction.issuing_organisation
    if org.is_missing_or_unreadable or not org.value:
        checks.append(
            VerificationCheck(
                rule_id="completeness_org",
                label="Issuing Organisation Check",
                status="warning",
                detail="Issuing organisation is missing or unreadable in the document.",
            )
        )
        prompts.append(
            ConfirmationPrompt(
                field_key="issuing_organisation",
                label="Issuing Organisation",
                current_value=org.value,
                reason="Missing or unreadable sender name — confirm who issued this document.",
                confirmed="issuing_organisation" in confirmed_set,
            )
        )
    else:
        if org.confidence != ConfidenceLevel.HIGH:
            prompts.append(
                ConfirmationPrompt(
                    field_key="issuing_organisation",
                    label="Issuing Organisation",
                    current_value=org.value,
                    reason=f"Extracted with {org.confidence.value} confidence — confirm spelling.",
                    confirmed="issuing_organisation" in confirmed_set,
                )
            )
        checks.append(
            VerificationCheck(
                rule_id="completeness_org",
                label="Issuing Organisation Check",
                status="pass",
                detail=f"Sender identified as '{org.value}' (AI confidence: {org.confidence.value}).",
            )
        )

    if not extraction.reference_numbers or all(
        ref.is_missing_or_unreadable or not ref.value for ref in extraction.reference_numbers
    ):
        if extraction.document_type in {
            "electricity_bill",
            "water_gas_bill",
            "municipal_tax",
            "traffic_challan",
            "legal_or_court_notice",
        }:
            checks.append(
                VerificationCheck(
                    rule_id="completeness_ref",
                    label="Reference / Consumer ID Check",
                    status="warning",
                    detail="No readable consumer, bill, or reference ID was found for this notice type.",
                )
            )
            prompts.append(
                ConfirmationPrompt(
                    field_key="reference_numbers",
                    label="Consumer / Reference Number",
                    current_value=None,
                    reason="No readable reference ID extracted — check the original document before paying.",
                    confirmed="reference_numbers" in confirmed_set,
                )
            )
    else:
        for idx, ref in enumerate(extraction.reference_numbers):
            if ref.is_missing_or_unreadable or ref.confidence != ConfidenceLevel.HIGH or not ref.value:
                key = f"reference_{idx}"
                prompts.append(
                    ConfirmationPrompt(
                        field_key=key,
                        label=ref.label or "Reference Number",
                        current_value=ref.value,
                        reason="Reference ID has uncertainty or missing characters — verify digits manually.",
                        confirmed=key in confirmed_set,
                    )
                )

    # 2. Date sanity, ambiguity (DD/MM vs MM/DD), and logical ordering checks
    parsed_dates_by_label: list[tuple[str, date]] = []
    if not extraction.dates:
        checks.append(
            VerificationCheck(
                rule_id="date_presence",
                label="Date & Deadline Check",
                status="info",
                detail="No explicit dates or deadlines were extracted from this document.",
            )
        )
    else:
        for idx, item in enumerate(extraction.dates):
            key = f"date_{idx}"
            ambiguous = item.is_ambiguous_format or _check_ambiguity_in_raw_date(item.raw_text)
            parsed_iso: Optional[date] = None
            if item.iso_date_guess:
                try:
                    parsed_iso = date.fromisoformat(item.iso_date_guess)
                    parsed_dates_by_label.append((item.label.lower(), parsed_iso))
                except ValueError:
                    checks.append(
                        VerificationCheck(
                            rule_id=f"date_format_{idx}",
                            label=f"Date Format Check ({item.label})",
                            status="warning",
                            detail=f"Extracted ISO date '{item.iso_date_guess}' is not a valid calendar date.",
                        )
                    )
                    prompts.append(
                        ConfirmationPrompt(
                            field_key=key,
                            label=item.label,
                            current_value=item.raw_text,
                            reason="Could not parse a valid calendar date.",
                            confirmed=key in confirmed_set,
                        )
                    )
                    continue

            if ambiguous:
                checks.append(
                    VerificationCheck(
                        rule_id=f"date_ambiguity_{idx}",
                        label=f"Indian Date Format Check ({item.label})",
                        status="warning",
                        detail=(
                            f"'{item.raw_text}' could be DD/MM/YYYY (Indian standard) or MM/DD/YYYY. "
                            "Confirm the intended calendar date."
                        ),
                    )
                )
                prompts.append(
                    ConfirmationPrompt(
                        field_key=key,
                        label=item.label,
                        current_value=item.iso_date_guess or item.raw_text,
                        reason=f"Numeric date '{item.raw_text}' is ambiguous between DD/MM and MM/DD.",
                        confirmed=key in confirmed_set,
                    )
                )
            elif item.confidence != ConfidenceLevel.HIGH or not parsed_iso:
                prompts.append(
                    ConfirmationPrompt(
                        field_key=key,
                        label=item.label,
                        current_value=item.iso_date_guess or item.raw_text,
                        reason="Date extracted with medium/low confidence — verify against original document.",
                        confirmed=key in confirmed_set,
                    )
                )

            if parsed_iso and any(w in item.label.lower() for w in ("due", "deadline", "last", "hearing", "pay")):
                if parsed_iso < today:
                    checks.append(
                        VerificationCheck(
                            rule_id=f"date_past_{idx}",
                            label=f"Deadline Currency Check ({item.label})",
                            status="warning",
                            detail=f"Deadline {parsed_iso.isoformat()} appears to have passed (today IST: {today.isoformat()}).",
                        )
                    )
                else:
                    checks.append(
                        VerificationCheck(
                            rule_id=f"date_valid_{idx}",
                            label=f"Deadline Currency Check ({item.label})",
                            status="pass",
                            detail=f"Deadline {parsed_iso.isoformat()} is upcoming relative to today IST ({today.isoformat()}).",
                        )
                    )

    issue_dates = [d for lbl, d in parsed_dates_by_label if any(w in lbl for w in ("issue", "bill", "notice"))]
    due_dates = [d for lbl, d in parsed_dates_by_label if any(w in lbl for w in ("due", "deadline", "last"))]
    if issue_dates and due_dates and min(issue_dates) > max(due_dates):
        checks.append(
            VerificationCheck(
                rule_id="date_order",
                label="Date Order Consistency",
                status="alert",
                detail="Extracted issue/bill date is later than the due date. Check both dates carefully.",
            )
        )

    # 3. Amount parsing & math consistency checks
    total_candidates: list[float] = []
    component_candidates: list[float] = []
    for idx, amt in enumerate(extraction.amounts):
        key = f"amount_{idx}"
        parsed_num = _parse_indian_number(amt.raw_text)
        if amt.numeric_value is None or amt.confidence != ConfidenceLevel.HIGH:
            prompts.append(
                ConfirmationPrompt(
                    field_key=key,
                    label=amt.label,
                    current_value=amt.raw_text,
                    reason="Amount is unreadable or low/medium confidence — confirm exact digits.",
                    confirmed=key in confirmed_set,
                )
            )
        elif parsed_num is not None and abs(parsed_num - amt.numeric_value) > 1.0:
            checks.append(
                VerificationCheck(
                    rule_id=f"amount_mismatch_{idx}",
                    label=f"Amount Parse Check ({amt.label})",
                    status="alert",
                    detail=f"Printed text '{amt.raw_text}' ({parsed_num:,.2f}) differs from numeric value ({amt.numeric_value:,.2f}).",
                )
            )
            prompts.append(
                ConfirmationPrompt(
                    field_key=key,
                    label=amt.label,
                    current_value=amt.raw_text,
                    reason="Printed amount digits do not match parsed numeric value.",
                    confirmed=key in confirmed_set,
                )
            )
        else:
            checks.append(
                VerificationCheck(
                    rule_id=f"amount_parse_{idx}",
                    label=f"Amount Parse Check ({amt.label})",
                    status="pass",
                    detail=f"Parsed amount {amt.currency} {amt.numeric_value:,.2f} matches '{amt.raw_text}'.",
                )
            )

        if amt.numeric_value is not None:
            if amt.numeric_value < 0:
                checks.append(
                    VerificationCheck(
                        rule_id=f"amount_negative_{idx}",
                        label=f"Negative Amount Check ({amt.label})",
                        status="warning",
                        detail=f"Extracted amount {amt.numeric_value} is negative — check if it is a credit/refund.",
                    )
                )
            lbl_lower = amt.label.lower()
            if "total" in lbl_lower or "payable" in lbl_lower or "net" in lbl_lower:
                total_candidates.append(amt.numeric_value)
            else:
                component_candidates.append(amt.numeric_value)

    if len(total_candidates) == 1 and len(component_candidates) >= 2:
        total_val = total_candidates[0]
        comp_sum = sum(component_candidates)
        if abs(comp_sum - total_val) <= 1.0:
            checks.append(
                VerificationCheck(
                    rule_id="amount_sum_check",
                    label="Line-Item Total Consistency",
                    status="pass",
                    detail=f"Component amounts sum to {comp_sum:,.2f}, matching total {total_val:,.2f}.",
                )
            )
        else:
            checks.append(
                VerificationCheck(
                    rule_id="amount_sum_check",
                    label="Line-Item Total Consistency",
                    status="warning",
                    detail=(
                        f"Component amounts sum to {comp_sum:,.2f} while total says {total_val:,.2f}. "
                        "Check for rebates, arrears, or taxes."
                    ),
                )
            )

    # 4. Indian official domain & scam heuristic checks
    combined_text_parts: list[str] = []
    if raw_text:
        combined_text_parts.append(raw_text)
    combined_text_parts.extend(extraction.contacts_and_links)
    combined_text_parts.extend(extraction.payment_methods_mentioned)
    combined_text_parts.extend(action.description for action in extraction.instructions_and_actions)
    combined_text = "\n".join(combined_text_parts)

    discovered_urls = set(URL_PATTERN.findall(combined_text))
    for contact in extraction.contacts_and_links:
        if "." in contact and "@" not in contact and " " not in contact.strip():
            discovered_urls.add(contact.strip())

    for url in sorted(discovered_urls):
        host = _extract_host(url)
        if not host:
            continue
        suspicious_reason = _is_suspicious_link(url, host)
        if suspicious_reason:
            suspicious_links.append(url)
            scam_signals.append(suspicious_reason)
        elif _is_official_indian_domain(host):
            official_domains.append(host)

    if official_domains:
        checks.append(
            VerificationCheck(
                rule_id="official_domain_pattern",
                label="Indian Official Domain Check",
                status="pass",
                detail=(
                    f"Found domain(s) matching known Indian government/utility patterns: {', '.join(sorted(set(official_domains)))}. "
                    "Always type or verify the exact URL in your browser before logging in."
                ),
            )
        )

    for pattern, reason in SCAM_PHRASE_PATTERNS:
        if pattern.search(combined_text):
            scam_signals.append(reason)

    if extraction.document_type == "suspected_scam" and not scam_signals:
        scam_signals.append("Document was classified as a potential scam based on content cues.")

    if scam_signals:
        checks.append(
            VerificationCheck(
                rule_id="scam_heuristics",
                label="Scam & Pressure Pattern Check",
                status="alert",
                detail=f"Detected {len(scam_signals)} red-flag pattern(s). Do NOT pay or share OTPs/screen access.",
            )
        )
    else:
        checks.append(
            VerificationCheck(
                rule_id="scam_heuristics",
                label="Scam & Pressure Pattern Check",
                status="pass",
                detail="No common 'digital arrest', shortlink, or personal-UPI scam phrases detected by rules.",
            )
        )

    # 5. Source-quote grounding check (when raw_text is available)
    if raw_text:
        normalized_source = _normalize_ws(raw_text)
        ungrounded: list[str] = []
        quotes_checked = 0
        candidate_quotes = [org.source_quote] + [d.source_quote for d in extraction.dates] + [a.source_quote for a in extraction.amounts]
        for quote in candidate_quotes:
            if quote and len(quote.strip()) >= 3:
                quotes_checked += 1
                if _normalize_ws(quote) not in normalized_source:
                    ungrounded.append(quote.strip())

        if ungrounded:
            checks.append(
                VerificationCheck(
                    rule_id="source_quote_grounding",
                    label="Source Text Grounding Check",
                    status="warning",
                    detail=f"{len(ungrounded)} extracted quote(s) did not match the pasted text verbatim: {', '.join(ungrounded[:3])}",
                )
            )
        elif quotes_checked > 0:
            checks.append(
                VerificationCheck(
                    rule_id="source_quote_grounding",
                    label="Source Text Grounding Check",
                    status="pass",
                    detail=f"Verified {quotes_checked} extracted source quote(s) appear verbatim in the input text.",
                )
            )

    # 6. Gaps noted by Gemini also trigger explicit confirmation visibility
    for idx, gap in enumerate(extraction.uncertainties_and_gaps):
        key = f"gap_{idx}"
        prompts.append(
            ConfirmationPrompt(
                field_key=key,
                label=f"Document Uncertainty #{idx + 1}",
                current_value=None,
                reason=gap,
                confirmed=key in confirmed_set,
            )
        )

    # Deduplicate prompts by field_key while preserving order.
    deduped_prompts: list[ConfirmationPrompt] = []
    seen_keys: set[str] = set()
    for prompt in prompts:
        if prompt.field_key not in seen_keys:
            seen_keys.add(prompt.field_key)
            deduped_prompts.append(prompt)

    confirmed_count = sum(1 for p in deduped_prompts if p.confirmed)
    unconfirmed_count = len(deduped_prompts) - confirmed_count
    has_alert = any(c.status == "alert" for c in checks)
    has_warning = any(c.status == "warning" for c in checks)

    if has_alert:
        overall_status = "warning_detected"
    elif unconfirmed_count > 0 or has_warning:
        overall_status = "needs_confirmation"
    else:
        overall_status = "verified_consistent"

    requires_confirmation = len(deduped_prompts) > 0
    report_ready = unconfirmed_count == 0 and not scam_signals

    return VerificationReport(
        overall_status=overall_status,
        checks=checks,
        confirmation_prompts=deduped_prompts,
        scam_signals=sorted(set(scam_signals)),
        official_domains_found=sorted(set(official_domains)),
        suspicious_links_found=sorted(set(suspicious_links)),
        requires_human_confirmation=requires_confirmation,
        human_confirmed_count=confirmed_count,
        report_ready=report_ready,
    )
