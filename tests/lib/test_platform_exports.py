from __future__ import annotations

import importlib

import pytest

import anthropic


@pytest.mark.parametrize(
    ("module", "client"),
    [
        ("aws", "AnthropicAWS"),
        ("bedrock", "AnthropicBedrock"),
        ("bedrock", "AnthropicBedrockMantle"),
        ("foundry", "AnthropicFoundry"),
        ("google_cloud", "AnthropicGoogleCloud"),
        ("vertex", "AnthropicVertex"),
    ],
)
def test_platform_clients_are_exported_from_lib(module: str, client: str) -> None:
    lib_module = importlib.import_module(f"anthropic.lib.{module}")

    for name in (client, f"Async{client}"):
        assert getattr(lib_module, name) is getattr(anthropic, name)


def test_lib_has_the_beta_messages_that_tracing_packages_patch() -> None:
    bedrock = importlib.import_module("anthropic.lib.bedrock._beta_messages")
    assert type(anthropic.AnthropicBedrock(aws_region="us-east-1").beta.messages) is bedrock.Messages
    assert type(anthropic.AsyncAnthropicBedrock(aws_region="us-east-1").beta.messages) is bedrock.AsyncMessages

    vertex = importlib.import_module("anthropic.lib.vertex._beta_messages")
    assert type(anthropic.AnthropicVertex(region="us-east5").beta.messages) is vertex.Messages
    assert type(anthropic.AsyncAnthropicVertex(region="us-east5").beta.messages) is vertex.AsyncMessages
