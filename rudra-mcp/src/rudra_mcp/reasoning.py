"""Explainable capability reasoning.

For every entity (capability, technology or external term) the engine answers:
how strong is the evidence, which evidence, which rule, and what are the limits.

Nothing here produces a score. The six classes are an ordered vocabulary, not a scale.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .loader import Corpus, Evidence, alias_table
from .schema import CLASS_LABELS, CLASSES
from .text import normalize

MAX_LIST = 6


@dataclass
class Assessment:
    entity: str
    label: str
    type: str
    kind: str
    classification: str
    evidence: list[str] = field(default_factory=list)
    projects: list[str] = field(default_factory=list)
    rules: list[str] = field(default_factory=list)
    reasoning: list[str] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    related: list[dict] = field(default_factory=list)
    nearby: list[str] = field(default_factory=list)
    also: list[str] = field(default_factory=list)
    declared_in: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "entity": self.entity, "label": self.label, "type": self.type, "kind": self.kind,
            "classification": self.classification,
            "classification_label": CLASS_LABELS[self.classification],
            "evidence": self.evidence, "projects": self.projects, "rules": self.rules,
            "reasoning": self.reasoning, "limitations": self.limitations,
            "related": self.related, "nearby": self.nearby, "also": self.also,
            "declared_in": self.declared_in,
        }


def _dedupe(items):
    seen, out = set(), []
    for i in items:
        if i not in seen:
            seen.add(i)
            out.append(i)
    return out


class Reasoner:
    def __init__(self, corpus: Corpus):
        self.c = corpus
        self.entities = corpus.entities
        self.evidence = {e.id: e for e in corpus.evidence}
        self.alias = alias_table(corpus.entities)
        self._children: dict[str, list[str]] = {}
        for e in self.entities.values():
            if e.parent:
                self._children.setdefault(e.parent, []).append(e.id)
        self._related = self._related_edges()
        self._direct: dict[str, list[Evidence]] = {}
        self._weak: dict[str, list[Evidence]] = {}
        self._exploring: dict[str, list[Evidence]] = {}
        for ev in corpus.evidence:
            bucket = {"reviewed": self._direct, "exploring": self._exploring}.get(ev.status, self._weak)
            for s in ev.supports:
                bucket.setdefault(s, []).append(ev)
        self._declared = self._declared_stack()
        self._skill_listed = self._listed_skills()
        self._inferred = self._fire_rules()
        self.assessments: dict[str, Assessment] = {}
        for eid in self.entities:
            self.assessments[eid] = self._assess(eid)

    # ---- graph helpers ------------------------------------------------------------------------
    def _related_edges(self) -> dict[str, set[str]]:
        rel: dict[str, set[str]] = {}
        for e in self.entities.values():
            for r in e.related:
                rel.setdefault(e.id, set()).add(r)
                rel.setdefault(r, set()).add(e.id)
        return rel

    def ancestors(self, eid: str) -> list[str]:
        out, cur = [], self.entities[eid].parent
        while cur:
            out.append(cur)
            cur = self.entities[cur].parent
        return out

    def descendants(self, eid: str) -> list[str]:
        out: list[str] = []
        stack = list(self._children.get(eid, []))
        while stack:
            cur = stack.pop(0)
            out.append(cur)
            stack.extend(self._children.get(cur, []))
        return out

    def _declared_stack(self) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        for p in self.c.projects:
            for item in p.stack:
                eid = self.alias.get(normalize(item))
                if eid:
                    out.setdefault(eid, []).append(p.slug)
        return out

    def _listed_skills(self) -> set[str]:
        ids: set[str] = set()
        for group in self.c.skills:
            for item in group["items"]:
                ids.update(self.skill_entities(item))
        return ids

    def skill_entities(self, label: str) -> list[str]:
        if label in self.c.skill_map:
            return list(self.c.skill_map[label])
        hit = self.alias.get(normalize(label))
        return [hit] if hit else []

    # ---- rules --------------------------------------------------------------------------------
    def _fire_rules(self) -> dict[str, list[dict]]:
        by_project: dict[str, list[Evidence]] = {}
        for ev in self.c.evidence:
            if ev.status == "reviewed" and ev.project:
                by_project.setdefault(ev.project, []).append(ev)
        fired: dict[str, list[dict]] = {}
        for rule in self.c.rules:
            need = set(rule.all_facts)
            for slug_, evs in by_project.items():
                have = {f for e in evs for f in e.facts}
                if need <= have:
                    contributing = [e for e in evs if need & set(e.facts)]
                    for target in rule.yields:
                        fired.setdefault(target, []).append(
                            {"rule": rule, "project": slug_, "evidence": contributing})
        return fired

    # ---- classification -----------------------------------------------------------------------
    def _assess(self, eid: str) -> Assessment:
        ent = self.entities[eid]
        a = Assessment(eid, ent.label, ent.type, ent.kind, "not_established")
        direct = self._direct.get(eid, [])
        inferred = self._inferred.get(eid, [])

        if direct:
            a.classification = "direct_evidence"
            a.evidence = [e.id for e in direct]
            a.projects = _dedupe(e.project for e in direct if e.project)
            for e in direct:
                a.reasoning.append(f"{self._where(e)}: {e.description}")
                a.limitations.extend(e.limitations)
        if inferred and not direct:
            a.classification = "inferred"
        if inferred:
            for hit in inferred:
                rule = hit["rule"]
                name = self.c.project(hit["project"]).name
                a.rules.append(rule.id)
                a.evidence.extend(e.id for e in hit["evidence"])
                a.projects.append(hit["project"])
                a.reasoning.append(f"Rule {rule.id.removeprefix('rule-')} fired in {name}. {rule.explanation}")
                a.limitations.extend(rule.limitations)
                for e in hit["evidence"]:
                    a.limitations.extend(e.limitations)
        near = self._transferable(eid)
        if a.classification == "not_established":
            if near:
                a.classification = "transferable"
                a.related = near
                a.projects = _dedupe(p for n in near for p in n["projects"])
                names = ", ".join(n["label"] for n in near[:3])
                a.reasoning.append(
                    f"No work demonstrates {ent.label} itself. Related evidence exists: {names}.")
                a.limitations.append(
                    f"Related evidence only. {ent.label} has not been demonstrated directly.")
        elif near:
            a.related = near
        weak = self._weak.get(eid, [])
        declared = self._declared.get(eid, [])
        listed = eid in self._skill_listed
        if weak or declared or listed:
            a.declared_in = _dedupe(declared)
            a.also.append("self_reported")
        if self._exploring.get(eid):
            a.also.append("exploring")
        if a.classification == "not_established":
            if "self_reported" in a.also:
                a.classification = "self_reported"
                a.also.remove("self_reported")
                a.evidence = [e.id for e in weak]
                a.projects = _dedupe([*(e.project for e in weak if e.project), *declared])
                for e in weak:
                    a.reasoning.append(f"{e.source_note or self._where(e)}: {e.description}")
                    a.limitations.extend(e.limitations)
                if declared:
                    names = ", ".join(self.c.project(s).name for s in _dedupe(declared)[:4])
                    a.reasoning.append(f"Listed in the stack of {names}. No reviewed evidence of how it is used.")
                if listed and not weak and not declared:
                    a.reasoning.append("Listed under skills. No project evidence has been reviewed.")
                a.limitations.append("Self-reported. No reviewed implementation evidence.")
            elif "exploring" in a.also:
                a.classification = "exploring"
                a.also.remove("exploring")
                for e in self._exploring[eid]:
                    a.evidence.append(e.id)
                    a.reasoning.append(e.description)
                a.limitations.append("Currently being studied. Not used in a finished project.")
        if a.classification == "not_established":
            a.reasoning.append("The portfolio contains no evidence for this.")
            a.limitations.append("No evidence in the portfolio.")
            a.nearby = self._nearby(eid)
        a.evidence = _dedupe(a.evidence)
        a.projects = _dedupe(a.projects)
        a.rules = _dedupe(a.rules)
        a.limitations = _dedupe(a.limitations)
        return a

    def _where(self, ev: Evidence) -> str:
        if ev.project:
            return self.c.project(ev.project).name
        return ev.source_note or "Portfolio"

    def _bearing(self, eid: str) -> bool:
        return bool(self._direct.get(eid) or self._inferred.get(eid))

    def _evidence_projects(self, eid: str) -> list[str]:
        slugs = [e.project for e in self._direct.get(eid, []) if e.project]
        slugs += [h["project"] for h in self._inferred.get(eid, [])]
        return _dedupe(slugs)

    def _transferable(self, eid: str) -> list[dict]:
        ent = self.entities[eid]
        out: list[dict] = []

        def add(other: str, relation: str):
            if other != eid and not any(o["id"] == other for o in out):
                out.append({"id": other, "label": self.entities[other].label, "relation": relation,
                            "projects": self._evidence_projects(other)})

        if ent.type == "capability":
            for d in self.descendants(eid):
                if self._bearing(d):
                    add(d, "specialisation with evidence")
            for t in self.entities.values():
                if t.type == "technology" and self._bearing(t.id):
                    areas = {x for dom in t.domains for x in (dom, *self.ancestors(dom))}
                    if eid in areas:
                        add(t.id, "tool in this area")
        for r in sorted(self._related.get(eid, ())):
            if self._bearing(r):
                add(r, "related term")
        return out[:MAX_LIST]

    def _nearby(self, eid: str) -> list[str]:
        ent = self.entities[eid]
        hits: list[str] = []
        for other in self.entities.values():
            if other.id != eid and other.type == "technology" and self._bearing(other.id):
                if set(ent.domains) & set(other.domains):
                    hits.append(other.label)
        return hits[:3]

    # ---- public API ---------------------------------------------------------------------------
    def assessment(self, eid: str) -> Assessment:
        return self.assessments[eid]

    def resolve(self, term: str) -> str | None:
        """Entity id from an id, label or alias."""
        if term in self.entities:
            return term
        return self.alias.get(normalize(term))

    def class_counts(self, kind: str | None = None) -> dict[str, int]:
        counts = {c: 0 for c in CLASSES}
        for a in self.assessments.values():
            if kind is None or a.type == kind:
                counts[a.classification] += 1
        return counts
