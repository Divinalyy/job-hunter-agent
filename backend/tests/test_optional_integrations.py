from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import Settings
from app.services.gmail_service import GmailService
from app.services.scheduler import JobPipeline
from app.storage import JobStore, PostgresJobStore, create_store


class TestOptionalIntegrationsAndPostgresSchema(unittest.TestCase):
    def test_france_travail_skipped_cleanly_when_unconfigured(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            settings = Settings(
                france_travail_client_id="",
                france_travail_client_secret="",
                storage_path=Path(tmpdir) / "store.json",
            )
            store = JobStore(settings.storage_path)
            pipeline = JobPipeline(settings=settings, store=store)
            summary = pipeline.run_france_travail_collection(trigger="test")

            self.assertEqual(summary["status"], "optional_disabled")
            self.assertEqual(summary["collected"], 0)
            status = store.get_source_status()["france_travail"]
            self.assertEqual(status["status"], "optional_disabled")
            self.assertIsNone(status["error"])

    def test_gmail_optional_flag(self) -> None:
        unconfigured = GmailService(Settings(gmail_client_id="", gmail_refresh_token=""))
        self.assertFalse(unconfigured.is_configured)

        configured = GmailService(
            Settings(
                gmail_auth_mode="oauth2",
                gmail_client_id="cid",
                gmail_client_secret="csec",
                gmail_refresh_token="rtok",
            )
        )
        self.assertTrue(configured.is_configured)

    def test_store_factory_and_sql_schema_tables(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            json_store = create_store(
                Settings(database_url="", storage_path=Path(tmpdir) / "s.json")
            )
            self.assertIsInstance(json_store, JobStore)
            self.assertEqual(json_store.mode, "json_local")

            pg_store = create_store(
                Settings(database_url="postgresql://user:pass@localhost:5432/neondb")
            )
            self.assertIsInstance(pg_store, PostgresJobStore)
            self.assertEqual(pg_store.mode, "postgresql")

        schema_sql = (
            Path(__file__).resolve().parents[1] / "db" / "schema.sql"
        ).read_text(encoding="utf-8")
        for table in (
            "candidate_profiles",
            "jobs",
            "job_evaluations",
            "application_drafts",
            "source_sync_status",
            "run_logs",
        ):
            self.assertIn(f"CREATE TABLE IF NOT EXISTS {table}", schema_sql)


if __name__ == "__main__":
    unittest.main()
