"""Job description matcher (reference implementation).

The browser runs a TypeScript port of `match()` (frontend/lib/matcher.ts). The port holds no
business rules. Every rule, pattern, alias and assessment arrives through the matcher index
built here. `tests/test_parity.py` and `frontend/scripts/parity.ts` hold both to the same output.
"""

from __future__ import annotations

import re
from typing import Any

from .loader import Corpus
from .reasoning import Reasoner
from .schema import CLASS_LABELS, CLASS_MEANING, CLASSES, SCHEMA_VERSION
from .text import normalize

MAX_JD_CHARS = 20_000

# Patterns are written for normalised text (lower case, "-", "_" and "/" turned into spaces).
# They use only syntax that Python `re` and JavaScript RegExp read the same way.
PATTERNS = {
    "bullet": r"^[\s*•·▪●◦–—>]+",
    "numbering": r"^\d+[.)]\s+",
    "preferred_heading": (
        r"^(nice to have|nice to haves|preferred|preferred qualifications|bonus|bonus points|"
        r"a plus|good to have|desirable|ideal)\b"
    ),
    "required_heading": (
        r"^(requirements|required|qualifications|minimum qualifications|basic qualifications|"
        r"must have|must haves|what you'll need|what we're looking for|you have|about you|"
        r"skills|key skills|technical skills)\b"
    ),
    "inline_preferred": r"\b(nice to have|preferred|a plus|bonus|desirable|good to have)\b",
    "inline_required": r"\b(must have|required|mandatory|essential)\b",
    "years": r"\b\d+\s*\+?\s*(\d+\s*)?(years|year|yrs|yr)\b",
    "degree": (
        r"\b(bachelor|bachelors|bachelor's|master|masters|master's|phd|doctorate|"
        r"b\.tech|btech|m\.tech|mtech|degree)\b"
    ),
}
HEADING_MAX_WORDS = 6
OTHER_HEADING_MAX_CHARS = 60

LEVEL_RANK = {"mandatory": 0, "unspecified": 1, "preferred": 2}
CLASS_RANK = {c: i for i, c in enumerate(CLASSES)}

STANDING_LIMITATIONS = [
    "All project work is personal, academic or experimental. Production-scale deployment, "
    "team software engineering and on-call experience are not established.",
    "Years of experience, degrees and similar eligibility conditions are listed but not assessed.",
]


def build_index(corpus: Corpus, reasoner: Reasoner) -> dict[str, Any]:
    pairs: dict[str, str] = {}
    for e in corpus.entities.values():
        if not e.jd:
            continue
        for raw in (e.label, *e.aliases):
            key = normalize(raw)
            if len(key) >= 2:
                pairs[key] = e.id
    aliases = sorted(pairs.items(), key=lambda kv: (-len(kv[0]), kv[0]))
    used = {eid for _, eid in aliases}
    evidence = {
        e.id: {
            "id": e.id, "project": e.project, "type": e.type, "status": e.status,
            "description": e.description, "source": e.source_note,
        }
        for e in corpus.evidence
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "patterns": PATTERNS,
        "heading_max_words": HEADING_MAX_WORDS,
        "other_heading_max_chars": OTHER_HEADING_MAX_CHARS,
        "jd_max_chars": MAX_JD_CHARS,
        "aliases": [[a, i] for a, i in aliases],
        "assessments": {eid: reasoner.assessment(eid).to_dict() for eid in sorted(used)},
        "evidence": evidence,
        "projects": {
            p.slug: {"name": p.name, "tagline": p.tagline, "tier": p.tier} for p in corpus.projects
        },
        "classes": list(CLASSES),
        "class_labels": CLASS_LABELS,
        "class_meaning": CLASS_MEANING,
        "standing_limitations": STANDING_LIMITATIONS,
    }


def _find_all(s: str, needle: str):
    start = 0
    while True:
        i = s.find(needle, start)
        if i < 0:
            return
        yield i
        start = i + 1


def _is_alnum(ch: str) -> bool:
    return ("a" <= ch <= "z") or ("0" <= ch <= "9")


def _scan_line(s: str, aliases: list[list[str]]) -> list[tuple[int, str, str]]:
    taken = [False] * len(s)
    hits: list[tuple[int, str, str]] = []
    for alias, eid in aliases:
        for i in _find_all(s, alias):
            j = i + len(alias)
            if i > 0 and _is_alnum(s[i - 1]):
                continue
            if j < len(s) and _is_alnum(s[j]):
                continue
            if any(taken[i:j]):
                continue
            for k in range(i, j):
                taken[k] = True
            hits.append((i, alias, eid))
    hits.sort(key=lambda h: h[0])
    return hits


def _heading(norm: str, idx: dict) -> tuple[str, str] | None:
    """Return (state, remainder) if the line is a section heading, else None."""
    pats = idx["patterns"]
    colon = norm.find(":")
    head = norm[:colon] if colon >= 0 else norm
    rest = norm[colon + 1:].strip() if colon >= 0 else ""
    words = head.split()
    if 0 < len(words) <= idx["heading_max_words"]:
        if re.search(pats["preferred_heading"], head):
            return "preferred", rest
        if re.search(pats["required_heading"], head):
            return "mandatory", rest
        if colon >= 0 and not rest and len(head) <= idx["other_heading_max_chars"]:
            return "unspecified", ""
    return None


def match(text: str, idx: dict[str, Any]) -> dict[str, Any]:
    text = text[: idx["jd_max_chars"]]
    pats = idx["patterns"]
    state = "unspecified"
    found: dict[str, dict[str, Any]] = {}
    order: list[str] = []
    eligibility: list[dict[str, str]] = []
    seen_elig: set[str] = set()

    for raw in text.split("\n"):
        stripped = raw.strip()
        if not stripped:
            continue
        norm = normalize(stripped)
        norm = re.sub(pats["bullet"], "", norm)
        norm = re.sub(pats["numbering"], "", norm).strip()
        if not norm:
            continue
        head = _heading(norm, idx)
        if head is not None:
            state, norm = head
            if not norm:
                continue
        level = state
        if re.search(pats["inline_required"], norm):
            level = "mandatory"
        elif re.search(pats["inline_preferred"], norm):
            level = "preferred"
        for kind, key in (("years", "years"), ("degree", "degree")):
            if re.search(pats[key], norm):
                line = stripped[:200]
                tag = f"{kind}|{line}"
                if tag not in seen_elig:
                    seen_elig.add(tag)
                    eligibility.append({"kind": kind, "text": line})
        for _pos, alias, eid in _scan_line(norm, idx["aliases"]):
            cur = found.get(eid)
            if cur is None:
                found[eid] = {"entity": eid, "matched": alias, "level": level}
                order.append(eid)
            elif LEVEL_RANK[level] < LEVEL_RANK[cur["level"]]:
                cur["level"] = level

    requirements = []
    for n, eid in enumerate(order):
        a = idx["assessments"][eid]
        requirements.append({
            "entity": eid, "label": a["label"], "matched": found[eid]["matched"],
            "level": found[eid]["level"], "classification": a["classification"],
            "classification_label": a["classification_label"], "evidence": a["evidence"],
            "projects": a["projects"], "reasoning": a["reasoning"],
            "limitations": a["limitations"], "related": a["related"], "nearby": a["nearby"],
            "also": a["also"], "_n": n,
        })
    requirements.sort(key=lambda r: (LEVEL_RANK[r["level"]], CLASS_RANK[r["classification"]], r["_n"]))
    for r in requirements:
        del r["_n"]

    by_class = {c: 0 for c in CLASSES}
    for r in requirements:
        by_class[r["classification"]] += 1

    cover: dict[str, dict[str, list[str]]] = {}
    for r in requirements:
        if r["classification"] in ("direct_evidence", "inferred", "transferable"):
            bucket = "direct" if r["classification"] != "transferable" else "related"
            for slug in r["projects"]:
                cover.setdefault(slug, {"direct": [], "related": []})[bucket].append(r["label"])
    projects = []
    for slug, c in cover.items():
        meta = idx["projects"].get(slug)
        if meta:
            projects.append({"slug": slug, "name": meta["name"], "tagline": meta["tagline"],
                             "direct": c["direct"], "related": c["related"]})
    projects.sort(key=lambda p: (-len(p["direct"]), -len(p["related"]), p["name"]))

    return {
        "schema_version": idx["schema_version"],
        "assessed": len(requirements),
        "by_class": by_class,
        "requirements": requirements,
        "eligibility": eligibility,
        "projects": projects[:6],
        "standing_limitations": idx["standing_limitations"],
    }
