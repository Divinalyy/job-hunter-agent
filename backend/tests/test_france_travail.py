from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import Settings
from app.services.france_travail import FranceTravailClient


class TestFranceTravailClient(unittest.TestCase):
    def test_oauth2_caching_and_offer_normalization(self) -> None:
        calls = []

        def fake_transport(method, url, headers, body):
            calls.append((method, url))
            if "oauth2/access_token" in url:
                return 200, json.dumps({"access_token": "ft-tok-1", "expires_in": 1500}).encode()
            if "offres/search" in url:
                payload = {
                    "resultats": [
                        {
                            "id": "182ABCD",
                            "intitule": "Assistante de gestion administrative et facturation (H/F)",
                            "entreprise": {"nom": "SODEFOR IDF"},
                            "lieuTravail": {"libelle": "91 - MONTGERON"},
                            "typeContrat": "CDD",
                            "typeContratLibelle": "Contrat à durée déterminée - 12 Mois",
                            "natureContrat": "Alternance",
                            "description": "Gestion devis, factures, déclaration TVA. Contact: rh@idf.example.fr",
                            "salaire": {"libelle": "Mensuel de 1850 Euros"},
                            "origineOffre": {
                                "urlOrigine": "https://candidat.francetravail.fr/offres/recherche/detail/182ABCD"
                            },
                        }
                    ]
                }
                return 206, json.dumps(payload).encode()
            raise AssertionError(f"Unexpected URL: {url}")

        settings = Settings(
            france_travail_client_id="cid",
            france_travail_client_secret="csec",
        )
        client = FranceTravailClient(settings=settings, transport=fake_transport)

        offers1 = client.search_offers({"motsCles": "Assistante", "departement": "91"})
        offers2 = client.search_offers({"motsCles": "Office Manager", "departement": "75"})

        self.assertEqual(len(offers1), 1)
        self.assertEqual(len(offers2), 1)
        self.assertEqual(offers1[0].source, "france_travail")
        self.assertEqual(offers1[0].company, "SODEFOR IDF")
        self.assertEqual(offers1[0].contact_email, "rh@idf.example.fr")
        self.assertIn("Alternance", offers1[0].contract_type)
        # Token endpoint called only once thanks to caching
        token_calls = [c for c in calls if "oauth2/access_token" in c[1]]
        self.assertEqual(len(token_calls), 1)

    def test_204_no_content_returns_empty_list(self) -> None:
        def fake_transport(method, url, headers, body):
            if "oauth2/access_token" in url:
                return 200, b'{"access_token": "tok", "expires_in": 1500}'
            return 204, b""

        settings = Settings(
            france_travail_client_id="cid",
            france_travail_client_secret="csec",
        )
        client = FranceTravailClient(settings=settings, transport=fake_transport)
        self.assertEqual(client.search_offers({"motsCles": "RareRole"}), [])


if __name__ == "__main__":
    unittest.main()
