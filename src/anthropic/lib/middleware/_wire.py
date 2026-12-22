from __future__ import annotations

import json
from typing import Any, Dict, cast
from typing_extensions import Literal

import httpx2

from ..._utils import is_dict
from ..._request import APIRequest
from ..._streaming import ServerSentEvent
from ..._base_client import build_headers, merge_headers
from .._stainless_helpers import StainlessHelperHeaderValue, helper_header
from ...types.anthropic_beta_param import AnthropicBetaParam


def with_middleware_headers(
    request: APIRequest, *, betas: tuple[AnthropicBetaParam, ...], helper: StainlessHelperHeaderValue
) -> APIRequest:
    """A copy of `request` with `betas` appended to its `anthropic-beta` header
    (skipping values already present) and the middleware's helper-telemetry tag
    appended to `x-stainless-helper`. Single `request.copy()` for both.
    """
    current = build_headers(request.headers)[0].get("anthropic-beta", "")
    existing = {value.strip() for value in current.split(",")}
    additions = dict.fromkeys(str(beta) for beta in betas if str(beta) not in existing)
    beta_header = {"anthropic-beta": ",".join(filter(None, [current, *additions]))} if current or additions else {}
    return request.copy(headers=merge_headers(request.headers, beta_header, helper_header(helper)))


def safe_json(text: str) -> Any:
    try:
        return json.loads(text)
    except Exception:
        return None


def json_dumps(value: Any) -> str:
    return json.dumps(value, separators=(",", ":"))


def as_dict(value: object) -> dict[str, Any] | None:
    return cast("Dict[str, Any]", value) if is_dict(value) else None


def emit(event: str, payload: dict[str, Any]) -> bytes:
    return serialize_sse(event=event, data=json_dumps(payload)).encode("utf-8")


def passthrough_sse(sse: ServerSentEvent) -> bytes:
    """Forward a decoded event in its original wire bytes, preserving SSE fields
    beyond `event:`/`data:` (`id:`, `retry:`, comment lines). Falls back to
    re-serializing for events with no raw lines.
    """
    if sse.raw:
        return ("\n".join(sse.raw) + "\n\n").encode("utf-8")
    return serialize_sse(event=sse.event, data=sse.data).encode("utf-8")


def serialize_sse(*, event: str | None, data: str) -> str:
    """Serialize an event back to its SSE wire form (`event: ...\\ndata: ...\\n\\n`).

    Multi-line `data` is emitted as one `data:` line per line, matching the
    spec. The inverse of the decoder behind `Stream.raw_events`.
    """
    out = ""
    if event is not None:
        out += f"event: {event}\n"
    for line in data.split("\n"):
        out += f"data: {line}\n"
    return out + "\n"


def to_iteration_usage(
    type: Literal["message", "fallback_message"], model: str, usage: dict[str, Any] | None
) -> dict[str, Any]:
    u = usage or {}
    return {
        "type": type,
        "model": model,
        "input_tokens": u.get("input_tokens") or 0,
        "output_tokens": u.get("output_tokens") or 0,
        "cache_read_input_tokens": u.get("cache_read_input_tokens") or 0,
        "cache_creation_input_tokens": u.get("cache_creation_input_tokens") or 0,
        "cache_creation": u.get("cache_creation"),
    }


def backfill(primary: dict[str, Any] | None, fallback: dict[str, Any] | None) -> dict[str, Any]:
    """Fill `None` fields on `primary` from `fallback`."""
    fallback = fallback or {}
    out: dict[str, Any] = {**fallback, **(primary or {})}
    for key, value in out.items():
        if value is None and fallback.get(key) is not None:
            out[key] = fallback[key]
    return out


def spliced_http_response(
    original: httpx2.Response, stream: httpx2.SyncByteStream | httpx2.AsyncByteStream
) -> httpx2.Response:
    """A synthetic response standing in for `original`, with `stream` as its body.

    The spliced frames are emitted post-decode, so the original's
    content-encoding/length headers no longer describe the body.
    """
    headers = original.headers.copy()
    for header in ("content-encoding", "content-length"):
        if header in headers:
            del headers[header]
    return httpx2.Response(
        status_code=original.status_code,
        headers=headers,
        stream=stream,
        request=original.request,
    )
