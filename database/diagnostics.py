"""Classify startup failures without displaying the raw DSN or server text."""
import re
import socket


def diagnose(exc, config):
    text = str(exc).lower()
    state = getattr(exc, "sqlstate", None) or ""
    if not re.fullmatch("[0-9A-Z]{5}", state):
        state = ""
    suffix = f" (SQLSTATE {state})" if state else ""

    def report(code, advice):
        return f"[{code}]{suffix} {advice}"

    if any(x in text for x in ("tenant or user not found", "tenant not found", "unknown tenant", "tenant/user")):
        return report("PROJECT", "Copy the Session pooler URI again from the project with the seven tables. Check that the project is active.")
    if any(x in text for x in ("circuit breaker", "too many authentication", "temporarily banned", "rate limit")):
        return report("LIMIT", "Pause retries. Check database logs and network bans in Supabase before retrying.")
    if state == "28P01" or "password authentication failed" in text or "invalid password" in text or "28p01" in text:
        return report("AUTH", "Password rejected. Check the selected project. Enter the current database password exactly at the hidden prompt. After a reset retry once.")
    if state == "53300" or any(x in text for x in ("max client", "maxclients", "too many connections", "remaining connection slots", "pool size")):
        return report("BUSY", "Connection limit reached. Close idle database clients and try later.")
    if state == "42501" or "permission denied for" in text:
        return report("ACCESS", "Check that you copied the project's postgres Session pooler URI and can read the smartspend schema.")
    if state in ("42P01","3F000"):
        return report("SCHEMA", "Check that this project contains the smartspend schema and all seven tables.")
    if any(x in text for x in ("certificate verify failed", "ssl error", "tls error", "ssl handshake", "does not support ssl")):
        return report("TLS", "The encrypted connection failed. Check the pooler URI and your network. Keep TLS enabled.")
    if state == "28000" or "no pg_hba.conf" in text or "not allowed" in text:
        return report("POLICY", "The server refused access. Check the project role and allowed networks.")
    if "could not translate host" in text or "failed to resolve host" in text or "getaddrinfo failed" in text:
        return report("DNS", "Cannot resolve the pooler host. Recopy the URI and check internet or DNS settings.")
    # Only check reachability of the same validated pooler endpoint. No credentials sent.
    try:
        with socket.create_connection((config["host"], config["port"]), timeout=5):
            pass
    except socket.gaierror:
        return report("DNS", "The pooler hostname did not resolve. Check the URI and internet connection.")
    except OSError:
        return report("NETWORK", "The pooler could not be reached on port 5432. Check network access or try a mobile hotspot.")
    if "timeout" in text or "timed out" in text:
        return report("TIMEOUT", "Port 5432 is reachable now, but PostgreSQL timed out. Check project status and retry once.")
    return report("SERVER", "Port 5432 is reachable now. Check Supabase project status and the pooler logs for this connection attempt.")
