# MCP (Model Context Protocol)

## What Is MCP?

**MCP (Model Context Protocol)** is an open protocol that lets AI coding agents (Claude Code, Cursor, Codex, Windsurf, Trae) connect to external tools and live data sources in a standardized way. While [Skill](./skill) teaches the agent **how to write convention-compliant code**, MCP gives the agent **hands and eyes** — inspecting live database schemas, reading OpenAPI specs, and verifying UI flows end-to-end.

```text
+---------------------------+        +---------------------+        +------------------------------------+
| FastBrace Backend         |  HTTP  | MCP Server          |  MCP   | AI Coding Agent                    |
| /openapi.json, DB, UI     | -----> | OpenAPI / DB / E2E  | -----> | Claude Code / Cursor / Codex / IDE |
+---------------------------+        +---------------------+        +------------------------------------+
```

### Recommended MCP Servers for FastBrace

| Use Case                                                    | Recommended MCP Server                                        |
| :---------------------------------------------------------- | :------------------------------------------------------------ |
| Let frontend/backend agents read live API contracts         | **OpenAPI MCP Server** (`http://localhost:8000/openapi.json`) |
| Inspect generated tables, indexes, and seed records         | **MySQL / PostgreSQL MCP Server**                             |
| Verify admin dashboard login & RBAC flows in a real browser | **Playwright MCP / Chrome DevTools MCP**                      |

## Option 1: Feed FastBrace's Native `/openapi.json` (Recommended)

FastBrace automatically generates a complete OpenAPI 3 schema via FastAPI. Point an OpenAPI-compatible MCP server directly at your running local API:

```json
{
  "mcpServers": {
    "fastbrace-openapi": {
      "command": "npx",
      "args": [
        "-y",
        "apifox-mcp-server@latest",
        "--openapi-url=http://localhost:8000/openapi.json"
      ]
    }
  }
}
```

> Start the FastBrace backend first (`uv run python main.py server api`) so `http://localhost:8000/openapi.json` is reachable.

## Option 2: Connect via a Hosted API Platform (Apifox)

If your team maintains API documentation in [Apifox](https://docs.apifox.com/apifox-mcp-server), configure the MCP server with your project ID and personal access token:

```json
{
  "mcpServers": {
    "apifox": {
      "command": "npx",
      "args": [
        "-y",
        "apifox-mcp-server@latest",
        "--project-id=<YOUR_PROJECT_ID>"
      ],
      "env": {
        "APIFOX_ACCESS_TOKEN": "<YOUR_ACCESS_TOKEN>"
      }
    }
  }
}
```

## Discovering More MCP Servers

- Official MCP documentation & ecosystem: [modelcontextprotocol.io](https://modelcontextprotocol.io)
- Official reference servers: [github.com/modelcontextprotocol/servers](https://github.com/modelcontextprotocol/servers)
- Community hub (China): [modelscope.cn/mcp](https://modelscope.cn/mcp)

## Skill vs MCP

| Dimension    | Skill                                                   | MCP                                                 |
| :----------- | :------------------------------------------------------ | :-------------------------------------------------- |
| **Provides** | Project conventions, DDD layering rules, workflows      | External tool & data access (OpenAPI, DB, browser)  |
| **Format**   | Markdown documents versioned in `skills/`               | Standalone tool server speaking JSON-RPC / MCP      |
| **Solves**   | Keeps AI-generated code **consistent and maintainable** | Lets the AI inspect real schemas and verify results |

## Next Steps

- Learn how FastBrace constrains AI code generation: [Skill Guide](./skill)
