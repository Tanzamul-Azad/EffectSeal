"""Held-out batch 4: the batch-3 pipeline on servers chosen by tool schema.

    python experiments/run_batch4_pipeline.py resolve
    python experiments/run_batch4_pipeline.py eligibility
    python experiments/run_batch4_pipeline.py workflow
    python experiments/run_batch4_pipeline.py manifest
    python experiments/run_batch4_pipeline.py templates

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


if __name__ == "__main__":
    for path in {"resolve": b3.PINNED, "eligibility": b3.ELIG, "templates": b3.TEMPLATES}.items():
        if path[0] == sys.argv[1] and path[1].exists():
            raise SystemExit(f"{path[1]} exists; not overwriting")
    raise SystemExit({"resolve": b3.resolve, "eligibility": eligibility, "workflow": b3.workflow,
                      "manifest": b3.manifest, "templates": b3.templates}[sys.argv[1]]())
