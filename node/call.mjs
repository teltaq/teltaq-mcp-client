// Call a Teltaq agent published as an MCP server from Node.
//
//   cd node && npm install
//   TELTAQ_MCP_URL=https://api.teltaq.com/mcp/mcp_XXXX TELTAQ_MCP_TOKEN=tq_mcp_XXXX node call.mjs "Hello"
import { Client } from "@modelcontextprotocol/sdk/client/index.js"
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js"

const url = process.env.TELTAQ_MCP_URL
const token = process.env.TELTAQ_MCP_TOKEN
if (!url) {
  console.error("Set TELTAQ_MCP_URL (and TELTAQ_MCP_TOKEN when the endpoint needs one).")
  process.exit(2)
}

const transport = new StreamableHTTPClientTransport(new URL(url), {
  requestInit: { headers: token ? { Authorization: `Bearer ${token}` } : {} },
})
const client = new Client({ name: "teltaq-mcp-client-node", version: "1.0.0" })
await client.connect(transport)

try {
  const { tools } = await client.listTools()
  console.log(`Connected. ${tools.length} tool(s): ${tools.map((t) => t.name).join(", ")}`)
  const tool = process.env.TELTAQ_MCP_TOOL ?? tools[0]?.name
  if (!tool) process.exit(0)

  // A Teltaq tool is stateless: send earlier turns in `history` to continue a conversation.
  const input = process.argv[2] ?? "Hello!"
  const result = await client.callTool({ name: tool, arguments: { input, history: [] } })
  for (const block of result.content) console.log(block.type === "text" ? block.text : `[${block.type}]`)
  if (result.structuredContent) console.log(JSON.stringify(result.structuredContent, null, 2))
  process.exitCode = result.isError ? 1 : 0
} finally {
  await client.close()
}
