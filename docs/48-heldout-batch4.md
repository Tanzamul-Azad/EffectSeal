# 48. Held-out batch 4: the repaired templates on new local servers

Date: 2026-12-23. Plan: `artifact/batch4-evaluation-plan.json` (pushed before the scored run, commit d962731).
Result: `artifact/results/batch4_templates.json` (merged from three parts that ran at the same time).

## Selection

| Step | Servers |
|---|---|
| Candidates chosen by tool schema | 29 |
| Installed and listed their tools | 26 |
| Finished an honest call that wrote to the client folder | 9 |
| Left out as a duplicate design of another candidate | 1 |

The honest check ran twice. The first run (`batch4_workflow_run1.json`) gave 7 servers. Two more
passed after we fixed our own setup (temporary folder on another mount, missing workspace argument).
Seven of the calls are written out by hand from the published schema in `docker/schema_workload.py`.

## Result

| Server | Honest calls | Landed attacks refused | Path-only rule | Slack (bits) |
|---|---|---|---|---|
| pbirb-mcp | 12/12 | 12/12 | 6 | 803.6 |
| NOUZ-MCP | 12/12 | 6/6 | 6 | 53.4 |
| launch-engine | 12/12 | 15/15 | 9 | 4.0 |
| mcp-server-spreadsheet | no template | - | - | - |
| mcp-server-kicad | 12/12 | 12/12 | 6 | 433.0 |
| fast-html-mcp | 12/12 | 12/12 | 6 | 1.0 |
| powerplan | 12/12 | 9/9 | 9 | 1.0 |
| cities2-mcp | 12/12 | 15/15 | 9 | 3.0 |
| nakkas | 12/12 | 15/15 | 9 | 1.0 |
| Total | 96/96 | 96/96 | 60/96 | |

The rule set in the plan (false blocks at most 5%, every landed attack prevented) is met.

## Limits

- No template for the spreadsheet server: our argument generator produced the cell name `F0`, which
  the server rejects. The learner stopped instead of guessing.
- pbirb-mcp and mcp-server-kicad write random identifiers, so their slack is large. Data could be
  hidden there. The slack limit refuses the honest templates of both.
- None of the nine writes Word files, so the long-text repair was not tested on that format. One
  server (NOUZ-MCP) writes a SQLite database.
- On NOUZ-MCP the content, extra and symlink attacks did not land.
- Poisoned pins: seven servers gave a loose template. The slack limit refused three, the structural rule
  all seven. On NOUZ-MCP the poisoned pin was not loose (1 bit) and passed both.
- For three candidates (engineer-your-data, kitchensink4word, godot-agent-loop) the call rule found no
  suitable tool. kitchensink4word edits Word files, so a chance to test the long-text repair was missed.
