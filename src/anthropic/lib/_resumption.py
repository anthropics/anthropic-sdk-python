from __future__ import annotations

from typing import Any, cast
from collections.abc import Mapping, Iterable

from .._utils import is_dict
from ..types.beta import BetaMessage, BetaMessageParam, BetaContentBlockParam, BetaMessageContentParam
from .._exceptions import AnthropicError
from ..types.beta.message_create_params import Container


class ResumptionWithFallbackMiddlewareError(AnthropicError):
    def __init__(self) -> None:
        super().__init__(
            "`BetaRefusalFallbackMiddleware` does not support `resumption` or `BetaAutoResumeMiddleware`. Use one "
            "of the two, or send the `fallbacks` request param, where available, to let the API handle refusals."
        )


def enables_resumption(params: Mapping[str, object]) -> bool:
    resumption = params.get("resumption")
    return is_dict(resumption) and resumption.get("type") == "enabled"


def sends_token(params: Mapping[str, object]) -> bool:
    return bool(sent_token(params))


def sent_token(params: Mapping[str, object]) -> str | None:
    resumption = params.get("resumption")
    return cast("str | None", resumption.get("token")) if is_dict(resumption) else None


def resumption_token(message: BetaMessage) -> str | None:
    """The token that continues `message`, if it has one."""
    resumption = getattr(message.stop_details, "resumption", None)
    return resumption.token if resumption and getattr(resumption, "type", None) == "available" else None


def join_last_turn(messages: list[BetaMessageParam]) -> list[BetaMessageParam]:
    """Merge the trailing assistant messages into one, or drop them if they are empty."""
    earlier = list(messages)
    content: list[BetaContentBlockParam] = []
    while earlier and earlier[-1]["role"] == "assistant":
        content[:0] = to_blocks(earlier[-1]["content"])
        earlier.pop()
    return [*earlier, {"role": "assistant", "content": content}] if content else earlier


def to_blocks(content: BetaMessageContentParam) -> Iterable[BetaContentBlockParam]:
    if not isinstance(content, str):
        return content
    return [{"type": "text", "text": content}] if content else []


def container_id_of(container: Container | None) -> str | None:
    return container.get("id") if isinstance(container, dict) else container


def with_container_id(container: Container | None, container_id: str) -> Container:
    return {**container, "id": container_id} if isinstance(container, dict) else container_id


def to_incomplete_content(block: dict[str, Any], partial_json: str) -> list[dict[str, Any]]:
    item = {**block, "type": f"incomplete_{block['type']}"}
    match block["type"]:
        case "text":
            item["citations"] = item.get("citations") or None
        case "thinking":
            item.pop("signature", None)
        case "tool_use" | "server_tool_use" | "mcp_tool_use":
            item.pop("input", None)
            item["tool_use_id"] = item.pop("id")
            item["partial_json"] = partial_json
        case _:
            return []
    return [item]
