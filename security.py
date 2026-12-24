"""Shared credential and local HTTP security policy."""
from __future__ import annotations

import json
import os
import re
import urllib.parse
import urllib.request


OPENAI_BASE = "https://api.openai.com/v1"
DEFAULT_BASE = "https://api.deepseek.com/v1"
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}


def normalize_base_url(url: str) -> str:
    """Only HTTPS and explicit loopback HTTP endpoints may receive credentials."""
    url = url.strip()
    if not url or any(c.isspace() or ord(c) < 32 or c in "\\?#" for c in url):
        raise ValueError("Invalid API Base URL; use HTTPS or a loopback HTTP address")
    parsed = urllib.parse.urlsplit(url)
    host = parsed.hostname
    if (not host or parsed.username is not None or parsed.password is not None
            or "%" in parsed.netloc or parsed.scheme not in ("http", "https")
            or (parsed.scheme == "http" and host not in LOOPBACK_HOSTS)):
        raise ValueError("Use an HTTPS or loopback HTTP API Base URL without embedded credentials")
    port = parsed.port  # Also rejects malformed/out-of-range ports.
    authority = f"[{host}]" if ":" in host else host
    if port is not None and port != {"http": 80, "https": 443}[parsed.scheme]:
        authority += f":{port}"
    return urllib.parse.urlunsplit((parsed.scheme, authority, parsed.path.rstrip("/"), "", ""))


def same_endpoint(left: str, right: str) -> bool:
    try:
        return normalize_base_url(left) == normalize_base_url(right)
    except ValueError:
        return False


def default_base_url() -> str:
    return (os.environ.get("BASE_URL", "").strip()
            or os.environ.get("OPENAI_BASE_URL", "").strip()
            or (OPENAI_BASE if os.environ.get("OPENAI_API_KEY", "").strip() else DEFAULT_BASE))


def environment_key(base_url: str) -> str:
    """A generic key requires an explicit BASE_URL; an OpenAI key defaults to OpenAI."""
    generic_url = os.environ.get("BASE_URL", "").strip()
    generic_key = os.environ.get("API_KEY", "").strip()
    if generic_key and same_endpoint(base_url, generic_url):
        return generic_key
    openai_url = os.environ.get("OPENAI_BASE_URL", "").strip() or OPENAI_BASE
    if same_endpoint(base_url, openai_url):
        return os.environ.get("OPENAI_API_KEY", "").strip()
    return ""


def validate_api_key(api_key: str) -> str:
    if any(ord(char) < 32 or ord(char) > 126 for char in api_key):
        raise ValueError("API Key must contain printable ASCII characters only")
    return api_key


def extra_headers(base_url: str) -> dict[str, str]:
    """Extra headers may contain secrets and belong to the configured endpoint only."""
    configured = os.environ.get("BASE_URL", "") or os.environ.get("OPENAI_BASE_URL", "")
    if not same_endpoint(base_url, configured):
        return {}
    try:
        data = json.loads(os.environ.get("EXTRA_HEADERS", "{}"))
    except ValueError:
        return {}
    if not isinstance(data, dict):
        return {}
    reserved = {"authorization", "proxy-authorization", "host", "content-length", "transfer-encoding"}
    return {str(k): str(v) for k, v in data.items()
            if str(k).lower() not in reserved and re.fullmatch(r"[!#$%&'*+.^_\x60|~0-9A-Za-z-]+", str(k))
            and not any(ord(char) < 32 or ord(char) > 255 for char in str(v))}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def credential_urlopen(request: urllib.request.Request, timeout: float):
    """Never follow redirects on authenticated requests; bypass proxies for loopback."""
    url = normalize_base_url(request.full_url)
    handlers = [NoRedirect()]
    if urllib.parse.urlsplit(url).hostname in LOOPBACK_HOSTS:
        handlers.append(urllib.request.ProxyHandler({}))
    return urllib.request.build_opener(*handlers).open(request, timeout=timeout)


def redact_text(text: str, *secrets: str) -> str:
    for secret in sorted(set(filter(None, secrets)), key=len, reverse=True):
        # A short local placeholder (e.g. "x") is not a useful redaction target.
        if len(secret) >= 4:
            text = text.replace(secret, "[REDACTED]")
    return text


def redact_data(value, *secrets: str):
    if isinstance(value, str):
        return redact_text(value, *secrets)
    if isinstance(value, dict):
        return {redact_text(k, *secrets): redact_data(v, *secrets) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_data(item, *secrets) for item in value]
    return value
