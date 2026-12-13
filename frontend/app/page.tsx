import Image from "next/image";
import Link from "next/link";
import { Flow } from "@/components/Flow";
import { HeroPlate } from "@/components/HeroPlate";
import { Marquee } from "@/components/Marquee";
import { Portrait } from "@/components/Portrait";
import { SkillChips } from "@/components/SkillChips";
import { WorkTabs } from "@/components/WorkTabs";
import { caseStudies, designPieces, experience, exploring, portrait, projects, site, type Project } from "@/lib/content";
import { isDev } from "@/lib/env";
import { evidenceById, legend, skills as skillEvidence } from "@/lib/rudra";

function Rows({ items, heading: Heading = "h4" }: { items: Project[]; heading?: "h3" | "h4" }) {
  return (
    <ul className="rows">
      {items.map((p) => (
        <li key={p.slug}>
          <Heading className="row-title"><a href={p.repo} target="_blank" rel="noreferrer">{p.name}</a></Heading>
          <p>{p.summary}</p>
          <p className="meta">{p.status ?? "Repository"}</p>
        </li>
      ))}
    </ul>
  );
}

function Engineering() {
  const mine = projects.filter((p) => p.category === "engineering");
  return (
    <>
      {mine.filter((p) => p.tier === "featured").map((p) => (
        <article key={p.slug} className={`feature accent-${p.accent}`}>
          <div className="feature-title">
            <h3><Link href={`/work/${p.slug}`}>{p.name}</Link></h3>
            <p className="tagline">{p.tagline}</p>
            <p className="meta">{p.status}</p>
          </div>
          <div className="feature-body">
            <p>{p.summary}</p>
            <Flow steps={p.flow} label={`${p.name} pipeline`} />
            {p.related.length > 0 && (
              <p className="lineage">
                Builds on ideas from{" "}
                {p.related.map((slug, i) => {
                  const r = projects.find((x) => x.slug === slug);
                  return r ? <span key={slug}>{i > 0 && " and "}<Link href={`/work/${slug}`}>{r.name}</Link></span> : null;
                })}
                .
              </p>
            )}
            <p className="actions">
              <Link className="btn btn-lime" href={`/work/${p.slug}`}>Read the {p.name} case study</Link>
              <a href={p.repo} target="_blank" rel="noreferrer">View code</a>
            </p>
          </div>
        </article>
      ))}
      <h3 className="subhead">More engineering work</h3>
      <Rows items={mine.filter((p) => p.tier === "more")} />
      <details className="archive">
        <summary>Archive of earlier and smaller repositories</summary>
        <Rows items={projects.filter((p) => p.tier === "archive")} />
      </details>
    </>
  );
}

function Design() {
  if (designPieces.length > 0) {
    return (
      <div className="gallery">
        {designPieces.map((d) => (
          <figure key={d.title}>
            <div className="gallery-frame">
              <Image src={d.image} alt={d.alt} fill sizes="(min-width: 800px) 50vw, 100vw" />
            </div>
            <figcaption>
              <h3>{d.title}</h3>
              <p>{d.brief}</p>
              <p className="meta">{d.role}, {d.year}. {d.tools.join(", ")}</p>
            </figcaption>
          </figure>
        ))}
      </div>
    );
  }
  return (
    <div className="design-empty">
      <p className="lead">I headed graphic design for my college Robotics Club, working in Figma, Canva and Adobe Illustrator.</p>
      <p>Selected pieces are not published here yet.</p>
      {isDev && (
        <ul className="slots" aria-label="Development placeholders">
          {[1, 2, 3].map((n) => <li key={n}>Design piece {n}<br />Add to content/design.yaml<br />(shown in development only)</li>)}
        </ul>
      )}
    </div>
  );
}

export default function Home() {
  const { profile, contact } = site;
  const missing = [!contact.email && "email", !contact.phone && "phone number", !contact.linkedin && "LinkedIn", !contact.resume && "résumé"].filter(Boolean);
  return (
    <>
      <section className="shell hero">
        <div className="hero-copy">
          <p className="hero-name">{profile.name}</p>
          <h1>{profile.headline}</h1>
          <p className="hero-sub">{profile.subline}</p>
          <p className="hero-intro">{profile.intro}</p>
          <p className="actions">
            <a className="btn btn-lime btn-big" href="#work">See my work</a>
            <a className="btn btn-big" href="#contact">Contact me</a>
          </p>
        </div>
        {portrait ? <Portrait src={portrait.src} alt={portrait.alt} /> : <HeroPlate />}
      </section>

      <Marquee
        label="Areas I work in, and the tools I use"
        tone="lime"
        rows={[
          { look: "outline", words: ["AI systems", "Agentic AI", "Computer vision", "LLM inference", "Distributed systems", "Full-stack", "Robotics"] },
          { look: "solid", reverse: true, words: ["Python", "PyTorch", "FastAPI", "Kafka", "LangGraph", "Next.js", "Docker", "Figma"] },
        ]}
      />

      <section id="work" className="work">
        <div className="shell">
          <h2>Selected work</h2>
          <WorkTabs
            tabs={[
              { id: "engineering", label: "Engineering", panel: <Engineering /> },
              { id: "design", label: "Visual design", panel: <Design /> },
              { id: "experiments", label: "Experiments", panel: <Rows heading="h3" items={projects.filter((p) => p.category === "experiments" && p.tier === "more")} /> },
            ]}
          />
        </div>
      </section>

      <section id="about" className="shell split section">
        <div>
          <h2>About</h2>
          {portrait && <HeroPlate />}
        </div>
        <div className="about">
          {profile.about.map((a) => (
            <div key={a.title}>
              <h3>{a.title}</h3>
              <p>{a.body}</p>
            </div>
          ))}
        </div>
      </section>

      <section id="skills" className="shell section rule">
        <div className="skills-head">
          <h2>Skills</h2>
          <p className="note">Areas I have worked in, not all to the same depth. Select a skill to see what backs it.</p>
        </div>
        <SkillChips
          tones={["lime", "coral", "violet", "ink", "lime", "coral"]}
          groups={skillEvidence.groups.map((g) => ({
            group: g.group,
            items: g.items.map((i) => ({
              label: i.label, classification: i.classification, classification_label: i.classification_label,
              evidence: i.evidence.slice(0, 6), projects: i.projects.slice(0, 6), reasoning: i.reasoning.slice(0, 4),
              limitations: i.limitations.slice(0, 5), areas: i.areas,
              related: i.related.slice(0, 4).map((r) => ({ label: r.label, relation: r.relation })), declared_in: i.declared_in,
            })),
          }))}
          evidence={Object.fromEntries(
            skillEvidence.groups.flatMap((g) => g.items.flatMap((i) => i.evidence.slice(0, 6))).map((id) => [
              id, { description: evidenceById[id].description, permalink: evidenceById[id].permalink, project: evidenceById[id].project_id, status: evidenceById[id].verification_status },
            ]),
          )}
          projects={Object.fromEntries(projects.map((p) => [p.slug, caseStudies.some((c) => c.slug === p.slug)
            ? { name: p.name, href: `/work/${p.slug}`, external: false } : { name: p.name, href: p.repo, external: true }]))}
          meaning={Object.fromEntries(legend.map((l) => [l.id, l.meaning]))}
        />
      </section>

      <section id="evidence" className="evidence-band" aria-labelledby="evidence-h">
        <div className="shell split">
          <h2 id="evidence-h">Explore my work through evidence</h2>
          <div>
            <p>See how my projects, tools and capabilities connect, and what backs each claim, including where it stops. Or paste a job description and see what my work does and does not support.</p>
            <p className="actions">
              <Link className="btn btn-lime" href="/intelligence/match">Match a job description</Link>
              <Link className="btn" href="/intelligence/graph">See how it connects</Link>
              <Link href="/intelligence">All of it</Link>
            </p>
          </div>
        </div>
      </section>

      <section id="experience" className="shell section rule">
        <h2>Experience</h2>
        <ol className="timeline">
          {experience.map((e) => (
            <li key={`${e.title}-${e.role}`} data-upcoming={e.state === "Upcoming"}>
              <div className="timeline-when">
                {e.when && <p>{e.when}</p>}
                <p className="tag">{e.kind}</p>
              </div>
              <div>
                <h3>{e.title}</h3>
                <p className="role">{e.role}{e.state && <span className="state">{e.state}</span>}</p>
              </div>
              <ul>{e.points.map((pt) => <li key={pt}>{pt}</li>)}</ul>
            </li>
          ))}
        </ol>
      </section>

      {exploring.length > 0 && (
        <section id="exploring" className="exploring">
          <div className="shell split">
            <h2>Currently exploring</h2>
            <ul>
              {exploring.map((x) => (
                <li key={x.title}>
                  <p className="meta">{x.stage}</p>
                  <h3>{x.title}</h3>
                  <p>{x.body}</p>
                </li>
              ))}
            </ul>
          </div>
        </section>
      )}

      <Marquee
        label="Design and event work"
        tone="ink"
        rows={[
          { look: "outline", words: ["Graphic design", "Event branding", "Visual communication", "Hackathon organiser", "Robotics club"] },
          { look: "solid", reverse: true, words: ["Figma", "Canva", "Adobe Illustrator", "LOOP 2.0", "e-Yantra", "RoboMania"] },
        ]}
      />

      <section id="contact" className="contact">
        <div className="shell">
          <h2>Have a system to build or an idea to give shape?</h2>
          <p>I’m looking for engineering and research opportunities, and open to design collaborations.</p>
          <ul className="contact-links">
            {contact.email && <li><a href={`mailto:${contact.email}`}>Email</a></li>}
            <li><a href={contact.github} target="_blank" rel="noreferrer">GitHub</a></li>
            {contact.linkedin && <li><a href={contact.linkedin} target="_blank" rel="noreferrer">LinkedIn</a></li>}
            {contact.resume && <li><a href={contact.resume} download>Download résumé</a></li>}
          </ul>
          {contact.phone && (
            <p className="contact-phone">Call or WhatsApp: <a href={`tel:${contact.phone.replace(/[^+\d]/g, "")}`}>{contact.phone}</a></p>
          )}
          {isDev && missing.length > 0 && (
            <p className="dev-note">Development only: add your {missing.join(", ")} in content/site.yaml.</p>
          )}
        </div>
      </section>
    </>
  );
}
