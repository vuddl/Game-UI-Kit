"""Slice 11: the WORDS of the skill (SKILL.md, the trial commands, references/) against the real code.

The documents teach a loop and hold knowledge; the code holds the logic. These tests keep the two
from drifting: no policy number in the instructions, every command they name exists in the CLI
parser, every action `export next` can return is in the action table, every reference the code
points to exists, and the example plan passes the real gate.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pytest

import _export_helpers as EH
import _sprite_helpers as SH
from gui import cli

V2 = Path(__file__).resolve().parents[1]
SKILL = V2 / "game-ui-kit"
MAIN = SKILL / "SKILL.md"
COMMANDS = {n: V2 / "commands" / n / "SKILL.md" for n in ("export2", "info2", "reset2")}
REFS = sorted((SKILL / "references").glob("*.md"))
DOCS = [MAIN, *COMMANDS.values(), *REFS]
GUI = SKILL / "scripts" / "gui"


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def frontmatter(p: Path) -> tuple[dict, str]:
    text = read(p)
    assert text.startswith("---\n"), f"{p}: no frontmatter"
    head, _, body = text[4:].partition("\n---\n")
    meta = {}
    for line in head.splitlines():
        key, sep, value = line.partition(":")
        assert sep and key.strip() and not key.startswith(" "), f"{p}: bad frontmatter line {line!r}"
        value = value.strip()
        if value[:1] == '"':
            value = json.loads(value)                      # a quoted YAML scalar we write is valid JSON
        else:
            assert ": " not in value and "#" not in value, f"{p}: quote the value of {key}"
        meta[key.strip()] = value
    return meta, body


# ------------------------------------------------------------------ frontmatter

@pytest.mark.parametrize("path,name", [(MAIN, "game-ui-kit-v2")] + [(p, n) for n, p in COMMANDS.items()])
def test_frontmatter(path, name):
    meta, body = frontmatter(path)
    assert set(meta) == {"name", "description"}
    assert meta["name"] == name and re.fullmatch(r"[a-z0-9-]+", name)
    assert 40 <= len(meta["description"]) <= 1024 and "\n" not in meta["description"]
    assert body.strip()


def test_trial_names_do_not_collide_with_the_old_skill():
    old = {"game-ui-kit", "setup", "wireframe", "mockup", "export", "info", "reset"}
    assert not old & ({frontmatter(MAIN)[0]["name"]} | set(COMMANDS))
    for name, path in COMMANDS.items():
        body = frontmatter(path)[1]
        assert "game-ui-kit-v2" in body and f"${name[:-1]}`" in body      # points to the main skill, says its final name


def test_sizes():
    assert len(read(MAIN).splitlines()) <= 120
    for p in COMMANDS.values():
        assert len(read(p).splitlines()) <= 25
    assert len(read(SKILL / "references" / "design-thinking.md").splitlines()) <= 200
    for p in DOCS:
        assert "\r" not in read(p) and "�" not in read(p)


# ------------------------------------------------------------- no policy numbers

_ALLOWED = (r"py -3", r"python3", r"9-slice", r"-v2\b", r"\bv2\b", r"\b(export|info|reset)2\b")


def _numbers(text: str) -> list[str]:
    for pat in _ALLOWED:
        text = re.sub(pat, " ", text)
    text = re.sub(r"(?m)^\s*\d+\.\s", "", text)            # numbered list markers
    text = re.sub(r"(?m)^\| [0-5] \|", "|", text)          # the exit-code table: codes 0-5
    return re.findall(r"\d+(?:[.,]\d+)?", text)


@pytest.mark.parametrize("path", [MAIN, *COMMANDS.values()], ids=lambda p: p.parent.name)
def test_instructions_hold_no_numbers_of_the_policy(path):
    """Thresholds live in policy/thresholds.json. The instructions carry NO number at all besides the
    exit codes, so none of them can go stale or be read as a rule (design 2.1)."""
    body = frontmatter(path)[1]
    assert _numbers(body) == [], _numbers(body)
    for word in ("SSIM", "ΔE", "pHash", " px", "%", "pixel sha"):
        assert word not in body, word


def test_number_scan_catches_a_threshold():
    assert _numbers("block below 0.80 or when larger than 1.5 times, 64 px, 3 attempts") == ["0.80", "1.5", "64", "3"]
    assert _numbers("| 2 | A check blocks |\n1. run `py -3 x` for 9-slice in export2") == []


# ------------------------------------------------------------ commands exist

def _subcommands(parser) -> dict:
    for a in parser._actions:
        if isinstance(a, argparse._SubParsersAction):
            return a.choices
    return {}


def _options(parser) -> set[str]:
    return {s for a in parser._actions for s in a.option_strings}


PARSER = cli.build_parser()
GROUPS = _subcommands(PARSER)


def _spans(text: str) -> list[str]:
    """Everything written as code: `inline` spans and the lines of fenced blocks (not JSON examples)."""
    spans = []
    for lang, block in re.findall(r"```(\w*)\n(.*?)```", text, flags=re.S):
        if lang != "json":
            spans += [ln.split("#")[0].strip() for ln in block.splitlines()]
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    return spans + re.findall(r"`([^`\n]+)`", text)


def _cli_calls(span: str) -> list[list[str]]:
    """The gui.py invocations a code span shows, as word lists (placeholders and quoted text dropped)."""
    span = re.sub(r'"[^"]*"', "", span)
    span = re.sub(r"<[^>]*>", "", span)
    calls = []
    for part in re.split(r"gui\.py", span)[1:] if "gui.py" in span else [span]:
        words = part.replace("...", " ").split()
        if words and words[0] in GROUPS:
            calls.append(words)
    return calls


def _check_call(words: list[str], where: str) -> bool:
    group = GROUPS[words[0]]
    subs = _subcommands(group)
    parser, rest = group, words[1:]
    if subs:
        if not rest or not re.fullmatch(r"[a-z][a-z-]*", rest[0]):
            return False                                    # `export` alone, or prose: not a command
        assert rest[0] in subs, f"{where}: `{' '.join(words[:2])}` is not a command of gui.py"
        parser, rest = subs[rest[0]], rest[1:]
        deeper = _subcommands(parser)                       # three levels: `psd recipe draft` (P2, 06/12)
        if deeper and rest and re.fullmatch(r"[a-z][a-z-]*", rest[0]):
            assert rest[0] in deeper, f"{where}: `{' '.join(words[:3])}` is not a command of gui.py"
            parser, rest = deeper[rest[0]], rest[1:]
    for w in rest:
        if w.startswith("--"):
            assert w.split("=")[0] in _options(parser), f"{where}: `{' '.join(words)}`: unknown option {w}"
    return True


def test_every_command_in_the_documents_exists_in_the_cli():
    seen = set()
    for doc in DOCS:
        for span in _spans(read(doc)):
            explicit = "gui.py" in span
            for words in _cli_calls(span):
                if not explicit and (len(words) < 2 or not _subcommands(GROUPS[words[0]])):
                    continue                                # a bare word such as `info` or `reset` in prose
                if _check_call(words, doc.name):
                    seen.add(" ".join(words[:2]) if _subcommands(GROUPS[words[0]]) else words[0])
    # the loop cannot be taught without these
    need = {"kit doctor", "kit resolve", "kit init", "export begin", "export next", "export add-source", "export plan",
            "export add-image", "export redo", "export package", "export done", "export report", "ask wait",
            "ask cancel", "question answer", "info", "reset"}
    assert need <= seen, sorted(need - seen)
    # commands of the design that this CLI does not have must not be taught
    for doc in DOCS:
        for ghost in ("gui.py task", "gui.py sprite", "state.py", "uikit.py", "workflow.py"):   # `psd` exists since P2
            assert ghost not in read(doc), f"{doc.name}: {ghost}"


def test_command_scan_catches_a_wrong_command():
    with pytest.raises(AssertionError):
        _check_call(["export", "approve"], "x")
    with pytest.raises(AssertionError):
        _check_call(["export", "plan", "--params"], "x")
    assert _cli_calls('py -3 <skill>/scripts/gui.py export add-image --request <id> --file "<image>"') == [
        ["export", "add-image", "--request", "--file"]]


def test_every_command_the_code_tells_the_model_to_run_is_taught():
    """`then` / `run` / `open` strings of flow.py are built with cmd(kit, "<group> <command> ...")."""
    src = read(GUI / "export" / "flow.py") + read(GUI / "cli" / "export_cmd.py") + read(GUI / "cli" / "ask_cmd.py")
    told = set()
    for text in re.findall(r'cmd\(kit,\s*f?["\']([^"\']+)', src):
        words = text.split()
        if words[0] in GROUPS and len(words) > 1:
            assert _check_call([w for w in words if "{" not in w and "<" not in w], "flow.py")
            told.add(" ".join(words[:2]))
    assert {"export next", "export prepare", "export plan", "export add-image", "export sprites", "export assemble",
            "export package", "export redo", "export done", "ask open", "ask wait", "review open",
            "question answer"} <= told
    main = read(MAIN)
    taught = {" ".join(w[:2]) for span in _spans(main) + _spans(read(SKILL / "references" / "sprite.md"))
              for w in _cli_calls(span) if len(w) > 1}
    silent = {"export prepare", "export sprites", "export assemble", "ask open", "review open"}   # arrive verbatim in `run` / `open`
    assert told - silent <= taught, sorted(told - silent - taught)


# ------------------------------------------------------------------- actions

def _flow_actions() -> set[str]:
    src = read(GUI / "export" / "flow.py")
    found = set(re.findall(r'"action":\s*"(\w+)"', src))
    for a, b in re.findall(r'"action":\s*"(\w+)"\s+if\s+\w+\s+else\s+"(\w+)"', src):
        found |= {a, b}
    return found


def _table_actions() -> dict[str, str]:
    rows = {}
    for line in read(MAIN).splitlines():
        m = re.match(r"\| `(\w+)` \|", line)
        if m and m.group(1) != "action":                   # not the header row
            rows[m.group(1)] = line
    return rows


def test_action_table_is_exactly_what_next_can_return():
    actions, table = _flow_actions(), _table_actions()
    assert actions == {"run", "author", "generate", "ask_form", "ask_review", "ask_question", "fix", "stop_report", "done"}
    assert set(table) == actions, (sorted(actions - set(table)), sorted(set(table) - actions))
    for row in table.values():
        assert len([c for c in row.split("|") if c.strip()]) == 4, row       # action, meaning, what you do, hand in


def test_exit_codes_table_matches_errors_py():
    from gui.kit import errors

    codes = {getattr(errors, n) for n in dir(errors) if n.startswith("EXIT_")}
    rows = set(map(int, re.findall(r"(?m)^\| ([0-9]) \|", read(MAIN))))
    assert rows == codes == set(range(6))


def test_fields_the_table_names_are_in_the_real_actions(kit, tmp_path):
    """Drive the sample kit and check that the keys the table tells the model to read are really there."""
    table = _table_actions()

    def named(action: str) -> set[str]:
        return set(re.findall(r"`([a-z_]+)`", table[action].split("|", 2)[2]))      # the cells after the action name

    k = ("--kit", kit.root)
    assert EH.run("export", "begin", *k)[1] == 0
    form, code = EH.run("export", "next", *k)
    assert (form["action"], code) == ("ask_form", 3) and {"open", "then", "add_source"} <= named("ask_form") & set(form)
    EH.send_form_in_process(kit, {"Home.png": SH.home_png(), "Pause.png": SH.pause_png()})
    run_, code = EH.run("export", "next", *k)
    assert (run_["action"], code) == ("run", 0) and {"run", "then"} <= named("run") & set(run_)
    assert EH.run("export", "prepare", *k)[1] == 0
    author, code = EH.run("export", "next", *k)
    assert (author["action"], code) == ("author", 4)
    assert {"targets", "read", "write", "fields", "rules", "schema", "then"} <= named("author") & set(author)
    for ref in author["read"]:
        assert (SKILL / ref.split("#")[0]).is_file()
    layouts = [t["layout"] for t in author["targets"]]
    assert EH.run("export", "plan", "--from", EH.write_draft(kit, SH.two_screen_plan(*layouts)), *k)[1] == 0
    review, code = EH.run("export", "next", *k)
    assert (review["action"], code) == ("ask_review", 3) and {"open", "then", "summary"} <= named("ask_review") & set(review)
    EH.review_in_process(kit, "plan_review")
    gen, code = EH.run("export", "next", *k)
    assert (gen["action"], code) == ("generate", 4)
    assert {"prompt", "references", "expect", "key_color", "then"} <= named("generate") & set(gen)
    for action in (form, run_, author, review, gen):
        assert action["message"] and action["stage"]


# ---------------------------------------------------------------- references

def _anchors(path: Path) -> set[str]:
    text = read(path)
    ids = set(re.findall(r'<a id="([^"]+)"></a>', text))
    for title in re.findall(r"(?m)^#+\s+(.*)$", text):
        ids.add(re.sub(r"[^a-z0-9 -]", "", title.lower()).strip().replace(" ", "-"))
    return ids


def _check_ref(base: Path, target: str, where: str) -> None:
    path, _, anchor = target.partition("#")
    file = (base / path).resolve() if path else None
    assert file and file.is_file(), f"{where}: {target} does not exist"
    if anchor:
        assert anchor in _anchors(file), f"{where}: no anchor #{anchor} in {path}"


def test_every_reference_the_code_returns_exists():
    found = set()
    for py in GUI.rglob("*.py"):
        for ref in re.findall(r"references/[\w./-]+\.md(?:#[\w-]+)?", read(py)):
            _check_ref(SKILL, ref, py.name)
            found.add(ref)
    assert "references/sprite.md#lap-ke-hoach" in found


def test_links_between_the_documents_resolve():
    for doc in [MAIN, *REFS]:
        for target in re.findall(r"\]\(([^)]+)\)", read(doc)):
            if not re.match(r"https?:", target):
                _check_ref(doc.parent, target, doc.name)
    names = {p.name for p in REFS}
    assert {"sprite.md", "design-thinking.md"} <= names
    for name in names:                                       # no orphan knowledge file
        assert f"references/{name}" in read(MAIN), name


def test_design_thinking_cites_real_rules():
    inventory = read(V2.parent / "rebuild" / "inventory" / "1-thiet-ke.md")
    known = set(re.findall(r"(?m)^\| (TK-\d{3}) \|", inventory))
    cited = set(re.findall(r"TK-\d{3}", read(SKILL / "references" / "design-thinking.md")))
    assert len(cited) >= 40 and cited <= known, sorted(cited - known)


# ------------------------------------------------------------- knowledge vs code

def test_sprite_md_covers_the_codes_the_model_will_meet():
    doc = read(SKILL / "references" / "sprite.md")
    masters = read(GUI / "export" / "masters.py")
    hints = set(re.findall(r'(?m)^    "([A-Z_]+)":', masters.split("_HINTS = {")[1].split("}")[0]))
    cut = set(re.findall(r'\["([A-Z_]+)"\]', masters))
    stops = set(re.findall(r'"code":\s*"([A-Z_]+)"', read(GUI / "export" / "flow.py")))
    flow_codes = set(re.findall(r'\["([A-Z_]+)"\]', read(GUI / "export" / "flow.py")))
    handin = set(re.findall(r'GuiError\("([A-Z_]+)"', masters))
    assert len(hints) >= 10 and {"EMPTY_SHEET", "SHEET_COUNT_MISMATCH", "BACKGROUND_NOT_FLAT"} <= cut
    missing = sorted(c for c in hints | cut | stops | flow_codes | handin if f"`{c}`" not in doc)
    assert not missing, missing
    gate = read(GUI / "gates" / "data_export.py").split("def component_plan")[1].split('"""')[1]
    plan_codes = set(re.findall(r"(?m)^    ([A-Z][A-Z_0-9]{5,})\b", gate)) | {"PLAN_SCHEMA_INVALID"}
    missing = sorted(c for c in plan_codes - {"PLAN_MISSING", "PLAN_TARGET_MISMATCH"} if f"`{c}`" not in doc)
    assert not missing, missing


def test_sprite_md_names_only_roles_parts_and_masters_the_gate_knows():
    from gui.gates import data_export as G

    doc = read(SKILL / "references" / "sprite.md")
    plan_part = doc.split('<a id="sinh-anh"></a>')[0]
    for role in G.ROLES:
        assert f"`{role}`" in plan_part, role
    for kind in G.MASTER_KINDS:
        assert f'"kind": "{kind}"' in plan_part, kind
    for value in re.findall(r"`parts: \[([^\]]+)\]`", plan_part):
        assert set(json.loads(f"[{value}]")) <= set(G.PARTS), value


def test_the_example_plan_passes_the_real_gate(kit):
    doc = read(SKILL / "references" / "sprite.md")
    example = json.loads(re.search(r"```json\n(.*?)```", doc, flags=re.S).group(1))
    assert not {"schema", "run_id", "targets", "max_placement", "reuse"} & set(example)
    EH.to_plan_stage(kit)                                    # one screen, layout shop__v1, 400x600
    author = EH.run("export", "next", "--kit", kit.root)[0]
    assert [t["layout"] for t in author["targets"]] == ["shop__v1"] and author["targets"][0]["size"] == [400, 600]
    payload, code = EH.run("export", "plan", "--from", EH.write_draft(kit, example), "--kit", kit.root)
    assert code == 0, payload
    assert payload["summary"]["components"] == len(example["components"])
    assert payload["summary"]["image_gen_total"] == example["image_gen_total"]
