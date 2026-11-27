"""Domain data models for jobs, AI evaluations, drafts, and scheduled runs."""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


VALID_SOURCES = (
    "france_travail",
    "wttj",
    "indeed",
    "hellowork",
    "meteojob",
)

VALID_STATUSES = (
    "new",
    "draft_ready",
    "pending_approval",
    "applied",
    "dismissed",
)


def utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp string."""
    return datetime.now(timezone.utc).isoformat()


def build_job_id(source: str, external_id: str, url: str, title: str, company: str) -> str:
    """Generate a deterministic, deduplicated identifier for a job listing."""
    key_material = (
        f"{source.strip().lower()}::{external_id.strip()}"
        if external_id.strip()
        else f"{source.strip().lower()}::{url.strip().lower()}::{title.strip().lower()}::{company.strip().lower()}"
    )
    return hashlib.sha256(key_material.encode("utf-8")).hexdigest()[:20]


@dataclass
class FitEvaluation:
    """Gemini fit evaluation of a job listing against Divina's CV."""

    score: int  # 1 to 10
    summary: str
    matching_strengths: List[str] = field(default_factory=list)
    gaps_or_risks: List[str] = field(default_factory=list)
    recommended_contract_fit: str = ""
    recommended_location_fit: str = ""
    scored_by: str = "gemini-3.8-flash"
    evaluated_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FitEvaluation":
        return cls(
            score=max(1, min(10, int(data.get("score", 5)))),
            summary=str(data.get("summary", "")),
            matching_strengths=list(data.get("matching_strengths", [])),
            gaps_or_risks=list(data.get("gaps_or_risks", [])),
            recommended_contract_fit=str(data.get("recommended_contract_fit", "")),
            recommended_location_fit=str(data.get("recommended_location_fit", "")),
            scored_by=str(data.get("scored_by", "gemini-3.8-flash")),
            evaluated_at=str(data.get("evaluated_at", utc_now_iso())),
        )


@dataclass
class ApplicationDraft:
    """Tailored application materials awaiting explicit human approval."""

    cover_letter: str
    email_subject: str
    cv_update_suggestions: List[str] = field(default_factory=list)
    recipient_email: str = ""
    generated_at: str = field(default_factory=utc_now_iso)
    approved: bool = False
    approved_at: Optional[str] = None
    sent_at: Optional[str] = None
    gmail_message_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ApplicationDraft":
        return cls(
            cover_letter=str(data.get("cover_letter", "")),
            email_subject=str(data.get("email_subject", "")),
            cv_update_suggestions=list(data.get("cv_update_suggestions", [])),
            recipient_email=str(data.get("recipient_email", "")),
            generated_at=str(data.get("generated_at", utc_now_iso())),
            approved=bool(data.get("approved", False)),
            approved_at=data.get("approved_at"),
            sent_at=data.get("sent_at"),
            gmail_message_id=data.get("gmail_message_id"),
        )


@dataclass
class JobListing:
    """Normalized job listing across France Travail and Chrome MV3 sources."""

    source: str
    title: str
    company: str
    location: str
    url: str
    description: str = ""
    contract_type: str = ""
    salary: str = ""
    remote_policy: str = ""
    language_requirement: str = "Français / Anglais B1"
    contact_email: str = ""
    external_id: str = ""
    posted_at: str = ""
    collected_at: str = field(default_factory=utc_now_iso)
    status: str = "new"
    job_id: str = ""
    evaluation: Optional[FitEvaluation] = None
    draft: Optional[ApplicationDraft] = None

    def __post_init__(self) -> None:
        if not self.job_id:
            self.job_id = build_job_id(
                source=self.source,
                external_id=self.external_id,
                url=self.url,
                title=self.title,
                company=self.company,
            )

    def to_dict(self) -> Dict[str, Any]:
        payload = asdict(self)
        return payload

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "JobListing":
        eval_raw = data.get("evaluation")
        draft_raw = data.get("draft")
        return cls(
            job_id=str(data.get("job_id", "")),
            source=str(data.get("source", "unknown")),
            title=str(data.get("title", "")),
            company=str(data.get("company", "")),
            location=str(data.get("location", "")),
            url=str(data.get("url", "")),
            description=str(data.get("description", "")),
            contract_type=str(data.get("contract_type", "")),
            salary=str(data.get("salary", "")),
            remote_policy=str(data.get("remote_policy", "")),
            language_requirement=str(
                data.get("language_requirement", "Français / Anglais B1")
            ),
            contact_email=str(data.get("contact_email", "")),
            external_id=str(data.get("external_id", "")),
            posted_at=str(data.get("posted_at", "")),
            collected_at=str(data.get("collected_at", utc_now_iso())),
            status=str(data.get("status", "new")),
            evaluation=FitEvaluation.from_dict(eval_raw) if eval_raw else None,
            draft=ApplicationDraft.from_dict(draft_raw) if draft_raw else None,
        )
