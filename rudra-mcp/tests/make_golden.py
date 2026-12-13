"""Regenerate tests/fixtures/golden.json. Run after changing content or matching rules."""
import json
from pathlib import Path

from rudra_mcp.loader import load_corpus
from rudra_mcp.matching import build_index, match
from rudra_mcp.reasoning import Reasoner

here = Path(__file__).parent
corpus = load_corpus(here.parents[1] / "content")
idx = build_index(corpus, Reasoner(corpus))
cases = json.loads((here / "fixtures/jd_cases.json").read_text())
golden = {k: match(v, idx) for k, v in cases.items()}
(here / "fixtures/golden.json").write_text(json.dumps(golden, indent=1, ensure_ascii=False) + "\n")
print("wrote", len(golden), "cases")
