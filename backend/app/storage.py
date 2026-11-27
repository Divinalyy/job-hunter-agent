"""Storage backends (PostgreSQL via DATABASE_URL + local JSON fallback)."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol

from app.config import DEFAULT_DIVINA_CV_TEXT, Settings
from app.models import ApplicationDraft, FitEvaluation, JobListing, VALID_SOURCES, utc_now_iso


class StoreProtocol(Protocol):
    mode: str

    def get_cv(self) -> Dict[str, Any]: ...
    def set_cv(self, filename: str, text: str) -> Dict[str, Any]: ...
    def upsert_jobs(self, jobs: List[JobListing]) -> Dict[str, int]: ...
    def save_job(self, job: JobListing) -> JobListing: ...
    def get_job(self, job_id: str) -> Optional[JobListing]: ...
    def list_jobs(
        self,
        source: Optional[str] = None,
        status: Optional[str] = None,
        min_score: Optional[int] = None,
        contract: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[JobListing]: ...
    def update_source_status(
        self, source: str, status: str, count: int = 0, error: Optional[str] = None
    ) -> None: ...
    def get_source_status(self) -> Dict[str, Any]: ...
    def record_run(self, trigger: str, summary: Dict[str, Any]) -> None: ...
    def get_runs(self, limit: int = 10) -> List[Dict[str, Any]]: ...


class JobStore:
    """Thread-safe local JSON store used when DATABASE_URL is not configured."""

    mode = "json_local"

    def __init__(
        self,
        path: Path,
        default_cv_filename: str = "CV 2026.pdf.pdf",
    ) -> None:
        self.path = Path(path)
        self.default_cv_filename = default_cv_filename
        self._lock = threading.RLock()
        self._ensure_initialized()

    def _default_state(self) -> Dict[str, Any]:
        return {
            "cv": {
                "filename": self.default_cv_filename,
                "text": DEFAULT_DIVINA_CV_TEXT,
                "updated_at": utc_now_iso(),
            },
            "jobs": {},
            "source_status": {
                source: {
                    "last_sync_at": None,
                    "last_count": 0,
                    "status": "idle",
                    "error": None,
                }
                for source in VALID_SOURCES
            },
            "runs": [],
        }

    def _ensure_initialized(self) -> None:
        with self._lock:
            if not self.path.exists():
                self.path.parent.mkdir(parents=True, exist_ok=True)
                self._write_state(self._default_state())

    def _read_state(self) -> Dict[str, Any]:
        if not self.path.exists():
            return self._default_state()
        with self.path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        data.setdefault("source_status", {})
        for source in VALID_SOURCES:
            data["source_status"].setdefault(
                source,
                {
                    "last_sync_at": None,
                    "last_count": 0,
                    "status": "idle",
                    "error": None,
                },
            )
        data.setdefault("jobs", {})
        data.setdefault("runs", [])
        data.setdefault(
            "cv",
            {
                "filename": self.default_cv_filename,
                "text": DEFAULT_DIVINA_CV_TEXT,
                "updated_at": utc_now_iso(),
            },
        )
        return data

    def _write_state(self, state: Dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.path.with_suffix(".tmp")
        with tmp_path.open("w", encoding="utf-8") as handle:
            json.dump(state, handle, ensure_ascii=False, indent=2)
        tmp_path.replace(self.path)

    def get_cv(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self._read_state()["cv"])

    def set_cv(self, filename: str, text: str) -> Dict[str, Any]:
        with self._lock:
            state = self._read_state()
            state["cv"] = {
                "filename": filename,
                "text": text.strip(),
                "updated_at": utc_now_iso(),
            }
            self._write_state(state)
            return dict(state["cv"])

    def upsert_jobs(self, jobs: List[JobListing]) -> Dict[str, int]:
        inserted = 0
        updated = 0
        with self._lock:
            state = self._read_state()
            stored_jobs = state["jobs"]
            for job in jobs:
                existing_raw = stored_jobs.get(job.job_id)
                if existing_raw:
                    existing = JobListing.from_dict(existing_raw)
                    if existing.evaluation and not job.evaluation:
                        job.evaluation = existing.evaluation
                    if existing.draft and not job.draft:
                        job.draft = existing.draft
                    if existing.status != "new":
                        job.status = existing.status
                    if not job.contact_email and existing.contact_email:
                        job.contact_email = existing.contact_email
                    updated += 1
                else:
                    inserted += 1
                stored_jobs[job.job_id] = job.to_dict()
            self._write_state(state)
        return {"inserted": inserted, "updated": updated}

    def save_job(self, job: JobListing) -> JobListing:
        with self._lock:
            state = self._read_state()
            state["jobs"][job.job_id] = job.to_dict()
            self._write_state(state)
            return job

    def get_job(self, job_id: str) -> Optional[JobListing]:
        with self._lock:
            raw = self._read_state()["jobs"].get(job_id)
            return JobListing.from_dict(raw) if raw else None

    def list_jobs(
        self,
        source: Optional[str] = None,
        status: Optional[str] = None,
        min_score: Optional[int] = None,
        contract: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[JobListing]:
        with self._lock:
            jobs = [
                JobListing.from_dict(raw)
                for raw in self._read_state()["jobs"].values()
            ]
        return _filter_and_sort_jobs(jobs, source, status, min_score, contract, search)

    def update_source_status(
        self,
        source: str,
        status: str,
        count: int = 0,
        error: Optional[str] = None,
    ) -> None:
        with self._lock:
            state = self._read_state()
            state["source_status"][source] = {
                "last_sync_at": utc_now_iso(),
                "last_count": count,
                "status": status,
                "error": error,
            }
            self._write_state(state)

    def get_source_status(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self._read_state()["source_status"])

    def record_run(self, trigger: str, summary: Dict[str, Any]) -> None:
        with self._lock:
            state = self._read_state()
            runs = state["runs"]
            runs.insert(
                0,
                {
                    "trigger": trigger,
                    "timestamp": utc_now_iso(),
                    "summary": summary,
                },
            )
            state["runs"] = runs[:50]
            self._write_state(state)

    def get_runs(self, limit: int = 10) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self._read_state()["runs"][:limit])


class PostgresJobStore:
    """PostgreSQL store (Supabase / Neon) using psycopg3."""

    mode = "postgresql"

    def __init__(
        self,
        database_url: str,
        default_cv_filename: str = "CV 2026.pdf.pdf",
        default_cv_text: str = DEFAULT_DIVINA_CV_TEXT,
        schema_path: Optional[Path] = None,
    ) -> None:
        self.database_url = database_url
        self.default_cv_filename = default_cv_filename
        self.default_cv_text = default_cv_text
        self.schema_path = (
            schema_path or Path(__file__).resolve().parents[1] / "db" / "schema.sql"
        )
        self._schema_ready = False

    def _connect(self):
        try:
            import psycopg  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "Le package 'psycopg[binary]' est requis pour utiliser DATABASE_URL."
            ) from exc
        return psycopg.connect(self.database_url)

    def ensure_schema(self) -> None:
        sql = self.schema_path.read_text(encoding="utf-8")
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql)
                cur.execute(
                    """
                    INSERT INTO candidate_profiles (id, filename, cv_text)
                    VALUES (1, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                    """,
                    (self.default_cv_filename, self.default_cv_text),
                )
                for src in VALID_SOURCES:
                    cur.execute(
                        """
                        INSERT INTO source_sync_status (source, status, last_count)
                        VALUES (%s, 'idle', 0)
                        ON CONFLICT (source) DO NOTHING
                        """,
                        (src,),
                    )
            conn.commit()
        self._schema_ready = True

    def _ensure_ready(self) -> None:
        if not self._schema_ready:
            self.ensure_schema()

    def get_cv(self) -> Dict[str, Any]:
        self._ensure_ready()
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT filename, cv_text, updated_at FROM candidate_profiles WHERE id = 1"
                )
                row = cur.fetchone()
        if not row:
            return {
                "filename": self.default_cv_filename,
                "text": self.default_cv_text,
                "updated_at": utc_now_iso(),
            }
        return {
            "filename": row[0],
            "text": row[1],
            "updated_at": row[2].isoformat() if hasattr(row[2], "isoformat") else str(row[2]),
        }

    def set_cv(self, filename: str, text: str) -> Dict[str, Any]:
        self._ensure_ready()
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO candidate_profiles (id, filename, cv_text, updated_at)
                    VALUES (1, %s, %s, NOW())
                    ON CONFLICT (id) DO UPDATE SET
                        filename = EXCLUDED.filename,
                        cv_text = EXCLUDED.cv_text,
                        updated_at = NOW()
                    RETURNING filename, cv_text, updated_at
                    """,
                    (filename, text.strip()),
                )
                row = cur.fetchone()
            conn.commit()
        return {
            "filename": row[0],
            "text": row[1],
            "updated_at": row[2].isoformat(),
        }

    def upsert_jobs(self, jobs: List[JobListing]) -> Dict[str, int]:
        self._ensure_ready()
        inserted = 0
        updated = 0
        with self._connect() as conn:
            with conn.cursor() as cur:
                for job in jobs:
                    cur.execute("SELECT status, contact_email FROM jobs WHERE job_id = %s", (job.job_id,))
                    existing = cur.fetchone()
                    if existing:
                        updated += 1
                        if existing[0] != "new":
                            job.status = existing[0]
                        if not job.contact_email and existing[1]:
                            job.contact_email = existing[1]
                    else:
                        inserted += 1
                    self._upsert_job_row(cur, job)
            conn.commit()
        return {"inserted": inserted, "updated": updated}

    def save_job(self, job: JobListing) -> JobListing:
        self._ensure_ready()
        with self._connect() as conn:
            with conn.cursor() as cur:
                self._upsert_job_row(cur, job)
            conn.commit()
        return job

    def _upsert_job_row(self, cur: Any, job: JobListing) -> None:
        cur.execute(
            """
            INSERT INTO jobs (
                job_id, source, external_id, title, company, location, url,
                description, contract_type, salary, remote_policy,
                language_requirement, contact_email, posted_at, collected_at, status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (job_id) DO UPDATE SET
                title = EXCLUDED.title,
                company = EXCLUDED.company,
                location = EXCLUDED.location,
                url = EXCLUDED.url,
                description = EXCLUDED.description,
                contract_type = EXCLUDED.contract_type,
                salary = EXCLUDED.salary,
                remote_policy = EXCLUDED.remote_policy,
                language_requirement = EXCLUDED.language_requirement,
                contact_email = EXCLUDED.contact_email,
                status = EXCLUDED.status
            """,
            (
                job.job_id,
                job.source,
                job.external_id,
                job.title,
                job.company,
                job.location,
                job.url,
                job.description,
                job.contract_type,
                job.salary,
                job.remote_policy,
                job.language_requirement,
                job.contact_email,
                job.posted_at,
                job.collected_at,
                job.status,
            ),
        )
        if job.evaluation:
            ev = job.evaluation
            cur.execute(
                """
                INSERT INTO job_evaluations (
                    job_id, score, summary, matching_strengths, gaps_or_risks,
                    recommended_contract_fit, recommended_location_fit, scored_by, evaluated_at
                )
                VALUES (%s, %s, %s, %s::jsonb, %s::jsonb, %s, %s, %s, %s)
                ON CONFLICT (job_id) DO UPDATE SET
                    score = EXCLUDED.score,
                    summary = EXCLUDED.summary,
                    matching_strengths = EXCLUDED.matching_strengths,
                    gaps_or_risks = EXCLUDED.gaps_or_risks,
                    recommended_contract_fit = EXCLUDED.recommended_contract_fit,
                    recommended_location_fit = EXCLUDED.recommended_location_fit,
                    scored_by = EXCLUDED.scored_by,
                    evaluated_at = EXCLUDED.evaluated_at
                """,
                (
                    job.job_id,
                    ev.score,
                    ev.summary,
                    json.dumps(ev.matching_strengths),
                    json.dumps(ev.gaps_or_risks),
                    ev.recommended_contract_fit,
                    ev.recommended_location_fit,
                    ev.scored_by,
                    ev.evaluated_at,
                ),
            )
        if job.draft:
            dr = job.draft
            cur.execute(
                """
                INSERT INTO application_drafts (
                    job_id, cover_letter, email_subject, cv_update_suggestions,
                    recipient_email, generated_at, approved, approved_at, sent_at, gmail_message_id
                )
                VALUES (%s, %s, %s, %s::jsonb, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (job_id) DO UPDATE SET
                    cover_letter = EXCLUDED.cover_letter,
                    email_subject = EXCLUDED.email_subject,
                    cv_update_suggestions = EXCLUDED.cv_update_suggestions,
                    recipient_email = EXCLUDED.recipient_email,
                    approved = EXCLUDED.approved,
                    approved_at = EXCLUDED.approved_at,
                    sent_at = EXCLUDED.sent_at,
                    gmail_message_id = EXCLUDED.gmail_message_id
                """,
                (
                    job.job_id,
                    dr.cover_letter,
                    dr.email_subject,
                    json.dumps(dr.cv_update_suggestions),
                    dr.recipient_email,
                    dr.generated_at,
                    dr.approved,
                    dr.approved_at,
                    dr.sent_at,
                    dr.gmail_message_id,
                ),
            )

    def _row_to_job(self, row: Any) -> JobListing:
        evaluation = None
        if row[16] is not None:
            evaluation = FitEvaluation(
                score=int(row[16]),
                summary=row[17] or "",
                matching_strengths=list(row[18] or []),
                gaps_or_risks=list(row[19] or []),
                recommended_contract_fit=row[20] or "",
                recommended_location_fit=row[21] or "",
                scored_by=row[22] or "gemini-3.8-flash",
                evaluated_at=row[23].isoformat() if hasattr(row[23], "isoformat") else str(row[23]),
            )
        draft = None
        if row[24] is not None:
            draft = ApplicationDraft(
                cover_letter=row[24] or "",
                email_subject=row[25] or "",
                cv_update_suggestions=list(row[26] or []),
                recipient_email=row[27] or "",
                generated_at=row[28].isoformat() if hasattr(row[28], "isoformat") else str(row[28]),
                approved=bool(row[29]),
                approved_at=row[30].isoformat() if row[30] and hasattr(row[30], "isoformat") else row[30],
                sent_at=row[31].isoformat() if row[31] and hasattr(row[31], "isoformat") else row[31],
                gmail_message_id=row[32],
            )
        return JobListing(
            job_id=row[0],
            source=row[1],
            external_id=row[2],
            title=row[3],
            company=row[4],
            location=row[5],
            url=row[6],
            description=row[7],
            contract_type=row[8],
            salary=row[9],
            remote_policy=row[10],
            language_requirement=row[11],
            contact_email=row[12],
            posted_at=row[13],
            collected_at=row[14].isoformat() if hasattr(row[14], "isoformat") else str(row[14]),
            status=row[15],
            evaluation=evaluation,
            draft=draft,
        )

    _SELECT_BASE = """
        SELECT
            j.job_id, j.source, j.external_id, j.title, j.company, j.location, j.url,
            j.description, j.contract_type, j.salary, j.remote_policy,
            j.language_requirement, j.contact_email, j.posted_at, j.collected_at, j.status,
            e.score, e.summary, e.matching_strengths, e.gaps_or_risks,
            e.recommended_contract_fit, e.recommended_location_fit, e.scored_by, e.evaluated_at,
            d.cover_letter, d.email_subject, d.cv_update_suggestions, d.recipient_email,
            d.generated_at, d.approved, d.approved_at, d.sent_at, d.gmail_message_id
        FROM jobs j
        LEFT JOIN job_evaluations e ON e.job_id = j.job_id
        LEFT JOIN application_drafts d ON d.job_id = j.job_id
    """

    def get_job(self, job_id: str) -> Optional[JobListing]:
        self._ensure_ready()
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(self._SELECT_BASE + " WHERE j.job_id = %s", (job_id,))
                row = cur.fetchone()
        return self._row_to_job(row) if row else None

    def list_jobs(
        self,
        source: Optional[str] = None,
        status: Optional[str] = None,
        min_score: Optional[int] = None,
        contract: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[JobListing]:
        self._ensure_ready()
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(self._SELECT_BASE)
                rows = cur.fetchall()
        jobs = [self._row_to_job(r) for r in rows]
        return _filter_and_sort_jobs(jobs, source, status, min_score, contract, search)

    def update_source_status(
        self,
        source: str,
        status: str,
        count: int = 0,
        error: Optional[str] = None,
    ) -> None:
        self._ensure_ready()
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO source_sync_status (source, last_sync_at, last_count, status, error)
                    VALUES (%s, NOW(), %s, %s, %s)
                    ON CONFLICT (source) DO UPDATE SET
                        last_sync_at = NOW(),
                        last_count = EXCLUDED.last_count,
                        status = EXCLUDED.status,
                        error = EXCLUDED.error
                    """,
                    (source, count, status, error),
                )
            conn.commit()

    def get_source_status(self) -> Dict[str, Any]:
        self._ensure_ready()
        result: Dict[str, Any] = {
            src: {"last_sync_at": None, "last_count": 0, "status": "idle", "error": None}
            for src in VALID_SOURCES
        }
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT source, last_sync_at, last_count, status, error FROM source_sync_status"
                )
                for row in cur.fetchall():
                    result[row[0]] = {
                        "last_sync_at": row[1].isoformat() if row[1] and hasattr(row[1], "isoformat") else row[1],
                        "last_count": int(row[2] or 0),
                        "status": row[3],
                        "error": row[4],
                    }
        return result

    def record_run(self, trigger: str, summary: Dict[str, Any]) -> None:
        self._ensure_ready()
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO run_logs (trigger, summary) VALUES (%s, %s::jsonb)",
                    (trigger, json.dumps(summary)),
                )
            conn.commit()

    def get_runs(self, limit: int = 10) -> List[Dict[str, Any]]:
        self._ensure_ready()
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT trigger, timestamp, summary FROM run_logs ORDER BY timestamp DESC LIMIT %s",
                    (limit,),
                )
                rows = cur.fetchall()
        return [
            {
                "trigger": r[0],
                "timestamp": r[1].isoformat() if hasattr(r[1], "isoformat") else str(r[1]),
                "summary": r[2],
            }
            for r in rows
        ]


def _filter_and_sort_jobs(
    jobs: List[JobListing],
    source: Optional[str],
    status: Optional[str],
    min_score: Optional[int],
    contract: Optional[str],
    search: Optional[str],
) -> List[JobListing]:
    filtered: List[JobListing] = []
    search_lower = search.lower().strip() if search else ""
    contract_lower = contract.lower().strip() if contract else ""
    for job in jobs:
        if source and source != "all" and job.source != source:
            continue
        if status and status != "all" and job.status != status:
            continue
        if min_score is not None:
            score = job.evaluation.score if job.evaluation else 0
            if score < min_score:
                continue
        if contract_lower and contract_lower != "all":
            haystack = f"{job.contract_type} {job.title} {job.description}".lower()
            if contract_lower not in haystack:
                continue
        if search_lower:
            haystack = (
                f"{job.title} {job.company} {job.location} {job.description}"
            ).lower()
            if search_lower not in haystack:
                continue
        filtered.append(job)

    filtered.sort(
        key=lambda item: (
            item.evaluation.score if item.evaluation else 0,
            item.collected_at,
        ),
        reverse=True,
    )
    return filtered


def create_store(settings: Settings) -> StoreProtocol:
    """Return PostgresJobStore when DATABASE_URL is configured, else local JobStore."""
    if settings.database_url:
        return PostgresJobStore(
            database_url=settings.database_url,
            default_cv_filename=settings.default_cv_filename,
            default_cv_text=DEFAULT_DIVINA_CV_TEXT,
        )
    return JobStore(
        path=settings.storage_path,
        default_cv_filename=settings.default_cv_filename,
    )
