"""Official France Travail Offres d'emploi v2 API client using OAuth2 client_credentials."""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Tuple

from app.config import Settings
from app.models import JobListing

TOKEN_URL = "https://entreprise.francetravail.fr/connexion/oauth2/access_token?realm=%2Fpartenaire"
SEARCH_URL = "https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search"

# Default search profiles aligned with Divina Luyeye's CV & target criteria:
# Montgeron (91230), Essonne (91), Paris (75), Val-de-Marne (94), Île-de-France + Remote
DEFAULT_SEARCH_QUERIES: List[Dict[str, str]] = [
    {
        "motsCles": "Assistante administrative",
        "departement": "91",
        "range": "0-24",
    },
    {
        "motsCles": "Assistante de gestion facturation TVA",
        "departement": "75",
        "range": "0-24",
    },
    {
        "motsCles": "Assistante de direction",
        "departement": "75",
        "range": "0-24",
    },
    {
        "motsCles": "Office manager alternance",
        "departement": "75",
        "range": "0-24",
    },
    {
        "motsCles": "Coordinatrice administrative stage alternance",
        "departement": "94",
        "range": "0-19",
    },
]

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


class FranceTravailError(RuntimeError):
    """Raised when France Travail OAuth2 authentication or search fails."""


HttpTransport = Callable[
    [str, str, Dict[str, str], Optional[bytes]], Tuple[int, bytes]
]


def default_http_transport(
    method: str,
    url: str,
    headers: Dict[str, str],
    body: Optional[bytes] = None,
) -> Tuple[int, bytes]:
    """Dependency-free urllib transport compatible with unit tests and serverless."""
    req = urllib.request.Request(url=url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return int(resp.status), resp.read()
    except urllib.error.HTTPError as err:
        return int(err.code), err.read()
    except urllib.error.URLError as exc:
        raise FranceTravailError(f"Erreur réseau France Travail : {exc}") from exc


class FranceTravailClient:
    """OAuth2 client for France Travail Offres d'emploi v2 API."""

    def __init__(
        self,
        settings: Settings,
        transport: HttpTransport = default_http_transport,
    ) -> None:
        self.settings = settings
        self.transport = transport
        self._access_token: Optional[str] = None
        self._token_expires_at: float = 0.0

    @property
    def is_configured(self) -> bool:
        return bool(
            self.settings.france_travail_client_id
            and self.settings.france_travail_client_secret
        )

    def get_access_token(self, force_refresh: bool = False) -> str:
        """Obtain and cache an OAuth2 access token using client_credentials."""
        if not self.is_configured:
            raise FranceTravailError(
                "FRANCE_TRAVAIL_CLIENT_ID et FRANCE_TRAVAIL_CLIENT_SECRET doivent être configurés."
            )

        now = time.time()
        if not force_refresh and self._access_token and now < self._token_expires_at - 30:
            return self._access_token

        form_body = urllib.parse.urlencode(
            {
                "grant_type": "client_credentials",
                "client_id": self.settings.france_travail_client_id,
                "client_secret": self.settings.france_travail_client_secret,
                "scope": self.settings.france_travail_scope,
            }
        ).encode("utf-8")

        status, raw = self.transport(
            "POST",
            TOKEN_URL,
            {"Content-Type": "application/x-www-form-urlencoded"},
            form_body,
        )
        if status != 200:
            raise FranceTravailError(
                f"Échec OAuth2 France Travail (HTTP {status}): {raw.decode('utf-8', errors='replace')}"
            )

        payload = json.loads(raw.decode("utf-8"))
        token = payload.get("access_token")
        if not token:
            raise FranceTravailError("Réponse OAuth2 France Travail sans access_token.")

        expires_in = int(payload.get("expires_in", 1400))
        self._access_token = token
        self._token_expires_at = now + expires_in
        return token

    def search_offers(self, params: Dict[str, str]) -> List[JobListing]:
        """Execute one search query against /v2/offres/search."""
        token = self.get_access_token()
        query_string = urllib.parse.urlencode(params)
        url = f"{SEARCH_URL}?{query_string}"
        status, raw = self.transport(
            "GET",
            url,
            {
                "Authorization": f"Bearer {token}",
                "Accept": "application/json",
            },
            None,
        )

        # Retry once if token expired early
        if status == 401:
            token = self.get_access_token(force_refresh=True)
            status, raw = self.transport(
                "GET",
                url,
                {
                    "Authorization": f"Bearer {token}",
                    "Accept": "application/json",
                },
                None,
            )

        # France Travail returns 204 when 0 offers match, and 206 for paginated slices
        if status == 204:
            return []
        if status not in (200, 206):
            raise FranceTravailError(
                f"Erreur recherche France Travail (HTTP {status}): {raw.decode('utf-8', errors='replace')}"
            )

        data = json.loads(raw.decode("utf-8"))
        results = data.get("resultats", [])
        return [self.normalize_offer(item) for item in results]

    def collect_targeted_jobs(
        self, queries: Optional[List[Dict[str, str]]] = None
    ) -> List[JobListing]:
        """Collect and deduplicate targeted offers across Divina's target roles and areas."""
        if not self.is_configured:
            return []

        deduped: Dict[str, JobListing] = {}
        for query in queries or DEFAULT_SEARCH_QUERIES:
            offers = self.search_offers(query)
            for offer in offers:
                deduped[offer.job_id] = offer
        return list(deduped.values())

    @staticmethod
    def normalize_offer(raw: Dict[str, Any]) -> JobListing:
        """Convert a France Travail v2 offer JSON payload into a normalized JobListing."""
        offer_id = str(raw.get("id", ""))
        title = str(raw.get("intitule", "Poste administratif")).strip()
        entreprise = raw.get("entreprise") or {}
        company = str(entreprise.get("nom") or "Entreprise confidentielle").strip()

        lieu = raw.get("lieuTravail") or {}
        location = str(lieu.get("libelle") or "Île-de-France").strip()

        origine = raw.get("origineOffre") or {}
        url = str(
            origine.get("urlOrigine")
            or f"https://candidat.francetravail.fr/offres/recherche/detail/{offer_id}"
        ).strip()

        description = str(raw.get("description") or "").strip()
        contract_label = str(
            raw.get("typeContratLibelle") or raw.get("typeContrat") or ""
        ).strip()
        nature = str(raw.get("natureContrat") or "").strip()
        if nature and nature.lower() not in contract_label.lower():
            contract_type = f"{contract_label} ({nature})".strip()
        else:
            contract_type = contract_label

        salaire = raw.get("salaire") or {}
        salary = str(salaire.get("libelle") or "").strip()

        contact = raw.get("contact") or {}
        contact_email = str(contact.get("courriel") or "").strip()
        if not contact_email:
            email_match = EMAIL_RE.search(
                f"{contact.get('coordonnees1', '')} {description}"
            )
            if email_match:
                contact_email = email_match.group(0)

        langues = raw.get("langues") or []
        lang_labels = [
            f"{item.get('libelle', '')} ({item.get('exigence', '')})".strip()
            for item in langues
            if isinstance(item, dict) and item.get("libelle")
        ]
        language_requirement = (
            ", ".join(lang_labels) if lang_labels else "Français / Anglais B1"
        )

        remote_policy = "Télétravail mentionné" if "télétravail" in description.lower() else ""

        return JobListing(
            source="france_travail",
            external_id=offer_id,
            title=title,
            company=company,
            location=location,
            url=url,
            description=description,
            contract_type=contract_type,
            salary=salary,
            remote_policy=remote_policy,
            language_requirement=language_requirement,
            contact_email=contact_email,
            posted_at=str(raw.get("dateCreation") or ""),
        )
