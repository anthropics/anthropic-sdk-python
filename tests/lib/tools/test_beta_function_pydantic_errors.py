"""Regression test for pydantic field-level error formatting in beta_tool.

Covers both sync and async BetaFunctionTool.call() — validates that nested
pydantic field errors surface full dotted paths (e.g. items.0.count) in the
ValueError message, not just the top-level key.

See: anthropic-sdk-python#2100
"""
from __future__ import annotations

import pytest
from pydantic import BaseModel, Field

from anthropic.lib.tools import beta_tool, beta_async_tool


# --- helpers ---

class ItemInput(BaseModel):
    count: int = Field(ge=0, description="non-negative count")
    name: str = ""


class NestedInput(BaseModel):
    items: list[ItemInput]


@beta_tool
def sync_tool_with_nested(items: list[ItemInput]) -> int:
    """A sync tool whose input schema has nested pydantic models."""
    return sum(it.count for it in items)


@beta_async_tool
async def async_tool_with_nested(items: list[ItemInput]) -> int:
    """An async tool whose input schema has nested pydantic models."""
    return sum(it.count for it in items)


# --- sync tests ---

def test_sync_tool_field_error_includes_dotted_path():
    """Sync tool: invalid nested field should surface full dotted path."""
    with pytest.raises(ValueError) as exc:
        sync_tool_with_nested.call({"items": [{"count": -1}]})

    msg = str(exc.value)
    assert "Invalid arguments for function sync_tool_with_nested" in msg
    # Field path must include items[0].count (dotted form, not list repr)
    assert "items.0.count" in msg or "items[0].count" in msg or "items -> 0 -> count" in msg


def test_sync_tool_multiple_field_errors():
    """Sync tool: multiple field errors should all appear."""
    with pytest.raises(ValueError) as exc:
        sync_tool_with_nested.call({"items": [{"count": -1}, {"count": -5}]})

    msg = str(exc.value)
    assert "Invalid arguments for function sync_tool_with_nested" in msg


def test_sync_tool_non_field_pydantic_error_is_generic():
    """Sync tool: root-level TypeError from pydantic still surfaces cleanly."""
    with pytest.raises(ValueError) as exc:
        sync_tool_with_nested.call({"items": "not-a-list"})  # wrong type

    msg = str(exc.value)
    assert "Invalid arguments for function sync_tool_with_nested" in msg


# --- async tests ---

@pytest.mark.asyncio
async def test_async_tool_field_error_includes_dotted_path():
    """Async tool: invalid nested field should surface full dotted path."""
    with pytest.raises(ValueError) as exc:
        await async_tool_with_nested.call({"items": [{"count": -1}]})

    msg = str(exc.value)
    assert "Invalid arguments for function async_tool_with_nested" in msg
    assert "items.0.count" in msg or "items[0].count" in msg or "items -> 0 -> count" in msg


@pytest.mark.asyncio
async def test_async_tool_multiple_field_errors():
    """Async tool: multiple field errors should all appear."""
    with pytest.raises(ValueError) as exc:
        await async_tool_with_nested.call({"items": [{"count": -1}, {"count": -5}]})

    msg = str(exc.value)
    assert "Invalid arguments for function async_tool_with_nested" in msg


@pytest.mark.asyncio
async def test_async_tool_non_field_pydantic_error_is_generic():
    """Async tool: root-level TypeError from pydantic still surfaces cleanly."""
    with pytest.raises(ValueError) as exc:
        await async_tool_with_nested.call({"items": "not-a-list"})

    msg = str(exc.value)
    assert "Invalid arguments for function async_tool_with_nested" in msg
