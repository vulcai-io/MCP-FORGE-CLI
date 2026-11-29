# mcp-forge CLI

[![PyPI](https://img.shields.io/pypi/v/vulcai-mcp-forge-cli)](https://pypi.org/project/vulcai-mcp-forge-cli/)
[![Python](https://img.shields.io/pypi/pyversions/vulcai-mcp-forge-cli)](https://pypi.org/project/vulcai-mcp-forge-cli/)

**mcp-forge turns an OpenAPI spec, a GraphQL endpoint, a codebase (23 languages, COBOL and Fortran included), a command-line tool or a web page into a ready-to-run MCP server. Every server is scored by a built-in evaluator, so you see what still needs work before you connect it to an agent.**

Building an MCP server by hand means learning one more protocol, structuring tool schemas and handling transport and authentication. mcp-forge does that work for you: point it at a source, get a `server.py`, and read the evaluator's report.

![The mcp-forge sandbox with the Petstore spec: a preview of the server, 19 tools, without an account](docs/sandbox-petstore.png)

## Try it in 1 minute

The account and the CLI are free during the public beta.

**In your browser, no account:** open the [sandbox](https://mcp-forge.vulcai.io/sandbox), click the Petstore example, then "Preview the server". You get the MCP tools the server would expose, the start of its `server.py` and the mechanical checks of the evaluator. No AI is used; 20 previews a day.

**With the CLI:** [create a free account](https://mcp-forge.vulcai.io/register) to get your license key, then:

```bash
pip install vulcai-mcp-forge-cli
mcp-forge set-license mfg_live_...
mcp-forge run https://petstore3.swagger.io/api/v3/openapi.json
```

The server is written to `../mcp-forge-output/<server_name>/`, with its `README.md`, `USAGE.md` and the evaluator's report (`eval_report.json`).

**Requirements:** Python 3.11.5+ and [uv](https://docs.astral.sh/uv/) (used to run generated servers). [Node.js](https://nodejs.org) is optional: only for `mcp-forge test` (MCP Inspector) and generated TypeScript servers.

## What makes it different

- **Sources beyond OpenAPI:** GraphQL, command-line tools (`mcp-forge run git`), web pages, and codebases in 23 languages, legacy ones included (COBOL, Fortran).
- **Every server is evaluated** (while the daily beta budget lasts, see [Limitations](#limitations)): six criteria scored from 0 to 10, plus mechanical checks (compilation, undefined names, isolated import, the server's HTTP layer) and a verification of each reported bug. The evaluator is also measured against a benchmark of servers with planted bugs.
- **Safer defaults in the generated code:** over HTTP, a token (`MCP_SERVER_TOKEN`) or OAuth 2.0 with PKCE; `MCP_READ_ONLY=1` to expose only read-only tools; for OpenAPI and GraphQL, sensitive response fields masked; for OpenAPI, GraphQL and websites, text from the source that looks like an instruction quoted as untrusted data.
- **Standard MCP servers:** the generated servers work with any MCP client (Claude, ChatGPT, Cursor…) and do not depend on a model provider.
- **Tool names come from your source,** never from an LLM, so they stay stable from one generation to the next.
- **Open parsers:** the discovery code and its tests are public in this repository, and contributions are welcome ([CONTRIBUTING.md](CONTRIBUTING.md)).

## Examples

28 servers generated with mcp-forge, one run each, regenerated on 2026-11-29 and scored by the evaluator from 8.3 to 9.5 out of 10: one per source type and one per codebase language in [`simples_examples/`](simples_examples/), and a real mainframe codebase ([AWS CardDemo](https://github.com/aws-samples/aws-mainframe-modernization-carddemo), COBOL) in [`examples/`](examples/). Each folder has the server, its `USAGE.md` and its `eval_report.json`.

## Supported sources

| Source | Auto-detected when | Example |
|---|---|---|
| OpenAPI / Swagger | URL or file ending in `.json`, `.yaml`, `.yml` | `mcp-forge run https://api.example.com/openapi.json` |
| GraphQL | URL contains `graphql` | `mcp-forge run https://api.example.com/graphql` |
| Codebase | Local directory | `mcp-forge run ./my-project` |
| CLI application | Command name | `mcp-forge run git` |
| API documentation page | Swagger UI or Redoc page: the tools of the spec it shows | `mcp-forge run https://petstore3.swagger.io` |
| Website | `http(s)` URL without a spec extension: forms, links and script calls of that page (up to 30 tools) | `mcp-forge run https://docs.example.com` |

**23 languages for codebase analysis:** Python, JavaScript, TypeScript, Go, Rust, Java, C/C++, C#, PHP, Ruby, Kotlin, Swift, Scala, Dart, Elixir, R, **Fortran**, Bash, PowerShell, Groovy, Julia, Lua and **COBOL**.

## Automatic quality evaluation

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

To evaluate a server again, or any other server, run the evaluator on your machine and save the report:

```bash
mcp-forge evaluate ../mcp-forge-output/<server_name>/server.py --save report.json
```

`mcp-forge evaluate` sends the server's code to the LLM provider you choose, with your own API key, and you pay for those calls (the evaluation that follows `mcp-forge run` runs on the Vulcai API, at no cost to you during the beta). Set one of `ANTHROPIC_API_KEY`, `GROQ_API_KEY`, `OPENAI_API_KEY` or `MISTRAL_API_KEY`, in your environment or in a `.env` file in the current folder, or `LLM_BASE_URL` for a local OpenAI-compatible model (Ollama, LM Studio…). Without one, the command stops with an error. `--eval-provider` and `--eval-model` choose the provider and the model.

Text from OpenAPI, GraphQL and website sources that looks like an instruction to the client's LLM (`<IMPORTANT>` tags, HTML comments, "ignore previous instructions"…) is kept word for word in the generated server, but quoted as untrusted data. This lowers the risk without removing it; the evaluator counts it as minor. For your own spec, `--no-mark-source-descriptions` leaves it as is, and the finding then stays major, as it does for a server evaluated on its own.

You can also check that a server starts and speaks MCP correctly with `mcp-forge smoke-test` (no startup needed) and `mcp-forge functional-test` (starts the server and runs a real handshake).

## Use the generated server

Every generated server runs over stdio, or over Streamable HTTP on `/mcp` (`python server.py`, port 8000). Over HTTP, it accepts a token (`MCP_SERVER_TOKEN`) or OAuth 2.0 (Authorization Code + PKCE), with a rate-limited sign-in. Without `MCP_SERVER_TOKEN`, `/mcp` is not authenticated, so the server listens on `127.0.0.1` only and says so at startup; set the token to open it to the network. `MCP_READ_ONLY=1` removes every tool not marked read-only; CLI tools are never marked read-only, since mcp-forge cannot see what a program does, so a CLI server then has no tools. The server's `USAGE.md` lists all the settings.

It works with any MCP client: Claude Desktop, Claude Code, Cursor, VS Code, Windsurf… For example, in Claude Desktop, with the absolute path of your server directory:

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

Configuration for the other clients is in the [documentation](https://mcp-forge.vulcai.io/documentation).

## How it works, and what leaves your machine

Source analysis (the discovery) runs locally, in the CLI; its code is public in [`src/`](src/). To enrich and generate the server, the CLI sends the Vulcai API a sanitized description of what it discovered: operation names, parameters, descriptions and, for codebases, the language plus relative file and function names. Request headers, credentials and absolute paths are excluded from that payload, and the bodies of your functions are not sent.

The generation and LLM enrichment engines are closed-source and run on the API: the CLI installed from PyPI does not include them, so `--local` stops with a message instead of generating. See the [Trust & Security page](https://mcp-forge.vulcai.io/trust) for data retention, model access and subprocessors.

## Security

- **OWASP MCP Top 10:** [how mcp-forge stands against each risk](OWASP_MCP_TOP10.md), for the generated servers and for the evaluator, with the tests behind each entry and the known gaps. For the generated servers, two risks are covered (secret exposure, authentication), seven are partial with their limits stated, and one is out of scope. Command injection (MCP05) is partial: commands and options that run another program are left out of CLI servers by name, a list that is never complete.
- **Report a vulnerability:** by email to security@vulcai.io, not in a public issue. See [SECURITY.md](SECURITY.md) for what to include and the response times.
- **Trust & Security:** [mcp-forge.vulcai.io/trust](https://mcp-forge.vulcai.io/trust).

## Limitations

- mcp-forge is in public beta. The shared AI budget is limited each day: when it runs out, your server is still generated, without AI enrichment or evaluation. The budget comes back at 00:00 UTC.
- The evaluator relies in part on an LLM: its scores vary slightly from one run to the next.
- Generated servers usually need some adjustments for your own configuration. The evaluator report tells you where to look.
- Website discovery reads one page, the URL given, and does not follow links further. When the site has an OpenAPI spec or a GraphQL schema, generate from that instead, for one tool per operation.
- JavaScript-heavy sites and single-page apps need the web extra: `pip install "vulcai-mcp-forge-cli[web]"` then `playwright install chromium`.
- GraphQL generation needs introspection to be enabled on the endpoint.
- CLI applications: commands and options that run another program are left out of the generated server (a list of names, not a complete one), and the program's own configuration and hooks still apply. Expose only the subcommands you need with `--include-commands status,log,diff`, and run a CLI server in a container or a throwaway folder. The output of CLI tools is not limited in size yet.
- If a generation returns 0 tools, see the [troubleshooting guide](https://mcp-forge.vulcai.io/docs/troubleshooting/no-tools).
- COBOL: only *modern, isolated* subprograms are executed — a `PROGRAM-ID` with an explicit `PROCEDURE DIVISION USING <inputs...> <output>.` clause. Legacy monolithic COBOL (a single `PROCEDURE DIVISION` of paragraphs sharing global `WORKING-STORAGE` state) is detected but returns an explicit error per tool rather than a guessed result, since isolating one paragraph's inputs/outputs from shared mutable state can't be done reliably without risking a silently wrong answer.

## Access

mcp-forge is in **free public beta**: up to 20 generations a day. Create an account at [mcp-forge.vulcai.io/register](https://mcp-forge.vulcai.io/register) to get your license key, then register it once with `mcp-forge set-license`.

## Using mcp-forge from an AI agent

Agents can also generate servers directly, by passing only a URL, through the public MCP server. See [MCP-FORGE-MCP-SERVEUR](https://github.com/vulcai-io/MCP-FORGE-MCP-SERVEUR). For local codebases and non-public sources, use this CLI.

## Links

- [Sandbox (no account)](https://mcp-forge.vulcai.io/sandbox)
- [Documentation](https://mcp-forge.vulcai.io/documentation)
- [Package on PyPI](https://pypi.org/project/vulcai-mcp-forge-cli/)
- [Homepage](https://mcp-forge.vulcai.io)
- [Changelog](CHANGELOG.md)
- [Examples](simples_examples/)
- [OWASP MCP Top 10 and mcp-forge](OWASP_MCP_TOP10.md)
- [Security policy](SECURITY.md)
- [Trust & Security](https://mcp-forge.vulcai.io/trust)
- [Contributing to the parsers](CONTRIBUTING.md)
- [Troubleshooting](https://mcp-forge.vulcai.io/docs/troubleshooting/no-tools)
- [MCP server repository](https://github.com/vulcai-io/MCP-FORGE-MCP-SERVEUR)

## License

The CLI package is published on PyPI under the MIT license, as stated in its package metadata. This repository holds its documentation and changelog, a mirror of the public part of the package (CLI, parsing, discovery) in `src/` with its tests, and generated examples.
