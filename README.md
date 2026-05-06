# zefix-mcp

A [Model Context Protocol (MCP)](https://modelcontextprotocol.io) server for the Swiss commercial register ([Zefix](https://www.zefix.admin.ch)). Search Swiss companies, retrieve UID details, and query official gazette publications — directly from Claude or any MCP-compatible AI client.

**No API key required.** Uses the public [Zefix REST API](https://www.zefix.admin.ch/ZefixPublicREST/swagger-ui/index.html) from the Swiss federal government.

---

## What is Zefix?

Zefix (Zentraler Firmenindex) is Switzerland's central company index, maintained by the Federal Office of Justice. It contains all companies registered in any Swiss cantonal commercial register, including AG, GmbH, foundations, associations, and more.

## Available Tools

| Tool | Description |
|------|-------------|
| `search_companies` | Search by name, canton, legal form, location, or status |
| `get_company_details` | Full details by UID (e.g. `CHE-101.242.144`) or EHRA ID |
| `get_reference_data` | List all legal forms, cantonal registries, or communes |
| `search_sogc_publications` | Search Swiss Official Gazette (SHAB) by date or publication ID |
| `search_by_legal_form` | Find all companies of a specific legal form in a canton |

## Installation

### Requirements
- Python 3.10+
- `uv` (recommended) or `pip`

### With uv (recommended)

```bash
git clone https://github.com/julirai90-glitch/zefix-mcp.git
cd zefix-mcp
uv venv && uv pip install -r requirements.txt
```

### With pip

```bash
git clone https://github.com/julirai90-glitch/zefix-mcp.git
cd zefix-mcp
pip install -r requirements.txt
```

## Configuration

### Claude Desktop

Add to `claude_desktop_config.json`:

**macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`  
**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "zefix": {
      "command": "python",
      "args": ["/path/to/zefix-mcp/server.py"]
    }
  }
}
```

With `uv`:
```json
{
  "mcpServers": {
    "zefix": {
      "command": "uv",
      "args": ["run", "--with", "mcp", "--with", "httpx", "python", "/path/to/zefix-mcp/server.py"]
    }
  }
}
```

### Claude Code (CLI)

```bash
claude mcp add zefix python /path/to/zefix-mcp/server.py
```

### Optional: Zefix Credentials

The public API works without authentication for most queries. If you have a Zefix account (e.g. for higher rate limits), you can provide credentials:

```json
{
  "mcpServers": {
    "zefix": {
      "command": "python",
      "args": ["/path/to/zefix-mcp/server.py"],
      "env": {
        "ZEFIX_USERNAME": "your-username",
        "ZEFIX_PASSWORD": "your-password"
      }
    }
  }
}
```

## Example Queries

Once connected, you can ask Claude things like:

- *"Suche alle aktiven Stiftungen im Kanton Graubünden"*
- *"Zeig mir die Details zur Somedia AG mit UID CHE-101.242.144"*
- *"Welche Unternehmen wurden heute im SHAB eingetragen?"*
- *"Liste alle GmbHs in Chur"*
- *"Search for all active foundations in canton Zurich"*

## API Reference

This server wraps the official [Zefix Public REST API](https://www.zefix.admin.ch/ZefixPublicREST/swagger-ui/index.html). The API is provided by the [Swiss Federal Office of Justice](https://www.bj.admin.ch) and is free to use.

## License

MIT
