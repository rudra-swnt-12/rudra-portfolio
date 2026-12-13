"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import { match, type MatcherIndex, type MatchResult } from "@/lib/matcher";
import { EvidenceBadge } from "./EvidenceBadge";

const SAMPLE = `Backend Engineer (sample posting written for this demo)

Requirements:
- Python and FastAPI
- Apache Kafka
- NVIDIA Triton
- LangGraph
- Model Context Protocol (MCP)
- Docker and Docker Compose
- Prometheus and Loki

Nice to have:
- Milvus
- PyTorch and OpenCV
- LLM-as-a-judge
`;

export function Matcher({ caseStudies }: { caseStudies: string[] }) {
  const [text, setText] = useState("");
  const [result, setResult] = useState<MatchResult | null>(null);
  const [index, setIndex] = useState<MatcherIndex | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const out = useRef<HTMLDivElement>(null);

  async function run() {
    setError("");
    if (text.trim().length < 10) { setError("Paste a job description first."); return; }
    setBusy(true);
    try {
      let idx = index;
      if (!idx) {
        const res = await fetch("/rudra/matcher-index.json");
        if (!res.ok) throw new Error("index");
        idx = (await res.json()) as MatcherIndex;
        setIndex(idx);
      }
      setResult(match(text, idx));
      requestAnimationFrame(() => out.current?.focus());
    } catch {
      setError("The matching data could not be loaded. Reload the page and try again.");
    } finally {
      setBusy(false);
    }
  }

  const labels = index?.class_labels ?? {};
  return (
    <div className="matcher">
      <form onSubmit={(e) => { e.preventDefault(); void run(); }}>
        <label htmlFor="jd" className="field-label">Job description</label>
        <textarea
          id="jd" value={text} onChange={(e) => setText(e.target.value)} maxLength={20000} rows={10}
          placeholder="Paste the requirements here."
        />
        <p className="meta" id="jd-note">Runs in your browser. The text is not sent, stored or logged anywhere.</p>
        <p className="actions">
          <button type="submit" className="btn btn-lime" disabled={busy}>{busy ? "Working" : "Check against the evidence"}</button>
          <button type="button" className="btn" onClick={() => { setText(SAMPLE); setResult(null); }}>Use a sample</button>
          <button type="button" className="btn" onClick={() => { setText(""); setResult(null); setError(""); }}>Clear</button>
        </p>
        {error && <p role="alert" className="form-error">{error}</p>}
      </form>

      <div ref={out} tabIndex={-1} className="match-out" aria-live="polite">
        {result && index && (
          <>
            <h2>{result.assessed === 0 ? "No requirements recognised" : `${result.assessed} requirements assessed`}</h2>
            {result.assessed === 0 ? (
              <p>Nothing in that text matched the terms this portfolio knows about. Terms outside its vocabulary are not assessed, and that says nothing about suitability.</p>
            ) : (
              <ul className="counts" aria-label="Requirements by evidence class">
                {index.classes.map((c) => result.by_class[c] > 0 && (
                  <li key={c}><EvidenceBadge id={c} label={labels[c]} /> <strong>{result.by_class[c]}</strong></li>
                ))}
              </ul>
            )}

            {index.classes.map((c) => {
              const rows = result.requirements.filter((r) => r.classification === c);
              if (!rows.length) return null;
              return (
                <section key={c} className="match-group">
                  <h3>{labels[c]}</h3>
                  <p className="meta">{index.class_meaning[c]}</p>
                  <ul className="req-list">
                    {rows.map((r) => (
                      <li key={r.entity}>
                        <details>
                          <summary>
                            <span className="req-name">{r.label}</span>
                            <span className="tag">{r.level === "mandatory" ? "Required" : r.level === "preferred" ? "Preferred" : "Not stated"}</span>
                          </summary>
                          <div className="req-body">
                            <ul className="bullets">{r.reasoning.map((x) => <li key={x}>{x}</li>)}</ul>
                            {r.evidence.length > 0 && (
                              <>
                                <h4>Evidence</h4>
                                <ul className="bullets">
                                  {r.evidence.slice(0, 5).map((id) => <li key={id}>{index.evidence[id]?.description}</li>)}
                                </ul>
                              </>
                            )}
                            {r.nearby.length > 0 && <p className="meta">Nearby work, not counted: {r.nearby.join(", ")}</p>}
                            {r.limitations.length > 0 && (
                              <>
                                <h4>Limits</h4>
                                <ul className="bullets">{r.limitations.slice(0, 4).map((x) => <li key={x}>{x}</li>)}</ul>
                              </>
                            )}
                          </div>
                        </details>
                      </li>
                    ))}
                  </ul>
                </section>
              );
            })}

            {result.projects.length > 0 && (
              <section className="match-group">
                <h3>Most relevant work</h3>
                <ul className="match-projects">
                  {result.projects.map((p, i) => (
                    <li key={p.slug} style={{ "--i": i } as React.CSSProperties}>
                      <h4>{caseStudies.includes(p.slug) ? <Link href={`/work/${p.slug}`}>{p.name}</Link> : p.name}</h4>
                      {p.tagline && <p className="meta">{p.tagline}</p>}
                      {p.direct.length > 0 && <p>Evidence for: {p.direct.join(", ")}</p>}
                      {p.related.length > 0 && <p>Related to: {p.related.join(", ")}</p>}
                    </li>
                  ))}
                </ul>
              </section>
            )}

            {result.eligibility.length > 0 && (
              <section className="match-group">
                <h3>Not assessed</h3>
                <p className="meta">Years of experience and degrees are eligibility conditions. They are listed, not scored.</p>
                <ul className="bullets">{result.eligibility.map((e) => <li key={e.kind + e.text}>{e.text.replace(/^[-*•\s]+/, "")}</li>)}</ul>
              </section>
            )}

            <section className="match-group">
              <h3>Read this first</h3>
              <ul className="bullets">{result.standing_limitations.map((s) => <li key={s}>{s}</li>)}</ul>
            </section>
          </>
        )}
      </div>
    </div>
  );
}
