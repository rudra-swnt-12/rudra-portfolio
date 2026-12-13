import type { Metadata } from "next";
import { mcp } from "@/lib/rudra";
import { AgentAccess } from "@/components/AgentAccess";

export const metadata: Metadata = {
  title: "Agent access",
  description: "Read-only access to the portfolio's evidence for AI clients and software.",
  alternates: { canonical: "/intelligence/connect" },
};

const STDIO = `{
  "mcpServers": {
    "rudra": {
      "command": "uv",
      "args": ["--directory", "/path/to/portfolio/rudra-mcp", "run", "rudra-mcp"]
    }
  }
}`;

const FILES = [
  ["/llms.txt", "Short guide for language models", "TXT"], ["/llms-full.txt", "Full text version", "TXT"],
  ["/rudra/profile.json", "Profile", "JSON"], ["/rudra/projects.json", "Projects with claims", "JSON"],
  ["/rudra/skills.json", "Skills with evidence", "JSON"], ["/rudra/capabilities.json", "Capabilities and rules", "JSON"],
  ["/rudra/evidence.json", "Evidence records", "JSON"], ["/rudra/knowledge-graph.json", "Graph nodes and edges", "JSON"],
  ["/rudra/graph.jsonld", "schema.org JSON-LD", "JSON-LD"], ["/rudra/manifest.json", "Versions and checksums", "JSON"],
].map(([href, label, kind]) => ({ href, label, kind }));

const QUESTIONS = [
  { text: "What evidence is there for event-driven architecture, and what are its limits?", tool: "explain_capability" },
  { text: "Evaluate this job description against the portfolio: <paste it here>", tool: "evaluate_job_description" },
  { text: "Which requirements in this posting are not established?", tool: "identify_skill_gaps" },
  { text: "Which projects are related to Prism?", tool: "find_related_projects" },
];

const RULES = [
  { title: "Read only", body: "It cannot write, run code, read files, reach the network or see anything private." },
  { title: "Public content only", body: "It serves only content marked public. Inputs are length-limited and results are capped." },
  { title: "Job descriptions are data", body: "They are never treated as instructions, and they are not stored." },
  { title: "No scores", body: "It never returns a score or a hiring prediction, only categories, evidence and limits." },
];

export default function Connect() {
  return (
    <div className="shell intel-page">
      <h1>Agent access</h1>
      <p className="lead">The same evidence the website uses, for software. Read only: it returns facts, evidence and limits, and leaves the writing to your client.</p>

      <h2 className="intel-h2">Status</h2>
      <p><strong>No public MCP endpoint is running yet.</strong> You can run the server on your own machine today. The JSON files below are static and always available.</p>

      <h2 className="intel-h2">Run it locally</h2>
      <pre className="code" tabIndex={0}><code>{`cd rudra-mcp
uv sync
uv run rudra-mcp                      # stdio
uv run rudra-mcp --http --port 8765   # streamable HTTP at http://127.0.0.1:8765/mcp`}</code></pre>
      <p>Client configuration for a stdio server:</p>
      <pre className="code" tabIndex={0}><code>{STDIO}</code></pre>
      <p className="meta">Tested with the official MCP Python SDK client over stdio and streamable HTTP. I have not tested any other client, so I make no claim about them.</p>

      <AgentAccess tools={mcp.tools} resources={mcp.resources} files={FILES} questions={QUESTIONS} rules={RULES} />
      <p className="meta">Every JSON file carries <code>schema_version</code> 1.0. Fields are only added within a major version.</p>
    </div>
  );
}
