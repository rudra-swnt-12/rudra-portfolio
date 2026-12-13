"""Load, validate and filter content.

This is the ONE place where public/private is decided. Everything downstream (graph, reasoning,
exports, matcher, MCP) receives a `Corpus` that only holds public data.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from pydantic import ValidationError

from .schema import (
    DesignFile,
    EvidenceFile,
    ProjectsFile,
    SiteFile,
    SiteProject,
    Vocabulary,
)
from .text import normalize, slug


class ContentError(Exception):
    """Content is invalid. The message says which file and what to fix."""


@dataclass(frozen=True)
class Entity:
    id: str
    label: str
    type: str  # capability | technology | external
    kind: str
    aliases: tuple[str, ...] = ()
    parent: str | None = None
    domains: tuple[str, ...] = ()
    related: tuple[str, ...] = ()
    jd: bool = True


@dataclass(frozen=True)
class Evidence:
    id: str
    project: str | None
    type: str
    facts: tuple[str, ...]
    supports: tuple[str, ...]
    description: str
    status: str  # reviewed | pending_review | self_reported | exploring
    origin: str  # curated | experience | design | exploring
    method: str = ""
    reviewed_at: str | None = None
    file_path: str | None = None
    commit_sha: str | None = None
    source_note: str | None = None
    repo: str | None = None
    limitations: tuple[str, ...] = ()


@dataclass
class Corpus:
    profile: dict
    contact: dict
    projects: list[SiteProject]
    experience: list[dict]
    exploring: list[dict]
    design: list[dict]
    skills: list[dict]
    entities: dict[str, Entity]
    rules: list
    skill_map: dict[str, list[str]]
    evidence: list[Evidence]
    content_sha256: str
    dropped: dict[str, int] = field(default_factory=dict)

    def project(self, slug_: str) -> SiteProject | None:
        return next((p for p in self.projects if p.slug == slug_), None)


def _read(path: Path):
    try:
        return yaml.safe_load(path.read_text(encoding="utf8"))
    except FileNotFoundError as e:
        raise ContentError(f"Missing content file: {path}") from e
    except yaml.YAMLError as e:
        raise ContentError(f"{path.name} is not valid YAML: {e}") from e


def _validate(model, data, name: str):
    try:
        return model.model_validate(data)
    except ValidationError as e:
        lines = [f"  {'.'.join(str(p) for p in err['loc'])}: {err['msg']}" for err in e.errors()[:8]]
        raise ContentError(f"{name} is invalid:\n" + "\n".join(lines)) from e


def _build_entities(vocab: Vocabulary) -> dict[str, Entity]:
    entities: dict[str, Entity] = {}

    def add(e: Entity, where: str):
        if e.id in entities:
            raise ContentError(f"capabilities.yaml: duplicate id '{e.id}' ({where})")
        entities[e.id] = e

    for c in vocab.capabilities:
        add(Entity(c.id, c.label, "capability", "capability", tuple(c.aliases), c.parent,
                   (), tuple(c.related)), "capability")
    for t in vocab.technologies:
        add(Entity(t.id, t.label, "technology", t.kind, tuple(t.aliases), None,
                   tuple(t.domains), tuple(t.related), t.jd), "technology")
    for t in vocab.external:
        add(Entity(t.id, t.label, "external", t.kind, tuple(t.aliases), None,
                   tuple(t.domains), tuple(t.related), t.jd), "external")

    for e in entities.values():
        for ref, what in [(e.parent, "parent"), *[(d, "domain") for d in e.domains],
                          *[(r, "related") for r in e.related]]:
            if ref is not None and ref not in entities:
                raise ContentError(f"capabilities.yaml: '{e.id}' has unknown {what} '{ref}'")
        for d in e.domains:
            if entities[d].type != "capability":
                raise ContentError(f"capabilities.yaml: '{e.id}' domain '{d}' is not a capability")
        seen, cur = {e.id}, e.parent
        while cur:
            if cur in seen:
                raise ContentError(f"capabilities.yaml: parent cycle at '{cur}'")
            seen.add(cur)
            cur = entities[cur].parent
    return entities


def alias_table(entities: dict[str, Entity]) -> dict[str, str]:
    """Normalised label or alias -> entity id. Collisions are content errors."""
    table: dict[str, str] = {}
    for e in entities.values():
        for raw in (e.label, *e.aliases):
            key = normalize(raw)
            if table.get(key, e.id) != e.id:
                raise ContentError(
                    f"capabilities.yaml: '{raw}' names both '{table[key]}' and '{e.id}'")
            table[key] = e.id
    return table


def load_corpus(content_dir: str | Path) -> Corpus:
    root = Path(content_dir)
    raw = {n: _read(root / n) for n in
           ("site.yaml", "projects.yaml", "design.yaml", "capabilities.yaml", "evidence.yaml")}
    site = _validate(SiteFile, raw["site.yaml"], "site.yaml")
    all_projects = _validate(ProjectsFile, raw["projects.yaml"], "projects.yaml").projects
    design = _validate(DesignFile, raw["design.yaml"], "design.yaml")
    vocab = _validate(Vocabulary, raw["capabilities.yaml"], "capabilities.yaml")
    evfile = _validate(EvidenceFile, raw["evidence.yaml"], "evidence.yaml")

    digest = hashlib.sha256()
    for n in sorted(raw):
        digest.update((root / n).read_bytes())

    entities = _build_entities(vocab)
    aliases = alias_table(entities)
    dropped = {"projects": 0, "evidence": 0, "experience": 0, "exploring": 0, "design": 0}

    by_slug = {p.slug: p for p in all_projects}
    if len(by_slug) != len(all_projects):
        raise ContentError("projects.yaml: duplicate project slug")
    projects = [p for p in all_projects if p.public]
    dropped["projects"] = len(all_projects) - len(projects)
    public_slugs = {p.slug for p in projects}
    for p in projects:
        p.related = [r for r in p.related if r in public_slugs]

    experience = [e.model_dump() for e in site.experience if e.public]
    dropped["experience"] = len(site.experience) - len(experience)
    for e in experience:
        e["id"] = f"exp-{slug(e['title'])}-{slug(e['role'])}"
    exploring = [e.model_dump() for e in site.exploring if e.public]
    dropped["exploring"] = len(site.exploring) - len(exploring)
    for e in exploring:
        e["id"] = f"research-{slug(e['title'])}"
    pieces = [d.model_dump() for d in design.pieces if d.public]
    dropped["design"] = len(design.pieces) - len(pieces)
    for d in pieces:
        d["id"] = f"design-{slug(d['title'])}"

    def check_entities(ids: list[str], where: str):
        for i in ids:
            if i not in entities:
                raise ContentError(f"evidence.yaml: {where} supports unknown entity '{i}'")

    evidence: list[Evidence] = []
    seen_ids: set[str] = set()

    def push(ev: Evidence):
        if ev.id in seen_ids:
            raise ContentError(f"evidence.yaml: duplicate evidence id '{ev.id}'")
        seen_ids.add(ev.id)
        evidence.append(ev)

    for r in evfile.evidence:
        check_entities(r.supports, r.id)
        if r.project is not None and r.project not in by_slug:
            raise ContentError(f"evidence.yaml: {r.id} refers to unknown project '{r.project}'")
        reviewed_at = r.reviewed_at or evfile.defaults.get("reviewed_at")
        if r.status == "reviewed" and not reviewed_at:
            raise ContentError(f"evidence.yaml: {r.id} is reviewed but has no reviewed_at date")
        if r.project is not None and r.project not in public_slugs:
            dropped["evidence"] += 1
            continue
        push(Evidence(
            id=r.id, project=r.project, type=r.type, facts=tuple(r.facts),
            supports=tuple(r.supports), description=r.description, status=r.status,
            origin="curated", method=r.method, reviewed_at=reviewed_at if r.status == "reviewed" else None,
            file_path=r.file_path, commit_sha=r.commit_sha, source_note=r.source_note,
            repo=by_slug[r.project].repo if r.project else None,
            limitations=tuple(r.limitations),
        ))

    exp_keys = {f"{e.title} | {e.role}": e for e in site.experience}
    for r in evfile.experience_evidence:
        check_entities(r.supports, r.id)
        match = exp_keys.get(r.experience)
        if match is None:
            raise ContentError(f"evidence.yaml: {r.id} refers to unknown experience '{r.experience}'")
        if not match.public:
            dropped["evidence"] += 1
            continue
        push(Evidence(
            id=r.id, project=None, type="documentation", facts=(), supports=tuple(r.supports),
            description=r.description, status="self_reported", origin="experience",
            source_note=f"Experience: {r.experience}", limitations=tuple(r.limitations),
        ))

    titles = {e.title: e for e in site.exploring}
    for r in evfile.exploring_map:
        check_entities(r.supports, f"exploring '{r.title}'")
        match = titles.get(r.title)
        if match is None:
            raise ContentError(f"evidence.yaml: exploring_map has unknown title '{r.title}'")
        if not match.public:
            continue
        push(Evidence(
            id=f"ev-exploring-{slug(r.title)}", project=None, type="documentation", facts=(),
            supports=tuple(r.supports), description=f"{match.stage}: {match.body}",
            status="exploring", origin="exploring", source_note=f"Currently exploring: {r.title}",
        ))

    for d in pieces:
        ids = ["graphic-design", "visual-communication"]
        for tool in d["tools"]:
            hit = aliases.get(normalize(tool))
            if hit and hit not in ids:
                ids.append(hit)
        push(Evidence(
            id=f"ev-{d['id']}", project=None, type="design_artifact", facts=(),
            supports=tuple(ids), description=f"{d['title']} ({d['year']}). {d['brief']}",
            status="reviewed", origin="design", method="published_artefact",
            reviewed_at=d["year"], source_note=f"Design piece shown on this site: {d['title']}",
            limitations=(),
        ))

    skill_map = {k: v for k, v in vocab.skill_map.items()}
    for k, v in skill_map.items():
        check_entities(v, f"skill_map '{k}'")
    for rule in vocab.rules:
        check_entities(rule.yields, rule.id)

    return Corpus(
        profile=site.profile.model_dump(), contact=site.contact.model_dump(),
        projects=projects, experience=experience, exploring=exploring, design=pieces,
        skills=[g.model_dump() for g in site.skills], entities=entities, rules=vocab.rules,
        skill_map=skill_map, evidence=evidence, content_sha256=digest.hexdigest(),
        dropped=dropped,
    )
