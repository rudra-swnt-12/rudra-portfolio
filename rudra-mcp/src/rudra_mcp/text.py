"""Text helpers shared by the loader and the matcher.

The browser matcher (frontend/lib/matcher.ts) must implement `normalize` identically.
A parity test compares both against the same job descriptions.
"""

from __future__ import annotations

import re

_SEPARATORS = re.compile(r"[-_/]")
_SPACES = re.compile(r"\s+")


def normalize(text: str) -> str:
    out = text.lower().replace("’", "'").replace("‘", "'")
    out = _SEPARATORS.sub(" ", out)
    return _SPACES.sub(" ", out).strip()


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
