from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import Settings
from app.services.gmail_service import ApprovalRequiredError, GmailService


class TestGmailAndApproval(unittest.TestCase):
    def test_blocks_sending_without_explicit_approval(self) -> None:
        settings = Settings(
            gmail_auth_mode="oauth2",
            gmail_client_id="cid",
            gmail_client_secret="csec",
            gmail_refresh_token="rtok",
        )
        service = GmailService(settings=settings)
        with self.assertRaises(ApprovalRequiredError):
            service.send_approved_application(
                approved=False,
                recipient_email="hr@company.fr",
                subject="Candidature",
                body_text="Bonjour",
            )

    def test_sends_when_approved(self) -> None:
        captured = []

        def fake_transport(url, headers, body):
            captured.append((url, headers))
            if "oauth2.googleapis.com/token" in url:
                return 200, {"access_token": "gmail-access-token"}
            if "gmail.googleapis.com" in url:
                return 200, {"id": "msg-12345"}
            raise AssertionError(f"Unexpected URL: {url}")

        settings = Settings(
            gmail_auth_mode="oauth2",
            gmail_client_id="cid",
            gmail_client_secret="csec",
            gmail_refresh_token="rtok",
            gmail_sender_email="divinaluyeye@gmail.com",
        )
        service = GmailService(settings=settings, transport=fake_transport)
        result = service.send_approved_application(
            approved=True,
            recipient_email="recrutement@entreprise.fr",
            subject="Candidature Assistante de Gestion — Divina Luyeye",
            body_text="Madame, Monsieur, je vous soumets ma candidature.",
        )
        self.assertEqual(result["provider"], "gmail_oauth2")
        self.assertEqual(result["message_id"], "msg-12345")
        self.assertEqual(len(captured), 2)


if __name__ == "__main__":
    unittest.main()
