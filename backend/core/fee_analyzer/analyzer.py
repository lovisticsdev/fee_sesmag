from __future__ import annotations

import io
import json
import logging
from typing import Any

import PyPDF2
from django.conf import settings
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, Field, ValidationError, field_validator

from .prompts import FEE_CHAT_PROMPT, FEE_SYSTEM_PROMPT, ANALYSIS_PROMPT, CHAT_CONTEXT_PROMPT

logger = logging.getLogger(__name__)


class GeminiServiceError(RuntimeError):
    """User-safe wrapper for Gemini API failures."""

    def __init__(self, message: str, *, status_code: int = 502, retry_after_seconds: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.retry_after_seconds = retry_after_seconds


class GeminiQuotaError(GeminiServiceError):
    """Raised when the configured Gemini model/project quota is exhausted or unavailable."""



class OverallAssessment(BaseModel):
    inclusivity_score: float = Field(ge=0.0, le=1.0)
    score_justification: str
    major_concerns: list[str] = Field(default_factory=list)
    positive_aspects: list[str] = Field(default_factory=list)


class ExpectationDetail(BaseModel):
    perspective: str
    consideration: str


class FeeExpectations(BaseModel):
    technology_access: ExpectationDetail
    technical_literacy: ExpectationDetail
    risk_comfort: ExpectationDetail
    control: ExpectationDetail


class FeePerspective(BaseModel):
    expectations: FeeExpectations
    recommendations: list[str] = Field(default_factory=list)


class FacetDetail(BaseModel):
    assumptions: list[str] = Field(default_factory=list)
    potential_issues: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class FacetAnalysis(BaseModel):
    technology_access: FacetDetail
    communication: FacetDetail
    risk_assessment: FacetDetail
    privacy_security: FacetDetail
    control_authority: FacetDetail
    education_culture: FacetDetail


class FeeAnalysisResponse(BaseModel):
    overall_assessment: OverallAssessment
    fee_perspective: FeePerspective
    facet_analysis: FacetAnalysis
    raw_analysis: str = ""

    @field_validator("raw_analysis")
    @classmethod
    def trim_raw_analysis(cls, value: str) -> str:
        return value[:4000] if value else ""


class FeeAnalyzer:
    """Gemini-backed analysis engine for evaluating documents from Fee's perspective."""

    def __init__(self) -> None:
        if not settings.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY is not configured")

        self.client = genai.Client(api_key=settings.GEMINI_API_KEY)
        self.model = settings.GEMINI_MODEL
        fallback_models = getattr(settings, "GEMINI_FALLBACK_MODELS", []) or []
        self.models = list(dict.fromkeys([self.model, *fallback_models]))
        self.temperature = settings.GEMINI_TEMPERATURE
        self.max_input_chars = settings.GEMINI_MAX_INPUT_CHARS

    def extract_text_from_pdf(self, pdf_file) -> str:
        """Extract text content from a PDF file-like object."""
        try:
            pdf_file.seek(0)
            pdf_bytes = pdf_file.read()
            reader = PyPDF2.PdfReader(io.BytesIO(pdf_bytes))
        except PyPDF2.errors.PdfReadError as exc:
            raise ValueError("Invalid or corrupted PDF file") from exc

        text_parts: list[str] = []
        for page in reader.pages:
            extracted = page.extract_text() or ""
            if extracted.strip():
                text_parts.append(extracted.strip())

        text = "\n\n".join(text_parts).strip()
        if not text:
            raise ValueError("No extractable text was found in the PDF. Scanned PDFs require OCR before analysis.")
        return text

    def analyze_document(self, pdf_file) -> dict[str, Any]:
        """Extract PDF text and request a structured Gemini analysis."""
        text = self.extract_text_from_pdf(pdf_file)
        return self.get_analysis_from_gemini(text)

    def get_analysis_from_gemini(self, text: str) -> dict[str, Any]:
        """Request structured analysis from Gemini and validate the response."""
        if len(text) > self.max_input_chars:
            text = f"{text[: self.max_input_chars]}\n\n[Document truncated for analysis input limit.]"

        prompt = ANALYSIS_PROMPT.format(text=text)
        response = self._generate_content_with_fallback(
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=FEE_SYSTEM_PROMPT,
                temperature=self.temperature,
                response_mime_type="application/json",
                response_schema=FeeAnalysisResponse,
            ),
        )

        payload = self._parse_json_response(response)
        try:
            validated = FeeAnalysisResponse.model_validate(payload)
        except ValidationError as exc:
            logger.exception("Gemini returned analysis JSON that failed validation")
            raise ValueError(f"Gemini analysis response failed validation: {exc}") from exc

        result = validated.model_dump()
        if not result.get("raw_analysis"):
            result["raw_analysis"] = self._safe_response_text(response)[:4000]
        return result

    def get_fee_chat_response(
        self,
        user_message: str,
        analysis_context: dict[str, Any],
        conversation_history: list[dict[str, Any]] | None = None,
    ) -> str:
        """Generate Fee's chat response using stored analysis and ordered history."""
        history = self._format_history(conversation_history or [])
        prompt = CHAT_CONTEXT_PROMPT.format(
            analysis=json.dumps(analysis_context, indent=2),
            history=history,
            message=user_message.strip(),
        )

        response = self._generate_content_with_fallback(
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=FEE_CHAT_PROMPT,
                temperature=self.temperature,
            ),
        )

        message = self._safe_response_text(response).strip()
        if not message:
            raise ValueError("Gemini returned an empty chat response")
        return message


    def _generate_content_with_fallback(self, *, contents: str, config: types.GenerateContentConfig):
        """Call Gemini using the configured primary model and optional fallback models.

        This keeps `GEMINI_MODEL` as the preferred model while allowing the app to
        continue with a cheaper/high-throughput model when the primary model has no
        available quota for the current Google AI Studio project.
        """
        last_error: GeminiServiceError | None = None
        for index, model in enumerate(self.models):
            try:
                return self.client.models.generate_content(
                    model=model,
                    contents=contents,
                    config=config,
                )
            except errors.ClientError as exc:
                service_error = self._to_service_error(exc, model)
                last_error = service_error

                has_next_model = index < len(self.models) - 1
                if isinstance(service_error, GeminiQuotaError) and has_next_model:
                    logger.warning(
                        "Gemini quota unavailable for model %s; retrying with fallback model %s",
                        model,
                        self.models[index + 1],
                    )
                    continue
                raise service_error from exc
            except Exception as exc:
                logger.exception("Gemini request failed unexpectedly")
                raise GeminiServiceError("Gemini request failed. Check server logs for details.") from exc

        if last_error:
            raise last_error
        raise GeminiServiceError("No Gemini models are configured.")

    def _to_service_error(self, exc: errors.ClientError, model: str) -> GeminiServiceError:
        status_code = int(getattr(exc, "status_code", 502) or 502)
        message = str(exc)
        retry_after = self._extract_retry_after_seconds(message)

        if status_code == 429 or "RESOURCE_EXHAUSTED" in message:
            user_message = (
                f"Gemini quota is exhausted or unavailable for model '{model}'. "
                "Enable billing in Google AI Studio/Google Cloud, wait for quota reset, "
                "or set GEMINI_MODEL/GEMINI_FALLBACK_MODELS to a model with available quota."
            )
            return GeminiQuotaError(
                user_message,
                status_code=429,
                retry_after_seconds=retry_after,
            )

        if status_code in {400, 401, 403, 404}:
            return GeminiServiceError(
                f"Gemini request was rejected for model '{model}'. Check GEMINI_API_KEY, model ID, and project access.",
                status_code=400,
            )

        return GeminiServiceError(
            "Gemini service is currently unavailable. Try again later or switch models.",
            status_code=503,
            retry_after_seconds=retry_after,
        )

    def _extract_retry_after_seconds(self, message: str) -> int | None:
        import re

        match = re.search(r"retry in ([0-9]+(?:\.[0-9]+)?)s", message, flags=re.IGNORECASE)
        if not match:
            match = re.search(r"retryDelay[\'\"]?: [\'\"]?([0-9]+)s", message, flags=re.IGNORECASE)
        if not match:
            return None
        try:
            return max(1, int(float(match.group(1))))
        except (TypeError, ValueError):
            return None

    def _parse_json_response(self, response) -> dict[str, Any]:
        parsed = getattr(response, "parsed", None)
        if parsed is not None:
            if isinstance(parsed, BaseModel):
                return parsed.model_dump()
            if isinstance(parsed, dict):
                return parsed

        text = self._safe_response_text(response).strip()
        if text.startswith("```"):
            text = text.strip("`")
            if text.lower().startswith("json"):
                text = text[4:].strip()

        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            logger.error("Gemini returned non-JSON analysis response: %s", text[:500])
            raise ValueError("Gemini returned an analysis response that was not valid JSON") from exc

    def _safe_response_text(self, response) -> str:
        text = getattr(response, "text", None)
        if text:
            return text
        candidates = getattr(response, "candidates", None) or []
        parts: list[str] = []
        for candidate in candidates:
            content = getattr(candidate, "content", None)
            for part in getattr(content, "parts", []) or []:
                part_text = getattr(part, "text", None)
                if part_text:
                    parts.append(part_text)
        return "\n".join(parts)

    def _format_history(self, conversation_history: list[dict[str, Any]]) -> str:
        if not conversation_history:
            return "No prior conversation."
        lines = []
        for item in conversation_history:
            role = "Fee" if item.get("is_fee") else "User"
            lines.append(f"{role}: {item.get('message', '').strip()}")
        return "\n".join(lines)
