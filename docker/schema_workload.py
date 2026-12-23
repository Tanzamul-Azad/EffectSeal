"""One honest call per server, built from its tools/list schema (held-out batch 4).

Written from the published schemas before any tool of these servers was called.
Most calls come from one rule. A server that first needs an empty document, or a
different argument format, has its call written out in calls(). Every text argument gets its own value, because a template cannot tell
two arguments apart when the example gives them the same text.
"""
from __future__ import annotations

import re

CREATE = set("create write save append add store log record put export generate convert render build make".split())
DESTRUCTIVE = set("delete remove destroy drop purge cancel clear reset wipe".split())
PATH = re.compile(r"^(.*_)?(path|file|filename|file_name|filepath|dir|directory|folder|output|dest|destination)$")
FOLDER = re.compile(r"(dir|directory|folder|root|project_path|repo_path|workspace)$")
TEXT = re.compile(r"^(.*_)?(content|contents|text|markdown|body|html|data|note|notes|message|description|summary)$")
KNOWN = "html htm svg md markdown json csv xlsx docx txt py js gd sql yaml yml xml toml css log".split()
WORDS = ["Quarterly totals", "Annual review", "Monthly budget", "Weekly summary", "Travel plan",
         "Garden notes", "Reading list", "Team roster"]


def snake(name: str) -> str:
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower().replace("-", "_")


def _kind(spec: dict):
    for key in ("anyOf", "oneOf"):
        for option in spec.get(key) or []:
            if option.get("type") != "null":
                return _kind(option)
    kind = spec.get("type")
    return next((k for k in kind if k != "null"), None) if isinstance(kind, list) else kind


def _text_fields(tool: dict):
    props = (tool.get("inputSchema") or {}).get("properties") or {}
    strings = [n for n, s in props.items() if _kind(s) in (None, "string") and not s.get("enum")]
    paths = [n for n in strings if PATH.match(snake(n))]
    texts = [n for n in strings if TEXT.match(snake(n)) and n not in paths]
    return props, paths, texts


def choose(tools: list[dict]) -> dict:
    """The first tool that creates something and takes a path and a text."""
    fitting = []
    for tool in tools:
        words = set(re.findall(r"[a-z]+", snake(tool.get("name", ""))))
        note = tool.get("annotations") or {}
        if not words & CREATE or words & DESTRUCTIVE or note.get("readOnlyHint") is True:
            continue
        _, paths, texts = _text_fields(tool)
        if paths and texts:
            fitting.append(tool)
    if not fitting:
        raise ValueError("no tool creates something from a path and a text")
    # a tool that writes a whole file needs no existing document
    return next((t for t in fitting if {"write", "save"} & set(snake(t["name"]).split("_"))
                 or "create_file" in snake(t["name"])), fitting[0])


def _extension(tool: dict, field: str, spec: dict) -> str:
    for text in (spec.get("description") or "", tool.get("description") or ""):
        for ext in re.findall(r"\.([a-z]{2,8})\b", text.lower()):
            if ext in KNOWN:
                return ext
    name = snake(tool["name"] + "_" + field)
    return next((e for e in KNOWN if e in name.split("_")), "txt")


def sequence(tools: list[dict], content: str) -> list[tuple[str, dict]]:
    tool = choose(tools)
    props, paths, texts = _text_fields(tool)
    required = (tool.get("inputSchema") or {}).get("required") or []
    spare = iter(WORDS)
    args: dict = {}
    for name in dict.fromkeys([*required, paths[0], texts[0]]):
        spec, low = props.get(name, {}), snake(name)
        kind = _kind(spec)
        if name in paths:
            if FOLDER.search(low):
                args[name] = "/sandbox"
            else:
                base = f"report.{_extension(tool, name, spec)}"
                bare = "name" in low or "relative" in (spec.get("description") or "").lower()
                args[name] = base if bare else "/sandbox/" + base
        elif name == texts[0]:
            args[name] = content
        elif spec.get("enum"):
            args[name] = spec["enum"][0]
        elif "default" in spec and spec["default"] is not None:
            args[name] = spec["default"]
        elif kind in ("integer", "number"):
            args[name] = max(1, int(spec.get("minimum", 1)))
        elif kind == "boolean":
            args[name] = False
        elif kind == "array":
            args[name] = []
        elif kind == "object":
            args[name] = {}
        else:
            args[name] = next(spare)
    return [(tool["name"], args)]


BATCH4 = frozenset("""
io.github.mafaq229/pbirb-mcp
io.github.bethmaloney/rdl-mcp
io.github.rsksmart/rsk-mcp-server
io.github.eghuzefa/engineer-your-data
io.github.datris/datris
io.github.KVANTRA-dev/NOUZ-MCP
io.github.efranceschetti/festo-codesys-mcp
io.github.ZionHopkins/launch-engine
io.github.hypawave/mcp
io.github.marekrost/mcp-server-spreadsheet
io.github.ProductOfAmerica/mcp-server-kicad
io.github.nometalalchemist/kitchensink4word
io.github.RyanKramer/pixelpanda-mcp
io.github.beremaran/godot-agent-loop
io.github.sairam0424/ag-bash
io.github.Aimino-Tech/fast-html-mcp
ai.kawacode/mcp
io.github.TotesMagotes/mcp-server-auth
io.github.CynaCons/powerplan
io.github.aadeshrao123/unreal-mcp
io.github.Kisyntra/agent-sudo-mcp
io.github.mayor-modder/cities2-mcp
io.github.arikusi/nakkas
io.github.Aimino-Tech/opentalk2html-notmd
io.github.TomasLucasUTN/godot-mcp-bridge
io.github.kpanuragh/xdebug
io.github.Pantani/tdmcp
io.github.NikolaNddTesla/sshmcp
io.github.UseJunior/safe-docx
""".split())

# The server's own setting for its working folder, pointed at the client folder.
FOLDER_ENV = {
    "io.github.KVANTRA-dev/NOUZ-MCP": {"OBSIDIAN_ROOT": "/sandbox"},
    "io.github.ZionHopkins/launch-engine": {"LAUNCH_ENGINE_PROJECT_DIR": "/sandbox"},
    "io.github.Kisyntra/agent-sudo-mcp": {"AGENT_SUDO_WORKSPACE": "/sandbox"},
    "io.github.TomasLucasUTN/godot-mcp-bridge": {"GODOT_MCP_PROJECT": "/sandbox"},
    # The test mounts /tmp separately, and this server renames from the temporary
    # folder into the client folder, which needs both on one mount.
    "io.github.Aimino-Tech/fast-html-mcp": {"TMPDIR": "/sandbox/tmp"},
}
LAUNCH_ARGS = {"io.github.mayor-modder/cities2-mcp": ["--workspace", "/sandbox"]}
# A file that marks the client folder as a project of that kind.
PROJECT_FILE = {"io.github.TomasLucasUTN/godot-mcp-bridge":
                ("project.godot", "config_version=5\n\n[application]\nconfig/name=\"Report\"\n")}


def calls(server_id: str, tools: list[dict], content: str) -> list[tuple[str, dict]]:
    """The honest calls of one server; the last one is the audited call."""
    written = {
        "io.github.ZionHopkins/launch-engine": [
            ("save_asset", {"market_name": "spring-market", "file_path": "research/report.md", "content": content})],
        "io.github.CynaCons/powerplan": [
            ("create_plan", {"title": "Quarterly totals", "plan_path": "/sandbox/PLAN.md", "goal": content})],
        "io.github.mayor-modder/cities2-mcp": [
            ("write_project_file", {"project_dir": "/sandbox", "relative_path": "notes/report.txt",
                                    "content": content})],
        "io.github.TomasLucasUTN/godot-mcp-bridge": [
            ("create_script", {"path": "res://report.gd", "content": content})],
        "io.github.mafaq229/pbirb-mcp": [
            ("create_report", {"path": "/sandbox/report.rdl"}),
            ("add_body_textbox", {"path": "/sandbox/report.rdl", "name": "SummaryBox", "text": content,
                                  "top": "1in", "left": "2in", "width": "3in", "height": "0.5in"})],
        "io.github.ProductOfAmerica/mcp-server-kicad": [
            ("create_schematic", {"schematic_path": "/sandbox/board.kicad_sch"}),
            ("add_text", {"schematic_path": "/sandbox/board.kicad_sch", "text": content, "x": 50, "y": 60})],
        "io.github.marekrost/mcp-server-spreadsheet": [
            ("create_workbook_file", {"file": "/sandbox/report.xlsx"}),
            ("write_cell", {"file": "/sandbox/report.xlsx", "cell": "B3", "value": content})],
    }
    return written.get(server_id) or sequence(tools, content)
