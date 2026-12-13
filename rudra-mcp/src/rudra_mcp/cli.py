"""Command line: validate, build, check, match, candidates."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .exporters import build, check
from .loader import ContentError, load_corpus
from .matching import build_index, match
from .reasoning import Reasoner

ROOT = Path(__file__).resolve().parents[3]  # portfolio/
DEFAULT_CONTENT = ROOT / "content"
DEFAULT_OUT = ROOT / "frontend" / "public"


def _mcp_description():
    from .mcp_server import describe
    return describe()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="rudra-mcp")
    ap.add_argument("--content", default=str(DEFAULT_CONTENT))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--site-url", default="", help="Prefix for links in llms.txt. Default: relative.")
    ap.add_argument("--http", action="store_true", help="Serve streamable HTTP instead of stdio.")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    sub = ap.add_subparsers(dest="cmd")  # no subcommand: run the MCP server
    sub.add_parser("validate", help="Check every content file and cross-reference.")
    sub.add_parser("build", help="Regenerate all public artefacts.")
    sub.add_parser("check", help="Fail if generated artefacts are missing or out of date.")
    m = sub.add_parser("match", help="Assess a job description from a file or stdin.")
    m.add_argument("file", nargs="?")
    c = sub.add_parser("candidates", help="List claims that have no reviewed evidence yet.")
    c.add_argument("--repo", action="append", default=[], metavar="SLUG=PATH",
                   help="Also scan a local checkout for dependency and import evidence.")
    args = ap.parse_args(argv)

    if args.cmd is None:
        from .mcp_server import serve
        serve(args.http, args.host, args.port)
        return 0
    try:
        if args.cmd == "validate":
            corpus = load_corpus(args.content)
            rs = Reasoner(corpus)
            print(f"ok: {len(corpus.entities)} entities, {len(corpus.evidence)} public evidence "
                  f"records, {len(corpus.projects)} public projects")
            print("classification counts:", json.dumps(rs.class_counts()))
            return 0
        if args.cmd == "build":
            changed = build(args.content, args.out, args.site_url, _mcp_description())
            print("changed:" if changed else "already up to date", *changed, sep="\n  " if changed else "")
            return 0
        if args.cmd == "check":
            stale = check(args.content, args.out, args.site_url, _mcp_description())
            if stale:
                print("Generated files are out of date. Run: uv run rudra-mcp build\n  "
                      + "\n  ".join(stale), file=sys.stderr)
                return 1
            print("generated files are up to date")
            return 0
        if args.cmd == "match":
            corpus = load_corpus(args.content)
            text = Path(args.file).read_text(encoding="utf8") if args.file else sys.stdin.read()
            print(json.dumps(match(text, build_index(corpus, Reasoner(corpus))), indent=1))
            return 0
        if args.cmd == "candidates":
            from .extract import candidates
            print(json.dumps(candidates(args.content, dict(r.split("=", 1) for r in args.repo)),
                             indent=1))
            return 0
    except ContentError as e:
        print(f"Content error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
