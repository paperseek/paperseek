from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

from paperseek_app.configuration import (
    LLM_PROVIDERS,
    SubmissionDefaults,
    RunConfigurationSnapshot,
    resolve_llm_route,
    normalize_wos_db,
)
from paperseek_app.settings import parse_model_base_url
from paperseek_app.source_catalog import SOURCE_BY_ID
from paperseek_app.pre_ranking import (
    RetrievalRouteInput, resolve_retrieval_route,
)
from paperseek_core.attachments import (
    MAX_REFERENCE_CHARS,
    condense_reference_text,
    sanitize_attachment_filename,
)


class LLMRouteInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str = ""
    api_type: str = ""
    base_url: str = ""
    model: str = ""


class CredentialInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    api_key: str = ""


class RunCredentialsInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    llm: CredentialInput = Field(default_factory=CredentialInput)
    source: CredentialInput = Field(default_factory=CredentialInput)
    embedding: CredentialInput = Field(default_factory=CredentialInput)
    reranker: CredentialInput = Field(default_factory=CredentialInput)
    decision: CredentialInput = Field(default_factory=CredentialInput)



class ServiceSelectionInput(BaseModel):
    """Non-secret selection; Hosted policy owns eligibility and credential resolution."""

    model_config = ConfigDict(extra="forbid")

    mode: Literal["paperseek", "third_party", "byok"]
    connection_id: UUID | None = None

    @model_validator(mode="after")
    def validate_connection(self) -> ServiceSelectionInput:
        if (self.mode == "third_party") != (self.connection_id is not None):
            raise ValueError("Only third-party service requires and accepts a connection.")
        return self


class SourceContactsInput(BaseModel):
    """Non-secret contact metadata sent to the fixed source endpoints."""

    model_config = ConfigDict(extra="forbid")

    openalex_email: str = Field(default="", max_length=320)
    crossref_email: str = Field(default="", max_length=320)
    pubmed_email: str = Field(default="", max_length=320)
    pubmed_tool: str = Field(default="paperseek", max_length=128)


class ConnectionSelectionInput(BaseModel):
    """Saved-connection ids; a deployment resolves routes and keys server-side."""

    model_config = ConfigDict(extra="forbid")

    llm: str = Field(default="", max_length=64)
    embedding: str = Field(default="", max_length=64)
    reranker: str = Field(default="", max_length=64)
    decision: str = Field(default="", max_length=64)


class RunConfigurationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str = "openalex"
    search_budget: str = "fast"
    field_ids: list[str] = Field(default_factory=list, max_length=100)
    field_hint: str = Field(default="", max_length=500)
    citation_enabled: bool | None = None
    wos_db: str | None = Field(default=None, max_length=64)
    source_contacts: SourceContactsInput = Field(default_factory=SourceContactsInput)
    llm: LLMRouteInput = Field(default_factory=LLMRouteInput)
    retrieval: RetrievalRouteInput = Field(default_factory=RetrievalRouteInput)
    credentials: RunCredentialsInput = Field(default_factory=RunCredentialsInput)
    service: ServiceSelectionInput | None = None
    connections: ConnectionSelectionInput | None = None


class RunSubmission(RunConfigurationInput):
    question: str = Field(min_length=1, max_length=10_000)
    reference_context: str = Field(default="", max_length=MAX_REFERENCE_CHARS * 2)
    reference_filename: str = Field(default="", max_length=255)
    reference_truncated: bool = False
    reference_page_count: int | None = Field(default=None, ge=0)
    reference_total_pages: int | None = Field(default=None, ge=0)
    reference_warnings: list[str] = Field(default_factory=list, max_length=8)


class DiagnosticSubmission(RunConfigurationInput):
    pass


class SubmissionValidationError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True, slots=True)
class PreparedRunSubmission:
    question: str
    source: str
    config_snapshot: RunConfigurationSnapshot
    request_digest: str


def run_config_digest(snapshot: dict[str, object]) -> str:
    """Fingerprint the resolved, credential-free configuration at submission time."""
    return hashlib.sha256(
        json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _invalid(code: str, message: str) -> None:
    raise SubmissionValidationError(code, message)


def prepare_run_submission(
    submission: RunSubmission,
    settings: SubmissionDefaults,
) -> PreparedRunSubmission:
    if submission.connections is not None:
        _invalid("unsupported_connections", "Saved connections must be resolved before submission.")
    question = submission.question.strip()
    if not question:
        _invalid("invalid_question", "The research question is required.")
    source = submission.source.strip().lower() or "openalex"
    search_budget = submission.search_budget.strip().lower() or "fast"
    source_definition = SOURCE_BY_ID.get(source)
    if source_definition is None:
        _invalid("unsupported_source", "The selected source is not supported.")
    if search_budget not in {"fast", "medium", "high", "max"}:
        _invalid(
            "unsupported_search_budget",
            "The selected search budget is not supported.",
        )
    try:
        retrieval = resolve_retrieval_route(submission.retrieval.model_dump())
    except ValueError as exc:
        _invalid("unsupported_retrieval_provider", str(exc))

    source_capabilities = source_definition.descriptor()["capabilities"]
    source_filter = source_capabilities["filter"]
    field_ids = list(
        dict.fromkeys(value.strip() for value in submission.field_ids if value.strip())
    )
    field_hint = submission.field_hint.strip()
    if source_filter["mode"] == "native":
        allowed_field_ids = {str(item["id"]) for item in source_filter["options"]}
        if field_hint or any(value not in allowed_field_ids for value in field_ids):
            _invalid(
                "unsupported_source_capability",
                "The submitted filter is not supported by the selected source.",
            )
    elif source_filter["mode"] == "text":
        if field_ids:
            _invalid(
                "unsupported_source_capability",
                "The submitted filter is not supported by the selected source.",
            )
    elif field_ids or field_hint:
        _invalid(
            "unsupported_source_capability",
            "The submitted filter is not supported by the selected source.",
        )
    citation_enabled = (
        bool(source_capabilities["citation_expansion"])
        if submission.citation_enabled is None
        else submission.citation_enabled
    )
    if citation_enabled and not source_capabilities["citation_expansion"]:
        _invalid(
            "unsupported_source_capability",
            "Citation expansion is not supported by the selected source.",
        )

    contacts = {key: value.strip() for key, value in submission.source_contacts.model_dump().items()}
    contacts["pubmed_tool"] = contacts["pubmed_tool"] or "paperseek"
    reference_context, clipped = condense_reference_text(
        submission.reference_context,
        max_chars=MAX_REFERENCE_CHARS,
    )
    snapshot: dict[str, object] = {
        "question": question,
        "source": source,
        "search_budget": search_budget,
        "field_ids": field_ids,
        "field_hint": field_hint,
        "citation_enabled": citation_enabled,
        "wos_db": normalize_wos_db(submission.wos_db, settings.wos_db),
        "source_contacts": contacts,
        "llm": resolve_llm_route(settings, submission.llm.model_dump()),
        "retrieval": retrieval,
    }
    if reference_context:
        snapshot["reference_context"] = reference_context
        snapshot["reference_filename"] = sanitize_attachment_filename(submission.reference_filename)
        if submission.reference_truncated or clipped:
            snapshot["reference_truncated"] = True
        if submission.reference_page_count is not None:
            snapshot["reference_page_count"] = submission.reference_page_count
        if submission.reference_total_pages is not None:
            snapshot["reference_total_pages"] = submission.reference_total_pages
        if submission.reference_warnings:
            snapshot["reference_warnings"] = [w for w in submission.reference_warnings if w in {
                "layout_unavailable", "pages_truncated", "table_truncated", "partial_page_errors", "ocr_unavailable"}]
    if snapshot["llm"]["provider"] not in LLM_PROVIDERS:
        _invalid(
            "unsupported_llm_provider",
            "The selected LLM provider is not supported.",
        )
    if snapshot["llm"]["api_type"] not in {
        "openai_chat",
        "openai_responses",
        "anthropic_messages",
    }:
        _invalid(
            "unsupported_llm_api_type",
            "The selected LLM API type is not supported.",
        )
    if parse_model_base_url(snapshot["llm"]["base_url"]) is None:
        _invalid("connection_base_url_invalid", "The model base URL is invalid.")
    for kind in ("embedding", "reranker", "decision"):
        base_url = retrieval.get(kind, {}).get("base_url")
        if base_url and parse_model_base_url(base_url) is None:
            _invalid("connection_base_url_invalid", f"The {kind} base URL is invalid.")
    if submission.service is not None:
        snapshot["service_mode"] = submission.service.mode
        if submission.service.connection_id is not None:
            snapshot["connection_id"] = str(submission.service.connection_id)
    return PreparedRunSubmission(
        question=question,
        source=source,
        config_snapshot=TypeAdapter(RunConfigurationSnapshot).validate_python(snapshot),
        request_digest=run_config_digest(snapshot),
    )


__all__ = [
    "ConnectionSelectionInput",
    "DiagnosticSubmission",
    "PreparedRunSubmission",
    "RunConfigurationInput",
    "RunSubmission",
    "SubmissionValidationError",
    "prepare_run_submission",
    "run_config_digest",
]
