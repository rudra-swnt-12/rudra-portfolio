import type { Metadata } from "next";
import Link from "next/link";
import { EvidenceBadge } from "@/components/EvidenceBadge";
import { projects } from "@/lib/content";
import { CLASS_ORDER, capabilities, evidence, evidenceById, legend, type CapabilityRow } from "@/lib/rudra";

export const metadata: Metadata = {
  title: "Evidence explorer",
  description: "Every capability, what backs it, and where the evidence stops.",
  alternates: { canonical: "/intelligence/evidence" },
};

const label = Object.fromEntries(legend.map((l) => [l.id, l.label]));
const nameOf = (slug: string) => projects.find((p) => p.slug === slug)?.name ?? slug;

export default function EvidencePage() {
  const childrenOf = (parent: string | null) => capabilities.capabilities.filter((x) => (x.parent ?? null) === parent);
  const Node = ({ c }: { c: CapabilityRow }) => {
    const kids = childrenOf(c.id);
    return (
      <li id={`cap-${c.id}`}>
        <details>
          <summary>
            <span className="cap-name">{c.label}</span>
            {kids.length > 0 && <span className="meta">{kids.length} inside</span>}
            <EvidenceBadge id={c.classification} label={label[c.classification]} />
          </summary>
          {kids.length > 0 && <ul className="cap-children">{kids.map((k) => <Node key={k.id} c={k} />)}</ul>}
          <div className="req-body">
            <ul className="bullets">{c.reasoning.map((r) => <li key={r}>{r}</li>)}</ul>
            {c.evidence.length > 0 && (
              <>
                <h3>Evidence</h3>
                <ul className="bullets">
                  {c.evidence.slice(0, 8).map((id) => {
                    const e = evidenceById[id];
                    return e && (
                      <li key={id}>
                        {e.description}{" "}
                        {e.permalink && <a href={e.permalink} target="_blank" rel="noreferrer">View source</a>}
                      </li>
                    );
                  })}
                </ul>
              </>
            )}
            {c.projects.length > 0 && <p className="meta">Projects: {c.projects.map(nameOf).join(", ")}</p>}
            {c.limitations.length > 0 && (
              <>
                <h3>Limits</h3>
                <ul className="bullets">{c.limitations.slice(0, 5).map((l) => <li key={l}>{l}</li>)}</ul>
              </>
            )}
          </div>
        </details>
      </li>
    );
  };
  const counts = Object.fromEntries(CLASS_ORDER.map((k) => [k, capabilities.capabilities.filter((c) => c.classification === k).length]));
  const techByClass = CLASS_ORDER.map((k) => ({ k, items: capabilities.technologies.filter((t) => t.classification === k) })).filter((g) => g.items.length);
  return (
    <div className="shell intel-page">
      <h1>Check the evidence</h1>
      <p className="lead">Every capability in the taxonomy, including the ones with nothing behind them. Open a row to see the evidence, the rule that connects it and the limits.</p>
      <ul className="counts" aria-label="Capabilities by class">
        {CLASS_ORDER.map((k) => <li key={k}><EvidenceBadge id={k} label={label[k]} /> <strong>{counts[k]}</strong></li>)}
      </ul>

      <h2 className="intel-h2">Capabilities</h2>
      <ul className="cap-tree">
        {childrenOf(null).map((c) => <Node key={c.id} c={c} />)}
      </ul>

      <h2 className="intel-h2">Tools and technologies</h2>
      {techByClass.map((g) => (
        <section key={g.k} className="tech-group">
          <h3><EvidenceBadge id={g.k} label={label[g.k]} /></h3>
          <ul className="tech-chips">{g.items.map((t) => <li key={t.id}>{t.label}</li>)}</ul>
        </section>
      ))}

      <h2 className="intel-h2">Evidence records</h2>
      <p>{evidence.length} records. Reviewed means the source was read; nothing was run. A source link appears once a record is pinned to a file and commit.</p>
      <ul className="rows ev-list">
        {evidence.map((e) => (
          <li key={e.id}>
            <h3 className="row-title">{e.project_id ? nameOf(e.project_id) : e.source_note ?? "Portfolio"}</h3>
            <p>{e.description}</p>
            <p className="meta">
              {e.verification_status.replace("_", " ")}
              {e.permalink && <> · <a href={e.permalink} target="_blank" rel="noreferrer">source</a></>}
            </p>
          </li>
        ))}
      </ul>
      <p><Link href="/intelligence">Back to the overview</Link></p>
    </div>
  );
}
