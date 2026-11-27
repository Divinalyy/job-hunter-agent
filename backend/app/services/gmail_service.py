"""Gmail delivery service strictly gated by explicit human approval (optional if unconfigured)."""

from __future__ import annotations

import base64
import json
import smtplib
import urllib.error
import urllib.parse
import urllib.request
from email.message import EmailMessage
from typing import Any, Callable, Dict, Tuple

from app.config import Settings

GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GMAIL_SEND_URL = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"


class ApprovalRequiredError(PermissionError):
    """Raised if an attempt is made to send an email without explicit user approval."""


class GmailDeliveryError(RuntimeError):
    """Raised when Gmail authentication or sending fails."""


OAuthTransport = Callable[[str, Dict[str, str], bytes], Tuple[int, Dict[str, Any]]]


def _default_oauth_transport(
    url: str, headers: Dict[str, str], body: bytes
) -> Tuple[int, Dict[str, Any]]:
    req = urllib.request.Request(url=url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8")
            return int(resp.status), json.loads(raw) if raw else {}
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = {"error": raw}
        return int(err.code), parsed
    except urllib.error.URLError as exc:
        raise GmailDeliveryError(f"Erreur réseau Gmail : {exc}") from exc


class GmailService:
    """Sends application emails via Gmail API (OAuth2) or Gmail SMTP only after approval."""

    def __init__(
        self,
        settings: Settings,
        transport: OAuthTransport = _default_oauth_transport,
    ) -> None:
        self.settings = settings
        self.transport = transport

    @property
    def is_configured(self) -> bool:
        mode = self.settings.gmail_auth_mode.lower().strip()
        if mode == "smtp":
            return bool(
                (self.settings.gmail_sender_email or self.settings.candidate_email)
                and self.settings.gmail_app_password
            )
        return bool(
            self.settings.gmail_client_id
            and self.settings.gmail_client_secret
            and self.settings.gmail_refresh_token
        )

    def send_approved_application(
        self,
        *,
        approved: bool,
        recipient_email: str,
        subject: str,
        body_text: str,
    ) -> Dict[str, str]:
        """Send an email ONLY when `approved` is explicitly True."""
        if not approved:
            raise ApprovalRequiredError(
                "Envoi bloqué : la validation explicite de Divina Luyeye est obligatoire."
            )
        if not recipient_email or "@" not in recipient_email:
            raise GmailDeliveryError("Adresse e-mail du destinataire invalide ou manquante.")
        if not subject.strip() or not body_text.strip():
            raise GmailDeliveryError("L'objet et le corps de la lettre de motivation sont requis.")

        msg = EmailMessage()
        msg["From"] = self.settings.gmail_sender_email or self.settings.candidate_email
        msg["To"] = recipient_email.strip()
        msg["Subject"] = subject.strip()
        msg["Reply-To"] = self.settings.candidate_email
        msg.set_content(body_text.strip())

        mode = self.settings.gmail_auth_mode.lower().strip()
        if mode == "smtp":
            return self._send_via_smtp(msg)
        return self._send_via_oauth2(msg)

    def _send_via_oauth2(self, msg: EmailMessage) -> Dict[str, str]:
        if not (
            self.settings.gmail_client_id
            and self.settings.gmail_client_secret
            and self.settings.gmail_refresh_token
        ):
            raise GmailDeliveryError(
                "Identifiants Gmail OAuth2 non configurés. Utilisez le mode brouillon/copie manuelle dans le dashboard."
            )

        token_payload = urllib.parse.urlencode(
            {
                "client_id": self.settings.gmail_client_id,
                "client_secret": self.settings.gmail_client_secret,
                "refresh_token": self.settings.gmail_refresh_token,
                "grant_type": "refresh_token",
            }
        ).encode("utf-8")

        status, token_data = self.transport(
            GOOGLE_TOKEN_URL,
            {"Content-Type": "application/x-www-form-urlencoded"},
            token_payload,
        )
        if status != 200 or "access_token" not in token_data:
            raise GmailDeliveryError(
                f"Échec rafraîchissement token Gmail OAuth2 (HTTP {status}): {token_data}"
            )

        raw_mime = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")
        send_payload = json.dumps({"raw": raw_mime}).encode("utf-8")
        send_status, send_data = self.transport(
            GMAIL_SEND_URL,
            {
                "Authorization": f"Bearer {token_data['access_token']}",
                "Content-Type": "application/json",
            },
            send_payload,
        )
        if send_status not in (200, 202):
            raise GmailDeliveryError(
                f"Échec d'envoi Gmail API (HTTP {send_status}): {send_data}"
            )

        return {
            "provider": "gmail_oauth2",
            "message_id": str(send_data.get("id", "sent")),
        }

    def _send_via_smtp(self, msg: EmailMessage) -> Dict[str, str]:
        sender = self.settings.gmail_sender_email or self.settings.candidate_email
        password = self.settings.gmail_app_password
        if not sender or not password:
            raise GmailDeliveryError(
                "GMAIL_SENDER_EMAIL et GMAIL_APP_PASSWORD requis en mode SMTP."
            )

        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as smtp:
                smtp.login(sender, password)
                smtp.send_message(msg)
        except Exception as exc:
            raise GmailDeliveryError(f"Échec d'envoi Gmail SMTP : {exc}") from exc

        return {
            "provider": "gmail_smtp",
            "message_id": str(msg.get("Message-ID") or "smtp-sent"),
        }
