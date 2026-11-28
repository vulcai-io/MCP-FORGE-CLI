# mcp-forge CLI

[![PyPI](https://img.shields.io/pypi/v/vulcai-mcp-forge-cli)](https://pypi.org/project/vulcai-mcp-forge-cli/)
[![Python](https://img.shields.io/pypi/pyversions/vulcai-mcp-forge-cli)](https://pypi.org/project/vulcai-mcp-forge-cli/)

**Generate MCP servers from your APIs, codebases and command-line tools, without having to learn the protocol first.**

Building an MCP server by hand means learning one more protocol, structuring tool schemas and handling transport and authentication. mcp-forge does that work for you: point it at a source, get a ready-to-run `server.py`, then score it with the built-in evaluator to see what still needs your attention.

> This repository hosts the documentation and changelog. Install the package from [PyPI](https://pypi.org/project/vulcai-mcp-forge-cli/).

<!-- Demo GIF: add it here as ![mcp-forge demo](docs/demo.gif) -->

## Quick start

```bash
pip install vulcai-mcp-forge-cli
mcp-forge set-license mfg_live_...      # free during the public beta, see "Access" below
mcp-forge run https://petstore3.swagger.io/api/v3/openapi.json
```

The generated server is written to `../mcp-forge-output/<server_name>/` by default.

**Requirements:** Python 3.11.5+, [Node.js 18+](https://nodejs.org) and [uv](https://docs.astral.sh/uv/) (used to run generated servers).

## Supported sources

| Source | Auto-detected when | Example |
|---|---|---|
| OpenAPI / Swagger | URL or file ending in `.json`, `.yaml`, `.yml` | `mcp-forge run https://api.example.com/openapi.json` |
| GraphQL | URL contains `graphql` | `mcp-forge run https://api.example.com/graphql` |
| Codebase | Local directory | `mcp-forge run ./my-project` |
| CLI application | Command name | `mcp-forge run git` |
| API documentation page | Swagger UI or Redoc page: the tools of the spec it shows | `mcp-forge run https://petstore3.swagger.io` |
| Website | `http(s)` URL without a spec extension: forms, links and script calls of that page (up to 30 tools) | `mcp-forge run https://docs.example.com` |

**23 languages for codebase analysis**, including legacy ones: Python, JavaScript, TypeScript, Go, Rust, Java, C/C++, C#, PHP, Ruby, Kotlin, Swift, Scala, Dart, Elixir, R, **Fortran**, Bash, PowerShell, Groovy, Julia, Lua and **COBOL**.

> **Codebases need CLI 0.4.0 or later.** Older versions are refused with HTTP 426 and a message asking you to upgrade (`pip install -U vulcai-mcp-forge-cli`). No quota is consumed. The other sources work with any version.

## Automatic quality evaluation

A generated server is never perfect for every configuration, so mcp-forge evaluates its own output. Each server is scored from 0 to 10 on six criteria.

The evaluation runs after generation. `mcp-forge run` receives the server first, waits for the evaluation with a progress display, then writes the final version and prints the score. When the evaluation leads to a refinement, the final version is the refined server.

Don't want to wait? Stop at the provisional version and fetch the final one later:

```bash
mcp-forge run https://petstore3.swagger.io/api/v3/openapi.json --no-wait   # prints a generation id
mcp-forge status <generation_id> --output ../mcp-forge-output/petstore     # waits, then writes the final version
mcp-forge status <generation_id> --no-wait                                 # current state only
```

| Criterion | What is checked |
|---|---|
| Code structure | Readability, organisation, FastMCP idioms |
| Endpoint coverage | All tools present and correctly mapped |
| Auth & security | Environment variables, headers, no hardcoded secrets |
| Description quality | Docstrings, tool names, argument documentation |
| Spec fidelity | Types, body vs query parameters, path parameters |
| Robustness | Timeout handling, error handling, default values |

Besides the model's judgement, the evaluator runs mechanical checks (compilation, undefined names, isolated import, verification of each reported bug) and tests the server's HTTP layer. Run it on any server and save the report:

```bash
mcp-forge evaluate output/my_server/server.py --save report.json
```

Text from the source that looks like an instruction to the client's LLM (`<IMPORTANT>` tags, HTML comments, "ignore previous instructions"…) is kept word for word in the generated server, but quoted as untrusted data. This lowers the risk without removing it; the evaluator counts it as minor. For your own spec, `--no-mark-source-descriptions` leaves it as is, and the finding then stays major, as it does for a server evaluated on its own.

<!-- Screenshot: add a real evaluator report here as ![evaluator report](docs/evaluator-report.png) -->

You can also check that a server starts and speaks MCP correctly with `mcp-forge smoke-test` (no startup needed) and `mcp-forge functional-test` (starts the server and runs a real handshake).

## Use the generated server

Every generated server exposes OAuth 2.0 (Authorization Code + PKCE), rate limiting, multi-tenant token isolation and the Streamable HTTP transport on `/mcp`. It works with Claude Desktop, Claude Code, Cursor, VS Code, Windsurf and any MCP client. For example, in Claude Desktop, with the absolute path of your server directory:

```json
{
  "mcpServers": {
    "my_api": {
      "command": "uv",
      "args": ["--directory", "/absolute/path/to/mcp-forge-output/my_api", "run", "--no-project", "--with-requirements", "requirements.txt", "--with", "mcp[cli]", "mcp", "run", "server.py"]
    }
  }
}
```

`uv` installs the versions pinned in the server's `requirements.txt`, and `mcp run` serves it over stdio.

Configuration for the other clients is in the [full CLI documentation on PyPI](https://pypi.org/project/vulcai-mcp-forge-cli/).

## What leaves your machine

Source analysis runs locally. To enrich and generate the server, the CLI sends the Vulcai API a sanitized description of what it discovered: operation names, parameters, descriptions and, for codebases, the language plus relative file and function names. Request headers, credentials and absolute paths are excluded from that payload. See the [Trust & Security page](https://mcp-forge.vulcai.io/trust) for data retention, model access and subprocessors.

## Limitations

- Generated servers usually need some adjustments for your own configuration. The evaluator report tells you where to look.
- Website discovery reads one page, the URL given, and does not follow links further. When the site has an OpenAPI spec or a GraphQL schema, generate from that instead, for one tool per operation.
- JavaScript-heavy sites and single-page apps need the web extra: `pip install "vulcai-mcp-forge-cli[web]"` then `playwright install chromium`.
- GraphQL generation needs introspection to be enabled on the endpoint.
- CLI applications: commands and options that run another program are left out of the generated server (a list of names, not a complete one), and the program's own configuration and hooks still apply. Expose only the subcommands you need with `--include-commands status,log,diff`, and run a CLI server in a container or a throwaway folder.
- If a generation returns 0 tools, see the [troubleshooting guide](https://mcp-forge.vulcai.io/docs/troubleshooting/no-tools).
- COBOL: only *modern, isolated* subprograms are executed — a `PROGRAM-ID` with an explicit `PROCEDURE DIVISION USING <inputs...> <output>.` clause. Legacy monolithic COBOL (a single `PROCEDURE DIVISION` of paragraphs sharing global `WORKING-STORAGE` state) is detected but returns an explicit error per tool rather than a guessed result, since isolating one paragraph's inputs/outputs from shared mutable state can't be done reliably without risking a silently wrong answer.

## Access

mcp-forge is in **free public beta**. Create an account at [mcp-forge.vulcai.io/register](https://mcp-forge.vulcai.io/register) to get your license key, then register it once with `mcp-forge set-license`.

## Using mcp-forge from an AI agent

Agents such as Claude or Cursor can also generate servers directly, by passing only a URL, through the public MCP server. See [MCP-FORGE-MCP-SERVEUR](https://github.com/vulcai-io/MCP-FORGE-MCP-SERVEUR). For local codebases and non-public sources, use this CLI.

## Links

- [Full CLI documentation and options (PyPI)](https://pypi.org/project/vulcai-mcp-forge-cli/)
- [Homepage](https://mcp-forge.vulcai.io)
- [Changelog](CHANGELOG.md)
- [Contributing to the parsers](CONTRIBUTING.md)
- [Trust & Security](https://mcp-forge.vulcai.io/trust)
- [OWASP MCP Top 10 and mcp-forge](OWASP_MCP_TOP10.md)
- [Troubleshooting](https://mcp-forge.vulcai.io/docs/troubleshooting/no-tools)
- [MCP server repository](https://github.com/vulcai-io/MCP-FORGE-MCP-SERVEUR)

This repo mirrors the public parts of the PyPI package (CLI, parsing,
discovery) under `src/`. The generation and LLM enrichment engines are
closed-source and run via Vulcai's API.

## License

This repository contains documentation only. The CLI package is published on PyPI under the MIT license, as stated in its package metadata.