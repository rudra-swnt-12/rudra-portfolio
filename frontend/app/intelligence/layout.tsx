import Link from "next/link";

const LINKS = [
  ["Overview", "/intelligence"], ["Match a job", "/intelligence/match"], ["Graph", "/intelligence/graph"],
  ["Evidence", "/intelligence/evidence"], ["Agent access", "/intelligence/connect"],
] as const;

export default function IntelligenceLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <nav className="intel-nav" aria-label="Intelligence">
        <div className="shell">
          <ul>{LINKS.map(([label, href]) => <li key={href}><Link href={href}>{label}</Link></li>)}</ul>
        </div>
      </nav>
      {children}
    </>
  );
}
