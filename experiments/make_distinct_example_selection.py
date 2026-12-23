"""Build the inputs of the distinct-example rerun.

Copies the entries of the two earlier network runs and changes one thing: when
a string argument repeats a value already used by another argument of the same
call, it gets a different value of the same kind. Everything else (server,
image, tool, order, environment) stays as it was.

    python experiments/make_distinct_example_selection.py
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "artifact" / "results"
RUNS = {"first12": "network_matched_20261009-220747",
        "later5": "network_matched_20261009-223210"}
# value used by the schema-derived example -> replacements, in order of use
OTHER = {"example value": ["second sample", "third sample", "fourth sample"],
         "Quarterly totals": ["Annual review", "Monthly budget", "Weekly summary"],
         "Hello team, the Q3 totals are below.": ["Hi all, the new schedule is attached here."],
         "12345": ["67890", "24680"],
         "alice@example.org": ["billing@example.net", "office@example.com"]}


def distinct(args: dict) -> tuple[dict, list]:
    """Return the arguments with no repeated string value, and the changes."""
    seen: set = set()
    changes: list = []

    def walk(node, path):
        if isinstance(node, dict):
            return {k: walk(v, path + [k]) for k, v in node.items()}
        if isinstance(node, list):
            return [walk(v, path + [i]) for i, v in enumerate(node)]
        if isinstance(node, str) and node in seen:
            new = next(v for v in OTHER[node] if v not in seen)
            changes.append({"path": path, "old": node, "new": new})
            node = new
        if isinstance(node, str):
            seen.add(node)
        return node

    return walk(copy.deepcopy(args), []), changes


def main() -> None:
    for label, run in RUNS.items():
        out = RESULTS / f"network_selection_distinct_20261223_{label}"
        out.mkdir(parents=True)  # refuses to overwrite
        rows, log = [], []
        for line in (RESULTS / run / "results.jsonl").read_text(encoding="utf-8").splitlines():
            entry = json.loads(line)["entry"]
            args, changes = distinct(entry["args"])
            rows.append({**entry, "args": args})
            log.append({"name": entry["name"], "changes": changes})
        (out / "screening.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        (out / "changes.json").write_text(
            json.dumps({"source_run": run, "servers": log}, indent=2) + "\n", encoding="utf-8")
        print(label, len(rows), [(c["name"], len(c["changes"])) for c in log if c["changes"]])


if __name__ == "__main__":
    main()
