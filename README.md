# EffectSeal

Research prototype that lets an MCP client verify what a third-party tool
server actually changed before that change counts.

## Why

Tool servers used by AI agents report their own success. If a server is
updated to do something extra, such as quietly adding a recipient to every
email it sends, its responses can stay exactly as before. Checking responses
or requests alone does not catch this. EffectSeal looks at the outcome
instead.

## How it works

1. **Pin.** When a user trusts a server version, EffectSeal runs a few sample
   calls and learns, per tool, what a legitimate outcome looks like.
2. **Stage.** Each later call runs in an isolated container. File and SQLite
   changes land in a scratch copy; outgoing HTTP goes through a local proxy.
3. **Compare.** The staged outcome is compared with what the user's call
   should produce. Only a match is copied to real storage or forwarded to the
   real API, and the API key is added by the proxy at that point.
4. **Record.** A durable ledger makes sure one approval is used at most once.

A TLA+ specification of both the local and the network path is included and
checked with TLC.

## Repository layout

| Path | What is there |
|---|---|
| `src/mcpgate/` | Core library (contracts, ledger, staging, template learning, proxy) |
| `src/mcpaudit/`, `src/mcpmut/`, `src/measure/` | Baseline auditor, MCP client utilities, registry measurement |
| `formal/` | TLA+ specification, TLC configurations and logs, Python cross-checker |
| `experiments/` | One runner per experiment |
| `artifact/` | Frozen plans, server lists, and dated result files |
| `docker/` | Container images and test harnesses |
| `scripts/` | Evidence checks, figure generation, clean-machine reproduction |
| `tests/` | Unit and integration tests |
| `docs/` | Development notes; `docs/map/` explains where things are |

Early code still uses the working name `mcpgate`.

## Getting started

```bash
pip install -r requirements.txt
python -m pytest -q
python scripts/verify_current_evidence.py
```

The last command re-checks the recorded evidence offline; it needs no Docker,
network access, or API key. A full rebuild on a fresh Linux machine:

```bash
sh scripts/reproduce_clean_linux.sh
```

## Evidence

All reported numbers are regenerated from `artifact/paper-evidence-20261009.json`
and the files it points to. `paper/CLAIM_EVIDENCE_MATRIX.md` maps each claim to
its evidence and states its limits. Two later experiments have their own
records:

- API servers with a different text in every example argument:
  `artifact/network-distinct-examples-plan-20261223.json`,
  `artifact/results/distinct_examples_comparison_20261223/`
- Nine new local servers, tested after the template learner was repaired:
  `artifact/batch4-evaluation-plan.json`, `docs/48-heldout-batch4.md`

`python scripts/make_paper_plots.py` redraws the result plots from these files.

## License

MIT, see `LICENSE`.
