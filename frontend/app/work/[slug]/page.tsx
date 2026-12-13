import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { AskButton } from "@/components/AskButton";
import { Flow } from "@/components/Flow";
import { EvidenceBadge } from "@/components/EvidenceBadge";
import { caseStudies } from "@/lib/content";
import { evidenceById, legend, pgProjects } from "@/lib/rudra";

type Props = { params: Promise<{ slug: string }> };

export const dynamicParams = false;
export const generateStaticParams = () => caseStudies.map((p) => ({ slug: p.slug }));

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;
  const p = caseStudies.find((x) => x.slug === slug);
  return p ? { title: p.name, description: p.summary, alternates: { canonical: `/work/${slug}` } } : {};
}

function List({ title, items }: { title: string; items: string[] }) {
  if (items.length === 0) return null;
  return (
    <section className="split case-section">
      <h2>{title}</h2>
      <ul className="bullets">{items.map((i) => <li key={i}>{i}</li>)}</ul>
    </section>
  );
}

export default async function CaseStudy({ params }: Props) {
  const { slug } = await params;
  const p = caseStudies.find((x) => x.slug === slug);
  if (!p) notFound();
  const pg = pgProjects.find((x) => x.slug === slug);
  const cls = Object.fromEntries(legend.map((l) => [l.id, l.label]));
  const related = caseStudies.filter((x) => p.related.includes(x.slug) || x.related.includes(p.slug));
  return (
    <article>
      <header className={`case-head accent-${p.accent}`}>
        <div className="shell">
          <Link href="/#work">Back to all work</Link>
          <h1>{p.name}</h1>
          <p className="case-tagline">{p.tagline}</p>
          <p className="case-status">Status: {p.status}</p>
        </div>
      </header>
      <div className="shell">
        <section className="split case-section">
          <h2>Overview</h2>
          <div>
            <p className="lead">{p.summary}</p>
            <p className="actions">
              <a className="btn btn-lime" href={p.repo} target="_blank" rel="noreferrer">View code on GitHub</a>
              <AskButton slug={p.slug} name={p.name}>Ask about this project</AskButton>
            </p>
          </div>
        </section>
        <section className="split case-section">
          <h2>Problem and approach</h2>
          <div><p>{p.problem}</p><p>{p.approach}</p></div>
        </section>
        <section className="case-flow" aria-labelledby="arch">
          <h2 id="arch">How it flows</h2>
          <Flow steps={p.flow} label={`${p.name} pipeline`} />
        </section>
        <List title="What the code does" items={p.implemented} />
        <List title="Engineering challenges" items={p.challenges} />
        <List title="Current limits" items={p.limits} />
        {pg && pg.claims.length > 0 && (
          <section className="split case-section" aria-labelledby="ev">
            <h2 id="ev">What the evidence shows</h2>
            <div>
              <p className="meta">Source read, not run. Labels are categories, not scores.</p>
              <ul className="claims">
                {pg.claims.map((c) => (
                  <li key={c.entity}>
                    <p><strong>{c.label}</strong> <EvidenceBadge id={c.classification} label={cls[c.classification]} /></p>
                    <ul className="bullets">
                      {c.evidence.slice(0, 3).map((id) => (
                        <li key={id}>
                          {evidenceById[id]?.description}{" "}
                          {evidenceById[id]?.permalink && <a href={evidenceById[id].permalink!} target="_blank" rel="noreferrer">View source</a>}
                        </li>
                      ))}
                    </ul>
                  </li>
                ))}
              </ul>
              {pg.declared_only.length > 0 && (
                <p className="meta">Listed in the stack, implementation not reviewed: {pg.declared_only.join(", ")}.</p>
              )}
              <p><Link href="/intelligence/evidence">See every capability and its limits</Link></p>
            </div>
          </section>
        )}
        <section className="split case-section">
          <h2>Built with</h2>
          <p>{p.stack.join(", ")}</p>
        </section>
        {related.length > 0 && (
          <section className="split case-section">
            <h2>Related work</h2>
            <ul className="bullets">
              {related.map((r) => <li key={r.slug}><Link href={`/work/${r.slug}`}>{r.name}</Link>: {r.tagline}</li>)}
            </ul>
          </section>
        )}
      </div>
    </article>
  );
}
