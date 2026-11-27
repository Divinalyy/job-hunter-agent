from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import Settings
from app.services.gemini_agent import GeminiJobAgent
from app.services.scheduler import JobPipeline
from app.storage import JobStore


class TestStorageAndExtensionPipeline(unittest.TestCase):
    def test_extension_ingest_deduplicates_and_preserves_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            store_path = Path(tmpdir) / "store.json"
            settings = Settings(gemini_api_key="", storage_path=store_path)
            store = JobStore(store_path)
            pipeline = JobPipeline(
                settings=settings,
                store=store,
                gemini=GeminiJobAgent(settings),
            )

            batch = [
                {
                    "external_id": "WTTJ-1",
                    "title": "Office Manager Junior",
                    "company": "Startup Paris",
                    "location": "Paris 12e",
                    "url": "https://www.welcometothejungle.com/fr/jobs/wttj-1",
                    "contract_type": "CDI Junior",
                    "description": "Gestion administrative, facturation, devis, Word Excel.",
                }
            ]
            first = pipeline.ingest_extension_batch("wttj", batch)
            self.assertEqual(first["inserted"], 1)
            self.assertEqual(first["scored"], 1)

            jobs = store.list_jobs(source="wttj")
            self.assertEqual(len(jobs), 1)
            job = jobs[0]
            job.status = "pending_approval"
            store.save_job(job)

            second = pipeline.ingest_extension_batch("wttj", batch)
            self.assertEqual(second["inserted"], 0)
            self.assertEqual(second["updated"], 1)
            refreshed = store.get_job(job.job_id)
            self.assertIsNotNone(refreshed)
            self.assertEqual(refreshed.status, "pending_approval")


if __name__ == "__main__":
    unittest.main()
