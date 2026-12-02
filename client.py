"""Call a Teltaq agent, workflow or suite published as an MCP server, from your own code.

    python client.py [URL] [--token TOKEN]                    list the tools
    python client.py [URL] --call TOOL --input "Hello"         call one tool once
    python client.py [URL] --chat                              a conversation, history kept here
    python client.py [URL] --call TOOL --args '{"text": "hi"}' any other MCP server

URL and token default to TELTAQ_MCP_URL and TELTAQ_MCP_TOKEN. A Teltaq tool takes
{"input": ..., "history": [...]}: calls are stateless, so the client sends earlier turns.
Exits non-zero when connecting, listing or the call fails, so it also works as a check.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from typing import Any, Callable, Dict, List, Optional

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client


def load_dotenv(path: str = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")) -> None:
    """Read KEY=value lines from .env next to this file; variables already set win."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                value = value.strip().strip('"').strip("'")
                if value:
                    os.environ.setdefault(key.strip(), value)


def headers(token: Optional[str], extra: List[str]) -> Dict[str, str]:
    result: Dict[str, str] = {}
    if token:
        result["Authorization"] = f"Bearer {token}"
    for raw in extra:
        name, sep, value = raw.partition(":")
        if not sep:
            raise SystemExit(f"--header must look like 'Name: value', got {raw!r}")
        result[name.strip()] = value.strip()
    return result


def text_of(result: Any) -> str:
    return "\n".join(getattr(block, "text", f"[{block.type} content]") for block in result.content)


async def list_tools(client: Client) -> List[Any]:
    tools = (await client.list_tools()).tools
    print(f"Connected. {len(tools)} tool(s):")
    for tool in tools:
        print(f"  - {tool.name}: {(tool.description or '').strip()[:100]}")
    return tools


async def call_once(client: Client, tool: str, arguments: Dict[str, Any]) -> int:
    result = await client.call_tool(tool, arguments)
    print(text_of(result))
    if result.structured_content:
        print(json.dumps(result.structured_content, indent=2))
    return 1 if result.is_error else 0


async def chat(client: Client, tool: str, ask: Optional[Callable[[str], str]] = None) -> int:
    """A conversation with a Teltaq tool: each call carries the earlier turns in ``history``."""
    ask = ask or input
    history: List[Dict[str, str]] = []
    print(f"Chatting with {tool}. An empty line ends the chat.")
    while True:
        try:
            message = ask("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not message:
            return 0
        result = await client.call_tool(tool, {"input": message, "history": history})
        answer = text_of(result)
        print(f"{tool}> {answer}")
        if result.is_error:
            return 1
        history += [{"role": "user", "content": message}, {"role": "assistant", "content": answer}]


async def run(args: argparse.Namespace, client: Client) -> int:
    async with client:
        tools = await list_tools(client)
        tool = args.call or (tools[0].name if args.chat and len(tools) == 1 else None)
        if args.chat:
            if not tool:
                print("Name the tool to chat with: --call TOOL", file=sys.stderr)
                return 2
            return await chat(client, tool)
        if not tool:
            return 0
        arguments = json.loads(args.args) if args.args else {"input": args.input or "Hello!"}
        return await call_once(client, tool, arguments)


def leaf(exc: BaseException) -> BaseException:
    """The first real error inside the SDK's task-group nesting."""
    while getattr(exc, "exceptions", None):  # an ExceptionGroup (built in from Python 3.11)
        exc = exc.exceptions[0]  # type: ignore[attr-defined]
    return exc


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("url", nargs="?", default=os.environ.get("TELTAQ_MCP_URL"),
                        help="Streamable HTTP endpoint, e.g. https://api.teltaq.com/mcp/mcp_XXXX (or TELTAQ_MCP_URL)")
    parser.add_argument("--token", default=os.environ.get("TELTAQ_MCP_TOKEN"), help="tq_mcp_... token (or TELTAQ_MCP_TOKEN)")
    parser.add_argument("--header", action="append", default=[], help="Extra header 'Name: value' (repeatable)")
    parser.add_argument("--call", metavar="TOOL", help="The tool to call")
    parser.add_argument("--input", help="The tool's 'input' (Teltaq endpoints)")
    parser.add_argument("--args", help="Tool arguments as JSON, for other servers (overrides --input)")
    parser.add_argument("--chat", action="store_true", help="Hold a conversation with a Teltaq tool")
    args = parser.parse_args()
    if not args.url:
        parser.error("give the endpoint URL or set TELTAQ_MCP_URL")

    async def go() -> int:
        http = httpx2.AsyncClient(headers=headers(args.token, args.header), timeout=httpx2.Timeout(30, read=300))
        async with http:
            return await run(args, Client(streamable_http_client(args.url, http_client=http)))

    try:
        sys.exit(asyncio.run(go()))
    except Exception as exc:  # noqa: BLE001 - a command-line check reports, it doesn't trace
        error = leaf(exc)
        sys.exit(f"Failed: {type(error).__name__}: {error}")


if __name__ == "__main__":
    main()
