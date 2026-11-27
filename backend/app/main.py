"""FastAPI entrypoint for Job Hunter Agent for Divina Luyeye."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, Header, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.config import (
    Settings,
    TARGET_CONTRACTS,
    TARGET_LOCATIONS,
    TARGET_ROLE_KEYWORDS,
    get_settings,
)
from app.models import JobListing, utc_now_iso
from app.services.cv_parser import CVParseError, extract_text_from_bytes
from app.services.france_travail import FranceTravailClient
from app.services.gemini_agent import GeminiAgentError, GeminiJobAgent
from app.services.gmail_service import (
    ApprovalRequiredError,
    GmailDeliveryError,
    GmailService,
)
from app.services.scheduler import JobPipeline, start_local_scheduler
from app.storage import StoreProtocol, create_store


class ExtensionJobPayload(BaseModel):
    external_id: str = ""
    title: str
    company: str = ""
    location: str = ""
    url: str
    description: str = ""
    contract_type: str = ""
    salary: str = ""
    remote_policy: str = ""
    language_requirement: str = "Français / Anglais B1"
    contact_email: str = ""
    posted_at: str = ""


class ExtensionIngestRequest(BaseModel):
    source: str = Field(..., description="One of: wttj, indeed, hellowork, meteojob")
    jobs: List[ExtensionJobPayload] = Field(default_factory=list)


class ApproveAndSendRequest(BaseModel):
    approved: bool = False
    recipient_email: str = ""
    email_subject: str
    cover_letter: str


class TestAnalyzeRequest(BaseModel):
    title: str
    company: str = "Entreprise cible"
    location: str = "Île-de-France / Télétravail"
    contract_type: str = "Alternance / Junior"
    description: str
    url: str = "https://example.com/offre-test"
    source: str = "wttj"
    save_to_board: bool = True


class AppContainer:
    """Dependency container shared across FastAPI routes."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()
        self.store: StoreProtocol = create_store(self.settings)
        self.france_travail = FranceTravailClient(self.settings)
        self.gemini = GeminiJobAgent(self.settings)
        self.gmail = GmailService(self.settings)
        self.pipeline = JobPipeline(
            settings=self.settings,
            store=self.store,
            france_travail=self.france_travail,
            gemini=self.gemini,
        )
        self.scheduler: Any = None


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    container = AppContainer(settings=settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        container.scheduler = start_local_scheduler(
            container.pipeline, container.settings
        )
        try:
            yield
        finally:
            if container.scheduler is not None:
                container.scheduler.shutdown(wait=False)

    app = FastAPI(
        title="Job Hunter Agent for Divina Luyeye",
        version="1.1.0",
        description=(
            "API multi-sources (Extension Chrome MV3 + France Travail optionnel), "
            "scoring Gemini 2.5 Flash sur CV 2026, stockage PostgreSQL/JSON, "
            "et envoi Gmail optionnel sous validation humaine."
        ),
        lifespan=lifespan,
    )
    app.state.container = container

    app.add_middleware(
        CORSMiddleware,
        allow_origins=container.settings.cors_origins + ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    def health() -> Dict[str, Any]:
        return {
            "status": "ok",
            "brand": "Job Hunter Agent for Divina Luyeye",
            "database_mode": container.store.mode,
            "gemini_configured": container.gemini.is_configured,
            "gemini_model": container.settings.gemini_model,
            "france_travail_configured": container.france_travail.is_configured,
            "gmail_configured": container.gmail.is_configured,
            "gmail_auth_mode": container.settings.gmail_auth_mode,
            "schedule": {
                "timezone": container.settings.scheduler_timezone,
                "hours": container.settings.schedule_hours,
            },
        }

    @app.get("/api/profile")
    def get_profile() -> Dict[str, Any]:
        return {
            "candidate": {
                "name": container.settings.candidate_name,
                "email": container.settings.candidate_email,
                "location": container.settings.candidate_location,
                "english_level": container.settings.candidate_english_level,
            },
            "criteria": {
                "roles": TARGET_ROLE_KEYWORDS,
                "contracts": TARGET_CONTRACTS,
                "locations": TARGET_LOCATIONS,
                "languages": ["Français (principal)", "Anglais (B1)"],
            },
            "cv": container.store.get_cv(),
        }

    @app.post("/api/profile/cv")
    async def upload_cv(file: UploadFile = File(...)) -> Dict[str, Any]:
        raw_bytes = await file.read()
        try:
            extracted_text = extract_text_from_bytes(
                file.filename or "CV 2026.pdf.pdf", raw_bytes
            )
        except CVParseError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        saved = container.store.set_cv(file.filename or "cv", extracted_text)
        return {"status": "updated", "cv": saved}

    @app.get("/api/sources/status")
    def sources_status() -> Dict[str, Any]:
        return {
            "sources": container.store.get_source_status(),
            "recent_runs": container.store.get_runs(limit=10),
        }

    @app.get("/api/jobs")
    def list_jobs(
        source: Optional[str] = Query(default=None),
        status: Optional[str] = Query(default=None),
        min_score: Optional[int] = Query(default=None, ge=1, le=10),
        contract: Optional[str] = Query(default=None),
        search: Optional[str] = Query(default=None),
    ) -> Dict[str, Any]:
        jobs = container.store.list_jobs(
            source=source,
            status=status,
            min_score=min_score,
            contract=contract,
            search=search,
        )
        return {
            "count": len(jobs),
            "jobs": [job.to_dict() for job in jobs],
        }

    @app.post("/api/jobs/test-analyze")
    def test_analyze_job(payload: TestAnalyzeRequest) -> Dict[str, Any]:
        """Run an immediate manual Gemini 2.5 Flash evaluation against Divina's CV."""
        job = JobListing(
            source=payload.source if payload.source in ("wttj", "indeed", "hellowork", "meteojob", "france_travail") else "wttj",
            title=payload.title.strip(),
            company=payload.company.strip(),
            location=payload.location.strip(),
            contract_type=payload.contract_type.strip(),
            description=payload.description.strip(),
            url=payload.url.strip(),
            posted_at=utc_now_iso(),
        )
        cv_text = container.store.get_cv()["text"]
        job.evaluation = container.gemini.evaluate_job(job, cv_text=cv_text)
        if payload.save_to_board:
            container.store.upsert_jobs([job])
            container.store.save_job(job)
        return job.to_dict()

    @app.post("/api/ingest/extension")
    def ingest_extension(
        payload: ExtensionIngestRequest,
        x_extension_token: Optional[str] = Header(default=None),
    ) -> Dict[str, Any]:
        expected = container.settings.extension_bridge_token
        if expected and x_extension_token != expected:
            raise HTTPException(
                status_code=401,
                detail="Jeton d'extension invalide (X-Extension-Token).",
            )
        try:
            result = container.pipeline.ingest_extension_batch(
                source=payload.source,
                raw_items=[item.model_dump() for item in payload.jobs],
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return result

    @app.api_route("/api/cron/run-search", methods=["GET", "POST"])
    def run_scheduled_search(
        manual: bool = Query(default=False),
        authorization: Optional[str] = Header(default=None),
        x_cron_secret: Optional[str] = Header(default=None),
    ) -> Dict[str, Any]:
        secret = container.settings.cron_secret
        bearer_ok = authorization == f"Bearer {secret}"
        header_ok = x_cron_secret == secret
        if not manual and secret and not (bearer_ok or header_ok):
            raise HTTPException(status_code=401, detail="CRON_SECRET invalide.")

        summary = container.pipeline.run_france_travail_collection(
            trigger="manual_dashboard" if manual else "cron"
        )
        unscored = [
            job for job in container.store.list_jobs() if job.evaluation is None
        ]
        extra_scored = container.pipeline.evaluate_unscored_jobs(unscored)
        summary["extra_scored"] = extra_scored
        return summary

    @app.post("/api/jobs/{job_id}/evaluate")
    def evaluate_job(job_id: str) -> Dict[str, Any]:
        job = container.store.get_job(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Offre introuvable.")
        cv_text = container.store.get_cv()["text"]
        job.evaluation = container.gemini.evaluate_job(job, cv_text=cv_text)
        container.store.save_job(job)
        return job.to_dict()

    @app.post("/api/jobs/{job_id}/draft")
    def generate_draft(job_id: str) -> Dict[str, Any]:
        job = container.store.get_job(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Offre introuvable.")
        cv_text = container.store.get_cv()["text"]
        draft = container.gemini.generate_application_draft(job, cv_text=cv_text)
        job.draft = draft
        job.status = "pending_approval"
        container.store.save_job(job)
        return job.to_dict()

    @app.post("/api/jobs/{job_id}/approve-draft")
    def approve_draft_only(job_id: str, payload: ApproveAndSendRequest) -> Dict[str, Any]:
        """Approve and save the tailored draft locally without sending via Gmail (when Gmail is unconfigured)."""
        job = container.store.get_job(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Offre introuvable.")
        if not payload.approved:
            raise HTTPException(
                status_code=403,
                detail="Validation humaine explicite requise (approved=true).",
            )
        if job.draft is None:
            cv_text = container.store.get_cv()["text"]
            job.draft = container.gemini.generate_application_draft(job, cv_text=cv_text)

        now = utc_now_iso()
        job.draft.recipient_email = payload.recipient_email.strip()
        job.draft.email_subject = payload.email_subject.strip()
        job.draft.cover_letter = payload.cover_letter.strip()
        job.draft.approved = True
        job.draft.approved_at = now
        job.status = "draft_ready"
        container.store.save_job(job)
        return {
            "job": job.to_dict(),
            "delivery": {"provider": "manual_copy", "message_id": "draft-approved"},
        }

    @app.post("/api/jobs/{job_id}/approve-and-send")
    def approve_and_send(job_id: str, payload: ApproveAndSendRequest) -> Dict[str, Any]:
        job = container.store.get_job(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Offre introuvable.")
        if not payload.approved:
            raise HTTPException(
                status_code=403,
                detail="Validation humaine explicite requise (approved=true) avant envoi Gmail.",
            )

        if not container.gmail.is_configured:
            # Graceful optional fallback: approve draft without failing if Gmail OAuth isn't set
            return approve_draft_only(job_id, payload)

        try:
            delivery = container.gmail.send_approved_application(
                approved=payload.approved,
                recipient_email=payload.recipient_email,
                subject=payload.email_subject,
                body_text=payload.cover_letter,
            )
        except ApprovalRequiredError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except GmailDeliveryError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

        if job.draft is None:
            cv_text = container.store.get_cv()["text"]
            job.draft = container.gemini.generate_application_draft(job, cv_text=cv_text)

        now = utc_now_iso()
        job.draft.recipient_email = payload.recipient_email.strip()
        job.draft.email_subject = payload.email_subject.strip()
        job.draft.cover_letter = payload.cover_letter.strip()
        job.draft.approved = True
        job.draft.approved_at = now
        job.draft.sent_at = now
        job.draft.gmail_message_id = delivery.get("message_id")
        job.status = "applied"
        container.store.save_job(job)
        return {"job": job.to_dict(), "delivery": delivery}

    @app.post("/api/jobs/{job_id}/dismiss")
    def dismiss_job(job_id: str) -> Dict[str, Any]:
        job = container.store.get_job(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Offre introuvable.")
        job.status = "dismissed"
        container.store.save_job(job)
        return job.to_dict()

    @app.post("/api/jobs/seed-demo")
    def seed_demo_jobs() -> Dict[str, Any]:
        """Populate realistic demo offers across WTTJ, Indeed, HelloWork, Meteojob (and optional France Travail)."""
        samples = [
            JobListing(
                source="wttj",
                external_id="WTTJ-75-DEMO-01",
                title="Office Manager & Coordinatrice Administrative Junior",
                company="GreenPulse Europe",
                location="Paris 12e (Gare de Lyon — RER D direct Montgeron)",
                url="https://www.welcometothejungle.com/fr/companies/greenpulse/jobs/office-manager",
                contract_type="CDI Junior / Entry-level",
                salary="30k€ – 34k€ brut/an",
                remote_policy="2 jours de télétravail / semaine",
                language_requirement="Français courant, Anglais B1 apprécié",
                contact_email="talent@greenpulse.example.fr",
                description=(
                    "Dans un environnement international à taille humaine, vous coordonnez l'organisation "
                    "quotidienne du bureau, la gestion des agendas de direction, les achats fournisseurs, "
                    "les notes de frais et la rédaction de courriers administratifs."
                ),
                posted_at=utc_now_iso(),
            ),
            JobListing(
                source="indeed",
                external_id="IND-IDF-DEMO-02",
                title="Assistante Administrative & Facturation / Devis / TVA (Alternance)",
                company="Cabinet Val d'Yerres Conseil",
                location="Montgeron (91230)",
                url="https://fr.indeed.com/viewjob?jk=demo02",
                contract_type="Alternance — Contrat d'apprentissage",
                salary="Selon grille légale + tickets restaurant",
                contact_email="recrutement@valdyerres-conseil.example.fr",
                description=(
                    "Rattachée à la direction, vous assurerez la gestion des devis et factures clients, "
                    "la préparation des déclarations de TVA, la saisie des pièces comptables, le suivi des "
                    "circuits de signature et l'accueil téléphonique. Maîtrise de Word et Excel exigée."
                ),
                posted_at=utc_now_iso(),
            ),
            JobListing(
                source="hellowork",
                external_id="HW-FR-DEMO-03",
                title="Coordinatrice de Projet & Gestion Administrative (Stage / Alternance)",
                company="Atelier Horizon Services",
                location="Télétravail (France) + Paris",
                url="https://www.hellowork.com/fr-fr/emplois/demo03.html",
                contract_type="Stage 6 mois ou Alternance",
                salary="1 100€ – 1 450€ / mois",
                remote_policy="Télétravail majoritaire",
                contact_email="bonjour@atelier-horizon.example.fr",
                description=(
                    "Coordination de projets internes, suivi administratif des contrats, devis et facturation, "
                    "préparation de supports PowerPoint et suivi des plannings de l'équipe."
                ),
                posted_at=utc_now_iso(),
            ),
            JobListing(
                source="meteojob",
                external_id="MJ-75-DEMO-04",
                title="Executive Assistant Bilingual C2 (International M&A)",
                company="Apex Global Capital",
                location="Paris 8e",
                url="https://www.meteojob.com/emploi/demo04",
                contract_type="CDI — 5 ans d'expérience minimum",
                salary="48k€",
                language_requirement="Anglais bilingue natif C2 exigé",
                description=(
                    "5 ans d'expérience exigés en cabinet international, anglais courant C1/C2 obligatoire "
                    "pour rédaction juridique complexe."
                ),
                posted_at=utc_now_iso(),
            ),
        ]
        counts = container.store.upsert_jobs(samples)
        stored = [container.store.get_job(s.job_id) or s for s in samples]
        scored = container.pipeline.evaluate_unscored_jobs(stored)
        for src in ("wttj", "indeed", "hellowork", "meteojob"):
            container.store.update_source_status(src, "ok", 1, None)
        return {"seeded": len(samples), "inserted": counts["inserted"], "scored": scored}

    return app


app = create_app()
