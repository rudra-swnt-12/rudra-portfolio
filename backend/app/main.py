import json

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

from .config import Settings
from .llm import LLM, GroqLLM, LLMError
from .prompt import build_messages
from .rate_limit import RateLimiter
from .retrieval import Index, load_content
from .schemas import ChatRequest


class BodyLimit:
    """Reject oversized request bodies, including ones sent without Content-Length."""

    def __init__(self, app, limit: int):
        self.app, self.limit = app, limit

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST":
            return await self.app(scope, receive, send)
        body, more = b"", True
        while more:
            message = await receive()
            if message["type"] != "http.request":
                return
            body += message.get("body", b"")
            more = message.get("more_body", False)
            if len(body) > self.limit:
                return await JSONResponse({"code": "too_large"}, 413)(scope, receive, send)
        replayed = False

        async def replay():
            nonlocal replayed
            if replayed:
                return await receive()
            replayed = True
            return {"type": "http.request", "body": body, "more_body": False}

        await self.app(scope, replay, send)


def client_ip(request: Request, hops: int) -> str:
    forwarded = [p.strip() for p in request.headers.get("x-forwarded-for", "").split(",") if p]
    if hops and len(forwarded) >= hops:
        return forwarded[-hops]
    return request.client.host if request.client else "unknown"


def sse(event: str, data) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def create_app(settings: Settings | None = None, llm: LLM | None = None) -> FastAPI:
    settings = settings or Settings()
    summary, chunks = load_content(settings.content_dir)
    index = Index(chunks)
    limiter = RateLimiter(
        settings.per_ip_per_minute, settings.per_ip_per_day, settings.global_per_day
    )
    model = llm or (GroqLLM(settings) if settings.groq_api_key else None)

    app = FastAPI(title="Portfolio chat API", docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(BodyLimit, limit=settings.max_body_bytes)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    def guard(request: Request) -> str | None:
        return limiter.check(client_ip(request, settings.trusted_proxy_hops))

    @app.get("/api/health")
    def health():
        return {"status": "ok", "chat": model is not None}

    @app.post("/api/chat")
    def chat(body: ChatRequest, refused: str | None = Depends(guard)):
        if model is None:
            return JSONResponse({"code": "unavailable"}, 503)
        if refused:
            return JSONResponse({"code": refused}, 429)
        previous = next((t.content for t in reversed(body.history) if t.role == "user"), "")
        found = index.search(f"{body.message} {previous}", body.project)
        messages, sources = build_messages(summary, found, body.history, body.message)

        async def events():
            try:
                async for text in model.stream(messages):
                    yield sse("token", {"text": text})
                yield sse("sources", sources)
                yield sse("done", {})
            except LLMError as exc:
                yield sse("error", {"code": exc.code})

        return StreamingResponse(
            events(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
        )

    return app


app = create_app()
