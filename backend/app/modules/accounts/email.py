import logging

import httpx

from app.core.config import Settings

logger = logging.getLogger(__name__)
SEND_URL = "https://api.resend.com/emails"


def deliver_code(settings: Settings, email: str, purpose: str, subject: str, code: str) -> None:
    path = "/verify" if purpose == "verify" else "/reset"
    expiry = "24 hours" if purpose == "verify" else "30 minutes"
    text = (
        f"Your Spot-On code is:\n\n{code}\n\n"
        f"Enter it at {settings.origin}{path}. It expires after {expiry}. "
        "You can ignore this message if you did not request it."
    )
    try:
        response = httpx.post(
            SEND_URL,
            headers={"Authorization": f"Bearer {settings.resend_api_key.get_secret_value()}"},
            json={"from": settings.mail_from, "to": [email], "subject": subject, "text": text},
            timeout=8,
            follow_redirects=False,
        )
    except httpx.HTTPError:
        logger.warning("account_email_transport_failure")
    else:
        if not response.is_success:
            logger.warning("account_email_rejected status=%s", response.status_code)
