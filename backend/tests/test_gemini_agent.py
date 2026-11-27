from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import Settings
from app.models import JobListing
from app.services.gemini_agent import GeminiJobAgent


class TestGeminiJobAgent(unittest.TestCase):
    def setUp(self) -> None:
        self.sample_job = JobListing(
            source="wttj",
            title="Assistante de Gestion Administrative & Facturation",
            company="Cabinet Essonne",
            location="Montgeron (91230)",
            url="https://www.welcometothejungle.com/fr/jobs/123",
            contract_type="Alternance",
            description="Facturation, devis, TVA, circuits de signature, Word/Excel, Anglais B1.",
            contact_email="jobs@cabinet.example.fr",
        )

    def test_gemini_json_evaluation_and_draft(self) -> None:
        def fake_transport(url, payload):
            prompt_text = payload["contents"][0]["parts"][0]["text"]
            if "Évalue la pertinence" in prompt_text:
                body = json.dumps(
                    {
                        "score": 9,
                        "summary": "Très forte adéquation avec l'expérience SODEFOR et Montgeron.",
                        "matching_strengths": ["Facturation/TVA", "Montgeron 91230", "Alternance"],
                        "gaps_or_risks": ["Logiciel interne à prendre en main"],
                        "recommended_contract_fit": "Alternance compatible PGE",
                        "recommended_location_fit": "Montgeron (sur place)",
                    }
                )
            else:
                body = json.dumps(
                    {
                        "email_subject": "Candidature Alternance Assistante de Gestion — Divina Luyeye",
                        "cover_letter": "Madame, Monsieur, ...",
                        "cv_update_suggestions": ["Mettre en avant la TVA et les devis."],
                    }
                )
            return 200, {
                "candidates": [{"content": {"parts": [{"text": f"```json\n{body}\n```"}]}}]
            }

        settings = Settings(gemini_api_key="test-key", gemini_model="gemini-3.8-flash")
        agent = GeminiJobAgent(settings=settings, transport=fake_transport)

        evaluation = agent.evaluate_job(self.sample_job)
        self.assertEqual(evaluation.score, 9)
        self.assertEqual(evaluation.scored_by, "gemini-3.8-flash")
        self.assertIn("Facturation/TVA", evaluation.matching_strengths)

        draft = agent.generate_application_draft(self.sample_job)
        self.assertFalse(draft.approved)
        self.assertEqual(draft.recipient_email, "jobs@cabinet.example.fr")
        self.assertIn("Divina Luyeye", draft.email_subject)

    def test_heuristic_fallback_without_api_key(self) -> None:
        settings = Settings(gemini_api_key="")
        agent = GeminiJobAgent(settings=settings)
        evaluation = agent.evaluate_job(self.sample_job)
        self.assertGreaterEqual(evaluation.score, 8)
        self.assertEqual(evaluation.scored_by, "heuristic_fallback")


if __name__ == "__main__":
    unittest.main()
