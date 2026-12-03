"""Find model references in a project and match them against recall feeds."""
from __future__ import annotations
import json, os, re, urllib.request
from typing import Dict, List, Tuple
from .spec import Notice, SEVERITIES, load, matches

EXTS = {".py", ".js", ".ts", ".json", ".yaml", ".yml", ".toml", ".env.example", ".cfg", ".ini", ".md"}
SKIP = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build"}
# quoted org/model strings, optionally with @version or :tag
REF = re.compile(r"""["']([A-Za-z0-9][\w.\-]*/[\w.\-]+(?:[@:][\w.\-*]+)?)["']""")


def read_feed(src: str) -> List[Notice]:
    if src.startswith(("http://", "https://")):
        with urllib.request.urlopen(urllib.request.Request(src, headers={"User-Agent": "model-recall"}), timeout=20) as r:
            data = json.loads(r.read())
    else:
        with open(src) as fh:
            data = json.load(fh)
    if isinstance(data, dict):
        data = data.get("notices", [])
    return [load(d) for d in data]


def find_refs(root: str) -> Dict[str, List[Tuple[str, int]]]:
    out: Dict[str, List[Tuple[str, int]]] = {}
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP]
        for fn in fns:
            if os.path.splitext(fn)[1] not in EXTS:
                continue
            p = os.path.join(dp, fn)
            try:
                with open(p, errors="ignore") as fh:
                    for i, line in enumerate(fh, 1):
                        for m in REF.finditer(line):
                            out.setdefault(m.group(1), []).append((os.path.relpath(p, root), i))
            except OSError:
                pass
    return out


def check(refs, notices: List[Notice]):
    hits = []
    for ref, where in sorted(refs.items()):
        for n in notices:
            if not n.withdrawn and matches(n, ref):
                hits.append((n, ref, where))
    hits.sort(key=lambda h: -SEVERITIES.index(h[0].severity))
    return hits
