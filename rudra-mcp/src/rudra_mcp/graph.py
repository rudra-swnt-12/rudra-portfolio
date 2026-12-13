"""Typed professional knowledge graph. Built from the Corpus and Reasoner, never hand-edited."""

from __future__ import annotations

from .loader import Corpus
from .reasoning import Reasoner
from .schema import SCHEMA_VERSION
from .text import normalize

NODE_TYPES = ["person", "project", "technology", "capability", "evidence", "experience",
              "research", "design", "repository"]
EDGE_TYPES = {
    "developed": "Person developed Project",
    "participatedIn": "Person participatedIn Experience",
    "explores": "Person explores Research",
    "created": "Person created DesignArtifact",
    "uses": "Project uses Technology (basis: evidenced or declared)",
    "demonstrates": "Project or Experience demonstrates Capability (basis: evidenced, inferred or self_reported)",
    "hasEvidence": "Project hasEvidence Evidence",
    "supportedBy": "Capability or Technology supportedBy Evidence",
    "originatesFrom": "Evidence originatesFrom Repository",
    "relatedTo": "Entities that are related (projects, capabilities, technologies)",
    "specializes": "Capability specializes Capability",
    "belongsTo": "Technology belongsTo Domain",
    "investigates": "Research investigates Capability",
}


def person_id() -> str:
    return "person:self"


def build_graph(corpus: Corpus, rs: Reasoner) -> dict:
    nodes: dict[str, dict] = {}
    edges: list[dict] = []
    seen_edges: set[tuple] = set()

    def node(nid: str, ntype: str, label: str, **extra):
        nodes[nid] = {"id": nid, "type": ntype, "label": label, **{k: v for k, v in extra.items() if v is not None}}

    def edge(src: str, dst: str, etype: str, **extra):
        key = (src, dst, etype)
        if src in nodes and dst in nodes and key not in seen_edges and src != dst:
            seen_edges.add(key)
            edges.append({"source": src, "target": dst, "type": etype, **extra})

    node(person_id(), "person", corpus.profile["name"], summary=corpus.profile["intro"])

    for p in corpus.projects:
        node(f"project:{p.slug}", "project", p.name, summary=p.summary, tier=p.tier,
             status=p.status, slug=p.slug)
        node(f"repo:{p.slug}", "repository", p.repo.replace("https://github.com/", ""), url=p.repo)
    for e in corpus.experience:
        node(f"experience:{e['id']}", "experience", f"{e['title']} ({e['role']})",
             summary="; ".join(e["points"]), state=e["state"] or None)
    for r in corpus.exploring:
        node(f"research:{r['id']}", "research", r["title"], summary=r["body"], stage=r["stage"])
    for d in corpus.design:
        node(f"design:{d['id']}", "design", d["title"], summary=d["brief"])

    used_tech: set[str] = set()
    for p in corpus.projects:
        for item in p.stack:
            eid = rs.alias.get(normalize(item))
            if eid and corpus.entities[eid].type == "technology":
                used_tech.add(eid)
    for eid, ent in corpus.entities.items():
        a = rs.assessment(eid)
        if ent.type == "capability":
            node(f"cap:{eid}", "capability", ent.label, classification=a.classification)
        elif ent.type == "technology" and (eid in used_tech or a.classification != "not_established"):
            node(f"tech:{eid}", "technology", ent.label, kind=ent.kind,
                 classification=a.classification)

    def nid(eid: str) -> str | None:
        t = corpus.entities[eid].type
        return {"capability": f"cap:{eid}", "technology": f"tech:{eid}"}.get(t)

    for ev in corpus.evidence:
        node(f"evidence:{ev.id}", "evidence", ev.description[:90], status=ev.status,
             evidence_type=ev.type, summary=ev.description, limitations=list(ev.limitations) or None)

    for p in corpus.projects:
        edge(person_id(), f"project:{p.slug}", "developed")
        for rel in p.related:
            edge(f"project:{p.slug}", f"project:{rel}", "relatedTo")
    for e in corpus.experience:
        edge(person_id(), f"experience:{e['id']}", "participatedIn")
    for r in corpus.exploring:
        edge(person_id(), f"research:{r['id']}", "explores")
    for d in corpus.design:
        edge(person_id(), f"design:{d['id']}", "created")

    for p in corpus.projects:
        for item in p.stack:
            eid = rs.alias.get(normalize(item))
            if eid and nid(eid) in nodes and corpus.entities[eid].type == "technology":
                direct = any(e.project == p.slug for e in rs._direct.get(eid, []))
                edge(f"project:{p.slug}", nid(eid), "uses",
                     basis="evidenced" if direct else "declared")

    for ev in corpus.evidence:
        evn = f"evidence:{ev.id}"
        if ev.project:
            edge(f"project:{ev.project}", evn, "hasEvidence")
            edge(evn, f"repo:{ev.project}", "originatesFrom")
        for s in ev.supports:
            target = nid(s)
            if target:
                edge(target, evn, "supportedBy")
            if ev.status == "reviewed" and ev.project and corpus.entities[s].type == "capability":
                edge(f"project:{ev.project}", target, "demonstrates", basis="evidenced")
            if ev.origin == "experience" and target and corpus.entities[s].type == "capability":
                for e in corpus.experience:
                    if ev.source_note == f"Experience: {e['title']} | {e['role']}":
                        edge(f"experience:{e['id']}", target, "demonstrates", basis="self_reported")
            if ev.origin == "exploring" and target:
                for r in corpus.exploring:
                    if ev.source_note == f"Currently exploring: {r['title']}":
                        edge(f"research:{r['id']}", target, "investigates")
    for eid in corpus.entities:
        for hit in rs._inferred.get(eid, []):
            if nid(eid):
                edge(f"project:{hit['project']}", nid(eid), "demonstrates", basis="inferred")

    for eid, ent in corpus.entities.items():
        n = nid(eid)
        if n not in nodes:
            continue
        if ent.parent:
            edge(n, f"cap:{ent.parent}", "specializes")
        for d in ent.domains:
            edge(n, f"cap:{d}", "belongsTo")
        for r in ent.related:
            if nid(r) in nodes:
                edge(n, nid(r), "relatedTo")

    node_list = sorted(nodes.values(), key=lambda n: (NODE_TYPES.index(n["type"]), n["id"]))
    edge_list = sorted(edges, key=lambda e: (e["type"], e["source"], e["target"]))
    return {"schema_version": SCHEMA_VERSION, "node_types": NODE_TYPES, "edge_types": EDGE_TYPES,
            "nodes": node_list, "edges": edge_list}


def build_jsonld(corpus: Corpus, rs: Reasoner) -> dict:
    """schema.org JSON-LD. Only valid properties. Relative identifiers so no domain is invented."""
    person = {
        "@type": "Person", "@id": "#person", "name": corpus.profile["name"],
        "description": corpus.profile["intro"],
    }
    same = [u for u in (corpus.contact.get("github"), corpus.contact.get("linkedin")) if u]
    if same:
        person["sameAs"] = same
    if corpus.contact.get("email"):
        person["email"] = corpus.contact["email"]
    strong = sorted(
        a.label for a in rs.assessments.values()
        if a.type == "capability" and a.classification in ("direct_evidence", "inferred"))
    if strong:
        person["knowsAbout"] = strong
    graph: list[dict] = [person]
    for p in corpus.projects:
        item = {
            "@type": "SoftwareSourceCode", "@id": f"#project-{p.slug}", "name": p.name,
            "description": p.summary, "codeRepository": p.repo, "author": {"@id": "#person"},
        }
        if p.stack:
            item["keywords"] = ", ".join(p.stack)
        graph.append(item)
    for d in corpus.design:
        graph.append({"@type": "CreativeWork", "@id": f"#{d['id']}", "name": d["title"],
                      "description": d["brief"], "dateCreated": d["year"],
                      "creator": {"@id": "#person"}})
    return {"@context": "https://schema.org", "@graph": graph}
