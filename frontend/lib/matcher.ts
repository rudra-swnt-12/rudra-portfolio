// Browser port of rudra-mcp/src/rudra_mcp/matching.py.
//
// This file holds NO business rules. Aliases, patterns and every assessment arrive in the
// matcher index that Python generates. It only runs the same fixed procedure on that data.
// `pnpm parity` checks it against Python's output for shared job descriptions.
// Keep this file free of imports so Node can run it directly.

export type Assessment = {
  entity: string; label: string; classification: string; classification_label: string;
  evidence: string[]; projects: string[]; reasoning: string[]; limitations: string[];
  related: { id: string; label: string; relation: string; projects: string[] }[];
  nearby: string[]; also: string[];
};

export type MatcherIndex = {
  schema_version: string;
  patterns: Record<string, string>;
  heading_max_words: number;
  other_heading_max_chars: number;
  jd_max_chars: number;
  aliases: [string, string][];
  assessments: Record<string, Assessment>;
  evidence: Record<string, { id: string; project: string | null; type: string; status: string; description: string; source: string | null }>;
  projects: Record<string, { name: string; tagline: string | null; tier: string }>;
  classes: string[];
  class_labels: Record<string, string>;
  class_meaning: Record<string, string>;
  standing_limitations: string[];
};

export type Requirement = Omit<Assessment, "entity"> & { entity: string; matched: string; level: "mandatory" | "unspecified" | "preferred" };

export type MatchResult = {
  schema_version: string;
  assessed: number;
  by_class: Record<string, number>;
  requirements: Requirement[];
  eligibility: { kind: string; text: string }[];
  projects: { slug: string; name: string; tagline: string | null; direct: string[]; related: string[] }[];
  standing_limitations: string[];
};

const LEVEL_RANK: Record<string, number> = { mandatory: 0, unspecified: 1, preferred: 2 };

export function normalize(text: string): string {
  return text.toLowerCase().replace(/[’‘]/g, "'").replace(/[-_/]/g, " ").replace(/\s+/g, " ").trim();
}

const isAlnum = (ch: string) => (ch >= "a" && ch <= "z") || (ch >= "0" && ch <= "9");
const test = (pattern: string, s: string) => new RegExp(pattern).test(s);

function scanLine(s: string, aliases: [string, string][]) {
  const taken = new Array<boolean>(s.length).fill(false);
  const hits: { pos: number; alias: string; entity: string }[] = [];
  for (const [alias, entity] of aliases) {
    let from = 0;
    for (;;) {
      const i = s.indexOf(alias, from);
      if (i < 0) break;
      from = i + 1;
      const j = i + alias.length;
      if (i > 0 && isAlnum(s[i - 1])) continue;
      if (j < s.length && isAlnum(s[j])) continue;
      let blocked = false;
      for (let k = i; k < j; k++) if (taken[k]) { blocked = true; break; }
      if (blocked) continue;
      for (let k = i; k < j; k++) taken[k] = true;
      hits.push({ pos: i, alias, entity });
    }
  }
  hits.sort((a, b) => a.pos - b.pos);
  return hits;
}

function heading(norm: string, idx: MatcherIndex): [string, string] | null {
  const pats = idx.patterns;
  const colon = norm.indexOf(":");
  const head = colon >= 0 ? norm.slice(0, colon) : norm;
  const rest = colon >= 0 ? norm.slice(colon + 1).trim() : "";
  const words = head.split(/\s+/).filter(Boolean);
  if (words.length > 0 && words.length <= idx.heading_max_words) {
    if (test(pats.preferred_heading, head)) return ["preferred", rest];
    if (test(pats.required_heading, head)) return ["mandatory", rest];
    if (colon >= 0 && !rest && head.length <= idx.other_heading_max_chars) return ["unspecified", ""];
  }
  return null;
}

export function match(input: string, idx: MatcherIndex): MatchResult {
  const text = input.slice(0, idx.jd_max_chars);
  const pats = idx.patterns;
  let state = "unspecified";
  const found = new Map<string, { entity: string; matched: string; level: string }>();
  const order: string[] = [];
  const eligibility: { kind: string; text: string }[] = [];
  const seenElig = new Set<string>();

  for (const raw of text.split("\n")) {
    const stripped = raw.trim();
    if (!stripped) continue;
    let norm = normalize(stripped);
    norm = norm.replace(new RegExp(pats.bullet), "");
    norm = norm.replace(new RegExp(pats.numbering), "").trim();
    if (!norm) continue;
    const head = heading(norm, idx);
    if (head) {
      state = head[0];
      norm = head[1];
      if (!norm) continue;
    }
    let level = state;
    if (test(pats.inline_required, norm)) level = "mandatory";
    else if (test(pats.inline_preferred, norm)) level = "preferred";
    for (const kind of ["years", "degree"]) {
      if (test(pats[kind], norm)) {
        const line = stripped.slice(0, 200);
        const tag = `${kind}|${line}`;
        if (!seenElig.has(tag)) { seenElig.add(tag); eligibility.push({ kind, text: line }); }
      }
    }
    for (const hit of scanLine(norm, idx.aliases)) {
      const cur = found.get(hit.entity);
      if (!cur) {
        found.set(hit.entity, { entity: hit.entity, matched: hit.alias, level });
        order.push(hit.entity);
      } else if (LEVEL_RANK[level] < LEVEL_RANK[cur.level]) cur.level = level;
    }
  }

  const classRank = (c: string) => idx.classes.indexOf(c);
  const requirements = order.map((entity, n) => {
    const a = idx.assessments[entity];
    const f = found.get(entity)!;
    const req = {
      entity, label: a.label, matched: f.matched, level: f.level, classification: a.classification,
      classification_label: a.classification_label, evidence: a.evidence, projects: a.projects,
      reasoning: a.reasoning, limitations: a.limitations, related: a.related, nearby: a.nearby, also: a.also,
    } as Requirement;
    return { n, req };
  });
  requirements.sort((x, y) =>
    LEVEL_RANK[x.req.level] - LEVEL_RANK[y.req.level] ||
    classRank(x.req.classification) - classRank(y.req.classification) || x.n - y.n);
  const reqs = requirements.map((r) => r.req);

  const by_class: Record<string, number> = {};
  for (const c of idx.classes) by_class[c] = 0;
  for (const r of reqs) by_class[r.classification] += 1;

  const cover = new Map<string, { direct: string[]; related: string[] }>();
  for (const r of reqs) {
    if (["direct_evidence", "inferred", "transferable"].includes(r.classification)) {
      const bucket = r.classification !== "transferable" ? "direct" : "related";
      for (const slug of r.projects) {
        if (!cover.has(slug)) cover.set(slug, { direct: [], related: [] });
        cover.get(slug)![bucket].push(r.label);
      }
    }
  }
  const projects: MatchResult["projects"] = [];
  for (const [slug, c] of cover) {
    const meta = idx.projects[slug];
    if (meta) projects.push({ slug, name: meta.name, tagline: meta.tagline, direct: c.direct, related: c.related });
  }
  projects.sort((a, b) =>
    b.direct.length - a.direct.length || b.related.length - a.related.length ||
    (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));

  return {
    schema_version: idx.schema_version, assessed: reqs.length, by_class, requirements: reqs,
    eligibility, projects: projects.slice(0, 6), standing_limitations: idx.standing_limitations,
  };
}
