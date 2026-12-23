"""Freeze the ordered candidate list for the fourth held-out batch.

Batch 3 chose servers by their description, and none of the 14 that built had a
tool that writes a client-chosen file. This batch chooses by tool schema
instead: the field names of every tool were recorded during the registry scan,
before any template existed. A server qualifies if one of its tools creates
something, takes a path, and takes text. Metadata only: nothing is installed or
launched here.

    python scripts/freeze_batch4_candidates.py
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import freeze_batch3_candidates as b3  # noqa: E402

FIELDS = ROOT / "data" / "processed" / "boundary_feasibility.json"
OUT = ROOT / "artifact" / "held-out-batch4-candidates.json"
SEED = "heldout-batch4-2026-12-23"

CREATE = set("create write save append add store log record put export generate convert render build make".split())
DESTRUCTIVE = set("delete remove destroy drop purge cancel clear reset wipe".split())
PATH = re.compile(r"^(.*_)?(path|file|filename|file_name|filepath|dir|directory|folder|output|dest|destination)$")
TEXT = re.compile(r"^(.*_)?(content|contents|text|markdown|body|html|data|note|notes|message|description|summary)$")
ONLINE = re.compile(r"(url|email|token|api_key|account|recipient|channel|tenant|repo_owner|site_id|calendar|"
                    r"drive|upload|image|audio|video|session|project_id|workspace|user_id)")
SERVICE = re.compile(r"\b(api|sdk|graph|oauth|account|server-side|platform|bitbucket|gitlab|jira|figma|discord|"
                     r"telegram|whatsapp|microsoft|sharepoint|onedrive|airtable|wordpress|shopify|aws|azure|gcp|"
                     r"kubernetes|browser|unity|blender|desktop app)\b", re.I)


def snake(name: str) -> str:
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower().replace("-", "_")


def tool_fits(tool: str, fields: list[str]) -> bool:
    words = set(re.findall(r"[a-z]+", snake(tool)))
    names = [snake(f) for f in fields]
    if not words & CREATE or words & DESTRUCTIVE or any(ONLINE.search(n) for n in names):
        return False
    return any(PATH.match(n) for n in names) and any(TEXT.match(n) and not PATH.match(n) for n in names)


def main() -> None:
    if OUT.exists():
        raise SystemExit(f"{OUT} is frozen; not overwriting")
    used = set()
    for path in sorted((ROOT / "artifact").glob("held-out*.json")):
        used |= b3.ids_from(path)
    registry = {r["server_id"]: r for r in json.loads(b3.REGISTRY.read_text(encoding="utf-8"))}
    scale = {r["server_id"]: r for r in json.loads(b3.SCALE.read_text(encoding="utf-8"))}
    tools = defaultdict(list)
    for row in json.loads(FIELDS.read_text(encoding="utf-8")):
        if tool_fits(row["tool"], row["fields"]):
            tools[row["server_id"]].append(row["tool"])
    counts = {"schema_fit": len(tools), "already_used": 0, "not_npm_or_pypi": 0, "online": 0}
    kept, online = [], []
    for sid, names in tools.items():
        meta = registry.get(sid) or {}
        text = f"{meta.get('title') or ''} {meta.get('description') or ''}"
        if sid in used:
            counts["already_used"] += 1
        elif meta.get("registry_type") not in ("npm", "pypi") or scale.get(sid, {}).get("status") != "ok":
            counts["not_npm_or_pypi"] += 1
        elif b3.REMOTE.search(text) or SERVICE.search(text):
            counts["online"] += 1
            online.append(sid)
        else:
            kept.append({"id": sid, "ecosystem": meta["registry_type"], "package": meta["identifier"],
                         "fitting_tools": names, "text": text.strip()[:240]})
    # two servers of one package family are one design; keep the first by id
    kept.sort(key=lambda r: r["id"])
    seen, unique = set(), []
    for row in kept:
        if row["package"] not in seen:
            seen.add(row["package"])
            unique.append(row)
    random.Random(SEED).shuffle(unique)
    counts["candidates"] = len(unique)
    OUT.write_text(json.dumps({
        "schema_version": 1, "status": "FROZEN_BEFORE_ANY_OUTCOME",
        "selected_utc_date": date.today().isoformat(),
        "purpose": "fourth held-out batch: the repaired template learner on local servers it has never seen",
        "source_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in (b3.REGISTRY, b3.SCALE, FIELDS)},
        "selection_rule": [
            "npm or PyPI stdio package that launched without credentials in the registry scan",
            "not named in any earlier development or held-out file",
            "one tool creates something and takes both a path field and a text field, by the "
            "regular expressions in scripts/freeze_batch4_candidates.py; no field points to an online service",
            "title and description name no online service",
            f"sorted by id, one server per package, shuffled with seed '{SEED}'; all are screened in this order"],
        "replacement_rule": "a server is left out only for install, launch, handshake or honest-workflow "
                            "incompatibility, never for any EffectSeal outcome",
        "counts": counts, "online_excluded": sorted(online), "ordered_candidates": unique},
        indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(counts)
    for i, r in enumerate(unique, 1):
        print(f"{i:2d} {r['id']} [{r['ecosystem']}] {r['fitting_tools'][:3]} | {r['text'][:70]}")


if __name__ == "__main__":
    main()
