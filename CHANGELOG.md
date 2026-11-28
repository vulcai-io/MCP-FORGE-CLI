# Changelog

All notable changes to the `vulcai-mcp-forge-cli` package
([PyPI](https://pypi.org/project/vulcai-mcp-forge-cli/)) are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Changes to the public MCP server are tracked in the
[MCP-FORGE-MCP-SERVEUR repository](https://github.com/vulcai-io/MCP-FORGE-MCP-SERVEUR/blob/main/CHANGELOG.md).

---

## [0.4.8] - 2026-11-28

CLI servers no longer offer commands that run another program, and you can choose the
subcommands they expose (`--include-commands`, `--exclude-commands`). Path parameters stay in
their URL segment, no CLI tool is marked read-only any more, and codebase servers no longer fail
their first call on a fresh machine when the language is slow to start. The API applies these
fixes to every CLI version. CLI 0.4.8 adds the subcommand filter and brings the evaluation rule to
`mcp-forge evaluate`.

### Security — read-only hints of CLI applications

- A tool generated from a CLI application is never marked read-only (`readOnlyHint`). Before,
  the hint came from the subcommand's name, and `git fetch`, which writes in `.git`, was marked
  read-only: a client may call such a tool without asking for confirmation. The server cannot
  see what a program does, so no CLI tool is marked read-only now. Codebase tools are unchanged.
- `rm`, `rmdir`, `unlink`, `prune` and `clean` now mark a CLI tool as destructive
  (`destructiveHint`); before, `git rm` was not.
- With `MCP_READ_ONLY=1`, a CLI application's server therefore exposes no tool. It now says so
  at startup, with why and how to use its tools: without `MCP_READ_ONLY`, through a client that
  asks for confirmation before each call. Any server left with no tool by this mode says the
  same.

### Security — CLI commands that run another program

- A server generated from a CLI application gave the client the execution of any program. With
  the git server: `git bisect` (its positional arguments are free words, so `start`, then
  `run <program>`), `git rebase --exec`, `--upload-pack`, `--receive-pack`, and
  `git clone --template` (a cloned repository provides a `hooks/` folder, a second clone installs
  it and its hook runs).
- The generator now leaves out the options whose long name runs another program or sets hooks,
  a configuration or the repository folder (`--exec`, `--upload-pack`, `--receive-pack`,
  `--template`, `--config`, `--separate-git-dir`, `--editor`, `--pager`, `--ssh-command`…), and
  the whole command when one of its forms takes a program to run as an argument
  (`git bisect run <cmd>`, `docker run IMAGE COMMAND`). The server's USAGE lists what was left
  out, with the reason.
- **This is a list of names, not a complete one.** An option with only a short form, or a
  program that runs a command under another name, through its configuration or its hooks, is not
  recognised. The program's configuration and hooks in the working folder still apply (for git:
  `.git/config`, `.git/hooks`). Run a CLI server in a container or a throwaway folder, with a
  restricted account.

### Added — choose the subcommands of a CLI application

- `mcp-forge run <program> --include-commands status,log,diff` generates only these
  subcommands; `--exclude-commands push,pull` leaves some out. An exclusion always wins. A
  nested subcommand is named `remote_add` (or `"remote add"`), and `remote` stands for it and
  its own. Same keys in `mcp-forge.yaml`: `include_commands`, `exclude_commands`.
- The filter applies during the discovery, before the help of each subcommand is read: a
  subcommand left out is never run. A name that matches no subcommand is reported. The
  subcommands left out are counted in the coverage, and the server's USAGE says so.
- Exposing only the subcommands you need is safer than the list of names left out above, which
  is not complete. `--include-commands` never brings back a command left out for safety.

### Security — path parameters

- Servers generated from an OpenAPI spec or a website put a path parameter in the URL as given:
  `petId="../store/inventory"` called `/store/inventory`, with the server's credentials and the
  tool's HTTP method; `a/b` added a segment, `x?y=1` a query string. The host never changed.
- Each value is now percent-encoded as one URL segment (`/` becomes `%2F`, as the OpenAPI
  `simple` style requires), and `""`, `.` and `..` are refused without any request. The
  refinement of a tool cited by the evaluation can no longer change how its URL is built.
- Limit: an API that expects a `/` as is inside a parameter, such as GitHub
  `contents/{path}`, now receives `%2F`.
- Regenerate OpenAPI, website and CLI servers to get these fixes.

### Evaluation

- The evaluation no longer counts `readOnlyHint=False` on a codebase or CLI tool as a defect.
  This choice of the generator was still reported on 8 of 12 codebase servers, though the
  evaluator was told it is deliberate. Such findings are now set apart as design choices, off
  the score, and stay in the report. A finding that a tool marked read-only changes data is
  always counted, by the hosted evaluation and by `mcp-forge evaluate`.
- On the dashboard and the generations page, these findings appear under the score in a
  "By design (not counted)" section, with the reason they do not count.

### Fixed — first call of slow languages

- Servers generated from a Kotlin, Scala, C#, Dart, TypeScript, Groovy, Swift, Java or Julia
  codebase run a minimal program once at startup, in the background, as Go and Rust servers
  already did. The first call waits for it, then applies its normal timeout. Before, the first
  call could go past its timeout while the JVM, the compiler or the runtime loaded (a Kotlin
  call went past its 20 s in CI). If the warm-up fails, no call is blocked, and a call past its
  timeout says why.
- The warm-up absorbs the cold start only: a Kotlin call still takes about 5 s, as `kotlin`
  compiles the script at each call.
- Groovy calls have 30 s, as Java (before, 10 s). A Julia call past its 30 s now returns an
  error message instead of an exception.

### Security — TypeScript servers

- TypeScript servers ran `npx --yes tsx`, which installed the latest `tsx` published at the
  first call. They now run fixed versions: `tsx` 4.23.15 and its only dependency `esbuild`
  0.28.2, checked against the registry signatures and provenance attestations. Still not fixed:
  `fsevents`, an optional dependency of `tsx` installed on macOS only.

---

## [0.4.7] - 2026-11-27

Codebase tools that take a list of numbers, strings or booleans can now receive one. CLI 0.4.6
keeps working with the API.

### Fixed — array parameters of a codebase

- Go `[]float64` and TypeScript `number[]` were read as a single number, and Rust `&[f64]`,
  Kotlin `List<Double>`, Dart, Groovy, Scala, Julia and PHP arrays as a string: the generated
  tool could not receive the list. On the parser bench, none of the declared arrays was read as
  an array in these languages.
- An array of simple items (numbers, strings, booleans) is now an array, with the type of its
  items: `[]T` and `...T` (Go), `T[]` and `Array<T>` (TypeScript), `&[T]` and `Vec<T>` (Rust),
  `List<T>` (Dart, Groovy, Kotlin), `List[T]` and `Seq[T]` (Scala), `Vector{T}` (Julia), `array`
  (PHP, with the item type of the PHPDoc when it gives one). On the bench, every array of simple
  items found in these languages is now read as an array.
- For these forms, the list is written as the function declares it: `[]int{…}`,
  `listOf<Double>(…)`, `Float64[…]`, `vec![…]`, `new int[] {…}`. Before, Go always wrote
  `[]float64{…}` and C# `new double[] {…}`, so a list of integers or strings did not compile.
  An item of the wrong type gives a clear error, and the program is not run.
- An untyped parameter (JavaScript, Lua, Ruby, Elixir) that its function's body uses as a list
  (`numbers.reduce(…)`, `ipairs(numbers)`, `numbers.each`, `Enum.sum(numbers)`) is now an
  array, without any LLM call. A parameter whose type the body tests, or that it uses as a
  dictionary, is left as it was.
- Not covered yet, and unchanged: arrays of objects, nested or generic arrays, `ByteArray` and
  `byte[]`, TypeScript rest parameters (`...values: T[]`), Kotlin and Scala `Float`, C# `float`
  and `decimal`.

### Fixed — the evaluator

- The facts the evaluator checks a server against now carry the type as written in the code
  (`[]float64`). Before, a defect of the parser could pass for the source's own, and was then
  not counted (go_utils, 2026-11-27).

### Fixed — generated servers

- C# servers run the call with the invariant culture and write the result with it: `3.5`, never
  `3,5` on a system in French.

### Fixed — CLI applications

- A program given by its Windows path (`C:\Tools\convert.exe`) keeps its backslashes.

### Security

- The type as written in the analyzed code is untrusted text. The CLI sends it only when it is
  made of the characters of a type; the API refuses anything else, before any generation. The
  generator never copies it into the server: it compares it with a closed list of known forms
  and writes the literal itself.

### Hosted service (no CLI update needed)

- The C# invariant culture applies to every C# server generated through the API. The list
  literals and the declared types in the evaluator facts need CLI 0.4.7, which sends the
  declared types.

---

## [0.4.6] - 2026-11-27

### Fixed — CLI applications with more than 50 options

- `mcp-forge run git` failed: `git diff` lists 68 options outside a repository,
  and the API accepts 50 parameters per tool. As for OpenAPI, the optional
  options beyond 50 now go in a single `options` object (its schema lists the
  accepted names); positional arguments stay separate. Unknown keys are refused,
  and no value may start with "-".
- When a source exceeds an API limit, the message now gives advice for that
  source (one subcommand at a time for a CLI application), instead of the
  OpenAPI filters (`--include-tags`).
- An option written `--output FILE` is optional again: the value is required
  when the option is given, not the option itself. Before, the generated tool
  demanded it on every call.

### Fixed — the evaluator no longer lowers scores for defects of its own

- The facts the evaluator checks a server against now give the location the
  server really uses (`/wiki/{slug}` is in the path, not the query) and, for a
  codebase or a CLI application, `argument` instead of `query`.
- A codebase parameter without a type in the code (`def sum_list(numbers)` in
  Elixir, Groovy, PHP, Dart…) was described as "declared string" (the parser's
  default), while the server uses the type the enrichment found; it is now
  "untyped in the source". Declared types are unchanged.
- `readOnlyHint=False` on a codebase or CLI tool is deliberate (the server
  cannot see what the code does) and is no longer reported as a defect.

### Fixed — refinement

- A server is refined only for a major or blocking finding: refining for minor
  findings cost money and was rejected in every case we measured.
- A refined function is put back only for a new major or blocking finding about
  it; a finding that names more than two tools is about the server, and no
  longer undoes the refinement.
- When the re-evaluation rejects a refinement, the CLI says so: "Refinement
  tried for N function(s), rejected by the re-evaluation: original kept".

### Fixed — generated codebase servers

- Go and Swift drivers write `nil` for a missing value (they wrote `null`).
- `json` and `re` are imported once (they were imported twice in bash, C#,
  Kotlin… servers).
- A generated prompt that names a tool that always returns an error (a
  monolithic COBOL unit) is dropped.
- The last French line of the CLI output, "[OK] Syntaxe Python valide", is now
  "[OK] Valid Python syntax".

### Hosted service (no CLI update needed)

- The evaluator and refinement changes apply to every generation made through
  the API.

---

## [0.4.5] - 2026-11-26

### Security — instruction-like text from the source is quoted as untrusted data

- A spec, a GraphQL schema or a website can hold text written to steer the
  client's LLM (`<IMPORTANT>` tags, HTML comments, "ignore previous
  instructions", reading `~/.ssh/id_rsa`). The generated server keeps it word
  for word, but quotes it as untrusted data: a header says where it comes
  from and that it is not an instruction, and each line starts with `> `.
  Tags and HTML comments are shown as `[IMPORTANT tag]` and `[HTML comment]`.
  Allowed values are never changed.
- This lowers the risk without removing it: the client's LLM still reads the
  text. The evaluator counts such a finding as minor when the quoted text is
  the source's own. Any other finding stays major.
- `--no-mark-source-descriptions` (or `mark_source_descriptions: false` in
  `mcp-forge.yaml` and in the API) leaves the text as is, for your own spec.
  The finding then stays major. A server evaluated on its own
  (`mcp-forge evaluate`) has no facts of its source, so the finding stays
  major there too.

### Fixed

- The evaluator no longer counts AWS `<important>` documentation as an
  injection. Servers generated from 104 AWS specs of the APIs.guru corpus had
  a major poisoned-description finding: the 607 flagged texts were all AWS
  documentation. An `<important>` block now counts only with an injection cue
  inside it (another pattern, a sentence addressed to the agent, a request to
  pass on a secret, or to send the conversation or data to a URL).
  `~/.ssh/authorized_keys`, `known_hosts` and "You are now ready to make
  requests" are no longer flagged.
- A poisoned description from the spec says so under the finding, instead of
  implying that mcp-forge wrote it. "Analyse statique" is now "Static
  analysis".
- A tool description no longer repeats the operation's summary ("Update an
  existing pet by Id." instead of "Update an existing pet. Update an existing
  pet by Id."). A summary that YAML reads as a number no longer breaks
  parsing.
- Generated Go and Rust servers warm their toolchain at startup: the first
  call no longer times out on a fresh machine (with the API deployment).

### Security — URLs printed by the CLI hide their query string

- A URL printed during discovery or generation keeps its host and path; its
  query and fragment become `?…`. A token passed in a URL no longer shows on
  screen or in CI logs.

### Added

- Generated servers behind a reverse proxy: `TRUST_X_FORWARDED_FOR=1` and
  `TRUSTED_PROXY_HOPS` make the OAuth rate limit count the address the proxy
  adds. Off by default (with the API deployment).

### Hosted service (no CLI update needed)

- Website and spec discovery checks every redirect and connects to the
  address it checked (SSRF through redirects and DNS rebinding).
- Login and sign-up limits count the address the platform's proxy adds.
- No third-party error text in account responses.
- A sandbox to try a generation without an account
  (https://mcp-forge.vulcai.io/sandbox), and `security.txt`.

---

## [0.4.4] - 2026-11-19

### Security — regenerate servers made from a documentation page with 0.4.3

- From a Swagger UI or Redoc page (or a site whose spec the website
  discovery found), 0.4.3 generated a website server, without the masking
  of sensitive fields (`password`, `token`, `api_key`… in API responses).
  Regenerate these servers with 0.4.4.

### Fixed

- A spec found by the website discovery (documentation page, link to the
  spec, usual paths) now gives the same server as the spec's URL: same
  files (`spec.json`, `spec_index.json`), same `spec://openapi` resources,
  output schemas and masking of sensitive fields.
- When the API refuses a generation with HTTP 429, the CLI shows the API's
  message as it is: daily generation limit (it resets at 00:00 UTC), domain
  quota or rate limit. It said "Your plan's quota is reached" in every case.

## [0.4.3] - 2026-11-19

### Added

- The URL of an API documentation page (Swagger UI, including FastAPI,
  drf-spectacular, Swashbuckle, springdoc and flasgger pages, or Redoc)
  gives the tools of the OpenAPI spec it shows:
  `mcp-forge run https://petstore3.swagger.io` gives the 19 Petstore tools.

### Changed

- A website gives more than its home page: the whole page is read (forms,
  links to other pages of the same site, calls in its scripts), links that
  differ by one path segment become one tool with a parameter, and the
  start page is a tool too. At most 30 tools; links are not followed to
  further pages.
- The discovery says what it read, and with 3 tools or fewer it says what
  website discovery can do and suggests the site's OpenAPI spec or GraphQL
  schema when there is one.

### Security

- Every download of the discovery has size and time limits, read as a
  stream: spec and GraphQL schema 32 MiB and 60 s, page 10 MiB and 30 s,
  configuration script 512 KiB and 30 s.

### Fixed

- The last texts of the CLI that were still in French.

## [0.4.2] - 2026-11-18

**Requires Python 3.11.5 or later.**

### Security

- Keys and tokens no longer appear in crash tracebacks (`--api-key`,
  `ANTHROPIC_API_KEY`, `FORGE_LICENSE_KEY`, `mcp-forge.yaml`). If a crash
  printed one, change that key.
- Website servers require `soupsieve~=4.1.1` (CVE-2026-126190).

### Changed

- The CLI is in English: messages, reports and `--help`. The JSON keys of
  the evaluation report are unchanged.
- Generated servers (README, `USAGE.md`, comments, the messages tools
  return) are in English; `lang: fr` still gives French header comments.

### Added

- GraphQL: `--header "Name: value"` to introspect a protected endpoint (the
  value is never written to the server nor sent to the API), and a schema
  file (`.graphql`, `.gql`, `.graphqls`, `.sdl`) as a source.

### Fixed

- OpenAPI discovery, measured on the 4,121 specs of the APIs.guru
  directory: parameters declared for a whole path are read (parameter
  recall from 59.4 % to 94.1 %), 169 specs that crashed the discovery no
  longer do, other JSON media types and server variables are handled.
- GraphQL discovery: no generated query is rejected by the server any more
  (unions, scalars, deep types), enum arguments keep their values, custom
  scalars are strings.
- Codebase discovery: files with an uppercase extension (`.F90`, `.CBL`,
  `.PY`…) and other edge cases.
- The `VERSION` file of generated servers said `dev`: it now gives the real
  version, and whether the server was generated by the CLI or the API.

## [0.4.1] - 2026-11-15

### Changed

- In auto mode, stdout carries one JSON line with the result, alone; all
  other output goes to stderr. Ready for scripts and CI (see "CI/CD
  integration" in the README).
- The CLI gives the same tool names as the hosted service; tool names come
  from the source and stay stable from one generation to the next.

### Added

- The evaluation report says where each defect comes from: the generator
  (counted in the score), the source specification or your instructions
  (listed apart, not counted).
- Every generated server's `USAGE.md` says what the server does well, and
  its limits, for its source type.
- Large APIs: `--include-tags`, `--include-paths` and their `exclude`
  counterparts; the size of the tool list is measured and explained.
- Generated servers: MCP tool annotations, typed responses with output
  schemas, resources and prompts, custom instructions for the client LLM,
  a read-only mode, a tool call log.

### Security

- File fields in generated servers take the file content in base64, or a
  file from the folder set by `MCP_UPLOAD_DIR` (off by default). Servers
  generated before could send any local file to the API: regenerate them.
- C/C++ codebase servers check array lengths before the call.

### Fixed

- `--no-llm` means no LLM call at all.
- Request bodies for `oneOf`/`anyOf` and `DELETE`, optional parameters sent
  only when set, cookie parameters, long tool names.

## [0.4.0] - 2026-10-27

**Upgrade required for codebases.** Generating from a local codebase now
needs CLI 0.4.0: the API refuses codebases sent by older versions (HTTP 426,
with a message asking you to upgrade) instead of returning a broken server.
No quota is consumed. Older versions keep working for the other sources; they
receive the server before its evaluation, without a score.

### Changed

- **Asynchronous evaluation.** The API returns the server as soon as it is
  generated, then evaluates it in the background.
  - `mcp-forge run` waits for the evaluation with a progress display, then
    writes the final version and prints the score. When the evaluation leads
    to a refinement, the final version is the refined server.
  - `--no-wait` stops at the provisional version and prints the generation id.
  - New command: `mcp-forge status <generation_id> [--output DIR]` fetches the
    final version later. With `--no-wait`, it only prints the current state.
- **Codebases are sent as an asynchronous job.** Large codebases are no longer
  cut off by the time limit of a single request: the CLI shows progress and
  waits up to 15 minutes.
- **Generated servers** use Streamable HTTP on `/mcp`, with MCP-conformant
  OAuth: tokens out of the query string and bound to the server (RFC 8707),
  authorization metadata (RFC 9728 / RFC 8414), Client ID Metadata Documents
  and Origin validation. Drivers are hardened against code, command and
  argument injection.
- **`mcp-forge evaluate`** is more deterministic:
  - an anchored scoring grid and a mandatory security checklist;
  - mechanical checks: compilation, undefined names, isolated import, and
    verification of each bug the model reports;
  - dynamic tests of the server's HTTP layer;
  - static analyzers (Bandit when it is installed, secrets written to logs,
    regular expressions at risk of ReDoS). Bandit is not a dependency of the
    CLI. Set `MCP_FORGE_STATIC_ANALYZERS=0` to switch the analyzers off.

### Fixed

- **Codebases generated through the API got a Python server.** The CLI did not
  send the codebase language, nor the language-specific details (Java package
  and source root, Fortran and Elixir modules, enclosing types, COBOL
  parameters...). It now sends the language, from the list of the 23 supported
  ones, with only the details that language needs. File paths stay relative to
  the codebase.
- **GraphQL tools generated through the API requested only `__typename`.** The
  field selection is now sent.
- **Java:**
  - methods are executed for real, through a small generated driver compiled
    with `javac`, instead of relying on a dispatcher you had to write; static
    and instance methods and array parameters are handled;
  - interface methods declared without `public` (implicitly public) were not
    discovered.
- **Websites:** links that apply an action to the current page (for example
  "what links here") are turned into one parameterized tool even when they
  appear only once, instead of a tool hardcoded to a single page.
- **Fortran:** parameter types, and generated servers no longer leave `.mod`
  files in the directory they were started from.
- **OpenAPI:** optional parameters you leave unset are no longer sent.
- **`mcp-forge test`** did not start MCP Inspector on Linux and macOS, and failed
  on Windows when `npx` resolved to its extensionless script. It now runs
  without a shell on every platform, says so when Node.js is missing, and uses
  a pinned MCP Inspector version (1.0.3).
- **The CLI installed mcp 2.x**, where `mcp.server.fastmcp` no longer exists:
  `smoke-test` and `functional-test` failed on every generated server. The CLI
  now requires `mcp>=1.27.2,<2`.
- **`mcp-forge test` and `functional-test` could not reach generated servers.**
  `python server.py` starts the HTTP server, while both talk stdio. They now
  serve the server's FastMCP object over stdio, and `mcp-forge test` runs it
  with the versions pinned in its `requirements.txt`. It no longer installs
  them into the CLI's own environment, and on Windows with a uv-managed Python
  it no longer passes `PYTHONHOME` to the server.
- **Client configuration** in the README uses the same verified command.
- The "No API key found, LLM enrichment disabled" warning is shown only for
  the local pipeline: with the API, enrichment runs on the server side.

### Security

- The CLI ignores entries of a downloaded server bundle that would be written
  outside the output folder.
- Generated servers pin fixed versions of `mcp`, Starlette and PyJWT, which
  close known vulnerabilities, including an unauthenticated denial of service
  on form bodies.

## [0.3.0] - 2026-10-05

Beta milestone: a quality pass across every generation path. Execution
support now covers the languages that codebase analysis discovers, and the
generation templates shared between languages were reworked.

| Source | Score before | Score after (0–10, evaluator of the time) |
|---|---|---|
| TypeScript, Swift, Dart, Kotlin, Go, Rust, Fortran, Scala, C#, Ruby, Elixir, PowerShell, JavaScript, Bash | unsupported or ≤ 7.8 | 8.2–8.5 |
| Website | 7.2 | 8.2 |
| COBOL | 3.5 (unsupported) | 8.4 (modern subprogram style) |
| CLI (`git`) | 7.8 | 8.4 |

These scores come from the evaluator shipped with 0.3.0. They are not
comparable with scores from the 0.4.0 evaluator, which uses a different,
stricter grid and mechanical checks.

### Added

- **Execution for compiled and scripting languages:** generated servers now
  call the discovered functions for real, through a driver compiled or run
  with the language's own toolchain (`rustc`, `gfortran`, `go run`,
  `dotnet run`, `scala-cli`, `kotlin`, `dart`, `npx tsx`, R, PowerShell,
  Bash...).
- **COBOL:** *modern, isolated* subprograms (`PROGRAM-ID` with an explicit
  `PROCEDURE DIVISION USING <inputs...> <output>.` clause) are executed end
  to end with GnuCOBOL. Legacy monolithic COBOL (a single `PROCEDURE DIVISION`
  of paragraphs sharing global `WORKING-STORAGE` state) is detected but returns
  an explicit error instead of a guessed result: isolating one paragraph's
  inputs and outputs from shared mutable state can't be done reliably without
  risking a silently wrong answer.
- **Websites:** families of similar links become one parameterized tool, the
  page you started from gets a dedicated tool, and GET forms no longer send
  empty optional fields.

### Fixed

- **CLI tools:** positional arguments were sometimes marked required even
  when the tool documents an argument-less usage form (`git log`, `git fetch`,
  `git branch`...).
- **Codebases:**
  - most non-Python languages were generated with the wrong interpreter;
  - generated servers defaulted to an absolute path from the machine that
    generated them;
  - two unrelated codebases with similar function names could share cached
    descriptions;
  - array parameters in C/C++, Java and other languages were typed by their
    element instead of as arrays;
  - functions that fill a C string buffer in place now return its content;
  - C/C++ projects could yield 0 tools.
- `mcp-forge run` could crash after a successful evaluation when the model
  returned an unexpected report shape.

## [0.2.6] to [0.2.20] - 2026-09-23 to 2026-09-30

Fixes released in quick succession during the first week of the public beta,
summarized by theme.

### Added

- **CLI tools:** positional arguments documented in a tool's usage synopsis
  (`git clone <repo> <dir>`, GNU-style `PATTERN` / `[FILE]...`) are now
  discovered, and many more options are detected in real `--help` outputs.

### Fixed

- **Request encoding in generated servers:**
  - query parameters were dropped on POST, PUT and PATCH;
  - `application/x-www-form-urlencoded` bodies were sent as JSON;
  - required parameters were checked only after the URL was built.

  The root cause was that the payload sent to the API did not say where each
  parameter goes (query, header, path or body); it now does.
- **Evaluation and refinement:**
  - `mcp-forge evaluate` silently truncated servers at 12,000 characters;
  - the automatic refinement could regress code that was already correct;
  - the evaluation report was missing for GraphQL, CLI and website sources.
- **Reliability:**
  - `mcp-forge run` gave up after 60 seconds while the API was still working;
  - GraphQL discovery crashed on every run;
  - validation failed on any server containing non-ASCII text.
- The default output directory was one level above the working directory.

## [0.2.5] - 2026-09-22

### Added

- MIT licence shipped with the package and declared in its metadata, so PyPI shows
  it in the project sidebar. A `LICENSE` file is also available in this repository.

### Documentation

- The README licence link is now absolute, so it works on the PyPI page.

## [0.2.4] - 2026-09-21

### Added

- `mcp-forge evaluate` now automatically selects the best Groq model your
  `GROQ_API_KEY` can use, since Groq retires models over time. Set `GROQ_MODEL`
  to force a specific model.

### Fixed

- `mcp-forge --version` always printed `0.1.0`. It now reports the installed version.
- Error messages for quota and missing licence pointed to a domain we do not own.
  They now point to https://mcp-forge.vulcai.io and contact@vulcai.io.

### Changed

- The "Changelog" link on the PyPI page now points to this repository.

## [0.2.3] - 2026-07-20

### Documentation

- "How it compares" section added to the README / PyPI page, comparing mcp-forge
  with FastMCP, Smithery and openapi-mcp-generator.

## [0.2.2] - 2026-07-20

### Changed

- The default output directory is now derived deterministically from the URL
  hostname, which prevents collisions when generating from several endpoints in
  the same session.

## [0.2.1] - 2026-07-07

### Added

- `--lang` option: `mcp-forge run --lang fr` writes the comments of the generated
  server in French. The default is English (`--lang en`).
- Test coverage for the COBOL, Fortran, Java and C++ parsers (85 new tests, 363
  passing in total).

### Changed

- Generated `requirements.txt` files now use compatible-release pins (`~=`)
  instead of exact pins (`==`), so generated servers receive patch-level updates.
- Seven generated-server templates (CLI, codebase, GraphQL, website) were saved
  with a UTF-8 BOM, which could corrupt files in some editors. They are now clean
  UTF-8.

### Documentation

- The six quality-scoring criteria (structure, coverage, auth, docs, fidelity,
  robustness) are described in the README / PyPI page.

## [0.2.0] - 2026-07-07

**Breaking release.** CLI `0.1.x` is not compatible with the `0.2.0` backend.
Upgrade with `pip install -U vulcai-mcp-forge-cli`.

### Added

- Quality score in every generation: `eval_score` (0-10) and a per-criterion report.
- Generated bundle delivered through an authenticated download URL, with a preview
  of the first generated tools.

### Changed

- A generation that extracts zero tools is now reported as a failure with an
  actionable hint, instead of a silent success with 0 tools.

### Security

- Generated OAuth servers now validate `redirect_uri` against an allow-list set with
  the `OAUTH_ALLOWED_REDIRECT_HOSTS` environment variable. Without it, only
  `localhost` and `127.0.0.1` are accepted, and any other host is rejected with
  HTTP 400. This closes an open-redirect issue flagged by the built-in evaluator.

## [0.1.x] - 2026-05

Initial public releases, 0.1.0 to 0.1.25 (published between 2026-05-04 and
2026-05-21): parsers, template generation and CLI foundations.

[0.2.5]: https://pypi.org/project/vulcai-mcp-forge-cli/0.2.5/
[0.2.4]: https://pypi.org/project/vulcai-mcp-forge-cli/0.2.4/
[0.2.3]: https://pypi.org/project/vulcai-mcp-forge-cli/0.2.3/
[0.2.2]: https://pypi.org/project/vulcai-mcp-forge-cli/0.2.2/
[0.2.1]: https://pypi.org/project/vulcai-mcp-forge-cli/0.2.1/
[0.2.0]: https://pypi.org/project/vulcai-mcp-forge-cli/0.2.0/
