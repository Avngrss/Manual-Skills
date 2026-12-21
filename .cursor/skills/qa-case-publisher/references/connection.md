# Qase MCP connection in Cursor

Official guide: https://docs.qase.io/en/articles/14984302-qase-mcp-server
Official source: https://github.com/qase-tms/qase-mcp-server

## Hosted MCP (paid or trial)

Use Cursor global `~/.cursor/mcp.json` or project `.cursor/mcp.json`. **Merge** the `qase` entry into an existing `mcpServers` object; do not replace other servers.

```json
{
  "mcpServers": {
    "qase": {
      "url": "https://mcp.qase.io/mcp"
    }
  }
}
```

For EU workspaces (`app-eu.qase.io`), use `https://mcp-eu.qase.io/mcp`. Restart/reload MCP in Cursor, complete browser OAuth, and verify by **read-only** listing projects. Hosted MCP requires a paid plan or trial on standard Qase cloud.

## Free plan or dedicated infrastructure

Use official self-run Qase MCP (Node.js 20+, API token). Consult https://github.com/qase-tms/qase-mcp-server/blob/main/docs/self-run.md for current setup. Do not commit tokens or paste them into chat. Prefer a secret environment variable. Verify with a read-only project list. If plan/region is unknown, do not guess connection status.

The user must configure Cursor locally and authorize the account; a packaged Skill does not itself establish a connection.
