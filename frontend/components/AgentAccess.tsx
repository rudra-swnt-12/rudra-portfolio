"use client";

import { useState } from "react";

type Tool = {
  name: string; category: string; description: string;
  arguments: { name: string; type: string; required: boolean; description: string | null }[];
  example: Record<string, unknown>;
};
type Resource = { uri: string; description: string };
type FileItem = { href: string; label: string; kind: string };

/** Copies text and reports it through a polite live region. */
function useCopy() {
  const [done, setDone] = useState<string | null>(null);
  const copy = async (id: string, text: string) => {
    try { await navigator.clipboard.writeText(text); setDone(id); setTimeout(() => setDone((d) => (d === id ? null : d)), 1600); } catch { setDone(null); }
  };
  return { done, copy };
}

export function AgentAccess({ tools, resources, files, questions, rules }: {
  tools: Tool[]; resources: Resource[]; files: FileItem[];
  questions: { text: string; tool?: string }[]; rules: { title: string; body: string }[];
}) {
  const { done, copy } = useCopy();
  const [cat, setCat] = useState("All");
  const [q, setQ] = useState("");
  const cats = ["All", ...Array.from(new Set(tools.map((t) => t.category)))];
  const shown = tools.filter((t) => (cat === "All" || t.category === cat) && `${t.name} ${t.description}`.toLowerCase().includes(q.trim().toLowerCase()));
  const origin = () => (typeof window === "undefined" ? "" : window.location.origin);

  return (
    <>
      <p className="sr-only" role="status" aria-live="polite">{done ? "Copied to clipboard" : ""}</p>

      <h2 className="intel-h2">Tools</h2>
      <p className="meta">{tools.length} tools. Filter by area or search by name.</p>
      <div className="agent-filters">
        {cats.map((c) => (
          <button key={c} type="button" className="agent-chip" aria-pressed={cat === c} onClick={() => setCat(c)}>{c}</button>
        ))}
        <input type="search" aria-label="Search tools" placeholder="Search tools" value={q} onChange={(e) => setQ(e.target.value)} />
      </div>
      {shown.length === 0 ? <p className="agent-empty">No tool matches “{q}”. Clear the search or pick another area.</p> : (
        <ul className="agent-grid">
          {shown.map((t) => {
            const call = JSON.stringify({ name: t.name, arguments: t.example }, null, 2);
            return (
              <li key={t.name} className="agent-card" data-cat={t.category}>
                <span className="agent-tag">{t.category}</span>
                <h3><code>{t.name}</code></h3>
                <p>{t.description}</p>
                {t.arguments.length > 0 && (
                  <p className="agent-args">
                    <span className="meta">Arguments</span>
                    {t.arguments.map((a) => (
                      <span key={a.name}><code>{a.name}</code> <span className="meta">{a.type}, {a.required ? "required" : "optional"}</span></span>
                    ))}
                  </p>
                )}
                <details>
                  <summary>Example call</summary>
                  <pre tabIndex={0}><code>{call}</code></pre>
                </details>
                <div className="agent-actions">
                  <button type="button" className="agent-btn" data-done={done === `t-${t.name}`} onClick={() => copy(`t-${t.name}`, call)}>
                    {done === `t-${t.name}` ? "Copied" : "Copy example"}
                  </button>
                </div>
              </li>
            );
          })}
        </ul>
      )}

      <h2 className="intel-h2">Resources</h2>
      <p className="meta">Pick one to copy its address.</p>
      <div className="agent-stickers">
        {resources.map((r) => (
          <button key={r.uri} type="button" className="agent-sticker" data-done={done === r.uri} onClick={() => copy(r.uri, r.uri)}>
            <code>{r.uri}</code>
            <small>{done === r.uri ? "Copied" : r.description}</small>
          </button>
        ))}
      </div>

      <h2 className="intel-h2">Example questions</h2>
      <p className="meta">Paste one into your AI client once the server is connected.</p>
      <div className="agent-stickers">
        {questions.map((x, i) => (
          <button key={x.text} type="button" className="agent-sticker" data-done={done === `q${i}`} onClick={() => copy(`q${i}`, x.text)}>
            <span>{x.text}</span>
            <small>{done === `q${i}` ? "Copied" : x.tool ? `Uses ${x.tool}` : "Copy question"}</small>
          </button>
        ))}
      </div>

      <h2 className="intel-h2">Plain files</h2>
      <p className="meta">Static, always available, no server needed.</p>
      <ul className="agent-grid">
        {files.map((f, i) => (
          <li key={f.href} className="agent-card agent-file" data-tone={["lime", "violet", "coral"][i % 3]}>
            <span className="file-badge">{f.kind}</span>
            <h3><code>{f.href}</code></h3>
            <p>{f.label}</p>
            <div className="agent-actions">
              <a className="agent-btn" href={f.href}>Open</a>
              <button type="button" className="agent-btn" data-done={done === f.href} onClick={() => copy(f.href, origin() + f.href)}>
                {done === f.href ? "Copied" : "Copy URL"}
              </button>
            </div>
          </li>
        ))}
      </ul>

      <h2 className="intel-h2">What it will not do</h2>
      <ul className="agent-rules">
        {rules.map((r) => <li key={r.title} className="agent-rule"><b>{r.title}</b>{r.body}</li>)}
      </ul>
    </>
  );
}
