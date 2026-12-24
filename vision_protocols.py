"""Pure request/response adapters for one-pass vision parsing.

Only send_vision performs transport, to the explicitly selected provider.
All adapters preserve the same canonical image block: data:image/*;base64,...
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any
import json
import io
import urllib.error
import urllib.parse
import urllib.request

from security import credential_urlopen, normalize_base_url, redact_data, redact_text, validate_api_key


@dataclass(frozen=True)
class VisionRequest:
    prompt: str
    image_urls: tuple[str, ...]
    model: str
    max_tokens: int | None = None
    temperature: float | None = None

    def __post_init__(self):
        if not self.prompt.strip():
            raise ValueError("vision prompt cannot be empty")
        if not self.image_urls or len(self.image_urls) > 3:
            raise ValueError("vision requests require 1-3 images")
        if any(not x.startswith("data:image/") or "," not in x for x in self.image_urls):
            raise ValueError("vision images must be data URLs")
        if not self.model.strip():
            raise ValueError("vision model cannot be empty")


def _openai_content(request: VisionRequest) -> list[dict[str, Any]]:
    return [
        {"type": "text", "text": request.prompt},
        *({"type": "image_url", "image_url": {"url": url, "detail": "auto"}} for url in request.image_urls),
    ]


def _anthropic_content(request: VisionRequest) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = [{"type": "text", "text": request.prompt}]
    for url in request.image_urls:
        header, encoded = url.split(",", 1)
        media_type = header.removeprefix("data:").removesuffix(";base64")
        result.append({"type": "image", "source": {"type": "base64", "media_type": media_type, "data": encoded}})
    return result


def build_openai_chat(request: VisionRequest) -> dict[str, Any]:
    payload: dict[str, Any] = {"model": request.model, "messages": [{"role": "user", "content": _openai_content(request)}]}
    if request.max_tokens:
        payload["max_tokens"] = request.max_tokens
    if request.temperature is not None:
        payload["temperature"] = request.temperature
    return payload


def build_openai_responses(request: VisionRequest) -> dict[str, Any]:
    payload: dict[str, Any] = {"model": request.model, "input": [{"role": "user", "content": [{"type": "input_text", "text": request.prompt}, *({"type": "input_image", "image_url": url, "detail": "auto"} for url in request.image_urls)]}], "store": False}
    if request.max_tokens:
        payload["max_output_tokens"] = request.max_tokens
    if request.temperature is not None:
        payload["temperature"] = request.temperature
    return payload


def build_anthropic_messages(request: VisionRequest, system: str | None = None) -> tuple[dict[str, Any], dict[str, str]]:
    payload: dict[str, Any] = {"model": request.model, "max_tokens": request.max_tokens or 2048, "messages": [{"role": "user", "content": _anthropic_content(request)}]}
    if system:
        payload["system"] = system
    if request.temperature is not None:
        payload["temperature"] = request.temperature
    return payload, {"anthropic-version": "2023-06-01", "content-type": "application/json"}


def extract_text(protocol: str, response: dict[str, Any]) -> str:
    """Normalize common successful response shapes into one reviewable string."""
    if protocol == "openai-chat":
        value = response.get("choices", [{}])[0].get("message", {}).get("content", "")
        return value if isinstance(value, str) else "".join(p.get("text", "") for p in value if isinstance(p, dict))
    if protocol == "openai-responses":
        if isinstance(response.get("output_text"), str):
            return response["output_text"]
        return "\n".join(p.get("text", "") for item in response.get("output", []) for p in item.get("content", []) if isinstance(p, dict))
    if protocol == "anthropic-messages":
        return "\n".join(p.get("text", "") for p in response.get("content", []) if p.get("type") == "text")
    raise ValueError(f"unknown vision protocol: {protocol}")


def send_vision(protocol, request, base_url, api_key, timeout):
    """One non-streaming image request, no tools, no credential-bearing redirects."""
    validate_api_key(api_key)
    base = normalize_base_url(base_url)
    parsed = urllib.parse.urlsplit(base)
    if not parsed.path.strip('/'):
        base += '/v1'
    if protocol == 'anthropic-messages':
        data, headers = build_anthropic_messages(request)
        headers['x-api-key'] = api_key
        url = base + '/messages'
    elif protocol == 'openai-responses':
        data = build_openai_responses(request)
        headers = {'Authorization': 'Bearer ' + api_key, 'Content-Type': 'application/json'}
        url = base + '/responses'
    else:
        raise ValueError('Unknown vision protocol')
    headers['User-Agent'] = 'PoE2-Foundry/1.0'
    req = urllib.request.Request(url, data=json.dumps(data).encode('utf8'), headers=headers)
    try:
        with credential_urlopen(req, timeout=timeout) as response:
            return redact_data(json.loads(response.read(2 * 1024 * 1024)), api_key)
    except urllib.error.HTTPError as exc:
        detail = redact_text(exc.read(4096).decode('utf-8', errors='replace'), api_key)
        raise urllib.error.HTTPError(url, exc.code, exc.msg, exc.hdrs, io.BytesIO(detail.encode())) from exc
