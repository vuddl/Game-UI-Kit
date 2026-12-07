"""AS94 Shop bar_category (06/12): a clean bar stopped by K8 because of the skill, not the image.

1. LANCZOS rang at the faint top edge when the sprite was scaled down: a pale outline over a
   cyan key came out cyan-tinted and sprite.key_spill blocked it.
2. After that KEY_SPILL the next request was not allowed cyan, the one key the bar's purple and
   yellow do not carry; magenta on the purple bar was then blocked as KEY_CONFLICT."""

from __future__ import annotations

import numpy as np
from PIL import Image

from gui.export import masters as M
from gui.sprite import normalize as N
from gui.sprite import slice as SL

CYAN = [0, 255, 255]


def bar_master(h=57, w=600):
    """The measured top edge of the real master: clear, a pale outline, a lilac line, the purple body."""
    a = np.zeros((h, w, 4), np.uint8)
    a[1] = (230, 234, 227, 223)
    a[2] = (199, 156, 189, 254)
    a[3:-1] = (54, 39, 89, 255)
    a[3:-1, :120] = (255, 210, 20, 255)                                     # the yellow end
    return a


def test_a_scaled_down_faint_edge_keeps_its_colour():
    out = N.resize(bar_master(), (494, 47))
    edge = out[0][out[0][:, 3] >= 32]
    assert len(edge), "the faint outline must survive the resize"
    assert float(SL.key_share(edge[:, :3].astype(float), CYAN).max()) < 0.2   # was 0.315: KEY_SPILL
    body = out[10, 300]
    assert body[3] == 255 and abs(int(body[0]) - 54) <= 2                    # opaque pixels: LANCZOS as before


def test_opaque_images_are_resized_as_before():
    rng = np.random.default_rng(1)
    a = rng.integers(0, 256, (40, 60, 4), dtype=np.uint8)
    a[..., 3] = 255
    want = np.asarray(Image.fromarray(a, "RGBA").convert("RGBa").resize((30, 20), Image.LANCZOS).convert("RGBA"))
    assert np.array_equal(N.resize(a, (30, 20)), want)


def crop():
    a = np.zeros((51, 1180, 3), np.uint8)
    a[:] = (62, 48, 98)
    a[:, :300] = (255, 210, 20)
    a[20:26, 600:640] = (150, 90, 160)                                     # a lighter purple diamond: magenta in it
    return Image.fromarray(a)


def test_a_key_that_only_spilled_stays_when_no_other_key_is_as_far_from_the_art():
    assert M._key_color([crop()]) == "#00FFFF"
    assert M._key_color([crop()], set(), {"#00FFFF"}) == "#00FFFF"           # was magenta on a purple bar
    assert M._key_color([crop()], {"#00FFFF"}) != "#00FFFF"                  # KEY_CONFLICT: never again


def test_a_spilled_key_is_left_for_an_equally_good_one():
    grey = Image.fromarray(np.full((40, 40, 3), 128, np.uint8))              # no key is in grey
    assert M._key_color([grey], set(), {"#00FF00"}) == "#FF00FF"


def test_the_record_splits_conflict_from_spill(tmp_path):
    import json

    from gui.kit import paths

    class Kit:                                                              # only what _avoid_keys reads
        def read_json_opt(self, rel):
            f = tmp_path / rel
            return json.loads(f.read_text()) if f.is_file() else None

    kit = Kit()
    req_dir = tmp_path / paths.REQUESTS_DIR
    req_dir.mkdir(parents=True)
    (req_dir / "a1.json").write_text(json.dumps({"key_color": "#00ffff"}))
    (req_dir / "a2.json").write_text(json.dumps({"key_color": "#FF00FF"}))
    units = {"bar": {"attempts": [{"n": 1, "codes": ["KEY_SPILL"], "request": "a1"},
                                  {"n": 2, "codes": ["KEY_CONFLICT"], "request": "a2"}]}}
    assert M._avoid_keys(kit, {"names": ["bar"]}, units) == ({"#FF00FF"}, {"#00FFFF"})


# ---- sprite.composite_parts: the colours the approved demo shows for the component itself (user 07/12)

def two_colour_bar(tmp_path, name="bar.png"):
    a = np.zeros((48, 600, 4), np.uint8)
    a[..., 3] = 255
    a[..., :3] = (62, 48, 98)                                                # purple body
    a[:, :150, :3] = (255, 210, 20)                                         # the yellow end
    p = tmp_path / name
    Image.fromarray(a).save(p)
    return p


def composite(path, **facts):
    from gui.runner.run_gate import run_gate

    return run_gate("sprite.composite_parts", {"kind": "png", "path": path},
                    facts={"declared_role": "panel", "expected_parts": ["frame", "surface"], **facts})


def test_two_colours_the_demo_shows_for_the_component_are_its_own(tmp_path):
    p = two_colour_bar(tmp_path)
    assert composite(p).codes == ["COMPOSITE_SPRITE"]                       # no reference: as before
    r = composite(p, reference_hue_bins=[[16, 17], [2, 3]])
    assert r.ok and r.details["own_hue_families"] == 2
    r = composite(p, reference_hue_bins=[[16, 17]])                        # yellow is not on the demo: a part
    assert r.codes == ["COMPOSITE_SPRITE"] and "1 not on the demo" in r.details["evidence"][0]


def test_own_hues_clears_the_components_drawn_above(tmp_path):
    import json

    from gui.export import sprites as SP

    screen = np.zeros((100, 700, 3), np.uint8)
    screen[10:58, 20:620] = (62, 48, 98)
    screen[10:58, 20:120] = (40, 200, 60)                                   # a green badge drawn ABOVE the bar
    Image.fromarray(screen).save(tmp_path / "screen.png")
    plan = {"targets": {"s": {"image": "screen.png"}},
            "components": {"bar": {"role": "panel", "placements": [{"layout": "s", "box": [20, 10, 600, 48], "z": 1}]},
                           "badge": {"role": "icon", "placements": [{"layout": "s", "box": [20, 10, 100, 48], "z": 2}]}}}

    class Kit:
        def read_json_opt(self, rel):
            return plan if rel.endswith("plan.json") else None

        def path(self, rel):
            return tmp_path / rel

    own = SP.own_hues(Kit(), "bar")
    assert len(own) == 1 and 16 in own[0]                                   # purple (258°); the badge's green is not the bar's
    assert SP.own_hues(Kit(), "nothing") is None


def test_the_nineslice_gate_reads_only_the_layouts_of_the_run(tmp_path):
    """AS94 Shop (07/12): the Pause layout of an earlier run in the same kit raised NINESLICE_USED_UNAPPROVED."""
    import json

    from gui.runner.run_gate import run_gate

    (tmp_path / "mockups").mkdir()
    (tmp_path / "manifest.json").write_text(json.dumps({"elements": {}}))
    (tmp_path / "mockups" / "pause__v1.json").write_text(json.dumps({"items": [{"element": "panels/old", "mode": "nine"}]}))
    (tmp_path / "mockups" / "shop__v1.json").write_text(json.dumps({"items": [{"element": "panels/bar", "mode": "fixed"}]}))
    spec = {"kind": "kit", "path": tmp_path}
    assert run_gate("sprite.nineslice_approved", spec).codes == ["NINESLICE_USED_UNAPPROVED"]   # no fact: every mockup
    assert run_gate("sprite.nineslice_approved", spec, facts={"layouts": ["shop__v1"]}).ok
    assert run_gate("sprite.nineslice_approved", spec, facts={"layouts": ["pause__v1"]}).codes == ["NINESLICE_USED_UNAPPROVED"]


# ---- KEY_CONFLICT counts only art in the key's hue (AS94 Shop panel_catalog, 07/12)

def test_a_navy_line_deep_in_a_panel_on_cyan_is_no_key_conflict():
    """The merged panel's dark navy header line (47, 3, 146) carries 11 % of cyan by projection
    (its blue) and lies deep inside the panel: it was counted as cyan art and blocked a clean image."""
    img = np.zeros((300, 400, 4))
    img[..., :3] = (0, 255, 255)
    img[..., 3] = 255
    img[40:260, 40:360, :3] = (252, 236, 218)                                  # cream face
    img[40:260, 40:44, :3] = img[40:260, 356:360, :3] = (30, 10, 70)         # navy outline
    img[40:44, 40:360, :3] = img[256:260, 40:360, :3] = (30, 10, 70)
    img[40:100, 44:356, :3] = (140, 40, 230)                                  # purple header
    img[100:106, 44:356, :3] = (47, 3, 146)                                   # navy line under it
    got = SL.extract_alpha(img)
    assert got["key_conflict_share"] == 0, got["key_conflict_share"]
    assert (got["rgba"][100:106, 44:356, 3] > 250).all()


def test_key_hue_cosine():
    cos = SL._key_cos(np.array([[47, 3, 146], [170, 60, 200], [128, 128, 128]], float), (0, 255, 255))
    assert cos[0] < 0.5 and cos[2] == 0
    assert SL._key_cos(np.array([[170, 60, 200]], float), (255, 0, 255))[0] > 0.9
