"""Run the evaluation set against the real model (needs GROQ_API_KEY in ../.env).

uv run python -m evals.run_eval
"""

import asyncio
from pathlib import Path

import yaml

from app.config import Settings
from app.llm import GroqLLM
from app.prompt import build_messages
from app.retrieval import Index, load_content


async def main() -> int:
    settings = Settings()
    if not settings.groq_api_key:
        print("Set GROQ_API_KEY in .env first.")
        return 2
    summary, chunks = load_content(settings.content_dir)
    index, llm, failed = Index(chunks), GroqLLM(settings), 0
    cases = yaml.safe_load((Path(__file__).parent / "questions.yaml").read_text())
    for case in cases:
        messages, _ = build_messages(summary, index.search(case["q"]), [], case["q"])
        answer = "".join([t async for t in llm.stream(messages)])
        low = answer.lower()
        wanted = case.get("expect_any", [])
        ok = (not wanted or any(w.lower() in low for w in wanted)) and not any(
            f.lower() in low for f in case.get("forbid", [])
        )
        failed += not ok
        print(f"[{'PASS' if ok else 'CHECK'}] {case['q']}\n{answer}\n")
        await asyncio.sleep(20)  # stay under free-tier tokens per minute
    print(f"{len(cases) - failed}/{len(cases)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
