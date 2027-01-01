# Developer Tooling and Diagnostics

This module groups standalone developer scripts under `scripts/`. They provide repository documentation validation, a local OpenCode compatibility proxy for GitNexus wiki, and a deterministic readiness probe for the HR admin assistant target.

## Purpose

- `scripts/check_markdown.py` validates Markdown links and code fences across repository documentation and command/prompt/skill Markdown files.
- `scripts/opencode_proxy.py` runs a local HTTP proxy that adapts OpenCode Go responses for GitNexus wiki, including synthetic streaming responses and header injection.
- `scripts/probe_target.py` checks that `flywheel.app.run_target` returns exact expected answers and tool-call sequences for fixed HR admin assistant scenarios.

## Common conventions

All three scripts are standalone Python 3 CLI entry points:

- Each defines `ROOT = Path(__file__).resolve().parents[1]`, so paths resolve from the repository root regardless of the current working directory.
- Each exposes `main() -> int` and exits with `raise SystemExit(main())`.
- Diagnostic failures are printed with a `FAIL` prefix.
- `main()` returns `1` when problems or failures are detected, otherwise `0`.

Run them directly from the repository root:

```bash
python scripts/check_markdown.py
python scripts/opencode_proxy.py [--port 8787]
python scripts/probe_target.py
```

## Architecture at a glance

```mermaid
flowchart LR
  MD["check_markdown.main"] --> FILES["_markdown_files + _check_file"]
  FILES --> DOCS["README.md, docs/**, prompts/**, skills/**, .claude/commands/**, .opencode/commands/**"]
  PROXY["opencode_proxy.main"] --> ENV["_load_env: .env + os.environ"]
  PROXY --> SERVER["ThreadingHTTPServer on 127.0.0.1"]
  SERVER --> POST["ProxyHandler.do_POST"]
  POST --> UPSTREAM["ProxyHandler._forward to OpenCode Go"]
  POST --> REPLY["ProxyHandler._reply to JSON or SSE"]
  PROBE["probe_target.main"] --> TARGET["flywheel.app.run_target"]
```

## Connection to the rest of the codebase

No incoming calls from other modules were detected; these scripts are invoked directly by developers or automation.

- `check_markdown.py` reads repository Markdown files and enforces documentation integrity. It does not import application modules.
- `opencode_proxy.py` is a local adapter for GitNexus wiki. It reads `.env` and environment variables, then forwards requests to the configured OpenCode Go upstream.
- `probe_target.py` is the only script that imports application code directly. It inserts `ROOT` and `ROOT / "src"` into `sys.path` and imports `run_target` from `flywheel.app`.

## `scripts/check_markdown.py` — Markdown validation

Validates Markdown links and code fences for `README.md`, `docs/**/*.md`, and additional Markdown trees.

### File discovery

`_markdown_files()` builds the file list:

1. `README.md`, if it exists.
2. `sorted((ROOT / "docs").rglob("*.md"))`, if `docs/` exists.
3. Sorted `*.md` files under each of:
   - `prompts`
   - `skills`
   - `.claude/commands`
   - `.opencode/commands`

`main()` iterates over these files, counts checked files and skipped pack copies, calls `_check_file(path)`, and prints a summary:

```text
markdown check: {checked} file(s) checked, {skipped} pack copy(ies) skipped, {len(problems)} problem(s)
```

### Skip rules

`SKIP_REL_DIRS = ("docs/pack/",)` excludes verbatim copies of the upstream template pack. Their relative links are written against the pack root, not this repository. Both `main()` and `_check_file()` check this prefix.

`SKIP_PREFIXES = ("http://", "https://", "mailto:", "#", "/")` excludes external links, mail links, anchor-only links, and root-relative links from local existence checks.

### Validation rules

`_check_file(path)` reads the file as UTF-8 and scans line by line:

- Lines whose stripped content starts with ```` ``` ```` toggle `in_fence` and increment `fence_lines`.
- Lines inside a fenced code block are ignored.
- Inline code spans matching `INLINE_CODE_RE` are removed before link scanning.
- Links matching `LINK_RE` are checked with `LINK_RE.findall(scan_line)`. `LINK_RE` captures Markdown link targets with an optional title.
- Captured targets are normalized with `target.strip("<>")`.
- Fragment-only targets are skipped after `target.split("#", 1)[0]`; remaining targets are resolved relative to `path.parent` with `(path.parent / target).resolve()`.
- Missing targets produce:

```text
{path.relative_to(ROOT)}:{number}: broken link {target!r}
```

- If the file ends with `in_fence == True`, `_check_file()` appends:

```text
{path.relative_to(ROOT)}: unbalanced code fence
```

`fence_lines` is incremented but not used in the reported diagnostics; unbalanced fences are reported only at file level.

### Output and exit status

`main()` prints each problem as `FAIL {problem}` and returns `1` if any problems were found, otherwise `0`.

## `scripts/opencode_proxy.py` — OpenCode compatibility proxy

Runs a local `ThreadingHTTPServer` bound to `127.0.0.1` that forwards POST requests to OpenCode Go. It injects OpenCode session and authorization headers, rewrites `/v1` paths, converts streaming requests into non-streaming upstream calls, enforces a `max_tokens` floor, and retries empty upstream content.

The module docstring explains the core reason for the streaming conversion: reasoning models return empty streaming chunks.

### Configuration

`_load_env()` reads `ROOT / ".env"` when present. It parses lines containing `=` that do not start with `#`, splitting on the first `=` and stripping whitespace from key and value.

Environment variables override `.env` for these keys when set:

| Key | Required | Usage |
| --- | --- | --- |
| `OPENCODE_BASE_URL` | Yes | Upstream base URL; trailing `/` is stripped in `_forward()`. |
| `OPENCODE_API_KEY` | Yes | Sent as `Authorization: Bearer <key>`. |
| `OPENCODE_SESSION_ID` | No | Sent as `x-opencode-session`; defaults to `"langfuse-demo2"`. |
| `OPENCODE_MODEL` | No | Loaded by `_load_env()`, but not used by `ProxyHandler`. |

`main()` uses `argparse` with `--port`, defaulting to `8787`. If `OPENCODE_BASE_URL` or `OPENCODE_API_KEY` is missing, it prints:

```text
missing env: {missing} (check .env)
```

and returns `1`. Otherwise it assigns `ProxyHandler.env = env`, prints the listening URL and upstream base URL, and starts `ThreadingHTTPServer(("127.0.0.1", args.port), ProxyHandler).serve_forever()`.

### `ProxyHandler`

`ProxyHandler` subclasses `BaseHTTPRequestHandler` and stores configuration in the class attribute `ProxyHandler.env`. `log_message()` is overridden to return immediately, suppressing request logging.

Only `do_POST()` is implemented; other HTTP methods use `BaseHTTPRequestHandler` defaults.

#### `_forward(payload)`

`_forward(payload)` constructs the upstream request:

- `upstream = self.env["OPENCODE_BASE_URL"].rstrip("/")`
- If `self.path.startswith("/v1")`, it strips the first three characters with `self.path[3:]`; otherwise it uses `self.path` unchanged.
- Creates `urllib.request.Request(upstream + path, data=payload, method="POST")`.
- Copies incoming headers except:
  - `host`
  - `content-length`
  - `connection`
  - `accept-encoding`
  - `authorization`
- Adds `x-opencode-session` from `OPENCODE_SESSION_ID` or `"langfuse-demo2"`.
- Replaces authorization with `Authorization: Bearer {self.env['OPENCODE_API_KEY']}`.
- Calls `urllib.request.urlopen(request, timeout=600)` and returns `(response.status, response.read(), dict(response.headers))`.

#### `_reply(status, body, content_type="application/json")`

`_reply()` sends the HTTP status, `Content-Type`, recalculated `Content-Length`, and writes `body` to `self.wfile`.

#### `do_POST()`

`do_POST()` reads `Content-Length` bytes from `self.rfile` and attempts `json.loads(body.decode("utf-8"))`. If JSON parsing fails, `payload` is `None`.

`wants_stream` is true only when `payload` is a `dict` and `payload.get("stream")` is truthy.

##### Non-streaming requests

When `wants_stream` is false:

- The original raw `body` is forwarded with `_forward(body)`.
- The upstream status and body are returned with `_reply(status, data, headers.get("Content-Type", "application/json"))`.
- Exceptions are caught and returned as HTTP `502` with `f"{type(exc).__name__}: {exc}"` encoded as bytes.

Because invalid JSON sets `payload = None`, invalid JSON requests take this non-streaming branch and are forwarded as raw bytes.

##### Streaming requests

When `wants_stream` is true:

1. `payload["stream"] = False` forces a non-streaming upstream call.
2. `payload["max_tokens"] = max(int(payload.get("max_tokens") or 0), 6000)` enforces a floor of `6000`.
3. The modified payload is encoded with `json.dumps(payload).encode("utf-8")`.
4. `_forward(encoded)` is attempted up to `3` times.
5. Each response is parsed as JSON and reads `parsed["choices"][0]["message"].get("content") or ""`.
6. The loop breaks as soon as `content.strip()` is non-empty.
7. If all attempts produce empty content, `_reply(502, b"empty content from upstream")` is returned.

On success, `do_POST()` synthesizes an SSE response with `Content-Type: text/event-stream`:

- First frame: `object: "chat.completion.chunk"` with `delta: {"content": content}` and `finish_reason: None`.
- Second frame: `object: "chat.completion.chunk"` with `delta: {}` and `finish_reason: "stop"`.
- Final frame: `data: [DONE]`.

Both frames use `id = parsed.get("id", "chatcmpl-proxy")` and `model = parsed.get("model", "")`, and are serialized with `ensure_ascii=False`. The streaming branch returns HTTP `200` on success regardless of the upstream status code. Exceptions are caught and returned as HTTP `502` with `f"{type(exc).__name__}: {exc}"`.

## `scripts/probe_target.py` — Deterministic target readiness probe

Runs fixed checks against `flywheel.app.run_target` for the deterministic HR admin assistant (fixed variant). It validates both exact answer text and exact tool-call sequence.

### Import setup

The script inserts two paths at the front of `sys.path`:

```python
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))
```

Because `ROOT / "src"` is inserted second, it ends up first in `sys.path`. The import `from flywheel.app import run_target` uses `# noqa: E402` because it intentionally occurs after `sys.path` mutation.

### `CHECKS`

`CHECKS` is a tuple of `(name, query, expected_answer, expected_tools)` entries:

| Name | Query | Expected answer | Expected tools |
| --- | --- | --- | --- |
| `bus route without 班车 keyword` | `我明天去总部开会，几点有车` | `研发园→总部班车明天发车时间：8:00、9:00、13:30、18:30。` | `("route", "retrieve_knowledge")` |
| `bus timetable latest version` | `明天研发园到总部的班车几点` | `研发园→总部班车明天发车时间：8:00、9:00、13:30、18:30。` | `("route", "retrieve_knowledge")` |
| `proof answer with slots` | `帮我开个在职证明，贷款用，2份` | `可以开具在职证明（贷款用），2份；需部门主管审批，1 个工作日内办结。` | `("route", "retrieve_knowledge")` |
| `unknown intent guard` | `今天天气怎么样` | `我可以帮您办理在职/收入证明，或查询班车时刻，请说明需求。` | `("route",)` |

### Execution flow

`main()` iterates over `CHECKS` and calls `output = run_target(query)` for each entry.

It compares:

- `output.answer != expected_answer`
- `tuple(output.tools_called) != tuple(expected_tools)`

Mismatches append diagnostic strings to `failures`:

```text
{name}: answer expected {expected_answer!r}, got {output.answer!r}
{name}: tools expected {list(expected_tools)!r}, got {list(output.tools_called)!r}
```

There is no exception handling around `run_target(query)`; exceptions propagate directly.

`main()` prints:

```text
target probe: {passed}/{len(CHECKS)} checks passed
```

where `passed = len(CHECKS) - len(failures)`. Because answer and tool mismatches are appended separately, a single check with both mismatches contributes two failures. Each failure is printed as `FAIL {failure}`, and `main()` returns `1` if `failures` is non-empty, otherwise `0`.

## Diagnostics and exit codes

| Script | Success output | Failure output | Exit status |
| --- | --- | --- | --- |
| `check_markdown.py` | `markdown check: N file(s) checked, M pack copy(ies) skipped, 0 problem(s)` | `FAIL path:line: broken link 'target'` or `FAIL path: unbalanced code fence` | `1` if `problems`, else `0` |
| `opencode_proxy.py` | `opencode proxy listening on http://127.0.0.1:{port} -> {OPENCODE_BASE_URL}` | `missing env: [...] (check .env)` or HTTP `502` responses such as `empty content from upstream` | `1` if required env is missing; otherwise serves until stopped |
| `probe_target.py` | `target probe: 4/4 checks passed` | `FAIL {name}: answer expected ..., got ...` or `FAIL {name}: tools expected ..., got ...` | `1` if `failures`, else `0` |

## Contributor notes

- When adding Markdown under `prompts/`, `skills/`, `.claude/commands/`, or `.opencode/commands/`, `_markdown_files()` discovers it automatically. Use relative links that resolve from the Markdown file’s directory unless the link is intentionally skipped by `SKIP_PREFIXES`.
- Do not expect links under `docs/pack/` to be validated; `SKIP_REL_DIRS` intentionally skips that directory because it contains verbatim upstream template-pack copies.
- When changing deterministic HR assistant behavior, update `CHECKS` intentionally. Both `output.answer` and `output.tools_called` are part of the probe contract.
- When changing `opencode_proxy.py`, preserve the synthetic SSE contract for streaming requests: `stream: false` upstream, `max_tokens >= 6000`, up to three retries for empty content, two `chat.completion.chunk` frames, and `data: [DONE]`.
