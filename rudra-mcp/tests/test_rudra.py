import json
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from rudra_mcp.exporters import build, check, render
from rudra_mcp.graph import build_graph
from rudra_mcp.loader import ContentError, load_corpus
from rudra_mcp.matching import build_index, match
from rudra_mcp.reasoning import Reasoner
from rudra_mcp.schema import CLASSES

HERE = Path(__file__).parent
CONTENT = HERE.parents[1] / "content"
PUBLIC = HERE.parents[1] / "frontend" / "public"


@pytest.fixture(scope="module")
def corpus():
    return load_corpus(CONTENT)


@pytest.fixture(scope="module")
def rs(corpus):
    return Reasoner(corpus)


@pytest.fixture(scope="module")
def idx(corpus, rs):
    return build_index(corpus, rs)


# ---- schema and integrity ---------------------------------------------------------------------
def test_content_loads_and_ids_are_stable(corpus):
    assert "apache-kafka" in corpus.entities and "model-serving" in corpus.entities
    ids = [e.id for e in corpus.evidence]
    assert len(ids) == len(set(ids))


def test_graph_edges_reference_real_nodes(corpus, rs):
    g = build_graph(corpus, rs)
    node_ids = {n["id"] for n in g["nodes"]}
    assert all(e["source"] in node_ids and e["target"] in node_ids for e in g["edges"])
    assert len(node_ids) == len(g["nodes"])


def test_every_reviewed_claim_has_a_project_or_source(corpus):
    for e in corpus.evidence:
        if e.status == "reviewed":
            assert e.project or e.source_note, e.id


def test_unknown_entity_is_rejected(tmp_path):
    shutil.copytree(CONTENT, tmp_path / "c")
    p = tmp_path / "c" / "evidence.yaml"
    p.write_text(p.read_text().replace("supports: [python]", "supports: [pythn]", 1))
    with pytest.raises(ContentError, match="unknown entity"):
        load_corpus(tmp_path / "c")


def test_bad_yaml_gives_a_readable_error(tmp_path):
    shutil.copytree(CONTENT, tmp_path / "c")
    (tmp_path / "c" / "capabilities.yaml").write_text("capabilities: [")
    with pytest.raises(ContentError, match="not valid YAML"):
        load_corpus(tmp_path / "c")


# ---- negative tests: the engine must not overclaim -----------------------------------------------
def test_declared_dependency_is_not_evidence(rs):
    # Supabase appears only in a project's stack list.
    assert rs.assessment("supabase").classification == "self_reported"
    assert rs.assessment("websockets").classification == "self_reported"


def test_code_that_never_runs_does_not_count(rs):
    assert rs.assessment("pgvector").classification == "self_reported"


def test_learning_interest_is_not_experience(rs):
    a = rs.assessment("c-plus-plus")
    assert a.classification != "direct_evidence" and "exploring" in a.also


def test_experimental_work_never_becomes_production_claim(rs):
    for eid in ("mlops", "distributed-inference", "kubernetes"):
        assert rs.assessment(eid).classification in ("transferable", "not_established")
    a = rs.assessment("event-driven-systems")
    assert a.classification == "inferred" and a.limitations


def test_parent_category_is_not_proficiency(rs):
    assert rs.assessment("artificial-intelligence").classification == "transferable"
    assert rs.assessment("machine-learning").classification != "direct_evidence"


def test_missing_skill_is_not_marked_demonstrated(rs):
    for eid in ("kubernetes", "aws", "terraform", "java"):
        assert rs.assessment(eid).classification == "not_established"


def test_every_direct_claim_cites_reviewed_evidence(rs):
    for a in rs.assessments.values():
        if a.classification == "direct_evidence":
            assert a.evidence and all(rs.evidence[e].status == "reviewed" for e in a.evidence)


def test_inferred_claims_carry_rules_and_limits(rs):
    for a in rs.assessments.values():
        if a.classification == "inferred":
            assert a.rules and a.limitations


# ---- matcher ---------------------------------------------------------------------------------------
def test_eval_set(idx):
    cases = yaml.safe_load((HERE / "eval_requirements.yaml").read_text())
    wrong = []
    for c in cases:
        res = match(f"Requirements:\n- {c['term']}", idx)
        got = res["requirements"][0]["classification"] if res["requirements"] else None
        if got != c["expect"]:
            wrong.append((c["term"], c["expect"], got))
    assert not wrong, wrong


def test_noise_matches_nothing_and_degrees_are_not_assessed(idx):
    assert match("Our rich culture and free snacks.", idx)["assessed"] == 0
    res = match("Requirements:\n- 5+ years of Python\n- Bachelor's degree", idx)
    assert {e["kind"] for e in res["eligibility"]} == {"years", "degree"}
    assert [r["label"] for r in res["requirements"]] == ["Python"]


def test_levels(idx):
    res = match("Required: FastAPI\nNice to have:\n- Kafka\nPython is a plus", idx)
    lv = {r["label"]: r["level"] for r in res["requirements"]}
    assert lv == {"FastAPI": "mandatory", "Apache Kafka": "preferred", "Python": "preferred"}


def test_golden(idx):
    golden = json.loads((HERE / "fixtures/golden.json").read_text())
    cases = json.loads((HERE / "fixtures/jd_cases.json").read_text())
    for k, text in cases.items():
        assert match(text, idx) == golden[k], f"{k}: run tests/make_golden.py if this was intended"


def test_no_scores_anywhere(idx):
    res = match(json.loads((HERE / "fixtures/jd_cases.json").read_text())["ml-platform"], idx)

    def keys(x):
        if isinstance(x, dict):
            for k, v in x.items():
                yield k
                yield from keys(v)
        elif isinstance(x, list):
            for v in x:
                yield from keys(v)

    assert not {k for k in keys(res) if any(w in k for w in ("score", "probability", "percent", "rating"))}
    # every number in the summary is a plain count of assessed requirements
    assert sum(res["by_class"].values()) == res["assessed"]


# ---- public content filtering, across every interface -------------------------------------------------
def test_private_content_reaches_no_interface(tmp_path):
    root = tmp_path / "c"
    shutil.copytree(CONTENT, root)
    marker = "ZZPRIVATEMARKERZZ"
    p = root / "projects.yaml"
    data = yaml.safe_load(p.read_text())
    data["projects"].append({"slug": "secret", "name": marker, "category": "engineering",
        "tier": "archive", "repo": "https://github.com/x/y", "summary": marker, "public": False,
        "stack": ["Kubernetes"]})
    p.write_text(yaml.safe_dump(data))
    e = root / "evidence.yaml"
    ev = yaml.safe_load(e.read_text())
    ev["evidence"].append({"id": "ev-secret", "project": "secret", "type": "source_code",
        "facts": [], "supports": ["kubernetes"], "description": marker, "status": "reviewed"})
    e.write_text(yaml.safe_dump(ev))
    s = root / "site.yaml"
    site = yaml.safe_load(s.read_text())
    assert all("Neural-symbolic" not in x["title"] for x in site["exploring"] if x["public"])
    s.write_text(yaml.safe_dump(site))
    out = tmp_path / "out"
    build(root, out)
    corpus = load_corpus(root)
    assert corpus.dropped["projects"] == 1 and corpus.dropped["evidence"] >= 1
    blob = "".join(f.read_text() for f in out.rglob("*") if f.is_file())
    assert marker not in blob
    assert "Neural-symbolic" not in blob and "Active behavioural" not in blob
    # Kubernetes must still be "not established" because the only evidence was private.
    rs = Reasoner(corpus)
    assert rs.assessment("kubernetes").classification == "not_established"


def test_private_content_absent_from_mcp(tmp_path, monkeypatch):
    import asyncio

    from rudra_mcp import mcp_server
    mcp_server._state.clear()
    srv = mcp_server.build_server()

    async def run():
        out = []
        for name, args in [("get_research_context", {}), ("get_experience", {}),
                           ("list_projects", {"limit": 25}), ("get_capabilities", {})]:
            out.append(str(await srv.call_tool(name, args)))
        out.append(str(await srv.read_resource("rudra://evidence")))
        return "".join(out)

    blob = asyncio.run(run())
    assert "Neural-symbolic" not in blob and "Active behavioural" not in blob


# ---- artefacts ----------------------------------------------------------------------------------------
def test_generated_artifacts_are_fresh():
    from rudra_mcp.mcp_server import describe
    assert check(CONTENT, PUBLIC, mcp_description=describe()) == []


def test_artifacts_carry_schema_version(corpus):
    for rel, text in render(corpus).items():
        if rel.endswith(".json"):
            data = json.loads(text)
            if rel.endswith("graph.jsonld"):
                assert data["@context"] == "https://schema.org"
            else:
                assert data["schema_version"] == "1.0", rel


def test_class_vocabulary_is_closed(corpus):
    blob = json.loads(render(corpus)["rudra/capabilities.json"])
    seen = {c["classification"] for c in blob["capabilities"] + blob["technologies"]}
    assert seen <= set(CLASSES)


# ---- MCP over a real client -----------------------------------------------------------------------------
def test_mcp_stdio_roundtrip():
    code = (
        "import asyncio,json\n"
        "from mcp import ClientSession, StdioServerParameters\n"
        "from mcp.client.stdio import stdio_client\n"
        "async def main():\n"
        " p=StdioServerParameters(command='rudra-mcp')\n"
        " async with stdio_client(p) as (r,w):\n"
        "  async with ClientSession(r,w) as s:\n"
        "   await s.initialize()\n"
        "   t=await s.list_tools()\n"
        "   assert all(x.annotations and x.annotations.read_only_hint for x in t.tools)\n"
        "   a=await s.call_tool('explain_capability',{'name':'kubernetes'})\n"
        "   d=json.loads(a.content[0].text)\n"
        "   assert d['matched_capabilities'][0]['classification']=='not_established'\n"
        "   b=await s.call_tool('evaluate_job_description',{'text':'x'})\n"
        "   assert b.is_error\n"
        "   print('ok')\n"
        "asyncio.run(main())\n"
    )
    r = subprocess.run(["python", "-c", code], capture_output=True, text=True, timeout=60)
    assert r.stdout.strip().endswith("ok"), r.stdout + r.stderr


def test_mcp_streamable_http_roundtrip():
    import socket
    import time
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = subprocess.Popen(["rudra-mcp", "--http", "--port", str(port)],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    code = (
        "import asyncio,json\n"
        "from mcp import ClientSession\n"
        "from mcp.client.streamable_http import streamable_http_client\n"
        "async def main():\n"
        f" async with streamable_http_client('http://127.0.0.1:{port}/mcp') as (r,w):\n"
        "  async with ClientSession(r,w) as s:\n"
        "   await s.initialize()\n"
        "   a=await s.call_tool('identify_skill_gaps',{'text':'Requirements:\\n- Kubernetes'})\n"
        "   assert json.loads(a.content[0].text)['gaps'][0]['label']=='Kubernetes'\n"
        "   print('ok')\n"
        "asyncio.run(main())\n"
    )
    try:
        out = ""
        for _ in range(10):
            time.sleep(1)
            r = subprocess.run(["python", "-c", code], capture_output=True, text=True, timeout=30)
            out = r.stdout + r.stderr
            if r.stdout.strip().endswith("ok"):
                return
        raise AssertionError(out)
    finally:
        server.terminate()


def test_tool_docs_cover_every_tool_and_examples_match_schemas():
    from rudra_mcp.mcp_server import describe
    d = describe()
    assert all(t["category"] and t["description"] for t in d["tools"])
    for t in d["tools"]:
        names = {a["name"] for a in t["arguments"]}
        assert set(t["example"]) <= names, t["name"]
        assert {a["name"] for a in t["arguments"] if a["required"]} <= set(t["example"]), t["name"]
    assert all(r["description"] for r in d["resources"])
