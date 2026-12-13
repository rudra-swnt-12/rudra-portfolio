"""Deterministic candidate-evidence extraction.

Produces CANDIDATES only. Nothing here is published. A person reads the candidate, checks the
source and then writes a reviewed record in content/evidence.yaml. Failure to scan a repository
never touches reviewed records.
"""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

from .loader import load_corpus
from .reasoning import Reasoner
from .text import normalize

# Explicit mapping from import or package names to technology ids.
IMPORT_MAP = {
    "cv2": "opencv", "opencv-python": "opencv", "sklearn": "scikit-learn", "scikit-learn": "scikit-learn",
    "torch": "pytorch", "tensorflow": "tensorflow", "keras": "keras", "confluent_kafka": "apache-kafka",
    "kafka": "apache-kafka", "pymilvus": "milvus", "tritonclient": "nvidia-triton",
    "langgraph": "langgraph", "langchain": "langchain", "llama_index": "llamaindex", "fastapi": "fastapi",
    "mlx": "apple-mlx", "mlx_lm": "apple-mlx", "ultralytics": "ultralytics", "transformers": "transformers",
    "bitsandbytes": "bitsandbytes", "typer": "typer", "rich": "rich", "git": "gitpython",
    "fastmcp": "fastmcp", "mcp": "fastmcp", "ollama": "ollama", "groq": "groq", "pandas": "pandas",
    "numpy": "numpy", "sdv": "sdv", "ctgan": "ctgan", "pgvector": "pgvector", "psycopg2": "postgresql",
    "onnx": "onnx", "websockets": "websockets", "supabase": "supabase",
}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".next"}
MAX_FILES = 400


def _py_imports(root: Path):
    for path in sorted(root.rglob("*.py"))[:MAX_FILES]:
        if SKIP_DIRS & set(path.parts):
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf8", errors="ignore"))
        except (SyntaxError, ValueError):
            continue
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                names = [node.module.split(".")[0]]
            for n in names:
                if n in IMPORT_MAP:
                    yield IMPORT_MAP[n], str(path.relative_to(root)), "import"


def _manifest_deps(root: Path):
    for name in ("requirements.txt", "pyproject.toml", "package.json"):
        f = root / name
        if not f.exists():
            continue
        text = f.read_text(encoding="utf8", errors="ignore").lower()
        for token in set(re.findall(r"[a-z0-9_.\-]+", text)):
            if token in IMPORT_MAP:
                yield IMPORT_MAP[token], name, "dependency_manifest"


def candidates(content_dir, repos: dict[str, str]) -> dict:
    corpus = load_corpus(content_dir)
    rs = Reasoner(corpus)
    out = []
    for p in corpus.projects:
        for item in p.stack:
            eid = rs.alias.get(normalize(item))
            if eid and not any(e.project == p.slug for e in rs._direct.get(eid, [])):
                out.append({"project": p.slug, "entity": eid, "basis": "declared in stack list",
                            "file_path": None, "status": "pending_review"})
    for slug_, path in repos.items():
        root = Path(path)
        if not root.is_dir() or corpus.project(slug_) is None:
            out.append({"project": slug_, "error": "repository path or project slug not found"})
            continue
        seen = set()
        for eid, file, basis in [*_manifest_deps(root), *_py_imports(root)]:
            if (eid, file) not in seen:
                seen.add((eid, file))
                out.append({"project": slug_, "entity": eid, "basis": basis, "file_path": file,
                            "status": "pending_review"})
    return {"note": "Candidates only. Read the source, then write a reviewed record in evidence.yaml.",
            "count": len(out), "candidates": out}


if __name__ == "__main__":
    print(json.dumps(candidates("../content", {}), indent=1)[:600])
