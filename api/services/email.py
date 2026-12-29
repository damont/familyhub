import asyncio
import html
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from api.config import get_settings

logger = logging.getLogger(__name__)


async def send_password_reset_email(to_email: str, reset_url: str) -> None:
    settings = get_settings()

    if not settings.smtp_email or not settings.smtp_app_password:
        if "localhost" in settings.frontend_base_url:
            logger.warning("SMTP not configured; logging reset link (dev only)")
            logger.info("Password reset link for %s: %s", to_email, reset_url)
            return
        raise RuntimeError("SMTP not configured")

    safe_url = html.escape(reset_url, quote=True)
    msg = MIMEMultipart("alternative")
    msg["Subject"] = "Reset your Recipes password"
    msg["From"] = settings.smtp_email
    msg["To"] = to_email

    text = f"Reset your password by visiting:\n\n{reset_url}\n\nThis link expires in 1 hour."
    body = f"""\
<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><meta name="x-apple-disable-message-reformatting"></head>
<body style="margin:0; padding:20px; font-family:Arial, sans-serif; background-color:#f5f5f5;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:480px; margin:0 auto; background:#ffffff; border-radius:8px; padding:32px;">
<tr><td>
<h2 style="margin:0 0 16px 0; color:#333;">Reset your password</h2>
<p style="color:#555; line-height:1.5;">Click the button below to choose a new password:</p>
<p style="text-align:center; margin:24px 0;">
<a href="{safe_url}" target="_blank" style="display:inline-block; padding:12px 24px; background-color:#d9692b; color:#ffffff; text-decoration:none; border-radius:6px; font-weight:bold;">Reset password</a>
</p>
<p style="color:#888; font-size:13px; line-height:1.5;">If the button doesn't work, copy and paste this link into your browser:</p>
<p style="font-size:13px; word-break:break-all;"><a href="{safe_url}" target="_blank" style="color:#d9692b; text-decoration:underline;">{safe_url}</a></p>
<p style="color:#888; font-size:13px; margin-top:24px;">This link expires in 1 hour. If you didn't ask for this, you can ignore this email.</p>
</td></tr>
</table>
</body>
</html>"""

    msg.attach(MIMEText(text, "plain", _charset="utf-8"))
    msg.attach(MIMEText(body, "html", _charset="utf-8"))

    def _send() -> None:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
            server.starttls()
            server.login(settings.smtp_email, settings.smtp_app_password)
            server.sendmail(settings.smtp_email, to_email, msg.as_string())

    await asyncio.to_thread(_send)
