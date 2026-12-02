"""The client against an in-memory stand-in for a published Teltaq endpoint (no network)."""
from __future__ import annotations

import argparse
from typing import Optional

import pytest
from mcp import Client
from mcp.server.mcpserver import MCPServer

import client as cli

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


def fake_endpoint() -> MCPServer:
    """Same tool shape as a published Teltaq agent: input + history, stateless."""
    server = MCPServer("fake-teltaq-endpoint")

    @server.tool()
    async def support_bot(input: str, history: Optional[list[dict]] = None) -> str:
        """Answers support questions."""
        if input == "boom":
            raise ValueError("agent failed")
        return f"turns seen: {len(history or [])}; you said: {input}"

    return server


def args(**overrides) -> argparse.Namespace:
    base = dict(call=None, input=None, args=None, chat=False)
    return argparse.Namespace(**{**base, **overrides})


async def test_lists_tools(capsys):
    assert await cli.run(args(), Client(fake_endpoint())) == 0
    assert "support_bot: Answers support questions." in capsys.readouterr().out


async def test_call_once_sends_input(capsys):
    assert await cli.run(args(call="support_bot", input="Hi"), Client(fake_endpoint())) == 0
    assert "turns seen: 0; you said: Hi" in capsys.readouterr().out


async def test_tool_error_exits_non_zero():
    assert await cli.run(args(call="support_bot", input="boom"), Client(fake_endpoint())) == 1


async def test_chat_sends_history_on_every_turn(capsys, monkeypatch):
    replies = iter(["first", "second", ""])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(replies))
    # --chat without --call picks the only tool
    assert await cli.run(args(chat=True), Client(fake_endpoint())) == 0
    out = capsys.readouterr().out
    assert "turns seen: 0; you said: first" in out
    assert "turns seen: 2; you said: second" in out


def test_headers():
    assert cli.headers("tq_mcp_x", ["X-Trace: 1"]) == {"Authorization": "Bearer tq_mcp_x", "X-Trace": "1"}
    with pytest.raises(SystemExit):
        cli.headers(None, ["no-colon"])
