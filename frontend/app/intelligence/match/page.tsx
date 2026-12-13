import type { Metadata } from "next";
import { Matcher } from "@/components/Matcher";
import { caseStudies } from "@/lib/content";

export const metadata: Metadata = {
  title: "Match a job description",
  description: "Paste a job description and see which requirements my projects support, with the evidence and its limits.",
  alternates: { canonical: "/intelligence/match" },
};

export default function Match() {
  return (
    <div className="shell intel-page">
      <h1>Match a job description</h1>
      <p className="lead">See which requirements my work supports, which it only touches, and which it does not. Nothing here predicts a hiring outcome.</p>
      <Matcher caseStudies={caseStudies.map((p) => p.slug)} />
    </div>
  );
}
