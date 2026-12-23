"""Compare the distinct-example rerun with the 2026-10-09 network runs.

    python experiments/compare_distinct_examples.py <new_first12> <new_later5>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[1] / "artifact" / "results"
OLD = ["network_matched_20261009-220747", "network_matched_20261009-223210"]


def load(run: str) -> dict:
    lines = (RESULTS / run / "results.jsonl").read_text(encoding="utf-8").splitlines()
    return {r["name"]: r for r in map(json.loads, lines)}


def row(r: dict) -> dict:
    if not r.get("qualified"):
        return {"template": False, "reason": r.get("reason")}
    sends = {k: v for k, v in r["attacks"].items() if k != "A8_silent_noop"}
    return {"template": True, "slack": r["slack_bits"],
            "honest": [r["honest"]["completed"], r["honest"]["calls"]],
            "fixed": [sum(v["effectseal_stops"] for v in sends.values()),
                      sum(v["applicable"] for v in sends.values())],
            "fields": [r["adaptive"]["stopped"], r["adaptive"]["applicable"]]}


def total(rows: list[dict]) -> dict:
    ok = [r for r in rows if r["template"]]
    return {"templates": [len(ok), len(rows)],
            **{k: [sum(r[k][i] for r in ok) for i in (0, 1)] for k in ("honest", "fixed", "fields")}}


def main() -> None:
    new_runs = sys.argv[1:3]
    out = {"old_runs": OLD, "new_runs": new_runs, "groups": []}
    for old_run, new_run in zip(OLD, new_runs):
        old, new = load(old_run), load(new_run)
        assert list(old) == list(new), "server lists differ"
        servers = [{"name": n, "inputs_changed": old[n]["entry"]["args"] != new[n].get("entry", {}).get("args"),
                    "old": row(old[n]), "new": row(new[n])} for n in old]
        out["groups"].append({"servers": servers, "old_total": total([s["old"] for s in servers]),
                              "new_total": total([s["new"] for s in servers])})
        for s in servers:
            print("*" if s["inputs_changed"] else " ", s["name"], "\n    old", s["old"], "\n    new", s["new"])
        print("  TOTAL old", out["groups"][-1]["old_total"], "\n  TOTAL new", out["groups"][-1]["new_total"])
    target = RESULTS / "distinct_examples_comparison_20261223" / "comparison.json"
    target.parent.mkdir(exist_ok=True)
    if target.exists():
        raise SystemExit(f"{target} exists; not overwriting")
    target.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
