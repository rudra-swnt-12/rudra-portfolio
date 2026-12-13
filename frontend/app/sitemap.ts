import type { MetadataRoute } from "next";
import { caseStudies } from "@/lib/content";
import { SITE_URL } from "@/lib/env";

export default function sitemap(): MetadataRoute.Sitemap {
  return ["", "/intelligence", "/intelligence/match", "/intelligence/graph", "/intelligence/evidence", "/intelligence/connect", ...caseStudies.map((p) => `/work/${p.slug}`)].map((path) => ({ url: `${SITE_URL}${path}` }));
}
