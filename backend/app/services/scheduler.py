"""Scheduled job collection (09:00 & 18:00 Europe/Paris) and AI scoring pipeline."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from app.config import Settings
from app.models import JobListing, VALID_SOURCES
from app.services.france_travail import FranceTravailClient
from app.services.gemini_agent import GeminiJobAgent
from app.storage import StoreProtocol

logger = logging.getLogger(__name__)

EXTENSION_SOURCES = ("wttj", "indeed", "hellowork", "meteojob")


class JobPipeline:
    """Coordinates multi-source collection, deduplication, and Gemini scoring."""

    def __init__(
        self,
        settings: Settings,
        store: StoreProtocol,
        france_travail: Optional[FranceTravailClient] = None,
        gemini: Optional[GeminiJobAgent] = None,
    ) -> None:
        self.settings = settings
        self.store = store
        self.france_travail = france_travail or FranceTravailClient(settings)
        self.gemini = gemini or GeminiJobAgent(settings)

    def evaluate_unscored_jobs(self, jobs: List[JobListing]) -> int:
        """Evaluate any jobs lacking a FitEvaluation using Gemini (or fallback)."""
        cv_text = self.store.get_cv()["text"]
        scored_count = 0
        for job in jobs:
            if job.evaluation is None:
                try:
                    job.evaluation = self.gemini.evaluate_job(job, cv_text=cv_text)
                    self.store.save_job(job)
                    scored_count += 1
                except Exception as exc:
                    logger.warning("Erreur scoring Gemini pour %s: %s", job.job_id, exc)
        return scored_count

    def run_france_travail_collection(self, trigger: str = "scheduled") -> Dict[str, Any]:
        """Collect offers from France Travail v2 API when configured; skip cleanly otherwise."""
        if not self.france_travail.is_configured:
            message = (
                "France Travail API désactivée (optionnelle) : FRANCE_TRAVAIL_CLIENT_ID / SECRET "
                "non renseignés. Collecte assurée via l'extension Chrome MV3 (WTTJ, Indeed, HelloWork, Meteojob)."
            )
            self.store.update_source_status("france_travail", "optional_disabled", 0, None)
            summary = {
                "source": "france_travail",
                "status": "optional_disabled",
                "collected": 0,
                "inserted": 0,
                "scored": 0,
                "message": message,
            }
            self.store.record_run(trigger, summary)
            return summary

        try:
            offers = self.france_travail.collect_targeted_jobs()
            counts = self.store.upsert_jobs(offers)
            stored_offers = [
                self.store.get_job(offer.job_id) or offer for offer in offers
            ]
            scored = self.evaluate_unscored_jobs(stored_offers)
            self.store.update_source_status("france_travail", "ok", len(offers), None)
            summary = {
                "source": "france_travail",
                "status": "ok",
                "collected": len(offers),
                "inserted": counts["inserted"],
                "updated": counts["updated"],
                "scored": scored,
            }
            self.store.record_run(trigger, summary)
            return summary
        except Exception as exc:
            self.store.update_source_status("france_travail", "error", 0, str(exc))
            summary = {
                "source": "france_travail",
                "status": "error",
                "collected": 0,
                "error": str(exc),
            }
            self.store.record_run(trigger, summary)
            return summary

    def ingest_extension_batch(
        self, source: str, raw_items: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Normalize and score listings forwarded by the Chrome MV3 extension bridge."""
        normalized_source = source.strip().lower()
        if normalized_source not in VALID_SOURCES:
            raise ValueError(f"Source invalide : {source}")

        listings: List[JobListing] = []
        for item in raw_items:
            title = str(item.get("title") or "").strip()
            url = str(item.get("url") or "").strip()
            if not title or not url:
                continue
            listings.append(
                JobListing(
                    source=normalized_source,
                    external_id=str(item.get("external_id") or ""),
                    title=title,
                    company=str(item.get("company") or "Entreprise non précisée").strip(),
                    location=str(item.get("location") or "Île-de-France").strip(),
                    url=url,
                    description=str(item.get("description") or "").strip(),
                    contract_type=str(item.get("contract_type") or "").strip(),
                    salary=str(item.get("salary") or "").strip(),
                    remote_policy=str(item.get("remote_policy") or "").strip(),
                    language_requirement=str(
                        item.get("language_requirement") or "Français / Anglais B1"
                    ).strip(),
                    contact_email=str(item.get("contact_email") or "").strip(),
                    posted_at=str(item.get("posted_at") or "").strip(),
                )
            )

        counts = self.store.upsert_jobs(listings)
        stored_items = [
            self.store.get_job(item.job_id) or item for item in listings
        ]
        scored = self.evaluate_unscored_jobs(stored_items)
        self.store.update_source_status(normalized_source, "ok", len(listings), None)
        summary = {
            "source": normalized_source,
            "received": len(raw_items),
            "accepted": len(listings),
            "inserted": counts["inserted"],
            "updated": counts["updated"],
            "scored": scored,
        }
        self.store.record_run(f"extension:{normalized_source}", summary)
        return summary


def start_local_scheduler(pipeline: JobPipeline, settings: Settings) -> Any:
    """Start an APScheduler background job for 09:00 and 18:00 Europe/Paris."""
    if not settings.enable_local_scheduler:
        return None
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        from apscheduler.triggers.cron import CronTrigger
    except ImportError:
        logger.info("APScheduler non installé ; planificateur local désactivé.")
        return None

    scheduler = BackgroundScheduler(timezone=settings.scheduler_timezone)
    hours_expr = ",".join(str(h) for h in (settings.schedule_hours or [9, 18]))
    scheduler.add_job(
        func=lambda: pipeline.run_france_travail_collection(trigger="apscheduler"),
        trigger=CronTrigger(hour=hours_expr, minute="0", timezone=settings.scheduler_timezone),
        id="divina_job_search_twice_daily",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(
        "Planificateur local démarré (%s à %sh00).",
        settings.scheduler_timezone,
        hours_expr,
    )
    return scheduler
