"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import { EvidenceBadge } from "./EvidenceBadge";

type Item = {
  label: string; classification: string; classification_label: string; evidence: string[]; projects: string[];
  reasoning: string[]; limitations: string[]; areas: string[];
  related: { label: string; relation: string }[]; declared_in: string[];
};
type Group = { group: string; items: Item[] };
type Ev = { description: string; permalink: string | null; project: string | null; status: string };

type Props = {
  groups: Group[];
  tones: string[];
  evidence: Record<string, Ev>;
  projects: Record<string, { name: string; href: string; external: boolean }>;
  meaning: Record<string, string>;
};

/** The skills grid. Each chip opens the evidence behind that skill. */
export function SkillChips({ groups, tones, evidence, projects, meaning }: Props) {
  const ref = useRef<HTMLDialogElement>(null);
  const [item, setItem] = useState<Item | null>(null);

  function open(i: Item) {
    setItem(i);
    requestAnimationFrame(() => ref.current?.showModal());
  }

  return (
    <>
      <div className="skill-groups">
        {groups.map((g, gi) => (
          <div key={g.group} className="skill-group" data-tone={tones[gi % tones.length]}>
            <h3>{g.group}</h3>
            <ul>
              {g.items.map((i) => (
                <li key={i.label}>
                  <button type="button" className="chip" aria-haspopup="dialog" onClick={() => open(i)}>{i.label}</button>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <dialog
        ref={ref}
        className="sheet"
        aria-labelledby="sheet-title"
        onClick={(e) => e.target === ref.current && ref.current?.close()}
        onClose={() => setItem(null)}
      >
        {item && (
          <div className="sheet-body">
            <div className="sheet-top">
              <h3 id="sheet-title">{item.label}</h3>
              <button type="button" className="btn btn-small" onClick={() => ref.current?.close()}>Close</button>
            </div>
            <p><EvidenceBadge id={item.classification} label={item.classification_label} /></p>
            <p className="sheet-meaning">{meaning[item.classification]}</p>
            {item.classification !== "direct_evidence" && item.reasoning.length > 0 && (
              <>
                <h4>Why this label</h4>
                <ul className="bullets">{item.reasoning.map((r) => <li key={r}>{r}</li>)}</ul>
              </>
            )}
            {item.evidence.length > 0 && (
              <>
                <h4>Evidence</h4>
                <ul className="bullets">
                  {item.evidence.slice(0, 6).map((id) => {
                    const e = evidence[id];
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
            {item.projects.length > 0 && (
              <>
                <h4>Where it shows up</h4>
                <ul className="sheet-links">
                  {item.projects.slice(0, 6).map((s) => projects[s] && (
                    <li key={s}>
                      {projects[s].external
                        ? <a href={projects[s].href} target="_blank" rel="noreferrer">{projects[s].name}</a>
                        : <Link href={projects[s].href}>{projects[s].name}</Link>}
                    </li>
                  ))}
                </ul>
              </>
            )}
            {item.related.length > 0 && item.classification !== "transferable" && (
              <p className="meta">Related: {item.related.map((r) => r.label).join(", ")}</p>
            )}
            {item.limitations.length > 0 && (
              <>
                <h4>Limits</h4>
                <ul className="bullets">{item.limitations.slice(0, 5).map((l) => <li key={l}>{l}</li>)}</ul>
              </>
            )}
            <p className="actions">
              <Link className="btn btn-lime btn-small" href="/intelligence/evidence">How these labels work</Link>
            </p>
          </div>
        )}
      </dialog>
    </>
  );
}
