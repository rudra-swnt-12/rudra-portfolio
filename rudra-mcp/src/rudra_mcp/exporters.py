"""Generate every public artefact from the Corpus. Output is deterministic."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from . import __version__
from .graph import build_graph, build_jsonld
from .loader import Corpus, load_corpus
from .matching import STANDING_LIMITATIONS, build_index
from .reasoning import Reasoner
from .schema import CLASS_LABELS, CLASS_MEANING, CLASSES, SCHEMA_VERSION
from .text import normalize

JSON_DIR = "rudra"


def _json(data) -> str:
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"


def _evidence_json(corpus: Corpus) -> dict:
    out = []
    for e in corpus.evidence:
        permalink = None
        if e.repo and e.file_path and e.commit_sha:
            permalink = f"{e.repo}/blob/{e.commit_sha}/{e.file_path}"
        out.append({
            "id": e.id, "project_id": e.project, "claims": list(e.supports), "facts": list(e.facts),
            "evidence_type": e.type, "repository_url": e.repo, "file_path": e.file_path,
            "commit_sha": e.commit_sha, "permalink": permalink, "source_note": e.source_note,
            "description": e.description, "verification_status": e.status,
            "verification_method": e.method or None, "verified_at": e.reviewed_at,
            "limitations": list(e.limitations),
        })
    return {"schema_version": SCHEMA_VERSION, "evidence": out}


def _classification_legend() -> list[dict]:
    return [{"id": c, "label": CLASS_LABELS[c], "meaning": CLASS_MEANING[c]} for c in CLASSES]


def _projects_json(corpus: Corpus, rs: Reasoner) -> dict:
    out = []
    for p in corpus.projects:
        claims = []
        for a in rs.assessments.values():
            if p.slug in a.projects and a.classification in ("direct_evidence", "inferred") \
                    and a.type in ("capability", "technology"):
                claims.append({"entity": a.entity, "label": a.label, "type": a.type,
                               "classification": a.classification,
                               "evidence": [e for e in a.evidence if rs.evidence[e].project == p.slug]})
        claims.sort(key=lambda c: (c["type"] != "capability", c["classification"], c["label"]))
        evidenced = {c["entity"] for c in claims}
        declared = []
        for item in p.stack:
            eid = rs.alias.get(normalize(item))
            if eid is None or eid not in evidenced:
                declared.append(item)
        out.append({
            **p.model_dump(),
            "claims": claims,
            "declared_only": declared,
            "evidence": [e.id for e in corpus.evidence if e.project == p.slug],
        })
    return {"schema_version": SCHEMA_VERSION, "projects": out}


def _skills_json(corpus: Corpus, rs: Reasoner) -> dict:
    from .schema import CLASSES as order
    rank = {c: i for i, c in enumerate(order)}
    groups = []
    for g in corpus.skills:
        items = []
        for label in g["items"]:
            ents = rs.skill_entities(label)
            assessments = [rs.assessment(e) for e in ents]
            if assessments:
                best = min(assessments, key=lambda a: rank[a.classification])
                detail = best.to_dict()
                domains = [rs.entities[d].label for e in ents for d in rs.entities[e].domains]
                detail["areas"] = list(dict.fromkeys(domains))
                detail["entities"] = ents
            else:
                detail = {
                    "entity": None, "classification": "self_reported",
                    "classification_label": CLASS_LABELS["self_reported"], "evidence": [],
                    "projects": [], "rules": [], "limitations": ["Self-reported. No reviewed implementation evidence."],
                    "reasoning": ["Listed under skills. No project evidence has been reviewed."],
                    "related": [], "nearby": [], "also": [], "declared_in": [], "areas": [],
                    "entities": [],
                }
            items.append({"label": label, **{k: detail[k] for k in (
                "classification", "classification_label", "evidence", "projects", "rules",
                "reasoning", "limitations", "related", "also", "declared_in", "areas", "entities")}})
        groups.append({"group": g["group"], "items": items})
    return {"schema_version": SCHEMA_VERSION, "classes": _classification_legend(), "groups": groups}


def _capabilities_json(corpus: Corpus, rs: Reasoner) -> dict:
    caps, techs = [], []
    for e in corpus.entities.values():
        if e.type == "external":
            continue
        a = rs.assessment(e.id).to_dict()
        row = {"id": e.id, "label": e.label, "classification": a["classification"],
               "evidence": a["evidence"], "projects": a["projects"], "rules": a["rules"],
               "reasoning": a["reasoning"], "limitations": a["limitations"],
               "related": a["related"], "also": a["also"]}
        if e.type == "capability":
            caps.append({**row, "parent": e.parent, "aliases": list(e.aliases)})
        else:
            techs.append({**row, "kind": e.kind, "domains": list(e.domains)})
    return {"schema_version": SCHEMA_VERSION, "classes": _classification_legend(),
            "capabilities": caps, "technologies": techs,
            "rules": [{"id": r.id, "all_facts": r.all_facts, "yields": r.yields,
                       "explanation": r.explanation, "limitations": r.limitations}
                      for r in corpus.rules]}


def _llms(corpus: Corpus, rs: Reasoner, prefix: str) -> tuple[str, str]:
    name = corpus.profile["name"]
    base = f"{prefix}/{JSON_DIR}"
    short = [
        f"# {name}", "",
        f"> {corpus.profile['intro']}", "",
        "Everything here is generated from the portfolio's content files. Claims are classified by "
        "how well they are evidenced: direct evidence, inferred capability, transferable "
        "capability, self-reported, exploring, or not established. These are categories, not "
        "scores. Read the limitations before relying on any claim.", "",
        "## Structured data", "",
        f"- [Profile]({base}/profile.json)",
        f"- [Projects]({base}/projects.json)",
        f"- [Skills with evidence]({base}/skills.json)",
        f"- [Capabilities and technologies]({base}/capabilities.json)",
        f"- [Evidence records]({base}/evidence.json)",
        f"- [Experience]({base}/experience.json)",
        f"- [Knowledge graph]({base}/knowledge-graph.json)",
        f"- [schema.org JSON-LD]({base}/graph.jsonld)",
        f"- [Full text version]({prefix}/llms-full.txt)", "",
        "## Pages", "",
        f"- [Match a job description]({prefix}/intelligence/match)",
        f"- [Knowledge graph explorer]({prefix}/intelligence/graph)",
        f"- [Evidence explorer]({prefix}/intelligence/evidence)",
        f"- [Agent access (MCP)]({prefix}/intelligence/connect)", "",
    ]
    full = [f"# {name}", "", corpus.profile["headline"], "", corpus.profile["subline"], "",
            corpus.profile["intro"], "", "## How to read this", ""]
    for c in CLASSES:
        full.append(f"- {CLASS_LABELS[c]}: {CLASS_MEANING[c]}")
    full += ["", "Standing limitations:", ""] + [f"- {s}" for s in STANDING_LIMITATIONS]
    full += ["", "## Projects", ""]
    for p in corpus.projects:
        full += [f"### {p.name}", "", p.summary, "", f"- Status: {p.status or 'not stated'}",
                 f"- Repository: {p.repo}", f"- Stack (as declared): {', '.join(p.stack) or 'not stated'}"]
        for lim in p.limits:
            full.append(f"- Limit: {lim}")
        ev = [e for e in corpus.evidence if e.project == p.slug and e.status == "reviewed"]
        for e in ev:
            full.append(f"- Reviewed evidence ({e.id}): {e.description}")
        full.append("")
    full += ["## Skills and how well each is evidenced", ""]
    for g in corpus.skills:
        full.append(f"### {g['group']}")
        for label in g["items"]:
            ents = rs.skill_entities(label)
            if ents:
                best = min((rs.assessment(e) for e in ents), key=lambda a: CLASSES.index(a.classification))
                full.append(f"- {label}: {CLASS_LABELS[best.classification]}")
            else:
                full.append(f"- {label}: {CLASS_LABELS['self_reported']}")
        full.append("")
    full += ["## Experience", ""]
    for e in corpus.experience:
        full.append(f"- {e['title']}, {e['role']}" + (f" ({e['state']})" if e["state"] else ""))
    full.append("")
    return "\n".join(short) + "\n", "\n".join(full) + "\n"


def render(corpus: Corpus, site_url: str = "", mcp_description: dict | None = None) -> dict[str, str]:
    """Return {relative path: text} for every generated file, except the manifest."""
    rs = Reasoner(corpus)
    prefix = site_url.rstrip("/")
    contact = {k: v for k, v in corpus.contact.items() if v}
    files: dict[str, str] = {}
    files[f"{JSON_DIR}/profile.json"] = _json({
        "schema_version": SCHEMA_VERSION,
        "person": {**{k: corpus.profile[k] for k in ("name", "headline", "subline", "intro")},
                   "about": corpus.profile["about"], "contact": contact},
        "classes": _classification_legend(), "standing_limitations": STANDING_LIMITATIONS,
    })
    files[f"{JSON_DIR}/projects.json"] = _json(_projects_json(corpus, rs))
    files[f"{JSON_DIR}/skills.json"] = _json(_skills_json(corpus, rs))
    files[f"{JSON_DIR}/capabilities.json"] = _json(_capabilities_json(corpus, rs))
    files[f"{JSON_DIR}/evidence.json"] = _json(_evidence_json(corpus))
    files[f"{JSON_DIR}/experience.json"] = _json({"schema_version": SCHEMA_VERSION,
                                                  "experience": corpus.experience})
    files[f"{JSON_DIR}/research.json"] = _json({"schema_version": SCHEMA_VERSION,
                                                "research": corpus.exploring})
    files[f"{JSON_DIR}/design.json"] = _json({"schema_version": SCHEMA_VERSION,
                                              "pieces": corpus.design})
    files[f"{JSON_DIR}/knowledge-graph.json"] = _json(build_graph(corpus, rs))
    files[f"{JSON_DIR}/graph.jsonld"] = _json(build_jsonld(corpus, rs))
    files[f"{JSON_DIR}/matcher-index.json"] = json.dumps(
        build_index(corpus, rs), ensure_ascii=False, separators=(",", ":")) + "\n"
    if mcp_description is not None:
        files[f"{JSON_DIR}/mcp.json"] = _json(mcp_description)
    short, full = _llms(corpus, rs, prefix)
    files["llms.txt"] = short
    files["llms-full.txt"] = full
    return files


def manifest(corpus: Corpus, files: dict[str, str], generated_at: str | None = None) -> str:
    return _json({
        "schema_version": SCHEMA_VERSION,
        "generator": f"rudra-mcp {__version__}",
        "content_sha256": corpus.content_sha256,
        "generated_at": generated_at or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dropped_private_items": corpus.dropped,
        "files": {k: hashlib.sha256(v.encode("utf8")).hexdigest() for k, v in sorted(files.items())},
    })


def build(content_dir, out_dir, site_url: str = "", mcp_description: dict | None = None) -> list[str]:
    """Write all artefacts. Returns the list of changed files."""
    corpus = load_corpus(content_dir)
    files = render(corpus, site_url, mcp_description)
    out = Path(out_dir)
    changed = []
    for rel, text in files.items():
        path = out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_text(encoding="utf8") != text:
            path.write_text(text, encoding="utf8")
            changed.append(rel)
    mpath = out / JSON_DIR / "manifest.json"
    old_generated = None
    if mpath.exists():
        old_generated = json.loads(mpath.read_text(encoding="utf8")).get("generated_at")
    new = manifest(corpus, files, old_generated if not changed else None)
    if not mpath.exists() or mpath.read_text(encoding="utf8") != new:
        mpath.write_text(new, encoding="utf8")
        changed.append(f"{JSON_DIR}/manifest.json")
    return changed


def check(content_dir, out_dir, site_url: str = "", mcp_description: dict | None = None) -> list[str]:
    """Names of artefacts that are missing or out of date. Empty means everything is fresh."""
    corpus = load_corpus(content_dir)
    files = render(corpus, site_url, mcp_description)
    out = Path(out_dir)
    stale = [rel for rel, text in files.items()
             if not (out / rel).exists() or (out / rel).read_text(encoding="utf8") != text]
    mpath = out / JSON_DIR / "manifest.json"
    if not mpath.exists():
        stale.append(f"{JSON_DIR}/manifest.json")
    elif json.loads(mpath.read_text(encoding="utf8")).get("content_sha256") != corpus.content_sha256:
        stale.append(f"{JSON_DIR}/manifest.json")
    return stale
