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


def send_email(email, code):
    sender = os.getenv("BREVO_SENDER_EMAIL", "").strip()
    api_key = os.getenv("BREVO_API_KEY", "").strip()
    if not sender or not api_key:
        log.error("Set BREVO_SENDER_EMAIL and BREVO_API_KEY in Railway.")
        raise ValueError("Email verification is unavailable. Please try later.")
    payload = {
        "sender":{"name":"SmartSpend","email":sender},
        "to":[{"email":email}],
        "subject":"Verify your SmartSpend signup",
        "textContent":f"Your SmartSpend verification code is {code}.\n\n"
                      "Enter it in the browser where you started signup. It expires in 10 minutes. "
                      "Never share this code. If you did not request it, ignore this email."
    }
    conn = HTTPSConnection("api.brevo.com", timeout=8)
    failure = "Could not send the code. Please try again in a minute."
    try:
        conn.request("POST","/v3/smtp/email",json.dumps(payload).encode(),
                     {"api-key":api_key,"Content-Type":"application/json","Accept":"application/json"})
        response = conn.getresponse()
        if response.status != 201:
            log.error("Brevo rejected signup email (HTTP %s). Check sender, key and quota.",response.status)
            raise ValueError(failure)
    except (OSError, HTTPException, UnicodeError):
        log.error("Could not reach Brevo or invalid API key format.")
        raise ValueError(failure) from None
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
