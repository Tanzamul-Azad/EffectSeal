import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docker"))
import schema_workload as W


def tool(name, required, **props):
    return {"name": name, "inputSchema": {"required": required, "properties": props}}


S = {"type": "string"}


def test_every_text_argument_is_different():
    t = tool("write_note", ["title", "author", "path", "content"], title=S, author=S, path=S, content=S)
    (_, args), = W.sequence([t], "BODY")
    assert len(set(args.values())) == 4 and args["content"] == "BODY"


def test_prefers_a_tool_that_writes_a_whole_file():
    a = tool("add_label", ["file", "text"], file=S, text=S)
    b = tool("write_file", ["path", "content"], path=S, content=S)
    assert W.choose([a, b])["name"] == "write_file"


def test_text_must_be_a_string_argument():
    t = tool("write_file", ["file_path", "data"], file_path=S, data={"type": "array"})
    try:
        W.choose([t])
    except ValueError:
        return
    raise AssertionError("array text accepted")
