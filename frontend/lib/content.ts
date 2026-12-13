// Server-only: reads the shared ../content files and validates them at build time.
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { parse } from "yaml";
import { z } from "zod";

const text = z.string().min(1);

const projectSchema = z
  .object({
    slug: z.string().regex(/^[a-z0-9-]+$/),
    name: text,
    tagline: text.optional(),
    category: z.enum(["engineering", "experiments"]),
    tier: z.enum(["featured", "lineage", "more", "archive"]),
    status: text.optional(),
    repo: z.url(),
    accent: z.enum(["lime", "coral", "violet"]).default("lime"),
    summary: text,
    problem: text.optional(),
    approach: text.optional(),
    flow: z.array(text).default([]),
    implemented: z.array(text).default([]),
    challenges: z.array(text).default([]),
    limits: z.array(text).default([]),
    stack: z.array(text).default([]),
    related: z.array(text).default([]),
    public: z.boolean(),
  })
  .refine(
    (p) => !["featured", "lineage"].includes(p.tier) || (p.problem && p.approach && p.status && p.limits.length),
    { message: "Featured and lineage projects need problem, approach, status and limits." },
  );

const siteSchema = z.object({
  profile: z.object({
    name: text, headline: text, subline: text, intro: text,
    about: z.array(z.object({ title: text, body: text })),
  }),
  contact: z.object({
    email: z.union([z.email(), z.literal("")]),
    phone: z.string().default(""),
    linkedin: z.union([z.url(), z.literal("")]),
    resume: z.string(),
    github: z.url(),
  }),
  skills: z.array(z.object({ group: text, items: z.array(text) })),
  experience: z.array(
    z.object({
      when: z.string(), title: text, role: text, kind: text, state: z.string(),
      points: z.array(text), public: z.boolean(),
    }),
  ),
  exploring: z.array(z.object({ title: text, stage: text, body: text, public: z.boolean() })),
});

const designSchema = z.object({
  pieces: z.array(
    z.object({
      title: text, year: z.string(), brief: text, role: text, tools: z.array(text),
      image: z.string().startsWith("/"), alt: text, public: z.boolean(),
    }),
  ),
});

function load<T>(file: string, schema: z.ZodType<T>): T {
  const raw = readFileSync(path.join(process.cwd(), "..", "content", file), "utf8");
  return schema.parse(parse(raw));
}

export type Project = z.infer<typeof projectSchema>;

export const site = load("site.yaml", siteSchema);
export const experience = site.experience.filter((e) => e.public);
export const exploring = site.exploring.filter((e) => e.public);
export const projects = load("projects.yaml", z.object({ projects: z.array(projectSchema) }))
  .projects.filter((p) => p.public);
export const designPieces = load("design.yaml", designSchema).pieces.filter((p) => p.public);
export const caseStudies = projects.filter((p) => p.tier === "featured" || p.tier === "lineage");

// Drop your photo at frontend/public/rudra.jpg (or .jpeg, .png, .webp). No other setup.
const photoFile = ["rudra.jpg", "rudra.jpeg", "rudra.png", "rudra.webp"].find((name) =>
  existsSync(path.join(process.cwd(), "public", name)),
);
export const portrait = photoFile ? { src: `/${photoFile}`, alt: "Portrait of Rudra Sawant" } : null;
