"""Application configuration and candidate profile defaults for Divina Luyeye."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

try:
    from dotenv import load_dotenv

    _ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"
    load_dotenv(dotenv_path=_ROOT_ENV if _ROOT_ENV.exists() else None)
except ImportError:
    pass


DEFAULT_DIVINA_CV_TEXT = """Divina Luyeye (Référence : CV 2026.pdf.pdf)
Étudiante — Programme Grande École (Istec Paris)
Adresse : 35 rue du Repos, 91230 Montgeron
Téléphone : +33684224183 | E-mail : divinaluyeye@gmail.com

PROFIL
Étudiante dynamique et résiliente, ayant validé 120 crédits ECTS en Programme Grande École.
Forte motivation pour l'entrepreneuriat et le management international.
Recherche : Alternance, Stage ou poste Junior / Entry-level en assistanat administratif,
office management, coordination de projet, gestion administrative, facturation / devis / TVA.

FORMATION
- 2023 - 2025 : 1ère et 2ème année de Programme Grande École — Istec Paris (120 ECTS)
- 2019 - 2021 : Programme de Bachelier en Information et Communication — Université Saint-Louis, Bruxelles
- 2017 - 2019 : Programme de Bachelier en Économie et Gestion — Université Saint-Louis, Bruxelles
- 2010 - 2017 : Diplôme d'études secondaires (CESS), Économie de gestion & Technique de qualification — Lycée Prince de Liège, Kinshasa

EXPÉRIENCE PROFESSIONNELLE
- avr. 2017 : Secrétaire administrative — SODEFOR (Société de Développement Forestier), Kinshasa
  * Accueil physique et téléphonique
  * Mise en place des circuits de signature des documents
  * Saisie fournisseurs, clients, banque, OD, paiements et déclaration de TVA
  * Gestion de devis, factures, contrats, etc.
- avr. 2016 : Secrétaire administrative — KMCL (Cabinet d'Avocat), Kinshasa
  * Classement de documents et archivage des dossiers
  * Rédaction de courriers
  * Gestion du calendrier (prise de rendez-vous, décalage de réunions, etc.)

COMPÉTENCES & LANGUES
- Gestion administrative, circuits de signature, facturation, devis, TVA, saisie comptable (fournisseurs/clients/banque/OD)
- Coordination administrative et organisation, gestion de projet & suivi opérationnel
- Maîtrise des outils bureautiques : Word, Excel, PowerPoint
- Rédaction de documents et courriers professionnels, gestion d'agenda
- Langues : Français (natif/courant), Anglais (niveau B1)
- Savoir-être : Sens relationnel, esprit d'équipe, organisation, résilience
""".strip()


TARGET_ROLE_KEYWORDS: List[str] = [
    "Assistante administrative",
    "Office Manager",
    "Coordinatrice de projet",
    "Assistante de gestion",
    "Assistante de direction",
    "Chargée de gestion administrative",
    "Facturation Devis TVA",
    "Coordinatrice administrative",
]

TARGET_LOCATIONS: List[str] = [
    "Montgeron",
    "91230",
    "Essonne",
    "91",
    "Paris",
    "75",
    "Île-de-France",
    "Ile-de-France",
    "Télétravail",
    "Remote",
    "France",
]

TARGET_CONTRACTS: List[str] = [
    "Alternance",
    "Apprentissage",
    "Professionnalisation",
    "Stage",
    "Junior",
    "Entry-level",
    "CDD",
    "CDI",
]


def _split_csv(value: str, fallback: List[str]) -> List[str]:
    items = [item.strip() for item in value.split(",") if item.strip()]
    return items if items else list(fallback)


@dataclass
class Settings:
    """Central runtime configuration loaded from environment variables."""

    app_env: str = os.getenv("APP_ENV", "development")
    app_host: str = os.getenv("APP_HOST", "0.0.0.0")
    app_port: int = int(os.getenv("APP_PORT", "8000"))
    frontend_url: str = os.getenv("FRONTEND_URL", "http://localhost:3000")
    cors_origins: List[str] = field(
        default_factory=lambda: _split_csv(
            os.getenv(
                "CORS_ORIGINS",
                "http://localhost:3000,http://127.0.0.1:3000,https://job-hunter-divina.vercel.app",
            ),
            ["http://localhost:3000"],
        )
    )
    extension_bridge_token: str = os.getenv(
        "EXTENSION_BRIDGE_TOKEN", "divina-local-bridge-token"
    )
    cron_secret: str = os.getenv("CRON_SECRET", "divina-cron-secret-2026")

    database_url: str = os.getenv("DATABASE_URL", "").strip()
    default_cv_filename: str = os.getenv("DEFAULT_CV_FILENAME", "CV 2026.pdf.pdf")

    candidate_name: str = os.getenv("CANDIDATE_NAME", "Divina Luyeye")
    candidate_email: str = os.getenv("CANDIDATE_EMAIL", "divinaluyeye@gmail.com")
    candidate_location: str = os.getenv(
        "CANDIDATE_LOCATION", "35 rue du Repos, 91230 Montgeron"
    )
    candidate_english_level: str = os.getenv("CANDIDATE_ENGLISH_LEVEL", "B1")
    target_locations: List[str] = field(
        default_factory=lambda: _split_csv(
            os.getenv("CANDIDATE_TARGET_LOCATIONS", ",".join(TARGET_LOCATIONS)),
            TARGET_LOCATIONS,
        )
    )

    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

    # Optional France Travail API
    france_travail_client_id: str = os.getenv("FRANCE_TRAVAIL_CLIENT_ID", "").strip()
    france_travail_client_secret: str = os.getenv(
        "FRANCE_TRAVAIL_CLIENT_SECRET", ""
    ).strip()
    france_travail_scope: str = os.getenv(
        "FRANCE_TRAVAIL_SCOPE", "api_offresdemploiv2 o2dsoffre"
    )

    # Optional Gmail API / SMTP
    gmail_auth_mode: str = os.getenv("GMAIL_AUTH_MODE", "oauth2")
    gmail_client_id: str = os.getenv("GMAIL_CLIENT_ID", "").strip()
    gmail_client_secret: str = os.getenv("GMAIL_CLIENT_SECRET", "").strip()
    gmail_refresh_token: str = os.getenv("GMAIL_REFRESH_TOKEN", "").strip()
    gmail_sender_email: str = os.getenv(
        "GMAIL_SENDER_EMAIL", "divinaluyeye@gmail.com"
    ).strip()
    gmail_app_password: str = os.getenv("GMAIL_APP_PASSWORD", "").strip()

    scheduler_timezone: str = os.getenv("SCHEDULER_TIMEZONE", "Europe/Paris")
    schedule_hours: List[int] = field(
        default_factory=lambda: [
            int(h.strip())
            for h in os.getenv("SCHEDULE_HOURS", "9,18").split(",")
            if h.strip().isdigit()
        ]
    )
    enable_local_scheduler: bool = (
        os.getenv("ENABLE_LOCAL_SCHEDULER", "true").lower() == "true"
    )
    storage_path: Path = Path(os.getenv("STORAGE_PATH", "./data/jobs_store.json"))


def get_settings() -> Settings:
    """Return a fresh Settings instance reflecting current environment variables."""
    return Settings()
