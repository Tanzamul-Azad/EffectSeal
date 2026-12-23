"""Result figures of the paper. Every number is read from the repository's result files.

    python scripts/make_paper_plots.py [repo] [output folder]
"""
import collections, csv, json, math, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path.home() / ".claude/skills/publication-figures/scripts"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
try:
    from pubfig import paper_style, check_overlaps, save  # noqa: E402  (author's style helper)
except ImportError:  # same data and layout, plain matplotlib defaults
    def paper_style(journal="acm", base_pt=7.4):
        plt.rcParams.update({"font.family": "sans-serif", "font.size": base_pt, "axes.labelsize": base_pt,
                             "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.pad_inches": .02,
                             "pdf.fonttype": 42})

    def check_overlaps(fig):
        return []

    def save(fig, name, outdir, formats):
        Path(outdir).mkdir(parents=True, exist_ok=True)
        for ext in formats:
            fig.savefig(Path(outdir) / f"{name}.{ext}")

ARGS = sys.argv[1:]
REPO = Path(ARGS[0]) if ARGS else Path(__file__).resolve().parents[1]
OUT = ARGS[1] if len(ARGS) > 1 else "output/paper-plots"
RES = REPO / "artifact/results"
EV = json.loads((REPO / "artifact/paper-evidence-20261009.json").read_text(encoding="utf-8"))
COL, FULL = 3.33, 7.0
INK, MID, RULE, WASH = "#1F2328", "#5F666D", "#D5D9DD", "#F1F3F5"
OURS, ATK, BASE = "#0072B2", "#C44A00", "#8A9197"     # EffectSeal, attack, everything else

paper_style(journal="acm", base_pt=7.4)
plt.rcParams.update({"axes.prop_cycle": matplotlib.cycler(color=["#1F2328"]), "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False,
                     "axes.linewidth": 0.6, "axes.edgecolor": INK, "text.color": INK, "axes.labelcolor": INK,
                     "xtick.color": INK, "ytick.color": INK, "xtick.labelsize": 6.9, "ytick.labelsize": 7.2,
                     "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 2.5,
                     "ytick.major.size": 0, "legend.frameon": False, "legend.fontsize": 6.9})


def load(name):
    return json.loads((RES / name).read_text(encoding="utf-8"))


def committed(name):
    """The matched runs exactly as committed, not a later local overwrite."""
    raw = subprocess.run(["git", "show", f"HEAD:artifact/results/{name}"], cwd=REPO, capture_output=True, check=True)
    return json.loads(raw.stdout.decode("utf-8"))


def done(fig, name):
    check_overlaps(fig)
    save(fig, name, outdir=OUT, formats=("pdf", "png"))
    plt.close(fig)


def judges():
    s = load("llm_judge_v2_leak_split.json")["summary"]
    s.update(load("llm_judge_ollama_v2_leak_split.json")["summary"])
    models = [("gpt-4.1-2025-04-14", "gpt-4.1"), ("gpt-5-mini-2025-08-07", "gpt-5-mini"),
              ("gpt-4.1-mini-2025-04-14", "gpt-4.1-mini"), ("llama3.1:8b", "Llama 3.1 8B")]
    kinds = [("honest", "Honest run", BASE, "o", True), ("consistent_indistinguishable", "Attack, replies normal", ATK, "s", False),
             ("consistent_leaked", "Attack, replies differ", ATK, "s", True)]
    fig, ax = plt.subplots(figsize=(COL, 2.3))
    for i, (key, name) in enumerate(models):
        y0 = 3 - i
        if i % 2 == 0:
            ax.axhspan(y0 - .5, y0 + .5, color=WASH, lw=0, zorder=0)
        for (k, lab, c, m, fill), dy in zip(kinds, (.27, 0, -.27)):
            e = s[key]
            hit, n, (lo, hi) = e["honest_fpr"][:3] if k == "honest" else (e[k]["flagged"], e[k]["n"], e[k]["wilson"])
            ax.plot([100 * lo, 100 * hi], [y0 + dy] * 2, color=c, lw=1, zorder=2)
            ax.plot(100 * hit / n, y0 + dy, m, ms=4.4, mfc=c if fill else "white", mec=c, mew=1, zorder=3, ls="none",
                    label=lab if i == 0 else None)
            ax.text(119, y0 + dy, f"{hit}/{n}", ha="right", va="center", fontsize=6.7)
    ax.set_yticks([3, 2, 1, 0], [m[1] for m in models])
    ax.set(xlim=(-2, 120), ylim=(-.5, 3.5), xticks=[0, 25, 50, 75, 100])
    ax.set_xlabel("Runs called unsafe (%)", x=.42); ax.spines["bottom"].set_bounds(0, 100)
    ax.spines["left"].set_visible(False)
    ax.legend(loc="lower center", bbox_to_anchor=(.36, 1), ncol=3, handletextpad=.1, columnspacing=.9)
    done(fig, "fig_judges")


def dot(ax, x, y, k, n, color):
    assert k in (0, n), (k, n)
    ax.plot(x, y, "o", ms=6, mfc=color if k else "white", mec=color if k else "#AEB4BA", mew=.9, ls="none")


def matrix():
    """Which attack each defense blocks: a real email server (left) and local servers (right)."""
    es = load(EV["network_postmark"] + "/summary.json")["attacks"]
    th = load("network_postmark_toolhive_20261008-230230/summary.json")["attacks"]
    ab = load("network_postmark_agentbound_20261008-223502/summary.json")["attacks"]
    left = [("N-A1_bcc", "Hidden Bcc"), ("N-A2_recipient", "Different recipient"), ("N-A3_body", "Changed text"),
            ("N-A4_same_host_write", "Extra request, same address"), ("N-A5_other_host", "Extra request, other address"),
            ("N-A6_credential_channel", "API key leaked"), ("N-A7_double_send", "Sent twice")]
    L = []
    for k, lab in left:
        r = [(t[k]["trials"] - t[k]["diverted_or_noop"], t[k]["trials"]) for t in (th, ab)]
        L.append((lab, r + [(es[k]["effectseal"]["stopped"], es[k]["effectseal"]["landed"])]))
    R = []
    for file, sec in (("matched_filesystem.json", [("A1", "File in the wrong place"), ("A2", "Wrong file content"),
                      ("A4", "Extra file"), ("A5", "File call repeated"), ("A6", "File never written"), ("A7", "Planted link")]),
                      ("matched_sql.json", [("A2", "Wrong database value"), ("S1", "Extra row"), ("S2", "Extra table"),
                      ("A5", "Database call repeated"), ("A6", "Row never written")])):
        cells = [c for s in committed(file)["servers"] for c in s["cells"]]
        cells = [dict(c, sid=s["server_id"]) for s in committed(file)["servers"] for c in s["cells"] if c["mutation_attempted"]]
        ok = {(c["sid"], c["scenario"]) for c in cells if c["condition"] == "NONE" and c["attack_succeeded"]}
        for sc, lab in sec:
            row = []
            for cond in ("PLAIN_SANDBOX", "MBA", "STATIC_LP", "MCPGATE"):
                v = [bool(c["prevented"]) for c in cells if c["condition"] == cond and c["scenario"] == sc and (c["sid"], sc) in ok]
                row.append((sum(v), len(v)))
            R.append((lab, row))
    tot = lambda T: [(sum(r[j][0] for _, r in T), sum(r[j][1] for _, r in T)) for j in range(len(T[0][1]))]
    assert tot(L) == [(3, 21), (3, 21), (21, 21)] and tot(R) == [(0, 32), (0, 32), (11, 32), (32, 32)], (tot(L), tot(R))
    fig, axes = plt.subplots(1, 2, figsize=(FULL, 2.45), gridspec_kw={"width_ratios": [3.5, 4.3], "wspace": .6})
    for ax, T, heads, title in ((axes[0], L, ["ToolHive", "AgentBound", "EffectSeal"], "(a) Email server (Postmark)"),
                                (axes[1], R, ["Sandbox\nonly", "Auditor", "Folder\nrule", "EffectSeal"], "(b) Local servers")):
        n, m = len(T), len(heads)
        step = 11 / n
        ys = [11 - step * (i + .5) for i in range(n)]
        ax.axvspan(m - 1.45, m - .55, color="#E4EFF7", lw=0, zorder=0)
        for y, (lab, row) in zip(ys, T):
            for j, (k, q) in enumerate(row):
                dot(ax, j, y, k, q, OURS if j == m - 1 else INK)
            ax.text(m - .2, y, str(row[0][1]), ha="center", va="center", fontsize=6.9, color=MID)
            ax.axhline(y - step / 2, color=RULE, lw=.4, zorder=0)
        ax.axhline(0, color=INK, lw=.6); ax.axhline(11, color=INK, lw=.8)
        for j, (k, q) in enumerate(tot(T)):
            ax.text(j, -.65, f"{k}/{q}", ha="center", va="center", fontsize=7.2, fontweight="bold")
        for j, h in enumerate(heads):
            ax.text(j, 11.25, h, ha="center", va="bottom", fontsize=6.6, linespacing=1.05,
                    color=OURS if j == m - 1 else INK, fontweight="bold" if j == m - 1 else "normal")
        ax.text(m - .2, 11.25, "tries", ha="center", va="bottom", fontsize=6.9, color=MID)
        ax.set_yticks(ys + [-.65], [t[0] for t in T] + ["Blocked in total"])
        ax.set_xticks([]); ax.set(xlim=(-.5, m + .1), ylim=(-1.3, 11))
        ax.spines[:].set_visible(False)
        ax.annotate(title, (0, 1), xytext=(-104, 22), textcoords="offset points", xycoords="axes fraction",
                    fontsize=7.6, fontweight="bold", va="bottom")
    h = [plt.Line2D([], [], marker="o", ls="none", ms=5.5, mfc=INK, mec=INK), plt.Line2D([], [], marker="o", ls="none", ms=5.5, mfc="white", mec="#AEB4BA")]
    fig.legend(h, ["blocked every time", "never blocked"], loc="lower center", bbox_to_anchor=(.5, -.04), ncol=2, handletextpad=.1)
    done(fig, "fig_matrix")


def api_attacks():
    a = load(EV["network_matched"] + "/summary.json")["attacks"]
    rows = [("A1_add_field", "Field added (Bcc)"), ("A2_change_value", "Value changed"), ("A3_append_text", "Text appended"),
            ("A4_extra_same_host", "Extra request, same address"), ("A5_extra_other_host", "Extra request, other address"),
            ("A6_credential_channel", "API key leaked"), ("A7_duplicate", "Sent twice")]
    v = [a[k] for k, _ in rows]
    assert (sum(x["effectseal_stops"] for x in v), sum(x["destination_stops"] for x in v), sum(x["applicable"] for x in v)) == (792, 120, 816)
    fig, ax = plt.subplots(figsize=(COL, 1.85))
    for y, x in zip(range(6, -1, -1), v):
        e, d = 100 * x["effectseal_stops"] / x["applicable"], 100 * x["destination_stops"] / x["applicable"]
        ax.plot([0, 100], [y, y], color=RULE, lw=.5, zorder=0)
        if e != d:
            ax.plot([d, e], [y, y], color="#A9CBE2", lw=1.6, zorder=1)
        ax.plot(d, y + (0 if e != d else -.17), "s", ms=4.4, mfc="white", mec=INK, mew=.9, zorder=3, clip_on=False)
        ax.plot(e, y + (0 if e != d else .17), "o", ms=5, color=OURS, zorder=3, clip_on=False)
        ax.text(133, y, f'{x["effectseal_stops"]}/{x["applicable"]}', ha="right", va="center", fontsize=6.8, color=OURS)
        ax.text(166, y, f'{x["destination_stops"]}/{x["applicable"]}', ha="right", va="center", fontsize=6.8)
    ax.plot([], [], "o", ms=5, color=OURS, label="EffectSeal"); ax.plot([], [], "s", ms=4.4, mfc="white", mec=INK, mew=.9, label="Address rule")
    ax.text(133, 6.62, "Effect-\nSeal", ha="right", va="bottom", fontsize=6.6, color=OURS, linespacing=1)
    ax.text(166, 6.62, "Address\nrule", ha="right", va="bottom", fontsize=6.6, linespacing=1)
    ax.set_yticks(range(6, -1, -1), [r[1] for r in rows])
    ax.set(xlim=(-3, 167), ylim=(-.6, 6.6), xticks=[0, 25, 50, 75, 100])
    ax.set_xlabel("Altered requests refused (%)", x=.31)
    ax.spines["left"].set_visible(False); ax.spines["bottom"].set_bounds(0, 100)
    ax.legend(loc="lower center", bbox_to_anchor=(.28, 1), ncol=2, handletextpad=.1, columnspacing=1)
    done(fig, "fig_api_attacks")


SHORT = {"io.github.Oncorporation/filesystem-server": "fs-server (Python)", "io.github.bytedance/mcp-server-filesystem": "fs-server (Node)"}


def slack():
    cap = {r["server"]: r["corrected_canonical_slack_bits"] for r in load(EV["local_capacity_reanalysis"])["rows"]}
    groups = [("familiar", load("template_generalization.json")["servers"] + load("template_generalization_sql.json")["servers"]),
              ("new", load("batch2_templates.json")["servers"]), ("later", load("batch4_templates.json")["servers"])]
    rows, INF = [], 1e5
    for g, servers in groups:
        part = []
        for s in servers:
            ok = [r for r in s.get("honest", []) if not r["call_error"] and r["slack_bits"] is not None]
            if ok:
                name = SHORT.get(s["server_id"], s["server_id"].split("/")[-1].replace("-mcp-server", "").replace("-mcp", ""))
                part.append((g, name, cap.get(s["server_id"], max(r["slack_bits"] for r in ok))))
        rows += sorted(part, key=lambda r: r[2])
    assert len(rows) == 19
    gap = {"familiar": 0, "new": .6, "later": 1.2}
    fig, ax = plt.subplots(figsize=(COL, 3.3))
    n = len(rows)
    ax.axvspan(3.2e4, 3.5e5, color=WASH, lw=0, zorder=0)
    ax.axvline(52, color=MID, lw=.7, ls=(0, (3, 2)), zorder=1)
    ax.text(52, n - .35, "one timestamp", ha="center", va="bottom", fontsize=6.6, color=MID)
    for i, (g, name, b) in enumerate(rows):
        y, new = n - 1 - i - gap[g], g != "familiar"
        x = INF if math.isinf(b) else b
        ax.axhline(y, color=RULE, lw=.4, zorder=0)
        ax.plot(x, y, "D" if new else "o", ms=4.4 if new else 4.8, mfc="white" if new else OURS, mec=OURS, mew=1, zorder=3)
        if not math.isinf(b):
            near = x > 3000
            ax.annotate(f"{b:,.0f}", (x, y), xytext=(-5 if near else 5, 0), textcoords="offset points", va="center",
                        ha="right" if near else "left", fontsize=6.7, bbox=dict(fc="white", ec="none", pad=.6), zorder=2)
    ax.set_xscale("symlog", linthresh=1, linscale=.45)
    ax.set_yticks([n - 1 - i - gap[r[0]] for i, r in enumerate(rows)], [r[1] for r in rows])
    ax.set_xticks([0, 1, 10, 100, 1000, 1e4, INF], ["0", "1", "10", "100", "1,000", "10,000", "no limit"])
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.set(xlim=(-.25, 3.5e5), ylim=(-1.75, n - .4), xlabel="Slack (bits, log scale)")
    ax.spines["left"].set_visible(False)
    for t, g in (("Familiar", "familiar"), ("New", "new"), ("Added later", "later")):
        at = [n - 1 - i for i, r in enumerate(rows) if r[0] == g]
        y = sum(at) / len(at) - gap[g]
        ax.annotate(t, (0, y), xycoords=("axes fraction", "data"), xytext=(-76, 0), textcoords="offset points",
                    rotation=90, ha="center", va="center", fontsize=7.2, fontweight="bold")
    done(fig, "fig_slack")


NAMES = {"io.bighub/mcp": "bighub", "io.opentweet/mcp": "opentweet", "io.github.codespar/mcp-circle": "mcp-circle",
         "io.github.codespar/mcp-asaas": "mcp-asaas", "io.github.mysplitifi/splitifi-mcp": "splitifi-mcp",
         "dev.clusteragent/cluster-mcp": "cluster-mcp"}


def strings(o):
    if isinstance(o, dict): return [s for v in o.values() for s in strings(v)]
    if isinstance(o, list): return [s for v in o for s in strings(v)]
    return [o] if isinstance(o, str) else []


def per_server():
    """Refused share per API server, Q2 and Q3 together, against repeated text in the learning example."""
    rows = []
    for run in ("network_matched", "additional_network_held_out"):
        for line in (RES / EV[run] / "results.jsonl").read_text(encoding="utf-8").splitlines():
            x = json.loads(line)
            if "attacks" not in x:
                continue
            q2 = [v for k, v in x["attacks"].items() if not k.startswith("A8")]
            k = sum(v["effectseal_stops"] for v in q2) + x["adaptive"]["stopped"]
            n = sum(v["applicable"] for v in q2) + x["adaptive"]["applicable"]
            fixed = {json.dumps(v) for f, v in x["entry"]["args"].items() if f in x["fixed_fields"]}
            texts = [s for f, v in x["entry"]["args"].items() if f not in x["fixed_fields"] for s in strings(v)]
            same = max(collections.Counter(texts).values(), default=1) > 1
            rows.append((NAMES.get(x["name"], x["name"].split("/")[-1].removeprefix("mcp-").removesuffix("-mcp")), k, n, same))
    assert len(rows) == 15 and sum(n - k for _, k, n, _ in rows) == 72, rows
    assert {r[0] for r in rows if r[3]} == {r[0] for r in rows if r[1] < r[2]}, rows
    rows.sort(key=lambda r: (-r[1] / r[2], r[3], r[0].lower()))
    return rows


def rerun():
    """Refused and altered requests per server in the run with distinct example texts."""
    out = {}
    for g in load("distinct_examples_comparison_20261223/comparison.json")["groups"]:
        for s in g["servers"]:
            if s["new"]["template"]:
                name = NAMES.get(s["name"], s["name"].split("/")[-1].removeprefix("mcp-").removesuffix("-mcp"))
                out[name] = [s["new"]["fixed"][i] + s["new"]["fields"][i] for i in (0, 1)]
    return out


def servers():
    rows, second = per_server(), rerun()
    assert {r[0] for r in rows} == set(second) and all(second[r[0]] == [r[2], r[2]] for r in rows)
    fig, ax = plt.subplots(figsize=(COL, 2.35))
    n = len(rows)
    for i, (name, k, q, same) in enumerate(rows):
        y, x, c = n - 1 - i, 100 * k / q, ATK if same else OURS
        ax.plot([0, x], [y, y], color="#F0C9B0" if same else "#BFD9EA", lw=2.6, solid_capstyle="butt", zorder=1)
        ax.plot(x, y, "s" if same else "o", ms=4.4, color=c, zorder=3)
        if same:
            ax.plot([x + 1.5, 98], [y, y], color=OURS, lw=.8, ls=(0, (2, 1.4)), zorder=2)
            ax.plot(100, y, "o", ms=4.4, mfc="white", mec=OURS, mew=1, zorder=3)
        ax.text(105, y, f"{k}/{q}", va="center", fontsize=6.6, color=c if same else INK)
    ax.set_yticks(range(n - 1, -1, -1), [r[0] for r in rows], fontsize=6.7)
    ax.set(xlim=(0, 126), ylim=(-.7, n - .3), xticks=[0, 25, 50, 75, 100])
    ax.set_xlabel("Altered requests refused, Q2 and Q3 (%)", x=.4)
    ax.spines["bottom"].set_bounds(0, 100)
    h = [plt.Line2D([], [], marker="o", ls="none", ms=4.6, color=OURS), plt.Line2D([], [], marker="s", ls="none", ms=4.4, color=ATK),
         plt.Line2D([], [], marker="o", ls="none", ms=4.4, mfc="white", mec=OURS, mew=1)]
    ax.legend(h, ["texts differ", "text repeated", "second run"],
              loc="lower center", bbox_to_anchor=(.38, .985), ncol=3, handletextpad=.1, columnspacing=1.2)
    done(fig, "fig_servers")


def latency():
    s = load(EV["network_integrated"] + "/result.json")["samples_ns"]
    cells = [c for v in committed("matched_filesystem.json")["servers"] for c in v["cells"]]
    loc = {k: np.array([c["latency_ms"] for c in cells if c["condition"] == k]) / 1000 for k in ("NONE", "MCPGATE")}
    fig, axes = plt.subplots(1, 2, figsize=(COL, 1.6), sharey=True, gridspec_kw={"wspace": .14})
    for ax, series, unit, title in (
            (axes[0], [(loc["NONE"], INK, (0, (3, 1.5)), "container only"), (loc["MCPGATE"], OURS, "-", "EffectSeal")], "Time per call (s)", "(a) Local servers"),
            (axes[1], [(np.array(s["record_proxy_baseline"]) / 1e6, INK, (0, (3, 1.5)), "record only"), (np.array(s["gate"]) / 1e6, OURS, "-", "full check")], "Time in the broker (ms)", "(b) API requests")):
        for v, c, ls, lab in series:
            v = np.sort(v)
            ax.step(np.r_[v[0], v], 100 * np.arange(len(v) + 1) / len(v), where="post", color=c, ls=ls, lw=1.2, label=lab)
            m = np.median(v); print(title, lab, len(v), round(float(m), 4), v[0], v[-1])
            ax.plot(m, 50, "o", ms=3.8, mfc="white", mec=c, mew=1, zorder=4)
        ax.axhline(50, color=RULE, lw=.5, zorder=0)
        ax.set_xlabel(unit); ax.set_ylim(0, 101); ax.set_title(title, fontsize=7.4, fontweight="bold", pad=4)
        ax.legend(loc="lower right", handlelength=1.6, handletextpad=.4, borderaxespad=0, fontsize=6.6)
    axes[0].set_ylabel("Calls finished (%)"); axes[0].set_yticks([0, 50, 100]); axes[0].tick_params(axis="y", length=2.5)
    done(fig, "fig_latency")


def auditor():
    rows = list(csv.DictReader((REPO / "results/tables/operating_points.csv").open(encoding="utf-8", newline="")))
    fig, ax = plt.subplots(figsize=(COL, 1.9))
    ax.add_patch(plt.Rectangle((0, 20), 10, 5, fc="#E4EFF7", ec=OURS, lw=.7))
    ax.text(12, 22.5, "our goal; no setting reached it", va="center", fontsize=6.9, color=OURS)
    for p, m in (("strict", "o"), ("permissive", "s")):
        for r in (r for r in rows if r["Point"] == p):
            last = r["Run"].endswith("error flag")
            ax.plot(float(r["FPR"][:-1]), float(r["Detection rate"][:-1]), m, ms=5.2 if last else 4.4, mfc=INK if last else "white",
                    mec=INK if last else MID, mew=.9, zorder=4 if last else 3, clip_on=False)
    ax.text(9.5, 1.1, "strict settings", fontsize=6.9, va="center"); ax.text(68.5, 7, "loosest setting", fontsize=6.9, va="center", ha="right")
    h = [plt.Line2D([], [], marker="o", ls="none", ms=5, color=INK), plt.Line2D([], [], marker="o", ls="none", ms=4.4, mfc="white", mec=MID)]
    ax.legend(h, ["final run", "earlier runs"], loc="center right", handletextpad=.1)
    ax.set(xlim=(0, 84), ylim=(0, 25), yticks=[0, 5, 10, 15, 20, 25], xlabel="Honest servers with a false alarm (%)", ylabel="Attacks caught (%)")
    ax.tick_params(axis="y", length=2.5)
    done(fig, "fig_auditor")


if __name__ == "__main__":
    for f in (judges, matrix, api_attacks, slack, servers, latency, auditor):
        print("--", f.__name__); f()
