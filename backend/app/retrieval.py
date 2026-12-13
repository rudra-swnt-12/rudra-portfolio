"""Load public content, split it into chunks and rank them with BM25."""

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import yaml

STOP = frozenset(
    "a an and are as at be by did do does for from has have he his how i in is it of on or "
    "rudra sawant tell me about that the this to was what when where which who why with you".split()
)


@dataclass(frozen=True)
class Chunk:
    text: str
    title: str
    url: str
    slug: str = ""


def tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9+#]+", text.lower().replace("e-yantra", "eyantra"))
    return [w.rstrip("s") if len(w) > 3 else w for w in words if w not in STOP]


def _read(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _public(items):
    return [i for i in items or [] if i.get("public") is True]


def load_content(content_dir: Path) -> tuple[str, list[Chunk]]:
    site = _read(content_dir / "site.yaml")
    projects = _public(_read(content_dir / "projects.yaml").get("projects"))
    pieces = _public(_read(content_dir / "design.yaml").get("pieces"))
    profile = site["profile"]
    summary = f"{profile['name']}: {profile['intro']}"
    chunks: list[Chunk] = []

    for part in profile.get("about", []):
        chunks.append(Chunk(f"About. {part['title']}: {part['body']}", "About", "/#about"))
    for group in site.get("skills", []):
        text = f"Skills, {group['group']} (experience, not equal mastery): "
        chunks.append(Chunk(text + ", ".join(group["items"]), "Skills", "/#skills"))
    for item in _public(site.get("experience")):
        text = (
            f"Experience: {item['title']}. Role: {item['role']}. Type: {item['kind']}. "
            f"When: {item.get('when') or 'not stated'}. "
            f"Status: {item.get('state') or 'not stated'}. "
            + " ".join(item["points"])
        )
        chunks.append(Chunk(text, item["title"], "/#experience"))
    for item in _public(site.get("exploring")):
        text = f"Currently exploring ({item['stage']}): {item['title']}. {item['body']}"
        chunks.append(Chunk(text, "Currently exploring", "/#exploring"))

    for p in projects:
        detail = p["tier"] in ("featured", "lineage")
        url = f"/work/{p['slug']}" if detail else p["repo"]
        head = f"Project {p['name']} ({p['category']}, status: {p.get('status', 'not stated')})"

        def add(label: str, body: str, p=p, head=head, url=url):
            chunks.append(Chunk(f"{head}. {label}: {body}", p["name"], url, p["slug"]))

        add("Summary", p["summary"] + " Stack: " + ", ".join(p.get("stack", [])))
        if detail:
            add("Problem and approach", f"{p['problem']} {p['approach']}")
            add("Pipeline", " -> ".join(p["flow"]))
            add("Implemented in code", " ".join(p["implemented"]))
            if p.get("challenges"):
                add("Challenges", " ".join(p["challenges"]))
            add("Limitations", " ".join(p["limits"]))

    names = ", ".join(p["name"] for p in projects)
    chunks.append(Chunk(f"List of all projects: {names}", "Projects", "/#work"))
    for piece in pieces:
        text = (
            f"Visual design piece: {piece['title']} ({piece.get('year', '')}). "
            f"{piece['brief']} Role: {piece['role']}."
        )
        chunks.append(Chunk(text, piece["title"], "/#work"))
    return summary, chunks


class Index:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        # The title is counted twice so that naming a project ranks its chunks first.
        self.docs = [Counter(tokens(f"{c.title} {c.title} {c.text}")) for c in chunks]
        self.avg = sum(sum(d.values()) for d in self.docs) / max(len(self.docs), 1)
        df = Counter(term for d in self.docs for term in d)
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, query: str, project: str | None = None, limit: int = 8) -> list[Chunk]:
        terms = tokens(query)
        scored = []
        for chunk, doc in zip(self.chunks, self.docs, strict=True):
            length = sum(doc.values())
            score = 0.0
            for t in terms:
                if doc[t]:
                    norm = self.k1 * (1 - self.b + self.b * length / self.avg)
                    score += self.idf[t] * doc[t] * (self.k1 + 1) / (doc[t] + norm)
            if project and chunk.slug == project:
                score += 5.0
            if score > 0:
                scored.append((score, chunk))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [chunk for _, chunk in scored[:limit]]
