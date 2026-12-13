# Portfolio

Next.js site in `frontend/`, FastAPI chatbot in `backend/`, and one set of content files in
`content/` that both of them read.

## Run it on your Mac

Needs Node 22+, pnpm and uv.

```bash
cp .env.example .env            # then add a NEW Groq key to .env

# terminal 1: chatbot
cd backend && uv sync && uv run uvicorn app.main:app --reload --port 8000

# terminal 2: website
cd frontend && pnpm install && pnpm dev     # http://localhost:3000
```

Without a key the site works and the chat says it is unavailable.

## Check it

```bash
cd backend  && uv run pytest && uv run ruff check .
cd frontend && pnpm typecheck && pnpm lint && pnpm build
cd backend  && uv run python -m evals.run_eval    # real model; needs the key
```

## Rudra MCP (evidence layer)

`rudra-mcp/` turns the content files into a knowledge graph, evidence labels, a job-description matcher
and a read-only MCP server. The site pages live under `/intelligence`. After editing any content file:

```bash
cd rudra-mcp && uv sync && uv run rudra-mcp build && uv run pytest -q
```

Commit the regenerated files in `frontend/public/rudra/`. Details: `docs/personagraph.md`.

## Update content

| What | File |
|---|---|
| Intro, contact, skills, experience, exploring | `content/site.yaml` |
| Projects (`tier`: featured, lineage, more, archive) | `content/projects.yaml` |
| Design pieces (images go in `frontend/public/design/`) | `content/design.yaml` |
| Capabilities, aliases, inference rules | `content/capabilities.yaml` |
| Evidence behind each claim | `content/evidence.yaml` |

- `public: false` hides an entry from the site and the chatbot.
- Empty contact values are hidden; development shows a reminder.
- Invalid content fails the build.
- Restart the backend after editing. Rebuild the site for production.

## Deploy (not done yet)

**Frontend (Vercel):** root directory `frontend`, with files outside the root directory included
so `content/` is available. Set `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_SITE_URL`.

**Backend (Render web service):** keep the repository root as the root directory.

- Build: `pip install uv && cd backend && uv sync --no-dev`
- Start: `cd backend && uv run --no-dev uvicorn app.main:app --host 0.0.0.0 --port $PORT --no-proxy-headers`
- Set `GROQ_API_KEY` and `ALLOWED_ORIGINS` (your site's exact origin).
- Set `TRUSTED_PROXY_HOPS` after checking what Render sends in `X-Forwarded-For`. While it is 0,
  all visitors may share one rate limit.

A free Render service sleeps when idle and takes about a minute to wake; the chat says so.
Rate limits are held in memory and reset when the service restarts.

## Before publishing

- [ ] Add email, LinkedIn and résumé in `content/site.yaml`.
- [ ] Add design pieces.
- [ ] Add your own contribution, dates, outcomes and lessons for featured projects.
- [ ] Add dates for the Robotics Club, RoboMania and RoboWars.
- [ ] Decide whether the research project and capstone can be public.
- [ ] Add your degree year and graduation date.
- [ ] Run the model evaluation.

## Your photo

Save it as `frontend/public/rudra.jpg` (or `.jpeg`, `.png`, `.webp`). It appears in the opening
section automatically. Until then the opening shows the Engineer/Designer block diagram instead.

## Design balance

About 75% Neo-Brutalism (thick borders, hard shadows, flat colour, hover fills), 15% Y2K (sparkles,
chrome sphere, checkered pixel bar, tickers) and 10% Swiss (the underlying grid and type hierarchy).
