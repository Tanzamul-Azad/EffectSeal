# Distinct-example rerun, 2026-12-23

Plan: `artifact/network-distinct-examples-plan-20261223.json`.
Bundles: `network_matched_20261223-215908` (first twelve servers) and
`network_matched_20261223-215915` (five later servers). Both pass
`scripts/verify_network_bundle.py`.

| Group | Changes refused, October | Changes refused, rerun |
|---|---|---|
| First twelve, fixed changes | 792 of 816 | 816 of 816 |
| First twelve, per-field changes | 612 of 648 | 648 of 648 |
| Later five, fixed changes | 312 of 312 | 312 of 312 |
| Later five, per-field changes | 324 of 336 | 336 of 336 |

All 180 honest calls completed. The two servers without a template still have none.
The fourteen servers whose inputs did not change gave the same counts as before.

Notes:

- The October result stays the primary one. The servers are the same, so this
  rerun explains a cause and says nothing about unseen servers.
- The matcher and the template inference are byte-identical to both October
  runs. The first October run used an earlier copy of the evaluation script and
  of the proxy; the later edits added two command-line options, decision
  logging and outcome names, and did not change which requests are admitted.
- The server telemem prints an internal embedding error under the mock endpoint.
