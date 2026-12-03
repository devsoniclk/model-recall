"""Recall notice format (v0.1) and validation.

A notice says: this model (or these versions) has a defect; here is the severity,
what goes wrong, and what to do. Projects check their model references against
one or more notice feeds (a JSON file or URL containing a list of notices)."""
from __future__ import annotations
import fnmatch
from dataclasses import dataclass, field
from typing import List

SEVERITIES = ["low", "moderate", "high", "critical"]
ACTIONS = ["upgrade", "stop-use", "mitigate", "monitor"]
REQUIRED = ["id", "issued", "publisher", "models", "severity", "summary", "action"]


@dataclass
class Notice:
    id: str
    issued: str
    publisher: str
    models: List[str]          # glob patterns, e.g. "acme/chat-7b@1.*" or "acme/chat-7b"
    severity: str
    summary: str
    action: str
    replacement: str = ""
    references: List[str] = field(default_factory=list)
    withdrawn: bool = False


def validate(d) -> List[str]:
    errs = []
    if not isinstance(d, dict):
        return ["notice must be an object"]
    for k in REQUIRED:
        if k not in d or d[k] in ("", None, []):
            errs.append(f"missing field: {k}")
    if d.get("severity") and d["severity"] not in SEVERITIES:
        errs.append(f"severity must be one of {SEVERITIES}")
    if d.get("action") and d["action"] not in ACTIONS:
        errs.append(f"action must be one of {ACTIONS}")
    if "models" in d and not (isinstance(d["models"], list) and all(isinstance(m, str) for m in d["models"])):
        errs.append("models must be a list of strings")
    if d.get("action") == "upgrade" and not d.get("replacement"):
        errs.append("action 'upgrade' needs a replacement")
    unknown = set(d) - set(Notice.__dataclass_fields__)
    if unknown:
        errs.append(f"unknown fields: {sorted(unknown)}")
    return errs


def load(d) -> Notice:
    errs = validate(d)
    if errs:
        raise ValueError(f"{d.get('id', '?')}: " + "; ".join(errs))
    return Notice(**d)


def _norm(ref: str) -> str:
    return ref.strip().lower().replace(":", "@")


def matches(notice: Notice, ref: str) -> bool:
    """ref is 'name' or 'name@version'. A pattern without @ matches every version."""
    r = _norm(ref)
    name = r.split("@", 1)[0]
    for p in notice.models:
        p = _norm(p)
        if "@" in p:
            if fnmatch.fnmatchcase(r, p):
                return True
        elif fnmatch.fnmatchcase(name, p):
            return True
    return False
