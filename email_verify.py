"""Email OTP verification helper using Gmail App Password (SMTP SSL)."""

from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
import os
from pathlib import Path
import secrets
import smtplib


# Accounts listed here skip email OTP verification on registration and login.
DEFAULT_EXEMPT_EMAILS = {
    'admin@careerpath.local',
    'student@careerpath.local',
}

# Existing accounts listed here still require email OTP verification on login.
FORCE_VERIFY_EMAILS = {
    'abhinavp01777@gmail.com',
}


def get_exempt_emails():
    """Return normalized set of emails exempt from email OTP verification."""
    exempt = {e.strip().lower() for e in DEFAULT_EXEMPT_EMAILS if e.strip()}
    raw = os.environ.get('VERIFICATION_EXEMPT_EMAILS', '')
    for item in raw.split(','):
        cleaned = item.strip().lower()
        if cleaned:
            exempt.add(cleaned)
    return exempt


def is_verification_exempt(email, role='student'):
    """Return True if the account should bypass email OTP verification."""
    if role == 'admin':
        return True
    cleaned = (email or '').strip().lower()
    if not cleaned or cleaned in FORCE_VERIFY_EMAILS:
        return False
    return cleaned in get_exempt_emails()


def requires_login_otp(user_row):
    """Return True if this user must complete email OTP verification on login."""
    if not user_row:
        return False
    email = (user_row['email'] or '').strip().lower()
    role = user_row['role'] or 'student'
    if is_verification_exempt(email, role):
        return False
    if email in FORCE_VERIFY_EMAILS:
        return True
    if user_row['is_verified'] == 0:
        return True
    try:
        return bool(user_row['require_login_otp'])
    except (KeyError, IndexError):
        return False


def generate_otp():
    """Generate a cryptographically random 6-digit verification code."""
    return f'{secrets.randbelow(1000000):06d}'


def otp_expiry_iso(minutes=10):
    """Return a UTC ISO-8601 expiration timestamp `minutes` from now."""
    return (datetime.now(timezone.utc) + timedelta(minutes=minutes)).isoformat()


def is_otp_expired(expires_iso):
    """Return True if the stored ISO-8601 expiration timestamp has passed or is invalid."""
    if not expires_iso:
        return True
    try:
        exp = datetime.fromisoformat(str(expires_iso))
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        return datetime.now(timezone.utc) > exp
    except ValueError:
        return True


def send_verification_email(to_email, name, code):
    """Send a 6-digit OTP email via Gmail SMTP_SSL. Returns (ok, status_msg)."""
    smtp_email = os.environ.get('SMTP_EMAIL', '').strip()
    smtp_pass = os.environ.get('SMTP_APP_PASSWORD', '').strip().replace(' ', '')
    if not smtp_email or not smtp_pass:
        return False, 'not_configured'

    msg = EmailMessage()
    msg['Subject'] = f'{code} is your CareerPath verification code'
    msg['From'] = f'CareerPath <{smtp_email}>'
    msg['To'] = to_email

    display_name = (name or 'there').strip()
    logo_path = Path(__file__).resolve().parent / 'static' / 'cp-logo.png'
    has_logo = logo_path.is_file()
    header_logo = (
        '<img src="cid:cp-logo" width="32" height="32" alt="CareerPath" style="display: block; border-radius: 8px;">'
        if has_logo else
        '<span style="display: inline-block; width: 32px; height: 32px; line-height: 32px; text-align: center; border-radius: 8px; background: #1e2b66; color: #ffffff; font-weight: 700; font-size: 14px; font-family: Georgia, serif;">CP</span>'
    )
    footer_logo = (
        '<img src="cid:cp-logo" width="28" height="28" alt="CareerPath" style="display: block; margin: 0 auto; border-radius: 7px;">'
        if has_logo else
        '<span style="display: inline-block; width: 28px; height: 28px; line-height: 28px; text-align: center; border-radius: 7px; background: #1e2b66; color: #ffffff; font-weight: 700; font-size: 12px; font-family: Georgia, serif;">CP</span>'
    )

    msg.set_content(
        f'Hi {display_name},\n\n'
        'This is your one time verification code.\n\n'
        f'{code}\n\n'
        'This code is only active for the next 10 minutes. Once the code expires you will have to resubmit a request for a code.\n\n'
        'Keep building your future!\n'
        'CareerPath\n'
    )
    msg.add_alternative(
        f"""
        <div style="background-color: #f6f7f9; padding: 32px 16px; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif; color: #18181b;">
          <table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="max-width: 520px; margin: 0 auto; background: #ffffff; border-radius: 12px; padding: 32px 28px;">
            <tr>
              <td style="padding-bottom: 28px;">
                <table role="presentation" cellpadding="0" cellspacing="0" width="100%">
                  <tr>
                    <td align="left" style="vertical-align: middle;">
                      {header_logo}
                    </td>
                    <td align="right" style="vertical-align: middle; font-size: 13px; font-weight: 600; color: #18181b;">
                      CareerPath
                    </td>
                  </tr>
                </table>
              </td>
            </tr>
            <tr>
              <td style="font-size: 15px; line-height: 1.6; color: #27272a; padding-bottom: 14px;">
                Hi {display_name},
              </td>
            </tr>
            <tr>
              <td style="font-size: 15px; line-height: 1.6; color: #27272a; padding-bottom: 20px;">
                This is your one time verification code.
              </td>
            </tr>
            <tr>
              <td style="padding-bottom: 22px;">
                <div style="background: #f1f2f4; border-radius: 10px; padding: 24px 16px; text-align: center; font-size: 32px; font-weight: 700; letter-spacing: 10px; color: #111827;">{code}</div>
              </td>
            </tr>
            <tr>
              <td style="font-size: 14px; line-height: 1.6; color: #3f3f46; padding-bottom: 22px;">
                This code is only active for the next 10 minutes. Once the code expires you will have to resubmit a request for a code.
              </td>
            </tr>
            <tr>
              <td style="font-size: 14px; line-height: 1.6; color: #27272a; padding-bottom: 28px;">
                Keep building your future!<br>
                <strong>CareerPath</strong>
              </td>
            </tr>
            <tr>
              <td align="center">
                {footer_logo}
              </td>
            </tr>
          </table>
        </div>
        """,
        subtype='html',
    )
    if has_logo:
        html_part = msg.get_payload()[1]
        html_part.add_related(
            logo_path.read_bytes(),
            maintype='image',
            subtype='png',
            cid='<cp-logo>',
            filename='cp-logo.png',
        )

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=10) as server:
            server.login(smtp_email, smtp_pass)
            server.send_message(msg)
        return True, 'sent'
    except Exception as exc:
        return False, str(exc)
