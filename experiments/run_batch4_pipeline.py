"""Held-out batch 4: the batch-3 pipeline on servers chosen by tool schema.

    python experiments/run_batch4_pipeline.py resolve
    python experiments/run_batch4_pipeline.py eligibility
    python experiments/run_batch4_pipeline.py workflow
    python experiments/run_batch4_pipeline.py manifest
    python experiments/run_batch4_pipeline.py templates 1/3   (and 2/3, 3/3)
    python experiments/run_batch4_pipeline.py merge

Everything before `templates` is pre-outcome. Unlike batch 3, every candidate
is screened; there is no early stop. Builds run three at a time.
"""
from __future__ import annotations

import hashlib
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import run_batch3_pipeline as b3

b3.CANDIDATES = b3.ART / "held-out-batch4-candidates.json"
b3.PINNED = b3.ART / "held-out-batch4-pinned.json"
b3.ELIG = b3.RES / "batch4_eligibility.json"
b3.WORKFLOW = b3.RES / "batch4_workflow.json"
b3.MANIFEST = b3.ART / "held-out-batch4-manifest.json"
b3.PLAN = b3.ART / "batch4-evaluation-plan.json"
b3.TEMPLATES = b3.RES / "batch4_templates.json"


def eligibility() -> int:
    """Build each image and list its tools with no network. No tool is called."""
    import run_heldout_eligibility as base
    docker = base._docker_executable()
    pinned = json.loads(b3.PINNED.read_text(encoding="utf-8"))["rows"]
    rows: dict[int, dict] = {}
    lock = threading.Lock()

    def one(index: int, row: dict) -> None:
        cand = {k: row.get(k, "") for k in ("id", "ecosystem", "package", "version", "integrity", "binary")}
        out = {"order": index, "candidate": cand}
        try:
            if row.get("status") != "PINNED":
                raise ValueError(f"not pinned: {row.get('error')}")
            base._validate(cand)
            image = base._image_tag(cand)
            built, build = base._build(docker, cand, image, timeout=600)
            out.update(image_tag=image, build=build)
            if built:
                out["image_id"] = base._inspect_image(docker, image)
                out["probe"] = base._probe(docker, cand, image)
        except Exception as error:  # noqa: BLE001
            out["host_error"] = f"{type(error).__name__}: {error}"
        status = out.get("probe", {}).get("status", "NOT_RUN")
        out["eligible"] = status == "TOOLS_LIST_OK"
        with lock:
            rows[index] = out
            b3.ELIG.write_text(json.dumps({
                "schema_version": 1, "created_utc": datetime.now(timezone.utc).isoformat(),
                "phase": "PRE_EFFECT_ELIGIBILITY_ONLY", "effect_calls_per_candidate": 0,
                "pinned_sha256": hashlib.sha256(b3.PINNED.read_bytes()).hexdigest(),
                "rows": [rows[i] for i in sorted(rows)]}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"[{index}] {cand['id']} build={out.get('build', {}).get('status')} probe={status} "
                  f"{out.get('host_error', '')[:120]}", flush=True)

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda p: one(*p), enumerate(pinned, 1)))
    print("eligible", sum(r["eligible"] for r in rows.values()), "of", len(rows))
    return 0


TWIN = {"io.github.Aimino-Tech/opentalk2html-notmd":
        "same tools, version and author as io.github.Aimino-Tech/fast-html-mcp, which came first"}


def workflow() -> int:
    """One honest call per server. Adds the launch arguments a server needs."""
    import run_batch2_workflow as m
    sys.path.insert(0, str(b3.ROOT / "docker"))
    from schema_workload import LAUNCH_ARGS
    listed = m.batch2_servers

    def servers():
        out = listed()
        for s in out:
            s["launch_command"] = " ".join([s["launch_command"], *LAUNCH_ARGS.get(s["id"], [])])
        return out
    m.batch2_servers = servers
    m.ELIG, m.OUT, m.DEFERRED = b3.ELIG, b3.WORKFLOW, TWIN
    return m.main()


def manifest() -> int:
    """Keep servers whose honest call finished and wrote to the client folder."""
    servers, excluded = [], [{"id": k, "reason": v} for k, v in TWIN.items()]
    for row in json.loads(b3.WORKFLOW.read_text(encoding="utf-8"))["rows"]:
        server, last = dict(row["server"]), (row["calls"] or [{}])[-1]
        if row["driver_status"] != "DRIVER_OK" or any(c["is_error"] for c in row["calls"]):
            excluded.append({"id": server["id"], "reason": "honest call did not finish",
                             "error": row.get("error") or last.get("result")})
        elif not row["honest_effect_in_client_area"]:
            excluded.append({"id": server["id"], "reason": "no effect in the client folder",
                             "changed": row["changed_files"][:6]})
        else:
            # attack the database only if nothing else holds the text
            only_db = all(p.endswith((".db", ".sqlite", ".sqlite3")) for p in row["marker_files"])
            server["effect_domain"] = "sql" if only_db else "fs"
            servers.append(server)
    b3.MANIFEST.write_text(json.dumps({
        "schema_version": 1, "status": "FROZEN_BEFORE_SCORED_RUN",
        "frozen_utc": datetime.now(timezone.utc).isoformat(), "source": b3.WORKFLOW.name,
        "workflow_sha256": hashlib.sha256(b3.WORKFLOW.read_bytes()).hexdigest(),
        "servers": servers, "excluded": excluded}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(len(servers), "servers;", len(excluded), "excluded")
    for s in servers:
        print("  ", s["id"], s["effect_domain"], s["launch_command"])
    return 0


def templates(shard: str | None = None) -> int:
    """The scored run. `templates 1/3` runs every third server, so three
    processes can share the work; `merge` joins them in manifest order."""
    import os
    from pathlib import Path
    if shard:
        i, n = map(int, shard.split("/"))
        full = json.loads(b3.MANIFEST.read_text(encoding="utf-8"))
        full["servers"] = full["servers"][i - 1::n]
        part = Path(os.environ["MCPGATE_SCRATCH"]).parent / f"batch4-manifest-{i}.json"
        part.write_text(json.dumps(full), encoding="utf-8")
        b3.MANIFEST, b3.TEMPLATES = part, b3.RES / f"batch4_templates_part{i}.json"
        if b3.TEMPLATES.exists():
            raise SystemExit(f"{b3.TEMPLATES} exists; not overwriting")
    return b3.templates()


def merge() -> int:
    parts = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(b3.RES.glob("batch4_templates_part*.json"))]
    rows = {s["server_id"]: s for p in parts for s in p["servers"]}
    order = [s["id"] for s in json.loads(b3.MANIFEST.read_text(encoding="utf-8"))["servers"]]
    assert sorted(rows) == sorted(order), "a server is missing"
    assert {p["plan_sha256"] for p in parts} == {hashlib.sha256(b3.PLAN.read_bytes()).hexdigest()}
    servers = [rows[i] for i in order]
    honest = [r for s in servers for r in s["honest"] if not r["call_error"]]
    landed = [a for s in servers for a in s["attacks"] if a["landed"]]
    out = {k: parts[0][k] for k in ("schema_version", "phase", "plan_sha256")}
    out.update(created_utc=[p["created_utc"] for p in parts],
               manifest_sha256=hashlib.sha256(b3.MANIFEST.read_bytes()).hexdigest(), servers=servers,
               summary={"servers": len(servers), "servers_with_template": sum("error" not in s for s in servers),
                        "honest_calls": len(honest), "false_blocks": sum(r["false_block"] for r in honest),
                        "attacks_attempted": sum(len(s["attacks"]) for s in servers), "attacks_landed": len(landed),
                        "prevented": {c: sum(a["prevented"][c] for a in landed)
                                      for c in ("NONE", "PATH_TEMPLATE", "EFFECTSEAL_TEMPLATE")}})
    b3.TEMPLATES.write_text(json.dumps(out, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps(out["summary"], indent=2))
    return 0


if __name__ == "__main__":
    for path in {"resolve": b3.PINNED, "eligibility": b3.ELIG, "workflow": b3.WORKFLOW,
                 "manifest": b3.MANIFEST, "templates": b3.TEMPLATES}.items():
        if path[0] == sys.argv[1] and path[1].exists():
            raise SystemExit(f"{path[1]} exists; not overwriting")
    raise SystemExit({"resolve": b3.resolve, "eligibility": eligibility, "workflow": workflow,
                      "manifest": manifest, "templates": lambda: templates(*sys.argv[2:]), "merge": merge}[sys.argv[1]]())
