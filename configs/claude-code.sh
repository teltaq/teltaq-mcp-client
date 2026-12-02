#!/usr/bin/env sh
# Add a Teltaq endpoint to Claude Code. Replace the URL and token.
claude mcp add --transport http support_bot https://api.teltaq.com/mcp/mcp_XXXX \
  --header "Authorization: Bearer tq_mcp_XXXX"
