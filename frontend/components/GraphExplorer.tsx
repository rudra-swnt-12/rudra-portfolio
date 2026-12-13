"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { EvidenceBadge } from "./EvidenceBadge";

type GNode = {
  id: string; type: string; label: string; summary?: string; tier?: string; slug?: string; status?: string;
  classification?: string; url?: string; limitations?: string[];
};
type GEdge = { source: string; target: string; type: string; basis?: string };
type Graph = { nodes: GNode[]; edges: GEdge[]; edge_types: Record<string, string> };

const TYPES: { id: string; label: string }[] = [
  { id: "project", label: "Projects" }, { id: "technology", label: "Technologies" },
  { id: "capability", label: "Capabilities" }, { id: "evidence", label: "Evidence" },
  { id: "experience", label: "Experience" }, { id: "research", label: "Research" },
  { id: "design", label: "Design" }, { id: "repository", label: "Repositories" },
];
const DEFAULT_ON = ["project", "technology", "capability", "experience", "research", "design"];
const CLASS_LABEL: Record<string, string> = {
  direct_evidence: "Direct evidence", inferred: "Inferred capability", transferable: "Transferable capability",
  self_reported: "Self-reported", exploring: "Exploring", not_established: "Not established",
};
const REL: Record<string, [string, string]> = {
  developed: ["Developed", "Developed by"], participatedIn: ["Took part in", "Taken part in by"],
  explores: ["Explores", "Explored by"], created: ["Created", "Created by"], uses: ["Uses", "Used by"],
  demonstrates: ["Demonstrates", "Demonstrated by"], hasEvidence: ["Has evidence", "Evidence for"],
  supportedBy: ["Backed by", "Backs"], originatesFrom: ["Comes from", "Source of"],
  relatedTo: ["Related to", "Related to"], specializes: ["Specialises", "Specialised by"],
  belongsTo: ["Belongs to", "Includes"], investigates: ["Investigates", "Investigated by"],
};
const MAX_DRAWN = 18;
const short = (s: string, n = 20) => (s.length > n ? `${s.slice(0, n - 1)}…` : s);

export function GraphExplorer({ caseStudies }: { caseStudies: string[] }) {
  const [graph, setGraph] = useState<Graph | null>(null);
  const [failed, setFailed] = useState(false);
  const [selected, setSelected] = useState("person:self");
  const [on, setOn] = useState<string[]>(DEFAULT_ON);
  const [query, setQuery] = useState("");

  useEffect(() => {
    let alive = true;
    fetch("/rudra/knowledge-graph.json")
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((g: Graph) => alive && setGraph(g))
      .catch(() => alive && setFailed(true));
    return () => { alive = false; };
  }, []);

  const byId = useMemo(() => new Map((graph?.nodes ?? []).map((n) => [n.id, n])), [graph]);
  const links = useMemo(() => {
    if (!graph) return [];
    return graph.edges
      .filter((e) => e.source === selected || e.target === selected)
      .map((e) => {
        const otherId = e.source === selected ? e.target : e.source;
        return { edge: e, other: byId.get(otherId)!, out: e.source === selected };
      })
      .filter((l) => l.other && on.includes(l.other.type));
  }, [graph, selected, on, byId]);

  const found = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q || !graph) return [];
    return graph.nodes.filter((n) => n.label.toLowerCase().includes(q)).slice(0, 8);
  }, [query, graph]);

  if (failed) return <p role="alert" className="form-error">The graph data could not be loaded. The projects and skills pages show the same information as lists.</p>;
  if (!graph) return <p className="meta" role="status">Loading the graph.</p>;

  const node = byId.get(selected)!;
  const grouped = new Map<string, typeof links>();
  for (const l of links) {
    const key = (REL[l.edge.type] ?? [l.edge.type, l.edge.type])[l.out ? 0 : 1];
    grouped.set(key, [...(grouped.get(key) ?? []), l]);
  }
  const drawn = links.slice(0, MAX_DRAWN);
  const W = 760, H = 520, cx = W / 2, cy = H / 2;
  // Two columns, one each side of the centre, so labels never overlap.
  const half = Math.ceil(drawn.length / 2);
  const pos = drawn.map((_, i) => {
    const left = i < half;
    const count = left ? half : drawn.length - half;
    const row = left ? i : i - half;
    const step = Math.min(50, (H - 60) / Math.max(count, 1));
    return { x: left ? 105 : W - 105, y: cy + (row - (count - 1) / 2) * step };
  });
  const pick = (id: string) => { setSelected(id); setQuery(""); };
  const projectHref = (n: GNode) => (n.slug && caseStudies.includes(n.slug) ? `/work/${n.slug}` : null);

  return (
    <div className="graph">
      <div className="graph-tools">
        <div className="graph-search">
          <label htmlFor="g-search" className="field-label">Find a node</label>
          <input id="g-search" type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Kafka, Prism, model serving" autoComplete="off" />
          {found.length > 0 && (
            <ul className="graph-found" aria-label="Search results">
              {found.map((n) => <li key={n.id}><button type="button" onClick={() => pick(n.id)}>{n.label} <span className="tag">{n.type}</span></button></li>)}
            </ul>
          )}
        </div>
        <fieldset className="graph-filter">
          <legend className="field-label">Show</legend>
          {TYPES.map((t) => (
            <label key={t.id} className="check">
              <input type="checkbox" checked={on.includes(t.id)} onChange={(e) => setOn(e.target.checked ? [...on, t.id] : on.filter((x) => x !== t.id))} />
              <span>{t.label}</span>
            </label>
          ))}
        </fieldset>
        <button type="button" className="btn btn-small" onClick={() => { setSelected("person:self"); setOn(DEFAULT_ON); setQuery(""); }}>Reset view</button>
      </div>

      <div className="graph-main">
        <svg viewBox={`0 0 ${W} ${H}`} className="graph-svg" aria-hidden="true" focusable="false">
          {drawn.map((l, i) => (
            <line key={`l${l.other.id}${l.edge.type}`} x1={cx} y1={cy} x2={pos[i].x} y2={pos[i].y} data-basis={l.edge.basis} />
          ))}
          {drawn.map((l, i) => (
            <g key={l.other.id + l.edge.type} className="gnode" data-type={l.other.type} data-cls={l.other.classification}
               transform={`translate(${pos[i].x - 75} ${pos[i].y - 17})`} onClick={() => pick(l.other.id)}>
              <rect width="150" height="34" /><text x="75" y="22" textAnchor="middle">{short(l.other.label)}</text>
            </g>
          ))}
          <g className="gnode gnode-center" data-type={node.type} transform={`translate(${cx - 80} ${cy - 22})`}>
            <rect width="160" height="44" /><text x="80" y="27" textAnchor="middle">{short(node.label, 22)}</text>
          </g>
        </svg>
        {links.length > MAX_DRAWN && <p className="meta">The diagram shows {MAX_DRAWN} of {links.length} connections. The list shows all of them.</p>}

        <div className="graph-panel" aria-live="polite">
          <p className="meta">{node.type}</p>
          <h2>{node.label}</h2>
          {node.classification && <p><EvidenceBadge id={node.classification} label={CLASS_LABEL[node.classification]} /></p>}
          {node.summary && <p>{node.summary}</p>}
          {node.limitations && <ul className="bullets">{node.limitations.map((l) => <li key={l}>{l}</li>)}</ul>}
          <p className="actions graph-actions">
            {node.type === "project" && projectHref(node) && <Link className="btn btn-small btn-lime" href={projectHref(node)!}>Open case study</Link>}
            {(node.type === "capability" || node.type === "technology") && <Link className="btn btn-small" href="/intelligence/evidence">Evidence explorer</Link>}
            {node.url && <a className="btn btn-small" href={node.url} target="_blank" rel="noreferrer">Open on GitHub</a>}
          </p>
          <h3>Connections ({links.length})</h3>
          {links.length === 0 && <p>Nothing is connected to this node with the current filters.</p>}
          {[...grouped].map(([rel, items]) => (
            <div key={rel} className="graph-rel">
              <h4>{rel}</h4>
              <ul>
                {items.map((l) => (
                  <li key={l.other.id + l.edge.type}>
                    <button type="button" className="sticker" data-basis={l.edge.basis} data-type={l.other.type} onClick={() => pick(l.other.id)}>
                      {l.other.label}
                      {l.edge.basis && <span className="sr-only"> ({l.edge.basis.replace("_", "-")})</span>}
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
