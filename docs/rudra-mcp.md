# Rudra MCP

An evidence layer over the portfolio. It reads the same content files as the site and produces
a typed knowledge graph, explainable capability labels, a job-description matcher, plain JSON
files and a read-only MCP server. Nothing is typed in twice.

```
content/*.yaml  ->  load + validate + public filter  ->  reasoning  ->  graph / index / exports
                                                                          |        |        |
                                                                        site     JSON    MCP
```

## Files

| File | Role | Who edits it |
|---|---|---|
| `content/site.yaml`, `projects.yaml`, `design.yaml` | Facts about Rudra | You |
| `content/capabilities.yaml` | Vocabulary: capabilities, technologies, aliases, inference rules. Holds no claims | You |
| `content/evidence.yaml` | Claims and what backs them, with limits | You |
| `frontend/public/rudra/*`, `llms*.txt` | Generated. Commit them. Never edit | `rudra-mcp build` |

## Labels (categories, never scores)

1. Direct evidence: a reviewed record says the thing was implemented.
2. Inferred capability: an explicit rule fired on several reviewed records in one project. Always carries limits.
3. Transferable capability: nearby evidence exists (a specialisation, a tool in the area, an explicit related term).
4. Self-reported: stated or listed, no reviewed implementation.
5. Exploring: being studied.
6. Not established: nothing in the portfolio.

Guard rails, all covered by tests: a declared dependency is not evidence; code that never runs does not
count; a learning interest is not experience; experimental work never becomes a production claim; a parent
category is never "proficient" because a child has evidence; private content reaches no output.

## Daily workflow

```bash
cd rudra-mcp
uv sync
uv run rudra-mcp validate      # content and cross references
uv run rudra-mcp build         # regenerate frontend/public artefacts
uv run pytest -q                  # reasoning, negative, filtering, MCP and freshness tests
cd ../frontend && pnpm parity     # browser matcher equals Python matcher
```

Add a project: edit `projects.yaml`, then add reviewed records in `evidence.yaml`. To find likely evidence:

```bash
git clone https://github.com/<you>/<repo> /tmp/repo
uv run rudra-mcp candidates --repo <slug>=/tmp/repo
```

Candidates list dependency and import hits with file paths. They are never published. Read the file, then
write a reviewed record and, for a permanent link, fill `file_path` and `commit_sha` (`git rev-parse HEAD`).

Add a design piece in `design.yaml`: it becomes direct evidence for graphic design and visual communication
(and for each tool it lists that the vocabulary knows) on the next build.

## Browser versus Python

The matcher in `frontend/lib/matcher.ts` has no rules of its own. Patterns, aliases and every assessment are
in `matcher-index.json`. `pnpm parity` and `tests/test_rudra.py::test_golden` hold both
implementations to the same output on `rudra-mcp/tests/fixtures/jd_cases.json`.
Job descriptions are processed in the browser and never sent anywhere.

## MCP server

```bash
uv run rudra-mcp                      # stdio
uv run rudra-mcp --http --port 8765   # streamable HTTP, http://127.0.0.1:8765/mcp
```

14 read-only tools and 8 resources (see `frontend/public/rudra/mcp.json`). Inputs are length-bounded,
results capped, no file, shell, network or write access. Verified with the official MCP Python SDK client over
both transports. Not verified with any other client.

Before a public deployment: put it behind HTTPS and a reverse proxy, set rate limits there, and review
transport security settings. Nothing is deployed.

## Decisions and trade-offs

- Plain JSON and Python instead of RDF/OWL/Neo4j: one person's graph has about 250 nodes. JSON-LD (schema.org) is exported; storage is behind `graph.py` if that changes.
- No embeddings: deterministic aliases explain every match. Embeddings would add a download without adding evidence.
- The graph explorer is custom SVG, about 6 KB of script, instead of a 100 KB+ graph library. The list beside it is the accessible path.
- Static generated files instead of a server: the website works with no Python service running.

## Not done

- Architecture components as graph nodes.
- Shareable role-specific URLs (they would put the job description in a link).
- A hosted MCP endpoint. Nothing is deployed.
- Reviewed evidence for archive repositories. They stay "pending review", which the site shows as self-reported.
- `rudra-mcp candidates` reads local checkouts. It does not call the GitHub API.
