"""Single-call Gemini multimodal structured extraction service."""

import time
from typing import Literal

from fastapi import HTTPException
from google import genai
from google.genai import errors, types
from pydantic import ValidationError

from app.core.config import Settings
from app.schemas.document import DocumentExtraction
from app.services.document_parser import ParsedDocumentInput

PLACEHOLDER_KEY = "your_gemini_api_key_here"
TRANSIENT_CODES = {500, 503, 504}
FALLBACK_MODELS = ("gemini-3.5-flash", "gemini-2.5-flash-lite")

SYSTEM_INSTRUCTION = """You are Notice2Action India, an assistive document-understanding parser for Indian citizens.
Your job is ONLY to extract facts explicitly visible in the provided document (image, PDF, or text) and explain them in plain language.

STRICT SAFETY & ACCURACY RULES:
1. NEVER invent, guess, or fill in missing dates, amounts, consumer/reference numbers, phone numbers, URLs, or sender names.
2. If a field is missing, cut off, or blurry/unreadable, set its value to null, set is_missing_or_unreadable=true, confidence="low", and explain what is missing in uncertainties_and_gaps.
3. For every extracted field, date, and amount, copy a short exact verbatim `source_quote` from the document whenever readable.
4. For numeric dates like 04/05/2026 or 05-06-2026 where both day and month are <= 12, set is_ambiguous_format=true unless the month name is spelled out or unambiguously stated elsewhere in the document.
5. NEVER declare a document legally authentic or claim official verification. If it shows common fraud/pressure signs (threats of immediate arrest, personal UPI payment requests, suspicious short links), classify document_type as "suspected_scam" or note the concern neutrally.
6. NEVER provide legal advice. Suggest practical verification and safe next steps (e.g., checking the official portal independently, confirming consumer number, contacting verified helpline).
7. Keep plain_language_summary concise, calm, and easy to understand for a non-technical citizen."""


def _build_user_prompt(language: Literal["en", "hi"], raw_text: str | None) -> str:
    language_note = (
        "Write plain_language_summary and instructions_and_actions in simple, clear Hindi (easy everyday words, Devanagari script) with language='hi'."
        if language == "hi"
        else "Write plain_language_summary and instructions_and_actions in simple, plain English suitable for Indian citizens with language='en'."
    )

    if raw_text:
        return (
            f"{language_note}\n\n"
            "Analyze the following document text and return the structured JSON matching the schema:\n\n"
            f"--- DOCUMENT START ---\n{raw_text}\n--- DOCUMENT END ---"
        )

    return (
        f"{language_note}\n\n"
        "Analyze the attached document image or PDF carefully and return the structured JSON matching the schema."
    )


def analyze_with_gemini(
    *,
    parsed_input: ParsedDocumentInput,
    language: Literal["en", "hi"],
    settings: Settings,
) -> DocumentExtraction:
    """Run one structured Gemini extraction call and validate output against DocumentExtraction."""
    api_key = settings.gemini_api_key
    if not api_key or api_key == PLACEHOLDER_KEY:
        raise HTTPException(
            status_code=503,
            detail=(
                "GEMINI_API_KEY is not configured yet. Add your key to the local .env file "
                "or Cloud Run environment variables and restart the server."
            ),
        )

    client = genai.Client(api_key=api_key)
    prompt = _build_user_prompt(language=language, raw_text=parsed_input.raw_text)

    contents: list[object] = [prompt]
    if parsed_input.mode == "file" and parsed_input.file_bytes and parsed_input.mime_type:
        contents.append(
            types.Part.from_bytes(
                data=parsed_input.file_bytes,
                mime_type=parsed_input.mime_type,
            )
        )

    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_INSTRUCTION,
        temperature=0.1,
        response_mime_type="application/json",
        response_schema=DocumentExtraction,
    )

    candidate_models: list[str] = [settings.gemini_model, settings.gemini_model]
    for fallback in FALLBACK_MODELS:
        if fallback != settings.gemini_model:
            candidate_models.append(fallback)

    response = None
    last_api_error: errors.APIError | None = None
    for idx, model_name in enumerate(candidate_models):
        if idx == 1:
            time.sleep(1.0)
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=config,
            )
            break
        except errors.APIError as exc:  # pragma: no cover - external API errors mapped safely
            if exc.code in TRANSIENT_CODES:
                last_api_error = exc
                continue
            # Ignore 404 on optional fallback models so we preserve the original 503 reason.
            if exc.code == 404 and last_api_error is not None:
                continue
            safe_msg = (exc.message or str(exc)).replace(api_key, "[REDACTED]")
            status_label = f"{exc.code} {exc.status}".strip()
            raise HTTPException(
                status_code=502,
                detail=f"Gemini API error ({status_label}): {safe_msg}",
            ) from exc
        except Exception as exc:  # pragma: no cover - unexpected transport errors mapped safely
            safe_msg = str(exc).replace(api_key, "[REDACTED]")
            raise HTTPException(
                status_code=502,
                detail=f"Gemini document analysis failed ({type(exc).__name__}): {safe_msg}",
            ) from exc

    if response is None and last_api_error is not None:
        safe_msg = (last_api_error.message or str(last_api_error)).replace(api_key, "[REDACTED]")
        status_label = f"{last_api_error.code} {last_api_error.status}".strip()
        raise HTTPException(
            status_code=503,
            detail=f"Gemini API temporarily busy ({status_label}): {safe_msg}",
        ) from last_api_error

    try:
        parsed = getattr(response, "parsed", None)
        if parsed is not None:
            if isinstance(parsed, DocumentExtraction):
                return parsed
            return DocumentExtraction.model_validate(parsed)

        raw_json = getattr(response, "text", None)
        if raw_json:
            cleaned = raw_json.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.strip("`")
                if cleaned.lower().startswith("json"):
                    cleaned = cleaned[4:].strip()
            return DocumentExtraction.model_validate_json(cleaned)
    except (ValidationError, ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Gemini returned invalid structured JSON ({type(exc).__name__}): {exc}",
        ) from exc

    raise HTTPException(
        status_code=502,
        detail="Gemini returned an empty response. Please retry with a clearer document.",
    )
