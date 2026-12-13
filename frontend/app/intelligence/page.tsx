import type { Metadata } from "next";
import Link from "next/link";
import { EvidenceBadge } from "@/components/EvidenceBadge";
import { legend, profileJson } from "@/lib/rudra";

export const metadata: Metadata = {
  title: "Explore my work through evidence",
  description: "Check a job description against my projects, follow how my work connects, and see what backs each skill.",
  alternates: { canonical: "/intelligence" },
};

const TILES = [
  { href: "/intelligence/match", title: "Match a job description", body: "Paste a posting. See which requirements my work supports, which it only touches, and which it does not.", tone: "lime" },
  { href: "/intelligence/graph", title: "See how it connects", body: "Projects, tools and capabilities as a graph you can walk through.", tone: "violet" },
  { href: "/intelligence/evidence", title: "Check the evidence", body: "Every capability, what backs it, and where the evidence stops.", tone: "coral" },
  { href: "/intelligence/connect", title: "Connect an AI agent", body: "The same data as a read-only MCP server and plain JSON files.", tone: "ink" },
];

export default function Intelligence() {
  return (
    <>
      <header className="shell intel-head">
        <h1>Explore my work through evidence</h1>
        <p className="lead">
          A portfolio makes claims. This section shows what each one rests on: the code that was read, the rule that
          connects the pieces, and what has not been shown. It reads the same content files as the rest of the site.
        </p>
      </header>
      <section className="shell" aria-label="Tools">
        <ul className="intel-tiles">
          {TILES.map((t) => (
            <li key={t.href} data-tone={t.tone}>
              <Link href={t.href}>
                <h2>{t.title}</h2>
                <p>{t.body}</p>
              </Link>
            </li>
          ))}
        </ul>
      </section>
      <section className="shell section rule" aria-labelledby="labels">
        <div className="split">
          <div>
            <h2 id="labels">How claims are labelled</h2>
            <p className="note">These are categories, never scores.</p>
          </div>
          <dl className="legend">
            {legend.map((l) => (
              <div key={l.id}>
                <dt><EvidenceBadge id={l.id} label={l.label} /></dt>
                <dd>{l.meaning}</dd>
              </div>
            ))}
          </dl>
        </div>
        <ul className="bullets intel-limits">{profileJson.standing_limitations.map((s) => <li key={s}>{s}</li>)}</ul>
      </section>
    </>
  );
}
