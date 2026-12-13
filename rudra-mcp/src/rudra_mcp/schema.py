"""Content schemas. Every YAML file is validated against these. Typos fail loudly."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SCHEMA_VERSION = "1.0"

# Order matters: earlier entries are stronger. The numbers are only an ordering,
# never shown to visitors and never turned into a score.
CLASSES = (
    "direct_evidence",
    "inferred",
    "transferable",
    "self_reported",
    "exploring",
    "not_established",
)

CLASS_LABELS = {
    "direct_evidence": "Direct evidence",
    "inferred": "Inferred capability",
    "transferable": "Transferable capability",
    "self_reported": "Self-reported",
    "exploring": "Exploring",
    "not_established": "Not established",
}

CLASS_MEANING = {
    "direct_evidence": "Reviewed source code or an artefact shows this was implemented.",
    "inferred": "Follows from several reviewed pieces of evidence under an explicit rule.",
    "transferable": "Related work exists, but nothing demonstrates this exact thing.",
    "self_reported": "Stated by Rudra or listed in a project, with no reviewed implementation.",
    "exploring": "Currently being studied. Not yet used in a finished project.",
    "not_established": "The portfolio contains no evidence for this.",
}


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Capability(Strict):
    id: str = Field(pattern=r"^[a-z0-9-]+$")
    label: str
    parent: str | None = None
    aliases: list[str] = []
    related: list[str] = []
    description: str | None = None


class Technology(Strict):
    id: str = Field(pattern=r"^[a-z0-9-]+$")
    label: str
    kind: str
    aliases: list[str] = []
    domains: list[str] = []
    related: list[str] = []
    jd: bool = True  # False: never looked for in job descriptions


class Rule(Strict):
    id: str
    all_facts: list[str] = Field(min_length=1)
    yields: list[str] = Field(min_length=1)
    explanation: str
    limitations: list[str] = []


class Vocabulary(Strict):
    capabilities: list[Capability]
    technologies: list[Technology]
    external: list[Technology] = []
    rules: list[Rule] = []
    skill_map: dict[str, list[str]] = {}


class EvidenceRecord(Strict):
    id: str
    project: str | None
    type: Literal[
        "source_code",
        "configuration",
        "repository_metadata",
        "repository_description",
        "documentation",
        "design_artifact",
    ]
    facts: list[str] = []
    supports: list[str] = []
    description: str
    status: Literal["reviewed", "pending_review"]
    method: str = "static_source_reading"
    reviewed_at: str | None = None
    file_path: str | None = None
    commit_sha: str | None = Field(default=None, pattern=r"^[0-9a-f]{40}$")
    source_note: str | None = None
    limitations: list[str] = []


class ExperienceEvidence(Strict):
    id: str
    experience: str  # "title | role"
    supports: list[str]
    description: str
    limitations: list[str] = []


class ExploringEntry(Strict):
    title: str
    supports: list[str]


class EvidenceFile(Strict):
    defaults: dict[str, str] = {}
    evidence: list[EvidenceRecord]
    experience_evidence: list[ExperienceEvidence] = []
    exploring_map: list[ExploringEntry] = []


# ---- the site files (only the parts Rudra MCP reads) ----------------------------------------


class _Loose(BaseModel):
    model_config = ConfigDict(extra="ignore")


class SiteProject(_Loose):
    slug: str
    name: str
    tagline: str | None = None
    category: str
    tier: str
    status: str | None = None
    repo: str
    summary: str
    problem: str | None = None
    approach: str | None = None
    flow: list[str] = []
    implemented: list[str] = []
    challenges: list[str] = []
    limits: list[str] = []
    stack: list[str] = []
    related: list[str] = []
    public: bool


class SiteExperience(_Loose):
    when: str = ""
    title: str
    role: str
    kind: str
    state: str = ""
    points: list[str] = []
    public: bool


class SiteExploring(_Loose):
    title: str
    stage: str
    body: str
    public: bool


class SiteSkillGroup(_Loose):
    group: str
    items: list[str]


class SiteProfile(_Loose):
    name: str
    headline: str
    subline: str
    intro: str
    about: list[dict[str, str]] = []


class SiteContact(_Loose):
    email: str = ""
    linkedin: str = ""
    resume: str = ""
    github: str = ""


class SiteFile(_Loose):
    profile: SiteProfile
    contact: SiteContact
    skills: list[SiteSkillGroup]
    experience: list[SiteExperience]
    exploring: list[SiteExploring]


class DesignPiece(_Loose):
    title: str
    year: str
    brief: str
    role: str
    tools: list[str]
    image: str
    alt: str
    public: bool


class DesignFile(_Loose):
    pieces: list[DesignPiece] = []


class ProjectsFile(_Loose):
    projects: list[SiteProject]
