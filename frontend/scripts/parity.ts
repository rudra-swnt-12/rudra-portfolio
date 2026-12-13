// Fails if the browser matcher and the Python matcher disagree. Run: pnpm parity
import { readFileSync } from "node:fs";
import { isDeepStrictEqual } from "node:util";
import { match, type MatcherIndex } from "../lib/matcher.ts";

const read = (p: string) => JSON.parse(readFileSync(new URL(p, import.meta.url), "utf8"));
const idx = read("../public/rudra/matcher-index.json") as MatcherIndex;
const cases = read("../../rudra-mcp/tests/fixtures/jd_cases.json") as Record<string, string>;
const golden = read("../../rudra-mcp/tests/fixtures/golden.json") as Record<string, unknown>;

let bad = 0;
for (const [name, text] of Object.entries(cases)) {
  const ok = isDeepStrictEqual(JSON.parse(JSON.stringify(match(text, idx))), golden[name]);
  console.log(`${ok ? "ok  " : "FAIL"} ${name}`);
  if (!ok) bad++;
}
process.exit(bad ? 1 : 0);
