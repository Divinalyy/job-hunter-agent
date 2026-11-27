"""Gemini (gemini-3.8-flash) agent for job fit scoring, cover letters, and CV advice."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Tuple

from app.config import (
    DEFAULT_DIVINA_CV_TEXT,
    Settings,
    TARGET_CONTRACTS,
    TARGET_LOCATIONS,
    TARGET_ROLE_KEYWORDS,
)
from app.models import ApplicationDraft, FitEvaluation, JobListing

GEMINI_ENDPOINT_TEMPLATE = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
)


class GeminiAgentError(RuntimeError):
    """Raised when the Gemini API request or response parsing fails."""


GeminiTransport = Callable[[str, Dict[str, Any]], Tuple[int, Dict[str, Any]]]


def default_gemini_transport(url: str, payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url=url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return int(resp.status), json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = {"error": raw}
        return int(err.code), parsed
    except urllib.error.URLError as exc:
        raise GeminiAgentError(f"Erreur réseau Gemini : {exc}") from exc


def _extract_json_block(text: str) -> Dict[str, Any]:
    cleaned = text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    return json.loads(cleaned)


class GeminiJobAgent:
    """Evaluates jobs against Divina Luyeye's CV and generates tailored application packages."""

    def __init__(
        self,
        settings: Settings,
        transport: GeminiTransport = default_gemini_transport,
    ) -> None:
        self.settings = settings
        self.transport = transport

    @property
    def is_configured(self) -> bool:
        return bool(self.settings.gemini_api_key)

    def _call_gemini_json(self, prompt: str) -> Dict[str, Any]:
        url = GEMINI_ENDPOINT_TEMPLATE.format(
            model=self.settings.gemini_model,
            api_key=self.settings.gemini_api_key,
        )
        payload = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.25,
                "responseMimeType": "application/json",
            },
        }
        status, data = self.transport(url, payload)
        if status != 200:
            raise GeminiAgentError(f"Erreur Gemini HTTP {status}: {data}")

        try:
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return _extract_json_block(text)
        except (KeyError, IndexError, json.JSONDecodeError) as exc:
            raise GeminiAgentError(
                f"Réponse Gemini JSON invalide : {exc} | payload={data}"
            ) from exc

    def evaluate_job(
        self, job: JobListing, cv_text: Optional[str] = None
    ) -> FitEvaluation:
        """Score a job from 1 to 10 based on Divina's CV, target roles, contracts, and location."""
        effective_cv = (cv_text or DEFAULT_DIVINA_CV_TEXT).strip()
        if not self.is_configured:
            return self._heuristic_evaluate(job)

        prompt = f"""
Tu es un conseiller carrière expert en recrutement en France.
Évalue la pertinence de cette offre d'emploi pour le CV ci-dessous sur une échelle entière de 1 à 10.

CRITÈRES PRIORITAIRES DE LA CANDIDATE :
- Candidate : {self.settings.candidate_name} (Programme Grande École Istec Paris, 120 ECTS, management international)
- Postes cibles : {", ".join(TARGET_ROLE_KEYWORDS)}
- Contrats cibles : Alternance, Stage, Entry-level / Junior (CDD/CDI débutant)
- Localisation cible : Montgeron (91230), Essonne (91), Paris, Île-de-France, ou Télétravail en France
- Langues : Français principal, Anglais niveau B1 (pénaliser les postes exigeant C1/C2 bilingue natif)
- Compétences clés du CV : gestion administrative, circuits de signature, saisie fournisseurs/clients/banque/OD, déclarations de TVA, devis, factures, contrats, rédaction de courriers, gestion d'agenda, coordination de projet, Word/Excel/PowerPoint.

CV DE LA CANDIDATE :
\"\"\"
{effective_cv}
\"\"\"

OFFRE D'EMPLOI :
- Source : {job.source}
- Intitulé : {job.title}
- Entreprise : {job.company}
- Lieu : {job.location}
- Contrat : {job.contract_type or "Non précisé"}
- Télétravail : {job.remote_policy or "Non précisé"}
- Langues : {job.language_requirement}
- Description :
\"\"\"
{job.description[:4000]}
\"\"\"

Réponds STRICTEMENT en JSON valide avec exactement ces clés :
{{
  "score": <entier entre 1 et 10>,
  "summary": "<synthèse en français de 2 phrases max>",
  "matching_strengths": ["<point fort 1>", "<point fort 2>", "<point fort 3>"],
  "gaps_or_risks": ["<risque ou écart 1>", "<risque ou écart 2>"],
  "recommended_contract_fit": "<ex: Alternance compatible / Stage / Junior>",
  "recommended_location_fit": "<ex: Proche Montgeron / Paris accessible RER D / Télétravail>"
}}
""".strip()

        raw = self._call_gemini_json(prompt)
        raw["scored_by"] = self.settings.gemini_model
        return FitEvaluation.from_dict(raw)

    def generate_application_draft(
        self, job: JobListing, cv_text: Optional[str] = None
    ) -> ApplicationDraft:
        """Generate a tailored cover letter and CV improvement tips for user review."""
        effective_cv = (cv_text or DEFAULT_DIVINA_CV_TEXT).strip()
        if not self.is_configured:
            return self._heuristic_draft(job)

        prompt = f"""
Tu es un coach carrière spécialisé en gestion administrative, office management, coordination de projet et Programme Grande École.
Rédige un dossier de candidature sur-mesure en français (ou en anglais si l'offre l'exige explicitement) pour {self.settings.candidate_name}.

CV :
\"\"\"
{effective_cv}
\"\"\"

OFFRE :
- Poste : {job.title}
- Entreprise : {job.company}
- Lieu : {job.location}
- Contrat : {job.contract_type}
- Description :
\"\"\"
{job.description[:4000]}
\"\"\"

Consignes :
1. Mets en valeur le Programme Grande École (Istec Paris, 120 ECTS), les expériences de Secrétaire administrative (SODEFOR : facturation, devis, TVA, saisie comptable, circuits de signature ; KMCL : gestion de calendrier, rédaction de courriers, archivage), et la maîtrise Word/Excel/PowerPoint + Anglais B1.
2. Donne 3 à 5 suggestions concrètes pour adapter le CV spécifiquement à cette offre.
3. Propose un objet d'e-mail professionnel.

Réponds STRICTEMENT en JSON valide :
{{
  "email_subject": "<objet de l'e-mail>",
  "cover_letter": "<lettre de motivation complète prête à relire et envoyer>",
  "cv_update_suggestions": ["<suggestion 1>", "<suggestion 2>", "<suggestion 3>"]
}}
""".strip()

        raw = self._call_gemini_json(prompt)
        return ApplicationDraft(
            email_subject=str(
                raw.get(
                    "email_subject",
                    f"Candidature — {job.title} — {self.settings.candidate_name}",
                )
            ),
            cover_letter=str(raw.get("cover_letter", "")).strip(),
            cv_update_suggestions=[
                str(item) for item in raw.get("cv_update_suggestions", [])
            ],
            recipient_email=job.contact_email,
            approved=False,
        )

    def _heuristic_evaluate(self, job: JobListing) -> FitEvaluation:
        """Deterministic fallback scorer used when GEMINI_API_KEY is not configured."""
        haystack = f"{job.title} {job.contract_type} {job.location} {job.description}".lower()
        score = 4
        strengths: List[str] = []
        gaps: List[str] = []

        role_hits = [
            kw
            for kw in (
                "assistante administrative",
                "assistant administratif",
                "assistante de gestion",
                "assistant de gestion",
                "assistante de direction",
                "office manager",
                "coordinatrice de projet",
                "coordinateur de projet",
                "chargé de projet",
                "chargée de projet",
                "facturation",
                "devis",
                "tva",
                "coordinatrice",
                "gestion administrative",
            )
            if kw in haystack
        ]
        if role_hits:
            score += min(3, len(role_hits))
            strengths.append(f"Correspondance directe de poste : {', '.join(role_hits[:3])}")

        loc_hits = [loc for loc in TARGET_LOCATIONS if loc.lower() in haystack]
        if loc_hits:
            score += 2
            strengths.append(f"Localisation compatible : {', '.join(loc_hits[:2])}")
        else:
            gaps.append("Localisation hors secteur prioritaire (Montgeron / Paris / Île-de-France).")

        contract_hits = [c for c in TARGET_CONTRACTS if c.lower() in haystack]
        if contract_hits:
            score += 1
            strengths.append(f"Format de contrat ciblé : {', '.join(contract_hits[:2])}")

        if any(term in haystack for term in ("anglais bilingue", "anglais courant", "english native", "c1", "c2")):
            score -= 2
            gaps.append("Exigence d'anglais avancé (profil actuel : niveau B1).")

        if any(term in haystack for term in ("5 ans d'expérience", "7 ans", "senior")):
            score -= 2
            gaps.append("Ancienneté demandée potentiellement supérieure à un profil junior/alternance.")

        final_score = max(1, min(10, score))
        if not strengths:
            strengths.append("Compétences bureautiques (Word, Excel, PowerPoint) et organisation transférables.")
        if not gaps:
            gaps.append("Vérifier les outils internes ou logiciels comptables mentionnés par l'entreprise.")

        return FitEvaluation(
            score=final_score,
            summary=(
                f"Score heuristique {final_score}/10 (mode local sans clé GEMINI_API_KEY) pour {job.title} chez {job.company}."
            ),
            matching_strengths=strengths,
            gaps_or_risks=gaps,
            recommended_contract_fit=", ".join(contract_hits[:2]) if contract_hits else (job.contract_type or "À confirmer"),
            recommended_location_fit=", ".join(loc_hits[:2]) if loc_hits else job.location,
            scored_by="heuristic_fallback",
        )

    def _heuristic_draft(self, job: JobListing) -> ApplicationDraft:
        subject = f"Candidature au poste de {job.title} — {self.settings.candidate_name}"
        letter = (
            f"Madame, Monsieur,\n\n"
            f"Actuellement étudiante en Programme Grande École à l'Istec Paris (120 crédits ECTS validés) "
            f"après un double parcours en Économie & Gestion et Information & Communication à l'Université Saint-Louis de Bruxelles, "
            f"je vous soumets avec enthousiasme ma candidature pour le poste de {job.title} au sein de {job.company}.\n\n"
            f"Mes expériences précédentes en tant que Secrétaire administrative chez SODEFOR et au cabinet d'avocats KMCL "
            f"m'ont permis de développer une solide rigueur opérationnelle : gestion des devis, factures et contrats, "
            f"saisie fournisseurs/clients/banque et déclarations de TVA, mise en place de circuits de signature, "
            f"rédaction de courriers et gestion d'agenda. Je maîtrise la suite bureautique (Word, Excel, PowerPoint) "
            f"et dispose d'un niveau d'anglais B1.\n\n"
            f"Basée à Montgeron (91230), mobile sur Paris et toute l'Île-de-France, je serais ravie d'échanger avec vous "
            f"lors d'un entretien.\n\n"
            f"Je vous prie d'agréer, Madame, Monsieur, l'expression de mes salutations distinguées.\n\n"
            f"{self.settings.candidate_name}\n"
            f"{self.settings.candidate_email} | +33684224183"
        )
        suggestions = [
            f"Mettre en haut du CV le titre ciblé : « {job.title} ».",
            "Valoriser en gras vos réalisations chiffrées sur Excel, facturation, devis et déclarations de TVA (SODEFOR).",
            "Préciser votre disponibilité immédiate sur Montgeron / Paris / Île-de-France (RER D).",
        ]
        return ApplicationDraft(
            email_subject=subject,
            cover_letter=letter,
            cv_update_suggestions=suggestions,
            recipient_email=job.contact_email,
            approved=False,
        )
