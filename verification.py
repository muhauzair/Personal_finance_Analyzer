"""Ephemeral signup challenges for the single synchronous Gunicorn worker."""
import hmac
import json
import logging
import os
import re
import secrets
import time
from collections import deque
from http.client import HTTPSConnection, HTTPException
from cachetools import TTLCache

pending = TTLCache(maxsize=500, ttl=600)
history = TTLCache(maxsize=2000, ttl=3600)
sent = deque()
key = secrets.token_bytes(32)
log = logging.getLogger("smartspend.signup")


def setting(name):
    value = os.getenv(name, "").strip()
    # Railway values copied from a .env file sometimes include literal quotes.
    if len(value) >= 2 and value[0] in ("'", '"') and value[-1] == value[0]:
        value = value[1:-1].strip()
    return value


def rejection(response):
    # Classify locally. Never print provider messages, which can contain addresses or keys.
    try:
        data = json.loads(response.read(8192))
        if not isinstance(data, dict):
            data = {}
    except (ValueError, TypeError, HTTPException, OSError, RecursionError):
        data = {}
    status = response.status
    detail = (str(data.get("code", "")) + " " + str(data.get("message", ""))).lower()
    if status == 429 or "rate_limit" in detail:
        return "RATE_LIMIT"
    if status >= 500:
        return "PROVIDER"
    if "ip address" in detail or "unrecognised ip" in detail or "unauthorized_ip" in detail:
        return "IP_ACCESS"
    if status == 402 or "credit" in detail or "quota" in detail:
        return "QUOTA"
    if "sender" in detail or "sending domain" in detail:
        return "SENDER"
    if "suspended" in detail or "not activated" in detail:
        return "ACCOUNT"
    if "permission" in detail or "scope" in detail or status == 403:
        return "ACCESS"
    if status == 401 or "api key" in detail or "key not found" in detail:
        return "API_KEY"
    return "REQUEST"


def send_email(email, code):
    from email_validator import validate_email, EmailNotValidError
    from ssl import SSLError
    from socket import gaierror

    sender = setting("BREVO_SENDER_EMAIL")
    api_key = setting("BREVO_API_KEY")
    failure = "Could not send the code. Email verification is unavailable. Please contact support."
    if (not api_key or not api_key.isascii() or not api_key.isprintable()
            or " " in api_key or "*" in api_key or api_key.startswith("xsmtpsib-")):
        log.error("OTP CONFIG_KEY - set BREVO_API_KEY to the full Brevo API key.")
        raise ValueError(failure)
    try:
        sender = validate_email(sender, check_deliverability=False, allow_smtputf8=False,
                                allow_display_name=True).ascii_email
    except EmailNotValidError:
        log.error("OTP CONFIG_SENDER - set BREVO_SENDER_EMAIL to the verified sender address.")
        raise ValueError(failure) from None

    payload = {
        "sender": {"name": "SmartSpend", "email": sender},
        "to": [{"email": email}],
        "subject": "Verify your SmartSpend signup",
        "textContent": f"Your SmartSpend verification code is {code}.\n\n"
                       "Enter it in the browser where you started signup. It expires in 10 minutes. "
                       "Never share this code. If you did not request it, ignore this email."
    }
    temporary = "Could not send the code. Email service temporarily unavailable. Please try again later."
    # Retry only while connecting, before any email request can have reached Brevo.
    for attempt in range(2):
        conn = HTTPSConnection("api.brevo.com", timeout=6)
        connected = False
        try:
            conn.connect()
            connected = True
            conn.request("POST", "/v3/smtp/email", json.dumps(payload).encode(),
                         {"api-key": api_key, "Content-Type": "application/json",
                          "Accept": "application/json"})
            response = conn.getresponse()
            if response.status == 201:
                log.info("OTP ACCEPTED HTTP 201")
                return
            reason = rejection(response)
            log.error("OTP %s HTTP %s", reason, response.status)
            if reason in ("RATE_LIMIT", "PROVIDER", "QUOTA"):
                raise ValueError(temporary)
            raise ValueError(failure)
        except SSLError:
            log.error("OTP TLS - check HTTPS certificate trust and network.")
            raise ValueError(temporary) from None
        except (OSError, HTTPException) as exc:
            if not connected and attempt == 0:
                continue
            reason = "DNS" if isinstance(exc, gaierror) else "NETWORK"
            log.error("OTP %s - %s", reason, type(exc).__name__)
            raise ValueError(temporary) from None
        finally:
            conn.close()


def fingerprint(challenge, code):
    return hmac.digest(key, (challenge + ":" + code).encode(), "sha256")


def issue(account, browser, previous=None):
    email = account[2]
    now = time.monotonic()
    while sent and sent[0] <= now-3600:
        sent.popleft()
    if len(sent) >= 60:
        raise ValueError("Email service is busy. Please try later.")
    for identifier,limit in [(email,5),("browser:"+browser,10)]:
        times = [t for t in history.get(identifier,[]) if t > now-3600]
        if times and now-times[-1] < 60:
            raise ValueError("Wait 60 seconds between code requests. Check your inbox and spam folder.")
        if len(times) >= limit:
            raise ValueError("Too many code requests. Try again in an hour.")
    for identifier in (email,"browser:"+browser):
        history[identifier] = [t for t in history.get(identifier,[]) if t > now-3600]+[now]
    sent.append(now)
    challenge = secrets.token_urlsafe(32)
    code = f"{secrets.randbelow(1_000_000):06d}"
    old = pending.get(previous)
    while old and hmac.compare_digest(old["digest"],fingerprint(previous,code)):
        code = f"{secrets.randbelow(1_000_000):06d}"
    send_email(email,code)
    pending.pop(previous,None)
    pending[challenge] = dict(account=account,digest=fingerprint(challenge,code),left=5)
    return challenge


def consume(challenge, code):
    entry = pending.get(challenge)
    if not entry:
        raise ValueError("Verification expired. Please start signup again.")
    if re.fullmatch("[0-9]{6}",code) and hmac.compare_digest(entry["digest"],fingerprint(challenge,code)):
        return pending.pop(challenge)["account"]
    entry["left"] -= 1
    if entry["left"] == 0:
        pending.pop(challenge,None)
        raise ValueError("Too many incorrect attempts. Please start signup again.")
    raise ValueError(f'Incorrect code. Attempts remaining: {entry["left"]}.')
