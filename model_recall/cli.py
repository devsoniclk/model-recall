from __future__ import annotations
import argparse, json, sys
from . import __version__
from .scan import check, find_refs, read_feed
from .spec import SEVERITIES, validate


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="model-recall", description="Check a project's AI models against recall notices.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan", help="scan a project for recalled models")
    s.add_argument("path", nargs="?", default=".")
    s.add_argument("--feed", action="append", required=True, help="notice feed file or URL (repeatable)")
    s.add_argument("--model", action="append", default=[], help="also check this model reference")
    s.add_argument("--fail-on", choices=SEVERITIES + ["never"], default="high")
    s.add_argument("--format", choices=["text", "json"], default="text")
    v = sub.add_parser("validate", help="validate a notice feed")
    v.add_argument("feed")
    ap.add_argument("--version", action="version", version=__version__)
    a = ap.parse_args(argv)

    if a.cmd == "validate":
        data = json.load(open(a.feed))
        data = data.get("notices", []) if isinstance(data, dict) else data
        bad, ids = 0, set()
        for i, d in enumerate(data):
            errs = validate(d)
            if isinstance(d, dict) and d.get("id") in ids:
                errs.append("duplicate id")
            ids.add(d.get("id") if isinstance(d, dict) else None)
            for e in errs:
                print(f"notice {i} ({d.get('id', '?') if isinstance(d, dict) else '?'}): {e}"); bad += 1
        print(f"{len(data)} notices, {bad} problems")
        return 1 if bad else 0

    notices = [n for f in a.feed for n in read_feed(f)]
    refs = find_refs(a.path)
    for m in a.model:
        refs.setdefault(m, []).append(("--model", 0))
    hits = check(refs, notices)
    if a.format == "json":
        print(json.dumps([{"notice": n.id, "severity": n.severity, "model": r, "action": n.action,
                           "replacement": n.replacement, "summary": n.summary,
                           "locations": [f"{p}:{l}" for p, l in w]} for n, r, w in hits], indent=2))
    else:
        print(f"Checked {len(refs)} model references against {len(notices)} notices.")
        for n, r, w in hits:
            print(f"\n[{n.severity.upper()}] {r}  ({n.id}, {n.publisher}, {n.issued})")
            print(f"  {n.summary}")
            print(f"  action: {n.action}" + (f" -> {n.replacement}" if n.replacement else ""))
            for p, l in w[:5]:
                print(f"  at {p}:{l}")
        if not hits:
            print("No recalled models found.")
    if a.fail_on == "never":
        return 0
    lim = SEVERITIES.index(a.fail_on)
    return 1 if any(SEVERITIES.index(n.severity) >= lim for n, _, _ in hits) else 0


if __name__ == "__main__":
    sys.exit(main())
