# Call Teltaq agents over MCP

[![CI](https://github.com/teltaq/teltaq-mcp-client/actions/workflows/ci.yml/badge.svg)](https://github.com/teltaq/teltaq-mcp-client/actions/workflows/ci.yml)

In [Teltaq](https://teltaq.com) you can **publish an agent, workflow or suite as an MCP
server**. It then becomes a tool that any MCP client can call: Claude Desktop, Claude Code,
Cursor, VS Code, your own Python or Node code, or another Teltaq workspace. This repository
shows each of those, and includes a small command-line client.

```text
$ python client.py --chat
Connected. 1 tool(s):
  - support_bot: Answers questions about orders, refunds and shipping.
Chatting with support_bot. An empty line ends the chat.
you> What's your refund policy?
support_bot> Refunds are issued within 5 working days of the return arriving...
you> And for digital goods?
support_bot> Digital goods can be refunded within 14 days if they haven't been downloaded...
```

## What you need

- A Teltaq account on the **Pro** or **Team** plan (MCP publishing).
- A published endpoint. In Teltaq open an agent, workflow or suite, choose **Publish as MCP
  server**, and copy the **endpoint URL** (`https://api.teltaq.com/mcp/mcp_...`) and a **token**
  (`tq_mcp_...`, shown once). **Settings → Published MCP Servers** lists them all.
- Python 3.10 or later and [uv](https://docs.astral.sh/uv/) for `client.py`; Node 20 or later for
  `node/call.mjs`.

## The command-line client

```bash
git clone https://github.com/teltaq/teltaq-mcp-client
cd teltaq-mcp-client
uv sync
cp .env.example .env              # then fill in TELTAQ_MCP_URL and TELTAQ_MCP_TOKEN

uv run python client.py                                   # list the tools
uv run python client.py --call support_bot --input "Hi"   # call one once
uv run python client.py --chat                            # hold a conversation
```

Pass the URL and `--token` on the command line instead of `.env` if you prefer. The exit code is
non-zero when connecting, listing or the call fails, so the client can also check an endpoint
after a change. It works with any Streamable HTTP MCP server: use `--args '{"text": "hi"}'` and
`--header "Name: value"` for servers that aren't Teltaq.

## How a Teltaq endpoint behaves

- **One tool per endpoint**, named after what you published. Its input is
  `{"input": "...", "history": [{"role": "user" | "assistant", "content": "..."}]}`.
- **Stateless.** Nothing is kept between calls, and nothing is written to Teltaq chats or memory.
  To continue a conversation, send the earlier turns in `history`, as `--chat` does.
- **The answer** comes back as text. `structuredContent` carries `run_id`, `status`, `usage` and
  any `rag_sources` (document citations).
- **Runs as the publisher**, in the published item's workspace, with the endpoint's tool mode. It
  counts toward that workspace's usage.
- **Tokens** go in `Authorization: Bearer tq_mcp_...`. Rotate or revoke them in Teltaq; a rotated
  token keeps working for a short grace period.

## Use it from MCP apps

Copy-ready configs are in [`configs/`](configs). Replace `mcp_XXXX` and `tq_mcp_XXXX` with your own.

| App | File | Where it goes |
|---|---|---|
| Claude Desktop | [`claude_desktop_config.json`](configs/claude_desktop_config.json) | Settings → Developer → Edit config. Uses [`mcp-remote`](https://www.npmjs.com/package/mcp-remote) (needs Node) |
| Claude Code | [`claude-code.sh`](configs/claude-code.sh) | Run once |
| Cursor | [`cursor-mcp.json`](configs/cursor-mcp.json) | `.cursor/mcp.json` in a project, or `~/.cursor/mcp.json` |
| VS Code | [`vscode-mcp.json`](configs/vscode-mcp.json) | `.vscode/mcp.json`. Asks for the token once and stores it securely |

Then ask the app something your agent knows, for example *"Ask support_bot about the refund
policy"*.

## From your own code

**Python** (official MCP SDK): see [`client.py`](client.py). The core of it:

```python
http = httpx2.AsyncClient(headers={"Authorization": "Bearer tq_mcp_XXXX"})
async with http, Client(streamable_http_client("https://api.teltaq.com/mcp/mcp_XXXX", http_client=http)) as client:
    result = await client.call_tool("support_bot", {"input": "What's your refund policy?", "history": []})
    print(result.content[0].text)
```

**Node** (`@modelcontextprotocol/sdk`): see [`node/call.mjs`](node/call.mjs).

```bash
cd node && npm install
TELTAQ_MCP_URL=https://api.teltaq.com/mcp/mcp_XXXX TELTAQ_MCP_TOKEN=tq_mcp_XXXX node call.mjs "Hello"
```

Need more than one tool call, such as streaming, files or background runs? Use the
[Teltaq API](https://github.com/teltaq/teltaq-api-python) instead.

## Tests

```bash
uv run pytest       # against an in-memory stand-in for a Teltaq endpoint, no network
uv run ruff check .
```

## Learn more

- [Publishing agents as MCP servers](https://teltaq.com/docs/mcp#publish)
- Build a server Teltaq can call: [teltaq-mcp-http-server](https://github.com/teltaq/teltaq-mcp-http-server),
  [teltaq-mcp-stdio-server](https://github.com/teltaq/teltaq-mcp-stdio-server)
- More samples: [github.com/teltaq](https://github.com/teltaq)

## Licence

MIT. See [LICENSE](LICENSE).
