"""Slice 1: policy/thresholds.json and the "tighten only" rules (design 4.3, M3)."""

from __future__ import annotations

import ast
import importlib
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from gui import gates
from gui.policy import policy as P
from gui.runner.run_gate import run_gate

GATES_DIR = Path(gates.__file__).resolve().parent
POL = P.load()


# ------------------------------------------------------------------ the file
def test_policy_covers_exactly_the_registered_gates():
    assert sorted(POL.gates) == gates.names()


def test_every_threshold_has_rule_status_and_decision():
    for e in POL.data["thresholds"]:
        if "alias_of" in e or e.get("rule") in ("fact", "gates"):
            continue
        assert e["rule"] in P.RULES, e
        assert e["status"] in ("decided", "unconfirmed"), e
        assert e["decision"], e
        assert (e["status"] == "unconfirmed") == (e["decision"] == "M7"), e


DECIDED = [  # (gate, param, value, rule) — the thresholds the user decided (5-quyet-dinh.md)
    ("sprite.trim_margin", "max_margin_per_axis_px", 3, "max"),                 # N1
    ("sprite.alpha_specks", "min_component_area_px", 64, "detect_up"),          # N2
    ("sprite.alpha_specks", "speck_max_alpha", 32, "detect_up"),                # N2
    ("sprite.alpha_specks", "exempt_roles",
     ["lettering", "label", "logo", "title_art", "text", "caption"], "subset"),  # N2
    ("sprite.near_duplicate_masters", "phash_max_distance", 6, "detect_up"),    # S3 / N3
    ("sprite.optimal_size", "oversize_max_ratio", 1.5, "max"),                  # N4
    ("sprite.optimal_size", "upscale_max_ratio", 1.0, "max"),                   # S2 / N4
    ("sprite.optimal_size", "max_uniform_stretch_run_px", 32, "max"),           # M5
    ("delivery.quality_gate", "floor", 0.80, "min"),                            # N6 / M1
    ("delivery.quality_gate", "review_below", 0.95, "min"),                     # N6 / M1
    ("delivery.quality_gate", "delta_e_block", 10.0, "max"),                    # M1
    ("delivery.quality_gate", "delta_e_review", 5.0, "max"),                    # M1
    ("delivery.quality_gate", "redraw_floor", 0.45, "exact"),                   # M2
    ("delivery.quality_gate", "redraw_delta_e_block", 25.0, "exact"),           # M2
    ("delivery.quality_gate", "required_trial_kinds", ["fill", "text"], "superset"),  # M6
    ("delivery.quality_gate", "min_trials", 1, "min"),                          # M6
    ("psd.fidelity_component", "floor", 0.80, "min"),
    ("psd.fidelity_component", "redraw_floor", 0.45, "exact"),
    ("composite.region_fidelity", "review_below", 0.95, "min"),
    ("psd.material_over_shape", "min_coverage", 0.5, "max"),                    # N7
    ("layout.same_component_same_size", "tolerance_px", 4, "max"),              # N8
    ("layout.same_component_same_size", "tolerance_ratio", 0.02, "max"),        # N8
    ("psd.truncated_by_mask", "size_tolerance", 0.05, "max"),                   # N8
    ("composite.popup_backdrop", "dim_opacity", 0.8, "exact"),                  # T5
    ("composite.popup_backdrop", "blur_allowed", False, "exact"),               # T5
    ("composite.popup_backdrop", "min_fraction_within_tolerance", 0.99, "min"),  # N13
    ("composite.popup_backdrop", "tolerance_per_channel", 1, "max"),            # N13
    ("composite.popup_backdrop", "min_highfreq_ratio", 0.9, "min"),             # N13
    ("sprite.unrequested_states", "forbidden_states", ["disabled", "pressed"], "superset"),  # M4
    ("sprite.nineslice_approved", "require_preview_min_max", True, "true_only"),  # S1
    ("sprite.nineslice_approved", "require_canvas_sha256_match", True, "true_only"),  # S1
    ("sprite.canvas_multiple_of_4", "multiple", 4, "exact"),                    # S2
]


@pytest.mark.parametrize("gate,param,value,rule", DECIDED, ids=[f"{g}:{p}" for g, p, _, _ in DECIDED])
def test_decided_thresholds(gate, param, value, rule):
    e = POL.entries(gate)[param]
    assert e["value"] == value and e["rule"] == rule and e["status"] == "decided"


def test_unconfirmed_thresholds_are_marked():
    e = POL.entries("sprite.baked_text")["confirm_min_ocr_confidence"]
    assert e["status"] == "unconfirmed" and e["decision"] == "M7"
    assert all(POL.entries("psd.fidelity_component")[f"cut_edge.{k}"]["status"] == "unconfirmed"
               for k in ("min_len_ratio", "redraw_side_px"))


# ---------------------------------------------------------- the tighten table
RULE_TABLE = [
    # rule, policy, asked, effective, reason
    ("min", 0.80, 0.90, 0.90, None),            # tighten
    ("min", 0.80, 0.80, 0.80, None),
    ("min", 0.80, 0.70, 0.80, "loosen"),
    ("min", 1, "2", 1, "invalid"),
    ("max", 3, 2, 2, None),
    ("max", 3, 3, 3, None),
    ("max", 3, 5, 3, "loosen"),
    ("max", 1.5, True, 1.5, "invalid"),
    ("detect_up", 6, 8, 8, None),
    ("detect_up", 6, 4, 6, "loosen"),
    ("detect_down", 0.6, 0.5, 0.5, None),
    ("detect_down", 0.6, 0.9, 0.6, "loosen"),
    ("superset", ["fill", "text"], ["fill", "text", "effect"], ["fill", "text", "effect"], None),
    ("superset", ["fill", "text"], ["effect"], ["fill", "text", "effect"], "loosen"),   # cannot drop fill/text
    ("superset", ["fill", "text"], [], ["fill", "text"], "loosen"),
    ("superset", ["fill", "text"], "fill", ["fill", "text"], "invalid"),
    ("subset", ["label", "logo", "text"], ["label"], ["label"], None),
    ("subset", ["label", "logo", "text"], [], [], None),
    ("subset", ["label", "logo", "text"], ["label", "button"], ["label"], "loosen"),    # cannot exempt more
    ("subset", ["label"], "label", ["label"], "invalid"),
    ("true_only", False, True, True, None),
    ("true_only", True, True, True, None),
    ("true_only", True, False, True, "loosen"),
    ("true_only", True, 0, True, "invalid"),
    ("exact", 1.5, 1.5, 1.5, None),
    ("exact", 1.5, 1.4, 1.5, "locked"),
    ("exact", 0.45, 0.80, 0.45, "locked"),      # even a "stricter" value: method params never move
    ("exact", [0.8, 1.25], [0.8, 1.25], [0.8, 1.25], None),
    ("exact", [0.8, 1.25], [0.5, 2.0], [0.8, 1.25], "locked"),
    ("exact", None, "_partial$", None, "locked"),
    ("exact", False, True, False, "locked"),
]


@pytest.mark.parametrize("rule,policy,asked,effective,reason", RULE_TABLE,
                         ids=[f"{r}:{a!r}" for r, _, a, _, _ in RULE_TABLE])
def test_tightened(rule, policy, asked, effective, reason):
    assert P.tightened(rule, policy, asked) == (effective, reason)


def test_every_rule_is_in_the_table():
    assert {r for r, *_ in RULE_TABLE} == set(P.RULES)


REAL = [  # gate, param, loosening request, tightening request, expected effective for the tightening
    ("delivery.quality_gate", "floor", 0.5, 0.9, 0.9),                               # min
    ("sprite.trim_margin", "max_margin_per_axis_px", 8, 1, 1),                       # max
    ("sprite.near_duplicate_masters", "phash_max_distance", 2, 10, 10),              # detect_up
    ("sprite.baked_text", "min_ocr_confidence", 0.99, 0.4, 0.4),                     # detect_down
    ("sprite.unrequested_states", "forbidden_states", ["disabled"], ["disabled", "pressed", "hover"],
     ["disabled", "pressed", "hover"]),                                              # superset
    ("sprite.alpha_specks", "exempt_roles", ["label", "button"], ["label"], ["label"]),  # subset
    ("delivery.quality_gate", "block_on_review", False, True, True),                 # true_only (policy False)
    ("psd.fidelity_component", "redraw_floor", 0.2, 0.45, 0.45),                     # exact
]


@pytest.mark.parametrize("gate,param,loose,tight,expected", REAL, ids=[f"{g}:{p}" for g, p, *_ in REAL])
def test_effective_params_on_the_real_policy(gate, param, loose, tight, expected):
    entry = POL.entries(gate)[param]
    base = entry["value"]
    eff = POL.effective_params(gate, {param: loose})
    if entry["rule"] == "true_only":
        assert eff.params[param] is False and not eff.rejected      # asking False for a False flag changes nothing
    else:
        assert [r["param"] for r in eff.rejected] == [param]
        if entry["rule"] == "superset":
            assert set(base) <= set(eff.params[param])               # nothing required was dropped
        elif entry["rule"] == "subset":
            assert set(eff.params[param]) <= set(base)               # nothing new was exempted
        else:
            assert eff.params[param] == base
    eff = POL.effective_params(gate, {param: tight})
    assert eff.ok and not eff.rejected and eff.params[param] == expected


def test_nineslice_flags_cannot_be_turned_off():
    eff = POL.effective_params("sprite.nineslice_approved", {"require_preview_min_max": False,
                                                              "require_canvas_sha256_match": False})
    assert eff.params["require_preview_min_max"] is True and eff.params["require_canvas_sha256_match"] is True
    assert {r["reason"] for r in eff.rejected} == {"loosen"} and len(eff.rejected) == 2


def test_policy_values_are_loaded_for_every_param():
    eff = POL.effective_params("sprite.alpha_specks")
    assert eff.params == {"exempt_roles": ["lettering", "label", "logo", "title_art", "text", "caption"],
                          "alpha_threshold": 0, "min_component_area_px": 64, "speck_max_alpha": 32,
                          "connectivity": 8}
    assert eff.policy_sha256 == POL.sha256


def test_unknown_param_is_refused():
    eff = POL.effective_params("sprite.trim_margin", {"max_margin_per_axis_px": 2, "skip_qa": True})
    assert not eff.ok and eff.not_allowed == ["skip_qa"]
    eff = POL.effective_params("no.such_gate", {})
    assert not eff.ok


def test_facts_and_thresholds_use_separate_channels():
    # a fact cannot arrive as a "tighten" request (the agent does not supply facts)
    eff = POL.effective_params("sprite.unrequested_states", {"requested_states": ["disabled"]})
    assert not eff.ok and "requested_states" in eff.not_allowed[0]
    # a threshold cannot hide among the facts (that channel is not checked for loosening)
    eff = POL.effective_params("sprite.optimal_size", None, {"oversize_max_ratio": 9, "max_placement": [10, 10]})
    assert not eff.ok and "oversize_max_ratio" in eff.not_allowed[0]
    eff = POL.effective_params("sprite.optimal_size", {"oversize_max_ratio": 1.2}, {"max_placement": [10, 10]})
    assert eff.ok and eff.params["max_placement"] == [10, 10] and eff.params["oversize_max_ratio"] == 1.2


def test_alias_cannot_undo_a_threshold():
    # composite.region_fidelity reads ssim_floor over floor: the alias goes through the same rule
    eff = POL.effective_params("composite.region_fidelity", {"ssim_floor": 0.5, "ssim_review": 0.97})
    assert "ssim_floor" not in eff.params and "ssim_review" not in eff.params
    assert eff.params["floor"] == 0.80 and eff.params["review_below"] == 0.97
    assert [(r["param"], r["reason"]) for r in eff.rejected] == [("floor", "loosen")]


def test_nested_params_follow_their_own_rules():
    eff = POL.effective_params("psd.fidelity_component",
                               {"cut_edge": {"min_len_ratio": 0.9, "min_len_px": 99, "bogus": 1}})
    assert eff.not_allowed == ["cut_edge.bogus"]
    eff = POL.effective_params("psd.fidelity_component", {"cut_edge": {"min_len_ratio": 0.9, "min_len_px": 99}})
    assert eff.params["cut_edge"]["min_len_ratio"] == 0.25 and eff.params["cut_edge"]["min_len_px"] == 16
    assert sorted((r["param"], r["reason"]) for r in eff.rejected) == [("cut_edge.min_len_px", "locked"),
                                                                       ("cut_edge.min_len_ratio", "loosen")]
    eff = POL.effective_params("delivery.quality_gate",
                               {"sprite_params": {"sprite.trim_margin": {"max_margin_per_axis_px": 9},
                                                  "sprite.alpha_specks": {"speck_max_alpha": 64}}},
                               {"sprite_params": {"sprite.near_duplicate_masters": {"screens": ["shop"]}}})
    sp = eff.params["sprite_params"]
    assert sp["sprite.trim_margin"]["max_margin_per_axis_px"] == 3
    assert sp["sprite.alpha_specks"]["speck_max_alpha"] == 64
    assert sp["sprite.near_duplicate_masters"] == {"phash_max_distance": 6, "screens": ["shop"],   # + B6 (05/12)
                                                   "aspect_tolerance": 0.05, "max_mean_delta_e": 10.0,
                                                   "flat_detail_max": 0.03, "flat_iou_min": 0.98}
    assert [r["param"] for r in eff.rejected] == ["sprite_params.sprite.trim_margin.max_margin_per_axis_px"]
    eff = POL.effective_params("delivery.quality_gate", {"sprite_params": {"sprite.baked_text": {}}})
    assert eff.not_allowed == ["sprite_params.sprite.baked_text"]


def test_null_policy_value_is_not_passed_to_the_gate():
    assert "allow_hidden_type_regex" not in POL.effective_params("psd.hidden_editable_text").params
    # not null any more: the runner always checks *_partial names (asset cut by a mask, SX-055)
    eff = POL.effective_params("psd.truncated_by_mask", {"forbid_name_regex": "^never$"})
    assert eff.params["forbid_name_regex"] == "_partial$" and eff.rejected[0]["reason"] == "locked"


# ------------------------------------------------------------------ run_gate
def _png(path: Path, size=(16, 16), box=(0, 0, 16, 16)) -> Path:
    a = np.zeros((size[1], size[0], 4), np.uint8)
    x0, y0, x1, y1 = box
    a[y0:y1, x0:x1] = (200, 60, 60, 255)
    Image.fromarray(a, "RGBA").save(path)
    return path


def test_run_gate_uses_policy_and_refuses_loosening(tmp_path):
    png = _png(tmp_path / "btn.png", box=(0, 0, 12, 16))      # 4 px transparent on the right: N1 allows 3
    spec = {"kind": "png", "path": png}
    assert gates.get("sprite.trim_margin")(spec, {"max_margin_per_axis_px": 8}).ok   # a raw call can loosen
    r = run_gate("sprite.trim_margin", spec, {"max_margin_per_axis_px": 8, "max_margin_per_edge_px": 8})
    assert not r.ok and r.codes == ["UNTRIMMED_MARGIN"]
    assert sorted(x["param"] for x in r.rejected) == ["max_margin_per_axis_px", "max_margin_per_edge_px"]
    assert r.params["max_margin_per_axis_px"] == 3 and r.policy_sha256 == POL.sha256
    assert r.summary() == {"gate": "sprite.trim_margin", "ok": False, "codes": ["UNTRIMMED_MARGIN"],
                           "policy_sha256": POL.sha256}


def test_run_gate_tightening_blocks_more(tmp_path):
    png = _png(tmp_path / "btn.png", box=(0, 0, 14, 16))      # 2 px margin: passes N1
    spec = {"kind": "png", "path": png}
    assert run_gate("sprite.trim_margin", spec).ok
    r = run_gate("sprite.trim_margin", spec, {"max_margin_per_axis_px": 1})
    assert not r.ok and not r.rejected


def test_run_gate_refuses_unknown_params_without_running(tmp_path, monkeypatch):
    png = _png(tmp_path / "btn.png")
    called = []
    real = gates.get("sprite.trim_margin")
    monkeypatch.setitem(gates._REGISTRY, "sprite.trim_margin", lambda s, p: called.append(1) or real(s, p))
    r = run_gate("sprite.trim_margin", {"kind": "png", "path": png}, {"threshold_ref": "N1"})
    assert not r.ok and r.codes == ["PARAMS_NOT_ALLOWED"] and r.details["not_allowed"] == ["threshold_ref"]
    assert not called
    r = run_gate("sprite.trim_margin", {"kind": "png", "path": png}, None, {"declared_role": "icon"})
    assert r.codes == ["PARAMS_NOT_ALLOWED"] and not called
    assert run_gate("sprite.no_such_gate", {"path": png}).codes == ["GATE_UNKNOWN"]
    assert run_gate("sprite.trim_margin", {"path": png}, "x").codes == ["PARAMS_INVALID"]


def test_run_gate_stays_fail_closed(tmp_path):
    r = run_gate("sprite.trim_margin", {"kind": "png", "path": tmp_path / "missing.png"})
    assert not r.ok and r.codes == ["INPUT_MISSING"]


@pytest.mark.parametrize("gate", ["sprite.trim_margin", "sprite.canvas_multiple_of_4", "sprite.alpha_specks",
                                  "sprite.opaque_background", "sprite.optimal_size"])
def test_policy_params_give_the_same_result_as_gate_defaults(tmp_path, gate):
    for i, box in enumerate([(0, 0, 16, 16), (2, 2, 9, 9), (0, 0, 12, 16)]):
        spec = {"kind": "png", "path": _png(tmp_path / f"s{i}.png", box=box)}
        raw = gates.get(gate)(spec, {})
        via = run_gate(gate, spec)
        assert (raw.ok, raw.codes) == (via.ok, via.codes)


# ------------------------------------------- policy == current gate defaults
def _norm(v):
    return [_norm(x) for x in v] if isinstance(v, (list, tuple)) else v


def test_policy_matches_the_default_tables_of_the_gates():
    from gui.gates import _cut_edges, _fidelity, _psd_checks, _psd_delivery, _psd_evidence, data, sprite

    def value(gate, param):
        return POL.entries(gate)[param]["value"]

    for g in ("psd.fidelity_component", "composite.region_fidelity", "delivery.quality_gate",
              "delivery.qa_evidence"):
        assert {k: value(g, f"cut_edge.{k}") for k in _cut_edges.CUT_EDGE_DEFAULTS} == _cut_edges.CUT_EDGE_DEFAULTS
        assert len([p for p in POL.entries(g) if p.startswith("cut_edge.")]) == len(_cut_edges.CUT_EDGE_DEFAULTS)
        for k in ("floor", "review_below", "delta_e_block", "delta_e_review"):
            assert value(g, k) == _fidelity.M1[k] == _psd_evidence.FIDELITY_DEFAULTS[k]
        assert value(g, "redraw_floor") == _fidelity.REDRAW["floor"]
        assert value(g, "redraw_delta_e_block") == _fidelity.REDRAW["delta_e_block"]
    assert {k: value("psd.material_over_shape", k) for k in _psd_checks.MATERIAL_DEFAULTS} \
        == _psd_checks.MATERIAL_DEFAULTS
    assert {k: value("psd.effects_baked", f"material_params.{k}") for k in _psd_checks.MATERIAL_DEFAULTS} \
        == _psd_checks.MATERIAL_DEFAULTS
    for g in ("delivery.quality_gate", "delivery.qa_evidence"):
        assert {k: value(g, k) for k in _psd_delivery.EVIDENCE_DEFAULTS} == _psd_delivery.EVIDENCE_DEFAULTS
        assert value(g, "min_region_delta_e") == _psd_evidence.EDIT_DEFAULTS["min_region_delta_e"]
        assert value(g, "required_trial_kinds") == list(_psd_delivery.REQUIRED_TRIAL_KINDS)
        assert POL.entries(g)["sprite_params"]["gates"] == list(_psd_delivery.SPRITE_FILE_GATES
                                                                + _psd_delivery.SPRITE_SET_GATES)
    assert value("sprite.alpha_specks", "exempt_roles") == sprite._TEXT_LIKE_ROLES
    assert value("sprite.opaque_background", "roles_require_transparency") == sprite._NEEDS_TRANSPARENCY
    assert value("sprite.composite_parts", "free_form_roles") == sprite._FREE_FORM_ROLES
    assert value("sprite.baked_text", "single_char_skip_roles") == sprite._NO_SINGLE_CHAR_ROLES
    assert value("data.export_key_consistent", "artifacts") == data._DEFAULT_ARTIFACTS
    # a gate default that is "the other param": the policy keeps both equal
    assert value("sprite.trim_margin", "max_margin_per_edge_px") == value("sprite.trim_margin",
                                                                          "max_margin_per_axis_px")
    # sprite.unrequested_states: the default list lives in the function body
    src = (GATES_DIR / "sprite.py").read_text(encoding="utf-8")
    assert 'states = ["disabled", "pressed"]' in src
    assert value("sprite.unrequested_states", "forbidden_states") == ["disabled", "pressed"]


def _param_reads():
    """Every read of a param in the gate sources: (module, name, has_default, default or UNRESOLVED)."""
    unresolved = object()
    out = []
    for file in sorted(GATES_DIR.glob("*.py")):
        if file.name == "__init__.py":
            continue
        mod = importlib.import_module(f"gui.gates.{file.stem}")
        tree = ast.parse(file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            name = default = None
            has_default = False
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "get" \
                    and isinstance(node.func.value, ast.Name) and node.func.value.id == "params" and node.args \
                    and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                name = node.args[0].value
                if len(node.args) > 1:
                    has_default = True
                    try:
                        default = ast.literal_eval(node.args[1])
                    except ValueError:
                        default = unresolved
                        if isinstance(node.args[1], ast.Name) and hasattr(mod, node.args[1].id):
                            default = getattr(mod, node.args[1].id)
            elif isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) \
                    and node.value.id == "params" and isinstance(node.slice, ast.Constant) \
                    and isinstance(node.slice.value, str):
                name = node.slice.value
            if name:
                out.append((file.stem, name, has_default, default, unresolved))
    return out


def test_every_param_a_gate_reads_is_in_the_policy_with_the_gate_default():
    """Policy must match the gates as they are today (the gates were not changed for the policy)."""
    reads = _param_reads()
    assert len(reads) > 120
    nested = {"cut_edge", "material_params", "sprite_params"}
    by_module: dict[str, set] = {}
    for g in gates.names():
        by_module.setdefault(gates.get(g).__wrapped__.__module__.rsplit(".", 1)[-1], set()).add(g)
    problems = []
    for module, name, has_default, default, unresolved in reads:
        own = by_module.get(module)          # gates defined in this module; a helper module serves any gate
        cands = [e for g, entries in POL.gates.items() if own is None or g in own
                 for p, e in entries.items() if p == name]
        if name in nested:
            assert any(p.startswith(name + ".") or p == name for g, entries in POL.gates.items() for p in entries)
            continue
        if not cands:
            problems.append(f"{module}: {name} not in the policy")
            continue
        if not has_default or default is unresolved:
            continue
        values = [_norm(e["value"]) for e in cands if "value" in e]
        if values and _norm(default) not in values:
            problems.append(f"{module}: {name} gate default {default!r} != policy {values!r}")
    assert not problems, "\n".join(problems)
