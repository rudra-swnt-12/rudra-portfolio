import type { Metadata } from "next";
import { GraphExplorer } from "@/components/GraphExplorer";
import { caseStudies } from "@/lib/content";

export const metadata: Metadata = {
  title: "Knowledge graph",
  description: "Walk through how my projects, tools, capabilities and evidence connect.",
  alternates: { canonical: "/intelligence/graph" },
};

export default function Graph() {
  return (
    <div className="shell intel-page">
      <h1>How my work connects</h1>
      <p className="lead">Pick any node to see what it is linked to. The list beside the diagram has every connection, and works with a keyboard.</p>
      <GraphExplorer caseStudies={caseStudies.map((p) => p.slug)} />
    </div>
  );
}
